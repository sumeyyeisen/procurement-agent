"""Sınırlayıcı testleri: sahte saatle, beklemeden."""
import pytest

from ask_limits import AskLimiter, LimitExceeded


class Clock:
    def __init__(self):
        self.t = 1_000_000.0

    def __call__(self):
        return self.t


def test_per_minute_limit_blocks_and_then_recovers():
    clock = Clock()
    limiter = AskLimiter(per_minute=2, per_day=100, clock=clock)
    limiter.check("a")
    limiter.check("a")
    with pytest.raises(LimitExceeded):
        limiter.check("a")
    clock.t += 61
    limiter.check("a")


def test_clients_are_counted_separately():
    limiter = AskLimiter(per_minute=1, per_day=100, clock=Clock())
    limiter.check("a")
    limiter.check("b")


def test_daily_cap_applies_to_all_clients():
    limiter = AskLimiter(per_minute=100, per_day=3, clock=Clock())
    for client in ("a", "b", "c"):
        limiter.check(client)
    with pytest.raises(LimitExceeded):
        limiter.check("d")


def test_daily_counter_resets_next_day():
    clock = Clock()
    limiter = AskLimiter(per_minute=100, per_day=1, clock=clock)
    limiter.check("a")
    with pytest.raises(LimitExceeded):
        limiter.check("a")
    clock.t += 86400
    limiter.check("a")
