import { test } from "node:test";
import assert from "node:assert/strict";

import { offsetLabel, render } from "../../solar_clock/web/js/views/analemma.js";
import { NOW, assertShows, samplePage } from "./fixtures.mjs";

const count = (html, piece) => html.split(piece).length - 1;

test("analemma view matches the TFT's text", () => {
  const html = render(samplePage(), NOW);
  assertShows(html, [
    "Analemma", ">Summer<", ">winter<", ">early<", ">late<", "Today", "Sun is", "12.7 min",
    '<span class="secondary">early</span>', "Sun path", ">low<", "31.4° S",
    "Legend:", "Sp", "Su", "Fa", "Wi",
  ]);
  assert.equal(count(html, 'r="2"'), 53); // one dot per weekly sample
  assert.equal(count(html, 'r="6"'), 1); // and today's
});

test("a slow sun reads late, and a sun above 45° reads high", () => {
  const data = samplePage();
  data.charts.analemma.equation_of_time = -3.57;
  data.sun.position.elevation = 61.04;
  assertShows(render(data, NOW), ["3.6 min", '<span class="secondary">late</span>', ">high<", "61.0° S"]);
});

test("dots are placed and coloured by the TFT's rules", () => {
  const data = samplePage();
  data.charts.analemma.points = [
    { date: "2026-01-08", elevation: 31.5, equation_of_time: -6 },
    { date: "2026-04-09", elevation: 55, equation_of_time: 0 },
    { date: "2026-07-02", elevation: 78.5, equation_of_time: -15 },
    { date: "2026-10-08", elevation: 55, equation_of_time: 15 },
  ];
  assertShows(render(data, NOW), [
    '<circle cx="100" cy="180" r="2" style="fill:var(--accent-cool)"/>',
    '<circle cx="120" cy="95" r="2" style="fill:var(--accent-green)"/>',
    '<circle cx="70" cy="10" r="2" style="fill:var(--accent-sun)"/>',
    '<circle cx="170" cy="95" r="2" style="fill:var(--accent-warm)"/>',
  ]);
});

test("seasons turn at the solstices and equinoxes, not at month ends", () => {
  const data = samplePage();
  data.charts.analemma.points = [
    { date: "2026-03-19", elevation: 55, equation_of_time: -6 },
    { date: "2026-03-20", elevation: 55, equation_of_time: -3 },
    { date: "2026-12-05", elevation: 55, equation_of_time: 3 },
    { date: "2026-12-21", elevation: 55, equation_of_time: 6 },
  ];
  assertShows(render(data, NOW), [
    '<circle cx="100" cy="95" r="2" style="fill:var(--accent-cool)"/>',
    '<circle cx="110" cy="95" r="2" style="fill:var(--accent-green)"/>',
    '<circle cx="130" cy="95" r="2" style="fill:var(--accent-warm)"/>',
    '<circle cx="140" cy="95" r="2" style="fill:var(--accent-cool)"/>',
  ]);
});

test("today's ring sits at today's offset and noon height, with its offset drawn", () => {
  // Sample: 12.73 min early, noon sun at 43.6°.
  const html = render(samplePage(), NOW);
  assertShows(html, [
    '<line class="offset" x1="162.4" y1="136.2" x2="120" y2="136.2" style="stroke:var(--accent-sun)"/>',
    '<circle cx="162.4" cy="136.2" r="6" style="fill:var(--text-primary);stroke:var(--accent-sun)"/>',
    ">13 min<",
  ]);
});

test("an on-time sun gets its ring but no offset line or label", () => {
  const data = samplePage();
  data.charts.analemma.equation_of_time = 0.4;
  const html = render(data, NOW);
  assert.equal(count(html, 'r="6"'), 1);
  assert.ok(!html.includes('class="offset"'));
  assert.ok(!html.includes(">0 min<"));
});

test("the offset label is whole minutes, half to even like the TFT", () => {
  assert.equal(offsetLabel(8.13), "8 min");
  assert.equal(offsetLabel(8.5), "8 min");
  assert.equal(offsetLabel(9.5), "10 min");
  assert.equal(offsetLabel(-3.6), "4 min");
  assert.equal(offsetLabel(0.4), null);
});

test("without today's numbers there is no ring", () => {
  const data = samplePage();
  data.charts.analemma.today = null;
  const html = render(data, NOW);
  assert.equal(count(html, 'r="6"'), 0);
  assert.ok(!html.includes('class="offset"'));
  assert.ok(!html.includes("undefined"));
});

test("the side labels match the sky: late on the left, early on the right", () => {
  assertShows(render(samplePage(), NOW), [
    '<text x="5" y="111">late</text>',
    '<text x="235" y="111" text-anchor="end">early</text>',
  ]);
});

test("the axes say what they are", () => {
  assertShows(render(samplePage(), NOW), [">on time<", ">55°<"]);
});

test("'55°' sits in the corner below and left of the crossing", () => {
  assertShows(render(samplePage(), NOW), ['<text x="117" y="98" text-anchor="end" dominant-baseline="hanging">55°</text>']);
});

