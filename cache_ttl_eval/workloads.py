"""Seeded, deterministic synthetic workloads. No personal data."""
import random
from dataclasses import dataclass


@dataclass(frozen=True)
class Turn:
    index: int
    pause_minutes_before: float
    prefix_tokens: int
    new_tokens: int


@dataclass(frozen=True)
class Session:
    pattern: str
    turns: tuple


PATTERNS = ("rapid", "bursty", "overnight")
_SEEDS = {"rapid": 11, "bursty": 22, "overnight": 33}
_START_PREFIX = {"rapid": 6000, "bursty": 8000, "overnight": 10000}
_TURN_COUNTS = {"rapid": 24, "bursty": 18, "overnight": 12}


def _pause(rng, pattern, turn_index):
    if pattern == "rapid":
        return round(rng.uniform(0.5, 4.5), 4)
    if pattern == "bursty":
        return round(rng.uniform(5.0, 30.0), 4)
    # overnight: every 4th turn follows a long overnight pause
    if turn_index % 4 == 0:
        return round(rng.uniform(480.0, 600.0), 4)
    return round(rng.uniform(30.0, 90.0), 4)


def generate_session(pattern):
    if pattern not in PATTERNS:
        raise ValueError(f"unknown pattern: {pattern}")
    rng = random.Random(_SEEDS[pattern])
    prefix = _START_PREFIX[pattern]
    turns = []
    for i in range(_TURN_COUNTS[pattern]):
        if i > 0:
            prefix += rng.randint(400, 800)
        pause = 0.0 if i == 0 else _pause(rng, pattern, i)
        new_tokens = rng.randint(300, 700)
        turns.append(Turn(i, pause, prefix, new_tokens))
    return Session(pattern, tuple(turns))


def generate_all():
    return [generate_session(p) for p in PATTERNS]


def mean_prefix_tokens(session):
    return sum(t.prefix_tokens for t in session.turns) / len(session.turns)


def mean_pause_minutes(session):
    pauses = [t.pause_minutes_before for t in session.turns[1:]]
    return sum(pauses) / len(pauses) if pauses else 0.0
