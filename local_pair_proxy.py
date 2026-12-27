"""Development-only, loopback Ollama router. No cloud endpoint or cloud key."""
import asyncio
import json
import os
from aiohttp import ClientSession, ClientTimeout, web

AGENTS = {"qwen3-vl:8b-instruct", "llama3.1:8b"}
JUDGE = "qwen3-vl:8b-instruct"
ALIAS = os.environ.get("SERVED_AS", "test-alias")
AGENT = os.environ.get("LOCAL_AGENT_MODEL", "qwen3-vl:8b-instruct")
KEY = os.environ.get("MODEL_PROXY_KEY", "")
if AGENT not in AGENTS or not KEY:
    raise ValueError("Explicit authorized local model and proxy key required")
UPSTREAM = "http://127.0.0.1:11434/v1/chat/completions"
stats = dict(agent_requests=0, agent_ok=0, agent_errors=0,
             judge_requests=0, judge_ok=0, judge_errors=0, rejected=0)

def prepare(body, model):
    # Keep messages/tool definitions/response schema intact. Remove only explicit
    # incompatible provider controls; do not repair, invent, or score responses.
    body["model"] = model
    for k in ("reasoning_effort", "thinking"):
        body.pop(k, None)
    for item in (body.get("messages") or []) + (body.get("tools") or []):
        if isinstance(item, dict):
            item.pop("cache_control", None)
            for part in item.get("content", []) if isinstance(item.get("content"), list) else []:
                if isinstance(part, dict): part.pop("cache_control",None)
    return body

async def chat(req):
    if req.headers.get("Authorization") != "Bearer " + KEY:
        stats["rejected"] += 1
        return web.json_response({"error":{"message":"bad proxy key"}},status=401)
    try:
        body=await req.json()
    except (ValueError, TypeError):
        return web.json_response({"error":{"message":"invalid JSON"}},status=400)
    if not isinstance(body,dict) or body.get("model") not in {ALIAS,ALIAS+"-judge"}:
        stats["rejected"] += 1
        return web.json_response({"error":{"message":"unrecognized model alias"}},status=400)
    role="judge" if body["model"].endswith("-judge") else "agent"
    model=JUDGE if role=="judge" else AGENT
    stats[role+"_requests"] += 1
    try:
        resp=await req.app["session"].post(UPSTREAM,json=prepare(body,model),
                    headers={"Content-Type":"application/json"})
    except (OSError, asyncio.TimeoutError):
        stats[role+"_errors"] += 1
        return web.json_response({"error":{"message":"local model unavailable"}},status=503)
    try:
        if resp.status != 200:
            stats[role+"_errors"] += 1
            # Do not log or include model-supplied error text in public evidence.
            return web.json_response({"error":{"message":"local model rejected request"}},status=resp.status)
        stats[role+"_ok"] += 1
        out=web.StreamResponse(status=200,headers={"Content-Type":resp.headers.get("Content-Type","application/json")})
        await out.prepare(req)
        async for chunk in resp.content.iter_any(): await out.write(chunk)
        await out.write_eof()
        return out
    finally:
        resp.release()

async def health(_):
    return web.json_response({"healthy":True,"cloud_disabled":True,"agent_model":AGENT,"judge_model":JUDGE,**stats})
async def models(_):
    return web.json_response({"object":"list","data":[{"id":ALIAS,"object":"model"},{"id":ALIAS+"-judge","object":"model"}]})
async def startup(app):
    app["session"]=ClientSession(timeout=ClientTimeout(total=1800,sock_read=600))
async def cleanup(app):
    await app["session"].close()
app=web.Application(client_max_size=128*1024**2)
app.router.add_post("/v1/chat/completions",chat)
app.router.add_get("/v1/models",models)
app.router.add_get("/health/liveliness",health)
app.on_startup.append(startup)
app.on_cleanup.append(cleanup)
if __name__=="__main__":
    web.run_app(app,host="0.0.0.0",port=4000,access_log=None,print=None)
