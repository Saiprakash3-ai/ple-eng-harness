"""Offline receipt integrity check. Does not run models, upload, or score tasks.

Caller must obtain the dispatch plan and API receipts independently of the
archive. The five member files must contain only sanitized aggregate metadata.
A successful result is evidence integrity, not Kaggle acceptance.
"""
import hashlib
import io
import json
import re
import zipfile
from collections import Counter
from math import isfinite
from result_gate import classify
from pace_proxy import ALLOWED

FILES = {"manifest.json", "ci.json", "results.json", "health.json", "review.json"}
HASH40 = re.compile(r"[0-9a-f]{40}")
HASH64 = re.compile(r"[0-9a-f]{64}")
IDENTITY = ("repository", "task_id", "candidate_sha", "evaluator_sha",
            "dataset_revision", "workflow_sha", "config_sha256", "model",
            "judge", "judge_used", "run_id", "run_attempt")
SHAPES = {
    "manifest.json": set(IDENTITY),
    "ci.json": {"model", "judge", "judge_used"},
    "results.json": {"model", "judge_model", "score", "complete", "tasks_revision", "unmeasured", "tasks"},
    "health.json": {"healthy", "agent", "judge", "quota_blocked"},
    "review.json": {"task_id", "accepted"},
}
ROW_KEYS = {"id", "reward", "measured", "score", "kind"}
CELL = ("repository", "task_id", "candidate_sha", "evaluator_sha",
        "dataset_revision", "config_sha256", "model", "judge", "judge_used")


def _hash(value, pattern):
    return isinstance(value, str) and bool(pattern.fullmatch(value))


def _positive(value):
    return type(value) is int and value > 0


def _exact(a, b, keys):
    return (isinstance(a, dict) and isinstance(b, dict) and
            all(k in a and k in b and type(a[k]) is type(b[k])
                and a[k] == b[k] for k in keys))


def artifact_name(plan):
    # Opaque task hash avoids publishing task names as artifact identifiers.
    task = hashlib.sha256(plan["task_id"].encode()).hexdigest()[:24]
    return f'safe-receipt-{plan["run_id"]}-a{plan["run_attempt"]}-{task}'


