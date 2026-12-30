"""TraceLedger toy reconciliation for benign synthetic facilities only.

Fixed rectangular area, wall coverage and rectangular nonhazardous storage
volume arithmetic. Not a building-code, structural or safety assessment.
The snapshot MUST come from an independent trusted fixture; self-reported
hashes alone do not establish authenticity. No model or arbitrary formulas.
"""
import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from decimal import Decimal, localcontext

SCOPE = "synthetic-facility-arithmetic-v1"
MAX_BYTES = 32_768
MAX_REQUIREMENTS = 30
ID = re.compile(r"[a-z][a-z0-9_-]{0,39}")
NUM = re.compile(r"(?:0|[1-9][0-9]{0,23})(?:\.[0-9]{1,9})?")
# A trusted length may have 9 fractional places plus a 3-place mm-to-m
# shift. Three lengths therefore require up to 36 fractional places.
# A 100000 m-per-side cube expressed in mm3 needs 25 integer digits.
# Preserve the narrower input grammar; widen only reported results.
RESULT_NUM = re.compile(r"(?:0|[1-9][0-9]{0,24})(?:\.[0-9]{1,36})?")

LENGTHS = {"m": Decimal(1), "cm": Decimal(".01"), "mm": Decimal(".001")}
OUTPUT_UNITS = {
    "area": {"m2": Decimal(1), "cm2": Decimal(".0001"), "mm2": Decimal(".000001")},
    "volume": {"m3": Decimal(1), "cm3": Decimal(".000001"), "mm3": Decimal(".000000001")},
}
RULES = {
    "room_rectangular_area": ("area", ("length", "width")),
    "wall_rectangular_coverage": ("area", ("length", "height", "fraction")),
    "nonhazardous_rectangular_storage_volume": ("volume", ("length", "width", "height")),
}

class InvalidReceipt(ValueError):
    pass

def require(condition, code):
    if not condition:
        raise InvalidReceipt(code)

def shape(obj, keys, code):
    require(type(obj) is dict and set(obj) == set(keys), code)

def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, "duplicate_json_key")
        obj[key] = value
    return obj

def refuse_constant(_):
    raise InvalidReceipt("nonfinite")

def parse(data):
    require(type(data) is bytes and 0 < len(data) <= MAX_BYTES, "input_size")
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=unique_object,
                          parse_constant=refuse_constant)
    except (UnicodeError, ValueError, RecursionError, OverflowError) as exc:
        raise InvalidReceipt("invalid_json") from exc

def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")

def sha(data):
    return hashlib.sha256(data).hexdigest()

def amount(text):
    require(type(text) is str and NUM.fullmatch(text) is not None, "numeric_type")
    return Decimal(text)

def result_amount(text):
    require(type(text) is str and RESULT_NUM.fullmatch(text) is not None,
            "numeric_type")
    return Decimal(text)

@dataclass(frozen=True)
class Requirement:
    id: str
    formula: str
    unit: str
    expected: Decimal
    tolerance: Decimal
    source_sha256: str

def _quantity(obj, key):
    shape(obj, {"value", "unit"}, "quantity_schema")
    value, unit = amount(obj["value"]), obj["unit"]
    if key == "fraction":
        require(unit == "ratio" and Decimal(0) <= value <= Decimal(1),
                "coverage_fraction")
        return value
    require(type(unit) is str and unit in LENGTHS and value > 0, "length_unit")
    scaled = value * LENGTHS[unit]
    require(scaled <= Decimal("100000"), "length_bound")
    return scaled

