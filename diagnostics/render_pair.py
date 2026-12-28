"""Inspect actual synthetic initial SDK wire requests and Ollama rendering, no generation."""
import asyncio, hashlib, json, os, pathlib, time, urllib.request
import httpx2
import openai
import live_delivery_preflight as f
from local_pair_proxy import prepare

MODEL="llama3.1:8b"
DIGEST="46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e"
MARKER="synthetic_schema_marker_q4trm7z9"
def hash_bytes(b):
    return hashlib.sha256(b).hexdigest()
def serialize(body):
    # Match aiohttp ClientSession's default json_serialize=json.dumps.
    # No sorted keys: preserve field insertion order and all list order.
    return json.dumps(body).encode("utf-8")
def render(body):
    # The pinned endpoint renders, then returns before token generation.
    assert body["stream"] is False and body["_debug_render_only"] is True
    req=urllib.request.Request("http://127.0.0.1:11434/v1/chat/completions",data=serialize(body),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=120) as response:
        data=response.read(1024*1024+1)
    assert len(data)<=1024*1024
    obj=json.loads(data)
    info=obj["_debug_info"]
    template=info["rendered_template"]
    assert isinstance(template,str) and template
    usage=obj.get("usage",{})
    assert usage.get("completion_tokens",0)==0
    return {"render_sha256":hash_bytes(template.encode()),"render_chars":len(template),
            "inert_schema_marker":MARKER in template,"completion_tokens":0}
async def capture():
    root=pathlib.Path(os.environ["RUNNER_TEMP"])/"ple-render-fixture"
    assert root.is_dir() and not list(root.iterdir())
    s=f.FixtureSession(root)
    s.deadline=time.monotonic()+720.5
    f.harness.PLAN_PATH=str(root/"plan.md")
    f.harness.MANIFEST_PATH=str(root/"manifest.json")
    f.harness.MANIFEST_PROMPT=f.harness.MANIFEST_PROMPT.replace("/tmp/ple_deliverables.json",f.harness.MANIFEST_PATH)
    received=[]
    async def intercept(req):
        assert req.method=="POST" and str(req.url)=="http://127.0.0.1:4000/v1/chat/completions"
        received.append(req.content)
        payload={"id":"synthetic-capture","object":"chat.completion.chunk","created":0,"model":f.serve.MODEL,"choices":[{"index":0,"delta":{},"finish_reason":"stop"}]}
        return httpx2.Response(200,headers={"content-type":"text/event-stream"},
            content=("data: "+json.dumps(payload)+"\n\ndata: [DONE]\n\n").encode())
    async with openai.AsyncOpenAI(base_url="http://127.0.0.1:4000/v1",
        api_key="synthetic-local-only",max_retries=0,
        http_client=openai.DefaultAsyncHttpx2Client(transport=httpx2.MockTransport(intercept))) as sdk:
        f.serve.client=sdk
        a=f.ObservedAgent(s)
        await a.start_conversation()
        r=await a.stream(a.messages,"auto",60)
        assert r.finish=="stop" and not r.calls and len(received)==1
    return received[0]
async def main():
    raw=await capture()
    actual=prepare(json.loads(raw),MODEL)
    assert actual.get("model")==MODEL and actual.get("tools")
    assert actual.get("stream") is True and len(actual["messages"])==2
    captured={"scope":"inert actual SDK HTTP request; no model generation",
        "revision":os.environ["REVISION_SHA"],"workflow_sha":os.environ["GITHUB_SHA"],
        "wire_sha256":hash_bytes(raw),"post_proxy_sha256":hash_bytes(serialize(actual)),
        "request_bytes":len(serialize(actual)),"tools":len(actual["tools"]),
        "intercepted_posts":1,"stop":True,"assembled_calls":0,
        "sampling":{"seed":actual.get("seed"),"temperature":actual.get("temperature"),"max_tokens":actual.get("max_tokens"),"max_completion_tokens":actual.get("max_completion_tokens")}}
    if os.environ.get("CAPTURE_ONLY")=="1":
        pathlib.Path(os.environ["REPORT_PATH"]).write_text(json.dumps(captured,indent=2)+"\n")
        return
    previous=json.loads(pathlib.Path(os.environ["CAPTURE_REPORT"]).read_text())
    assert captured==previous,"capture differs across phases"
    version=f.get_local_json("/api/version")["version"]
    assert version=="0.40.26"
    tag=next(x for x in f.get_local_json("/api/tags")["models"] if x["name"]==MODEL)
    assert tag["digest"].removeprefix("sha256:")==DIGEST
    base=dict(actual,stream=False,_debug_render_only=True)
    base.pop("stream_options",None)
    # Bare request exactly corresponding to the initial content and schema.
    ordinary=render(base)
    # Marker only in a harmless extra tool schema description; never dispatched.
    positive=json.loads(json.dumps(base))
    positive["tools"][0]["function"]["description"]+=" "+MARKER
    marked=render(positive)
    negative=dict(positive);negative.pop("tools");negative.pop("tool_choice",None)
    absent=render(negative)
    assert marked["inert_schema_marker"] and not absent["inert_schema_marker"]
    assert not ordinary["inert_schema_marker"]
    out={"scope":"inert synthetic request and render-only comparison; no model tokens or reward",
         "revision":os.environ["REVISION_SHA"],"workflow_sha":os.environ["GITHUB_SHA"],
         "runner_image":os.environ.get("ImageVersion"),"model_digest":DIGEST,"ollama_version":version,
         "wire_sha256":hash_bytes(raw),"post_proxy_sha256":hash_bytes(serialize(actual)),
         "request_bytes":len(serialize(actual)),"tools":len(actual["tools"]),
         "sampling":{"seed":actual.get("seed"),"temperature":actual.get("temperature"),"max_tokens":actual.get("max_tokens"),"max_completion_tokens":actual.get("max_completion_tokens")},
         "base":ordinary,"marked_tool":marked,"omitted_tools":absent}
    pathlib.Path(os.environ["REPORT_PATH"]).write_text(json.dumps(out,indent=2)+"\n")
if __name__=="__main__":asyncio.run(main())
