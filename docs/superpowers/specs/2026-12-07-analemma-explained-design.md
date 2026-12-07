# Analemma view: explain the axes and today's offset

Date: 2026-12-07 · Size: small change · Applies to: the clock's TFT view and the web page

## Why

Peter wants the Analemma view to explain itself: what the middle of the
chart means, and what today's "minutes early/late" actually is. What it
shows must match what someone sees in the sky.

## What changes

1. **Side labels swapped.** Left reads "Sun late", right reads "Sun early".
   The dots are already plotted the way the sky looks (facing south at
   average noon, an early sun has already crossed and sits to the right,
   west), so only the words move. This reverses the 2026-10-12 decision to
   keep the TFT's labels as they were.
2. **Axes say what they are.** "on time" beside the vertical line; "55°"
   beside the horizontal line. Both come from the constants the dots are
   plotted with (the 55° centre becomes a named constant), never typed in.
3. **Today's offset drawn on the chart.** A short horizontal line from
   today's ring to the vertical axis, labelled in whole minutes ("8 min").
   No line or label when it rounds to 0 min.
4. **Today box** gains "Noon 12:29 (avg 12:37)": today's solar noon, then
   the average solar noon (solar noon + today's equation of time), in the
   clock's `%-I:%M` style.
5. **Sun path box** gains "Noon 32.5° · year 32–79°": the sun's height at
   today's solar noon, then the lowest and highest of the year's weekly
   dots.

The vertical-axis change already on branch `analemma-axis-centred`
(axis centred on the crossing, stretched past any dot) goes in with this.

## Approaches

- **A, picked by Peter:** one Python helper works out today's solar noon,
  average noon, noon height and the year's range. The TFT view calls it;
  `/api/charts` sends its results in `analemma`, and the web page only
  formats them. One source of truth, no time-zone math in JavaScript.
- B (not picked): each screen works the numbers out itself, as the two
  analemma views do now. Less API change, but the math lives twice and can
  drift, as the season colours once did.

## Constraints

- TFT is 480×320; the diagram has 240 px. At the clock's latitude no new text
  may sit on the figure. Check by rendering the TFT view with this year's
  real data, and a static snapshot of the web view.
- Boxes may grow by about one line each; the legend moves down to fit
  above the nav bar.
- The other eight views and every other TFT pixel stay the same.
- `/api/charts` stays read-only and cached per local date; new fields are
  per-date values, so the cache still holds.
- Tests first; no magic numbers; push and deploy only on Peter's say-so.

## Non-goals

No tick marks, no labels on the 8's crossing points (ideas 2 and 3, not
chosen). No change to the scale, the weekly sampling or the season colours.

## My calls (for Peter to check)

- **Today's ring moves to today's exact spot** (today's equation of time
  and noon height) instead of the nearest weekly dot. Otherwise the ring
  sits on Dec 3's dot (9.8 min) while its line says 8 min.
- Minutes on the chart are rounded to whole numbers; the Today box keeps
  one decimal.
- The year's range is from the 53 weekly dots (within about 0.1° of the
  true solstice heights), shown as whole degrees.

## Left to the builder

Exact text positions, where the helper lives, the `/api/charts` field
names, and how the boxes and legend shift, all checked by the renders.
