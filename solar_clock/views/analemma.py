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
HEADER_BOTTOM = 35  # The orange title bar's last row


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


Box = tuple[float, float, float, float]  # left, top, right, bottom
Color = tuple[int, int, int]


def overlap_area(a: Box, b: Box) -> float:
    """How much two boxes overlap (0 when they only touch)."""
    width = min(a[2], b[2]) - max(a[0], b[0])
    height = min(a[3], b[3]) - max(a[1], b[1])
    return width * height if width > 0 and height > 0 else 0.0


def least_crowded(boxes: list[Box], obstacles: list[Box]) -> int:
    """Index of the first box clear of every obstacle, else of the least crowded."""
    crowding = [sum(overlap_area(box, o) for o in obstacles) for box in boxes]
    clear = [i for i, amount in enumerate(crowding) if amount == 0]
    return clear[0] if clear else crowding.index(min(crowding))


def label_spots(
    ring: tuple[int, int], center_x: int
) -> list[tuple[tuple[int, int], str]]:
    """Where today's offset label may go, best first, as (xy, PIL anchor)."""
    x, y = ring
    side = 1 if x > center_x else -1
    near, far = ("l", "r") if side > 0 else ("r", "l")
    out = RING_RADIUS + LABEL_GAP
    return [
        ((center_x + side * LABEL_GAP, y - RING_RADIUS), near + "d"),  # on the line
        ((center_x + side * LABEL_GAP, y + RING_RADIUS), near + "a"),  # under it
        ((x + side * out, y), near + "m"),  # beyond the ring
        ((x + side * out, y - LABEL_GAP), near + "d"),  # beyond it, raised
        ((x + side * out, y + LABEL_GAP), near + "a"),  # beyond it, lowered
        ((x, y - out), "md"),  # above the ring
        ((x, y + out), "ma"),  # below the ring
        ((center_x - side * LABEL_GAP, y - RING_RADIUS), far + "d"),  # across the axis
        ((center_x - side * LABEL_GAP, y + RING_RADIUS), far + "a"),
    ]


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
        draw.rectangle(((0, 0), (self.width, HEADER_BOTTOM)), fill=ORANGE)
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
        dots = [
            (
                dot_x(point.equation_of_time, center_x, scale_x),
                dot_y(point.elevation, center_y, scale_y),
            )
            for point in points
        ]
        ring = None
        if today is not None and points:
            ring = (
                dot_x(today.equation_of_time, center_x, scale_x),
                dot_y(today.noon_elevation, center_y, scale_y),
            )
        r, rr = DOT_RADIUS, RING_RADIUS
        figure: list[Box] = [(x - r, y_pos - r, x + r, y_pos + r) for x, y_pos in dots]
        if ring is not None:
            figure.append((ring[0] - rr, ring[1] - rr, ring[0] + rr, ring[1] + rr))

        # scale_y spans the figure's full height, centred on center_y, so the
        # vertical axis reaches half of it either way, and further if a dot
        # lies beyond.
        top, bottom = vertical_axis_span(
            center_y, scale_y // 2, [y_pos for _, y_pos in dots]
        )
        taken = self._draw_axes(draw, center_x, center_y, (top, bottom))
        taken += self._draw_season_labels(draw, center_x, (top, bottom), figure, taken)

        if lunar is None or not available:
            self.render_centered_message(draw, "Data unavailable")
            return

        if not points:
            return

        # Draw the figure-8 with seasonal colors
        seasons = self._season_colors(theme)
        dates = lunar.get_solstice_equinox(points[0].date.year)
        for point, (x, y_pos) in zip(points, dots):
            color = seasons[season_of(point.date, dates)]
            draw.ellipse([(x - r, y_pos - r), (x + r, y_pos + r)], fill=color)
        taken += figure

        if today is not None and ring is not None:
            self._draw_today(draw, ring, today.equation_of_time, center_x, taken)

    def _draw_season_labels(
        self,
        draw: ImageDraw.ImageDraw,
        center_x: int,
        vertical: tuple[int, int],
        figure: list[Box],
        taken: list[Box],
    ) -> list[Box]:
        """ "Summer" above the figure and "winter" below it, clear of it.

        Each goes centred over the axis if there is room between the figure and
        the header (or the nav bar), else beside the end of the figure.
        """
        theme = self.get_theme()
        seasons = self._season_colors(theme)
        top = int(min([vertical[0]] + [box[1] for box in figure]))
        bottom = int(max([vertical[1]] + [box[3] for box in figure]))
        obstacles = (
            taken
            + figure
            + [
                (0, 0, self.width, HEADER_BOTTOM + 1),
                (0, self.content_height, self.width, self.height),
            ]
        )
        placed: list[Box] = []
        for text, edge, sign, row in (
            ("Summer", top, -1, "d"),
            ("winter", bottom, 1, "a"),
        ):
            # Dots within a label's height of this end of the figure.
            height = self._text_height(draw, text)
            band = [
                box for box in figure if abs(box[1 if sign < 0 else 3] - edge) < height
            ]
            left = int(min([box[0] for box in band], default=center_x))
            right = int(max([box[2] for box in band], default=center_x))
            beside = "a" if sign < 0 else "d"  # level with the end, growing inward
            spots = [
                ((center_x, edge + sign * LABEL_GAP), "m" + row),
                ((left - LABEL_GAP, edge), "r" + beside),
                ((right + LABEL_GAP, edge), "l" + beside),
            ]
            xy, anchor, box = self._place(draw, text, spots, obstacles + placed)
            draw.text(
                xy,
                text,
                fill=seasons[text.lower()],
                font=self.get_font(FontSize.AXIS_LABEL),
                anchor=anchor,
            )
            placed.append(box)
        return placed

    def _text_height(self, draw: ImageDraw.ImageDraw, text: str) -> int:
        """How tall a chart label's text is."""
        box = draw.textbbox((0, 0), text, font=self.get_font(FontSize.AXIS_LABEL))
        return int(box[3] - box[1])

    def _place(
        self,
        draw: ImageDraw.ImageDraw,
        text: str,
        spots: list[tuple[tuple[int, int], str]],
        obstacles: list[Box],
    ) -> tuple[tuple[int, int], str, Box]:
        """The first of the spots where a chart label is clear, else the least crowded."""
        font = self.get_font(FontSize.AXIS_LABEL)
        boxes: list[Box] = [
            draw.textbbox(xy, text, font=font, anchor=anchor) for xy, anchor in spots
        ]
        best = least_crowded(boxes, obstacles)
        return spots[best][0], spots[best][1], boxes[best]

    def _draw_axes(
        self,
        draw: ImageDraw.ImageDraw,
        center_x: int,
        center_y: int,
        vertical: tuple[int, int],
    ) -> list[Box]:
        """Both axes and their labels, returning the boxes they take up.

        Early is on the right, as in the sky.
        """
        theme = self.get_theme()
        font_tiny = self.get_font(FontSize.AXIS_LABEL)
        axis = theme.text_tertiary

        top, bottom = vertical
        draw.line([(center_x, top), (center_x, bottom)], fill=axis, width=1)
        draw.line([(30, center_y), (210, center_y)], fill=axis, width=1)
        taken: list[Box] = [
            (center_x, top, center_x + 1, bottom + 1),
            (30, center_y, 211, center_y + 1),
        ]

        labels: list[tuple[tuple[int, int], str, Color, str]] = [
            # "on time" names the vertical axis inside the wide lower loop.
            ((center_x + LABEL_GAP, (center_y + bottom) // 2), "on time", axis, "lm"),
            ((5, center_y - 5), "Sun", axis, "la"),
            ((5, center_y + 8), "late", axis, "la"),
            # The right-hand labels mirror the left ones about the vertical axis.
            ((2 * center_x - 5, center_y - 5), "Sun", axis, "ra"),
            ((2 * center_x - 5, center_y + 8), "early", axis, "ra"),
            # The crossing is at 55° and on time; its lower-left corner is free.
            (
                (center_x - LABEL_GAP, center_y + LABEL_GAP),
                f"{ELEVATION_MID}°",
                axis,
                "ra",
            ),
        ]
        for xy, text, fill, anchor in labels:
            draw.text(xy, text, fill=fill, font=font_tiny, anchor=anchor)
            taken.append(draw.textbbox(xy, text, font=font_tiny, anchor=anchor))
        return taken

    def _draw_today(
        self,
        draw: ImageDraw.ImageDraw,
        ring: tuple[int, int],
        minutes: float,
        center_x: int,
        taken: list[Box],
    ) -> None:
        """Today's ring, and a line across to the axis labelled with its offset.

        The label goes in the first of its spots clear of everything in taken.
        """
        theme = self.get_theme()
        x, y_pos = ring
        r = RING_RADIUS
        label = offset_label(minutes)
        if label is not None:
            draw.line([(x, y_pos), (center_x, y_pos)], fill=theme.accent_sun, width=1)
            line = (min(x, center_x), y_pos, max(x, center_x) + 1, y_pos + 1)
            obstacles = taken + [line, (x - r, y_pos - r, x + r, y_pos + r)]
            xy, anchor, _ = self._place(
                draw, label, label_spots(ring, center_x), obstacles
            )
            font = self.get_font(FontSize.AXIS_LABEL)
            draw.text(xy, label, fill=theme.text_secondary, font=font, anchor=anchor)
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
