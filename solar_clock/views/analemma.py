"""Analemma view - figure-8 sun position diagram."""

import datetime
from typing import Optional

from PIL import Image, ImageDraw

from ..data.analemma_today import AnalemmaToday, analemma_today
from ..data.lunar import SolsticeEquinox
from .base import BaseView, UPDATE_HOURLY, FontSize
from .colors import WHITE, ORANGE

DOT_RADIUS = 2  # Each weekly sample's dot, in pixels
RING_RADIUS = 6  # Today's ring, in pixels
LABEL_GAP = 3  # Between a label and the line it names, in pixels
ELEVATION_MID = 55  # Noon elevation at the crossing: mid-range for lat 35°N
ELEVATION_SPAN = 47  # Noon elevations the vertical scale spans (~32° to 79°)
MINUTES_SPAN = 15  # Equation-of-time minutes the horizontal scale spans


def season_of(day: datetime.date, dates: SolsticeEquinox) -> str:
    """The astronomical season of a day, turning at its year's solstices and equinoxes."""
    if dates.spring_equinox <= day < dates.summer_solstice:
        return "spring"
    if dates.summer_solstice <= day < dates.fall_equinox:
        return "summer"
    if dates.fall_equinox <= day < dates.winter_solstice:
        return "fall"
    return "winter"


def vertical_axis_span(
    center_y: int, half_height: int, dot_ys: list[int]
) -> tuple[int, int]:
    """Ends of the vertical axis: its usual span, stretched past any dot outside it."""
    top = min([center_y - half_height] + [y - DOT_RADIUS for y in dot_ys])
    bottom = max([center_y + half_height] + [y + DOT_RADIUS for y in dot_ys])
    return top, bottom


def dot_y(elevation: float, center_y: int, scale_y: int) -> int:
    """A noon elevation's height on the diagram."""
    return center_y - int((elevation - ELEVATION_MID) / ELEVATION_SPAN * scale_y)


def dot_x(minutes: float, center_x: int, scale_x: int) -> int:
    """An equation-of-time offset's place across the diagram (early is right)."""
    return center_x + int(minutes / MINUTES_SPAN * scale_x)


def noon_times_text(today: AnalemmaToday) -> str:
    """Today's solar noon and the average one, as clock times."""
    return f"Noon {today.solar_noon:%-I:%M} (avg {today.average_noon:%-I:%M})"


def noon_height_text(today: AnalemmaToday) -> str:
    """The noon sun's height today, against the year's range."""
    return (
        f"Noon {today.noon_elevation:.1f}° · "
        f"year {today.year_low:.0f}–{today.year_high:.0f}°"
    )


def offset_label(minutes: float) -> Optional[str]:
    """Today's offset in whole minutes, or None when that reads 0."""
    text = f"{abs(minutes):.0f} min"
    return None if text == "0 min" else text


