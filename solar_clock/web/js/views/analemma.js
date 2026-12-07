// Analemma view: mirrors solar_clock/views/analemma.py.

import { fixed, time12Bare } from "../format.js";
import { n } from "../svg.js";
import { namedColors } from "../theme.js";

export const name = "analemma";
export const title = "Analemma";

// The TFT's diagram, in its own pixel coordinates: 15 minutes of equation of
// time is 50 units across, and 47° of noon elevation around 55° is 170 units.
const CX = 120;
const CY = 95;
const SCALE_X = 50;
const SCALE_Y = 170;
const MINUTES_SPAN = 15;
const ELEVATION_MID = 55;
const ELEVATION_SPAN = 47;
const DOT_R = 2;
const RING_R = 6;
const LABEL_GAP = 3;
// A season label's baseline sits this far above the figure, or below it
// (where the text itself hangs between).
const SEASON_ABOVE = 8;
const SEASON_BELOW = 14;
const FONT = 11; // .chart text's font-size, in chart units
const CHAR_W = 0.6 * FONT;
// Early is to the right, as in the sky: an early sun has already crossed south.
const xAt = (minutes) => CX + (minutes / MINUTES_SPAN) * SCALE_X;
const yAt = (elevation) => CY - ((elevation - ELEVATION_MID) / ELEVATION_SPAN) * SCALE_Y;

/** Today's offset in whole minutes (half to even, as on the TFT), or null at 0. */
export function offsetLabel(minutes) {
  const text = `${fixed(Math.abs(minutes), 0)} min`;
  return text === "0 min" ? null : text;
}

const SEASONS = [
  ["Sp", "spring", "var(--accent-green)"],
  ["Su", "summer", "var(--accent-sun)"],
  ["Fa", "fall", "var(--accent-warm)"],
  ["Wi", "winter", "var(--accent-cool)"],
];

// As on the TFT, seasons turn at the year's solstices and equinoxes. ISO dates
// compare correctly as strings.
function seasonColor(isoDay, seasons) {
  const { spring, summer, fall, winter } = seasons;
  const index = isoDay < spring ? 3 : isoDay < summer ? 0 : isoDay < fall ? 1 : isoDay < winter ? 2 : 3;
  return SEASONS[index][2];
}

export function render(data, now) {
  const colors = namedColors(data);
  const charts = data.charts;
  return `<header class="view-header" style="background:${colors.ORANGE}"><h2>Analemma</h2></header>
<div class="view-body">
  <div class="row wide">
    ${diagram(charts)}
    <div class="analemma-info">
      ${todayPanel(charts?.analemma, data.location.timezone)}
      ${sunPathPanel(data.sun?.position, charts?.analemma?.today)}
      ${legend()}
    </div>
  </div>
</div>`;
}

function diagram(charts) {
  const points = charts?.analemma?.points ?? [];
  // The TFT prints the season labels at fixed heights, where a figure that
  // reaches them is drawn over them. Here they move clear of it instead, and
  // the picture grows to fit.
  const heights = points.map((point) => yAt(point.elevation)).filter(Number.isFinite);
  // The figure's top and bottom edges, today's ring included.
  const ringY = points.length ? yAt(charts?.analemma?.today?.noon_elevation) : NaN;
  const ring = Number.isFinite(ringY) ? [ringY - RING_R, ringY + RING_R] : [];
  const tops = [...heights.map((y) => y - DOT_R), ...ring];
  const bottoms = [...heights.map((y) => y + DOT_R), ...ring];
  const summerY = Math.min(10, Math.floor(Math.min(...tops)) - SEASON_ABOVE);
  const winterY = Math.max(206, Math.ceil(Math.max(...bottoms)) + SEASON_BELOW);
  const top = summerY - 10;
  // The axis keeps its usual span, centred on the crossing, and reaches past
  // any dot beyond it.
  const axisTop = Math.min(CY - SCALE_Y / 2, ...heights.map((y) => y - DOT_R));
  const axisBottom = Math.max(CY + SCALE_Y / 2, ...heights.map((y) => y + DOT_R));
  const labels = axisLabels(summerY, winterY, axisBottom);
  const taken = [[CX, axisTop, CX + 1, axisBottom + 1], [30, CY, 211, CY + 1], ...labels.map(textBox)];
  // No answer yet draws the bare axes; an answer without analemma data says so.
  const body = charts && !charts.analemma
    ? `<text class="chart-message" x="${CX}" y="${CY - 30}" text-anchor="middle">Data unavailable</text>`
    : dots(points, charts?.analemma?.seasons, taken) + todayMark(charts?.analemma, taken);
  return `<svg class="chart analemma-chart" viewBox="0 ${n(top)} 240 ${n(winterY + 6 - top)}" role="img" aria-label="Analemma: the noon sun through the year">
      ${labels.map(textSvg).join("\n      ")}
      <line class="axis" x1="${CX}" y1="${n(axisTop)}" x2="${CX}" y2="${n(axisBottom)}"/>
      <line class="axis" x1="30" y1="${CY}" x2="210" y2="${CY}"/>
      ${body}
    </svg>`;
}

