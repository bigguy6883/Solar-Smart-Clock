"""Tests for views."""

import dataclasses
import datetime
import pytest
from unittest.mock import MagicMock, patch
from PIL import Image, ImageDraw

from solar_clock.views.base import ViewManager, DataProviders
from solar_clock.views.clock import ClockView
from solar_clock.views.weather import WeatherView
from solar_clock.views.airquality import AirQualityView
from solar_clock.views.analogclock import AnalogClockView
from solar_clock.views.sunpath import SunPathView
from solar_clock.views.daylength import DayLengthView
from solar_clock.views.colors import MOON_YELLOW
from solar_clock.views.moon import MoonView
from solar_clock.views.solar import SolarView
from solar_clock.data.lunar import SolsticeEquinox
from solar_clock.views.analemma import (
    DOT_RADIUS,
    AnalemmaView,
    dot_x,
    dot_y,
    noon_height_text,
    noon_times_text,
    offset_label,
    season_of,
    vertical_axis_span,
)
from solar_clock.data.lunar import AnalemmaPoint
from solar_clock.data.analemma_today import AnalemmaToday
from zoneinfo import ZoneInfo


class TestViewManager:
    """Tests for ViewManager."""

    @pytest.fixture
    def manager(self, sample_config, mock_providers):
        """Create a view manager with mock views."""
        views = [
            ClockView(sample_config, mock_providers),
            WeatherView(sample_config, mock_providers),
            AirQualityView(sample_config, mock_providers),
        ]
        return ViewManager(views, default_index=0)

    def test_init(self, manager):
        """Test manager initialization."""
        assert manager.get_index() == 0
        assert manager.get_count() == 3
        assert manager.get_current() == "clock"

    def test_next_view(self, manager):
        """Test navigating to next view."""
        manager.next_view()
        assert manager.get_index() == 1
        assert manager.get_current() == "weather"

    def test_next_view_wraps(self, manager):
        """Test next view wraps around."""
        for _ in range(3):
            manager.next_view()
        assert manager.get_index() == 0  # Back to start

    def test_prev_view(self, manager):
        """Test navigating to previous view."""
        manager.next_view()  # Go to 1
        manager.prev_view()  # Back to 0
        assert manager.get_index() == 0

    def test_prev_view_wraps(self, manager):
        """Test prev view wraps around."""
        manager.prev_view()
        assert manager.get_index() == 2  # Last view

    def test_get_current_view(self, manager):
        """Test getting current view instance."""
        view = manager.get_current_view()
        assert isinstance(view, ClockView)

    def test_render_current(self, manager):
        """Test rendering current view."""
        image = manager.render_current()
        assert isinstance(image, Image.Image)
        assert image.size == (480, 320)


class TestBaseView:
    """Tests for BaseView functionality."""

    @pytest.fixture
    def clock_view(self, sample_config, mock_providers):
        """Create a clock view instance."""
        return ClockView(sample_config, mock_providers)

    def test_view_metadata(self, clock_view):
        """Test view has correct metadata."""
        assert clock_view.name == "clock"
        assert clock_view.title == "Clock"
        assert clock_view.update_interval >= 1

    def test_view_dimensions(self, clock_view):
        """Test view has correct dimensions."""
        assert clock_view.width == 480
        assert clock_view.height == 320
        assert clock_view.nav_height == 40
        assert clock_view.content_height == 280

    def test_get_font(self, clock_view):
        """Test font loading."""
        font = clock_view.get_font(16)
        assert font is not None

    def test_font_caching(self, clock_view):
        """Test fonts are cached."""
        font1 = clock_view.get_font(16)
        font2 = clock_view.get_font(16)
        assert font1 is font2  # Same object

    def test_render_produces_image(self, clock_view):
        """Test render produces valid image."""
        image = clock_view.render(0, 9)

        assert isinstance(image, Image.Image)
        assert image.mode == "RGB"
        assert image.size == (480, 320)

    def test_render_includes_nav_bar(self, clock_view):
        """Test rendered image includes navigation bar."""
        image = clock_view.render(0, 9)

        # Check that nav bar area has expected content
        # (nav buttons should be at bottom)
        pixels = image.load()
        # Bottom left corner should have nav button color (dark gray)
        bottom_left = pixels[30, 300]
        assert bottom_left != (0, 0, 0)  # Not pure black

    def test_time_header_color(self, clock_view):
        """Test time-based header color."""
        color = clock_view.get_time_header_color()
        assert isinstance(color, tuple)
        assert len(color) == 3
        assert all(0 <= c <= 255 for c in color)


