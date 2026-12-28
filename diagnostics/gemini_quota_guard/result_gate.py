"""Read safe aggregate metadata only. Never convert CI success to benchmark success."""
from math import isfinite
from pace_proxy import ALLOWED

def classify(summary,ci,health,*,free_verified=False,terms_cleared=False,artifact_accepted=False):
    target=ci.get("model")
    judge=ci.get("judge")
    reasons=[]
    if target not in ALLOWED or summary.get("model")!="google-cloud/"+str(target):
        reasons.append("model_identity_mismatch")
    if ci.get("judge_used") is True:
        if judge not in ALLOWED or summary.get("judge_model") not in (judge,"google-cloud/"+str(judge)):
            reasons.append("judge_identity_mismatch")
    elif ci.get("judge_used") is not False or judge is not None or summary.get("judge_model") is not None:
        reasons.append("judge_provenance_unverified")
    if health.get("quota_blocked") or health.get("daily_quota",0):
        reasons.append("quota_blocked")
    tasks=summary.get("tasks")
    measured=isinstance(tasks,list) and len(tasks)==1 and isinstance(tasks[0],dict)
    row=tasks[0] if measured else {}
    reward=row.get("reward")
    measured=measured and type(reward) in (int,float) and isfinite(reward) and 0<=reward<=1 and not summary.get("unmeasured")
    if not measured:reasons.append("unmeasured")
    elif row.get("kind")!="ok":reasons.append("harness_or_grader_failure")
    if not free_verified:reasons.append("free_tier_unverified")
    if not terms_cleared:reasons.append("data_terms_unverified")
    if not artifact_accepted:reasons.append("artifact_not_accepted")
    return {"measured":measured,"reward":reward if measured else None,"accepted":not reasons,
            "reasons":reasons}
