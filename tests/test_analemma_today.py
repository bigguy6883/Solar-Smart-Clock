"""Today's analemma numbers: solar noon, average noon, noon height, year's range."""

import datetime
from unittest.mock import MagicMock
from zoneinfo import ZoneInfo

import pytest

from solar_clock.data import LunarProvider, SolarProvider
from solar_clock.data.analemma_today import analemma_today
from solar_clock.data.lunar import AnalemmaPoint

NY = ZoneInfo("America/New_York")


@pytest.fixture(scope="module")
def providers():
    """Real providers at a round location 9° west of Eastern Time's meridian."""
    solar = SolarProvider("Test", "Test", "America/New_York", 35.0, -84.0)
    lunar = LunarProvider(35.0, -84.0, "America/New_York")
    return solar, lunar


def test_winter_day(providers):
    today = analemma_today(*providers, datetime.date(2026, 12, 7))
    assert today is not None
    assert 8.2 < today.equation_of_time < 9  # early December: sun ~8.6 min early
    # 84°W is 9° west of EST's 75°W meridian: average noon is 36 min after 12:00.
    assert today.average_noon == datetime.datetime(2026, 12, 7, 12, 36, tzinfo=NY)
    # The sun runs that early: solar noon is the equation of time before it.
    gap = (today.average_noon - today.solar_noon).total_seconds() / 60
    assert abs(gap - today.equation_of_time) < 0.5
    assert 32 < today.noon_elevation < 33  # 90 - 35 - 22.6° declination
    assert 31 < today.year_low < 32  # 90 - 35 - 23.4
    assert 78 < today.year_high < 79  # 90 - 35 + 23.4


def test_summer_time_moves_average_noon_an_hour(providers):
    today = analemma_today(*providers, datetime.date(2026, 6, 21))
    assert today is not None
    assert today.average_noon == datetime.datetime(2026, 6, 21, 13, 36, tzinfo=NY)


def test_average_noon_is_the_same_clock_time_all_year(providers):
    days = [
        datetime.date(2026, 1, 1) + datetime.timedelta(days=d) for d in range(0, 365, 9)
    ]
    times = {
        analemma_today(*providers, day).average_noon.replace(tzinfo=None).time()
        for day in days
        if not 3 <= day.month <= 11  # standard time only
    }
    assert times == {datetime.time(12, 36)}


def _mocks(missing: str):
    solar = MagicMock()
    solar.location.longitude = -84.0
    solar.tz = NY
    solar.get_sun_times.return_value = MagicMock(
        noon=datetime.datetime(2026, 12, 7, 12, 28, tzinfo=NY)
    )
    solar.get_solar_position.return_value = MagicMock(elevation=32.4)
    lunar = MagicMock()
    lunar.available = True
    lunar.get_equation_of_time.return_value = 8.1
    lunar.get_analemma_data.return_value = [
        AnalemmaPoint(
            elevation=31.6, equation_of_time=0.0, date=datetime.date(2026, 12, 24)
        ),
        AnalemmaPoint(
            elevation=78.4, equation_of_time=-1.0, date=datetime.date(2026, 6, 18)
        ),
    ]
    if missing == "sun_times":
        solar.get_sun_times.return_value = None
    elif missing == "equation_of_time":
        lunar.get_equation_of_time.return_value = None
    elif missing == "points":
        lunar.get_analemma_data.return_value = []
    elif missing == "position":
        solar.get_solar_position.return_value = None
    elif missing == "unavailable":
        lunar.available = False
    return solar, lunar


def test_mocks_with_nothing_missing_give_numbers():
    today = analemma_today(*_mocks("nothing"), datetime.date(2026, 12, 7))
    assert today is not None
    assert (today.year_low, today.year_high) == (31.6, 78.4)
    assert today.noon_elevation == 32.4


@pytest.mark.parametrize(
    "missing", ["sun_times", "equation_of_time", "points", "position", "unavailable"]
)
def test_missing_data_gives_none(missing):
    assert analemma_today(*_mocks(missing), datetime.date(2026, 12, 7)) is None
