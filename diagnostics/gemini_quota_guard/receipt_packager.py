"""Offline pre-upload packager. Only explicitly typed metadata enters the ZIP.

No directory/file collection, network, model execution or authorization claim.
Caller supplies independently collected provenance; do not feed raw task output.
CLI accepts one bounded JSON document on stdin and writes a ZIP to stdout.
"""
import argparse
import io
import json
import re
import sys
import zipfile
from math import isfinite
from pathlib import Path

from pace_proxy import ALLOWED
from release_gate import IDENTITY, FILES, SHAPES, ROW_KEYS, HASH40, HASH64

MAX_INPUT = 64 * 1024
MAX_MEMBER = 64 * 1024
MAX_ARCHIVE = 1024 * 1024
REPOSITORY = re.compile(r"[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}")
TASK_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,127}")
RESULT_KEYS = {"id", "model", "judge_model", "tasks_revision",
               "reward", "measured", "kind", "complete"}
KINDS = {"ok", "not started", "error"}
QUOTA = {"daily_quota", "minute_quota", "quota_unknown"}


class InvalidMetadata(ValueError):
    pass


def _require(ok, reason):
    if not ok:
        raise InvalidMetadata(reason)


def _shape(obj, keys, name):
    _require(type(obj) is dict and set(obj) == set(keys), name)


def _bool(value):
    return type(value) is bool


def _hash(value, pattern):
    return type(value) is str and pattern.fullmatch(value) is not None


def _match(a, b):
    return type(a) is type(b) and a == b


def _safe_slug(value, pattern):
    return type(value) is str and pattern.fullmatch(value) is not None


def _unique(pairs):
    obj = {}
    for key, value in pairs:
        _require(key not in obj, "duplicate_key")
        obj[key] = value
    return obj


def _bad_constant(_unused):
    raise InvalidMetadata("nonfinite_number")


def parse_metadata(raw):
    """Bound memory, reject duplicate keys and non-finite JSON constants."""
    _require(type(raw) is bytes and 0 < len(raw) <= MAX_INPUT, "input_size")
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=_unique,
                          parse_constant=_bad_constant)
    except (UnicodeError, ValueError, RecursionError, OverflowError) as exc:
        raise InvalidMetadata("invalid_json") from exc


