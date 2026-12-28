"""Gemini-only diagnostic proxy. Fail closed on unknown project quota/terms.
No key rotation, unsafe aliases, raw logging, or automatic paid fallback.
"""
import asyncio,json,os,re,time
from collections import Counter
from dataclasses import dataclass
from aiohttp import ClientError,ClientSession,ClientTimeout,web

ALLOWED={"gemini-3.8-flash","gemini-3.5-flash-lite"}
UPSTREAM="https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"

@dataclass(frozen=True)
class Config:
    agent:str
    judge:str
    served:str
    key:str
    proxy_key:str
    rpm:float=5
    max_wait:float=90
    max_attempts:int=2
    def __post_init__(self):
        if self.agent not in ALLOWED or self.judge not in ALLOWED or self.served!=self.agent:
            raise ValueError("exact Gemini model identities required")
        if not self.key or not self.proxy_key or not 0<self.rpm<=60 or not 0<self.max_wait<=300 or not 1<=self.max_attempts<=3:
            raise ValueError("invalid proxy configuration")
    @classmethod
    def from_env(cls):
        # Flags must be set only after independent actual project/free-tier and organizer clearance checks.
        if os.getenv("GEMINI_FREE_ROUTE_VERIFIED")!="1" or os.getenv("GEMINI_DATA_TERMS_CLEARED")!="1":
            raise ValueError("free route and data-use clearance not verified")
        agent=os.environ["AISTUDIO_MODEL"]
        return cls(agent,os.environ["JUDGE_AISTUDIO_MODEL"],os.environ["SERVED_AS"],
                   os.environ["GEMINI_API_KEY"],os.environ["MODEL_PROXY_KEY"],float(os.getenv("RPM","5")))
    def target(self,asked):
        return self.agent if asked==self.served else self.judge if asked==self.served+"-judge" else None

def records(value):
    return value if isinstance(value,list) else []

def quota_category(status,raw):
    if status!=429:return "transient" if status in (500,502,503,504) else "upstream_rejected"
    try: obj=json.loads(raw)
    except (TypeError,ValueError):return "quota_unknown"
    error=obj.get("error",{}) if isinstance(obj,dict) else {}
    if not isinstance(error,dict):return "quota_unknown"
    identifiers=[]
    for detail in records(error.get("details")):
        if not isinstance(detail,dict):continue
        for v in records(detail.get("violations")):
            if isinstance(v,dict) and isinstance(v.get("quotaId"),str):identifiers.append(v["quotaId"].lower())
    message=error.get("message","")
    if not isinstance(message,str):message=""
    message=message.lower()
    if any("perday" in x or "daily" in x for x in identifiers) or re.search(r"\b(?:daily|per day|requests per day)\b",message):
        return "daily_quota"
    if any("perminute" in x for x in identifiers) or re.search(r"\bper minute\b",message):
        return "minute_quota"
    return "quota_unknown"

def retry_delay(raw):
    try:
        obj=json.loads(raw)
        error=obj.get("error") if isinstance(obj,dict) else None
        if not isinstance(error,dict):return 10.
        for detail in records(error.get("details")):
            if not isinstance(detail,dict):continue
            match=re.fullmatch(r"(\d+(?:\.\d+)?)s",str(detail.get("retryDelay","")))
            if match:return max(1.,float(match.group(1))+1.)
    except (ValueError,TypeError,AttributeError):pass
    return 10.

def refusal(category,status):
    return web.json_response({"error":{"message":category,"code":status}},status=status)

def terminal_refusal(category,upstream_status):
    # This is a local policy denial, not a misreported upstream HTTP status.
    # V29 retries 429 and 5xx; 403 exits its retry loop immediately.
    return web.json_response({"error":{"message":"local_guard:"+category,
        "type":"local_policy","code":"local_guard_"+category,
        "upstream_status":upstream_status,"retryable":False}},status=403)