test("'on time' sits in the lower loop, halfway down the axis below the crossing", () => {
  const data = samplePage();
  data.charts.analemma.points = [
    { date: "2026-06-18", elevation: 77, equation_of_time: 0 },
    { date: "2026-12-24", elevation: 33, equation_of_time: 0 }, // axis ends at 180
  ];
  assertShows(render(data, NOW), ['<text x="123" y="137.5" dominant-baseline="middle">on time</text>']);
});

test("in the narrow upper loop the offset label goes outside the ring", () => {
  const data = samplePage();
  data.charts.analemma.equation_of_time = -1.8; // late: left of the axis
  data.charts.analemma.today.noon_elevation = 78.7; // y 9.3
  assertShows(render(data, NOW), ['<text x="105" y="9.3" text-anchor="end" dominant-baseline="middle" style="fill:var(--text-secondary)">2 min</text>']);
  data.charts.analemma.equation_of_time = 3; // early: right of the axis, x 130
  assertShows(render(data, NOW), ['<text x="139" y="9.3" dominant-baseline="middle" style="fill:var(--text-secondary)">3 min</text>']);
});

test("in the wide lower loop the offset label runs from the axis along the line", () => {
  // Sample: ring at (162.4, 136.2), below the crossing and right of the axis.
  const data = samplePage();
  assertShows(render(data, NOW), ['<text x="123" y="130.2" style="fill:var(--text-secondary)">13 min</text>']);
  data.charts.analemma.equation_of_time = -6; // late: left of the axis
  assertShows(render(data, NOW), ['<text x="117" y="130.2" text-anchor="end" style="fill:var(--text-secondary)">6 min</text>']);
});

test("while the charts load it draws bare axes; without analemma data it says so", () => {
  const loading = samplePage();
  loading.charts = null;
  const bare = render(loading, NOW);
  assertShows(bare, [">Summer<", '<line class="axis"', "Today", "Sun path", "31.4° S"]);
  assert.ok(!bare.includes("Data unavailable"));
  assert.ok(!bare.includes("Sun is"));
  assert.equal(count(bare, "<circle"), 0);

  const unavailable = samplePage();
  unavailable.charts.analemma = null;
  assertShows(render(unavailable, NOW), ["Data unavailable"]);
});

test("without sun data the Sun path box is empty", () => {
  const data = samplePage();
  data.sun = null;
  const html = render(data, NOW);
  assertShows(html, ["Sun path", "12.7 min"]);
  assert.ok(!html.includes("° S"));
});

test("the season labels move out of the way of a figure that reaches them", () => {
  const data = samplePage();
  data.charts.analemma.points = [
    { date: "2026-06-18", elevation: 88, equation_of_time: 0 }, // the tropics: far above the axis
    { date: "2026-12-24", elevation: 25.9, equation_of_time: 0 }, // 40°N in winter: below it
  ];
  assertShows(render(data, NOW), [
    'viewBox="0 -45 240 268"',
    '<text x="120" y="-35" text-anchor="middle" style="fill:var(--accent-sun)">Summer</text>',
    '<text x="120" y="217" text-anchor="middle" style="fill:var(--accent-cool)">winter</text>',
  ]);
});

test("a figure that fits leaves the labels where the TFT has them", () => {
  const fits = [
    'viewBox="0 0 240 212"',
    '<text x="120" y="10" text-anchor="middle" style="fill:var(--accent-sun)">Summer</text>',
    '<text x="120" y="206" text-anchor="middle" style="fill:var(--accent-cool)">winter</text>',
  ];
  const data = samplePage();
  data.charts.analemma.points = [
    { date: "2026-06-18", elevation: 70, equation_of_time: 0 },
    { date: "2026-12-24", elevation: 40, equation_of_time: 0 },
  ];
  assertShows(render(data, NOW), fits);
  data.charts = null; // still loading: nothing to dodge
  assertShows(render(data, NOW), fits);
});

test("the vertical axis is centred where the figure is", () => {
  // The dots' scale gives 170 units to the figure's 47°, so half goes each way.
  const axis = '<line class="axis" x1="120" y1="10" x2="120" y2="180"/>';
  const data = samplePage();
  data.charts.analemma.points = [
    { date: "2026-06-18", elevation: 77, equation_of_time: 0 }, // y 15.4
    { date: "2026-12-24", elevation: 33, equation_of_time: 0 }, // y 174.6
  ];
  assertShows(render(data, NOW), [axis]);
  data.charts = null; // still loading: no dots
  assertShows(render(data, NOW), [axis]);
});

test("the vertical axis reaches past any dot outside it, by a dot's radius", () => {
  const data = samplePage();
  data.charts.analemma.points = [
    { date: "2026-06-18", elevation: 78.72, equation_of_time: -1.15 }, // the year's highest: y 9.2
    { date: "2026-12-24", elevation: 25.9, equation_of_time: 0 }, // y 200.3
  ];
  assertShows(render(data, NOW), ['<line class="axis" x1="120" y1="7.2" x2="120" y2="202.3"/>']);
});

test("the boxes give today's solar noon, average noon and noon height", () => {
  assertShows(render(samplePage(), NOW), ["Noon 12:45 (avg 12:57)", "Noon 43.6° · year 26–73°"]);
});

test("without today's numbers the boxes leave the noon lines out", () => {
  const data = samplePage();
  data.charts.analemma.today = null;
  const html = render(data, NOW);
  assert.ok(!html.includes("Noon "));
  assert.ok(!html.includes("undefined"));
});
