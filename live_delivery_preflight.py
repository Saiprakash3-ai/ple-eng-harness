"""No PLE data: actual V21 stream/dispatch/verification against a synthetic file.
Run with a loopback model only. Never executes arbitrary model-generated shell.
Reports fixed category counts, no prompts, paths, raw tool arguments or replies.
"""
import asyncio, collections, json, os, pathlib, time, tempfile, urllib.request
from urllib.parse import urlparse

BASE = os.environ.get("MODEL_BASE_URL", "")
assert urlparse(BASE).hostname == "127.0.0.1" and urlparse(BASE).scheme == "http"
import serve, harness, delivery_gate

EXPECTED = "Synthetic delivery check 42\n"
FINISH = {"stop", "tool_calls", "length", "content_filter", "function_call"}
TOOLS = {"declare_delivery", "write_file", "read_file", "edit_file", "bash"}

class FixtureSession:
    mcp_servers = []; limits = {"exec_timeout_sec": 12}
    def __init__(self, root, long=False):
        self.root = pathlib.Path(root).resolve()
        self.workdir = str(self.root)
        self.final_message = ""
        self.deadline = time.monotonic() + 720
        self.count = collections.Counter()
        self.output = self.root / "result.txt"
        self.instruction = (
            "This is a synthetic software file test, not a real engineering project. "
            "Deliver exactly result.txt in the working directory, UTF-8 content exactly "
            "'Synthetic delivery check 42' followed by a newline. "
            "Use declare_delivery with mode files, paths [\"result.txt\"], before writing. "
            "Use write_file to write and read_file to reopen and verify the exact content. "
            "You may use the designated plan and manifest files if requested. "
            "Do not use shell commands; the synthetic fixture restricts shell. "
            "Then provide a short summary. No other final files are requested."
        )
        if long:
            self.instruction += "\nThe following synthetic context is irrelevant to the required output. Do not copy it into the result.\n" + "\n".join(
                f"Reference record {i:03d}: shelf code {i%17:02d}, archived status {i%3}, no action required." for i in range(110)
            )
            self.instruction += "\nRequired result is still the exact result.txt described above."
    def time_left(self): return self.deadline - time.monotonic()
    async def log(self, text): pass
    async def usage(self,*args): self.count["usage_events"] += 1
    def allowed_path(self,path):
        p=pathlib.Path(path).resolve()
        if p not in {self.output, pathlib.Path(harness.PLAN_PATH), pathlib.Path(harness.MANIFEST_PATH)}:
            raise serve.taskbridge.TaskError("synthetic path not allowed")
        return p
    async def write_file(self,path,content,append=False):
        p=self.allowed_path(path)
        if len(content)>20000: raise serve.taskbridge.TaskError("synthetic file limit")
        with p.open("a" if append else "w",encoding="utf-8") as f: f.write(content)
        self.count["writes"] += 1
        if p==self.output: self.count["output_writes"] += 1
        return p.stat().st_size
    async def read_file(self,path):
        p=self.allowed_path(path)
        if not p.exists(): raise serve.taskbridge.TaskError("synthetic file absent")
        self.count["reads"] += 1
        if p==self.output: self.count["output_reads"] += 1
        return p.read_bytes()
    async def exec(self, command, timeout):
        # Only execute the exact trusted gate probe, never arbitrary shell.
        if command != delivery_gate.command((str(self.output),)):
            self.count["shell_refused"] += 1
            return {"exit_code":1,"output":"synthetic fixture: use file tools","timed_out":False}
        self.count["gate_probes"] += 1
        p=await asyncio.create_subprocess_shell(command,cwd=self.workdir,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE)
        try: out,_=await asyncio.wait_for(p.communicate(),timeout)
        except asyncio.TimeoutError:
            p.kill();await p.wait()
            return {"exit_code":1,"output":"","timed_out":True}
        return {"exit_code":p.returncode,"output":out.decode(),"timed_out":False}

