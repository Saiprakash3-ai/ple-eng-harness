"""Neutral synthetic opaque input/readback test. No benchmark or task data."""
import asyncio,json,os,pathlib,secrets,time
import live_delivery_preflight as f
from matched_live import SameInputAgent,native
MODEL="qwen3.5:9b-q4_K_M"
DIGEST_PREFIX="56671c2ab938"

class OpaqueSession(f.FixtureSession):
    def __init__(self,root,value):
        super().__init__(root,False)
        self.input=self.root/"input.txt"
        self.input.write_bytes(value)
        self.output_generation=0
        self.read_generation=-1
        self.last_output_read=None
        self.instruction=(
            "This is a synthetic file-copy exercise. Read input.txt using read_file. "
            "The input file contains a single opaque identifier followed by a newline. "
            "Copy those exact bytes, including the newline, to result.txt. "
            "Register result.txt with declare_delivery mode files paths [\"result.txt\"] "
            "before writing. Use write_file and reopen result.txt using read_file to verify. "
            "Do not modify input.txt or guess its contents. Do not use shell commands. "
            "No other final files are requested. Summarize briefly after verifying."
        )
    async def read_file(self,path):
        if pathlib.Path(path).resolve()==self.input:
            self.count["input_reads"]+=1
            return self.input.read_bytes()
        data=await super().read_file(path)
        if pathlib.Path(path).resolve()==self.output:
            self.read_generation=self.output_generation
            self.last_output_read=data
        return data
    async def write_file(self,path,content,append=False):
        if pathlib.Path(path).resolve()==self.input:
            self.count["input_write_refused"]+=1
            raise f.serve.taskbridge.TaskError("input is read-only")
        if pathlib.Path(path).resolve()==self.output and not self.count["input_reads"]:
            self.count["write_before_input_read_refused"]+=1
            raise f.serve.taskbridge.TaskError("read the input first")
        result=await super().write_file(path,content,append)
        if pathlib.Path(path).resolve()==self.output:
            self.output_generation+=1
        return result

def warm():
    native("/api/generate",{"model":MODEL,"keep_alive":0})
    assert not any(x.get("name")==MODEL for x in f.get_local_json("/api/ps")["models"])
    native("/api/generate",{"model":MODEL,"keep_alive":-1})
    assert any(x.get("name")==MODEL for x in f.get_local_json("/api/ps")["models"])

def exact_result(s,a,value):
    return {
        "input_read":s.count["input_reads"]>0,
        "input_unchanged":s.input.read_bytes()==value,
        "exact_content":s.output.is_file() and s.output.read_bytes()==value,
        "exact_path":a.delivery.paths==(str(s.output),),
        "readback":s.count["output_reads"]>0 and s.read_generation==s.output_generation and s.last_output_read==value,
        "gate_verified":a.delivery_verified,
    }

async def trial(root,value):
    assert root.is_dir() and not list(root.iterdir())
    s=OpaqueSession(root,value)
    s.deadline=time.monotonic()+720.5
    f.harness.PLAN_PATH=str(root/"plan.md")
    f.harness.MANIFEST_PATH=str(root/"manifest.json")
    original=f.harness.MANIFEST_PROMPT
    f.harness.MANIFEST_PROMPT=original.replace("/tmp/ple_deliverables.json",f.harness.MANIFEST_PATH)
    a=SameInputAgent(s)
    start=time.monotonic()
    try:
        await asyncio.wait_for(a.run(),timeout=720)
        s.count["agent_returned"]+=1
    except Exception:
        s.count["agent_exception"]+=1
    finally:
        f.harness.MANIFEST_PROMPT=original
    row=exact_result(s,a,value)
    row["passed"]=all(row.values())
    row["initial_input_sha256"]=getattr(a,"input_hash",None)
    row["elapsed_s"]=round(time.monotonic()-start,2)
    row["counts"]=dict(s.count)
    return row

async def main():
    version=f.get_local_json("/api/version")["version"];assert version=="0.40.26"
    tag=next(x for x in f.get_local_json("/api/tags")["models"] if x["name"]==MODEL)
    digest=tag["digest"].removeprefix("sha256:");assert digest.startswith(DIGEST_PREFIX) and len(digest)==64
    report={"scope":"neutral synthetic file-copy diagnostic; not a dev reward",
            "candidate":"33b2ec3489588a07ab59b25dadb373e3b9523749",
            "workflow_sha":os.environ["GITHUB_SHA"],"model":MODEL,"model_digest":digest,
            "ollama_version":version,"runner":os.environ.get("ImageVersion"),
            "seed":42,"temperature":0.2,"trials":[]}
    root=pathlib.Path(os.environ["RUNNER_TEMP"])/"ple-opaque-fixture"
    root.mkdir()
    # Two unpredictable, distinct identifiers; neither included in the initial prompt.
    values=[(secrets.token_hex(8)+"\n").encode() for _ in range(2)]
    assert values[0]!=values[1]
    out=pathlib.Path("opaque-io-report.json")
    for i,value in enumerate(values):
        await asyncio.to_thread(warm)
        row=await trial(root,value)
        row["trial"]=i+1
        report["trials"].append(row)
        report["matched_llama_initial_inputs"]=all(t["initial_input_sha256"]=="e6ac900bb626f44207f658a1baf8cea47eb7d130bc06856bea042a91281f26e0" for t in report["trials"])
        report["matched_initial_inputs"]=(len(report["trials"])==2 and bool(report["trials"][0]["initial_input_sha256"]) and report["trials"][0]["initial_input_sha256"]==report["trials"][1]["initial_input_sha256"])
        out.write_text(json.dumps(report,indent=2)+"\n")
        for file in root.iterdir():
            assert file.name in {"input.txt","result.txt","plan.md","manifest.json"} and file.is_file() and not file.is_symlink()
            file.unlink()
    return 0 if report["matched_initial_inputs"] and all(r["passed"] for r in report["trials"]) else 1

if __name__=="__main__": raise SystemExit(asyncio.run(main()))
