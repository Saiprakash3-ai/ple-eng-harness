import asyncio, os
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
os.environ.update(SERVED_AS="alias",LOCAL_AGENT_MODEL="llama3.1:8b",MODEL_PROXY_KEY="synthetic")
import local_pair_proxy as p
async def main():
    calls=[]
    async def local(r):
        b=await r.json(); calls.append((b,r.headers.get("Authorization")))
        if b.get("messages",[{}])[0].get("content")=="synthetic failure":
            return web.json_response({"error":{"message":"context length exceeded, private text"}},status=400)
        if b.get("stream"): return web.Response(text="data: [DONE]\n\n",content_type="text/event-stream")
        return web.json_response({"model":b["model"],"choices":[{"message":{"content":"synthetic"}}]})
    a=web.Application();a.router.add_post("/v1/chat/completions",local)
    async with TestServer(a) as server:
        p.UPSTREAM=str(server.make_url("/v1/chat/completions")) # test server only
        async with TestClient(TestServer(p.app)) as c:
            async def post(model,auth=True,**kwargs):
                return await c.post("/v1/chat/completions",json={"model":model,"messages":[{"role":"user","content":"synthetic"}],**kwargs},
                    headers={"Authorization":"Bearer synthetic"} if auth else {})
            assert (await post("alias",False)).status==401 and not calls
            assert (await post("unknown")).status==400 and not calls
            r=await post("alias",stream=True); assert (await r.text())=="data: [DONE]\n\n" and calls[-1][0]["model"]=="llama3.1:8b"
            schema={"type":"json_schema","json_schema":{"name":"fixture","schema":{"type":"object"}}}
            r=await post("alias-judge",response_format=schema); assert (await r.json())["model"]=="qwen3-vl:8b-instruct"
            assert calls[-1][0]["response_format"]==schema
            assert all(x[1] is None for x in calls)
            h=await (await c.get("/health/liveliness")).json()
            assert h["cloud_disabled"] and h["agent_ok"]==h["judge_ok"]==1 and h["rejected"]==2
            r=await post("alias-judge",messages=[{"role":"user","content":"synthetic failure"}])
            assert r.status==400 and "private text" not in await r.text()
            h=await (await c.get("/health/liveliness")).json()
            assert h["judge_http_400"]==1 and h["judge_reason_context_limit"]==1 and h["judge_errors"]==1
            assert "private text" not in str(h) and h["judge_request_bytes_lt16k"]==2
            print("Local paired proxy diagnostic assertions passed")
asyncio.run(main())