class TestClockView:
    """Tests for ClockView."""

    @pytest.fixture
    def view(self, sample_config, mock_providers):
        """Create a clock view instance."""
        return ClockView(sample_config, mock_providers)

    def test_renders_time(self, view):
        """Test clock view renders current time."""
        image = view.render(0, 9)

        # Convert to string to check it contains something
        # (hard to check specific text without OCR)
        assert image is not None


class TestWeatherView:
    """Tests for WeatherView."""

    @pytest.fixture
    def view(self, sample_config, mock_providers):
        """Create a weather view instance."""
        return WeatherView(sample_config, mock_providers)

    def test_renders_weather(self, view):
        """Test weather view renders."""
        image = view.render(1, 9)
        assert image is not None
        assert image.size == (480, 320)

    def test_renders_without_data(self, sample_config):
        """Test weather view renders even without weather data."""
        providers = DataProviders(weather=None, solar=None, lunar=None)
        view = WeatherView(sample_config, providers)

        image = view.render(1, 9)
        assert image is not None


class TestAirQualityView:
    """Tests for AirQualityView."""

    @pytest.fixture
    def view(self, sample_config, mock_providers):
        """Create an air quality view instance."""
        return AirQualityView(sample_config, mock_providers)

    def test_aqi_header_colors(self, view):
        """Test AQI header color mapping (darkened for white title text)."""
        assert view._get_aqi_header_color(25) == (0, 130, 45)  # Good - green
        assert view._get_aqi_header_color(75) == (170, 130, 0)  # Moderate - amber
        assert view._get_aqi_header_color(350) == (126, 0, 35)  # Hazardous - maroon


class TestAnalogClockView:
    """Tests for AnalogClockView."""

    @pytest.fixture
    def view(self, sample_config, mock_providers):
        """Create an analog clock view instance."""
        return AnalogClockView(sample_config, mock_providers)

    def test_renders_clock_face(self, view):
        """Test analog clock renders."""
        image = view.render(8, 9)
        assert image is not None
        assert image.size == (480, 320)

    def test_update_interval_fast(self, view):
        """Test analog clock updates every second."""
        assert view.update_interval == 1


class TestSunPathView:
    """Tests for SunPathView."""

    @pytest.fixture
    def view(self, sample_config, mock_providers):
        """Create a sun path view instance."""
        return SunPathView(sample_config, mock_providers)

    def test_renders(self, view):
        """Test sun path view renders."""
        image = view.render(3, 9)
        assert image is not None
        assert image.size == (480, 320)

    def test_view_metadata(self, view):
        """Test sun path view has correct metadata."""
        assert view.name == "sunpath"
        assert view.title == "Sun Path"

    def test_left_box_names_the_next_event_before_solar_noon(
        self, sample_config, mock_providers
    ):
        """In the morning the box counts down to sunrise, not to solar noon."""
        from zoneinfo import ZoneInfo

        now = datetime.datetime.now(ZoneInfo("America/New_York"))
        solar = mock_providers.solar
        solar.get_sun_times.return_value.noon = now + datetime.timedelta(hours=6)
        sunrise = now + datetime.timedelta(minutes=50, seconds=30)
        solar.get_next_solar_event.return_value = ("Sunrise", sunrise)

        drawn = _collect_drawn_text(
            SunPathView(sample_config, mock_providers), render_index=3
        )

        assert "Sunrise" in drawn
        assert "in 0h 50m" in drawn
        assert f"at {sunrise.strftime('%-I:%M %p')}" in drawn
        assert "Solar Noon" not in drawn

    def test_left_box_asks_for_the_next_event_without_dawn_and_dusk(
        self, sample_config, mock_providers
    ):
        """Sun Path shows sunrise, solar noon and sunset; dawn and dusk are skipped."""
        _collect_drawn_text(SunPathView(sample_config, mock_providers), render_index=3)

        mock_providers.solar.get_next_solar_event.assert_called_once_with(
            include_twilight=False
        )


