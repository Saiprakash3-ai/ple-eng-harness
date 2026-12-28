"""One matched benign live fixture per revision, same runner and model reset.
Only synthetic prompts/files; only fixed-category evidence is emitted.
"""
import asyncio, hashlib, json, os, pathlib, time, urllib.request
import live_delivery_preflight as f
MODEL="llama3.1:8b"
DIGEST="46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e"
def native(path,body):
    req=urllib.request.Request("http://127.0.0.1:11434"+path,data=json.dumps(body).encode(),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=180) as response:
        return json.load(response)
class SameInputAgent(f.ObservedAgent):
    async def start_conversation(self):
        left=await super().start_conversation()
        raw=json.dumps({"messages":self.messages,"tools":self.tools},sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
        self.input_hash=hashlib.sha256(raw).hexdigest()
        self.input_chars=sum(len(m["content"]) for m in self.messages)
        return left
async def main():
    assert f.get_local_json("/api/version")["version"]=="0.40.26"
    tag=next(x for x in f.get_local_json("/api/tags")["models"] if x["name"]==MODEL)
    assert tag["digest"].removeprefix("sha256:")==DIGEST
    # No prompt or generation during load/unload. Same warm starting condition.
    native("/api/generate",{"model":MODEL,"keep_alive":0})
    assert not any(x.get("name")==MODEL for x in f.get_local_json("/api/ps")["models"])
    native("/api/generate",{"model":MODEL,"keep_alive":-1})
    assert any(x.get("name")==MODEL for x in f.get_local_json("/api/ps")["models"])
    root=pathlib.Path(os.environ["RUNNER_TEMP"])/"ple-matched-fixture"
    assert root.is_dir() and not list(root.iterdir()),"fixture must start empty"
    s=f.FixtureSession(root)
    s.deadline=time.monotonic()+720.5
    f.harness.PLAN_PATH=str(root/"plan.md")
    f.harness.MANIFEST_PATH=str(root/"manifest.json")
    f.harness.MANIFEST_PROMPT=f.harness.MANIFEST_PROMPT.replace("/tmp/ple_deliverables.json",f.harness.MANIFEST_PATH)
    a=SameInputAgent(s)
    started=time.monotonic()
    try:
        await asyncio.wait_for(a.run(),timeout=720)
        s.count["agent_returned"]+=1
    except Exception:
        s.count["agent_exception"]+=1
    exact=s.output.is_file() and s.output.read_bytes()==f.EXPECTED.encode()
    path=a.delivery.paths==(str(s.output),)
    row={"scope":"synthetic-only matched live fixture; not a competition score","revision":os.environ["REVISION_SHA"],"workflow_sha":os.environ["GITHUB_SHA"],"runner_image":os.environ.get("ImageVersion"),"model_digest":DIGEST,"ollama_version":"0.40.26","initial_input_sha256":getattr(a,"input_hash",None),"initial_message_chars":getattr(a,"input_chars",None),"exact_content":exact,"exact_path":path,"readback":s.count["output_reads"]>0,"gate_verified":a.delivery_verified,"passed":bool(exact and path and s.count["output_reads"] and a.delivery_verified),"elapsed_s":round(time.monotonic()-started,2),"counts":dict(s.count)}
    pathlib.Path(os.environ["REPORT_PATH"]).write_text(json.dumps(row,indent=2)+"\n")
    print(json.dumps(row,indent=2))
if __name__=="__main__":asyncio.run(main())
