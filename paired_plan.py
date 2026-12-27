"""Use only official task IDs and modes from the pinned public index."""
import json,re,sys
from pathlib import Path
AGENTS={"qwen":"qwen3-vl:8b-instruct","llama":"llama3.1:8b"}
PROBE="fire-test-validation-memo"
def index(path):
    tasks={};cur=None
    for line in Path(path).read_text().splitlines():
        if m:=re.fullmatch(r"- id: ([a-z0-9-]+)",line):
            cur=m[1];assert cur not in tasks;tasks[cur]=None
        if m:=re.fullmatch(r"  grading: (checks|checks-judge|rubric)",line):
            assert cur in tasks and tasks[cur] is None;tasks[cur]=m[1]
    assert len(tasks)==29 and all(tasks.values()) and tasks[PROBE]=="rubric"
    return tasks
def matrices(tasks):
    rows=[{"task":t,"slot":slot,"agent":model,"grading":mode} for t,mode in tasks.items() for slot,model in AGENTS.items()]
    assert len(rows)==58 and len({(r["task"],r["slot"]) for r in rows})==58
    return rows,[r for r in rows if r["task"]==PROBE],[r for r in rows if r["task"]!=PROBE]
if __name__=="__main__":
    rows,probe,remaining=matrices(index(sys.argv[1]))
    checks=[r for r in rows if r["grading"]=="checks"]
    judge=[r for r in rows if r["grading"]!="checks"]
    assert len(checks)==24 and len(judge)==34
    with open(sys.argv[2],"a") as f:
        for key,rs in [("probe",probe),("remaining",remaining),("checks",checks),("judge",judge),("judge_remaining",[r for r in judge if r["task"]!=PROBE]),("all",rows)]:
            print(key+"="+json.dumps({"include":rs},separators=(",",":")),file=f)
    print("Pinned index:",len(rows),"planned distinct task/model cells; probes:",len(probe),"remaining:",len(remaining),"checks-only:",len(checks),"judge-required:",len(judge))
