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
  // No answer yet draws the bare axes; an answer without analemma data says so.
  const body = charts && !charts.analemma
    ? `<text class="chart-message" x="${CX}" y="${CY - 30}" text-anchor="middle">Data unavailable</text>`
    : dots(points, charts?.analemma?.seasons) + todayMark(charts?.analemma);
  // The TFT prints the season labels at fixed heights, where a figure that
  // reaches them is drawn over them. Here they move clear of it instead, and
  // the picture grows to fit.
  const heights = points.map((point) => yAt(point.elevation)).filter(Number.isFinite);
  const summerY = Math.min(10, Math.floor(Math.min(...heights)) - 10);
  const winterY = Math.max(206, Math.ceil(Math.max(...heights)) + 16);
  const top = summerY - 10;
  // The axis keeps its usual span, centred on the crossing, and reaches past
  // any dot beyond it.
  const axisTop = Math.min(CY - SCALE_Y / 2, ...heights.map((y) => y - DOT_R));
  const axisBottom = Math.max(CY + SCALE_Y / 2, ...heights.map((y) => y + DOT_R));
  return `<svg class="chart analemma-chart" viewBox="0 ${n(top)} 240 ${n(winterY + 6 - top)}" role="img" aria-label="Analemma: the noon sun through the year">
      <text x="${CX}" y="${n(summerY)}" text-anchor="middle" style="fill:var(--accent-sun)">Summer</text>
      <text x="${CX + LABEL_GAP}" y="${n((CY + axisBottom) / 2)}" dominant-baseline="middle">on time</text>
      <text x="${CX}" y="${n(winterY)}" text-anchor="middle" style="fill:var(--accent-cool)">winter</text>
      <text x="5" y="${CY - 4}">Sun</text><text x="5" y="${CY + 16}">late</text>
      <text x="235" y="${CY - 4}" text-anchor="end">Sun</text><text x="235" y="${CY + 16}" text-anchor="end">early</text>
      <text x="${CX - LABEL_GAP}" y="${CY + LABEL_GAP}" text-anchor="end" dominant-baseline="hanging">${ELEVATION_MID}°</text>
      <line class="axis" x1="${CX}" y1="${n(axisTop)}" x2="${CX}" y2="${n(axisBottom)}"/>
      <line class="axis" x1="30" y1="${CY}" x2="210" y2="${CY}"/>
      ${body}
    </svg>`;
}

function dots(points, seasons) {
  return points
    .map((point) => `<circle cx="${n(xAt(point.equation_of_time))}" cy="${n(yAt(point.elevation))}" r="${DOT_R}" style="fill:${seasonColor(point.date, seasons)}"/>`)
    .join("");
}

// Today's ring at today's own offset and noon height, with a line across to
// the axis labelled with the offset. In the wide lower loop the label runs
// from the axis along the top of the line; the narrow upper loop has no room,
// so there it goes outside the ring, away from the axis.
function todayMark(analemma) {
  const minutes = analemma?.equation_of_time;
  const elevation = analemma?.today?.noon_elevation;
  if (!Number.isFinite(minutes) || !Number.isFinite(elevation)) return "";
  const x = xAt(minutes);
  const y = yAt(elevation);
  const label = offsetLabel(minutes);
  const side = RING_R + LABEL_GAP;
  const place = y > CY
    ? `x="${x > CX ? CX + LABEL_GAP : CX - LABEL_GAP}" y="${n(y - RING_R)}"${x > CX ? "" : ' text-anchor="end"'}`
    : x > CX
      ? `x="${n(x + side)}" y="${n(y)}" dominant-baseline="middle"`
      : `x="${n(x - side)}" y="${n(y)}" text-anchor="end" dominant-baseline="middle"`;
  const offset = label === null
    ? ""
    : `<line class="offset" x1="${n(x)}" y1="${n(y)}" x2="${CX}" y2="${n(y)}" style="stroke:var(--accent-sun)"/>`
      + `<text ${place} style="fill:var(--text-secondary)">${label}</text>`;
  return `${offset}<circle cx="${n(x)}" cy="${n(y)}" r="${RING_R}" style="fill:var(--text-primary);stroke:var(--accent-sun)"/>`;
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
