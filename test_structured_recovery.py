"""Actual SDK request-shape and agent-loop tests using inert synthetic replies."""
import asyncio,json,tempfile,types
from pathlib import Path
from test_delivery_gate import Session
import serve,action_recovery
N=types.SimpleNamespace
# Test stub mirrors the exception inheritance used by the actual SDK.
class APIError(serve.openai.OpenAIError): pass
class Status(APIError):
    def __init__(self): self.status_code=400
serve.openai.APIError=APIError
serve.openai.APIStatusError=Status
serve.TEXT_ACTION_RECOVERY=True
serve.STRUCTURED_ACTION_RECOVERY=True
def msg(text,finish="stop"):
    return [N(usage=None,choices=[N(finish_reason=finish,delta=N(content=text,tool_calls=[]))])]
def action(name,args):
    return msg(json.dumps({"tool":name,"arguments":args}))
def native(name,args):
    p=N(index=0,id="native-call",function=N(name=name,arguments=json.dumps(args)))
    return [N(usage=None,choices=[N(finish_reason="tool_calls",delta=N(content="",tool_calls=[p]))])]
done=msg("Completed synthetic task.")
deliver=action("declare_delivery",{"mode":"files","paths":["out.txt"]})
write=action("write_file",{"path":"out.txt","content":"synthetic verified file"})
reopen=action("read_file",{"path":"out.txt"})
class Recorder:
    def __init__(self,rows):
        self.rows=list(rows);self.requests=[]
    async def create(self,**kwargs):
        self.requests.append(kwargs)
        row=self.rows.pop(0)
        if isinstance(row,BaseException): raise row
        async def yield_rows():
            for c in row: yield c
        return yield_rows()
async def trial(name,rows,expected,structured_calls,actions,expected_remaining=0):
    rec=Recorder(rows);serve.client=N(chat=N(completions=N(create=rec.create)))
    with tempfile.TemporaryDirectory() as td:
        s=Session(Path(td));a=serve.Agent(s)
        result=await a.run()
        assert a.delivery_verified==expected,(name,result)
        assert (Path(td)/"out.txt").exists()==expected
        if expected: assert (Path(td)/"out.txt").read_text()=="synthetic verified file"
        assert a.text_action_count==actions,(name,a.text_action_count)
        assert len(rec.rows)==expected_remaining,(name,len(rec.rows))
        structured=[r for r in rec.requests if "response_format" in r]
        assert len(structured)==structured_calls,(name,len(structured))
        for r in structured:
            assert "tools" not in r and "tool_choice" not in r
            schema=r["response_format"]["json_schema"]["schema"]
            assert "declare_delivery" in schema["properties"]["tool"]["enum"]
            assert schema["required"]==["tool","arguments"]
        for r in rec.requests:
            if "response_format" not in r:
                assert r["tools"] and r["tool_choice"] in ("auto","none")
        print(json.dumps({"case":name,"verified":expected,"requests":len(rec.requests),"structured":structured_calls,"actions":actions}))
async def main():
    await trial("constrained recovery requests, exact delivery", [done,deliver,write,reopen,done],True,3,3)
    await trial("two invalid envelopes fail closed",[done,msg("{}"),msg("wrong")],False,2,0)
    await trial("one invalid envelope then valid",[done,msg("{}"),deliver,write,reopen,done],True,4,3)
    await trial("truncated action not executed",[done,msg('{"tool":"write_file","arguments":{}}',"length"),deliver,write,reopen,done],True,4,3)
    await trial("unsupported format native fallback",[done,Status(),deliver,write,reopen,done],True,1,3)
    await trial("native tool compatibility",[native("declare_delivery",{"mode":"files","paths":["out.txt"]}),native("write_file",{"path":"out.txt","content":"synthetic verified file"}),done],True,0,0)
    assert action_recovery.structured_budget(89,0)==(0,0)
    assert action_recovery.structured_budget(100,10)==(90,16)
    assert action_recovery.structured_budget(1000,100)==(540,16)
    assert action_recovery.structured_budget(10000,100)==(1800,16)
    assert action_recovery.structured_budget(None,100)==(900,16)
    print("PASS six controlled SDK/agent-loop cases, five budget assertions")
asyncio.run(main())
