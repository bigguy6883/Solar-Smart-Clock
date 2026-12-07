# Analemma Explained Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The Analemma view (TFT and web page) labels its axes, shows today's offset on the chart, and gives today's solar/average noon and noon height, with the side labels matching the sky.

**Architecture:** One Python helper (`analemma_today`) works out today's numbers from the existing Solar/Lunar providers. The TFT view calls it directly; `WebDataService._analemma` sends its result as `analemma.today` in `/api/charts`; the JS twin only formats it.

**Tech Stack:** Python 3.10+ (PIL, astral, ephem), plain ES modules, pytest, `node --test`.

**Spec:** `docs/superpowers/specs/2026-12-07-analemma-explained-design.md`

## Global Constraints

- Branch `analemma-axis-centred`; commit locally only. No push, merge, restart or deploy without Peter's explicit say-so.
- No magic numbers: positions and values derive from named constants or data.
- Every TFT text/format change has the same change in `solar_clock/web/js/views/analemma.js` (repo CLAUDE.md).
- Other eight views and all TFT pixels outside the Analemma view unchanged.
- `/api/charts` stays read-only and cached per local date.
- Number formatting matches across screens: Python `f"{x:.Nf}"`, JS `fixed(x, N)` (both round half to even).
- Times in the clock's timezone: TFT `strftime("%-I:%M")`, JS `time12Bare(value, tz)`.
- Checks for every task: `./venv/bin/pytest tests/ -q`, `node --test tests/web/*.test.mjs`, `./venv/bin/black --check solar_clock tests`, `./venv/bin/flake8 solar_clock tests --max-line-length=100 --ignore=E501,W503`, `./venv/bin/mypy solar_clock --ignore-missing-imports --no-error-summary`.
- Commit messages: plain imperative sentence like the repo's log, ending with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Don't commit coordinates from `config.json`.

## Review Focus

1. Offset rounds to 0 min (e.g. equation of time 0.4): no offset line, no "0 min" label, on both screens.
2. Today's data missing (polar day/night, provider down, `analemma.today` null): ring, offset line and the new box lines are left out; nothing reads "None", "undefined" or "NaN".
3. Summer time: average noon is an hour later on the clock (≈1:36 PM EDT at 84°W), not 12:36.
4. Half-minute offsets (8.5): TFT and web print the same whole number.
5. New text must fit: legend stays above the 40 px nav bar (content height 280), and the "·" / "–" glyphs render in DejaVu Sans.

---

### Task 1: Commit the axis fix and the spec

**Files:** the working tree as it stands (`solar_clock/views/analemma.py`, `solar_clock/web/js/views/analemma.js`, `tests/test_views.py`, `tests/web/analemma.test.mjs`, the spec, this plan).

- [ ] **Step 1: Run the checks** (Global Constraints). Expected: all green (356 Python passed / 3 skipped, 92 JS at the time of writing).
- [ ] **Step 2: Commit** the code + tests as "Keep the analemma's vertical axis around every dot", then spec + plan as "Plan the analemma's explanations".

### Task 2: `analemma_today` helper

**Files:**
- Create: `solar_clock/data/analemma_today.py`
- Test: `tests/test_analemma_today.py`

**Interfaces:**
- Produces:
  ```python
  @dataclass(frozen=True)
  class AnalemmaToday:
      equation_of_time: float           # minutes, positive = sun early
      solar_noon: datetime.datetime     # aware, the location's timezone
      average_noon: datetime.datetime   # solar_noon + equation_of_time minutes
      noon_elevation: float             # degrees, sun at solar_noon
      year_low: float                   # lowest weekly analemma elevation
      year_high: float                  # highest weekly analemma elevation

  def analemma_today(
      solar: SolarProvider, lunar: LunarProvider, day: datetime.date
  ) -> Optional[AnalemmaToday]
  ```
  Returns `None` when `lunar.available` is false, or any of `get_sun_times(day)`, `get_equation_of_time(day)`, `get_analemma_data()` (empty), `get_solar_position(noon)` gives nothing.

- [ ] **Step 1: Write the failing tests** with real providers at a round location (no personal coordinates): `SolarProvider("Test", "Test", "America/New_York", 35.0, -84.0)`, `LunarProvider(35.0, -84.0, "America/New_York")`.