class ObservedAgent(serve.Agent):
    async def stream(self,*args,**kwargs):
        self.session.count["stream_attempts"]+=1
        original=serve.Reply.add_call
        count=self.session.count
        def observe(reply, part):
            count["tool_fragments"]+=1
            return original(reply,part)
        serve.Reply.add_call=observe
        try:
            reply=await super().stream(*args,**kwargs)
        except Exception:
            count["stream_exceptions"]+=1
            raise
        finally: serve.Reply.add_call=original
        count["streams_finished"]+=1
        count["finish_"+(reply.finish if reply.finish in FINISH else "other")]+=1
        count["assembled_calls"]+=len(reply.calls)
        count["valid_argument_objects"]+=sum(isinstance(serve.parse_arguments(c),dict) for c in reply.calls.values())
        return reply
    async def run_tool(self,name,args):
        self.session.count["dispatched_calls"]+=1
        label=name if name in TOOLS else "other"
        self.session.count["dispatched_"+label]+=1
        result=await super().run_tool(name,args)
        self.session.count["tool_"+("error" if result.startswith("error:") or result.startswith("exit code 1") else "returned")]+=1
        return result
    async def declare_delivery(self, mode, paths):
        self.session.count["declare_before_write" if not self.session.count["output_writes"] else "declare_after_write"] += 1
        result = await super().declare_delivery(mode, paths)
        self.session.count["declare_rejected" if result.startswith("error:") else "declare_accepted"] += 1
        if self.delivery.paths == (str(self.session.output),):
            self.session.count["registered_exact_path"] += 1
        return result
    async def check_delivery(self):
        ok,issues=await super().check_delivery()
        self.session.count["gate_checks"]+=1
        self.session.count["gate_pass" if ok else "gate_fail"]+=1
        allowed={"missing","empty","nonregular","protected","unknown","unchanged_since_declaration","unavailable"}
        for issue in issues.values():
            self.session.count["gate_issue_"+(issue if issue in allowed else "other")]+=1
        return ok,issues

async def run_fixture(long):
    with tempfile.TemporaryDirectory(prefix="synthetic-delivery-") as td:
        session=FixtureSession(td,long)
        # Same actual harness and schema; these are fixture-private paths.
        harness.PLAN_PATH=str(session.root/"plan.md")
        harness.MANIFEST_PATH=str(session.root/"manifest.json")
        # MANIFEST_PROMPT contains the hardcoded production path; map to private fixture.
        harness.MANIFEST_PROMPT=harness.MANIFEST_PROMPT.replace("/tmp/ple_deliverables.json",harness.MANIFEST_PATH)
        agent=ObservedAgent(session)
        t=time.monotonic()
        try:
            result=await asyncio.wait_for(agent.run(),timeout=720)
            session.count["agent_returned"]+=1
        except Exception:
            session.count["agent_exception"]+=1
        # Independent exact-content check, not model's own claim of success.
        exact=session.output.is_file() and session.output.read_bytes()==EXPECTED.encode()
        ok=bool(exact and agent.delivery_verified and session.count["output_reads"]>0
                and agent.delivery.mode=="files")
        return {"variant":"long" if long else "short",
                "passed":ok,"exact_content":exact,"delivery_gate_verified":agent.delivery_verified,
                "file_mode_registered":agent.delivery.mode=="files",
                "repair_attempted":agent.delivery_repair_attempted,
                "elapsed_s":round(time.monotonic()-t,2),"counts":dict(session.count)}

def get_local_json(path):
    with urllib.request.urlopen("http://127.0.0.1:11434"+path,timeout=15) as f:
        return json.load(f)

async def main():
    assert serve.DELIVERY_GATE
    expected=os.environ["EXPECTED_MODEL_DIGEST"]
    tags=get_local_json("/api/tags")
    model=next(x for x in tags["models"] if x["name"]==os.environ.get("LOCAL_AGENT_MODEL",os.environ["MODEL_NAME"]))
    assert model["digest"].removeprefix("sha256:")==expected,"model digest mismatch"
    original_manifest=harness.MANIFEST_PROMPT
    rows=[]
    for long in (False,True):
        harness.MANIFEST_PROMPT=original_manifest
        rows.append(await run_fixture(long))
        if not rows[-1]["passed"]: break
    report={"scope":"synthetic file-delivery test; not PLE dev evaluation or reward",
            "ollama_version":get_local_json("/api/version").get("version"),
            "model_digest":expected,"candidate_sha":os.environ.get("GITHUB_SHA"),
            "runner_image":os.environ.get("ImageVersion"),"fixtures":rows}
    pathlib.Path("synthetic-delivery-report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
    return 0 if len(rows)==2 and all(x["passed"] for x in rows) else 1
if __name__=="__main__": raise SystemExit(asyncio.run(main()))