def snapshot_requirements(snapshot):
    """Returns immutable recomputed requirements and exact snapshot hash."""
    src = parse(snapshot)
    shape(src, {"scope", "requirements"}, "snapshot_schema")
    require(src["scope"] == SCOPE, "scope")
    rows = src["requirements"]
    require(type(rows) is list and 1 <= len(rows) <= MAX_REQUIREMENTS, "requirement_count")
    output, seen = [], set()
    with localcontext() as ctx:
        ctx.prec = 90
        for row in rows:
            shape(row, {"id", "formula", "inputs", "output_unit", "absolute_tolerance"},
                  "requirement_schema")
            name, formula, unit = row["id"], row["formula"], row["output_unit"]
            require(type(name) is str and ID.fullmatch(name) is not None, "id")
            require(name not in seen, "duplicate_requirement")
            seen.add(name)
            require(type(formula) is str and formula in RULES, "formula")
            dimension, keys = RULES[formula]
            require(type(unit) is str and unit in OUTPUT_UNITS[dimension], "output_unit")
            shape(row["inputs"], keys, "input_fields")
            result = Decimal(1)
            for key in keys:
                result *= _quantity(row["inputs"][key], key)
            expected = result / OUTPUT_UNITS[dimension][unit]
            tolerance = amount(row["absolute_tolerance"])
            # Synthetic fixture policy, not an engineering standard.
            require(tolerance <= min(Decimal(".1"), expected * Decimal(".001")),
                    "tolerance_bound")
            output.append(Requirement(name, formula, unit, expected, tolerance,
                                      sha(canonical(row))))
    return tuple(output), sha(snapshot)

def reconcile(snapshot, evidence):
    """Validate complete, independent trace evidence and recompute quantities."""
    try:
        requirements, digest = snapshot_requirements(snapshot)
        payload = parse(evidence)
        shape(payload, {"scope", "snapshot_sha256", "rows"}, "evidence_schema")
        require(payload["scope"] == SCOPE, "scope")
        require(type(payload["snapshot_sha256"]) is str and
                payload["snapshot_sha256"] == digest, "snapshot_mismatch")
        rows = payload["rows"]
        require(type(rows) is list and len(rows) <= MAX_REQUIREMENTS, "evidence_count")
        by_id = {}
        for row in rows:
            shape(row, {"id", "formula", "unit", "value", "source_sha256"},
                  "evidence_row_schema")
            name = row["id"]
            require(type(name) is str and ID.fullmatch(name) is not None, "id")
            require(name not in by_id, "duplicate_evidence")
            by_id[name] = row
        expected_ids = {r.id for r in requirements}
        require(set(by_id) == expected_ids, "missing_or_unexpected_requirement")
        with localcontext() as ctx:
            ctx.prec = 90
            for req in requirements:
                row = by_id[req.id]
                require(type(row["formula"]) is str and row["formula"] == req.formula,
                        "formula_mismatch")
                require(type(row["unit"]) is str and row["unit"] == req.unit,
                        "unit_mismatch")
                require(type(row["source_sha256"]) is str and
                        row["source_sha256"] == req.source_sha256, "source_mismatch")
                observed = result_amount(row["value"])
                require(abs(observed - req.expected) <= req.tolerance,
                        "value_outside_tolerance")
        return {"accepted": True, "verified_requirements": len(requirements), "reason": None}
    except (InvalidReceipt, TypeError, KeyError, OverflowError, RecursionError) as exc:
        reason = str(exc) if isinstance(exc, InvalidReceipt) else "invalid_metadata"
        return {"accepted": False, "verified_requirements": 0, "reason": reason}

def naive_numeric_only(snapshot, evidence):
    """Deliberately weak matched control: checks values, ignores trace and units."""
    try:
        requirements, _ = snapshot_requirements(snapshot)
        payload = parse(evidence)
        by_id = {row["id"]: row for row in payload["rows"]}
        with localcontext() as ctx:
            ctx.prec = 90
            return all(abs(result_amount(by_id[r.id]["value"]) - r.expected) <= r.tolerance
                       for r in requirements)
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
        return False

def read_bounded(path):
    with open(path, "rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    require(len(data) <= MAX_BYTES, "input_size")
    return data

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", help="independently trusted synthetic fixture")
    parser.add_argument("evidence", help="candidate synthetic arithmetic evidence")
    args = parser.parse_args(argv)
    try:
        result = reconcile(read_bounded(args.snapshot), read_bounded(args.evidence))
    except (OSError, InvalidReceipt):
        result = {"accepted": False, "verified_requirements": 0, "reason": "invalid_input"}
    print(json.dumps(result, sort_keys=True))
    return 0 if result["accepted"] else 2

if __name__ == "__main__":
    sys.exit(main())
