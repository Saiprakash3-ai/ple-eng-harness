"""Fail closed on the pinned public task index. No gated task data or cloud requests."""
import json
import re
import sys
from pathlib import Path

def gate(index, task, backend, checks_only):
    assert backend in {"gemini", "local-qwen"}, "Unknown backend"
    assert isinstance(checks_only, bool), "Expected boolean"
    tasks = {}
    current = None
    for line in index.splitlines():
        m = re.fullmatch(r"- id: ([a-z0-9-]+)", line)
        if m:
            current = m[1]
            assert current not in tasks, "Duplicate ID"
            tasks[current] = None
        m = re.fullmatch(r"  grading: (checks|rubric|checks-judge)", line)
        if m:
            assert current in tasks and tasks[current] is None, "Ambiguous grading"
            tasks[current] = m[1]
    assert len(tasks) == 29 and all(tasks.values()), "Index must contain 29 distinct graded tasks"
    assert task in tasks, "Expected one known public dev ID"
    mode = tasks[task]
    if checks_only:
        assert backend == "local-qwen" and mode == "checks", "Local-only is restricted to programmatic checks"
    return {"task": task, "grading": mode, "backend": backend, "cloud_disabled": checks_only}

if __name__ == "__main__":
    path, task, backend, flag = sys.argv[1:]
    assert flag in {"true", "false"}
    print(json.dumps(gate(Path(path).read_text(), task, backend, flag == "true")))
