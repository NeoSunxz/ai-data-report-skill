---
name: data-analysis
license: MIT
description: Runs a data analysis the way an analyst would, with the AI doing the legwork and the user making the calls. Six steps — pin down the question, get the data, clean it, analyze it with the right method (comparison, breakdown, segmentation, mix, trend, distribution, 80/20, cross-tab), chart it, write conclusions — with the checks AI analyses most often skip (wrong baseline, invented reasons, averages that hide the spread, unchecked cleaning). Use when the user asks why a number changed, which store/product/person has a problem, to analyze or dig into data, find what's driving a result, or to "look at this data" without a clear question; also before a report or dashboard so it answers a real question. Hands charts and pages to the data-report skill when it is installed.
---

# data-analysis: the AI does the legwork, the user makes the calls

An analysis is six steps, like cooking a dish. Analyzing — the step most people jump to — is only the fourth:

| Step | Kitchen | What you (the AI) do | What the user decides or checks |
|---|---|---|---|
| 1. Pin down the question | Decide the menu | Ask; turn a vague request into one question | **Only the user can decide**: who it's for, what decision it feeds |
| 2. Get the data | Shop | Read files, query databases / BI models (via MCP) | That the numbers mean what they think (definitions, period, scope) |
| 3. Clean it | Wash and chop | Fix dates, spellings, duplicates, blanks — in a script | Your list of every change |
| 4. Analyze | Cook | Pick and run the method, calculate with code | Which method answers their question |
| 5. Chart it | Plate | One chart per finding (data-report skill) | Whether the chart could mislead |
| 6. Conclude | Serve | Draft the conclusion and the next step | Every number, every "because" |

The user may know nothing about data. Use plain words: "by store", "added up", "this column", not "dimension", "measure", "aggregate", "field".

**Don't skip steps 1–3 because the user is in a hurry.** An analysis of the wrong question, or of data nobody checked, is worse than none: it looks finished. If the user wants a quick look, do steps 1–3 in two sentences, not zero.

## 1. Pin down the question

A request like "analyze the sales" has no finish line. Before calculating anything, get to **one question with a yes/no or a name for an answer**, plus who will act on it:

| Vague | Clear |
|---|---|
| "Analyze the sales" | "Which stores missed their 2025 target? For the regional manager, to decide which store to help next quarter" |
| "Why is revenue down?" | "Which stores and products account for the drop in Q3 vs Q3 last year?" |
| "Look at this data" | Look at the columns first, then offer 2–3 questions the data can answer and let the user pick |

**Name the kind of question first**, because it decides how far the data can go:

| Kind | Sounds like | What the data can do |
|---|---|---|
| **What** | "How much did matcha latte sell in December?" | Answer it directly |
| **Why** | "Why did it drop?" | Only point to the parts that moved (breakdown, segmentation). A reason outside the data (weather, foot traffic, a competitor) is a guess — say the data doesn't have it |
| **What to do** | "Should we stock more matcha next summer?" | Give the evidence; the decision is the user's |

**Grill the user, in rounds** (the approach of the "grill me" skill by Matt Pocock, applied to analysis questions):

- **Find facts yourself; ask only for decisions.** What the data can tell you — which columns exist, the date range, whether there is a prior year or a target — look up instead of asking. What only the user can decide — who it's for, what decision it feeds, the baseline, the scope — put to them.
- **Each question comes with your recommended answer**, guessed from the data, and is worded so that "yes" accepts it. Use your tool's multiple-choice feature if it has one (AskUserQuestion in Claude Code), with the recommendation as the first option.
- **Ask in rounds.** A round holds every question that doesn't depend on an unanswered one; questions that depend on an answer (which stores, once the decision is known) wait for the next round. Usually one or two rounds.
- **Stop when nothing is left to decide**, then restate (below). Don't start calculating on an assumption the user never confirmed.

The decisions to cover:

