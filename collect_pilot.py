"""Extract only safe official result fields; no raw task content, prompts, paths or logs."""
import json
import math
import re
import sys
from pathlib import Path

VALID_KINDS = {"ok", "harness", "grader failed", "no reward", "task error",
               "not started", "no trial", "harbor failed", "evaluator",
               "checks failed", "not run"}
TOKEN_FIELDS = {"input","output","cache","cached","total","input_tokens",
                "output_tokens","cached_tokens","total_tokens","cache_creation_input_tokens",
                "cache_read_input_tokens","prompt_tokens","completion_tokens"}
def nonnegative(x):
    return type(x) in (int,float) and math.isfinite(x) and x >= 0

def collect(data, provenance):
    expected = provenance["task"]
    out = {**provenance, "scope": "single official dev pilot; not complete benchmark",
           "measured": False, "score": None, "kind": "missing_result"}
    if not isinstance(data,dict):
        return out
    rev = data.get("tasks_revision")
    if isinstance(rev,str) and re.fullmatch(r"[0-9a-f]{40}", rev):
        out["dataset_revision"] = rev
    # Reject comparisons against a missing or changed revision.
    expected_rev = provenance.get("expected_dataset_revision")
    if expected_rev is not None and (not isinstance(expected_rev, str)
            or not re.fullmatch(r"[0-9a-f]{40}", expected_rev)
            or out.get("dataset_revision") != expected_rev):
        out["kind"] = "dataset_revision_mismatch"
        return out
    rows = data.get("tasks")
    if not isinstance(rows,list) or len(rows)!=1 or not isinstance(rows[0],dict) or rows[0].get("id")!=expected:
        out["kind"]="invalid_result_identity"
        return out
    row=rows[0]
    out["kind"]=row["kind"] if row.get("kind") in VALID_KINDS else "other"
    score=row.get("score")
    # Official evaluator reports zero when unmeasured: never confuse with real zero.
    if row.get("measured") is True and nonnegative(score) and score<=1:
        out.update(measured=True,score=score)
    elif row.get("measured") is True:
        out["kind"]="invalid_score"
    if nonnegative(row.get("seconds")):
        out["runtime_s"]=row["seconds"]
    if isinstance(row.get("tokens"),dict):
        out["tokens"]={k:v for k,v in row["tokens"].items() if k in TOKEN_FIELDS and nonnegative(v)}
    return out

def selftest():
    p={"task":"fixture","actual_agent_model":"A","actual_judge_model":"B"}
    def result(**row): return {"tasks":[{"id":"fixture","kind":"ok",**row}],"tasks_revision":"a"*40}
    assert collect(result(measured=True,score=0),p)["score"]==0
    assert collect(result(measured=False,score=0),p)["score"] is None
    assert collect(result(measured=True,score=float("nan")),p)["kind"]=="invalid_score"
    assert collect(result(measured=True,score=1,id="other"),p)["kind"]=="invalid_result_identity"
    assert collect(None,p)["kind"]=="missing_result"
    assert collect(result(measured=True,score=.8,tokens={"input":12,"secret":"no","output":-2}),p)["tokens"]=={"input":12}
    assert collect(result(measured=True,score=.8),p)["dataset_revision"]=="a"*40
    print("Structured-result integrity: 7/7 synthetic checks passed")

if __name__=="__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    else:
        src,meta,dest=map(Path,sys.argv[1:])
        try: data=json.loads(src.read_text())
        except (OSError,ValueError): data=None
        report=collect(data,json.loads(meta.read_text()))
        dest.write_text(json.dumps(report,indent=2)+"\n")
        # Report only these safe fields in the public CI log.
        print(json.dumps(report,indent=2))
        if not report["measured"]:
            sys.exit(2)
