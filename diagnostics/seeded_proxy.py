"""Development-only, loopback Ollama router. No cloud endpoint or cloud key."""
import asyncio
import hashlib
import json
import os
from aiohttp import ClientError, ClientSession, ClientTimeout, web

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

# These keys are fixed categories only; no payloads, error text, or secrets are recorded.
def classify_error(raw):
    try:
        obj=json.loads(raw)
        msg=obj.get("error","")
        if isinstance(msg,dict): msg=msg.get("message","")
        if not isinstance(msg,str): return "other"
        msg=msg.lower()
    except (ValueError,TypeError,AttributeError):
        return "other"
    for category,terms in (
        ("context_limit",("context length","context window","context_length","too many tokens","exceeds context")),
        ("structured_output",("json schema","response_format","unsupported schema","grammar","invalid schema")),
        ("memory",("out of memory","not enough memory","requires more system memory","unable to allocate")),
        ("model_missing",("model not found","no such model","model is not available")),
        ("timeout",("timeout","timed out","deadline exceeded")),
    ):
        if any(term in msg for term in terms): return category
    return "other"

def increment(role, category):
    key=role+"_"+category
    stats[key]=stats.get(key,0)+1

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
    size=len(json.dumps(body,separators=(",",":"),ensure_ascii=False).encode())
    bin_name="lt16k" if size<16384 else "lt64k" if size<65536 else "lt256k" if size<262144 else "ge256k"
    increment(role,"request_bytes_"+bin_name)
    try:
        # Synthetic fixture only: set the explicit sampling controls established in #78.
        translated=prepare(body,model)
        translated["seed"]=42
        translated["temperature"]=0.2
        if role=="agent" and stats["agent_requests"]==1:
            stats["first_request_sha256"]=hashlib.sha256(json.dumps(translated).encode("utf-8")).hexdigest()
            if stats["first_request_sha256"]!="fd7f1009dc759cad0f746b554ecf5f88d61f9fcd5b263f6bb5afd8fb32f1f849":
                stats["agent_errors"]+=1
                return web.json_response({"error":{"message":"synthetic first request differs from calibrated input"}},status=422)
        resp=await req.app["session"].post(UPSTREAM,json=translated,
                    headers={"Content-Type":"application/json"})
    except (OSError, ClientError, asyncio.TimeoutError) as e:
        stats[role+"_errors"] += 1
        increment(role,"transport_timeout" if isinstance(e,asyncio.TimeoutError) else "transport_error")
        return web.json_response({"error":{"message":"local model unavailable"}},status=503)
    try:
        if resp.status != 200:
            stats[role+"_errors"] += 1
            increment(role,"http_"+str(resp.status))
            try:
                # Read only a bounded prefix to recognize known API failure categories.
                increment(role,"reason_"+classify_error(await resp.content.read(8192)))
            except (OSError,ClientError,asyncio.TimeoutError):
                increment(role,"reason_unreadable")
            # Do not log or include model-supplied error text in public evidence.
            return web.json_response({"error":{"message":"local model rejected request"}},status=resp.status)
        out=web.StreamResponse(status=200,headers={"Content-Type":resp.headers.get("Content-Type","application/json")})
        await out.prepare(req)
        try:
            async for chunk in resp.content.iter_any(): await out.write(chunk)
            await out.write_eof()
            stats[role+"_ok"] += 1
        except (OSError,ClientError,asyncio.TimeoutError):
            stats[role+"_errors"] += 1
            increment(role,"stream_failed")
            # Do not synthesize a successful completion or alter the stream.
            raise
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
    web.run_app(app,host="127.0.0.1",port=4000,access_log=None,print=None)

