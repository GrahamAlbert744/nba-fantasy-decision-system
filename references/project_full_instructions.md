# Full Instructions for NBA Fantasy Decision System

Below is the safe refresh, development, and operating workflow for a Python + Flaim Fantasy decision-support system for a Yahoo NBA 9-category fantasy basketball league.

The bias of this project is toward:

- small controlled connector captures
- cached local snapshots
- reproducible Python workflows
- explicit run manifests
- file hashes
- Git commit tracking
- no silent score inflation
- no unverified live-data assumptions
- no blind add/drop/trade recommendations
- human review before fantasy actions

---

# Project Purpose

Build a Python + Flaim Fantasy decision system for a Yahoo NBA fantasy basketball league.

The system should help Graham make data-informed decisions for:

1. Drafting players
2. Starting and sitting players
3. Adding free agents
4. Dropping players
5. Proposing trades
6. Evaluating incoming trades
7. Tracking team category strengths and weaknesses
8. Accounting for injuries, schedule volume, player role, and league context

The system does not make automatic roster moves.

The goal is to produce a structured decision-support workflow that combines:

- Flaim Fantasy connector data
- Yahoo league context
- local raw JSON captures
- transformed roster/free-agent snapshots
- projection data
- 9-category scoring
- team category needs
- add/drop comparison logic
- markdown reports
- run manifests
- environment metadata
- GitHub version control

---

# Guiding Policy

```yaml
nba_fantasy_refresh_policy:
  principles:
    - preflight_local_repo_before_connector_capture
    - use_flaim_as_primary_yahoo_league_context_source
    - preserve_raw_connector_outputs
    - preserve_transformed_snapshot_outputs
    - never_treat_sample_data_as_live_advice
    - separate_sample_runs_from_live_runs
    - use_projection_data_for_scoring
    - use_flaim_data_for_league_availability_and_roster_context
    - use_file_hashes_for_auditability
    - use_run_ids_for_same_day_reruns
    - use_manifest_index_for_run_history
    - no_add_drop_decision_without_projection_and_team_fit_context
    - no_trade_recommendation_without_both_team_contexts
    - no_start_sit_recommendation_without_schedule_and injury context
    - commit_code_docs_and_small_audit_outputs_after_clean_milestones
    - keep_large_raw_payloads_and_sensitive_files_out_of_git
```

Important project rules:

```yaml
project_rules:
  platform: "Yahoo"
  sport: "basketball"
  league_id: "466.l.3706"
  team_id: "9"
  season_year: 2025
  season_label: "2025-26"
  league_name: "Lou Williams Memorial League"
  team_name: "Dame Time Management"
  fantasy_format: "Yahoo 9-category basketball"
  primary_connector: "Flaim Fantasy"
  optional_connector: "DraftKings only if useful for schedule/game context"

  outputs_are:
    - waiver_reports
    - manifest_files
    - manifest_index
    - roster_snapshots
    - free_agent_snapshots
    - draft_boards
    - start_sit_reports
    - trade_evaluation_reports
    - data_quality_reports
    - human_review_notes

  outputs_are_not:
    - automatic_roster_moves
    - guaranteed_fantasy_advice
    - gambling_advice
    - injury_certainty
    - confirmed_live_data_unless_run_mode_is_live_and_inputs_are_verified
```

---

# 1. Preflight Stage

## Inputs

```yaml
preflight_inputs:
  project_path:
    - C:\Users\graha\Documents\Data_Projects\nba-fantasy-decision-system

  conda_environment:
    - nba-fantasy

  configs_and_references:
    - references/assumptions_log.md
    - references/data_dictionary.md
    - references/flaim_live_capture_checklist.md
    - references/project_full_instructions.md
    - prompts/flaim_waiver_snapshot_capture.md

  current_data_files:
    - data/raw/flaim_roster_raw_latest.json
    - data/raw/flaim_free_agents_raw_latest.json
    - data/league_snapshots/flaim_roster_snapshot_sample.csv
    - data/league_snapshots/flaim_free_agents_snapshot_sample.csv
    - data/interim/sample_player_projections.csv
    - data/interim/sample_roster_projections.csv

  current_outputs:
    - data/outputs/waiver_wire_report.md
    - data/outputs/waiver_wire_report_YYYY_MM_DD_HHMMSS.md
    - data/run_manifests/waiver_run_manifest_YYYY_MM_DD_HHMMSS.json
    - data/run_manifests/waiver_run_manifest_index.csv
```