```python
def test_winter_day():  # 2026-12-07
    today = analemma_today(solar, lunar, datetime.date(2026, 12, 7))
    assert 7.5 < today.equation_of_time < 8.7
    assert today.average_noon - today.solar_noon == datetime.timedelta(minutes=today.equation_of_time)
    # 84°W is 9° west of EST's meridian: average noon is 36 min after 12:00.
    assert abs(today.average_noon - datetime.datetime(2026, 12, 7, 12, 36, tzinfo=NY)) < datetime.timedelta(minutes=1)
    assert 32 < today.noon_elevation < 33
    assert 31 < today.year_low < 32 and 78 < today.year_high < 79

def test_summer_time_moves_average_noon_an_hour():  # 2026-06-21
    today = analemma_today(solar, lunar, datetime.date(2026, 6, 21))
    assert abs(today.average_noon - datetime.datetime(2026, 6, 21, 13, 36, tzinfo=NY)) < datetime.timedelta(minutes=1)

@pytest.mark.parametrize("missing", ["sun_times", "equation_of_time", "points", "position", "unavailable"])
def test_missing_data_gives_none(missing):
    # MagicMock providers where the named piece returns None / [] / available=False
    assert analemma_today(solar_mock, lunar_mock, datetime.date(2026, 12, 7)) is None
```

- [ ] **Step 2: Run** `./venv/bin/pytest tests/test_analemma_today.py -q`. Expected: FAIL (module not found).
- [ ] **Step 3: Implement** in `solar_clock/data/analemma_today.py`; export both names from `solar_clock/data/__init__.py`.
- [ ] **Step 4: Run** the checks. Expected: green.
- [ ] **Step 5: Commit** "Work out today's solar noon, average noon and noon height for the analemma".

### Task 3: `analemma.today` in `/api/charts`

**Files:**
- Modify: `solar_clock/web_api.py` (`_analemma`)
- Modify: `tests/web/fixtures.mjs` (sample `analemma.today`)
- Test: `tests/test_web_api.py::test_build_charts_is_json_with_every_section`

**Interfaces:**
- Consumes: `analemma_today(self._solar, self._lunar, today)` (Task 2).
- Produces: `analemma["today"]` = `{"solar_noon": iso, "average_noon": iso, "noon_elevation": round(x, 2), "year_low": round(x, 2), "year_high": round(x, 2)}` or `None`. `iso()` is the module's existing helper with `self._tz`. Existing `analemma["equation_of_time"]` stays as is.

- [ ] **Step 1: Extend the test** (charts pinned to 2026-10-08, New York sample config):

```python
today = analemma["today"]
assert set(today) == {"solar_noon", "average_noon", "noon_elevation", "year_low", "year_high"}
solar_noon = datetime.datetime.fromisoformat(today["solar_noon"])
average_noon = datetime.datetime.fromisoformat(today["average_noon"])
assert abs((average_noon - solar_noon).total_seconds() / 60 - analemma["equation_of_time"]) < 1 / 60
assert 43 < today["noon_elevation"] < 44.5  # New York, 8 Oct
assert today["year_low"] < today["noon_elevation"] < today["year_high"]
```
  And a test that `analemma["today"] is None` when `charts_service._solar.get_sun_times` returns `None`.