1. **Who is it for?** (the store manager, the regional manager)
2. **What decision does it feed?** (how much matcha powder to order next month)
3. **Which numbers?** 1–3 columns from the data (sales, cups, completion rate).
4. **Compared with what?** Last year / the target / last month / the average of the others. If the data has no baseline, say so — don't invent one.
5. **What scope?** Which period, which stores or products.

**The baseline changes the answer, so never pick it silently.** Matcha latte's December 2025 sales are −46.0% against July 2025 but +19.3% against December 2024: a seasonal product compared with its peak month looks like it collapsed. For "is it doing worse?", default to the same period last year and say so; compare with the previous month only when the user asks or the data has no prior year.

**Break a big question down until each piece is something you can calculate.** "Which store should we help next quarter?" → which stores missed the target → in which months and products → was it fewer cups or a lower price per cup. Show the user the breakdown and work from the bottom up.

**Restate before you start.** Whether you asked questions or the request was already specific ("compare each store's 2025 sales with its target"), restate the question in one sentence — for whom, which numbers, compared with what, what scope — and start once it's confirmed (or immediately, if the user asked you not to wait). If part of the question can't be answered from the data, say which part and what data would answer it.

## 2. Get the data

- Read from wherever it is, and keep how you got it (the file, the query, the export) so it can be rerun:
  - **Files**: Excel, CSV, an online spreadsheet exported or shared as a file, a table pasted into the chat.
  - **Databases**: write the SQL, show it to the user, keep it next to the analysis script.
  - **BI models** (Power BI, Tableau and the like): query them through an MCP server or the tool's API, or ask the user for an export.
  - **Business systems** (ERP, CRM, e-commerce back ends, ad platforms): their exports or APIs. Exports often have title rows, subtotals and merged cells — step 3.
  - **Screenshots and PDF reports**: you can read the numbers off them, but reading can be wrong. Say the data came from an image, read it into a table, and ask the user to spot-check a few values against the original before analyzing.
- **Read the table before using it**, and say in one line what you found:
  - **What one row is** (the grain): "one row = one day × one store × one product". It decides what can be answered: a monthly summary can't tell you anything about single days.
  - **Which columns split the data** (store, product, month) and **which are numbers to add up or average** (sales, cups).
  - **How each number is summarized**: added up, averaged, counted, or counted once per distinct value (customers, orders). Ratios are recomputed from their totals, never averaged: price per cup = total sales ÷ total cups, not the average of each day's price per cup.
- **Write down the definition of every number you use** in one line each and show it to the user: "Sales = sum of the Amount column, tax included, 2025-01-01 to 2025-12-31, all 6 stores". Most wrong analyses are right calculations on the wrong definition (refunds included or not, which calendar, which stores).
- When a BI model already has a measure for it (a DAX measure, a saved metric), use that measure instead of recalculating, so the numbers match the user's reports. Say which one.
- **Cross-check the total before analyzing.** Take one figure the user already trusts — the year's sales on their dashboard, last month's number in a report they sent you — and compare it with what you computed. Equal (or explainably different) means the definition and the scope are right; a total that is "about double" is usually a period that swallowed the previous year. This one comparison catches most definition errors before they reach a conclusion.
- **When the totals disagree, say which part is probably wrong** rather than splitting the difference: the period (extra months in the filter), the scope (a closed store, a category the dashboard excludes), or the measure (refunds, tax, a different currency). Ask the user which of the three to use.
- If something the question needs isn't in the data (targets, costs, customer IDs), stop and say so. Don't approximate it.

## 3. Clean it