// The axes' labels. Early is on the right, as in the sky: an early sun has
// already crossed south.
function axisLabels(summerY, winterY, axisBottom) {
  return [
    { x: CX, y: summerY, text: "Summer", anchor: "middle", style: "fill:var(--accent-sun)" },
    // "on time" names the vertical axis inside the wide lower loop.
    { x: CX + LABEL_GAP, y: (CY + axisBottom) / 2, text: "on time", baseline: "middle" },
    { x: CX, y: winterY, text: "winter", anchor: "middle", style: "fill:var(--accent-cool)" },
    { x: 5, y: CY - 4, text: "Sun" },
    { x: 5, y: CY + 16, text: "late" },
    { x: 235, y: CY - 4, text: "Sun", anchor: "end" },
    { x: 235, y: CY + 16, text: "early", anchor: "end" },
    // The crossing is at 55° and on time; its lower-left corner is free.
    { x: CX - LABEL_GAP, y: CY + LABEL_GAP, text: `${ELEVATION_MID}°`, anchor: "end", baseline: "hanging" },
  ];
}

/** SVG for a label: { x, y, text, anchor?, baseline?, style? }. */
function textSvg({ x, y, text, anchor, baseline, style }) {
  const anchorAttr = anchor && anchor !== "start" ? ` text-anchor="${anchor}"` : "";
  const baselineAttr = baseline ? ` dominant-baseline="${baseline}"` : "";
  const styleAttr = style ? ` style="${style}"` : "";
  return `<text x="${n(x)}" y="${n(y)}"${anchorAttr}${baselineAttr}${styleAttr}>${text}</text>`;
}

/**
 * A label's box [left, top, right, bottom], estimated: the page can't measure
 * text before it is drawn. DejaVu Sans averages about 0.6 em a character; a
 * baseline label is measured from the baseline up, as these have no descenders.
 */
export function textBox({ x, y, text, anchor, baseline }) {
  const width = text.length * CHAR_W;
  const left = anchor === "end" ? x - width : anchor === "middle" ? x - width / 2 : x;
  if (baseline === "hanging") return [left, y, left + width, y + FONT];
  if (baseline === "middle") return [left, y - FONT / 2, left + width, y + FONT / 2];
  return [left, y - 0.8 * FONT, left + width, y];
}

function overlapArea(a, b) {
  const width = Math.min(a[2], b[2]) - Math.max(a[0], b[0]);
  const height = Math.min(a[3], b[3]) - Math.max(a[1], b[1]);
  return width > 0 && height > 0 ? width * height : 0;
}

/** Index of the first box clear of every obstacle, else of the least crowded. */
export function leastCrowded(boxes, obstacles) {
  const crowding = boxes.map((box) => obstacles.reduce((sum, o) => sum + overlapArea(box, o), 0));
  const clear = crowding.findIndex((amount) => amount === 0);
  return clear >= 0 ? clear : crowding.indexOf(Math.min(...crowding));
}

