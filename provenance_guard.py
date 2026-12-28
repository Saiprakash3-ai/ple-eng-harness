"""Audit historic manifests; validate an independent, pinned evaluation sweep.
Never changes rewards or copies artifacts. Local results are not official scores.
"""
import argparse
import collections
import json
import math
import re
from pathlib import Path


def historical(manifest):
    groups = collections.defaultdict(list)
    for name, row in manifest["tasks"].items():
        groups[row.get("tree")].append((name, row))
    return {
        "declared_model": manifest.get("harness", {}).get("model_api"),
        "mixed_tree": len(groups) != 1,
        "groups": [
            {"tree": tree, "count": len(rows),
             "normal_termination": sum(r.get("ended") == "ok" for _, r in rows),
             "reward_mean": sum(r["reward"] for _, r in rows) / len(rows)
             if all(type(r.get("reward")) in (int, float) for _, r in rows) else None,
             "errors": [n for n, r in rows if r.get("ended") != "ok"]}
            for tree, rows in groups.items()
        ],
        "warning": "Historical reward values are not a matched or official score; actual upstream model identity must be independently recorded."
    }


def validate_sweep(expected, dossiers, identity):
    errors, seen, scores = [], set(), []
    datasets = set()
    if len(expected) != 29 or len(set(expected)) != 29:
        errors.append("Expected exactly 29 unique official task IDs")
    for key in ("entry_commit", "kit_commit"):
        if not re.fullmatch(r"[0-9a-f]{40}", str(identity.get(key, ""))):
            errors.append(f"Missing immutable {key}")
    for key in ("declared_model", "actual_agent_model", "actual_judge_model", "judge_label", "round"):
        if not identity.get(key):
            errors.append(f"Missing {key}")
    for meta, result in dossiers:
        if any(meta.get(k) != v for k, v in identity.items()):
            errors.append("Mismatch in run identity")
            continue
        if result.get("model") != identity.get("declared_model"):
            errors.append("Evaluator model label mismatch")
        if result.get("judge_model") != identity.get("judge_label"):
            errors.append("Evaluator judge label mismatch")
        if result.get("no_export") is not True or result.get("artifacts") is True:
            errors.append("Run must be a fresh, non-exported agent evaluation")
        if result.get("complete") is not True or result.get("unmeasured") != []:
            errors.append("Unmeasured evaluator results")
        revision, repo = result.get("tasks_revision"), result.get("tasks_repo")
        if not isinstance(repo, str) or not repo or not re.fullmatch(r"[0-9a-f]{40}", str(revision)):
            errors.append("Missing official dataset revision")
        else:
            datasets.add((repo, revision))
        rows = result.get("tasks")
        if not isinstance(rows, list) or len(rows) != 1:
            errors.append("Expected one task per isolated job")
            continue
        row = rows[0]
        name = row.get("id")
        if name not in expected or name in seen or meta.get("task") != name:
            errors.append(f"Unexpected, duplicate or mismatched task: {name}")
            continue
        seen.add(name)
        score = row.get("score")
        if row.get("measured") is not True or type(score) not in (int, float) or not math.isfinite(score) or not 0 <= score <= 1:
            errors.append(f"Unmeasured or invalid score: {name}")
            continue
        if row.get("kind") != "ok" or row.get("status") != "ok":
            errors.append(f"Non-normal termination: {name}")
        scores.append(score)
    if len(datasets) != 1:
        errors.append("Dataset provenance must be a single immutable revision")
    missing = sorted(set(expected) - seen)
    if missing:
        errors.append("Missing tasks: " + ", ".join(missing))
    exact = identity.get("declared_model") == "google-cloud/" + str(identity.get("actual_agent_model"))
    return {"complete_clean_sweep": not errors and len(scores) == 29,
            "measured": len(scores), "dataset_revisions": sorted(datasets), "missing": missing, "errors": errors,
            "mean": sum(scores) / 29 if not errors and len(scores) == 29 else None,
            "exact_agent_model_label": exact,
            "official_score": False,
            "submission_authorized": False,
            "note": "Local judge and upstream labels are recorded, not organizer-attested. Never auto-promote."}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    print(json.dumps(historical(json.loads(args.manifest.read_text())), indent=2))


if __name__ == "__main__":
    main()