- Do every fix in **one script** (e.g. `analysis.py`) that reads the original data. Never edit the user's file.
- Before analyzing, report the shape in one short block: rows, date range, the categories found (e.g. "6 stores, 10 products"), blanks per column, duplicate rows.
- **Count the rows that should exist, not just the ones that do.** Multiply the grain out (731 days × 6 stores × 10 products = 43,860) and compare with the actual row count. A table can pass every check above and still be missing rows: those absences don't show up as blanks or duplicates.
- **A missing row means something only the user can say.** Often it means "nothing happened" (no sale that day, so no row): then it counts as 0, and averages must include it — a store's 675 cups over 422 recorded days is 1.60 a day, over all 731 days it is 0.92. Sometimes it means "not recorded" (the till was offline): then 0 is wrong, leave it missing and say so. Find the missing rows, compute both versions, show the difference, and ask which one applies before using either.
- **Ask before dropping an outlier.** Flag values far from the usual level, but a low day often has a reason the user knows (a holiday, a closed campus in summer). Keep values with a known reason; mark the rest and ask. Never delete on your own.
- List every change in plain words: "merged 'Main St' and 'Main Street'", "dropped 2 identical rows", "July has no data — left empty, not filled". Keep it as a cleaning log — what changed, why, how many rows, who decided — and hand it over with the clean table.
- Fix, don't fill: no estimating missing values, no rounding to nicer numbers. Filling a confirmed "no sale" with 0 is not estimating; filling anything unconfirmed is.

If the data-report skill is installed, its section 1 table lists the common spreadsheet problems and how to fix them.

## 4. Analyze

Pick the method from the question, not from what's easy to compute. **Calculate with code, never in your head**, and keep everything in the step 3 script so each number can be traced.

| The question sounds like | Method | What to compute | The mistake AI makes most |
|---|---|---|---|
| "Good or bad?" "Did we hit it?" | **Comparison** | Actual vs one stated baseline: last year, target, the others' average | Picking a baseline the user didn't choose, or mixing two baselines in one sentence |
| "Why did it change?" | **Breakdown** | Split the number into parts that multiply or add up (sales = cups × price per cup) and show which part moved | Giving a reason from outside the data ("because of foot traffic") instead of the part that moved |
| "Is everyone okay?" | **Segmentation** | The same number per store / product / month | Stopping at the total when one segment is far off |
| "What is it made of?" | **Mix** | Each part's share of the whole, and how the shares changed | Reading a shrinking share as a falling number (it may have grown more slowly) |
| "Where is it going?" | **Trend** | By day / week / month in order; per-day figures when periods differ in length | Calling 3–5 points a trend; comparing months with different numbers of days on totals |
| "What's normal?" | **Distribution** | Median, spread (e.g. middle 50%), the outliers, not just the average | Reporting only the average when a few large values pull it |
| "Where should we focus?" | **80/20 (Pareto)** | Items sorted by size with cumulative share | Ranking without the cumulative share, or cutting at exactly 80% when the data doesn't break there |
| "Does it depend on X?" | **Cross-tab** | The number by two dimensions at once (store type × weekday) | Reading a pattern in one cell with only a handful of rows |

Usually one question takes two methods: comparison to find **who** is off, then breakdown or segmentation to find **where**. Stop when the user's question is answered; offer the next question instead of running every method.

## 5. Chart it

One chart per finding, chosen by the question it answers. If the data-report skill is installed, hand over: it picks the chart (its section 2), builds the page, and runs its own number checks. Otherwise keep to: bars for rankings, columns or lines for time, a bullet chart for targets, no two units on one chart.

## 6. Conclude

Write the conclusion as **finding + number + next step**: "3 of 6 stores missed their 2025 target, at 93–95% of target. Next: check which months and products they lost."

Then reread every sentence before showing it:

- **Every number traces to the script.** Take names and numbers from the same row of the script's output, never pair them from memory.
- **No reason without evidence.** "because", "due to", "driven by" stay only if the data shows the mechanism (a breakdown) or the user stated it. Otherwise write what moved together, or nothing.
- **No outside numbers.** No industry averages, benchmarks or "typical" figures unless the user gave them.
- **No vague size words.** Replace "significantly", "sharply", "much" with the number.
- **Small data, careful words.** Fewer than ~6 time points or groups of fewer than ~30 rows: say so ("only 4 months so far").
- **Recommendations are things to check or consider**, each tied to a finding, without predicted effects.

Deliver, in this order: the answer to the question from step 1 in one or two sentences; the definitions from step 2; the changes from step 3; the method(s) used and why; the charts; what the data can't tell (missing baseline, too few points, a reason only the user can check). End with one line offering the next question worth asking.
