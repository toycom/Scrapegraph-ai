"""NYSE/Nasdaq market-hours awareness.

Determines whether US equity markets are open at a given moment, accounting
for weekends, regular holidays, and early-close days. Used to gate trading
so the app only acts during actual market hours.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

EASTERN = ZoneInfo("America/New_York")

REGULAR_OPEN = time(9, 30)
REGULAR_CLOSE = time(16, 0)
EARLY_CLOSE = time(13, 0)


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    """1st..5th occurrence of `weekday` (Mon=0) in a given month."""
    d = date(year, month, 1)
    offset = (weekday - d.weekday()) % 7
    d += timedelta(days=offset + 7 * (n - 1))
    return d


def _last_weekday(year: int, month: int, weekday: int) -> date:
    d = date(year, month + 1, 1) - timedelta(days=1) if month < 12 else date(year, 12, 31)
    offset = (d.weekday() - weekday) % 7
    return d - timedelta(days=offset)


def _observed(d: date) -> date:
    """If a fixed holiday falls on a weekend, markets observe it on the
    adjacent weekday (Sat -> Fri, Sun -> Mon)."""
    if d.weekday() == 5:
        return d - timedelta(days=1)
    if d.weekday() == 6:
        return d + timedelta(days=1)
    return d


def _easter(year: int) -> date:
    """Anonymous Gregorian algorithm."""
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return date(year, month, day)


def nyse_holidays(year: int) -> set[date]:
    """Full-closure holidays for the given calendar year."""
    good_friday = _easter(year) - timedelta(days=2)
    holidays = {
        _observed(date(year, 1, 1)),                     # New Year's Day
        _nth_weekday(year, 1, 0, 3),                      # MLK Day (3rd Mon Jan)
        _nth_weekday(year, 2, 0, 3),                      # Presidents Day (3rd Mon Feb)
        good_friday,
        _last_weekday(year, 5, 0),                        # Memorial Day (last Mon May)
        _observed(date(year, 6, 19)),                     # Juneteenth
        _observed(date(year, 7, 4)),                      # Independence Day
        _nth_weekday(year, 9, 0, 1),                      # Labor Day (1st Mon Sep)
        _nth_weekday(year, 11, 3, 4),                      # Thanksgiving (4th Thu Nov)
        _observed(date(year, 12, 25)),                    # Christmas
    }
    return holidays


def nyse_early_closes(year: int) -> set[date]:
    """Days the market closes at 1:00pm ET instead of 4:00pm."""
    thanksgiving = _nth_weekday(year, 11, 3, 4)
    early = {
        thanksgiving + timedelta(days=1),   # day after Thanksgiving
    }
    christmas_eve = date(year, 12, 24)
    if christmas_eve.weekday() < 5:
        early.add(christmas_eve)
    july3 = date(year, 7, 3)
    if july3.weekday() < 5:
        early.add(july3)
    return early


@dataclass
class MarketStatus:
    is_open: bool
    reason: str
    as_of: datetime


class MarketHours:
    """Answers is-open / next-open / next-close questions for NYSE hours."""

    def __init__(self, tz: ZoneInfo = EASTERN):
        self.tz = tz

    def status(self, when: datetime | None = None) -> MarketStatus:
        now = self._to_eastern(when)
        today = now.date()

        if now.weekday() >= 5:
            return MarketStatus(False, "weekend", now)
        if today in nyse_holidays(today.year):
            return MarketStatus(False, "holiday", now)

        close = EARLY_CLOSE if today in nyse_early_closes(today.year) else REGULAR_CLOSE
        current_time = now.time()
        if current_time < REGULAR_OPEN:
            return MarketStatus(False, "before-open", now)
        if current_time >= close:
            return MarketStatus(False, "after-close", now)
        return MarketStatus(True, "open", now)

    def is_open(self, when: datetime | None = None) -> bool:
        return self.status(when).is_open

    def next_open(self, when: datetime | None = None) -> datetime:
        now = self._to_eastern(when)
        candidate = now
        for _ in range(14):
            candidate_date = candidate.date()
            candidate_open = datetime.combine(candidate_date, REGULAR_OPEN, tzinfo=self.tz)
            is_trading_day = (
                candidate_date.weekday() < 5
                and candidate_date not in nyse_holidays(candidate_date.year)
            )
            if is_trading_day and now < candidate_open:
                return candidate_open
            if is_trading_day and self.is_open(candidate):
                return candidate_open
            candidate = datetime.combine(
                candidate_date + timedelta(days=1), REGULAR_OPEN, tzinfo=self.tz
            )
            now = candidate - timedelta(seconds=1)
        raise RuntimeError("could not find next open within 14 days")

    def _to_eastern(self, when: datetime | None) -> datetime:
        if when is None:
            when = datetime.now(tz=self.tz)
        elif when.tzinfo is None:
            when = when.replace(tzinfo=self.tz)
        else:
            when = when.astimezone(self.tz)
        return when
