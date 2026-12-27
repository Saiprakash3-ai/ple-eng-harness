"""Verify identities and construct precisely matched local-dev configuration."""
import hashlib,json,os,re,subprocess,sys
from pathlib import Path
from paired_plan import AGENTS,index
def sha(path):
    return subprocess.check_output(["git","-C",path,"rev-parse","HEAD"],text=True).strip()
def configure():
    t,slot=os.environ["TASKS"],os.environ["SLOT"]
    mode=index("ple/eval/dev_set.yaml")[t]
    assert mode==os.environ["GRADING_MODE"]
    agent=AGENTS[slot]; assert agent==os.environ["LOCAL_AGENT_MODEL"]
    assert sha("entry")==os.environ["ENTRY_REF"] and sha("ple")==os.environ["PLE_REF"]
    assert sha("tools")==os.environ["GITHUB_SHA"]
    rev=os.environ["EXPECTED_DATASET_REVISION"]; assert re.fullmatch(r"[0-9a-f]{40}",rev)
    cap=os.environ["BUDGET_MIN"]; rounds=os.environ["VERIFY_ROUNDS"]
    assert cap in {"50","100","200"} and rounds in {"0","1","2","3"}
    p=Path("entry/submission.yaml"); src=p.read_text()
    m=re.search(r"^model_api:\s*['\"]?google-cloud/([\w.-]+)",src,re.M); assert m
    config={"COMPACT_AT_TOKENS":"8000","MAX_OUTPUT_TOKENS":"2048","REASONING_EFFORT":"low",
            "TASK_TIME_CAP_MIN":cap,"VERIFY_ROUNDS":rounds,"ENABLE_VISION":"0"}
    assert re.search(r"^env:\s*$",src,re.M)
    for k,v in config.items():
        pat=r"^(  "+re.escape(k)+r":\s*).*$"
        src,n=re.subn(pat,lambda match:match[1]+'"'+v+'"',src,flags=re.M)
        if not n: src=src.rstrip()+"\n  "+k+': "'+v+'"\n'
        else: assert n==1
    p.write_text(src)
    d={"task":t,"slot":slot,"entry_sha":sha("entry"),"tools_sha":sha("tools"),"evaluator_sha":sha("ple"),
       "expected_dataset_revision":rev,"declared_model_api":"google-cloud/"+m[1],
       "actual_agent_model":agent,"actual_agent_backend":"ollama-local","grading_mode":mode,
       "cloud_disabled":True,"actual_judge_model":None if mode=="checks" else AGENTS["qwen"],
       "config":config,"config_sha256":hashlib.sha256(src.encode()).hexdigest(),
       "mode":"matched_local_pair_non_exporting","ollama_context":16384}
    Path("safe-evidence/ci.json").write_text(json.dumps(d,indent=2)+"\n")
    with open(os.environ["GITHUB_ENV"],"a") as f: f.write("SERVED_AS="+m[1]+"\nJUDGE_MODEL="+m[1]+"\n")
if __name__=="__main__":configure()