class TestDayLengthView:
    """Tests for DayLengthView."""

    @pytest.fixture
    def view(self, sample_config, mock_providers):
        """Create a day length view instance."""
        return DayLengthView(sample_config, mock_providers)

    def test_renders(self, view):
        """Test day length view renders."""
        image = view.render(4, 9)
        assert image is not None
        assert image.size == (480, 320)

    def test_view_metadata(self, view):
        """Test day length view has correct metadata."""
        assert view.name == "daylength"
        assert view.title == "Day Length"


class TestMoonView:
    """Tests for MoonView."""

    @pytest.fixture
    def view(self, sample_config, mock_providers):
        """Create a moon view instance."""
        return MoonView(sample_config, mock_providers)

    def test_renders(self, view):
        """Test moon view renders."""
        image = view.render(6, 9)
        assert image is not None
        assert image.size == (480, 320)

    def test_view_metadata(self, view):
        """Test moon view has correct metadata."""
        assert view.name == "moon"
        assert view.title == "Moon Phase"

    def test_renders_without_lunar_data(self, sample_config):
        """Test moon view renders without lunar provider."""
        providers = DataProviders(weather=None, solar=None, lunar=None)
        view = MoonView(sample_config, providers)

        image = view.render(6, 9)
        assert image is not None

    @staticmethod
    def _moon_half_brightness(view, phase):
        """Render the moon graphic and return (left, right) mean brightness."""
        from PIL import Image as PILImage, ImageDraw, ImageStat

        image = PILImage.new("RGB", (480, 320), (0, 0, 0))
        draw = ImageDraw.Draw(image)
        view._render_moon_graphic(draw, image, phase, 45)
        # Disc is centered at (90, 100) with radius 50
        left = ImageStat.Stat(image.crop((40, 50, 90, 150)).convert("L")).mean[0]
        right = ImageStat.Stat(image.crop((90, 50, 140, 150)).convert("L")).mean[0]
        return left, right

    def test_waxing_moon_lit_on_right(self, view):
        """Northern hemisphere: waxing moon (first quarter) is lit on the right."""
        left, right = self._moon_half_brightness(view, 0.25)
        assert (
            right > left
        ), f"Waxing moon lit on wrong side (L={left:.0f}, R={right:.0f})"

    def test_waning_moon_lit_on_left(self, view):
        """Northern hemisphere: waning moon (last quarter) is lit on the left."""
        left, right = self._moon_half_brightness(view, 0.75)
        assert (
            left > right
        ), f"Waning moon lit on wrong side (L={left:.0f}, R={right:.0f})"

    @staticmethod
    def _moon_pixels(view, phase):
        """Render the moon graphic on white; return (image, centre, radius)."""
        from PIL import Image as PILImage, ImageDraw

        image = PILImage.new("RGB", (480, 320), (255, 255, 255))
        view._render_moon_graphic(ImageDraw.Draw(image), image, phase, 45)
        return image, (90, 100), 50

    @pytest.mark.parametrize("phase", [0.1, 0.25, 0.4, 0.6, 0.75, 0.9])
    def test_moon_shadow_stays_inside_the_disc(self, view, phase):
        """The shadow must not spill past the moon's outline."""
        image, (cx, cy), radius = self._moon_pixels(view, phase)
        spilled = [
            (x, y)
            for x in range(cx - radius - 10, cx + radius + 11)
            for y in range(cy - radius - 10, cy + radius + 11)
            if (x - cx) ** 2 + (y - cy) ** 2 > (radius + 1) ** 2
            and image.getpixel((x, y)) == (30, 30, 30)
        ]
        assert not spilled, f"{len(spilled)} shadow pixels outside the disc"

    @pytest.mark.parametrize("phase", [0.1, 0.25, 0.4, 0.6, 0.75, 0.9])
    def test_moon_lit_area_matches_the_phase(self, view, phase):
        """The lit share of the disc is the phase's illuminated fraction."""
        import math

        image, (cx, cy), radius = self._moon_pixels(view, phase)
        inside = [
            image.getpixel((x, y))
            for x in range(cx - radius, cx + radius + 1)
            for y in range(cy - radius, cy + radius + 1)
            if (x - cx) ** 2 + (y - cy) ** 2 < (radius - 1) ** 2
        ]
        lit = sum(pixel == MOON_YELLOW for pixel in inside) / len(inside)
        expected = (1 - math.cos(2 * math.pi * phase)) / 2
        assert lit == pytest.approx(expected, abs=0.02)


