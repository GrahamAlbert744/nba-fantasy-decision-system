# scripts/

As of 2026-12-09. Runnable entry points and saved one-off scripts.

**ccds role:** none (project addition; see standards/claude-context-layers.md §4).

**Contents:**
- `__init__.py`
- `2026-12-25_preview_dashboard_locally.py`: local copy of the dashboard to check before uploading → `data/outputs/dashboard/preview.html`
- `2026-12-24_pull_draft_history.py`: every NBA draft pick, one request → `data/processed/draft_history.parquet`
- `2026-12-24_backtest_tracked_breakouts.py`: New career high and Skill models: backtest and watch lists → `data/outputs/tracked/`
- `2026-12-24_apply_tracked_breakout_edits.py`: one-off edits (already applied)
- `2026-12-24_era_v3_robustness.py`: era score v3: headline choice, league strength, rank ranges → `data/outputs/eras_v3/`
- `2026-12-24_apply_era_v3_edits.py`, `2026-12-24_write_era_v3_docs.py`: one-off edits (already applied)
- `2026-12-24_pull_checkpoint_seasons.py`: NBA.com stats as of the 25- and 41-game marks, 1996-97 to 2019-20 → `data/processed/player_checkpoints.parquet`
- `2026-12-24_replay_early_races.py`: how often early award leaders won, and this season's tested odds → `data/outputs/early/`
- `2026-12-24_apply_early_odds_edits.py`: one-off edits (already applied) that put the tested odds on the dashboard
- `2026-12-23_seed_register_and_freeze.py`: run once: past comparisons → `references/variant_register.csv`, breakout predictions → `references/predictions/`
- `2026-12-23_wire_holdout_into_backtests.py`, `2026-12-23_label_sign_tests.py`: one-off edits (already applied) for the holdout protocol
- `2026-12-09_check_youtube_channels.py`: resolves the YouTube channel IDs for HQE, SROS and 6Man and lists recent uploads via RSS (analytics track, source review)
- `2026-12-09_pull_player_seasons.py`: NBA.com player-season table, 1996-97 onward (cached raw JSON + manifest → `data/processed/player_seasons.parquet`)
- `2026-12-09_pull_transcript_pilot.py`: fetches captions for recent videos from the 3 channels → `data/raw/youtube/`
- `2026-12-09_explore_phase1.py`: most-average player, breakout base rates, aging curve, transcript mentions → `data/outputs/phase1/`
- `2026-12-09_backtest_breakout_model.py`: H1 rolling backtest (age baseline vs logistic vs boosting; stats vs stats + opportunity since 2026-12-12) and the current-season watch list → `data/outputs/h1/`
- `2026-12-12_compare_breakout_definitions.py`: breakout definition workshop → `data/outputs/breakout_defs/`
- `2026-12-13_export_breakout_workshop_page.py`: packages the workshop results as JSON for the comparison page
- `2026-12-13_pull_bbref_awards.py`: polite, cached pull of Basketball-Reference season award pages → `data/processed/award_votes.parquet`
- `2026-12-13_check_breakouts_vs_mip.py`: how often each breakout definition flags MIP winners and vote-getters
- `2026-12-13_backtest_roy_model.py`: Rookie of the Year backtest (season splits, PPG baseline) and the current-season race → `data/outputs/roy/`
- `2026-12-13_backtest_mip_model.py`: Most Improved Player backtest (season splits, points-jump baseline, breakout-label ablation) and the current race → `data/outputs/mip/`
- `2026-12-13_backtest_mvp_model.py`: MVP backtest (season splits, best-PIE baselines, team and prior-vote ablations) and the current race → `data/outputs/mvp/`
- `2026-12-14_backtest_dpoy_model.py`: DPOY backtest (season splits, blocks + steals baselines, team-defence and prior-vote ablations) and the current race → `data/outputs/dpoy/`
- `2026-12-19_page_to_db_json.py`: wraps the dashboard page as the `{"text": ...}` document the dashboard stores, for upload
- `2026-12-19_pull_league_history.py`: NBA.com player totals 1951-52 → now (leagueleaders), cached → `league_player_seasons.parquet`
- `2026-12-19_pull_star_ages.py`: ages of pre-1996 stars (playercareerstats), cached → `star_ages.parquet`
- `2026-12-19_compare_eras.py`: Aim 2 v1 era-adjusted scores, era-bias and MVP checks, today's stars at the same age → `data/outputs/eras/`
- `2026-12-20_compare_era_fixes.py`: Aim 2 v2: capped, re-standardised and MVP-vote-weighted scores on the same checks, plus a held-out vote-weight test → `data/outputs/eras_v2/`
- `2026-12-19_probe_nba_history_endpoints.py`: one-off check that NBA.com has pre-1996 seasons
- `2026-12-19_check_award_backtests_unchanged.sh`: reruns the four award backtests and diffs their summaries
- `2026-12-14_export_lab_dashboard.py`: exports the analytics results as `{rows, meta}` JSON for the lab dashboard → `data/outputs/dashboard/`
- `2026-12-14_check_dashboard_js.py`: syntax-checks a dashboard page's scripts with Node
- `2026-12-12_pull_player_game_logs.py`: every regular-season player-game, 1996-97 onward (LeagueGameLog) → `data/processed/player_games.parquet`
- `build_flaim_snapshot_samples.py`
- `build_sample_rankings.py`
- `compare_sample_add_drops.py`
- `compare_sample_add_drops_with_category_fit.py`
- `generate_sample_waiver_report.py`
- `rank_points_draft_board.py`
- `rank_sample_free_agents.py`
- `run_waiver_analysis.py`: command line for the waiver workflow; logic in `src/nba_fantasy/waiver_run.py`
- `save_raw_flaim_samples.py`
