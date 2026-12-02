import json
import subprocess
import sys
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from cache_ttl_eval.pricing import Pricing
from cache_ttl_eval.report import build_report, report_json
from cache_ttl_eval.simulate import crossover_pause_minutes, headline_for_session, simulate
from cache_ttl_eval.workloads import generate_all, generate_session

GOLDEN_CROSSOVER = {"rapid": 185.5441, "bursty": 187.9196, "overnight": 193.2132}


def test_pricing_defaults_are_the_illustrative_parameters():
    p = Pricing()
    assert p.cache_write_multiplier == 1.25
    assert p.cache_read_multiplier == 0.1
    assert p.ping_cost == 256 * 1.25


def test_pricing_rebuild_extra_per_token():
    assert Pricing().rebuild_extra_per_token == pytest.approx(1.15)


def test_generation_is_deterministic():
    assert generate_session("rapid") == generate_session("rapid")
    assert generate_all() == generate_all()


def test_unknown_pattern_raises():
    with pytest.raises(ValueError):
        generate_session("weekly")


def test_rapid_pauses_under_5min():
    s = generate_session("rapid")
    assert all(0.5 <= t.pause_minutes_before <= 4.5 for t in s.turns[1:])


def test_bursty_pauses_5_to_30min():
    s = generate_session("bursty")
    assert all(5.0 <= t.pause_minutes_before <= 30.0 for t in s.turns[1:])


def test_overnight_has_long_pauses():
    s = generate_session("overnight")
    assert any(t.pause_minutes_before >= 480.0 for t in s.turns)


def test_prefix_is_monotonically_growing():
    for s in generate_all():
        prefixes = [t.prefix_tokens for t in s.turns]
        assert prefixes == sorted(prefixes)


def test_first_turn_is_always_a_miss():
    for s in generate_all():
        for strat in ("ttl_5min", "ttl_60min", "keepalive"):
            assert simulate(s, strat).miss_count >= 1


def test_ttl5_rapid_all_later_turns_hit():
    r = simulate(generate_session("rapid"), "ttl_5min")
    assert r.hit_count == 23 and r.miss_count == 1


def test_ttl5_bursty_all_later_turns_miss():
    r = simulate(generate_session("bursty"), "ttl_5min")
    assert r.hit_count == 0 and r.miss_count == 18


def test_ttl60_bursty_all_later_turns_hit():
    r = simulate(generate_session("bursty"), "ttl_60min")
    assert r.hit_count == 17 and r.miss_count == 1


def test_ttl60_overnight_still_misses_long_pauses():
    r = simulate(generate_session("overnight"), "ttl_60min")
    assert r.miss_count > 1


def test_keepalive_always_hits_after_cold_start():
    for s in generate_all():
        r = simulate(s, "keepalive")
        assert r.miss_count == 1
        assert r.hit_count == len(s.turns) - 1


def test_keepalive_cheaper_than_ttl5_for_bursty():
    s = generate_session("bursty")
    assert simulate(s, "keepalive").total_cost < simulate(s, "ttl_5min").total_cost


def test_keepalive_pings_cost_more_than_rebuild_for_a_long_pause():
    p = Pricing()
    # A 540-minute pause needs 135 pings; that costs far more than one rebuild.
    ping_cost = (540 // p.ping_interval_minutes) * p.ping_cost
    s = generate_session("overnight")
    mean_prefix = sum(t.prefix_tokens for t in s.turns) / len(s.turns)
    assert ping_cost > mean_prefix * p.rebuild_extra_per_token


def test_keepalive_more_expensive_than_ttl60_for_overnight():
    s = generate_session("overnight")
    assert simulate(s, "keepalive").total_cost > simulate(s, "ttl_60min").total_cost


def test_crossover_formula():
    p = Pricing()
    expected = (10000 * 1.15 / 320.0) * 4.0
    assert crossover_pause_minutes(10000, p) == pytest.approx(expected)


def test_golden_crossover_by_pattern():
    for s in generate_all():
        h = headline_for_session(s)
        assert h["crossover_pause_minutes"] == GOLDEN_CROSSOVER[s.pattern]


def test_overnight_pauses_above_crossover():
    h = headline_for_session(generate_session("overnight"))
    assert h["pauses_above_crossover"] >= 1
    assert "does not pay off" in h["interpretation"]


def test_bursty_pays_off_interpretation():
    h = headline_for_session(generate_session("bursty"))
    assert h["pauses_above_crossover"] == 0
    assert "pays off" in h["interpretation"]


def test_rebuild_share_bounds():
    report = build_report()
    for r in report["results"]:
        assert 0.0 <= r["rebuild_share_of_bill"] <= 1.0
    bursty_ttl5 = next(r for r in report["results"]
                       if r["pattern"] == "bursty" and r["strategy"] == "ttl_5min")
    assert bursty_ttl5["rebuild_share_of_bill"] > 0.8


def test_report_is_byte_stable():
    assert report_json() == report_json()
    json.loads(report_json())  # valid JSON


def test_demo_exits_zero():
    proc = subprocess.run([sys.executable, str(ROOT / "demo.py")],
                          capture_output=True, text=True)
    assert proc.returncode == 0
    assert "crossover pause" in proc.stdout