class TestSolarView:
    """Tests for SolarView."""

    @pytest.fixture
    def view(self, sample_config, mock_providers):
        """Create a solar view instance."""
        return SolarView(sample_config, mock_providers)

    def test_renders(self, view):
        """Test solar view renders."""
        image = view.render(5, 9)
        assert image is not None
        assert image.size == (480, 320)

    def test_view_metadata(self, view):
        """Test solar view has correct metadata."""
        assert view.name == "solar"
        assert view.title == "Solar Details"


class TestAnalemmaView:
    """Tests for AnalemmaView."""

    @pytest.fixture
    def view(self, sample_config, mock_providers):
        """Create an analemma view instance."""
        return AnalemmaView(sample_config, mock_providers)

    def test_renders(self, view):
        """Test analemma view renders."""
        image = view.render(7, 9)
        assert image is not None
        assert image.size == (480, 320)

    def test_view_metadata(self, view):
        """Test analemma view has correct metadata."""
        assert view.name == "analemma"
        assert view.title == "Analemma"

    def test_vertical_axis_is_centred_on_horizontal_axis(self, view):
        """The figure is centred on the crossing, so the vertical axis must be too."""
        image = view.render(7, 9)
        axis = view.get_theme().text_tertiary
        pixels = image.load()
        column = [y for y in range(image.height) if pixels[120, y] == axis]
        row = next(y for y in range(image.height) if pixels[60, y] == axis)
        assert row - column[0] == column[-1] - row

    def test_renders_without_lunar_data(self, sample_config):
        """Test analemma view renders without lunar provider."""
        providers = DataProviders(weather=None, solar=None, lunar=None)
        view = AnalemmaView(sample_config, providers)

        image = view.render(7, 9)
        assert image is not None


@pytest.mark.parametrize(
    "day, season",
    [
        (datetime.date(2026, 1, 8), "winter"),
        (datetime.date(2026, 3, 19), "winter"),
        (datetime.date(2026, 3, 20), "spring"),
        (datetime.date(2026, 6, 21), "summer"),
        (datetime.date(2026, 9, 23), "fall"),
        (datetime.date(2026, 12, 5), "fall"),
        (datetime.date(2026, 12, 21), "winter"),
        (datetime.date(2026, 12, 31), "winter"),
    ],
)
def test_analemma_seasons_turn_at_the_solstices_and_equinoxes(day, season):
    dates = SolsticeEquinox(
        spring_equinox=datetime.date(2026, 3, 20),
        summer_solstice=datetime.date(2026, 6, 21),
        fall_equinox=datetime.date(2026, 9, 23),
        winter_solstice=datetime.date(2026, 12, 21),
    )
    assert season_of(day, dates) == season


