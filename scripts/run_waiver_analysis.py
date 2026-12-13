"""Command-line entry point for the waiver-wire workflow.

Purpose: parse arguments, run the analysis, save the report, run manifest and index row.
    The logic lives in src/nba_fantasy/waiver_run.py (moved there 2026-12-12); this file
    only wires paths and arguments together.
Inputs: Flaim snapshot CSVs in data/league_snapshots/, projections in data/interim/,
    raw Flaim JSON in data/raw/.
Outputs: data/outputs/waiver_wire_report_<run_id>.md (+ latest copy), and
    data/run_manifests/waiver_run_manifest_<run_id>.json plus the index CSV.
How to run (repo root):
    python scripts/run_waiver_analysis.py --run-mode sample --punt-strategy balanced
"""

from pathlib import Path
import argparse
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from nba_fantasy.waiver_run import (  # noqa: E402  (needs src/ on the path first)
    ALLOWED_RUN_MODES,
    append_manifest_index,
    build_manifest_index_record,
    get_environment_metadata,
    get_run_id,
    run_waiver_analysis,
    save_latest_copy,
    save_package_environment_exports,
    save_run_manifest,
    validate_run_mode,
)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run the NBA fantasy waiver-wire analysis workflow."
    )

    parser.add_argument(
        "--run-mode",
        choices=sorted(ALLOWED_RUN_MODES),
        default="sample",
        help="Use 'sample' for sample Flaim-style data or 'live' for manually captured live Flaim output.",
    )

    parser.add_argument(
        "--punt-strategy",
        default="balanced",
        help="Named punt strategy to use for 9-category scoring.",
    )

    parser.add_argument(
        "--weak-category-count",
        type=int,
        default=3,
        help="Number of weak team categories to identify.",
    )

    parser.add_argument(
        "--drop-candidate-count",
        type=int,
        default=5,
        help="Number of rostered drop candidates to compare.",
    )

    parser.add_argument(
        "--top-add-count",
        type=int,
        default=5,
        help="Number of top free-agent adds to compare.",
    )

    parser.add_argument(
        "--free-agent-path",
        default=str(
            PROJECT_ROOT
            / "data"
            / "league_snapshots"
            / "flaim_free_agents_snapshot_sample.csv"
        ),
        help="Path to Flaim free-agent snapshot CSV.",
    )

    parser.add_argument(
        "--roster-path",
        default=str(
            PROJECT_ROOT
            / "data"
            / "league_snapshots"
            / "flaim_roster_snapshot_sample.csv"
        ),
        help="Path to Flaim roster snapshot CSV.",
    )

    parser.add_argument(
        "--free-agent-projection-path",
        default=str(PROJECT_ROOT / "data" / "interim" / "sample_player_projections.csv"),
        help="Path to free-agent projection CSV.",
    )

    parser.add_argument(
        "--roster-projection-path",
        default=str(PROJECT_ROOT / "data" / "interim" / "sample_roster_projections.csv"),
        help="Path to roster projection CSV.",
    )

    return parser


def parse_args(args: list[str] | None = None) -> argparse.Namespace:
    parser = build_arg_parser()
    parsed_args = parser.parse_args(args=args)
    parsed_args.run_mode = validate_run_mode(parsed_args.run_mode)
    return parsed_args


