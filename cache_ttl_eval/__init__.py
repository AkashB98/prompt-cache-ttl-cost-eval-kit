"""Prompt prefix-cache TTL cost evaluation kit (deterministic, stdlib only)."""
from .pricing import Pricing
from .simulate import STRATEGIES, crossover_pause_minutes, simulate
from .workloads import PATTERNS, generate_all, generate_session

__all__ = ["Pricing", "STRATEGIES", "PATTERNS", "crossover_pause_minutes",
           "simulate", "generate_all", "generate_session"]
__version__ = "0.1.0"
