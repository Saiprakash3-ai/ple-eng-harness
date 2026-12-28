"""Run a single local sweep (29 tasks) using the pinned official evaluator.

Requires a locally administered, explicitly no-cost OpenAI-compatible proxy.
A surrogate is always marked diagnostic, never submission evidence.
No auto-export, no auto-promotion. Repeat with a distinct --round for 58 tasks.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import urlparse
import yaml
from provenance_guard import validate_sweep

KIT = "40357c967e22240509792623c54ffd4a61e044d3"

def git(path, *args):
    return subprocess.check_output(["git", "-C", str(path), *args], text=True).strip()

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--kit", type=Path, required=True)
    p.add_argument("--entry", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--round", choices=["A", "B"], required=True)
    p.add_argument("--actual-agent-model", required=True)
    p.add_argument("--actual-judge-model", required=True)
    p.add_argument("--confirm-no-cost", action="store_true")
    a = p.parse_args()
    if not a.confirm_no_cost:
        p.error("Confirm locally that the proxy cannot incur any charges.")
    a.kit, a.entry, a.out = (x.resolve() for x in (a.kit, a.entry, a.out))
    if any(a.out == repo or repo in a.out.parents for repo in (a.kit, a.entry)):
        p.error("Output must be outside both checkouts.")
    if any(shutil.which(tool) is None for tool in ("docker", "uv")):
        p.error("Docker and uv are required before launching the evaluator.")
    if git(a.kit, "rev-parse", "HEAD") != KIT or git(a.kit, "status", "--porcelain"):
        p.error("Official evaluator must be pinned and clean.")
    if git(a.entry, "status", "--porcelain"):
        p.error("Entry must be an immutable clean checkout.")
    for key in ("MODEL_PROXY_URL", "JUDGE_BASE_URL"):
        parsed = urlparse(os.environ.get(key, ""))
        if parsed.scheme != "http" or parsed.hostname not in ("localhost", "127.0.0.1"):
            p.error(f"{key} must point to a locally administered no-cost proxy.")
    for key in ("MODEL_PROXY_KEY", "JUDGE_API_KEY", "JUDGE_MODEL"):
        if not os.environ.get(key):
            p.error(f"{key} missing")
    spec = yaml.safe_load((a.entry/"submission.yaml").read_text())
    expected = re.findall(r"^- id: (\S+)", (a.kit/"eval/dev_set.yaml").read_text(), re.M)
    if len(expected) != 29 or len(set(expected)) != 29:
        p.error("Official task list is not exactly 29 unique tasks.")
    identity = dict(entry_commit=git(a.entry,"rev-parse","HEAD"), kit_commit=KIT,
                    declared_model=spec["model_api"], actual_agent_model=a.actual_agent_model,
                    actual_judge_model=a.actual_judge_model, judge_label=os.environ["JUDGE_MODEL"],
                    round=a.round)
    a.out.mkdir(parents=True, exist_ok=False)
    (a.out/"identity.json").write_text(json.dumps(identity, indent=2))
    dossiers = []
    for task in expected:
        task_dir = a.out/task
        task_dir.mkdir()
        meta = dict(identity, task=task)
        (task_dir/"identity.json").write_text(json.dumps(meta, indent=2))
        cmd = ["uv","run","python","eval/run.py",str(a.entry.resolve()),"--tasks",task,
               "--trials","1","--attempts","1","--no-export","--out",str(task_dir/"run")]
        proc = subprocess.run(cmd, cwd=a.kit)
        result = task_dir/"run/results.json"
        if result.is_file():
            dossiers.append((meta,json.loads(result.read_text())))
        # Stop on unmeasured or infrastructure failure; retain the honest partial evidence.
        if proc.returncode:
            break
    report = validate_sweep(expected, dossiers, identity)
    (a.out/"summary.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    return 0 if report["complete_clean_sweep"] else 1

if __name__ == "__main__":
    sys.exit(main())
