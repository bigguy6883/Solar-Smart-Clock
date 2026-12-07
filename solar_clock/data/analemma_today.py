"""Today's numbers for the Analemma view, shared by the TFT and the web page."""

import datetime
from dataclasses import dataclass
from typing import Optional

from .lunar import LunarProvider
from .solar import SolarProvider


@dataclass(frozen=True)
class AnalemmaToday:
    """Where today sits on the analemma, and what that means on the clock."""

    equation_of_time: float  # Minutes, positive = sun early
    solar_noon: datetime.datetime  # Aware, the location's timezone
    average_noon: datetime.datetime  # Local mean noon: the same clock time all year
    noon_elevation: float  # Degrees, the sun at solar_noon
    year_low: float  # Lowest weekly analemma elevation
    year_high: float  # Highest weekly analemma elevation


def mean_noon(
    day: datetime.date, longitude: float, tz: datetime.tzinfo
) -> datetime.datetime:
    """Noon by the mean sun at a longitude: 12:00 UTC, 4 minutes later per degree west."""
    utc_noon = datetime.datetime(
        day.year, day.month, day.day, 12, tzinfo=datetime.timezone.utc
    )
    return (utc_noon - datetime.timedelta(minutes=4 * longitude)).astimezone(tz)


def analemma_today(
    solar: SolarProvider, lunar: LunarProvider, day: datetime.date
) -> Optional[AnalemmaToday]:
    """Today's analemma numbers, or None when any of them can't be worked out."""
    if not lunar.available:
        return None
    times = solar.get_sun_times(day)
    minutes = lunar.get_equation_of_time(day)
    elevations = [point.elevation for point in lunar.get_analemma_data()]
    if times is None or minutes is None or not elevations:
        return None
    position = solar.get_solar_position(times.noon)
    if position is None:
        return None
    return AnalemmaToday(
        equation_of_time=minutes,
        solar_noon=times.noon,
        average_noon=mean_noon(day, solar.location.longitude, solar.tz),
        noon_elevation=position.elevation,
        year_low=min(elevations),
        year_high=max(elevations),
    )