class AnalemmaView(BaseView):
    """Analemma view showing figure-8 sun position pattern."""

    name = "analemma"
    title = "Analemma"
    update_interval = UPDATE_HOURLY

    def _season_colors(self, theme) -> dict[str, tuple[int, int, int]]:
        """Season colors from the current theme (readable on both backgrounds)."""
        return {
            "spring": theme.accent_green,
            "summer": theme.accent_sun,
            "fall": theme.accent_warm,
            "winter": theme.accent_cool,
        }

    def render_content(self, draw: ImageDraw.ImageDraw, image: Image.Image) -> None:
        """Render the analemma view content."""
        # Header
        draw.rectangle(((0, 0), (self.width, 35)), fill=ORANGE)
        font_title = self.get_bold_font(24)
        title_bbox = draw.textbbox((0, 0), "Analemma", font=font_title)
        title_width = title_bbox[2] - title_bbox[0]
        draw.text(
            ((self.width - title_width) // 2, 5),
            "Analemma",
            fill=WHITE,
            font=font_title,
        )

        # Analemma diagram (left side)
        today = self._today_numbers()
        self._render_analemma_diagram(draw, 45, today)

        # Info panel (right side)
        self._render_info_panel(draw, 45, today)

    def _today_numbers(self) -> Optional[AnalemmaToday]:
        """Today's solar noon, offset and noon height, if they can be worked out."""
        solar, lunar = self.providers.solar, self.providers.lunar
        if solar is None or lunar is None:
            return None
        return analemma_today(solar, lunar, datetime.date.today())

    def _render_analemma_diagram(
        self, draw: ImageDraw.ImageDraw, y: int, today: Optional[AnalemmaToday]
    ) -> None:
        """Render the figure-8 analemma pattern."""
        theme = self.get_theme()
        # Diagram area - figure-8 should be taller than wide
        center_x = 120
        center_y = y + 95
        scale_x = 50  # Horizontal scale (equation of time: ±15 min)
        scale_y = 170  # Vertical scale (elevation: ~32° to ~79°)

        lunar = self.providers.lunar
        available = lunar is not None and lunar.available
        points = lunar.get_analemma_data() if lunar is not None and available else []
        dot_ys = [dot_y(point.elevation, center_y, scale_y) for point in points]

        # scale_y spans the figure's full height, centred on center_y, so the
        # vertical axis reaches half of it either way, and further if a dot
        # lies beyond.
        top, bottom = vertical_axis_span(center_y, scale_y // 2, dot_ys)
        self._draw_axes(draw, y, center_x, center_y, (top, bottom))

        if lunar is None or not available:
            self.render_centered_message(draw, "Data unavailable")
            return

        if not points:
            return

        # Draw the figure-8 with seasonal colors
        seasons = self._season_colors(theme)
        dates = lunar.get_solstice_equinox(points[0].date.year)
        r = DOT_RADIUS
        for point, y_pos in zip(points, dot_ys):
            x = dot_x(point.equation_of_time, center_x, scale_x)
            color = seasons[season_of(point.date, dates)]
            draw.ellipse([(x - r, y_pos - r), (x + r, y_pos + r)], fill=color)

        if today is not None:
            ring = (
                dot_x(today.equation_of_time, center_x, scale_x),
                dot_y(today.noon_elevation, center_y, scale_y),
            )
            self._draw_today(draw, ring, today.equation_of_time, center_x, center_y)

    def _draw_axes(
        self,
        draw: ImageDraw.ImageDraw,
        y: int,
        center_x: int,
        center_y: int,
        vertical: tuple[int, int],
    ) -> None:
        """Both axes and their labels. Early is on the right, as in the sky."""
        theme = self.get_theme()
        font_tiny = self.get_font(FontSize.AXIS_LABEL)
        seasons = self._season_colors(theme)
        axis = theme.text_tertiary

        top, bottom = vertical
        draw.line([(center_x, top), (center_x, bottom)], fill=axis, width=1)
        draw.line([(30, center_y), (210, center_y)], fill=axis, width=1)

        draw.text((center_x - 15, y), "Summer", fill=seasons["summer"], font=font_tiny)
        # "on time" names the vertical axis inside the wide lower loop.
        draw.text(
            (center_x + LABEL_GAP, (center_y + bottom) // 2),
            "on time",
            fill=axis,
            font=font_tiny,
            anchor="lm",
        )
        draw.text(
            (center_x - 15, y + 195), "winter", fill=seasons["winter"], font=font_tiny
        )
        draw.text((5, center_y - 5), "Sun", fill=axis, font=font_tiny)
        draw.text((5, center_y + 8), "late", fill=axis, font=font_tiny)
        draw.text((200, center_y - 5), "Sun", fill=axis, font=font_tiny)
        draw.text((200, center_y + 8), "early", fill=axis, font=font_tiny)
        # The crossing is at 55° and on time; its lower-left corner is free.
        draw.text(
            (center_x - LABEL_GAP, center_y + LABEL_GAP),
            f"{ELEVATION_MID}°",
            fill=axis,
            font=font_tiny,
            anchor="ra",
        )

    def _draw_today(
        self,
        draw: ImageDraw.ImageDraw,
        ring: tuple[int, int],
        minutes: float,
        center_x: int,
        center_y: int,
    ) -> None:
        """Today's ring, and a line across to the axis labelled with its offset."""
        theme = self.get_theme()
        x, y_pos = ring
        label = offset_label(minutes)
        if label is not None:
            draw.line([(x, y_pos), (center_x, y_pos)], fill=theme.accent_sun, width=1)
            # In the wide lower loop the label runs from the axis along the top
            # of the line; the narrow upper loop has no room, so there it goes
            # outside the ring, away from the axis.
            if y_pos > center_y and x > center_x:
                xy, anchor = (center_x + LABEL_GAP, y_pos - RING_RADIUS), "ld"
            elif y_pos > center_y:
                xy, anchor = (center_x - LABEL_GAP, y_pos - RING_RADIUS), "rd"
            elif x > center_x:
                xy, anchor = (x + RING_RADIUS + LABEL_GAP, y_pos), "lm"
            else:
                xy, anchor = (x - RING_RADIUS - LABEL_GAP, y_pos), "rm"
            draw.text(
                xy,
                label,
                fill=theme.text_secondary,
                font=self.get_font(FontSize.AXIS_LABEL),
                anchor=anchor,
            )
        r = RING_RADIUS
        draw.ellipse(
            [(x - r, y_pos - r), (x + r, y_pos + r)],
            fill=theme.text_primary,
            outline=theme.accent_sun,
        )

    def _render_info_panel(
        self, draw: ImageDraw.ImageDraw, y: int, today: Optional[AnalemmaToday]
    ) -> None:
        """Render the info panel on the right side."""
        x = 250
        extra = 17  # Room each box gains for one 12 px line of today's noon
        today_bottom = y + 90 + extra
        self._render_today_box(draw, x, y, today_bottom, today)
        sun_top = today_bottom + 10
        sun_bottom = sun_top + 75 + extra
        self._render_sun_path_box(draw, x, sun_top, sun_bottom, today)
        self._render_legend(draw, x, sun_bottom + 10)

    def _render_today_box(
        self,
        draw: ImageDraw.ImageDraw,
        x: int,
        top: int,
        bottom: int,
        today: Optional[AnalemmaToday],
    ) -> None:
        """How early or late the sun is, and today's solar and average noon."""
        theme = self.get_theme()
        font = self.get_font(14)
        draw.rectangle(
            ((x, top), (self.width - 10, bottom)),
            fill=theme.background_panel,
            outline=theme.outline,
        )
        draw.text(
            (x + 10, top + 5),
            "Today",
            fill=theme.text_primary,
            font=self.get_bold_font(16),
        )

        if self.providers.lunar:
            eot = self.providers.lunar.get_equation_of_time()
            if eot:
                sign = "early" if eot > 0 else "late"
                draw.text(
                    (x + 10, top + 25), "Sun is", fill=theme.text_tertiary, font=font
                )
                draw.text(
                    (x + 10, top + 42),
                    f"{abs(eot):.1f} min",
                    fill=theme.accent_sun,
                    font=self.get_bold_font(24),
                )
                draw.text(
                    (x + 10, top + 70), sign, fill=theme.text_secondary, font=font
                )

        if today is not None:
            draw.text(
                (x + 10, top + 90),
                noon_times_text(today),
                fill=theme.text_secondary,
                font=self.get_font(12),
            )

    def _render_sun_path_box(
        self,
        draw: ImageDraw.ImageDraw,
        x: int,
        top: int,
        bottom: int,
        today: Optional[AnalemmaToday],
    ) -> None:
        """How high the sun is now, and at today's noon against the year's range."""
        theme = self.get_theme()
        draw.rectangle(
            ((x, top), (self.width - 10, bottom)),
            fill=theme.background_panel,
            outline=theme.outline,
        )
        draw.text(
            (x + 10, top + 5),
            "Sun path",
            fill=theme.text_primary,
            font=self.get_bold_font(16),
        )

        if self.providers.solar:
            pos = self.providers.solar.get_solar_position()
            if pos:
                height = "high" if pos.elevation > 45 else "low"
                draw.text(
                    (x + 10, top + 30),
                    height,
                    fill=theme.accent_sun,
                    font=self.get_bold_font(24),
                )
                draw.text(
                    (x + 10, top + 55),
                    f"{pos.elevation:.1f}° S",
                    fill=theme.text_secondary,
                    font=self.get_font(14),
                )

        if today is not None:
            draw.text(
                (x + 10, top + 75),
                noon_height_text(today),
                fill=theme.text_secondary,
                font=self.get_font(12),
            )

    def _render_legend(self, draw: ImageDraw.ImageDraw, x: int, top: int) -> None:
        """The season colours."""
        theme = self.get_theme()
        font_small = self.get_font(12)
        seasons = self._season_colors(theme)
        draw.text((x, top), "Legend:", fill=theme.text_tertiary, font=font_small)
        legend_items = [
            ("Sp", seasons["spring"]),
            ("Su", seasons["summer"]),
            ("Fa", seasons["fall"]),
            ("Wi", seasons["winter"]),
        ]
        legend_x = x + 50
        for label, color in legend_items:
            draw.ellipse([(legend_x, top + 3), (legend_x + 8, top + 11)], fill=color)
            draw.text(
                (legend_x + 12, top),
                label,
                fill=theme.text_secondary,
                font=font_small,
            )
            legend_x += 40