// Where today's offset label may go, best first (as on the TFT).
function labelSpots(x, y) {
  const side = x > CX ? 1 : -1;
  const [near, far] = side > 0 ? ["start", "end"] : ["end", "start"];
  const out = RING_R + LABEL_GAP;
  return [
    { x: CX + side * LABEL_GAP, y: y - RING_R, anchor: near }, // on the line
    { x: CX + side * LABEL_GAP, y: y + RING_R, anchor: near, baseline: "hanging" }, // under it
    { x: x + side * out, y, anchor: near, baseline: "middle" }, // beyond the ring
    { x: x + side * out, y: y - LABEL_GAP, anchor: near }, // beyond it, raised
    { x: x + side * out, y: y + LABEL_GAP, anchor: near, baseline: "hanging" }, // lowered
    { x, y: y - out, anchor: "middle" }, // above the ring
    { x, y: y + out, anchor: "middle", baseline: "hanging" }, // below the ring
    { x: CX - side * LABEL_GAP, y: y - RING_R, anchor: far }, // across the axis
    { x: CX - side * LABEL_GAP, y: y + RING_R, anchor: far, baseline: "hanging" },
  ];
}

function dots(points, seasons, taken) {
  return points
    .map((point) => {
      const x = xAt(point.equation_of_time);
      const y = yAt(point.elevation);
      taken.push([x - DOT_R, y - DOT_R, x + DOT_R, y + DOT_R]);
      return `<circle cx="${n(x)}" cy="${n(y)}" r="${DOT_R}" style="fill:${seasonColor(point.date, seasons)}"/>`;
    })
    .join("");
}

// Today's ring at today's own offset and noon height, with a line across to
// the axis labelled with the offset, in the first spot clear of everything.
function todayMark(analemma, taken) {
  const minutes = analemma?.equation_of_time;
  const elevation = analemma?.today?.noon_elevation;
  if (!Number.isFinite(minutes) || !Number.isFinite(elevation)) return "";
  const x = xAt(minutes);
  const y = yAt(elevation);
  const ring = `<circle cx="${n(x)}" cy="${n(y)}" r="${RING_R}" style="fill:var(--text-primary);stroke:var(--accent-sun)"/>`;
  const label = offsetLabel(minutes);
  if (label === null) return ring;
  const obstacles = [
    ...taken,
    [Math.min(x, CX), y, Math.max(x, CX) + 1, y + 1],
    [x - RING_R, y - RING_R, x + RING_R, y + RING_R],
  ];
  const spots = labelSpots(x, y).map((spot) => ({ ...spot, text: label, style: "fill:var(--text-secondary)" }));
  const spot = spots[leastCrowded(spots.map(textBox), obstacles)];
  return `<line class="offset" x1="${n(x)}" y1="${n(y)}" x2="${CX}" y2="${n(y)}" style="stroke:var(--accent-sun)"/>${textSvg(spot)}${ring}`;
}

function todayPanel(analemma, timeZone) {
  const minutes = analemma?.equation_of_time;
  const body = minutes
    ? `<span class="label">Sun is</span><span class="value big sun">${fixed(Math.abs(minutes), 1)} min</span><span class="secondary">${minutes > 0 ? "early" : "late"}</span>`
    : "";
  const today = analemma?.today;
  const noon = today
    ? `<span class="secondary small">Noon ${time12Bare(today.solar_noon, timeZone)} (avg ${time12Bare(today.average_noon, timeZone)})</span>`
    : "";
  return `<section class="panel boxed"><h3 class="panel-title">Today</h3>${body}${noon}</section>`;
}

function sunPathPanel(position, today) {
  const body = position
    ? `<span class="value big sun">${position.elevation > 45 ? "high" : "low"}</span><span class="secondary">${fixed(position.elevation, 1)}° S</span>`
    : "";
  const noon = today
    ? `<span class="secondary small">Noon ${fixed(today.noon_elevation, 1)}° · year ${fixed(today.year_low, 0)}–${fixed(today.year_high, 0)}°</span>`
    : "";
  return `<section class="panel boxed"><h3 class="panel-title">Sun path</h3>${body}${noon}</section>`;
}

function legend() {
  const items = SEASONS.map(
    ([label, , color]) => `<span class="legend-item"><span class="legend-dot" style="background:${color}"></span>${label}</span>`,
  ).join("");
  return `<p class="legend"><span class="label small">Legend:</span>${items}</p>`;
}
