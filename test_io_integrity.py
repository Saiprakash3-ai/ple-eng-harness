"""Synthetic transport fixtures: no competition data/model/grade."""
import asyncio,base64,json,os,sys,tempfile,types
from pathlib import Path
os.environ.update(MODEL_NAME="offline-test",DELIVERY_GATE="1",ARTIFACT_MANIFEST="1")
sdk=types.ModuleType("openai")
sdk.OpenAIError=type("OpenAIError",(Exception,),{})
sdk.APIStatusError=type("APIStatusError",(sdk.OpenAIError,),{})
sdk.AsyncOpenAI=lambda **_:None
sys.modules["openai"]=sdk
import serve,harness,taskbridge,artifact_audit
class ProtocolSession(taskbridge.Session):
    def __init__(self,responses):
        self.responses=list(responses);self.calls=[]
    async def request(self,kind,**fields):
        self.calls.append((kind,fields));return self.responses.pop(0)
def read_response(data):
    return dict(ok=True,size=len(data),content_b64=base64.b64encode(data).decode(),truncated=False)
async def rejects(coro):
    try:await coro
    except taskbridge.TaskError:return
    raise AssertionError("malformed transport response accepted")
async def transport():
    data=b"complete synthetic data"
    assert await ProtocolSession([read_response(data)]).read_file("input")==data
    for r in [dict(read_response(data),content_b64="%%%"),dict(read_response(data),size=len(data)-1),
              dict(read_response(data),size=True),dict(read_response(data),truncated=True)]:
        await rejects(ProtocolSession([r]).read_file("input"))
    print("PASS exact read plus 4 invalid input responses")
    old=taskbridge.WRITE_CHUNK;taskbridge.WRITE_CHUNK=3
    try:
        s=ProtocolSession([{"ok":True,"size":3},{"ok":True,"size":6},{"ok":True,"size":7}])
        assert await s.write_file("out",b"1234567")==7 and [c[1]["append"] for c in s.calls]==[False,True,True]
        s=ProtocolSession([{"ok":True,"size":8},{"ok":True,"size":9}])
        assert await s.write_file("out",b"1234",append=True)==9
        for r in [dict(ok=True,size=2),dict(ok=True,size=4),dict(ok=True,size=True),dict(ok=True)]:
            await rejects(ProtocolSession([r]).write_file("out",b"123"))
        s=ProtocolSession([dict(ok=True,size=3),dict(ok=True,size=5)])
        await rejects(s.write_file("out",b"123456"))
        assert len(s.calls)==2
        print("PASS multipart/append and 5 bad acknowledgments (no retry)")
    finally:taskbridge.WRITE_CHUNK=old
class Fixture:
    workdir="/app";limits={};mcp_servers=[];final_message=""
    def __init__(self,d):self.d=d;self.logs=[]
    def time_left(self):return 1000
    async def log(self,text):self.logs.append(text)
    async def read_file(self,path):return b"a\xffb"
    async def exec(self,cmd,timeout):
        if cmd=="synthetic":return dict(exit_code=0,output="partial",timed_out=False,truncated=True)
        p=await asyncio.create_subprocess_shell(cmd,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE)
        out,_=await asyncio.wait_for(p.communicate(),timeout)
        return dict(exit_code=p.returncode,output=out.decode(),timed_out=False,truncated=False)
async def agent_checks():
    a=serve.Agent(Fixture(None))
    truncated=await a.bash("synthetic")
    assert "output truncated" in truncated and not a.inspection_succeeded("bash",{},truncated)
    invalid=await a.read_file("input")
    assert "not valid UTF-8" in invalid and not a.inspection_succeeded("read_file",{},invalid) and "\ufffd" not in invalid
    await a.run_tool("read_file",{"path":"PRIVATE_SYNTHETIC_NAME"})
    assert all("PRIVATE_SYNTHETIC_NAME" not in line for line in a.session.logs)
    print("PASS input truncation, encoding, verification and metadata-only logging")
    with tempfile.TemporaryDirectory() as td:
        r=Path(td);path=r/"result.json";path.write_text("{broken")
        a=serve.Agent(Fixture(r));a.delivery.mode="files";a.delivery.paths=(str(path),)
        result=await a.audit_written_artifacts()
        assert "common-format parser rejected file" in result
        # Test protected targets using a synthetic private folder, not actual credentials.
        protected=r/"private";protected.mkdir();(protected/"fixture.json").write_text("{}")
        link=r/"linked";link.symlink_to(protected,target_is_directory=True)
        before=artifact_audit.PROTECTED_PREFIXES
        artifact_audit.PROTECTED_PREFIXES=(str(protected),)
        try:
            paths=[str(link/"fixture.json")]
            reply=await a.session.exec(artifact_audit.command(paths),10)
            assert "protected path; not inspected" in artifact_audit.summarize(reply,paths)
            assert "unavailable" in artifact_audit.summarize(dict(reply,truncated=True),paths)
        finally:artifact_audit.PROTECTED_PREFIXES=before
    print("PASS gate-declared malformed file, protected parent and truncated audit")
async def main():
    await transport();await agent_checks()
asyncio.run(main())
