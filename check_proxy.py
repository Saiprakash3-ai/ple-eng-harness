"""Synthetic integration checks. Does not contact provider/model or use credentials."""
import asyncio
from datetime import timedelta
import json
import os
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
from pathlib import Path
os.environ.update(GEMINI_API_KEY="dummy-primary", GEMINI_API_KEY_2="dummy-unused",
                  SERVED_AS="declared", AISTUDIO_MODEL="agent-test", JUDGE_AISTUDIO_MODEL="judge-test",
                  RPM="1000000", MODEL_PROXY_KEY="dummy-proxy")
import pace_proxy as p

async def main():
    calls, checks, states = [], {}, {}
    async def upstream(request):
        body = await request.json()
        calls.append((body["model"], request.headers["Authorization"]))
        if states.get(body["model"]) == "daily":
            return web.json_response({"error":{"details":[{"quotaId":"GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]}},status=429)
        if states.get(body["model"]) == "minute":
            states[body["model"]] = "success"
            return web.json_response({"error":{"details":[{"quotaId":"GenerateRequestsPerMinute-FreeTier"}]}},status=429)
        return web.json_response({"choices":[{"message":{"content":"synthetic"}}],"model":body["model"]})
    a = web.Application()
    a.router.add_post("/completion",upstream)
    async with TestServer(a) as ups:
        p.UPSTREAM = str(ups.make_url("/completion"))
        p.retry_delay = lambda _: 0.001
        async with TestClient(TestServer(p.app)) as c:
            async def post(m,auth=True):
                return await c.post("/v1/chat/completions",json={"model":m,"messages":[{"role":"user","content":"synthetic"}]},headers={"Authorization":"Bearer dummy-proxy"} if auth else {})
            r = await post("declared",False)
            checks["auth_rejection_no_upstream"] = r.status==401 and not calls
            r = await post("other")
            checks["mismatched_model_rejected"] = r.status==400 and not calls
            states["agent-test"]="daily"
            r = await post("declared"); first = await r.json()
            checks["first_daily_429"] = r.status==429 and first["error"]["code"]=="daily_quota_exhausted" and len(calls)==1 and int(r.headers["Retry-After"])>0
            for _ in range(20):
                r=await post("declared")
                assert r.status==429
            checks["20_retries_no_upstream"] = len(calls)==1 and p.stats["daily_cached"]==20
            r=await post("declared-judge")
            checks["judge_mapping_independent"] = r.status==200 and (await r.json())["model"]=="judge-test"
            checks["only_authorized_primary_key"] = all(a=="Bearer dummy-primary" for _,a in calls)
            states["agent-test"]="minute"
            old_day = p.quota_day()
            p.quota_day = lambda: old_day+timedelta(days=1)
            r=await post("declared")
            checks["next_day_and_minute_retry"] = r.status==200 and p.stats["rate_limited"]==1 and len(calls)==4
            r=await c.get("/health/liveliness"); h=await r.json()
            checks["health_actual_model_and_counters"] = h["agent_model"]=="agent-test" and h["judge_model"]=="judge-test" and h["requests"]==4 and h["ok"]==2 and h["daily"]==1
    report={"scope":"synthetic local HTTP test; no actual engineering rewards", "checks":checks,"passed":sum(checks.values()),"total":len(checks),"upstream_calls":len(calls)}
    Path("proxy-checks.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2)); assert all(checks.values())
asyncio.run(main())
