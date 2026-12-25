# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this project is

**Since 2026-12-09 this repo is an NBA analytics lab with two tracks. Read `intent.md` first.**

1. **Analytics track (active; re-centred 2026-12-12).** Four aims, defined in `intent.md` with methods in `references/research_plan.md`: (1) define, track and predict **breakouts**; (2) compare **today's stars with past stars** on an era-adjusted scale; (3) **award models** for MVP, DPOY, MIP and ROY; (4) the **factoids** log `references/factoids.md`. Every finding gets a confounder check and a baseline, and every model is tested on held-out data. YouTube text is supporting work.
   - **Award models split by season, never by row** (one winner per season). Use a time-ordered 80/20 split plus leave-one-season-out, and report the winner's rank and top-3 hit rate, not only top-1.
   - When a finding is worth telling, add it to `references/factoids.md` with its script, controls, caveat and status.
2. **Fantasy track (the original system).** Decision support for a 10-team Yahoo NBA head-to-head league: draft, start/sit, waivers, drops and trades. League context comes from the **Flaim** fantasy connector (`mcp__1edb8835...`). `README.md` has the module specs.

**Purpose, hypotheses and status:** `intent.md`, plus the Purpose card at the top of `README.md`. The work follows `../standards/research-lifecycle.md`: qualitative → hypotheses → quantitative tests → an artifact.

### Analytics track: data and rules

- **Source catalog:** `references/data_sources.yaml`. It holds each source's access method, terms, verdict and the date it was checked. Add new sources there before using them.
- **Connectors:** Flaim is the only NBA connector (registry search 2026-12-09). Everything else comes from packages or bulk files: `nba_api`, hoopR/sportsdataverse, Kaggle and GitHub archives, `youtube-transcript-api`.
- **The repo is PUBLIC.** Raw stats, transcripts and anything pulled from NBA.com, Basketball-Reference or Cleaning the Glass stay in git-ignored `data/`. Commit only code, small synthetic samples and derived summaries.
- **Polite access:** `nba_api` and YouTube transcripts work only from the home PC (cloud IPs are blocked). Sleep 0.6 s or more between NBA.com calls. Basketball-Reference: manual exports or Crawl-delay 3 or more, and never the robots-disallowed paths (gamelog, splits, on-off, lineups, shooting, play-index). Cleaning the Glass is read-only (paid, no data licence).
- **Cache every pull** to `data/raw/<source>/<YYYY-MM-DD>/` with a manifest row (source, URL or endpoint, params, hash), the same as the Flaim snapshots. Never re-download what is cached.
- **Models:** define the target in writing first (e.g. what counts as a "breakout"). Always compare with a naive baseline (last season, or last season plus an aging adjustment). Backtest on held-out past seasons, and never tune on the test season.
- **Text:** transcripts are opinion data. Tag player mentions and the claim made (rank, trade value, hype or doubt). Keep the video id and timestamp so every claim traces back to its source.
- **Console output:** call `sys.stdout.reconfigure(encoding="utf-8")` in scripts that print names or titles. The Windows console is cp1252, and emoji or accented names will crash it.

### Fantasy track

**This is the only NBA repo.** On 2026-11-29 the separate `nba-fantasy` repo (points-league draft tools, commit a5edce4) was merged in here and retired. The merged pieces are the points module, the draft-cheatsheet skill, and the news-scanner and trade-proposer agents.

**League format is unconfirmed for 2026-27.** The 2025-26 test league was **9-category**, and nba-fantasy assumed **points**. As of 2026-11-29, Flaim shows no current-season league until Graham syncs at https://flaim.app/leagues ("Sync all"). Check `get_league_info` → scoring type before building or giving advice. Both formats are supported:
- **9-category**: `scoring.py`, `team_needs.py`, `waiver.py` and the rest of the package. This is the main path.
- **Points**: `points.py` + `scripts/rank_points_draft_board.py`. Draft ranking only, so far.

**State:** the **waiver-wire MVP** (9-cat) works end to end on **sample** data: snapshot conversion → projection join → team category needs → add/drop pairs → dated Markdown report + run manifest (audit 2026-07-01, `references/project_audit_2026_07_01.md`). The points draft board runs on MOCK data. The draft assistant (9-cat), start/sit, drop detector and trade modules are specified but not built.

