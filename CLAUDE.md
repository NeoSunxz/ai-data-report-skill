# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repository is

`ai-data-report-skill` is a **Claude Code plugin / agent skill**, not an application. It ships instructions plus one self-contained HTML renderer; there is no build step, no package manifest, no test suite and no dependencies. What users run is `skills/data-report/SKILL.md` read by an AI agent, which then produces a standalone HTML file from `skills/data-report/template.html`.

```
skills/data-report/SKILL.md        # the skill: instructions, DOC schema, chart selection rules
skills/data-report/template.html   # the renderer: CSS + Canvas 2D drawing code + page shell
examples/                          # generated demo pages (GitHub Pages) + PNG screenshots
.claude-plugin/{plugin,marketplace}.json  # plugin metadata; marketplace name "neosun-skills"
README.md / README.zh-CN.md        # user-facing docs, kept in sync with each other
```

The GitHub Pages site (Pages serves `main` from `/`) has two hand-written pages, `index.html` (English) and `zh/index.html` (Chinese), sharing `assets/site.css`, `assets/site.js` and self-hosted Latin subsets of Archivo and Instrument Serif Italic (`assets/fonts/`, OFL; no Google Fonts, which are blocked in mainland China). The look follows Hex (hex.tech): drafting-paper grid, frame lines down the page, a grotesque headline over a serif line (`.display .l1` / `.l2`; Chinese uses system Songti for `.l2`), pink buttons with corner rings, tinted mono `.tag`s. Every band is meant to fit one 16:9 screen (checked at 1366×768, 1440×810, 1920×1080): its tag, title and intro sit in a `header.head`, side by side on wide screens, and the band's main piece takes the height left (`.try-grid` height, `#outputs --sh`, the guardrails as 3×2 cards — all in the `min-width: 1021px` block at the end of `site.css`); on phones the headers shrink and the chart catalogue shows its chart before its buttons. After the hero comes a scroll story (`#story`): its title and a full-width workbench (`.bench`) share a pinned screen (`.pin`) while a tall track (`.strack`) scrolls past; the scroll position picks one of six steps (`setStep` in `site.js`). A rail of steps runs across the top, the agent's log on the left keeps every line it has written (`.lines p[data-s]`), and the pane on the right shows the work in three scenes: the spreadsheet with the question and the totals (1–3), the report being written — charts with their reasons first, then words and counting-up KPI (4–5) — and the four outputs edge to edge (6: the live report frame, slides and dashboard at 16:9, the phone image, a KPI card). Its row counts, totals, KPI, findings and charts come from the report example's DOC (`data-fill` templates in the HTML), so nothing in it is typed by hand. A `.sr` list carries the six steps for screen readers. Page text lives in the HTML; `site.js` only wires it up. Neither page embeds chart code or screenshots; everything on them is rendered live. `site.js` fetches the page's report example (`body[data-src]`), runs its `CHARTS_JS` block and reads its `DOC` for the "try a question" chart and the sentences marked `data-doc`; it reads the demo example's `DOC` (`body[data-demo]`) to draw the dashboard and the chart catalogue; and the report and slides previews are the real example pages in scaled-down iframes (`.frame[data-frame]`). So the site always shows the examples' current numbers. No element on the site may scroll on its own (`overflow: auto`): Windows draws visible scrollbars for those. `/` sends Chinese-language browsers to `/zh/` unless the visitor picked a language. Keep both pages' claims (chart count, install commands, outputs) in step with README and with each other. The PNGs in `examples/` are for the READMEs only — run `tools/screenshots.py` whenever the examples' numbers change.

Installed by users via `/plugin marketplace add NeoSunxz/ai-data-report-skill` + `/plugin install data-report@neosun-skills`, or `npx skills add NeoSunxz/ai-data-report-skill`. The examples under `examples/` are published at https://neosunxz.github.io/ai-data-report-skill/ — anything committed there is public.

## The `DOC` contract is the whole architecture

The agent never writes chart code. It fills in a single JavaScript object `DOC` and substitutes it for the one marker line in the template:

```
var DOC = {};      // line 117 — exactly one occurrence, and the only line an agent edits
```

`template.html` contains two separable pieces:

- **`/* ===== CHARTS_JS START ===== */` … `/* ===== CHARTS_JS END ===== */`** (lines ~119–2079) — a dependency-free Canvas 2D drawing library that exports `window.Charts`. It is meant to be copied verbatim into third-party HTML decks (SKILL.md §6), so it must stay self-contained, ES2017-only, and must not reference the page shell or `DOC`. Chart functions are registered in the `API` object near the end of the block: `bar, column, line, donut, stacked, waterfall, kpi, dumbbell, waffle, bullet, calendar, calendarMonths, imageCards, tileMap, scatter, radar, table, dashboard`, plus `palette`, `dashboardHeight`, `num`, `THEMES`, `parseDate`, `dateKey`. Every registered chart is wrapped to reset the hover hit-test array (`canvas.__hits`) per draw — preserve that wrapper when adding a kind.
- **The rest of the file** — page CSS, the `DOC`-driven page shell (`gallery()` for `charts`, `report()`, `slides()`), theme switching, hover tooltips, and print CSS. This part **must not be modified** by the skill at runtime; only `DOC` changes.

Three output modes: `charts` (gallery of downloadable PNG sizes), `report` (long page printing to A4), `slides` (1920×1080 stage, arrow keys / F / click, prints one slide per page). Canvas ids are a public API used for headless export: `chart-<n>-16x9`, `chart-<n>-3x4`, `chart-<n>-chart`, `chart-<n>-long` in charts mode; `chart-<n>` in report/slides.

## Conventions that matter when editing

- **Do not "clean up" or reformat `template.html`.** It is intentionally dense, minified-ish, with Chinese comments. Stylistic edits create enormous diffs and risk changing rendering.
- **Keep the examples in sync.** `examples/demo.html`, `report.html`, `slides.html` and their Chinese versions `*.zh-CN.html` are each the current template with only two changes: the `<title>` and the `DOC` value. Each still carries its own copy of `CHARTS_JS`. After any change inside the CHARTS_JS block, the block must be byte-identical in `template.html` and all three examples; after shell/CSS changes, the examples must be regenerated. Verify with:
  ```bash
  for f in examples/*.html; do diff <(sed -n '/CHARTS_JS START/,/CHARTS_JS END/p' skills/data-report/template.html) <(sed -n '/CHARTS_JS START/,/CHARTS_JS END/p' "$f") >/dev/null && echo "$f ok" || echo "$f STALE"; done
  ```
- **Regenerating an example**: start from the template and replace only the `<title>` and the `var DOC = {};` line (the agent path in SKILL.md §5 shows the Python one-liner). Don't hand-build a page.
- **Bilingual surface.** Chart strings live in the `T` tables (`zh`/`en`) inside the CHARTS_JS block; page UI strings live in `UI` in the shell. `DOC.lang` selects one and also drives font stacks. A new user-visible string needs both `zh` and `en`.
- **Themes** are `THEMES.latte` (default), `THEMES.mist`, `THEMES.navy` (dark), plus a custom-colors object path in `customTheme()` that derives `cats` by comparing supplied colors. `THEMES.forest` is a backward-compat alias for `navy` — keep it.
- **Scaling**: the drawing code is authored against a 1080×1440 base; `setup(ctx)` derives `s` from the actual canvas size, and `u(n)` applies it. Use `u()` for every dimension and `font()` for every font, or charts break at 16:9.
- **Files are UTF-8 with CRLF line endings** (git `core.autocrlf=true` on Windows). Don't introduce LF-only rewrites or a BOM — embedded `data:` images and the template copy rely on byte-level integrity.
- **Printing uses named pages.** `@page` is document-wide and cannot be scoped by selector, so a slides rule (`size: 1920px 1080px`) written after the report rule silently overrode A4 and produced 508×286mm PDFs. The stylesheet therefore defines `@page report` and `@page deck` and assigns them with `body { page: report }` / `body.deck { page: deck }`. Keep any new print rule inside one of those.
- **Report layout: prose leads, charts support it.** A section is one chart (side by side with its points, `1.15fr : 1fr`) or a group (`charts: [...]`) on a 12-column grid, sizes `s/m/l/full` (`SPAN`, `defSpan`, `spans()`; unfilled rows are shared out). Report charts are drawn after they are in the page, at their real width ×2 (`fit()`), with one fixed type scale for the whole page (`unitScale()`, passed to the charts as `opt.s`) and a height from their content (`natUnits()`: rows for bars, legend rows for portrait donuts, flat calendars) — so changing a chart's shape never changes its text size. `evenRows()` then grows the shorter charts in a row that can stretch (`GROW`: column/line up to near-square, bar-like up to +35%) to the row's tallest, so a line chart beside a donut leaves no hole. Conclusions sit on the charts that prove them: a chart's `note` is printed under its title, a KPI row's `note` inside its card (`wrapLines()` in CHARTS_JS), and the examples' group sections have no section-level `points` (slides fall back to the charts' notes). "Show data table" sits in the top-right corner of each chart or section (absolutely positioned `summary`), not on its own line. Slides with several charts use fixed cells (2, 1 large + 2 small, 2×2) and shrink the type only when the content can't fit. `opt.s` is optional inside CHARTS_JS; without it charts scale as before, which third-party embeds rely on.
- SKILL.md is prose addressed to an AI agent. Changes there change behaviour as much as code changes do: chart-selection rules (§2), the "never invent numbers" rules (§1), and the pre-delivery checklist (§7) are the guardrails that make output trustworthy. Don't weaken them for brevity.
- README and README.zh-CN are parallel documents; update both. The feature list must match what the chart code actually supports (it enumerates the 17 chart types).

