"""Synthetic assertions only; exercise strict pairing with pinned public index."""
import sys,tempfile,json
from pathlib import Path
from paired_plan import index,matrices,AGENTS
from aggregate_pair import aggregate
tasks=index(sys.argv[1]); rows,probes,rest=matrices(tasks)
assert len(rows)==58 and len(probes)==2 and len(rest)==56
entry="a"*40;evaluator="b"*40;dataset="c"*40
def write(d,slot,t,rev=dataset,export_failed=False):
    d.mkdir()
    model=AGENTS[slot]
    obj={"task":t,"slot":slot,"entry_sha":entry,"evaluator_sha":evaluator,
      "dataset_revision":rev,"cloud_disabled":True,"actual_agent_model":model,
      "grading_mode":tasks[t],"actual_judge_model":None if tasks[t]=="checks" else AGENTS["qwen"],
      "config":{"COMPACT_AT_TOKENS":"8000","MAX_OUTPUT_TOKENS":"2048","REASONING_EFFORT":"low","TASK_TIME_CAP_MIN":"50","VERIFY_ROUNDS":"3","ENABLE_VISION":"0"},
      "model_digests":{model:"sha256:"+"a"*64,AGENTS["qwen"]:"sha256:"+"a"*64},
      "config_sha256":"d"*64,"measured":True,"kind":"ok","score":0}
    (d/"pilot-summary.json").write_text(json.dumps(obj))
    if export_failed:
        (d/"pilot-exits.json").write_text('{"evaluator_exit_code":1,"collector_exit_code":0}')
        (d/"measurement-status.json").write_text(json.dumps({"schema":1,"status":"measured_local_export_failed","grader_category":"not_grader_failure","evaluator_exit_code":1,"collector_exit_code":0,"measurement_valid":True,"local_export_ok":False}))
    else:
        (d/"pilot-exits.json").write_text('{"evaluator_exit_code":0,"collector_exit_code":0}')
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)
    def report(): return aggregate(p.rglob("pilot-summary.json"),tasks,entry,evaluator,dataset,"50","3")
    assert report()["models"]["qwen"]["full_mean"] is None
    write(p/"one","qwen",probes[0]["task"])
    r=report(); assert r["models"]["qwen"]["measured"]==1 and r["models"]["qwen"]["full_mean"] is None
    write(p/"two","llama",probes[0]["task"],"e"*40)
    assert report()["models"]["llama"]["measured"]==0
    write(p/"duplicate","qwen",probes[0]["task"])
    assert report()["models"]["qwen"]["measured"]==0
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)
    for i,t in enumerate(tasks):
        write(p/f"q{i}","qwen",t,export_failed=(i==0))
        write(p/f"l{i}","llama",t)
    r=aggregate(p.rglob("pilot-summary.json"),tasks,entry,evaluator,dataset,"50","3")
    assert r["diagnostic_complete"] and not r["complete"]
    assert r["models"]["qwen"]["diagnostic_mean"]==0 and r["models"]["qwen"]["full_mean"] is None
    assert r["models"]["qwen"]["local_export_failed"]==1
    assert r["models"]["llama"]["full_mean"]==0
    (p/"q0"/"measurement-status.json").unlink()
    r=aggregate(p.rglob("pilot-summary.json"),tasks,entry,evaluator,dataset,"50","3")
    assert not r["diagnostic_complete"] and r["models"]["qwen"]["diagnostic_mean"] is None
print("Paired plan/aggregate: original and diagnostic-completeness synthetic assertions passed")
