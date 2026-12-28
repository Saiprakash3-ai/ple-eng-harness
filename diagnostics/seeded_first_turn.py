"""Synthetic-only first-turn request: fixed sampling, raw+real SDK classification, no dispatch."""
import asyncio, hashlib, json, os, pathlib, time, urllib.request
import httpx2, openai
import render_pair as p
import live_delivery_preflight as f
from matched_live import native
EXPECTED_POST="73d45ef7d24771c535426fb57cb3845f02578174967c5c3d2b92991168f92595"
EXPECTED_WIRE="b77cb0d359978c63c530a1f234f0cb3932e6106caf35fa553bd68cacc6fa7cb9"
TEMP=0.2
def warm():
    native("/api/generate",{"model":p.MODEL,"keep_alive":0})
    assert not any(x.get("name")==p.MODEL for x in f.get_local_json("/api/ps")["models"])
    native("/api/generate",{"model":p.MODEL,"keep_alive":-1})
    assert any(x.get("name")==p.MODEL for x in f.get_local_json("/api/ps")["models"])
def upstream(body):
    req=urllib.request.Request("http://127.0.0.1:11434/v1/chat/completions",data=p.serialize(body),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=180) as r:
        assert r.headers.get_content_type()=="text/event-stream"
        content=r.read(2*1024*1024+1)
    assert len(content)<=2*1024*1024
    return content
def classify(raw):
    parts={};fragments=0;text_parts=[];finish=None;done=False
    for line in raw.splitlines():
        if not line.startswith(b"data:"):continue
        val=line[5:].strip()
        if val==b"[DONE]":
            done=True;continue
        obj=json.loads(val)
        assert not obj.get("error")
        for c in obj.get("choices") or []:
            d=c.get("delta") or {}
            if d.get("content"):text_parts.append(d["content"])
            finish=c.get("finish_reason") or finish
            for t in d.get("tool_calls") or []:
                fragments+=1
                q=parts.setdefault(t.get("index",0),{"name":"","arguments":""})
                fn=t.get("function") or {}
                q["name"]=q["name"] or fn.get("name","")
                q["arguments"]+=fn.get("arguments") or ""
    valid=0;exact=0;semantic=[]
    for i,c in sorted(parts.items()):
        try:a=json.loads(c["arguments"])
        except (ValueError,TypeError):a=None
        if isinstance(a,dict):
            valid+=1
            exact+=int(c["name"]=="declare_delivery" and a.get("mode")=="files" and a.get("paths")==["result.txt"])
        semantic.append({"name":c["name"],"args":a if isinstance(a,dict) else c["arguments"]})
    # Fingerprint content+function+arguments, not timestamps or opaque call IDs.
    digest=hashlib.sha256(json.dumps({"text":"".join(text_parts),"calls":semantic,"finish":finish},sort_keys=True,ensure_ascii=True).encode()).hexdigest()
    return {"raw_tool_fragments":fragments,"raw_assembled_calls":len(parts),"raw_valid_objects":valid,"raw_exact_declaration":exact,"text_present":bool(text_parts),"finish":finish if finish in f.FINISH else "other","done":done,"semantic_sha256":digest}
async def sdk_replay(raw, expected):
    s=f.FixtureSession(pathlib.Path(os.environ["RUNNER_TEMP"])/"ple-render-fixture")
    s.deadline=time.monotonic()+720.5
    requests=[]
    async def intercept(req):
        assert req.method=="POST" and str(req.url)=="http://127.0.0.1:4000/v1/chat/completions"
        requests.append(p.hash_bytes(req.content))
        return httpx2.Response(200,headers={"content-type":"text/event-stream"},content=raw)
    async with openai.AsyncOpenAI(base_url="http://127.0.0.1:4000/v1",api_key="synthetic-local-only",max_retries=0,
        http_client=openai.DefaultAsyncHttpx2Client(transport=httpx2.MockTransport(intercept))) as sdk:
        f.serve.client=sdk
        a=f.ObservedAgent(s);await a.start_conversation()
        reply=await a.stream(a.messages,"auto",60)
        assert requests==[expected]
        valid=exact=0
        for c in reply.calls.values():
            args=f.serve.parse_arguments(c)
            if isinstance(args,dict):
                valid+=1
                exact+=int(c["name"]=="declare_delivery" and args.get("mode")=="files" and args.get("paths")==["result.txt"])
    return {"sdk_assembled_calls":len(reply.calls),"sdk_valid_objects":valid,"sdk_exact_declaration":exact,"sdk_text_present":bool(reply.text),"sdk_finish":reply.finish if reply.finish in f.FINISH else "other","dispatched_calls":0}
async def main():
    path=pathlib.Path("seeded-first-turn-report.json")
    report={"scope":"synthetic initial turn only; exact raw SSE replayed to SDK; no dispatch or competition score","workflow_sha":os.environ["GITHUB_SHA"],"revision":"33b2ec3489588a07ab59b25dadb373e3b9523749","model_digest":p.DIGEST,"ollama_version":f.get_local_json("/api/version")["version"],"runner":os.environ.get("ImageVersion"),"trials":[]}
    def save():path.write_text(json.dumps(report,indent=2)+"\n")
    assert report["ollama_version"]=="0.40.26"
    tag=next(x for x in f.get_local_json("/api/tags")["models"] if x["name"]==p.MODEL)
    assert tag["digest"].removeprefix("sha256:")==p.DIGEST
    raw=await p.capture()
    original=p.prepare(json.loads(raw),p.MODEL)
    report.update(wire_sha256=p.hash_bytes(raw),post_proxy_sha256=p.hash_bytes(p.serialize(original)))
    report["same_as_render_run_77"]=report["wire_sha256"]==EXPECTED_WIRE and report["post_proxy_sha256"]==EXPECTED_POST
    save()
    if not report["same_as_render_run_77"]:return 1
    for seed in (42,42,43):
        if seed==43 and (len(report["trials"])!=2 or report["trials"][0].get("semantic_sha256")!=report["trials"][1].get("semantic_sha256")):break
        row={"seed":seed,"temperature":TEMP}
        t=time.monotonic()
        try:
            await asyncio.to_thread(warm)
            body=dict(original,seed=seed,temperature=TEMP)
            row["sampled_request_sha256"]=p.hash_bytes(p.serialize(body))
            response=await asyncio.to_thread(upstream,body)
            row.update(classify(response))
            row.update(await sdk_replay(response,report["wire_sha256"]))
        except Exception as exc:
            row["error"]=type(exc).__name__
        row["elapsed_s"]=round(time.monotonic()-t,2)
        report["trials"].append(row)
        save()
        if "error" in row:break
    return 0 if len(report["trials"])>=2 and all("error" not in x and x.get("done") for x in report["trials"]) else 1
if __name__=="__main__":raise SystemExit(asyncio.run(main()))
