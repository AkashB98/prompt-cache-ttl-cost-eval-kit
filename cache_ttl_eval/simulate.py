"""Deterministic simulation of prompt prefix-cache TTL economics."""
from dataclasses import dataclass

from .pricing import Pricing
from .workloads import mean_pause_minutes, mean_prefix_tokens

STRATEGIES = ("ttl_5min", "ttl_60min", "keepalive")
_TTL = {"ttl_5min": 5.0, "ttl_60min": 60.0, "keepalive": 5.0}


@dataclass(frozen=True)
class Result:
    pattern: str
    strategy: str
    total_cost: float
    hit_count: int
    miss_count: int
    ping_count: int
    ping_cost: float
    rebuild_write_cost: float
    rebuild_extra_cost: float

    @property
    def rebuild_share_of_bill(self):
        """Share of the total bill that is the extra cost of cache rebuilds."""
        return self.rebuild_extra_cost / self.total_cost if self.total_cost else 0.0

    def to_dict(self):
        return {
            "pattern": self.pattern,
            "strategy": self.strategy,
            "total_cost": round(self.total_cost, 4),
            "hit_count": self.hit_count,
            "miss_count": self.miss_count,
            "ping_count": self.ping_count,
            "ping_cost": round(self.ping_cost, 4),
            "rebuild_write_cost": round(self.rebuild_write_cost, 4),
            "rebuild_extra_cost": round(self.rebuild_extra_cost, 4),
            "rebuild_share_of_bill": round(self.rebuild_share_of_bill, 6),
        }


def simulate(session, strategy, pricing=None):
    if strategy not in STRATEGIES:
        raise ValueError(f"unknown strategy: {strategy}")
    pricing = pricing or Pricing()
    ttl = _TTL[strategy]
    total = ping_total = rebuild_write = rebuild_extra = 0.0
    hits = misses = pings = 0
    for turn in session.turns:
        n_pings = 0
        if turn.index == 0:
            hit = False  # cold start
        elif strategy == "keepalive":
            # Pings are scheduled proactively every ping_interval during a
            # pause, before the next turn's arrival is known.
            n_pings = int(turn.pause_minutes_before // pricing.ping_interval_minutes)
            hit = True
        else:
            hit = turn.pause_minutes_before <= ttl
        if hit:
            prefix_cost = turn.prefix_tokens * pricing.read_cost_per_token
            hits += 1
        else:
            prefix_cost = turn.prefix_tokens * pricing.write_cost_per_token
            rebuild_write += prefix_cost
            rebuild_extra += turn.prefix_tokens * pricing.rebuild_extra_per_token
            misses += 1
        ping_cost = n_pings * pricing.ping_cost
        pings += n_pings
        ping_total += ping_cost
        total += prefix_cost + ping_cost + turn.new_tokens * pricing.base_cost_per_token
    return Result(session.pattern, strategy, total, hits, misses, pings,
                  ping_total, rebuild_write, rebuild_extra)


def crossover_pause_minutes(mean_prefix, pricing=None):
    """Pause length at which cumulative ping cost equals one rebuild's extra cost.

    break_even_pings = rebuild_extra / ping_cost
    crossover_pause  = break_even_pings * ping_interval
    Beyond this pause, keepalive pings cost more than the rebuild they avoid.
    """
    pricing = pricing or Pricing()
    rebuild_extra = mean_prefix * pricing.rebuild_extra_per_token
    break_even_pings = rebuild_extra / pricing.ping_cost
    return break_even_pings * pricing.ping_interval_minutes


def headline_for_session(session, pricing=None):
    pricing = pricing or Pricing()
    mp = mean_prefix_tokens(session)
    crossover = crossover_pause_minutes(mp, pricing)
    mean_pause = mean_pause_minutes(session)
    pauses = [t.pause_minutes_before for t in session.turns[1:]]
    above = sum(1 for p in pauses if p > crossover)
    if session.pattern == "rapid":
        interpretation = (
            "no benefit: pauses are already within the 5-minute TTL, so the "
            "baseline hits and any ping is pure overhead"
        )
    elif above == 0:
        interpretation = "pays off: every pause is below the crossover pause"
    else:
        interpretation = (
            "does not pay off for long pauses: pauses above the crossover "
            "cost more in pings than the rebuild they avoid"
        )
    return {
        "pattern": session.pattern,
        "mean_prefix_tokens": round(mp, 4),
        "mean_pause_minutes": round(mean_pause, 4),
        "pauses_above_crossover": above,
        "break_even_pings": round((mp * pricing.rebuild_extra_per_token) / pricing.ping_cost, 4),
        "crossover_pause_minutes": round(crossover, 4),
        "interpretation": interpretation,
    }
