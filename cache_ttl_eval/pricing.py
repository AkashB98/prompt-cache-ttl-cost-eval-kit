"""Pricing parameters — illustrative multipliers, not vendor claims."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Pricing:
    # Normalised base cost: 1.0 unit per input token. All other costs are
    # multipliers of this, so results scale to any real price by multiplying.
    base_cost_per_token: float = 1.0
    # Illustrative parameters (labelled as such everywhere they are used):
    cache_write_multiplier: float = 1.25
    cache_read_multiplier: float = 0.1
    # A keepalive ping is a tiny breakpoint-refresh request.
    ping_tokens: int = 256
    ping_interval_minutes: float = 4.0
    keepalive_ttl_minutes: float = 5.0

    @property
    def write_cost_per_token(self) -> float:
        return self.base_cost_per_token * self.cache_write_multiplier

    @property
    def read_cost_per_token(self) -> float:
        return self.base_cost_per_token * self.cache_read_multiplier

    @property
    def ping_cost(self) -> float:
        return self.ping_tokens * self.write_cost_per_token

    @property
    def rebuild_extra_per_token(self) -> float:
        """Extra cost of a miss vs a hit, per prefix token."""
        return self.write_cost_per_token - self.read_cost_per_token