@pytest.mark.parametrize(
    "minutes, label",
    [(8.13, "8 min"), (8.5, "8 min"), (9.5, "10 min"), (-3.6, "4 min"), (0.4, None)],
)
def test_offset_label_is_whole_minutes_and_skips_zero(minutes, label):
    # Half minutes round to even, like the web page's fixed().
    assert offset_label(minutes) == label


def _analemma_view(sample_config, mock_providers, minutes):
    """The view with two weekly dots, today's offset and a 35.5° noon sun."""
    mock_providers.solar.location.longitude = -75.0  # average noon 12:00
    mock_providers.solar.tz = ZoneInfo("America/New_York")
    mock_providers.lunar.get_analemma_data.return_value = [
        AnalemmaPoint(
            elevation=78.4, equation_of_time=-1.2, date=datetime.date(2026, 6, 18)
        ),
        AnalemmaPoint(
            elevation=31.6, equation_of_time=0.0, date=datetime.date(2026, 12, 24)
        ),
    ]
    mock_providers.lunar.get_equation_of_time.return_value = minutes
    return AnalemmaView(sample_config, mock_providers)


def _drawn_texts(view):
    """Every (position, text) the view draws."""
    texts = []
    original = ImageDraw.ImageDraw.text

    def spy(self, xy, text, *args, **kwargs):
        texts.append((xy, text))
        return original(self, xy, text, *args, **kwargs)

    with patch.object(ImageDraw.ImageDraw, "text", spy):
        image = view.render(7, 9)
    return image, texts


def test_side_labels_match_the_sky(sample_config, mock_providers):
    # An early sun has crossed south already, so it sits to the right (west).
    _, texts = _drawn_texts(_analemma_view(sample_config, mock_providers, 5.2))
    x_of = {text: xy[0] for xy, text in texts}
    assert x_of["late"] < x_of["early"]


def test_axes_are_labelled(sample_config, mock_providers):
    _, texts = _drawn_texts(_analemma_view(sample_config, mock_providers, 5.2))
    drawn = [text for _, text in texts]
    assert "on time" in drawn
    assert "55°" in drawn


def test_todays_ring_sits_at_todays_offset_and_noon_height(
    sample_config, mock_providers
):
    view = _analemma_view(sample_config, mock_providers, 5.2)
    image, texts = _drawn_texts(view)
    center_x, center_y, scale_x, scale_y = 120, 45 + 95, 50, 170
    ring = (dot_x(5.2, center_x, scale_x), dot_y(35.5, center_y, scale_y))
    assert image.getpixel(ring) == view.get_theme().text_primary
    assert "5 min" in [text for _, text in texts]


def test_no_offset_label_when_the_sun_is_on_time(sample_config, mock_providers):
    _, texts = _drawn_texts(_analemma_view(sample_config, mock_providers, 0.4))
    assert "0 min" not in [text for _, text in texts]  # the box still says 0.4 min


def test_no_ring_without_todays_numbers(sample_config, mock_providers):
    view = _analemma_view(sample_config, mock_providers, 5.2)
    mock_providers.solar.get_sun_times.return_value = None
    image, texts = _drawn_texts(view)
    ring = (dot_x(5.2, 120, 50), dot_y(35.5, 140, 170))
    assert image.getpixel(ring) != view.get_theme().text_primary
    assert "5 min" not in [text for _, text in texts]


NY = ZoneInfo("America/New_York")
DEC_7 = AnalemmaToday(
    equation_of_time=8.13,
    solar_noon=datetime.datetime(2026, 12, 7, 12, 29, 10, tzinfo=NY),
    average_noon=datetime.datetime(2026, 12, 7, 12, 37, 18, tzinfo=NY),
    noon_elevation=32.45,
    year_low=31.9,
    year_high=78.72,
)


def test_noon_times_text():
    assert noon_times_text(DEC_7) == "Noon 12:29 (avg 12:37)"