## Preflight Checks

```yaml
preflight_checks:
  local_environment:
    check:
      - conda_environment_active
      - python_version_available
      - pandas_imports_successfully
      - pytest_available
      - project_root_is_correct
    expected_environment: nba-fantasy

  git_state:
    check:
      - git_status_reviewed
      - branch_is_main_or_intended_feature_branch
      - no_uncommitted_work_unless_intentional
      - remote_origin_points_to_project_repo

  project_structure:
    required_directories:
      - data/raw
      - data/interim
      - data/processed
      - data/league_snapshots
      - data/outputs
      - data/run_manifests
      - notebooks
      - prompts
      - references
      - scripts
      - src/nba_fantasy
      - tests

  prior_outputs:
    check:
      - latest_waiver_report_exists_if_prior_run_completed
      - manifest_index_exists_after_phase_3Y
      - assumptions_log_updated_after_each_phase
      - tests_pass_before_new_phase
```

## Standard Preflight Commands

```bat
conda activate nba-fantasy
cd %USERPROFILE%\Documents\Data_Projects\nba-fantasy-decision-system
git status
pytest
```

---

# 2. Connector Policy

## Primary Connector: Flaim Fantasy

Flaim Fantasy is the primary connector.

Use Flaim for:

```yaml
flaim_allowed_uses:
  - league_settings
  - team_roster
  - team_context
  - standings
  - free_agents
  - available_players
  - player_positions
  - injury_status_flags_if_available
  - matchup_context_if_available
  - other_team_rosters_for_trade_analysis_if_available
```

Current Flaim context:

```yaml
flaim_current_context:
  platform: yahoo
  sport: basketball
  league_id: "466.l.3706"
  team_id: "9"
  season_year: 2025
  season: "2025-26"
  league_name: "Lou Williams Memorial League"
  team_name: "Dame Time Management"
```

## Optional Connector: DraftKings

DraftKings is optional.

```yaml
draftkings_policy:
  use_status: optional
  allowed_if:
    - schedule_context_is_needed
    - team_game_context_is_available
    - connector_access_works
  not_allowed_as:
    - core_fantasy_scoring_source
    - replacement_for_yahoo_league_context
    - required_dependency_for_waiver_workflow
```

If DraftKings fails or returns access errors, do not block the project.

---

# 3. Run Mode Policy

Every waiver run must have a run mode.

```yaml
run_modes:
  sample:
    meaning:
      - uses sample Flaim-style raw JSON
      - uses sample snapshot CSVs
      - uses sample projection data
      - suitable_for_pipeline_testing_only

  live:
    meaning:
      - uses live Flaim-captured roster JSON
      - uses live Flaim-captured free-agent JSON
      - uses snapshots generated from those live raw files
      - uses current projection data
      - suitable_for_real_decision_support_after_human_review
```

Default run mode:

```yaml
default_run_mode: sample
```

Rules:

```yaml
run_mode_rules:
  use_sample_if:
    - any_raw_connector_data_is_sample
    - projections_are_sample
    - snapshots_are_sample
    - capture_date_does_not_match_decision_date
    - live_status_is_uncertain

  use_live_only_if:
    - roster_raw_json_was_captured_live_from_flaim
    - free_agent_raw_json_was_captured_live_from_flaim
    - snapshots_were_generated_from_live_raw_json
    - projections_are_current
    - manifest_points_to_correct_live_inputs
    - report_date_matches_decision_date
```

---

# 4. Flaim Raw Capture Stage

## Current Status

The current connected Yahoo basketball season is complete/postdraft. Therefore, the project currently uses sample Flaim-style JSON as a historical test case.

## Live Flaim Capture Workflow

When the league is active, use:

```text
prompts/flaim_waiver_snapshot_capture.md
```

Expected local raw output paths:

```yaml
raw_flaim_outputs:
  roster_latest:
    - data/raw/flaim_roster_raw_latest.json
  free_agents_latest:
    - data/raw/flaim_free_agents_raw_latest.json
  optional_dated_roster:
    - data/raw/flaim_roster_raw_YYYY_MM_DD.json
  optional_dated_free_agents:
    - data/raw/flaim_free_agents_raw_YYYY_MM_DD.json
```