def main(args: list[str] | None = None) -> None:
    parsed_args = parse_args(args=args)

    raw_dir = PROJECT_ROOT / "data" / "raw"
    output_dir = PROJECT_ROOT / "data" / "outputs"
    manifest_dir = PROJECT_ROOT / "data" / "run_manifests"
    prompt_dir = PROJECT_ROOT / "prompts"

    output_dir.mkdir(parents=True, exist_ok=True)
    manifest_dir.mkdir(parents=True, exist_ok=True)

    run_id = get_run_id()
    date_stamp = run_id[:10]

    raw_roster_path = raw_dir / "flaim_roster_raw_latest.json"
    raw_free_agents_path = raw_dir / "flaim_free_agents_raw_latest.json"

    free_agent_path = Path(parsed_args.free_agent_path)
    roster_path = Path(parsed_args.roster_path)
    free_agent_projection_path = Path(parsed_args.free_agent_projection_path)
    roster_projection_path = Path(parsed_args.roster_projection_path)

    flaim_prompt_path = prompt_dir / "flaim_waiver_snapshot_capture.md"

    run_output_path = output_dir / f"waiver_wire_report_{run_id}.md"
    latest_output_path = output_dir / "waiver_wire_report.md"
    manifest_path = manifest_dir / f"waiver_run_manifest_{run_id}.json"
    manifest_index_path = manifest_dir / "waiver_run_manifest_index.csv"

    saved_report_path = run_waiver_analysis(
        free_agent_path=free_agent_path,
        free_agent_projection_path=free_agent_projection_path,
        roster_path=roster_path,
        roster_projection_path=roster_projection_path,
        output_path=run_output_path,
        punt_strategy=parsed_args.punt_strategy,
        weak_category_count=parsed_args.weak_category_count,
        drop_candidate_count=parsed_args.drop_candidate_count,
        top_add_count=parsed_args.top_add_count,
        run_mode=parsed_args.run_mode,
    )

    latest_report_path = save_latest_copy(
        source_path=saved_report_path,
        latest_path=latest_output_path,
    )

    environment_exports = save_package_environment_exports(
        output_dir=manifest_dir,
        run_id=run_id,
        project_root=PROJECT_ROOT,
    )

    environment_metadata = get_environment_metadata()

    saved_manifest_path = save_run_manifest(
        manifest_path=manifest_path,
        run_id=run_id,
        run_date=date_stamp,
        run_mode=parsed_args.run_mode,
        raw_roster_path=raw_roster_path,
        raw_free_agents_path=raw_free_agents_path,
        free_agent_path=free_agent_path,
        free_agent_projection_path=free_agent_projection_path,
        roster_path=roster_path,
        roster_projection_path=roster_projection_path,
        report_path=saved_report_path,
        latest_report_path=latest_report_path,
        pip_freeze_path=environment_exports["pip_freeze"],
        conda_env_path=environment_exports["conda_env_export"],
        pip_freeze_success=environment_exports["pip_freeze_success"],
        conda_env_export_success=environment_exports["conda_env_export_success"],
        flaim_prompt_path=flaim_prompt_path,
        punt_strategy=parsed_args.punt_strategy,
        weak_category_count=parsed_args.weak_category_count,
        drop_candidate_count=parsed_args.drop_candidate_count,
        top_add_count=parsed_args.top_add_count,
        environment_metadata=environment_metadata,
    )

    index_record = build_manifest_index_record(
        run_id=run_id,
        run_date=date_stamp,
        run_mode=parsed_args.run_mode,
        manifest_path=saved_manifest_path,
        report_path=saved_report_path,
        latest_report_path=latest_report_path,
        punt_strategy=parsed_args.punt_strategy,
        weak_category_count=parsed_args.weak_category_count,
        drop_candidate_count=parsed_args.drop_candidate_count,
        top_add_count=parsed_args.top_add_count,
        environment_metadata=environment_metadata,
    )

    saved_index_path = append_manifest_index(
        index_path=manifest_index_path,
        record=index_record,
    )

    print(f"\nRun ID: {run_id}")
    print(f"Run mode: {parsed_args.run_mode}")
    print(f"Punt strategy: {parsed_args.punt_strategy}")
    print(f"Weak category count: {parsed_args.weak_category_count}")
    print(f"Drop candidate count: {parsed_args.drop_candidate_count}")
    print(f"Top add count: {parsed_args.top_add_count}")
    print(f"Saved run waiver-wire report to: {saved_report_path}")
    print(f"Saved latest waiver-wire report to: {latest_report_path}")
    print(f"Saved pip freeze export to: {environment_exports['pip_freeze']}")
    print(f"Saved conda env export to: {environment_exports['conda_env_export']}")
    print(f"Saved waiver run manifest to: {saved_manifest_path}")
    print(f"Updated waiver manifest index at: {saved_index_path}")


if __name__ == "__main__":
    main()
