#!/usr/bin/env bash
# Isolated research workflow; official submission gate stays separate.
set -euo pipefail
evaluator_rc=$1
source_json=$2
provenance=$3
safe_dir=$4
raw_log=$5
[[ "$evaluator_rc" =~ ^[0-9]+$ ]] && (( evaluator_rc <= 255 ))
mkdir -p "$safe_dir"
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
set +e
python3 "$script_dir/collect_pilot.py" "$source_json" "$provenance" "$safe_dir/pilot-summary.json"
collector_rc=$?
set -e
printf '{"evaluator_exit_code":%d,"collector_exit_code":%d}\n' "$evaluator_rc" "$collector_rc" > "$safe_dir/pilot-exits.json"
python3 "$script_dir/measurement_status.py" "$safe_dir/pilot-summary.json" "$source_json" "$raw_log" "$evaluator_rc" "$collector_rc" "$safe_dir/measurement-status.json"
