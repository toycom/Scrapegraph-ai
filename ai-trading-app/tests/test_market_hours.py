from datetime import datetime
from zoneinfo import ZoneInfo

from trading_app.market_hours import MarketHours, nyse_holidays

EASTERN = ZoneInfo("America/New_York")


def test_weekday_during_hours_is_open():
    mh = MarketHours()
    # Wednesday, July 8 2026, 10:00am ET (not a holiday)
    when = datetime(2026, 7, 8, 10, 0, tzinfo=EASTERN)
    assert mh.is_open(when) is True


def test_before_open_is_closed():
    mh = MarketHours()
    when = datetime(2026, 7, 8, 9, 0, tzinfo=EASTERN)
    status = mh.status(when)
    assert status.is_open is False
    assert status.reason == "before-open"


def test_after_close_is_closed():
    mh = MarketHours()
    when = datetime(2026, 7, 8, 17, 0, tzinfo=EASTERN)
    status = mh.status(when)
    assert status.is_open is False
    assert status.reason == "after-close"


def test_weekend_is_closed():
    mh = MarketHours()
    # Saturday, July 4 2026
    when = datetime(2026, 7, 4, 10, 0, tzinfo=EASTERN)
    status = mh.status(when)
    assert status.is_open is False
    assert status.reason == "weekend"


def test_independence_day_holiday_is_closed():
    mh = MarketHours()
    when = datetime(2026, 7, 3, 10, 0, tzinfo=EASTERN)  # observed holiday (July 4 is a Saturday)
    status = mh.status(when)
    assert status.is_open is False
    assert status.reason == "holiday"


def test_christmas_in_holiday_set():
    holidays = nyse_holidays(2026)
    from datetime import date

    assert date(2026, 12, 25) in holidays


def test_next_open_from_weekend_is_monday():
    mh = MarketHours()
    saturday = datetime(2026, 7, 4, 10, 0, tzinfo=EASTERN)
    next_open = mh.next_open(saturday)
    assert next_open.weekday() == 0  # Monday
    assert next_open.hour == 9 and next_open.minute == 30
