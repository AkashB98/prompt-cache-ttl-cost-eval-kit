"""Build the deterministic eval report."""
import json

from .pricing import Pricing
from .simulate import STRATEGIES, headline_for_session, simulate
from .workloads import generate_all


def build_report(pricing=None):
    pricing = pricing or Pricing()
    sessions = generate_all()
    results = []
    for session in sessions:
        for strategy in STRATEGIES:
            results.append(simulate(session, strategy, pricing).to_dict())
    headlines = [headline_for_session(s, pricing) for s in sessions]
    return {
        "pricing_parameters_illustrative": {
            "base_cost_per_token": pricing.base_cost_per_token,
            "cache_write_multiplier": pricing.cache_write_multiplier,
            "cache_read_multiplier": pricing.cache_read_multiplier,
            "ping_tokens": pricing.ping_tokens,
            "ping_interval_minutes": pricing.ping_interval_minutes,
        },
        "claim": "how much of a Claude-style bill is cache rebuilds, and when keepalive stops paying",
        "results": results,
        "headline_crossover_by_pattern": headlines,
    }


def report_json(pricing=None):
    """Byte-stable JSON: sorted keys, fixed indent, no timestamps."""
    return json.dumps(build_report(pricing), indent=2, sort_keys=True) + "\n"
