"""Synthetic assertions only; exercise strict pairing with pinned public index."""
import sys,tempfile,json
from pathlib import Path
from paired_plan import index,matrices,AGENTS
from aggregate_pair import aggregate
tasks=index(sys.argv[1]); rows,probes,rest=matrices(tasks)
assert len(rows)==58 and len(probes)==2 and len(rest)==56
entry="a"*40;evaluator="b"*40;dataset="c"*40
def write(d,slot,t,rev=dataset):
    d.mkdir()
    model=AGENTS[slot]
    obj={"task":t,"slot":slot,"entry_sha":entry,"evaluator_sha":evaluator,
      "dataset_revision":rev,"cloud_disabled":True,"actual_agent_model":model,
      "grading_mode":tasks[t],"actual_judge_model":None if tasks[t]=="checks" else AGENTS["qwen"],
      "config":{"COMPACT_AT_TOKENS":"8000","MAX_OUTPUT_TOKENS":"2048","REASONING_EFFORT":"low","TASK_TIME_CAP_MIN":"50","VERIFY_ROUNDS":"3","ENABLE_VISION":"0"},
      "model_digests":{model:"sha256:"+"a"*64,AGENTS["qwen"]:"sha256:"+"a"*64},
      "config_sha256":"d"*64,"measured":True,"score":0}
    (d/"pilot-summary.json").write_text(json.dumps(obj))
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
print("Paired plan/aggregate: 5/5 synthetic assertions passed")
