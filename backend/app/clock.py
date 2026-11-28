"""Pakistan's date, whatever timezone the server runs in.

Weather is requested in Asia/Karachi time, so "today" must be Pakistan's today too. `date.today()` uses
the server's own clock: on a cloud server set to UTC it is still yesterday from 7 pm to midnight in
Pakistan, which mislabels today's weather row and points "irrigate today" at the wrong day.
"""
from datetime import date, datetime, timedelta, timezone

# Pakistan Standard Time: UTC+5 all year (no daylight saving), so no timezone database is needed
PKT = timezone(timedelta(hours=5), "PKT")


def today_pk(now: datetime | None = None) -> date:
    """Today's date in Pakistan. `now` (timezone-aware) is for tests."""
    return (now or datetime.now(timezone.utc)).astimezone(PKT).date()