## Flaim Capture Rules

```yaml
flaim_capture_rules:
  required_metadata:
    - platform
    - sport
    - league_id
    - league_name
    - team_id
    - team_name
    - season_year
    - season_label
    - capture_date
    - capture_method
    - run_mode

  roster_required_fields:
    - player
    - player_key_if_available
    - player_id_if_available
    - nba_team
    - eligible_positions
    - roster_slot
    - injury_status_if_available

  free_agent_required_fields:
    - player
    - player_key_if_available
    - player_id_if_available
    - nba_team
    - eligible_positions
    - percent_owned_if_available
    - injury_status_if_available
```

---

# 5. Raw JSON to Snapshot Stage

Raw Flaim-style JSON should be transformed into stable local CSV snapshots.

```yaml
snapshot_outputs:
  stable_latest:
    - data/league_snapshots/flaim_roster_snapshot_sample.csv
    - data/league_snapshots/flaim_free_agents_snapshot_sample.csv

  dated_archive:
    - data/league_snapshots/flaim_roster_snapshot_YYYY_MM_DD.csv
    - data/league_snapshots/flaim_free_agents_snapshot_YYYY_MM_DD.csv
```

Current command:

```bat
python scripts\save_raw_flaim_samples.py
python scripts\build_flaim_snapshot_samples.py
```

Snapshot rules:

```yaml
snapshot_rules:
  preserve:
    - player_name
    - player_key
    - player_id
    - nba_team
    - eligible_positions
    - roster_slot
    - injury_status
    - source_context_if_available

  reject_or_hold_if:
    - missing_player_name
    - duplicate_player_with_conflicting_metadata
    - missing_roster_slot_for_rostered_player
    - missing_team_context_for_live_run

  flag_if:
    - injury_status_present
    - position_missing
    - player_id_missing
    - player_key_missing
    - percent_owned_missing
```

---

# 6. Projection Data Stage

The waiver workflow currently uses sample projection files.

```yaml
projection_inputs:
  free_agent_projection_file:
    - data/interim/sample_player_projections.csv
  roster_projection_file:
    - data/interim/sample_roster_projections.csv
```

Required projection fields:

```yaml
projection_required_fields:
  identity:
    - player

  counting_stats:
    - pts
    - reb
    - ast
    - stl
    - blk
    - threes
    - to

  percentage_stats:
    - fg_pct
    - fga
    - ft_pct
    - fta
```

Projection rules:

```yaml
projection_rules:
  reject_if:
    - player_missing
    - all_projection_stats_missing
    - fg_pct_outside_0_to_1
    - ft_pct_outside_0_to_1
    - negative_counting_stats

  flag_if:
    - projection_source_unknown
    - projection_date_missing
    - player_missing_from_projection_file
    - injury_status_conflicts_with_projection
```

Known limitation:

```yaml
projection_limitations:
  - projections_are_currently_sample_data
  - no_real_projection_ingestion_yet
  - no_projection_source_metadata_yet
  - no_projection_update_frequency_yet
```

---

# 7. 9-Category Scoring Stage

The project uses a 9-category scoring model.

Expected categories:

```yaml
nine_category_format:
  positive_categories:
    - pts
    - reb
    - ast
    - stl
    - blk
    - threes
    - fg_impact
    - ft_impact

  negative_categories:
    - to
```

Scoring logic:

```yaml
scoring_logic:
  counting_categories:
    method: z_score

  turnovers:
    method: negative_z_score

  field_goal_percentage:
    method: volume_weighted_percentage_impact
    formula: "(player_fg_pct - pool_avg_fg_pct) * fga"

  free_throw_percentage:
    method: volume_weighted_percentage_impact
    formula: "(player_ft_pct - pool_avg_ft_pct) * fta"
```

Punt strategies:

```yaml
punt_strategies:
  - balanced
  - punt_fg
  - punt_ft
  - punt_to
  - punt_pts
  - punt_reb
  - punt_ast
  - punt_stl
  - punt_blk
  - punt_threes
  - custom_future
```

Scoring rules:

```yaml
scoring_rules:
  never_do:
    - score_missing_projection_as_average_without_flag
    - treat_raw_fg_pct_as_equal_to_fg_impact
    - treat_raw_ft_pct_as_equal_to_ft_impact
    - ignore_turnovers_in_balanced_mode
    - make_live_recommendations_from_sample_projections

  always_do:
    - preserve_category_z_scores
    - preserve_total_9cat_z
    - preserve_punt_strategy
    - record_parameters_in_manifest
```