- [ ] **Step 2: Run** `./venv/bin/pytest tests/test_web_api.py -q`. Expected: FAIL (KeyError `today`).
- [ ] **Step 3: Implement** in `_analemma`. Add to the JS sample in `fixtures.mjs`: `today: { solar_noon: "2026-10-08T12:45:00-04:00", average_noon: "2026-10-08T12:57:44-04:00", noon_elevation: 43.6, year_low: 25.94, year_high: 72.66 }` (consistent with the sample's `equation_of_time` 12.73).
- [ ] **Step 4: Run** the checks. Expected: green.
- [ ] **Step 5: Commit** "Send today's analemma numbers with the web page's charts".

### Task 4: Diagram: sky-true labels, axis labels, today's ring and offset

**Files:**
- Modify: `solar_clock/views/analemma.py`, `solar_clock/web/js/views/analemma.js`
- Test: `tests/test_views.py`, `tests/web/analemma.test.mjs`

**Interfaces:**
- Consumes: `analemma_today` / `AnalemmaToday` (Task 2) on the TFT; `charts.analemma.today` + `charts.analemma.equation_of_time` (Task 3) on the web.
- Produces (Python, module level in `views/analemma.py`): `ELEVATION_MID = 55`, `ELEVATION_SPAN = 47` (used by `dot_y`), `dot_x(minutes: float, center_x: int, scale_x: int) -> int`, `offset_label(minutes: float) -> Optional[str]` returning `f"{abs(minutes):.0f} min"`, or `None` when that reads "0 min". JS: same constants and `offsetLabel(minutes)` returning `null` likewise.

Behaviour, both screens:
- Left label "Sun" / "late", right label "Sun" / "early" (swap the words only; positions stay).
- "on time" beside the vertical axis, "55°" (from `ELEVATION_MID`) beside the horizontal axis, placed off the figure at the clock's latitude (checked in Task 6).
- Today's ring at `(dot_x(today.equation_of_time), dot_y(today.noon_elevation))`; drawn only when today's numbers exist. The old "weekly sample within 7 days" rule goes.
- A horizontal line from the ring to the vertical axis, colour `accent_sun`, and the `offset_label` text beside it; neither when `offset_label` is `None`.

- [ ] **Step 1: Write failing tests.**
  Python: `offset_label(8.13) == "8 min"`, `offset_label(8.5) == "8 min"`, `offset_label(-3.6) == "4 min"`, `offset_label(0.4) is None`; a render test with `mock_providers` (its `get_equation_of_time` 5.2, `get_analemma_data` set to two real points) asserting the pixel at the ring centre is `theme.text_primary`.
  JS:
  ```js
  // sample: equation_of_time 12.73, today.noon_elevation 43.6
  assertShows(html, [">late<", ">early<", ">on time<", ">55°<", ">13 min<"]);
  assert.ok(html.indexOf(">late<") < html.indexOf(">early<")); // late is the left label
  assertShows(html, [`<circle cx="${n(120 + 12.73 / 15 * 50)}" cy="${n(95 - (43.6 - 55) / 47 * 170)}" r="6"`]);
  // equation_of_time 0.4 → no offset line or "0 min"; offsetLabel(8.5) === "8 min"
  // analemma.today null → no r="6", no "undefined"
  ```
  Update the existing "today's dot is the last sample less than a week away" test to the new rule (ring follows `today`), and the first test's ">early<"/">late<" expectations stay valid.
- [ ] **Step 2: Run** both suites. Expected: the new tests FAIL.
- [ ] **Step 3: Implement** on both screens. Keep `_render_analemma_diagram` under ~50 lines by moving today's ring + offset into `_draw_today(draw, today, center_x, center_y, scale_x, scale_y)`.
- [ ] **Step 4: Run** the checks. Expected: green.
- [ ] **Step 5: Commit** "Label the analemma's axes the way the sky shows them, and draw today's offset".

### Task 5: Today and Sun path boxes

**Files:**
- Modify: `solar_clock/views/analemma.py` (`_render_info_panel`), `solar_clock/web/js/views/analemma.js` (`todayPanel`, `sunPathPanel`, `render`)
- Test: `tests/test_views.py`, `tests/web/analemma.test.mjs`

**Interfaces:**
- Consumes: `AnalemmaToday` (Task 2), `charts.analemma.today` (Task 3).
- Produces: `noon_times_text(today: AnalemmaToday) -> str` → `f"Noon {solar_noon:%-I:%M} (avg {average_noon:%-I:%M})"`; `noon_height_text(today: AnalemmaToday) -> str` → `f"Noon {noon_elevation:.1f}° · year {year_low:.0f}–{year_high:.0f}°"`. JS twins with the same output using `time12Bare` and `fixed`.

Layout (TFT): Today box grows by one line for `noon_times_text`; Sun path box grows by one line for `noon_height_text`; legend moves down by the same total, staying inside content height 280. Neither line when today's numbers are missing.

- [ ] **Step 1: Write failing tests.**
  Python: `noon_times_text(AnalemmaToday(8.13, 12:29:10 EST, 12:37:18 EST, 32.45, 31.9, 78.72)) == "Noon 12:29 (avg 12:37)"`, `noon_height_text(same) == "Noon 32.5° · year 32–79°"`; summer value `average_noon` 13:36 EDT → "(avg 1:36)".
  JS: sample page shows `"Noon 12:45 (avg 12:57)"` and `"Noon 43.6° · year 26–73°"`; with `analemma.today = null` neither "Noon" line appears and no "undefined".
- [ ] **Step 2: Run** both suites. Expected: FAIL.
- [ ] **Step 3: Implement** on both screens.
- [ ] **Step 4: Run** the checks. Expected: green.
- [ ] **Step 5: Commit** "Show today's solar noon and noon height in the analemma's boxes".

### Task 6: Look at it

- [ ] **Step 1: Render the TFT view** with real data at the clock's latitude and longitude for today and for 2026-06-21 (`AnalemmaView(config, providers).render(7, 9)` with real `SolarProvider`/`LunarProvider`, saved under a git-ignored folder, e.g. `.superpowers/`). Read the PNGs. Expected: no new text on the figure; offset label readable; legend clear of the nav bar; "·", "–", "°" drawn.
- [ ] **Step 2: Web snapshot:** static HTML from `render()` + `style.css`, `chromium --headless=new --screenshot` (not the live page; it hangs headless on homelab). Same expectations at phone width (390 px).
- [ ] **Step 3: Fix** any overlap found (back to the owning task's test first), re-run the checks, commit.
- [ ] **Step 4: Report** to Peter with the images; ask before push/merge/deploy. README screenshot `screenshots/8_analemma.png` is refreshed from the real clock only after a deploy he approves.
