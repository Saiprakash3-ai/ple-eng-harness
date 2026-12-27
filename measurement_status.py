"""Classify official measurement versus local artifact export without changing rewards.

Never emit raw logs, status messages, task files, or unknown exception strings.
Only exact pinned evaluator export footer and fixed diagnostic categories.
"""
import json
import math
import re
import sys
from pathlib import Path

def valid_score(summary):
    score = summary.get("score")
    return (summary.get("measured") is True and
            summary.get("kind") in {"ok", "harness"} and type(score) in (int, float)
            and math.isfinite(score) and 0 <= score <= 1)

def export_failure(log):
    # Markers from eval/run.py at 40357c967e22240509792623c54ffd4a61e044d3.
    if "Traceback (most recent call last):" in log:
        return False
    return any(re.fullmatch(pattern, line) for line in log.splitlines()
               for pattern in (
                   r"artifacts: none",
                   r"the run's artifacts could not be written: .*",
                   r"the server would refuse these artifacts \(the REFUSED lines above\)",
                   r"[a-z0-9-]+(?:, [a-z0-9-]+)* would count 0 on the server \(see above\)"
               ))

def export_category(log, task):
    """Fixed enums only; match public pinned evaluator footer for this task.

    Do not emit filenames, exception strings, paths or trial content.
    Category is diagnostic, never a substitute for official measured reward.
    """
    if not isinstance(task, str) or not re.fullmatch(r"[a-z0-9-]+", task):
        return "unknown_export_failure"
    prefix = f"  {task}: not exported, "
    categories = set()
    for line in log.splitlines():
        if line.startswith(prefix):
            reason = line[len(prefix):]
            if reason.startswith("its deliverables were not copied out of the task container (no capture.json)"):
                categories.add("capture_missing")
            elif reason.startswith("its capture.json cannot be read"):
                categories.add("capture_invalid")
            elif reason.startswith("copying its deliverables out failed:"):
                categories.add("capture_copy_failed")
            elif reason.startswith("its capture lacks "):
                categories.add("capture_file_missing")
            elif reason.startswith("it has no measured result in this run"):
                categories.add("no_measured_trial")
            else:
                categories.add("unknown_export_failure")
        if line.startswith("the run's artifacts could not be written: "):
            msg = line[len("the run's artifacts could not be written: "):]
            if "No space left on device" in msg:
                categories.add("local_disk_full")
            elif msg.startswith("PermissionError:"):
                categories.add("local_write_permission")
            else:
                categories.add("local_write_failed")
        if line == "the server would refuse these artifacts (the REFUSED lines above)":
            categories.add("local_review_refused")
        if match := re.fullmatch(r"([a-z0-9-]+(?:, [a-z0-9-]+)*) would count 0 on the server \(see above\)", line):
            if task in match.group(1).split(", "):
                categories.add("local_review_unusable")
    if len(categories) == 1:
        return next(iter(categories))
    if len(categories) > 1:
        return "multiple_export_failures"
    return "unknown_export_failure"

def grader_category(result, expected_task):
    rows = result.get("tasks", []) if isinstance(result, dict) else []
    if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
        return "missing_or_invalid_result"
    row = rows[0]
    if row.get("id") != expected_task or row.get("kind") != "grader failed":
        return "not_grader_failure"
    status = row.get("status", "")
    if not isinstance(status, str):
        return "unknown_grader_failure"
    s = status.lower()
    if "verifiertimeouterror" in s or "timed out" in s or "timeout" in s:
        return "timeout"
    if "context length" in s or "context window" in s or "context_length" in s:
        return "context_limit"
    if "json" in s or "schema" in s or "validationerror" in s:
        return "structured_output"
    if "connection" in s or "503" in s or "502" in s:
        return "transport"
    if "401" in s or "403" in s or "unauthorized" in s:
        return "authentication_or_access"
    if "429" in s or "rate limit" in s:
        return "rate_limit"
    if "left no result" in s:
        return "no_verifier_result"
    return "unknown_grader_failure"

def classify(summary, result, log, evaluator_rc, collector_rc):
    status = "unmeasured_or_unknown_exit"
    rows = result.get("tasks")
    consistent = (result.get("complete") is True and isinstance(rows, list)
                  and len(rows) == 1 and isinstance(rows[0], dict)
                  and rows[0].get("id") == summary.get("task")
                  and rows[0].get("kind") == summary.get("kind")
                  and rows[0].get("measured") is True
                  and rows[0].get("score") == summary.get("score"))
    if valid_score(summary) and consistent and collector_rc == 0:
        if evaluator_rc == 0:
            status = "measured_local_export_ok"
        elif evaluator_rc == 1 and result.get("complete") is True and export_failure(log):
            status = "measured_local_export_failed"
    return {"schema": 1, "status": status,
            "grader_category": grader_category(result, summary.get("task")),
            "export_category": export_category(log, summary.get("task")) if status == "measured_local_export_failed" else "not_export_failure",
            "evaluator_exit_code": evaluator_rc, "collector_exit_code": collector_rc,
            "measurement_valid": status.startswith("measured_"),
            "local_export_ok": status == "measured_local_export_ok"}

def read_json(path):
    try:
        data = json.loads(Path(path).read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}

if __name__ == "__main__":
    summary, result, log, rc, collector_rc, dest = sys.argv[1:]
    try:
        log_text = Path(log).read_text(errors="replace")
    except OSError:
        log_text = ""
    report = classify(read_json(summary), read_json(result), log_text, int(rc), int(collector_rc))
    Path(dest).write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
    sys.exit(0 if report["measurement_valid"] else 1)
