"""Controlled agent-loop integration with real synthetic file contents, no model/API."""
import asyncio,json,os,subprocess,sys,tempfile,types
from pathlib import Path
os.environ.update(TASK_TIME_CAP_MIN="0",VERIFY_ROUNDS="1",VERIFY_MIN_SEC="10",VERIFY_MIN_SHARE="0.1",MODEL_NAME="offline-test")
sdk=types.ModuleType("openai")
sdk.OpenAIError=type("OpenAIError",(Exception,),{})
sdk.APIStatusError=type("APIStatusError",(sdk.OpenAIError,),{})
sdk.AsyncOpenAI=lambda **_:None
sys.modules["openai"]=sdk
import serve
class Session:
    mcp_servers=[];limits={};deadline=None;final_message=""
    instruction="Synthetic task: create JSON."
    def __init__(self,root):
        self.workdir=str(root);self.audit_calls=0;self.logs=[]
    def time_left(self):return 1000
    async def log(self,text):self.logs.append(text)
    async def write_file(self,path,content,append=False):
        p=Path(path);p.write_text(content);return p.stat().st_size
    async def read_file(self,path):return Path(path).read_bytes()
    async def exec(self,command,timeout):
        self.audit_calls+=1
        p=await asyncio.create_subprocess_shell(command,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE)
        out,_=await asyncio.wait_for(p.communicate(),timeout)
        return {"exit_code":p.returncode,"output":out.decode(),"timed_out":False}
def reply(text="",calls=()):
    r=serve.Reply();r.text=text;r.finish="tool_calls" if calls else "stop"
    for i,(name,args) in enumerate(calls):
        r.calls[i]={"id":f"call{i}","name":name,"arguments":json.dumps(args),"extra":{},"function_extra":{}}
    return r
class Agent(serve.Agent):
    def __init__(self,s):
        super().__init__(s); self.sent=[]
        self.script=[reply(calls=[("write_file",{"path":"bad.json","content":"{oops"})]),
                       reply("Finished"),reply(calls=[("read_file",{"path":"bad.json"})]),reply("Final")]
    async def complete(self,**kwargs):
        self.sent.append(json.loads(json.dumps(self.messages)))
        return self.script.pop(0)
async def run():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        results={}
        for enabled in [False,True]:
            serve.ARTIFACT_AUDIT=enabled
            s=Session(root);a=Agent(s)
            assert await a.run()=="Final"
            prompts=[m["content"] for turn in a.sent for m in turn if m["role"]=="user"]
            flagged=any("common-format parser rejected file" in p for p in prompts)
            assert s.audit_calls==int(enabled) and flagged==enabled
            assert (root/"bad.json").read_text()=="{oops"
            assert a.review_inspected=={1} # only the actual model tool read counts
            results["audit_on" if enabled else "audit_off"]={"malformation_detected":flagged,"read_only_audit_calls":s.audit_calls}
        original=serve.harness.MANIFEST_PATH
        serve.harness.MANIFEST_PATH=str(root/"manifest.json")
        try:
            solver=root/"solver.csv"
            subprocess.run([sys.executable,"-c","from pathlib import Path; Path("+repr(str(solver))+").write_text('a,b\\n1\\n')"],check=True)
            for enabled in [False,True]:
                serve.harness.ARTIFACT_MANIFEST=enabled
                s=Session(root);a=Agent(s)
                await a.write_file(serve.harness.MANIFEST_PATH,json.dumps(["solver.csv",serve.harness.MANIFEST_PATH]))
                audit=await a.audit_written_artifacts()
                assert ("inconsistent delimited row width" in audit)==enabled, audit
                assert s.audit_calls==int(enabled)
                assert str(solver) not in a.written
                assert serve.harness.MANIFEST_PATH not in a.written
                assert serve.harness.MANIFEST_PATH not in serve.harness.fallback_summary(a.written)
                if enabled:
                    await a.write_file(serve.harness.MANIFEST_PATH,'not json')
                    assert not a.declared_deliverables and "invalid" in a.manifest_status
                results["manifest_on" if enabled else "manifest_off"]={"shell_generated_malformation_detected":enabled,"read_only_audit_calls":s.audit_calls}
        finally:
            serve.harness.MANIFEST_PATH=original
            serve.harness.ARTIFACT_MANIFEST=False
        print(json.dumps({"scope":"controlled synthetic agent-loop feature test, not official dev reward","results":results},indent=2))
asyncio.run(run())
