#!/usr/bin/env bash
# Purpose : award_votes.parquet was re-parsed on 2026-12-19 with 1956-1996 pages added (Aim 2).
#           The award models only use 1996-97+ seasons, so their results should not move.
#           This reruns the four backtests and diffs each summary.csv against the copy
#           from before the re-parse. Date: 2026-12-19.
# RETIRED 2026-12-23: the backtests now write to <award>/dev/ (references/holdout_protocol.md),
#           so this would compare a file with itself and always say "same". Kept as a record.
# Inputs  : data/outputs/{roy,mip,mvp,dpoy}/summary.csv (from the earlier runs)
# Outputs : data/outputs/<award>/summary_before_2026-12-19.csv; prints "same" or the diff
# Run     : bash scripts/2026-12-19_check_award_backtests_unchanged.sh   (from the repo root)
set -euo pipefail
PY=.venv/Scripts/python
for a in roy mip mvp dpoy; do
  cp "data/outputs/$a/summary.csv" "data/outputs/$a/summary_before_2026-12-19.csv"
done
$PY scripts/2026-12-13_backtest_roy_model.py > /dev/null
$PY scripts/2026-12-13_backtest_mip_model.py > /dev/null
$PY scripts/2026-12-13_backtest_mvp_model.py > /dev/null
$PY scripts/2026-12-14_backtest_dpoy_model.py > /dev/null
for a in roy mip mvp dpoy; do
  if diff -q "data/outputs/$a/summary_before_2026-12-19.csv" "data/outputs/$a/summary.csv" > /dev/null; then
    echo "$a: same"
  else
    echo "$a: CHANGED"; diff "data/outputs/$a/summary_before_2026-12-19.csv" "data/outputs/$a/summary.csv" | head -20
  fi
done
