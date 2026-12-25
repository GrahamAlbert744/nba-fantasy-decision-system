# references/

As of 2026-12-09. Data dictionaries, source catalogs, manuals and other explanatory inputs.

**ccds role:** references/.

**Contents:**
- `assumptions_log.md`
- `data_dictionary.md`
- `data_sources.yaml`: analytics-track source catalog (access, terms, verdict, date checked)
- `breakout_definition.md`: breakout v1 rules, base rates by age, known weaknesses, variants
- `breakout_definitions.yml`: thresholds for the four compared breakout definitions (read by `breakout_labels.py`)
- `breakout_definition_workshop.md`: the four definitions compared (rates, age, overlap, eras, stickiness) and the recommendation
- `breakout_workshop_page.html`: source of the private comparison page (Artifact)
- `phase1_findings.md`: Phase 1 results (most-average, breakouts, aging, transcript pilot) and the Phase 2 hypotheses
- `h1_breakout_backtest.md`: H1 result: breakout model vs age baseline, coefficients, 2026-27 watch list, next steps
- `research_plan.md`: plan for the four aims (breakouts, cross-era stars, award models, factoids): confounders, data, baselines, evaluation
- `holdout_protocol.md` / `.yml`: which seasons a comparison may use, the rules, and what correcting for many tries changes
- `variant_register.csv`: every model comparison made, written by `holdout.py` (don't edit by hand)
- `holdout_looks.csv`: the one-look log for the locked seasons (created on the first look)
- `predictions/`: frozen predictions for seasons still to be played (never edit)
- `tracked_breakout_models.md`: models for New career high and Skill: method, results, watch lists
- `early_races.md`: how often an early award leader wins, and the tested odds the dashboard shows
- `roy_model.md`: Rookie of the Year model, backtest results, what drives the vote, current race
- `mip_model.md`: Most Improved Player model, backtest results, what voters reward, current race
- `mvp_model.md`: MVP model, backtest results, what voters reward, current race
- `dpoy_model.md`: DPOY model, backtest results, the lenient 65-game rule, current race
- `era_comparison_method.md`: Aim 2 definitions, written before results (pools, two era adjustments, checks)
- `era_comparison.md`: Aim 2 results: rank ranges and league strength (v3), checks, peaks, today's stars at the same age
- `lab_dashboard_page.html`: source of the lab dashboard page (private Artifact; link in the root CLAUDE.md)
- `factoids.md`: running log of findings with number, method, controls, caveat, status
- `flaim_live_capture_checklist.md`
- `phase_checklist.md`
- `project_audit_2026_07_01.md`
- `project_full_instructions.md`
- `prompt_library.md`
