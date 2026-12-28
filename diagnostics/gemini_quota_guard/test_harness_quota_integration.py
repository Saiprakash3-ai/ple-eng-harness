"""Actual V29 harness + SDK + loopback proxy; only mocked provider responses."""
import asyncio,json,os,unittest
from aiohttp.test_utils import TestClient,TestServer
import openai
os.environ.update(MODEL_NAME="gemini-3.8-flash",MODEL_API_KEY="test-proxy",
                  MODEL_BASE_URL="http://127.0.0.1:9/v1",DELIVERY_GATE="1",
                  RETRY_WAITS="10,30,60,120,240,300",MAX_OUTPUT_TOKENS="2048")
import serve,delivery_gate
from pace_proxy import app_for
from test_gemini_guard import config,err,Response

class Session:
    workdir="/tmp/neutral-fixture";mcp_servers=[];limits={};instruction="Neutral synthetic test only."
    final_message=""
    def time_left(self):return 1000.
    async def log(self,text):pass
    async def usage(self,*args):pass

class AsyncioWrapper:
    def __init__(self):self.sleeps=[]
    def __getattr__(self,name):return getattr(asyncio,name)
    async def sleep(self,s):
        self.sleeps.append(s)
        raise AssertionError("harness attempted redundant retry sleep")

def success():
    v={"id":"neutral-fixture","object":"chat.completion.chunk","created":0,
       "model":"gemini-3.8-flash","choices":[{"index":0,"delta":{"content":"synthetic success"},"finish_reason":"stop"}]}
    r=Response(200,("data: "+json.dumps(v)+"\n\ndata: [DONE]\n\n").encode())
    r.headers={"Content-Type":"text/event-stream"}
    return r

class Integration(unittest.IsolatedAsyncioTestCase):
    async def exercise(self,responses,expected_calls,expected_block,expected_success=False):
        calls=[];now=[0.];proxy_sleeps=[]
        async def post(body):
            calls.append(body["model"])
            assert body["model"]=="gemini-3.8-flash"
            assert responses,"unexpected upstream retry"
            return responses.pop(0)
        async def sleep(s):proxy_sleeps.append(s);now[0]+=s
        wrapper=AsyncioWrapper()
        old_asyncio,old_client=serve.asyncio,serve.client
        async with TestClient(TestServer(app_for(config(max_attempts=2),post,sleep=sleep,clock=lambda:now[0]))) as c:
            base=str(c.make_url("/v1"))
            async with openai.AsyncOpenAI(base_url=base,api_key="test-proxy",max_retries=0,timeout=5) as sdk:
                serve.asyncio=wrapper;serve.client=sdk
                try:
                    a=serve.Agent(Session())
                    if expected_success:
                        a.messages=[{"role":"user","content":"neutral synthetic test"}]
                        r=await asyncio.wait_for(a.complete(reserve=2),timeout=8)
                        self.assertEqual(r.text,"synthetic success");self.assertEqual(r.finish,"stop")
                    else:
                        # Actual Agent.run handles the terminal API status and produces an incomplete message.
                        answer=await asyncio.wait_for(a.run(),timeout=8)
                        self.assertEqual(answer,delivery_gate.incomplete_summary())
                        self.assertFalse(a.delivery_verified)
                        # A later judge call is refused locally; it never invokes a paid/model request.
                        with self.assertRaises(openai.APIStatusError) as e:
                            await sdk.chat.completions.create(model="gemini-3.8-flash-judge",messages=[{"role":"user","content":"neutral"}])
                        self.assertEqual(e.exception.status_code,403)
                        body=e.exception.body
                        if isinstance(body,dict) and "error" in body:body=body["error"]
                        self.assertEqual(body["code"],"local_guard_"+expected_block)
                    h=await c.get("/health/liveliness");health=await h.json()
                    self.assertEqual(health["quota_blocked"],expected_block)
                    self.assertEqual(health["upstream_requests"],expected_calls)
                    self.assertEqual(wrapper.sleeps,[])
                    self.assertEqual(len(calls),expected_calls)
                    self.assertEqual(len(responses),0)
                finally:
                    serve.asyncio=old_asyncio;serve.client=old_client
        return len(proxy_sleeps)
    async def test_daily_stops_full_harness(self):
        self.assertEqual(await self.exercise([Response(429,err("GenerateRequestsPerDayPerProjectPerModel-FreeTier"))],1,"daily_quota"),0)
    async def test_unknown_quota_stops_full_harness(self):
        self.assertEqual(await self.exercise([Response(429,b"neutral unknown")],1,"quota_unknown"),0)
    async def test_null_error_fields_stop_full_harness(self):
        for obj in ({"error":{"details":None}},{"error":{"details":[{"violations":None}]}}):
            self.assertEqual(await self.exercise([Response(429,json.dumps(obj).encode())],1,"quota_unknown"),0)
    async def test_minute_quota_retry_once_then_success(self):
        await self.exercise([Response(429,err("GenerateRequestsPerMinute")),success()],2,None,True)
    async def test_minute_quota_exhausted_no_harness_retry(self):
        await self.exercise([Response(429,err("GenerateRequestsPerMinute")),Response(429,err("GenerateRequestsPerMinute"))],2,"retry_budget_exhausted")
if __name__=="__main__":unittest.main(verbosity=2)
