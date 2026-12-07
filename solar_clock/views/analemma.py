"""Analemma view - figure-8 sun position diagram."""

import datetime
from PIL import Image, ImageDraw

from ..data.lunar import SolsticeEquinox
from .base import BaseView, UPDATE_HOURLY, FontSize
from .colors import WHITE, ORANGE

DOT_RADIUS = 2  # Each weekly sample's dot, in pixels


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
    # Centered on mid-elevation, ~55° for lat 35°N; range ~32° to 79° = 47° span
    return center_y - int((elevation - 55) / 47 * scale_y)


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
        self._render_analemma_diagram(draw, 45)

        # Info panel (right side)
        self._render_info_panel(draw, 45)

    def _render_analemma_diagram(self, draw: ImageDraw.ImageDraw, y: int) -> None:
        """Render the figure-8 analemma pattern."""
        theme = self.get_theme()
        # Diagram area - figure-8 should be taller than wide
        center_x = 120
        center_y = y + 95
        scale_x = 50  # Horizontal scale (equation of time: ±15 min)
        scale_y = 170  # Vertical scale (elevation: ~32° to ~79°)

        font_tiny = self.get_font(FontSize.AXIS_LABEL)
        seasons = self._season_colors(theme)

        # Axis labels
        draw.text((center_x - 15, y), "Summer", fill=seasons["summer"], font=font_tiny)
        draw.text(
            (center_x - 15, y + 195), "winter", fill=seasons["winter"], font=font_tiny
        )
        draw.text((5, center_y - 5), "Sun", fill=theme.text_tertiary, font=font_tiny)
        draw.text((5, center_y + 8), "early", fill=theme.text_tertiary, font=font_tiny)
        draw.text((200, center_y - 5), "Sun", fill=theme.text_tertiary, font=font_tiny)
        draw.text((200, center_y + 8), "late", fill=theme.text_tertiary, font=font_tiny)

        lunar = self.providers.lunar
        available = lunar is not None and lunar.available
        points = lunar.get_analemma_data() if lunar is not None and available else []
        dot_ys = [dot_y(point.elevation, center_y, scale_y) for point in points]

        # Draw axis lines. scale_y spans the figure's full height, centred on
        # center_y, so the vertical axis reaches half of it either way, and
        # further if a dot lies beyond.
        top, bottom = vertical_axis_span(center_y, scale_y // 2, dot_ys)
        draw.line(
            [(center_x, top), (center_x, bottom)], fill=theme.text_tertiary, width=1
        )
        draw.line([(30, center_y), (210, center_y)], fill=theme.text_tertiary, width=1)

        if lunar is None or not available:
            self.render_centered_message(draw, "Data unavailable")
            return

        if not points:
            return

        # Draw the figure-8 with seasonal colors
        today = datetime.date.today()
        today_point = None
        dates = lunar.get_solstice_equinox(points[0].date.year)

        for point, y_pos in zip(points, dot_ys):
            # Map equation of time (-15 to +15 min) to x
            x = center_x + int((point.equation_of_time / 15) * scale_x)

            color = seasons[season_of(point.date, dates)]

            # Draw point
            r = DOT_RADIUS
            draw.ellipse([(x - r, y_pos - r), (x + r, y_pos + r)], fill=color)

            # Check if this is close to today
            days_diff = abs((point.date - today).days)
            if days_diff < 7:
                today_point = (x, y_pos)

        # Highlight today's position
        if today_point:
            x, y_pos = today_point
            draw.ellipse(
                [(x - 6, y_pos - 6), (x + 6, y_pos + 6)],
                fill=theme.text_primary,
                outline=theme.accent_sun,
            )

    def _render_info_panel(self, draw: ImageDraw.ImageDraw, y: int) -> None:
        """Render the info panel on the right side."""
        theme = self.get_theme()
        font = self.get_font(14)
        font_large = self.get_bold_font(24)
        font_small = self.get_font(12)

        x = 250

        # Today box
        draw.rectangle(
            ((x, y), (self.width - 10, y + 90)),
            fill=theme.background_panel,
            outline=theme.outline,
        )
        draw.text(
            (x + 10, y + 5),
            "Today",
            fill=theme.text_primary,
            font=self.get_bold_font(16),
        )

        if self.providers.lunar:
            eot = self.providers.lunar.get_equation_of_time()
            if eot:
                sign = "early" if eot > 0 else "late"
                draw.text(
                    (x + 10, y + 25), "Sun is", fill=theme.text_tertiary, font=font
                )
                draw.text(
                    (x + 10, y + 42),
                    f"{abs(eot):.1f} min",
                    fill=theme.accent_sun,
                    font=font_large,
                )
                draw.text((x + 10, y + 70), sign, fill=theme.text_secondary, font=font)

        # Sun path info
        draw.rectangle(
            ((x, y + 100), (self.width - 10, y + 175)),
            fill=theme.background_panel,
            outline=theme.outline,
        )
        draw.text(
            (x + 10, y + 105),
            "Sun path",
            fill=theme.text_primary,
            font=self.get_bold_font(16),
        )

        if self.providers.solar:
            pos = self.providers.solar.get_solar_position()
            if pos:
                height = "high" if pos.elevation > 45 else "low"
                draw.text(
                    (x + 10, y + 130), height, fill=theme.accent_sun, font=font_large
                )
                draw.text(
                    (x + 10, y + 155),
                    f"{pos.elevation:.1f}° S",
                    fill=theme.text_secondary,
                    font=font,
                )

        # Season legend
        seasons = self._season_colors(theme)
        draw.text((x, y + 185), "Legend:", fill=theme.text_tertiary, font=font_small)
        legend_items = [
            ("Sp", seasons["spring"]),
            ("Su", seasons["summer"]),
            ("Fa", seasons["fall"]),
            ("Wi", seasons["winter"]),
        ]
        legend_x = x + 50
        for label, color in legend_items:
            draw.ellipse([(legend_x, y + 188), (legend_x + 8, y + 196)], fill=color)
            draw.text(
                (legend_x + 12, y + 185),
                label,
                fill=theme.text_secondary,
                font=font_small,
            )
            legend_x += 40
