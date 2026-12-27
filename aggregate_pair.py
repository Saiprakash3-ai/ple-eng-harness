"""No imputation: enforce 58 distinct comparable measured cells."""
import csv,json,sys
from measurement_status import valid_score
from pathlib import Path
from paired_plan import AGENTS,index
def aggregate(paths,tasks,expected_entry,expected_eval,expected_dataset,budget,rounds):
    cells={(task,slot):[] for task in tasks for slot in AGENTS}
    for p in paths:
        try:
            r=json.loads(p.read_text()); exits=json.loads((p.parent/"pilot-exits.json").read_text())
            key=(r.get("task"),r.get("slot"))
            sidecar=p.parent/"measurement-status.json"
            status=json.loads(sidecar.read_text()) if sidecar.exists() else None
            if key in cells: cells[key].append((r,exits,status))
        except (OSError,ValueError):continue
    result=[]; digests={slot:set() for slot in AGENTS}; judge=set();config_hash=set()
    for (task,slot),arr in cells.items():
        row={"task":task,"slot":slot,"agent":AGENTS[slot],"grading":tasks[task],"status":"missing","reward":None}
        if len(arr)>1: row["status"]="duplicate"
        elif len(arr)==1:
            r,e,status=arr[0];c=r.get("config",{})
            strict=(e=={"evaluator_exit_code":0,"collector_exit_code":0}
                    and (status is None or status=={"schema":1,"status":"measured_local_export_ok",
                      "grader_category":"not_grader_failure","evaluator_exit_code":0,"collector_exit_code":0,
                      "measurement_valid":True,"local_export_ok":True}))
            diagnostic=(e=={"evaluator_exit_code":1,"collector_exit_code":0}
                        and status=={"schema":1,"status":"measured_local_export_failed",
                          "grader_category":"not_grader_failure","evaluator_exit_code":1,"collector_exit_code":0,
                          "measurement_valid":True,"local_export_ok":False}
                        and valid_score(r))
            valid=(r.get("entry_sha")==expected_entry and r.get("evaluator_sha")==expected_eval
                   and r.get("dataset_revision")==expected_dataset and r.get("cloud_disabled") is True
                   and r.get("actual_agent_model")==AGENTS[slot] and r.get("grading_mode")==tasks[task]
                   and r.get("actual_judge_model")== (None if tasks[task]=="checks" else AGENTS["qwen"])
                   and c=={"COMPACT_AT_TOKENS":"8000","MAX_OUTPUT_TOKENS":"2048","REASONING_EFFORT":"low",
                     "TASK_TIME_CAP_MIN":budget,"VERIFY_ROUNDS":rounds,"ENABLE_VISION":"0"}
                   and (strict or diagnostic)
                   and r.get("measured") is True and type(r.get("score")) in (int,float) and 0<=r["score"]<=1
                   and isinstance(r.get("model_digests"),dict)
                   and r["model_digests"].get(AGENTS[slot]) and r["model_digests"].get(AGENTS["qwen"])
                   and r.get("config_sha256"))
            if valid:
                digests[slot].add(r["model_digests"][AGENTS[slot]]);judge.add(r["model_digests"][AGENTS["qwen"]]);config_hash.add(r["config_sha256"])
                row.update(status="measured" if strict else "measured_export_failed",
                           reward=r["score"],runtime_s=r.get("runtime_s"),tokens=r.get("tokens",{}))
            else: row["status"]="unmeasured_or_mismatch"
        result.append(row)
    consistent=all(len(x)<=1 for x in digests.values()) and len(judge)<=1 and len(config_hash)<=1
    out={}
    for slot in AGENTS:
        valid=[x for x in result if x["slot"]==slot and x["status"]=="measured"]
        diagnostic=[x for x in result if x["slot"]==slot and x["status"] in ("measured","measured_export_failed")]
        out[slot]={"measured":len(valid),"diagnostic_measured":len(diagnostic),
                   "local_export_failed":len(diagnostic)-len(valid),"expected":29,
                   "full_mean":sum(x["reward"] for x in valid)/29 if len(valid)==29 and consistent else None,
                   "diagnostic_mean":sum(x["reward"] for x in diagnostic)/29 if len(diagnostic)==29 and consistent else None}
    return {"scope":"official local-development measurements; not Kaggle judge score","models":out,"consistent_identity":consistent,
            "complete":consistent and all(x["measured"]==29 for x in out.values()),
            "diagnostic_complete":consistent and all(x["diagnostic_measured"]==29 for x in out.values()),"rows":result}
if __name__=="__main__":
    folder,index_path,entry,evaluator,dataset,budget,rounds=sys.argv[1:]
    report=aggregate(Path(folder).rglob("pilot-summary.json"),index(index_path),entry,evaluator,dataset,budget,rounds)
    Path("paired-report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="rows"},indent=2))