---

# 8. Team Category Needs Stage

The workflow calculates team category profile from rostered players.

```yaml
team_needs_stage:
  input:
    - ranked_roster_with_category_z_scores

  outputs:
    - team_category_profile
    - weak_categories
    - category_fit_scores
```

Rules:

```yaml
team_needs_rules:
  identify_weak_categories:
    default_count: 3

  category_fit_logic:
    use:
      - weak_categories
      - free_agent_category_z_scores
      - add_drop_delta
    do_not_use:
      - vibes_only
      - player_name_bias
      - draft_capital_bias_without_context
```

---

# 9. Waiver / Add-Drop Analysis Stage

Current command:

```bat
python scripts\run_waiver_analysis.py --run-mode sample
```

Optional parameters:

```bat
python scripts\run_waiver_analysis.py --run-mode sample --weak-category-count 4 --drop-candidate-count 6 --top-add-count 6
```

Waiver workflow:

```yaml
waiver_workflow:
  steps:
    - load_free_agent_snapshot
    - load_roster_snapshot
    - load_free_agent_projections
    - load_roster_projections
    - rank_available_players
    - rank_rostered_players
    - calculate_team_category_profile
    - identify_weak_categories
    - identify_drop_candidates
    - create_add_drop_recommendations
    - add_category_fit_score
    - add_recommendation_labels
    - build_markdown_report
    - save_latest_report
    - save_timestamped_report
    - save_run_manifest
    - append_manifest_index
```

Recommended waiver output:

```yaml
waiver_outputs:
  reports:
    - data/outputs/waiver_wire_report.md
    - data/outputs/waiver_wire_report_YYYY_MM_DD_HHMMSS.md

  manifests:
    - data/run_manifests/waiver_run_manifest_YYYY_MM_DD_HHMMSS.json
    - data/run_manifests/waiver_run_manifest_index.csv

  environment_exports:
    - data/run_manifests/pip_freeze_YYYY_MM_DD_HHMMSS.txt
    - data/run_manifests/conda_env_YYYY_MM_DD_HHMMSS.yml
```

Waiver recommendation rules:

```yaml
waiver_recommendation_rules:
  recommend_add_drop_only_if:
    - free_agent_has_projection
    - drop_candidate_has_projection
    - value_delta_is_positive_or_category_fit_is_strong
    - player_status_is_reviewed
    - run_mode_is_understood

  flag_for_human_review_if:
    - player_is_GTD
    - player_is_injured
    - projection_missing
    - role_uncertain
    - category_fit_conflicts_with_total_value
    - recommendation_depends_on_sample_data

  never_do:
    - call_sample_report_real_advice
    - recommend_dropping_IR_player_without_roster_slot_logic
    - ignore_injury_status
    - ignore_team_category_needs
```

---

# 10. Manifest and Audit Stage

Every waiver run should create a manifest.

Manifest should include:

```yaml
manifest_required_sections:
  - run_id
  - run_date
  - run_mode
  - workflow
  - environment
  - environment_exports
  - connector_capture
  - raw_inputs
  - transformed_inputs
  - projection_inputs
  - outputs
  - parameters
  - known_limitations
```

File metadata should include:

```yaml
file_record_fields:
  - path
  - exists
  - size_bytes
  - sha256
```

Environment metadata should include:

```yaml
environment_metadata:
  - created_at
  - project_root
  - script
  - command
  - git_commit_hash
  - git_branch
  - git_is_dirty
  - python_version
  - python_executable
  - pandas_version
  - platform
```

Manifest index:

```yaml
manifest_index:
  path:
    - data/run_manifests/waiver_run_manifest_index.csv

  fields:
    - run_id
    - run_date
    - run_mode
    - workflow
    - created_at
    - manifest_path
    - report_path
    - latest_report_path
    - punt_strategy
    - weak_category_count
    - drop_candidate_count
    - top_add_count
    - git_commit_hash
    - git_branch
    - git_is_dirty
    - python_version
    - pandas_version
```

Rules:

```yaml
manifest_rules:
  authoritative_record:
    - timestamped_json_manifest

  convenience_record:
    - waiver_run_manifest_index_csv

  latest_report:
    - convenience_only
    - not_authoritative_for_audit

  timestamped_report:
    - use_for_audit
    - use_for_historical_comparison
```

