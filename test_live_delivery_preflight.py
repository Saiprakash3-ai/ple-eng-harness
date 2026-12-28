"""Test fixture with the actual V21 parser and controlled streamed tool deltas."""
import asyncio, json, os, sys, types
from types import SimpleNamespace as N
os.environ.update(MODEL_BASE_URL="http://127.0.0.1:4000/v1",MODEL_NAME="google-cloud/gemini-3.8-flash",
                  DELIVERY_GATE="1",VERIFY_ROUNDS="0",ARTIFACT_AUDIT="1",ARTIFACT_MANIFEST="1")
sdk=types.ModuleType("openai")
sdk.OpenAIError=type("OpenAIError",(Exception,),{})
sdk.APIError=type("APIError",(sdk.OpenAIError,),{})
sdk.APIStatusError=type("APIStatusError",(sdk.APIError,),{})
sdk.AsyncOpenAI=lambda **_:None
sys.modules["openai"]=sdk
import live_delivery_preflight as f
def chunk(text="",tool=None,finish=None):
    return N(usage=None,choices=[N(finish_reason=finish,delta=N(content=text,tool_calls=[] if tool is None else [tool]))])
def scripted_call(name,args):
    a=json.dumps(args); mid=len(a)//2
    return [chunk(tool=N(index=0,id="fixture-call",function=N(name=name,arguments=a[:mid]))),
            chunk(tool=N(index=0,id=None,function=N(name=None,arguments=a[mid:])),finish="tool_calls")]
def stop(): return [chunk(text="Finished",finish="stop")]
def setup(transcript):
    async def create(**kwargs):
        assert kwargs["stream"] and any(t["function"]["name"]=="declare_delivery" for t in kwargs["tools"])
        rows=transcript.pop(0)
        async def generate():
            for c in rows: yield c
        return generate()
    f.serve.client=N(chat=N(completions=N(create=create)))
async def main():
    original=f.harness.MANIFEST_PROMPT
    sequence=[scripted_call("declare_delivery",{"mode":"files","paths":["result.txt"]}),
              scripted_call("write_file",{"path":"result.txt","content":f.EXPECTED}),
              scripted_call("read_file",{"path":"result.txt"}),stop()]
    setup(sequence)
    row=await f.run_fixture(False)
    assert not sequence and row["passed"] and row["counts"]["tool_fragments"]==6 and row["counts"]["dispatched_calls"]==3
    print("PASS actual stream fragments, declaration, file write, read, checkpoint")
    f.harness.MANIFEST_PROMPT=original
    sequence=[scripted_call("write_file",{"path":"result.txt","content":f.EXPECTED}),
              scripted_call("read_file",{"path":"result.txt"}),
              scripted_call("declare_delivery",{"mode":"files","paths":["result.txt"]}),stop()]
    setup(sequence)
    row=await f.run_fixture(False)
    assert not sequence and row["passed"] and row["counts"]["declare_after_write"]==1
    assert row["counts"]["registered_exact_path"]==1
    print("PASS actual stream late declaration, prior snapshot, exact file and read")
    f.harness.MANIFEST_PROMPT=original
    sequence=[stop(),stop()]
    setup(sequence)
    row=await f.run_fixture(True)
    assert not sequence and not row["passed"] and row["counts"]["finish_stop"]==2 and row["repair_attempted"]
    print("PASS text-only refusal classified")
    f.harness.MANIFEST_PROMPT=original
    sequence=[scripted_call("declare_delivery",{"mode":"files","paths":["result.txt"]}),
              scripted_call("write_file",{"path":"not-allowed.txt","content":f.EXPECTED}),
              stop(),stop()]
    setup(sequence)
    row=await f.run_fixture(False)
    assert not row["passed"] and row["counts"]["tool_error"]==1
    print("PASS wrong output safely refused")
asyncio.run(main())
