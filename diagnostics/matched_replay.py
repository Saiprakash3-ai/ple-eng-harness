"""Run identical benign fixed streamed fixture scripts on each candidate checkout."""
import asyncio, json, os, sys, tempfile, types, pathlib
from types import SimpleNamespace as N
os.environ.update(MODEL_BASE_URL="http://127.0.0.1:4000/v1",MODEL_NAME="google-cloud/gemini-3.8-flash", DELIVERY_GATE="1", VERIFY_ROUNDS="0", ARTIFACT_AUDIT="1",ARTIFACT_MANIFEST="1",LEAN_SYSTEM="1")
sdk=types.ModuleType("openai")
sdk.OpenAIError=type("OpenAIError",(Exception,),{})
sdk.APIError=type("APIError",(sdk.OpenAIError,),{})
sdk.APIStatusError=type("APIStatusError",(sdk.APIError,),{})
sdk.AsyncOpenAI=lambda **_:None
sys.modules["openai"]=sdk
import live_delivery_preflight as f
def chunk(text="",tool=None,finish=None):
    return N(usage=None,choices=[N(finish_reason=finish,delta=N(content=text,tool_calls=[] if tool is None else [tool]))])
def call(name,args):
    a=json.dumps(args);mid=len(a)//2
    return [chunk(tool=N(index=0,id="fixture-call",function=N(name=name,arguments=a[:mid]))),chunk(tool=N(index=0,id=None,function=N(name=None,arguments=a[mid:])),finish="tool_calls")]
def stop():return [chunk(text="Finished",finish="stop")]
def install(transcript):
    async def create(**kwargs):
        assert kwargs["stream"]
        rows=transcript.pop(0)
        async def generate():
            for c in rows:yield c
        return generate()
    f.serve.client=N(chat=N(completions=N(create=create)))
ORIGINAL=f.harness.MANIFEST_PROMPT
async def scenario(name, order, stale=False, unavailable=False):
    with tempfile.TemporaryDirectory(prefix="synthetic-matched-") as td:
        s=f.FixtureSession(td)
        f.harness.PLAN_PATH=str(s.root/"plan.md")
        f.harness.MANIFEST_PATH=str(s.root/"manifest.json")
        f.harness.MANIFEST_PROMPT=ORIGINAL.replace("/tmp/ple_deliverables.json",f.harness.MANIFEST_PATH)
        if stale:s.output.write_text(f.EXPECTED)
        if unavailable:
            original=s.exec
            async def first_failure(command,timeout):
                s.exec=original
                return {"exit_code":1,"output":"","timed_out":False}
            s.exec=first_failure
        decl=call("declare_delivery",{"mode":"files","paths":["result.txt"]})
        write=call("write_file",{"path":"result.txt","content":f.EXPECTED})
        read=call("read_file",{"path":"result.txt"})
        rows={"early":[decl,write,read],"late":[write,decl,read]}[order]+[stop(),stop()]
        install(rows)
        a=f.ObservedAgent(s)
        await asyncio.wait_for(a.run(),timeout=20)
        exact=s.output.is_file() and s.output.read_bytes()==f.EXPECTED.encode()
        return {"case":name,"exact_content":exact,"reread":s.count["output_reads"]>0,"exact_registered":a.delivery.paths==(str(s.output),),"verified":a.delivery_verified,"counts":dict(s.count)}
async def main():
    rows=[]
    for args in [("early","early",False,False),("late","late",False,False),("unchanged_preexisting","late",True,False),("unavailable_first_probe","late",False,True)]:
        rows.append(await scenario(*args))
    print(json.dumps({"scope":"fixed scripted stream and benign file tool replay; not live model or competition reward","results":rows}))
asyncio.run(main())