## Verifying changes

There is no test command. Verify in a real browser:

```bash
pip install playwright && playwright install chromium   # only if not already installed
PYTHONIOENCODING=utf-8 python tools/check_all.py        # all three examples: blank canvases, aria, data tables, PDF page size
PYTHONIOENCODING=utf-8 python tools/verify_examples.py  # example numbers: KPI vs charts vs prose
```

`PYTHONIOENCODING=utf-8` matters on Windows: the scripts print Chinese and the console defaults to GBK.

Load a page via `file://`, wait ~1s for canvas drawing, and check every chart/slide for cut-off or crowded text; export PNGs with `canvas.toDataURL('image/png')` (SKILL.md §5 has the exact Playwright snippet). PDFs may only be produced through a browser (`emulate_media(media="print")` + `pg.pdf(...)`); tools that don't execute JavaScript (WeasyPrint, wkhtmltopdf, pandoc, LibreOffice) yield blank charts and are explicitly disallowed by the skill.

### Example pages are generated, never hand-edited

The three examples exist to prove the tool works, so their numbers must reconcile — an example whose KPI says $215.3k while its monthly chart adds to $227.9k teaches the wrong thing.

```bash
python tools/gen_example_data.py   # recompute report/slides DOC from one data source, with assertions
python tools/rebuild_ex.py         # re-derive all three pages from template.html, keeping <title> and DOC
python tools/verify_examples.py    # check the numbers actually reconcile
python tools/screenshots.py        # re-shoot the PNGs used by the READMEs and the site (English and .zh-CN)
```

Run them in that order: `rebuild_ex.py` copies the template so it must come after any template edit, and `gen_example_data.py` rewrites only the DOC inside the already-rebuilt page. `verify_examples.py` reads the DOC and checks every percentage in the prose against the data, so it fails when text and charts drift apart.

Every example has a Chinese version (`*.zh-CN.html`) generated from the same numbers: money totals in 万元 keep the same figures as $k, per-cup prices and daily sales in 元 are ×10, cups stay in 千杯 (KPI in 万杯). `verify_examples.py` checks both languages and that each Chinese page carries exactly the English page's data; the generator fails if English words are left in a Chinese DOC.

`demo.html` is a catalogue of every chart type. Its list of charts and their settings are hand-written, but `gen_example_data.py` rewrites every chart's numbers — and any title that states a finding — from the same data as report/slides, so all three examples describe one coffee shop. The few extra inputs the demo needs (2024 store growth, targets, item prices, the daily pattern) are set once in that script. `verify_examples.py` checks the demo's totals against its KPI as well.

## Git

Default branch `main`, remote `git@github.com:NeoSunxz/ai-data-report-skill.git`, GitHub Pages serves the repo root of `main` (`index.html` plus `examples/`). No CI. Commit messages are short, imperative, sentence case (see `git log`).
