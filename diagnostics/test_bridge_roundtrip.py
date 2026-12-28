"""Neutral synthetic round trip through V28 taskbridge and pinned official PLE relay.

The harness is scripted; no model or competition task data. The relay uses a
strict allowlisted local executor instead of Docker. No arbitrary commands,
HTTP, upload, or access outside two fixture files.
"""
import asyncio,base64,json,pathlib,shlex,tempfile,time
import websockets
from websockets.asyncio.server import serve
from kit import protocol as P, relay
import taskbridge

class InertExecutor:
    def __init__(self,root,source,output,value):
        self.root=root
        self.calls=[]
        q=shlex.quote(str(output)); payload=shlex.quote(base64.b64encode(value).decode())
        write=(f'set -o pipefail; mkdir -p "$(dirname {q})" && printf %s'
               f' {payload} | base64 -d > {q} && stat -L -c %s -- {q}')
        self.allowed=[
            relay.read_script(str(source),relay.SIZE_MARK),
            write,
            relay.read_script(str(output),relay.SIZE_MARK),
        ]
    async def exec(self, command, *, cwd, timeout_sec, user=None):
        parts=shlex.split(command)
        assert pathlib.Path(cwd)==self.root and user is None
        assert len(parts)==7 and parts[:3]==["timeout","-k",str(relay.KILL_GRACE_SEC)]
        assert 1<=int(parts[3])<=P.DEFAULT_EXEC_TIMEOUT_SEC and parts[4:6]==["bash","-c"]
        assert self.allowed and parts[6]==self.allowed.pop(0),"non-fixture command refused"
        self.calls.append(len(self.calls)+1)
        p=await asyncio.create_subprocess_exec(*parts,cwd=cwd,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.STDOUT)
        out,_=await asyncio.wait_for(p.communicate(),min(10,timeout_sec))
        return p.returncode,out.decode('utf-8')
    async def upload(self,*args):raise AssertionError("uploads disabled")
    async def healthy(self):return True
    async def answers(self):return True

class ObservedRelay(relay.Relay):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.roundtrips=[]
    def _record(self,request,result,seconds):
        self.roundtrips.append({"kind":request["type"],"id_match":request["id"]==result["id"],"request_id":request["id"],"result_ok":result.get("ok") is True,"byte_count":result.get("size")})
        super()._record(request,result,seconds)

async def main():
    start=time.monotonic()
    with tempfile.TemporaryDirectory(prefix="ple-neutral-bridge-") as td:
        root=pathlib.Path(td).resolve()
        source=root/"input.txt"; output=root/"result.txt"
        value="neutral opaque example: αβ\n".encode()
        source.write_bytes(value)
        worker=InertExecutor(root,source,output,value)
        client=ObservedRelay(worker,workdir=str(root),agent_timeout_sec=30)
        events={}
        async def scripted(s):
            received=await s.read_file("input.txt")
            events["read_exact"]=received==value
            events["write_count_exact"]=await s.write_file("result.txt",received)==len(received)
            events["final_read_exact"]=await s.read_file("result.txt")==received
            return "Neutral scripted I/O completed"
        async def connect(ws):await taskbridge._session(ws,scripted)
        async with serve(connect,"127.0.0.1",0,max_size=taskbridge.MAX_FRAME,ping_interval=None) as server:
            port=server.sockets[0].getsockname()[1]
            # Direct localhost only: same websocket client/server and relay frame API.
            ws=await asyncio.wait_for(client.connect(f"ws://127.0.0.1:{port}"),timeout=5)
            outcome=await asyncio.wait_for(client.run(ws,"Neutral synthetic I/O only"),timeout=40)
        events.update({
            "input_unchanged":source.read_bytes()==value,
            "output_exact":output.is_file() and output.read_bytes()==value,
            "matched_ids":len(client.roundtrips)==3 and all(r["id_match"] for r in client.roundtrips) and len({r["request_id"] for r in client.roundtrips})==3,
            "all_results_ok":all(r["result_ok"] for r in client.roundtrips),
            "byte_counts_exact":all(r["byte_count"]==len(value) for r in client.roundtrips),
            "expected_requests":outcome.requests==3 and outcome.kinds=={"read_file":2,"write_file":1},
            "no_malformed":outcome.malformed==0,
            "normal_completion":outcome.status=="completed" and outcome.final_message=="Neutral scripted I/O completed" and not outcome.infra,
            "allowlist_consumed":not worker.allowed and len(worker.calls)==3,
        })
        report={"scope":"neutral scripted actual websocket bridge and official relay; strict local executor instead of Docker; no model or benchmark score","protocol":P.VERSION,"websockets_version":websockets.__version__,"evaluator_revision":"40357c967e22240509792623c54ffd4a61e044d3","candidate_revision":"33b2ec3489588a07ab59b25dadb373e3b9523749","checks":events,"roundtrips":client.roundtrips,"elapsed_s":round(time.monotonic()-start,3),"passed":all(events.values())}
        pathlib.Path("bridge-roundtrip-report.json").write_text(json.dumps(report,indent=2)+"\n")
        print(json.dumps(report,indent=2))
        assert report["passed"]

if __name__=="__main__":asyncio.run(main())