def receipt_members(metadata):
    """Build exactly five safe root member bytes from independent bounded fields.

    A bundle is a receipt, not evidence acceptance. Downstream release_gate
    must still independently verify authorization, reviewed artifact, dispatch,
    run attempt, digest, CI status, and experiment-cell uniqueness.
    """
    _shape(metadata, {"plan", "ci", "result", "health", "review"}, "input_schema")
    p, c, r, h, v = (metadata[k] for k in ("plan", "ci", "result", "health", "review"))
    _shape(p, IDENTITY, "plan_schema")
    _shape(c, SHAPES["ci.json"], "ci_schema")
    _shape(r, RESULT_KEYS, "result_schema")
    _shape(h, SHAPES["health.json"], "health_schema")
    _shape(v, SHAPES["review.json"], "review_schema")
    _require(_safe_slug(p["repository"], REPOSITORY) and
             all(segment not in (".", "..") for segment in p["repository"].split("/")),
             "repository")
    _require(_safe_slug(p["task_id"], TASK_ID), "task_id")
    _require(all(_hash(p[k], HASH40) for k in
                 ("candidate_sha", "evaluator_sha", "dataset_revision", "workflow_sha"))
             and _hash(p["config_sha256"], HASH64), "provenance_hash")
    _require(all(type(p[k]) is int and 0 < p[k] < 2**63 for k in
                 ("run_id", "run_attempt")), "run_identity")
    model, judge, judge_used = p["model"], p["judge"], p["judge_used"]
    _require(type(model) is str and model in ALLOWED and _bool(judge_used),
             "model_identity")
    _require((judge_used and type(judge) is str and judge in ALLOWED)
             or (not judge_used and judge is None), "judge_identity")
    _require(all(_match(c[k], p[k]) for k in ("model", "judge", "judge_used")),
             "ci_identity")
    _require(_match(r["id"], p["task_id"]) and
             _match(r["tasks_revision"], p["dataset_revision"]) and
             _match(r["model"], "google-cloud/" + model) and
             _match(r["judge_model"], judge), "result_identity")
    _require(_match(h["agent"], model) and _match(h["judge"], judge) and
             _bool(h["healthy"]), "health_identity")
    quota = h["quota_blocked"]
    _require(quota is None or (type(quota) is str and quota in QUOTA), "quota_enum")
    _require(_match(v["task_id"], p["task_id"]) and _bool(v["accepted"]),
             "review_identity")
    reward, measured, kind, complete = (r[k] for k in
                                       ("reward", "measured", "kind", "complete"))
    _require(_bool(measured) and _bool(complete) and type(kind) is str and
             kind in KINDS, "measurement_fields")
    if measured:
        _require(type(reward) in (int, float) and 0 <= reward <= 1
                 and isfinite(reward) and kind != "not started", "reward")
    else:
        _require(reward is None and kind != "ok", "unmeasured_reward")
    if kind == "ok":
        _require(measured and complete and h["healthy"] and quota is None,
                 "inconsistent_success")
    row = {"id": r["id"], "reward": reward, "measured": measured,
           "score": reward, "kind": kind}
    data = {
        "manifest.json": {k: p[k] for k in IDENTITY},
        "ci.json": {k: c[k] for k in ("model", "judge", "judge_used")},
        "results.json": {
            "model": r["model"], "judge_model": r["judge_model"],
            "score": reward, "complete": complete,
            "tasks_revision": r["tasks_revision"],
            "unmeasured": [] if measured else [r["id"]], "tasks": [row],
        },
        "health.json": {k: h[k] for k in ("healthy", "agent", "judge", "quota_blocked")},
        "review.json": {"task_id": v["task_id"], "accepted": v["accepted"]},
    }
    _require(set(data) == FILES and set(row) == ROW_KEYS and
             all(set(data[name]) == SHAPES[name] for name in FILES),
             "archive_schema")
    members = {}
    for name in sorted(FILES):
        payload = json.dumps(data[name], sort_keys=True, ensure_ascii=True,
                             separators=(",", ":"), allow_nan=False).encode("ascii")
        _require(len(payload) <= MAX_MEMBER, "member_size")
        members[name] = payload
    return members


def pack_receipt(metadata):
    """Return an exact, deterministic five-member ZIP for direct consumers."""
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, payload in receipt_members(metadata).items():
            entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.external_attr = 0o100600 << 16
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, payload)
    bundle = output.getvalue()
    _require(len(bundle) <= MAX_ARCHIVE, "archive_size")
    return bundle


def emit_directory(metadata, destination):
    """Exclusive fresh directory for Actions upload-artifact (no nested ZIP).

    Validate everything before creating the directory. On a write error,
    remove only members successfully opened by this call, never other files.
    Do not upload at all unless this call returned successfully.
    """
    members = receipt_members(metadata)
    root = Path(destination)
    root.mkdir(mode=0o700, exist_ok=False)
    created = []
    try:
        for name, payload in members.items():
            target = root / name
            with target.open("xb") as output:
                created.append(target)
                output.write(payload)
    except OSError:
        for target in created:
            try:
                target.unlink()
            except OSError:
                pass
        try:
            root.rmdir()
        except OSError:
            pass
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", metavar="NEW_DIRECTORY",
                        help="write five direct root members (must not exist)")
    args = parser.parse_args(argv)
    try:
        metadata = parse_metadata(sys.stdin.buffer.read(MAX_INPUT + 1))
        if args.directory:
            emit_directory(metadata, args.directory)
        else:
            bundle = pack_receipt(metadata)
    except (InvalidMetadata, TypeError, ValueError, OverflowError, RecursionError, OSError):
        print("receipt packager: metadata rejected or output unavailable", file=sys.stderr)
        return 2
    if not args.directory:
        sys.stdout.buffer.write(bundle)
    return 0


if __name__ == "__main__":
    sys.exit(main())