---

# 11. Draft Assistant Stage

Draft assistant is not yet implemented.

Future draft workflow:

```yaml
draft_assistant:
  inputs:
    - player_projection_file
    - yahoo_league_settings
    - draft_board
    - already_drafted_players
    - my_current_roster
    - punt_strategy
    - roster_slot_settings

  outputs:
    - draft_board_rankings
    - best_available_players
    - suggested_pick
    - backup_picks
    - category_strengths_after_pick
    - category_weaknesses_after_pick
    - punt_strategy_fit
    - risk_notes
```

Draft rules:

```yaml
draft_rules:
  always_account_for:
    - players_already_drafted
    - roster_slots
    - category_balance
    - punt_strategy
    - injury_risk
    - positional_flexibility
    - scarce_categories

  never_do:
    - draft_by_total_value_only_without_roster_context
    - ignore_category_build
    - ignore player_availability
```

---

# 12. Start/Sit Stage

Start/sit module is not yet implemented.

Future start/sit workflow:

```yaml
start_sit_optimizer:
  inputs:
    - current_roster
    - weekly_schedule
    - games_remaining
    - injury_status
    - player_projection
    - roster_slots
    - team_category_needs
    - opponent_context_if_available

  labels:
    - start
    - sit
    - stream
    - hold
    - monitor
    - injury_watch
    - drop_candidate
```

Start/sit rules:

```yaml
start_sit_rules:
  start_if:
    - strong_projection
    - multiple_games
    - helps_weak_categories
    - healthy_or_probable

  sit_or_monitor_if:
    - injured_or_GTD
    - low_games_volume
    - weak_projection
    - poor_category_fit
    - role_uncertain

  never_do:
    - ignore_games_played
    - ignore_injury_status
    - ignore_roster_slot_constraints
```

---

# 13. Trade Analyzer Stage

Trade analyzer is not yet implemented.

Future trade workflow:

```yaml
trade_analyzer:
  inputs:
    - my_roster
    - other_team_rosters
    - standings
    - category_strengths
    - category_weaknesses
    - player_projections
    - injury_status
    - punt_strategy

  outputs:
    - buy_low_targets
    - sell_high_candidates
    - fair_trade_proposals
    - overpay_warnings
    - category_before_after_table
    - acceptance_likelihood_notes
```

Trade rules:

```yaml
trade_rules:
  evaluate_trade_using:
    - rest_of_season_value
    - category_fit
    - injury_risk
    - roster_slots
    - other_team_needs
    - fairness

  never_do:
    - evaluate_trade_by_name_value_only
    - ignore_category_fit
    - ignore injured_players
    - assume_other_manager_accepts_without_reason
```

---

# 14. Data Quality Gate Stage

No player-level recommendation should be trusted without data-quality flags.

```yaml
data_quality_gate:
  required_for_ranked_player:
    - player
    - projection_exists
    - team_or_nba_team
    - position
    - status_field_available_or_blank
    - total_9cat_z
    - category_z_scores

  reject_if:
    - player_missing
    - projection_missing_for_core_stats
    - duplicate_player_conflict
    - invalid_percentages
    - invalid_negative_stats

  hold_if:
    - injury_status_uncertain
    - player_team_mismatch
    - name_join_uncertain
    - roster_slot_missing_for_rostered_player
    - current_role_unclear

  flag_if:
    - GTD
    - injured
    - low_minutes_risk
    - role_change_possible
    - sample_projection
    - sample_snapshot
```

---

# 15. Standard Development Workflow

Start every coding phase with:

```bat
conda activate nba-fantasy
cd %USERPROFILE%\Documents\Data_Projects\nba-fantasy-decision-system
git status
pytest
```

Then run current pipeline:

```bat
python scripts\save_raw_flaim_samples.py
python scripts\build_flaim_snapshot_samples.py
python scripts\run_waiver_analysis.py --run-mode sample
```

After edits:

```bat
pytest
python scripts\save_raw_flaim_samples.py
python scripts\build_flaim_snapshot_samples.py
python scripts\run_waiver_analysis.py --run-mode sample
git status
```

Commit only after:

```yaml
commit_ready_if:
  - tests_pass
  - pipeline_runs
  - expected_outputs_created
  - assumptions_log_updated
  - no_unexpected_files_in_git_status
```

Standard commit pattern:

```bat
git status
git add <changed_files>
git commit -m "<short clear phase message>"
git push
git status
```

---

# 16. Files That Should Usually Be Committed

```yaml
commit_these:
  source_code:
    - src/nba_fantasy/*.py
    - scripts/*.py
    - tests/*.py

  docs:
    - README.md
    - references/*.md
    - prompts/*.md

  small_sample_data:
    - data/interim/sample_player_projections.csv
    - data/interim/sample_roster_projections.csv
    - data/league_snapshots/*sample*.csv

  small_audit_outputs:
    - selected markdown reports
    - selected manifest examples
```

---

# 17. Files That Should Usually Not Be Committed

```yaml
do_not_commit_by_default:
  sensitive_or_large:
    - .env
    - secrets
    - API tokens
    - large raw connector payloads
    - private league exports if sensitive

  noisy_generated_outputs:
    - excessive repeated pip_freeze files
    - excessive repeated conda_env files
    - excessive repeated timestamped reports
    - excessive repeated run manifests
```

Use judgment. Small sample files are acceptable. Large or sensitive raw data should stay local unless intentionally versioned.

---

# 18. Current Phase Status

Completed or mostly completed:

```yaml
completed_phases:
  - Phase 0: repo/env/project structure
  - Phase 1: league audit
  - Phase 2: 9-category scoring model
  - Phase 3A: connector audit
  - Phase 3B: validation/schema checks
  - Phase 3C: join Flaim free agents to projections
  - Phase 3D: add/drop comparison
  - Phase 3E: category-fit add/drop logic
  - Phase 3F: waiver markdown report
  - Phase 3G: recommendation tiers/confidence labels
  - Phase 3H: reusable waiver workflow
  - Phase 3I: Flaim snapshot helpers
  - Phase 3J: waiver workflow uses snapshot CSVs
  - Phase 3K: dated waiver reports
  - Phase 3L: dated Flaim snapshot CSVs
  - Phase 3M: run manifest
  - Phase 3N: prompt library integration
  - Phase 3O: raw Flaim JSON capture helpers
  - Phase 3P: raw JSON paths in waiver manifest
  - Phase 3Q: SHA-256 file hashes in waiver manifest
  - Phase 3R: Git and environment metadata in manifest
  - Phase 3S: package environment exports
  - Phase 3T: Flaim prompt/output capture metadata
  - Phase 3U: live Flaim capture checklist
  - Phase 3V: sample/live run mode
  - Phase 3W: command-line arguments
  - Phase 3X: run IDs and timestamped manifests
  - Phase 3Y: waiver run manifest index
```

Next likely phase:

```yaml
next_phase:
  Phase_3Z:
    name: Add recommendation summary fields to manifest index
    examples:
      - top_add
      - top_drop
      - best_value_delta
      - weak_categories
      - recommendation_count
      - high_confidence_count
```

---

# 19. Known Limitations

```yaml
known_limitations:
  current_data:
    - still_uses_sample_projection_data
    - live_flaim_capture_not_automated_from_python
    - current_connected_season_is_complete_postdraft
    - raw_json_capture_is_manual_or_sample_based

  current_model:
    - no_real_projection_ingestion_yet
    - no_schedule_volume_module_yet
    - no_weekly_start_sit_module_yet
    - no_trade_analyzer_yet
    - no_draft_assistant_yet
    - no injury severity model yet
    - no transaction limit logic yet
    - no waiver priority logic yet

  current_manifest:
    - does_not_record_flaim_request_ids
    - does_not_record_flaim_response_timestamps_from_connector
    - does_not_summarize_top_recommendations_in_index_yet
```

---

# 20. Decision Rule

Use this project as a decision-support system, not an autopilot.

```yaml
final_decision_rule:
  trust_level_by_run_mode:
    sample:
      interpretation: pipeline_test_only
      actionability: do_not_use_for_real_roster_moves

    live:
      interpretation: decision_support
      actionability: review_before_action

  before_real_roster_action_confirm:
    - run_mode_is_live
    - raw_flaim_data_is_current
    - projections_are_current
    - player_injury_status_is_current
    - schedule_context_is_considered_if_relevant
    - recommendation_makes_category_sense
    - human_review_completed
```
