"""Read-only aggregate of pinned PLE kit review. Never emit task content or paths."""
import argparse
import json
from pathlib import Path
from kit import artifacts

SCHEMA = 1
STATUSES = (artifacts.OK, artifacts.EMPTY, artifacts.REFUSED, artifacts.MISSING)


def review_summary(run_dir, target, dev):
    # The evaluator uses this exact call for --no-export runs. Do not alter the
    # grader, artifacts, manifest or submitted entry; only summarize the review.
    base = {"schema": SCHEMA, "scope": "run-local artifact review; not a reward",
            "run_artifacts_present": (run_dir / artifacts.ROOT).is_dir()}
    if target not in dev:
        return {**base, "diagnostic": "unknown_task"}
    try:
        rv = artifacts.review(artifacts.from_directory(run_dir, hashes=False, git=None),
                              dev, read=artifacts.read_local(run_dir))
        r = rv.tasks[target]
        no_usable_marker = artifacts.NONE_USABLE.format(rv.root)
        task_status = r.status if r.status in STATUSES else "unknown"
        # Exact fixed patterns; never emit arbitrary checker message strings.
        categories = set()
        for msg in r.problems:
            if msg.startswith("nothing to grade:"):
                categories.add("no_deliverable_or_message")
            elif msg.startswith("nothing this task's grader reads:"):
                categories.add("no_declared_deliverable")
            elif msg.startswith("only regular files are graded:"):
                categories.add("nonregular_file")
            elif msg.startswith("Git LFS pointers, not the files:"):
                categories.add("lfs_pointer")
            elif msg.startswith("paths that differ only in letter case:"):
                categories.add("case_collision")
            elif msg.startswith("both a file and a folder holding files:"):
                categories.add("file_folder_collision")
            elif msg.startswith("over ") or ", more than " in msg:
                categories.add("size_or_count_limit")
            else:
                categories.add("other_task_problem")
        return {**base, "diagnostic": "reviewed", "accepted": bool(rv.accepted),
                "unreadable": bool(rv.unreadable), "target_status": task_status,
                "usable_count": len(rv.usable), "task_counts": {k: rv.counts()[k] for k in STATUSES},
                "target_deliverable_count": len(r.files),
                "target_message_present": r.message is not None,
                "target_message_nonempty": bool(r.message is not None and r.message.size),
                "target_problem_count": len(r.problems),
                "target_problem_categories": sorted(categories),
                "global_problem_count": len(rv.problems),
                "global_no_usable_marker": no_usable_marker in rv.problems,
                "global_other_problem_count": sum(p != no_usable_marker for p in rv.problems)}
    except Exception:
        return {**base, "diagnostic": "review_error"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("target")
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    try:
        result = review_summary(args.run_dir, args.target, artifacts.load_dev_set(artifacts.DEV_SET_FILE))
    except Exception:
        result = {"schema": SCHEMA, "diagnostic": "review_error"}
    args.dest.parent.mkdir(parents=True, exist_ok=True)
    args.dest.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    # Never print artifact paths, reviewer prose, file names, or problem strings.
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