**Analytics state (2026-12-09, Phase 1 done):** player-season table, 15,061 rows (1996-97 → now), at `data/processed/player_seasons.parquet`. A 10-video transcript pilot is in `data/raw/youtube/`. Breakout v1 is defined in `references/breakout_definition.md`; results and the Phase 2 hypotheses are in `references/phase1_findings.md`. Code: `analytics.py` and `text_sources.py`.

**H1 breakout model (2026-12-09, Phase 2):** `breakout_model.py`, plus a rolling backtest over 17 seasons. Logistic AUC is 0.79 against 0.71 for the age-only baseline, and it beats the baseline in 17/17 seasons; precision@20 is 0.34. The top decile is overconfident. Results, coefficients and the 2026-27 watch list are in `references/h1_breakout_backtest.md`.

**Update 2026-12-12:** team-opportunity features (`team_opportunity()`: minutes vacated or brought in on the player's opening-night team) are built from `data/processed/player_games.parquet` (744k player-games). Logistic AUC rises to 0.794, better in 13/17 seasons (two-sided sign test p = 0.049, 0.098 Holm-corrected: suggestive). Next: draft slot.

**Holdout protocol (2026-12-23), applies to every new variant:** `references/holdout_protocol.md` + `.yml`, code `holdout.py`. Compare variants on outcome seasons **to 2019-20 only** (the backtests' default; written to `data/outputs/<model>/dev/`). 2020-21 to 2025-26 are **locked**: one `--final-look "reason"` per question, logged in `references/holdout_looks.csv`, never used just to see. Don't run a final look unless Graham asks. 2026-27 is the only untouched test; breakout predictions are frozen in `references/predictions/` (never edit; score in April 2027). Every comparison is auto-logged in `references/variant_register.csv`; report the two-sided p **and** `p_holm`. The published all-season results in `data/outputs/<model>/{summary,per_season}.csv` (and `h1/metrics.csv`) feed the dashboard and are no longer rewritten. After correction: breakout vs age, DPOY and MIP edges hold; MVP and ROY show no significant edge over their simple rules.

**Early award races (2026-12-24):** `early_races.py`, method and results in `references/early_races.md`. Past seasons to 2019-20 replayed as of the 25- and 41-game marks (`player_checkpoints.parquet`, NBA.com stats with a DateTo). Leaders given 90 %+ at 25 games won 9 of 13. The race scripts' `win_chance` is therefore **untested and too confident: never quote it**; quote `tested_odds` from `data/outputs/early/race_odds_2026.csv` (flattened by a fitted temperature), shown as "80%+" above 80 %. Wembanyama MVP: 46 % (early-stats fit, the one used) or 83 % (full-season fit), so give both. The odds are for about the 25-game mark; at mid-season, switch the replay's current-season block to mark 41.

**Tracked breakout models (2026-12-24), now the main breakout models:** `tracked_breakouts.py`, method and results in `references/tracked_breakout_models.md`, outputs in `data/outputs/tracked/`. New career high: AUC 0.89 vs 0.83 for age alone, but **age + jump needed gets 0.88**, so always give that comparison. Skill: 0.79, top-10 precision 9 %, nothing survives Holm: call it a lottery. Draft position added nothing and is out of both. Quote `CHANCE` (recalibrated). The dashboard watch lists and the Rising players tab use these, not H1.

**Breakout definition workshop (2026-12-13):** four definitions (production, new career high, skill, impact) compared on one sample by `breakout_labels.py`; thresholds in `references/breakout_definitions.yml`, results in `references/breakout_definition_workshop.md`. Two-thirds of production breakouts are minutes-driven; skill breakouts are rare (2 %) and barely age-dependent. **Tracked labels (Graham, 2026-12-13): New career high (headline breakout) and Skill (got better per minute)**, set by `tracked:` in the YAML; Production stays only for comparison with H1.

**Award data (2026-12-13):** Basketball-Reference award voting, 1996-97 to 2025-26 (MVP, ROY, DPOY, SMOY, MIP, Clutch; 2,290 vote rows) at `data/processed/award_votes.parquet`, parsed by `awards.py` and linked to NBA.com ids by `link_to_nba()` (name + season). MIP check: New career high flags 21/26 eligible MIP winners, Skill 7/26. 

**ROY model (2026-12-13):** `award_models.py` + `scripts/2026-12-13_backtest_roy_model.py` → `data/outputs/roy/`; write-up `references/roy_model.md`. Logistic picks the winner in 83 % of seasons (leave-one-season-out, 29 seasons) vs 72 % for the top-scoring-rookie baseline; not a significant edge.

**MIP model (2026-12-13):** `mip_table()` + `scripts/2026-12-13_backtest_mip_model.py` → `data/outputs/mip/`; write-up `references/mip_model.md`. Logistic picks 41 % of winners (top-3 66 %) leave-one-season-out vs 21 % for the biggest points jump; better in 18 seasons, worse in 4 (p = 0.004). The tracked breakout labels add a little, not significantly. Next award: MVP.

**MVP model (2026-12-13):** `mvp_table()` (25+ MPG, half a season, 65-game rule from 2023-24) + `scripts/2026-12-13_backtest_mvp_model.py` → `data/outputs/mvp/`; write-up `references/mvp_model.md`. Logistic picks 70 % of winners (top-3 90 %) leave-one-season-out vs 67 % for best PIE (10 better, 3 worse, p = 0.09). Team win % and PIE carry the vote; last year's winner is marked down.

**DPOY model (2026-12-14):** `dpoy_table()` + `team_defense()` (minutes-weighted on-court DEF_RATING per team) + `scripts/2026-12-14_backtest_dpoy_model.py` → `data/outputs/dpoy/`; write-up `references/dpoy_model.md`. Logistic picks 60 % of winners (top-3 77 %) leave-one-season-out vs 30 % for most blocks + steals (19 better, 3 worse, p = 0.001) and 40 % for blocks + steals on a top-10 defence (p = 0.012). Misses are perimeter defenders. **The 65-game rule is applied leniently at 62 games** (`MVP_GAMES_RULE_MIN`) for all award tables: the strict cut dropped Wembanyama's 64-game 2025-26 DPOY. 

**Aim 2, stars across eras (2026-12-19):** NBA.com player totals 1951-52 → now (`league_player_seasons.parquet`, 25,053 rows; Basketball-Reference terms rule out a bulk pull) + ages for 139 pre-1996 stars. `eras.py` scores each season against its rotation pool (top 8 × teams by minutes) two ways, z-scores and translation to 2025-26; method fixed in `references/era_comparison_method.md`, results in `references/era_comparison.md`. The two adjustments agree (rank corr 0.94), but **the era-bias check fails**: the 2020s hold about twice their share of the top-100 seasons, so rankings show dominance over peers, not "best ever". Core score (pts/reb/ast/efficiency) is the headline; the full score lets shot-blockers swamp it. Award votes now go back to 1955-56 (1967-68 to 1975-76 MVP pages not parsed: two tables).

**Aim 2 v2 (2026-12-20):** fixes written into the method doc before running (`scripts/2026-12-20_compare_era_fixes.py` → `data/outputs/eras_v2/`): cap z at 3, re-standardise each season's composite, MVP-vote ridge weights fitted before 1996-97 only. Re-standardising passes the era-bias check (the v1 tilt came from stats becoming correlated). **Headline score = Full, vote-weighted** (1977-78+; held-out 16 better / 1 worse vs equal weights); **Core, capped + re-standardised** covers all seasons. Jokić top 2 on both. **Corrected 2026-12-21 (independent review):** the season under way is kept out of the bias check, peaks and same-age ranks (`through_season` / `LAST_COMPLETE`) and shown only as "so far"; Wembanyama drops from "best ever through 22" (a 27-game 2026-27 line) to **3rd through 22** (behind O'Neal, Magic); headline variant unchanged. The 71 % MVP top-3 includes the weights' training seasons; the held-out test is the fair one.

**Aim 2 v3 (2026-12-24), supersedes v2's headline and single ranks:** `era_robust.py` + `scripts/2026-12-24_era_v3_robustness.py` → `data/outputs/eras_v3/`. Headline chosen on seasons to 2019-20 = **Core, capped + re-standardised** (MVP top-3 in 18 of 24 seasons vs 16 for Full, V: close, so show both). 1,000 re-rankings give each rank a range: **quote the range, and say "A above B" only if it holds in 90 % of draws** (`pairs.csv`). Jokić 1st (range 1-4; #1 in 58 %); Wembanyama at age 22: 9th (2-16) on the headline, 3rd (2-4) on the wider score. Expansion inflates scores; the ABA merger lowered them 0.23 s.d., so 1967-76 seasons are flattered.

**Lab dashboard (2026-12-14):** private Artifact https://claude.ai/artifact/XQgbB69bCNxDvqABzGnAdT (award models, 2026-27 races, breakouts, stars across eras (added 2026-12-20, from `data/outputs/eras_v2/`), newsletter, factoids). Refresh: rerun the backtests, `2026-12-20_compare_era_fixes.py` and `2026-12-24_era_v3_robustness.py`, then `scripts/2026-12-14_export_lab_dashboard.py` → `data/outputs/dashboard/*.json`, and re-upload those files to the dashboard. Page source: `references/lab_dashboard_page.html` (syntax-check with `scripts/2026-12-14_check_dashboard_js.py`; before uploading, build a local copy with `scripts/2026-12-25_preview_dashboard_locally.py` and open it through the `dashboard-preview` server in `.claude/launch.json` at `/preview.html`, no sign-in needed).

**Weekly newsletter (2026-12-20, by hand):** `scripts/2026-12-20_pull_espn_news.py` pulls ESPN's NBA RSS + JSON news (2 requests) into `data/processed/news_items.parquet` (headline, writers, link, blurb; never article text), tags kind and players via `news.py`; writers and keyword rules in `references/newsletter.yml`. ESPN's feeds hold only 1-2 days, so a weekly pull covers that window, not the week. NBA.com has no public feed; Woj retired from ESPN in 2024 (Shams holds his role). Then rerun the export and upload the `news_*` and `rising_news` files. The **Rising players** tab (2026-12-20) keeps archived stories that mention a player on the lab's own lists (`rising:` in the YAML: watch-list top 50, on pace, MIP/ROY race top 10, watch-list players ≤ 23); ESPN has no per-player news (probed 2026-12-20), so coverage depends on the general feed.

## Commands

The environment is the repo's `.venv` (Python 3.14, `requirements.txt`; created 2026-12-09, as conda isn't installed on this PC). Activate it, or call `.venv\Scripts\python` directly.