def _load(bundle):
    if not isinstance(bundle, bytes) or len(bundle) > 1024 * 1024:
        raise ValueError("archive_size")
    with zipfile.ZipFile(io.BytesIO(bundle)) as z:
        entries = z.infolist()
        if len(entries) != len(FILES) or {x.filename for x in entries} != FILES:
            raise ValueError("unexpected_members")
        if any(x.is_dir() or x.file_size > 64 * 1024 or x.flag_bits & 1
               for x in entries):
            raise ValueError("unsafe_member")
        result = {}
        def unique_object(pairs):
            out = {}
            for k, v in pairs:
                if k in out:
                    raise ValueError("duplicate_json_key")
                out[k] = v
            return out
        for info in entries:
            d = json.loads(z.read(info), object_pairs_hook=unique_object,
                           parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite")))
            if not isinstance(d, dict):
                raise ValueError("invalid_member")
            result[info.filename] = d
        return result


def assess(plan, run_api, artifact_api, bundle, *, free_verified=False,
           terms_cleared=False, independently_reviewed=False):
    """Return measured reward and acceptance separately using trusted API data.

    run_api is a single exact-attempt run receipt with repository, id,
    run_attempt, head_sha, status, conclusion. artifact_api is the independently
    fetched artifact metadata with workflow_run.id/head_sha and digest.
    The authorization/review booleans must come from independent verification,
    never from a self-reported archive. No network requests are performed here.
    """
    reasons = []
    reward = None
    measured = False
    if not isinstance(plan, dict) or not all(k in plan for k in IDENTITY):
        return {"accepted": False, "measured": False, "reward": None,
                "reasons": ["missing_dispatch_identity"]}
    valid = (isinstance(plan["repository"], str) and bool(plan["repository"])
             and isinstance(plan["task_id"], str) and bool(plan["task_id"])
             and all(_hash(plan[k], HASH40) for k in
                     ("candidate_sha", "evaluator_sha", "dataset_revision", "workflow_sha"))
             and _hash(plan["config_sha256"], HASH64)
             and isinstance(plan["model"], str) and plan["model"] in ALLOWED
             and type(plan["judge_used"]) is bool
             and ((plan["judge_used"] and isinstance(plan["judge"], str)
                   and plan["judge"] in ALLOWED)
                  or (not plan["judge_used"] and plan["judge"] is None))
             and _positive(plan["run_id"]) and _positive(plan["run_attempt"]))
    if not valid:
        return {"accepted": False, "measured": False, "reward": None,
                "reasons": ["invalid_dispatch_identity"]}
    if not isinstance(run_api, dict):
        run_api = {}
    repo = run_api.get("repository")
    trusted_run = {"repository": repo.get("full_name") if isinstance(repo, dict) else None,
                   "run_id": run_api.get("id"), "run_attempt": run_api.get("run_attempt"),
                   "workflow_sha": run_api.get("head_sha")}
    if not _exact(plan, trusted_run, trusted_run) or run_api.get("status") != "completed":
        reasons.append("run_attempt_mismatch_or_incomplete")
    if run_api.get("conclusion") != "success":
        reasons.append("run_not_successful")
    if not isinstance(artifact_api, dict):
        artifact_api = {}
    assoc = artifact_api.get("workflow_run")
    expected_assoc = {"id": plan["run_id"], "head_sha": plan["workflow_sha"]}
    if not _exact(assoc, expected_assoc, expected_assoc):
        reasons.append("artifact_run_mismatch")
    if (not _positive(artifact_api.get("id")) or artifact_api.get("expired") is not False
            or artifact_api.get("name") != artifact_name(plan)):
        reasons.append("artifact_attempt_identity_or_expiry")
    digest = "sha256:" + hashlib.sha256(bundle).hexdigest() if isinstance(bundle, bytes) else None
    if digest is None or artifact_api.get("digest") != digest:
        reasons.append("artifact_digest_mismatch")
    try:
        data = _load(bundle)
    except (ValueError, TypeError, RuntimeError, OSError, EOFError, zipfile.BadZipFile, NotImplementedError):
        return {"accepted": False, "measured": False, "reward": None,
                "reasons": reasons + ["invalid_safe_archive"]}
    if any(set(data[n]) != keys for n, keys in SHAPES.items()):
        reasons.append("unsafe_metadata_schema")
    if not _exact(plan, data["manifest.json"], IDENTITY):
        reasons.append("manifest_identity_mismatch")
    ci, summary, health, review = (data[n] for n in
                                  ("ci.json", "results.json", "health.json", "review.json"))
    if not _exact(plan, ci, ("model", "judge", "judge_used")):
        reasons.append("configuration_mismatch")
    if (health.get("healthy") is not True or "quota_blocked" not in health
            or health.get("agent") != plan["model"]
            or (plan["judge_used"] and health.get("judge") != plan["judge"])):
        reasons.append("health_identity_missing")
    if health.get("quota_blocked") is not None:
        reasons.append("quota_blocked_or_missing")
    rows = summary.get("tasks")
    row = rows[0] if isinstance(rows, list) and len(rows) == 1 and isinstance(rows[0], dict) else {}
    if set(row) != ROW_KEYS:
        reasons.append("unsafe_result_row_schema")
    if row.get("id") != plan["task_id"] or summary.get("tasks_revision") != plan["dataset_revision"]:
        reasons.append("result_task_or_dataset_mismatch")
    value = row.get("reward")
    measured = (row.get("measured") is True and type(value) in (float, int)
                and 0 <= value <= 1 and isfinite(value)
                and summary.get("unmeasured") == [])
    if measured:
        reward = value
        if type(row.get("score")) not in (float, int) or row["score"] != value:
            reasons.append("row_score_mismatch")
        if type(summary.get("score")) not in (float, int) or summary["score"] != value:
            reasons.append("aggregate_score_mismatch")
    else:
        reasons.append("unmeasured")
    if summary.get("complete") is not True:
        reasons.append("summary_incomplete")
    if (review.get("task_id") != plan["task_id"] or review.get("accepted") is not True
            or independently_reviewed is not True):
        reasons.append("review_unverified")
    # The previous classifier remains a focused model-label/quota/result check.
    # Reject malformed identities and malformed health fields before calling it.
    try:
        basic = classify(summary, ci, health, free_verified=free_verified is True,
                         terms_cleared=terms_cleared is True,
                         artifact_accepted=independently_reviewed is True and review.get("accepted") is True)
        reasons.extend(basic["reasons"])
    except (TypeError, ValueError, OverflowError):
        reasons.append("malformed_metadata")
    return {"accepted": not reasons, "measured": measured, "reward": reward,
            "reasons": list(dict.fromkeys(reasons))}


def assess_batch(records):
    """Reject repeated experiment cells and reused artifact IDs, including retries.

    Records are independent plan/run/artifact/bundle tuples and authorization
    kwargs. Include prior accepted receipts when checking a new batch.
    This does not implement an atomic persistent ledger.
    """
    records = list(records)
    cells, artifact_ids = [], []
    for plan, run, artifact, bundle, flags in records:
        cell = None
        if isinstance(plan, dict):
            values = tuple(plan.get(k) for k in CELL)
            if all(type(x) in (str, bool, type(None)) for x in values):
                cell = values
        cells.append(cell)
        aid = artifact.get("id") if isinstance(artifact, dict) else None
        artifact_ids.append(aid if _positive(aid) else None)
    cell_counts, artifact_counts = Counter(cells), Counter(artifact_ids)
    output = []
    for row, cell, aid in zip(records, cells, artifact_ids):
        plan, run, artifact, bundle, flags = row
        result = assess(plan, run, artifact, bundle, **flags)
        if cell is not None and cell_counts[cell] > 1:
            result["reasons"].append("duplicate_experiment_cell")
        if aid is not None and artifact_counts[aid] > 1:
            result["reasons"].append("duplicate_artifact_id")
        result["accepted"] = not result["reasons"]
        output.append(result)
    return output