class Proxy:
    def __init__(self,config,post,sleep=asyncio.sleep,clock=time.monotonic):
        self.config=config;self.post=post;self.sleep=sleep;self.clock=clock
        self.lock=asyncio.Lock()
        self.next_request=0.
        self.blocked=None # a terminal quota/retry decision blocks all roles in this process
        self.blocked_status=None
        self.stats=Counter()
    def stop(self,category,status):
        self.blocked=category
        self.blocked_status=status
        return terminal_refusal(category,status)
    async def handle(self,request):
        if request.headers.get("Authorization")!="Bearer "+self.config.proxy_key:
            self.stats["auth_refused"]+=1;return refusal("proxy_auth_refused",401)
        try:body=await request.json()
        except (TypeError,ValueError):return refusal("invalid_request",400)
        if not isinstance(body,dict):return refusal("invalid_request",400)
        target=self.config.target(body.get("model"))
        if target is None:
            self.stats["model_refused"]+=1;return refusal("exact_gemini_alias_required",400)
        body["model"]=target
        # Production Gemini clients, not a pretend Claude endpoint. Forward the actual request unchanged.
        async with self.lock:
            if self.blocked:
                self.stats["cached_quota_refusal"]+=1;return terminal_refusal(self.blocked,self.blocked_status)
            deadline=self.clock()+self.config.max_wait
            for attempt in range(self.config.max_attempts):
                wait=max(0.,self.next_request-self.clock())
                if self.clock()+wait>=deadline:
                    self.stats["budget_refused"]+=1;return self.stop("wait_budget_exhausted",None)
                if wait:await self.sleep(wait)
                self.next_request=self.clock()+60/self.config.rpm
                self.stats["upstream_requests"]+=1
                try:
                    remaining=deadline-self.clock()
                    if remaining<=0:return self.stop("wait_budget_exhausted",None)
                    resp=await asyncio.wait_for(self.post(body),remaining)
                except (OSError,ClientError,asyncio.TimeoutError):
                    self.stats["transport_error"]+=1;return self.stop("transport_error",None)
                try:
                    if resp.status==200:
                        out=web.StreamResponse(status=200,headers={"Content-Type":resp.headers.get("Content-Type","application/json")})
                        await out.prepare(request)
                        try:
                            async for chunk in resp.content.iter_any():await out.write(chunk)
                            await out.write_eof()
                            self.stats["upstream_success"]+=1
                        except (OSError,ClientError,asyncio.TimeoutError):
                            self.stats["stream_failed"]+=1;raise
                        return out
                    raw=await resp.content.read(64*1024)
                    category=quota_category(resp.status,raw)
                    self.stats[category]+=1
                    if category in ("daily_quota","quota_unknown"):
                        return self.stop(category,429)
                    if category not in ("minute_quota","transient"):
                        return refusal(category,resp.status)
                    if attempt+1>=self.config.max_attempts:
                        return self.stop("retry_budget_exhausted",resp.status)
                    delay=retry_delay(raw) if category=="minute_quota" else 10.
                    if self.clock()+delay>=deadline:
                        self.stats["budget_refused"]+=1;return self.stop("wait_budget_exhausted",resp.status)
                    await self.sleep(delay)
                finally:resp.release()
            raise AssertionError("unreachable")
    async def health(self,_):
        return web.json_response({"healthy":True,"agent":self.config.agent,"judge":self.config.judge,
                                  "quota_blocked":self.blocked,**dict(self.stats)})

def app_for(config,post,**kwargs):
    proxy=Proxy(config,post,**kwargs)
    app=web.Application(client_max_size=32*1024*1024)
    app.router.add_post("/v1/chat/completions",proxy.handle)
    app.router.add_get("/health/liveliness",proxy.health)
    return app

async def production_app():
    config=Config.from_env()
    session=ClientSession(timeout=ClientTimeout(total=1800,sock_read=600))
    async def post(body):
        return await session.post(UPSTREAM,json=body,headers={"Authorization":"Bearer "+config.key})
    app=app_for(config,post)
    async def cleanup(_):await session.close()
    app.on_cleanup.append(cleanup)
    return app

if __name__=="__main__":
    web.run_app(production_app(),host="0.0.0.0",port=int(os.getenv("PORT","4000")),access_log=None,print=None)
