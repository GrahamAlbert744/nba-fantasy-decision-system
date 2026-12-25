# src/

As of 2026-12-12. Importable project code.

**ccds role:** <package>/ (importable source code).

**Contents:**
- `nba_fantasy/tracked_breakouts.py`: New career high and Skill models: samples, draft features, recalibration
- `nba_fantasy/era_robust.py`: era v3: expansion and merger tests, luck in a season score, rank ranges
- `nba_fantasy/early_races.py`: checkpoint dates, season tables as of a date, race odds with a fitted temperature
- `nba_fantasy/holdout.py`: season groups (dev / locked / prospective), two-sided sign test, Holm correction, variant register, one-look log, shared award backtest
- `nba_fantasy/`: fantasy modules, plus the analytics-track modules `analytics.py` (rates, most-average, breakout labels, aging deltas) `text_sources.py` (YouTube feeds, player-mention tagging) and `breakout_model.py` (H1 features, team opportunity, realistic targets, age baseline, precision@k) and `breakout_labels.py` (the four compared breakout definitions, stickiness, overlap) and `awards.py` (award-page voting tables, name linking to NBA.com ids), `eras.py` (era-adjusted scores against each season's rotation pool: component z-scores with an optional cap, weighted and re-standardised composites, MVP-vote weights, translation, peaks, rank at age, era-bias check), `award_models.py` (rookie, MIP, MVP and DPOY candidate tables, team records and team defence, sign test, season-level ranking evaluation, baselines), `news.py` (ESPN news RSS/JSON parsing, archive merge, story kind, tracked writers and player tags for the weekly newsletter). `waiver_run.py` holds the waiver workflow and its run-manifest provenance (moved from `scripts/run_waiver_analysis.py` on 2026-12-12)