```powershell
.venv\Scripts\python -m pytest           # tests/conftest.py puts src/ on sys.path; there's no package install
.venv\Scripts\python scripts\2026-12-09_pull_player_seasons.py --start 1996   # cached; re-pulls only the current season
.venv\Scripts\python scripts\2026-12-09_pull_transcript_pilot.py --per-channel 4 --max-total 10
.venv\Scripts\python scripts\2026-12-09_explore_phase1.py                    # writes data/outputs/phase1/
.venv\Scripts\python scripts\2026-12-12_pull_player_game_logs.py --start 1996 # player-game logs (needed by the backtest)
.venv\Scripts\python scripts\2026-12-09_backtest_breakout_model.py           # H1 backtest + watch list -> data/outputs/h1/
.venv\Scripts\python scripts\2026-12-24_pull_draft_history.py              # cached; one request
.venv\Scripts\python scripts\2026-12-24_backtest_tracked_breakouts.py      # tracked breakouts: backtest + watch lists -> data/outputs/tracked/ (before the export)
.venv\Scripts\python scripts\2026-12-13_pull_bbref_awards.py --start 1997 --end 2026   # cached; 4 s between pages
.venv\Scripts\python scripts\2026-12-13_check_breakouts_vs_mip.py
.venv\Scripts\python scripts\2026-12-13_backtest_roy_model.py                # ROY backtest + current race -> data/outputs/roy/
.venv\Scripts\python scripts\2026-12-13_backtest_mip_model.py                # MIP backtest + current race -> data/outputs/mip/
.venv\Scripts\python scripts\2026-12-13_backtest_mvp_model.py                # MVP backtest + current race -> data/outputs/mvp/
.venv\Scripts\python scripts\2026-12-14_backtest_dpoy_model.py               # DPOY backtest + current race -> data/outputs/dpoy/
.venv\Scripts\python scripts\2026-12-24_pull_checkpoint_seasons.py           # cached; past seasons as of 25 and 41 games
.venv\Scripts\python scripts\2026-12-24_replay_early_races.py                # tested race odds -> data/outputs/early/ (run after the backtests, before the export)
.venv\Scripts\python scripts\2026-12-14_export_lab_dashboard.py              # dashboard JSON -> data/outputs/dashboard/
.venv\Scripts\python scripts\2026-12-19_pull_league_history.py --start 1951  # cached; NBA.com player totals 1951-52 -> now
.venv\Scripts\python scripts\2026-12-19_pull_star_ages.py                    # cached; ages of pre-1996 stars
.venv\Scripts\python scripts\2026-12-19_compare_eras.py                      # Aim 2 v1 scores, checks, today's stars -> data/outputs/eras/
.venv\Scripts\python scripts\2026-12-20_compare_era_fixes.py                 # Aim 2 v2: cap, re-standardise, vote weights -> data/outputs/eras_v2/
.venv\Scripts\python scripts\2026-12-24_era_v3_robustness.py                # Aim 2 v3: rank ranges, league strength (about 1 min; run after v2) -> data/outputs/eras_v3/
.venv\Scripts\python scripts\2026-12-20_pull_espn_news.py                    # weekly, by hand: ESPN news -> news_items.parquet
pytest tests/test_waiver.py -k <name>    # single test
python scripts/run_waiver_analysis.py --run-mode sample --punt-strategy balanced
python scripts/rank_points_draft_board.py --run-mode sample   # points league; live mode refuses MOCK data
```

