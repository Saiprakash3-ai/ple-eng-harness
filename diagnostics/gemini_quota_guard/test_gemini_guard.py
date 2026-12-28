import asyncio,json,os,unittest
from unittest.mock import patch
from aiohttp.test_utils import TestClient,TestServer
from pace_proxy import Config,Proxy,app_for,quota_category
from result_gate import classify

def err(quota,delay="0s"):
    return json.dumps({"error":{"message":"synthetic","details":[{"violations":[{"quotaId":quota}]},{"retryDelay":delay}]}}).encode()
class Content:
    def __init__(self,data):self.data=data
    async def read(self,limit):return self.data[:limit]
    async def iter_any(self):yield self.data
class Response:
    def __init__(self,status,data):
        self.status=status;self.content=Content(data);self.headers={"Content-Type":"application/json"};self.released=False
    def release(self):self.released=True
class Request:
    def __init__(self,model,auth=True):
        self.headers={"Authorization":"Bearer test-proxy" if auth else "wrong"}
        self.body={"model":model,"messages":[{"role":"user","content":"neutral synthetic"}]}
    async def json(self):return dict(self.body)
def config(**kw):
    return Config("gemini-3.8-flash","gemini-3.5-flash-lite","gemini-3.8-flash","inert","test-proxy",**kw)

class Tests(unittest.IsolatedAsyncioTestCase):
    async def test_daily_block_all_roles(self):
        calls=[];responses=[]
        async def post(body):
            calls.append(body["model"]);r=Response(429,err("GenerateRequestsPerDayPerProjectPerModel-FreeTier"));responses.append(r);return r
        p=Proxy(config(),post)
        for model in ("gemini-3.8-flash","gemini-3.8-flash","gemini-3.8-flash-judge"):
            r=await p.handle(Request(model));self.assertEqual(r.status,403)
        self.assertEqual(calls,["gemini-3.8-flash"])
        self.assertEqual(p.stats["cached_quota_refusal"],2)
        self.assertTrue(responses[0].released)
    async def test_unknown_quota_fails_closed(self):
        count=0
        async def post(body):
            nonlocal count;count+=1;return Response(429,b"opaque synthetic")
        p=Proxy(config(),post)
        for _ in range(2):self.assertEqual((await p.handle(Request("gemini-3.8-flash"))).status,403)
        self.assertEqual(count,1)
        self.assertEqual(p.blocked,"quota_unknown")
    async def test_malformed_error_shapes_fail_closed(self):
        shapes=[{"error":{"details":None}},{"error":{"details":[{"violations":None}]}},
                {"error":{"details":1}},{"error":{"details":[{"violations":1}]}},
                {"error":None},None,[],{"error":{"details":[None,{"violations":[None]}]}}]
        for obj in shapes:
            calls=[]
            async def post(body):
                calls.append(1);return Response(429,json.dumps(obj).encode())
            p=Proxy(config(),post)
            for _ in range(2):self.assertEqual((await p.handle(Request("gemini-3.8-flash"))).status,403)
            self.assertEqual(len(calls),1)
            self.assertEqual(p.blocked,"quota_unknown")
    async def test_model_and_auth_refusal(self):
        async def post(body):self.fail("unexpected API call")
        p=Proxy(config(),post)
        self.assertEqual((await p.handle(Request("claude-opus-5-5"))).status,400)
        self.assertEqual((await p.handle(Request("gemini-3.8-flash",False))).status,401)
        self.assertRaises(ValueError,Config,"gemini-3.8-flash","gemini-3.5-flash-lite","claude-opus-5-5","inert","test-proxy")
    async def test_minute_retry_bounded(self):
        calls=[];now=[0.]
        async def post(body):calls.append(body["model"]);return Response(429,err("RequestsPerMinute"))
        async def sleep(s):now[0]+=s
        p=Proxy(config(max_attempts=2),post,sleep,lambda:now[0])
        self.assertEqual((await p.handle(Request("gemini-3.8-flash"))).status,403)
        self.assertEqual(len(calls),2);self.assertEqual(p.blocked,"retry_budget_exhausted")
        self.assertEqual((await p.handle(Request("gemini-3.8-flash-judge"))).status,403)
        self.assertEqual(len(calls),2)
    async def test_wait_budget_bounded(self):
        calls=[];now=[0.]
        async def post(body):calls.append(1);return Response(429,err("RequestsPerMinute","999s"))
        async def sleep(s):now[0]+=s
        p=Proxy(config(max_wait=15),post,sleep,lambda:now[0])
        self.assertEqual((await p.handle(Request("gemini-3.8-flash"))).status,403)
        self.assertEqual(len(calls),1);self.assertEqual(p.stats["budget_refused"],1)
    async def test_transient_bounded(self):
        calls=[];now=[0.]
        async def post(body):calls.append(1);return Response(503,b"synthetic")
        async def sleep(s):now[0]+=s
        p=Proxy(config(),post,sleep,lambda:now[0])
        self.assertEqual((await p.handle(Request("gemini-3.8-flash"))).status,403)
        self.assertEqual(len(calls),2)
    async def test_real_local_http_stream_and_judge_mapping(self):
        calls=[];response=Response(200,b'{"synthetic":"exact"}')
        async def post(body):calls.append(body["model"]);return response
        async with TestClient(TestServer(app_for(config(),post))) as c:
            r=await c.post("/v1/chat/completions",json={"model":"gemini-3.8-flash-judge"},headers={"Authorization":"Bearer test-proxy"})
            self.assertEqual(r.status,200);self.assertEqual(await r.read(),b'{"synthetic":"exact"}')
            h=await c.get("/health/liveliness");d=await h.json()
            self.assertEqual(d["upstream_success"],1)
            self.assertNotIn("inert",json.dumps(d))
        self.assertEqual(calls,["gemini-3.5-flash-lite"]);self.assertTrue(response.released)
    def test_unverified_environment_blocks_startup(self):
        with patch.dict(os.environ,{},clear=True):
            self.assertRaises(ValueError,Config.from_env)
    def test_result_gate(self):
        ci={"model":"gemini-3.8-flash","judge":"gemini-3.5-flash-lite","judge_used":True}
        summary={"model":"google-cloud/gemini-3.8-flash","judge_model":"gemini-3.5-flash-lite","tasks":[{"kind":"ok","reward":0.8}],"unmeasured":[]}
        kw=dict(free_verified=True,terms_cleared=True,artifact_accepted=True)
        self.assertTrue(classify(summary,ci,{},**kw)["accepted"])
        self.assertFalse(classify(summary,ci,{})["accepted"])
        self.assertIn("judge_identity_mismatch",classify({**summary,"judge_model":"gemini-3.8-flash"},ci,{},**kw)["reasons"])
        self.assertTrue(classify({**summary,"judge_model":None},{**ci,"judge_used":False,"judge":None},{},**kw)["accepted"])
        self.assertIn("model_identity_mismatch",classify({**summary,"model":"google-cloud/claude-opus-5-5"},ci,{},**kw)["reasons"])
        self.assertFalse(classify(summary,ci,{"quota_blocked":"daily_quota"},**kw)["accepted"])
        unmeasured={**summary,"tasks":[{"kind":"not started","reward":None}],"unmeasured":["synthetic"]}
        self.assertIsNone(classify(unmeasured,ci,{},**kw)["reward"])
        failed={**summary,"tasks":[{"kind":"harness","reward":0.0}]}
        self.assertEqual(classify(failed,ci,{},**kw)["reward"],0.0)
        self.assertFalse(classify(failed,ci,{},**kw)["accepted"])
if __name__=="__main__":unittest.main(verbosity=2)
