#!/usr/bin/env bash
# Evaluate the structured report independently of the official runner exit code.
# No raw evaluator logs, prompts, or files are copied into safe-evidence.
set -euo pipefail
evaluator_rc=$1
source_json=$2
provenance=$3
safe_dir=$4
[[ "$evaluator_rc" =~ ^[0-9]+$ ]] && (( evaluator_rc <= 255 ))
mkdir -p "$safe_dir"
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
set +e
python3 "$script_dir/collect_pilot.py" "$source_json" "$provenance" "$safe_dir/pilot-summary.json"
collector_rc=$?
set -e
printf '{"evaluator_exit_code":%d,"collector_exit_code":%d}\n' "$evaluator_rc" "$collector_rc" > "$safe_dir/pilot-exits.json"
# A runner error never becomes a success. A structured-report error also fails.
if (( evaluator_rc != 0 )); then exit "$evaluator_rc"; fi
exit "$collector_rc"