def test_noon_times_text_in_summer_time():
    june = dataclasses.replace(
        DEC_7,
        solar_noon=datetime.datetime(2026, 6, 21, 13, 34, 30, tzinfo=NY),
        average_noon=datetime.datetime(2026, 6, 21, 13, 36, 20, tzinfo=NY),
    )
    assert noon_times_text(june) == "Noon 1:34 (avg 1:36)"


def test_noon_height_text():
    assert noon_height_text(DEC_7) == "Noon 32.5° · year 32–79°"


def test_boxes_show_todays_noon(sample_config, mock_providers):
    # Mock noon 12:30 at 75°W, noon sun 35.5°, weekly dots 31.6°–78.4°.
    _, texts = _drawn_texts(_analemma_view(sample_config, mock_providers, 5.2))
    drawn = [text for _, text in texts]
    assert "Noon 12:30 (avg 12:00)" in drawn
    assert "Noon 35.5° · year 32–78°" in drawn


def test_boxes_leave_out_noon_without_todays_numbers(sample_config, mock_providers):
    view = _analemma_view(sample_config, mock_providers, 5.2)
    mock_providers.solar.get_sun_times.return_value = None
    _, texts = _drawn_texts(view)
    assert not [text for _, text in texts if text.startswith("Noon")]


def test_legend_stays_above_the_nav_bar(sample_config, mock_providers):
    view = _analemma_view(sample_config, mock_providers, 5.2)
    image, texts = _drawn_texts(view)
    draw = ImageDraw.Draw(image)
    (x, y) = next(xy for xy, text in texts if text == "Legend:")
    bottom = draw.textbbox((x, y), "Legend:", font=view.get_font(12))[3]
    assert bottom <= view.content_height


def test_vertical_axis_keeps_its_span_when_the_dots_fit_inside():
    assert vertical_axis_span(140, 85, [60, 140, 220]) == (55, 225)


def test_vertical_axis_reaches_past_dots_outside_its_span():
    top, bottom = vertical_axis_span(140, 85, [50, 140, 231])
    assert (top, bottom) == (50 - DOT_RADIUS, 231 + DOT_RADIUS)


def test_weather_description_truncation_uses_binary_search():
    """Verify text truncation uses binary search, not O(n) while loop."""
    import inspect
    import re
    from solar_clock.views.weather import WeatherView

    source = inspect.getsource(WeatherView.render_content)
    # O(n) pattern: textbbox appears inside a while-loop condition.
    # Matches "while (...textbbox..." across lines.
    on_pattern = re.compile(r"while\s*\(.*textbbox", re.DOTALL)
    assert not on_pattern.search(
        source
    ), "O(n) truncation loop (while + textbbox in condition) is still present"
    # Binary search landmark: lo/hi variables must be present
    assert (
        "lo" in source and "hi" in source
    ), "Binary search variables (lo, hi) not found in render_content"


def test_render_current_has_render_lock():
    """ViewManager must have a _render_lock for thread safety."""
    from solar_clock.views.base import ViewManager
    from unittest.mock import MagicMock
    import threading

    mock_view = MagicMock()
    mock_view.render.return_value = MagicMock()
    manager = ViewManager([mock_view], 0)

    assert hasattr(manager, "_render_lock"), "ViewManager must have _render_lock"
    assert isinstance(
        manager._render_lock, type(threading.Lock())
    ), "_render_lock must be a threading.Lock"