The waiver run takes `--free-agent-path`, `--roster-path`, `--free-agent-projection-path` and `--roster-projection-path`, all defaulting to the sample files in `data/`. It runs in the same `.venv`.

## Architecture

- `src/nba_fantasy/` is the library:
  - `scoring.py`: 9-cat z-scores, punt strategies, volume-weighted FG%/FT%
  - `points.py`: points-league projected points, durability multiplier (floor 0.6), ranking
  - `team_needs.py`: category profile, weak categories, fit score
  - `waiver.py`: rank available players and rostered players, pair adds with drops
  - `recommendations.py`: tiers and confidence labels
  - `snapshots.py` / `raw_capture.py`: Flaim JSON → dated CSV snapshots, with file hashes
  - `data_quality.py`: gates
  - `reporting.py`
- `scripts/` are thin entry points over `src/`. `run_waiver_analysis.py` is the main waiver workflow's command line; its logic lives in `src/nba_fantasy/waiver_run.py` (moved 2026-12-12), and it writes a run manifest row to `data/run_manifests/waiver_run_manifest_index.csv`.
- `.claude/` (from nba-fantasy):
  - The **`draft-cheatsheet` skill** branches on league format and runs the deterministic ranking code. It never reasons rankings out by hand.
  - **`news-scanner`** and **`trade-proposer`** agents run on request only, not on a schedule.
- `prompts/flaim_*.md` hold the connector prompt for each decision. `references/project_full_instructions.md` holds the full policy in YAML blocks.

## Rules (from `references/project_full_instructions.md`)

- Every run has a **run mode**, `sample` or `live`. Never give live advice from sample data, sample projections or the MOCK points data in `data/raw/points_league/`.
- Keep raw connector output and transformed snapshots. Use file hashes, run IDs for same-day reruns, and the manifest index.
- No add/drop recommendation without projection data **and** team-fit context.
- Never score a missing projection as average without flagging it. FG% and FT% are impact-weighted by volume, not raw percentages. Turnovers count in balanced mode.
- Points weights come only from the real league settings. Unknown durability = 1.0, never guessed.
- DraftKings is optional schedule context only. If it fails, carry on without it.
