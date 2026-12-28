"""End-to-end local model short/long synthetic file verification. No PLE data."""
import asyncio,json,os,pathlib,time,urllib.request
import live_delivery_preflight as f
import render_pair as p
from matched_live import native
EXPECTED_REQUEST="fd7f1009dc759cad0f746b554ecf5f88d61f9fcd5b263f6bb5afd8fb32f1f849"
def warm():
    native("/api/generate",{"model":p.MODEL,"keep_alive":0})
    assert not any(x.get("name")==p.MODEL for x in f.get_local_json("/api/ps")["models"])
    native("/api/generate",{"model":p.MODEL,"keep_alive":-1})
    assert any(x.get("name")==p.MODEL for x in f.get_local_json("/api/ps")["models"])
def health():
    with urllib.request.urlopen("http://127.0.0.1:4000/health/liveliness",timeout=15) as r:
        return json.load(r)
async def fixture(root,long):
    assert root.is_dir() and not list(root.iterdir())
    s=f.FixtureSession(root,long)
    s.deadline=time.monotonic()+720.5
    f.harness.PLAN_PATH=str(root/"plan.md")
    f.harness.MANIFEST_PATH=str(root/"manifest.json")
    f.harness.MANIFEST_PROMPT=f.harness.MANIFEST_PROMPT.replace("/tmp/ple_deliverables.json",f.harness.MANIFEST_PATH)
    a=f.ObservedAgent(s)
    start=time.monotonic()
    try:
        await asyncio.wait_for(a.run(),timeout=720)
        s.count["agent_returned"]+=1
    except Exception:s.count["agent_exception"]+=1
    exact=s.output.is_file() and s.output.read_bytes()==f.EXPECTED.encode()
    path=a.delivery.paths==(str(s.output),)
    readback=s.count["output_reads"]>0
    return {"variant":"long" if long else "short","exact_content":exact,"exact_path":path,
            "readback":readback,"gate_verified":a.delivery_verified,
            "passed":bool(exact and path and readback and a.delivery_verified),
            "elapsed_s":round(time.monotonic()-start,2),"counts":dict(s.count)}
async def main():
    out=pathlib.Path("seeded-delivery-report.json")
    version=f.get_local_json("/api/version")["version"];assert version=="0.40.26"
    tag=next(x for x in f.get_local_json("/api/tags")["models"] if x["name"]==p.MODEL)
    assert tag["digest"].removeprefix("sha256:")==p.DIGEST
    report={"scope":"synthetic-only actual file loop, not real dev reward","revision":"33b2ec3489588a07ab59b25dadb373e3b9523749",
        "workflow_sha":os.environ["GITHUB_SHA"],"model_digest":p.DIGEST,"ollama_version":version,"runner":os.environ.get("ImageVersion"),
        "seed":42,"temperature":0.2,"fixtures":[]}
    def save():out.write_text(json.dumps(report,indent=2)+"\n")
    save()
    root=pathlib.Path(os.environ["RUNNER_TEMP"])/"ple-render-fixture"
    # The short fixture must begin with the exact calibrated #78 input.
    for long in (False,True):
        await asyncio.to_thread(warm)
        before=health()["agent_requests"]
        row=await fixture(root,long)
        h=health()
        row["proxy_agent_requests"]=h["agent_requests"]-before
        report["first_seeded_request_sha256"]=h.get("first_request_sha256")
        report["same_as_seed42_probe"]=report["first_seeded_request_sha256"]==EXPECTED_REQUEST
        report["fixtures"].append(row);save()
        if not report["same_as_seed42_probe"] or not row["passed"]:break
        # Only the fixture-permitted synthetic files can exist here.
        for file in root.iterdir():
            assert file.name in {"result.txt","plan.md","manifest.json"} and file.is_file() and not file.is_symlink()
            file.unlink()
    return 0 if report.get("same_as_seed42_probe") and len(report["fixtures"])==2 and all(x["passed"] for x in report["fixtures"]) else 1
if __name__=="__main__":raise SystemExit(asyncio.run(main()))