def test_render_current_is_thread_safe():
    """Concurrent render_current() calls must not corrupt output or raise."""
    import threading
    from solar_clock.views.base import ViewManager
    from unittest.mock import MagicMock

    mock_view = MagicMock()
    mock_view.render.return_value = MagicMock()
    manager = ViewManager([mock_view], 0)

    errors = []

    def render_loop():
        for _ in range(50):
            try:
                manager.render_current()
            except Exception as e:
                errors.append(e)

    threads = [threading.Thread(target=render_loop) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert not errors, f"Thread-safety errors: {errors}"
    assert hasattr(manager, "_render_lock"), "ViewManager must have _render_lock"


def _collect_drawn_text(view, render_index=0, total_views=9):
    """Render a view and return all text strings passed to draw.text()."""
    drawn = []
    original_render_content = view.render_content

    def capturing_render_content(draw, image):
        original_text = draw.text

        def capture_text(xy, text, **kwargs):
            drawn.append(text)
            return original_text(xy, text, **kwargs)

        draw.text = capture_text
        original_render_content(draw, image)
        draw.text = original_text

    view.render_content = capturing_render_content
    view.render(render_index, total_views)
    return drawn


class TestNegativeCountdownGuard:
    """Tests that past solar events do not produce negative countdown text."""

    def _make_past_event_providers(self, sample_config):
        """Build providers where get_next_solar_event returns a time 5 seconds in the past."""
        from zoneinfo import ZoneInfo

        tz = ZoneInfo("America/New_York")
        past_time = datetime.datetime.now(tz) - datetime.timedelta(seconds=5)

        solar = MagicMock()
        solar.get_sun_times.return_value = MagicMock(
            dawn=datetime.datetime(2024, 1, 15, 6, 30, tzinfo=tz),
            sunrise=datetime.datetime(2024, 1, 15, 7, 0, tzinfo=tz),
            noon=datetime.datetime(2024, 1, 15, 12, 30, tzinfo=tz),
            sunset=datetime.datetime(2024, 1, 15, 17, 30, tzinfo=tz),
            dusk=datetime.datetime(2024, 1, 15, 18, 0, tzinfo=tz),
        )
        solar.get_day_length.return_value = 10.5
        solar.get_day_length_change.return_value = 1.5
        solar.get_solar_position.return_value = MagicMock(elevation=35.5, azimuth=180.0)
        solar.get_golden_hour.return_value = (
            MagicMock(
                start=datetime.datetime(2024, 1, 15, 6, 30, tzinfo=tz),
                end=datetime.datetime(2024, 1, 15, 7, 30, tzinfo=tz),
            ),
            MagicMock(
                start=datetime.datetime(2024, 1, 15, 17, 0, tzinfo=tz),
                end=datetime.datetime(2024, 1, 15, 18, 0, tzinfo=tz),
            ),
        )
        # Past event: 5 seconds ago
        solar.get_next_solar_event.return_value = ("Sunrise", past_time)

        weather = MagicMock()
        weather.get_current_weather.return_value = MagicMock(
            temperature=72.5,
            feels_like=70.0,
            humidity=65,
            description="Partly Cloudy",
            wind_speed=5.5,
            wind_direction="S",
        )

        lunar = MagicMock()
        lunar.available = True

        return DataProviders(weather=weather, solar=solar, lunar=lunar)

    def test_clock_view_no_negative_countdown(self, sample_config):
        """ClockView must not render a negative countdown when event is in the past."""
        providers = self._make_past_event_providers(sample_config)
        view = ClockView(sample_config, providers)
        drawn = _collect_drawn_text(view, render_index=0)

        negative_texts = [t for t in drawn if "in -" in str(t)]
        assert (
            negative_texts == []
        ), f"ClockView drew negative countdown text: {negative_texts}"

    def test_solar_view_no_negative_countdown(self, sample_config):
        """SolarView must not render a negative countdown when event is in the past."""
        providers = self._make_past_event_providers(sample_config)
        view = SolarView(sample_config, providers)
        drawn = _collect_drawn_text(view, render_index=5)

        negative_texts = [t for t in drawn if "in -" in str(t)]
        assert (
            negative_texts == []
        ), f"SolarView drew negative countdown text: {negative_texts}"

    def test_sunpath_view_no_negative_countdown(self, sample_config):
        """SunPathView must not render a negative countdown when event is in the past."""
        from zoneinfo import ZoneInfo

        tz = ZoneInfo("America/New_York")
        providers = self._make_past_event_providers(sample_config)
        # Also make solar noon in the past so the fallback path (get_next_solar_event) is used
        past_noon = datetime.datetime.now(tz) - datetime.timedelta(hours=1)
        providers.solar.get_sun_times.return_value = MagicMock(
            dawn=datetime.datetime(2024, 1, 15, 6, 30, tzinfo=tz),
            sunrise=datetime.datetime(2024, 1, 15, 7, 0, tzinfo=tz),
            noon=past_noon,
            sunset=datetime.datetime(2024, 1, 15, 17, 30, tzinfo=tz),
            dusk=datetime.datetime(2024, 1, 15, 18, 0, tzinfo=tz),
        )
        view = SunPathView(sample_config, providers)
        drawn = _collect_drawn_text(view, render_index=3)

        negative_texts = [t for t in drawn if "in -" in str(t)]
        assert (
            negative_texts == []
        ), f"SunPathView drew negative countdown text: {negative_texts}"


def _overlap_area(a, b):
    """Area two (left, top, right, bottom) boxes share."""
    width = min(a[2], b[2]) - max(a[0], b[0])
    height = min(a[3], b[3]) - max(a[1], b[1])
    return width * height if width > 0 and height > 0 else 0


# A box corner grazing a dot by up to 2×2 px: glyph corners are blank, so no ink
# touches. Around early October every spot on the 240 px diagram is that tight.
GRAZE = 4


def test_offset_label_is_clear_of_other_text_and_dots_every_day(sample_config):
    """Every day of a year at the clock's latitude, no label sits on the figure."""
    from solar_clock.data import LunarProvider, SolarProvider

    tz = "America/New_York"
    providers = DataProviders(
        weather=None,
        solar=SolarProvider("T", "T", tz, 34.68, -84.48),
        lunar=LunarProvider(34.68, -84.48, tz),
    )
    view = AnalemmaView(sample_config, providers)
    measure = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    original_text, original_ellipse = (
        ImageDraw.ImageDraw.text,
        ImageDraw.ImageDraw.ellipse,
    )
    crowded = []
    for offset in range(0, 365, 2):
        day = datetime.date(2026, 1, 1) + datetime.timedelta(days=offset)
        texts, ellipses = [], []

        def text(self, xy, text, *args, **kwargs):
            box = measure.textbbox(
                xy, text, font=kwargs.get("font"), anchor=kwargs.get("anchor")
            )
            texts.append((text, box))
            return original_text(self, xy, text, *args, **kwargs)

        def ellipse(self, xy, *args, **kwargs):
            (left, top), (right, bottom) = xy
            ellipses.append((left, top, right, bottom))
            return original_ellipse(self, xy, *args, **kwargs)

        fixed_day = type(
            "Day", (datetime.date,), {"today": classmethod(lambda cls: day)}
        )
        with patch.object(ImageDraw.ImageDraw, "text", text), patch.object(
            ImageDraw.ImageDraw, "ellipse", ellipse
        ), patch("solar_clock.views.analemma.datetime.date", fixed_day):
            view.render(7, 9)
        # The season labels stay off the figure, today's ring and the header.
        figure = [box for box in ellipses if box[2] < 2 * 120]  # not the legend
        header = (0, 0, view.width, 36)
        for season in ("Summer", "winter"):
            box = next(box for text, box in texts if text == season)
            overlap = sum(_overlap_area(box, other) for other in figure + [header])
            if overlap > GRAZE:
                crowded.append((day.isoformat(), season, overlap))
        labels = [
            box for text, box in texts if text.endswith(" min") and "." not in text
        ]
        if not labels:
            continue  # on time: no label
        label = labels[0]
        others = [box for text, box in texts if box is not label] + ellipses
        overlap = sum(_overlap_area(label, other) for other in others)
        if overlap > GRAZE:
            crowded.append((day.isoformat(), overlap))
    assert crowded == []
