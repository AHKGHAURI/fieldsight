from datetime import date, datetime, timezone

from app.clock import today_pk


def test_evening_in_pakistan_is_already_the_next_day_in_pkt():
    # 20:30 UTC on 22 Nov = 01:30 on 23 Nov in Pakistan: a UTC server's date.today() would still say the 22nd
    assert today_pk(datetime(2026, 11, 22, 20, 30, tzinfo=timezone.utc)) == date(2026, 11, 23)


def test_daytime_same_date():
    assert today_pk(datetime(2026, 11, 22, 6, 0, tzinfo=timezone.utc)) == date(2026, 11, 22)


def test_midnight_boundary_is_19_utc():
    assert today_pk(datetime(2026, 11, 22, 18, 59, tzinfo=timezone.utc)) == date(2026, 11, 22)
    assert today_pk(datetime(2026, 11, 22, 19, 0, tzinfo=timezone.utc)) == date(2026, 11, 23)
