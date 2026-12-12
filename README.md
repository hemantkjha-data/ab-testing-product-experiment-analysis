# A/B Testing — Checkout Flow Experiment
> Did the new 2-step checkout actually lift conversion? Statistical testing with segment analysis, SRM and guardrail checks (SQL + Python).

## Overview
A product team shipped a variant checkout (2-step + express pay) to 50% of users for 14 days. This project answers the only question that matters — *ship it or kill it?* — with a proper read: conversion difference with confidence interval and p-value, revenue-per-user impact, per-segment effects, a sample-ratio-mismatch (SRM) health check, and guardrail metrics (page load, refunds) so a conversion win does not hide a quality loss.

## Business Questions
1. Is the conversion lift statistically significant, and how large is it (absolute + relative)?
2. Does revenue per user move with conversion, or only the funnel?
3. Which segments (device, new vs returning) drive the effect — and where is it noise?
4. Did randomization work (SRM), and did guardrails (load time, refunds) degrade?

## Dataset
Simulated experiment generated for portfolio purposes. 84,000+ users over 14 days (2025-06-01 to 2025-06-14), stored as daily aggregated cells (`data/experiment_daily.csv`, grain: date × group × device × user_type) with sufficient statistics — users, converters, orders, revenue, revenue_sq_sum, sessions, load_time_sum, refunds — from which every test in `analysis.py` is exactly reproducible. Not a real company experiment.

## Tools Used
SQLite (SQL EDA), Python standard library (`math.erfc` for p-values, z-tests built from first principles), Jupyter notebook, HTML + Chart.js dashboard.

## Key Findings
- Variant CVR is **12.82% vs 11.60%** control — diff 1.221 pp, **10.52% relative lift** (z=5.446, p=5.2e-08, 95% CI [0.781, 1.66] pp). Statistically significant at 5%.
- Revenue per user: ₹263 vs ₹243 (**+8.08%**, p=8.7e-05) — the win is conversion-led, not basket-led (variant AOV is slightly lower).
- Segment story differs: Android lift is 15.44% (p=1.2e-08), while Web shows 3.97% with p=0.42 — not significant on its own; do not claim a win there.
- SRM check passes: split is 42,566 / 42,764 users (χ²=0.4594, p=0.50) — randomization looks healthy.
- Guardrails: variant avg load is 2.627s vs 2.359s control (+0.268s, mostly Android express-pay scripts); refund rate 3.85% vs 3.46%. Ship, but file the load-time fix.

## SQL Approach
- Overall CVR + revenue per user by group (Q1)
- Daily variant share for SRM eyeball check (Q2)
- CVR/revenue by device × group (Q3)
- CVR by user type × group (Q4)
- Guardrails: avg load time, refund rate (Q5)
- Daily CVR trend by group (Q6)
- Python: two-proportion z-test, 95% CI, revenue-per-user z-test, segment tests, SRM χ² (`analysis.py`)

## Repository Structure
- `README.md` — this file
- `data/experiment_daily.csv` — daily aggregated experiment cells
- `data/data.db` — SQLite database
- `sql/queries.sql` — 6 EDA queries
- `sql/run_queries.py` — stdlib query runner
- `analysis.py` — all statistical tests, writes output/results.json
- `notebook/ab_testing_analysis.ipynb` — runnable notebook version
- `output/results.json` — test results
- `dashboard/index.html` — interactive dashboard
- `dashboard/agg_data.json` — dashboard aggregates

## How to Run
From the repo root: `python3 analysis.py` (statistics) and `python3 sql/run_queries.py` (SQL EDA). Or open `dashboard/index.html`.

## Recommendations
1. Ship variant to 100% — overall CVR and revenue/user both win with significance.
2. Fix Android load time (+0.38s from express-pay scripts) before calling the experiment a clean win; watch guardrails for a week post-launch.
3. Do not roll out on Web evidence alone — that segment needs its own read or more runtime.
4. Keep a 5% holdout for 4 weeks to measure long-term (repeat-purchase) effects the 14-day window cannot see.
