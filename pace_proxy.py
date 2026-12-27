"""Local dev-run proxy: serves google-cloud/<id> names from the free AI Studio Gemini API, paced for its quota.

Local dev runs only (docs/models.md allows any proxy that serves the sponsored names); it is not part of the
submitted harness. It forwards OpenAI Chat Completions requests to AI Studio's OpenAI-compatible endpoint and:
- paces all requests (harness and judge) to RPM per minute, since free-tier quotas are per project;
- on a per-minute 429, waits the server's retryDelay and retries instead of failing the harness;
- on a per-day 429, opens a per-model circuit breaker until the next Pacific date;
- never rotates credentials to bypass a quota;
- serves `<model>-judge` (what eval/run.py asks a proxied judge for) with JUDGE_AISTUDIO_MODEL, else the same model.

Uses one authorized project key. A daily quota is a stop signal, not a transient error.

env: GEMINI_API_KEY, MODEL_PROXY_KEY, SERVED_AS, AISTUDIO_MODEL, RPM (default 5), PORT (default 4000)
"""
import asyncio
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import urlsplit

from aiohttp import ClientSession, ClientTimeout, web

UPSTREAM = os.environ.get("UPSTREAM_URL", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions")
API_KEY = os.environ["GEMINI_API_KEY"]
# Model-specific daily quotas reset at midnight Pacific. Never test a second key
# or repeatedly probe a spent quota during the same date.
PACIFIC = ZoneInfo("America/Los_Angeles")
_daily_blocked: dict[str, object] = {}


def quota_day():
  return datetime.now(PACIFIC).date()


def daily_blocked(model: str) -> bool:
  return _daily_blocked.get(model) == quota_day()


def daily_response(model: str):
  tomorrow = quota_day() + timedelta(days=1)
  reset = datetime.combine(tomorrow, datetime.min.time(), tzinfo=PACIFIC)
  retry_after = max(1, int(reset.timestamp() - time.time()))
  return web.json_response(
      {"error": {"message": f"Daily free-tier quota exhausted for {model}; defer until the next Pacific date.",
                 "type": "insufficient_quota", "code": "daily_quota_exhausted"}},
      status=429, headers={"Retry-After": str(retry_after)})


PROXY_KEY = os.environ.get("MODEL_PROXY_KEY", "")
SERVED_AS = os.environ["SERVED_AS"]
CLOUD_DISABLED = os.environ.get("DISABLE_CLOUD", "0") == "1"
BACKEND = os.environ.get("AGENT_BACKEND", "gemini")
if BACKEND not in ("gemini", "local-qwen"):
  raise ValueError("Invalid agent backend")
LOCAL_MODEL = os.environ.get("LOCAL_MODEL", "qwen3-vl:8b-instruct")
LOCAL_UPSTREAM = os.environ.get("LOCAL_UPSTREAM", "http://127.0.0.1:11434/v1/chat/completions")
local_parts = urlsplit(LOCAL_UPSTREAM)
if (local_parts.scheme != "http" or local_parts.hostname not in ("127.0.0.1", "localhost", "::1")
    or local_parts.username or local_parts.password or local_parts.query or local_parts.fragment):
  raise ValueError("Local agent upstream must be loopback HTTP")
TARGET = LOCAL_MODEL if BACKEND == "local-qwen" else os.environ.get("AISTUDIO_MODEL", SERVED_AS)
# a fixed judge model keeps scores comparable when the agent model changes between runs
JUDGE_TARGET = os.environ.get("JUDGE_AISTUDIO_MODEL") or os.environ.get("AISTUDIO_MODEL", SERVED_AS)
INTERVAL = 60.0 / float(os.environ.get("RPM", "5"))
# longest a request is held waiting for quota: below the harness's 900 s client timeout
MAX_WAIT = float(os.environ.get("MAX_WAIT_SEC", "120"))
MAX_TRANSIENT_RETRIES = int(os.environ.get("MAX_TRANSIENT_RETRIES", "3"))

_lock = asyncio.Lock()
_next = 0.0
stats = {"requests": 0, "ok": 0, "rate_limited": 0, "daily": 0, "daily_cached": 0, "model_mismatch": 0, "errors": 0, "local_requests": 0, "local_ok": 0, "local_errors": 0}


def log(*a):
  print(time.strftime("%H:%M:%S"), *a, file=sys.stderr, flush=True)


async def pace():
  global _next
  async with _lock:
    now = time.monotonic()
    wait = max(0.0, _next - now)
    _next = max(now, _next) + INTERVAL
  if wait:
    await asyncio.sleep(wait)


def retry_delay(body: str) -> float:
  m = re.search(r'retryDelay"?\s*:\s*"?(\d+(?:\.\d+)?)s', body) or re.search(r"retry in (\d+(?:\.\d+)?)s", body)
  return float(m.group(1)) + 1 if m else 30.0


def sanitize(body: dict) -> None:
  """Drop what only a Claude endpoint accepts, for a harness that believes it talks to Claude.

  Claude needs explicit `cache_control` breakpoints and takes `reasoning_effort: max`; the Gemini
  OpenAI-compatible endpoint rejects the first and knows no `max`, so text parts collapse back to strings
  and the effort maps to Gemini's highest level.
  """
  for m in body.get("messages") or []:
    m.pop("cache_control", None)
    c = m.get("content")
    if isinstance(c, list):
      for part in c:
        if isinstance(part, dict):
          part.pop("cache_control", None)
      if all(isinstance(p, dict) and p.get("type") == "text" for p in c):
        m["content"] = "".join(p.get("text", "") for p in c)
  for t in body.get("tools") or []:
    if isinstance(t, dict):
      t.pop("cache_control", None)
  if body.get("reasoning_effort") in ("max", "xhigh"):
    body["reasoning_effort"] = "high"
  body.pop("thinking", None)


async def forward_response(request, resp):
  """Pass through JSON and SSE bytes without preserving provider credentials."""
  try:
    if resp.status != 200:
      return web.Response(status=resp.status, body=await resp.read(),
                          content_type="application/json")
    out = web.StreamResponse(status=200, headers={"Content-Type": resp.headers.get("Content-Type", "application/json")})
    await out.prepare(request)
    async for chunk in resp.content.iter_any():
      await out.write(chunk)
    await out.write_eof()
    return out
  finally:
    resp.release()


async def local_agent(request, body):
  # The cloud provider key must never be sent to the local server.
  body["model"] = LOCAL_MODEL
  sanitize(body)
  body.pop("reasoning_effort", None)
  stats["local_requests"] += 1
  try:
    resp = await request.app["session"].post(
        LOCAL_UPSTREAM, json=body, headers={"Content-Type": "application/json"})
  except (OSError, asyncio.TimeoutError):
    stats["local_errors"] += 1
    return web.json_response({"error": {"message": "Local agent unavailable"}}, status=503)
  stats["local_ok" if resp.status == 200 else "local_errors"] += 1
  return await forward_response(request, resp)


async def chat(request: web.Request) -> web.StreamResponse:
  if PROXY_KEY and request.headers.get("Authorization", "") != f"Bearer {PROXY_KEY}":
    return web.json_response({"error": {"message": "bad proxy key"}}, status=401)
  body = await request.json()
  asked = str(body.get("model", ""))
  if asked not in (SERVED_AS, SERVED_AS + "-judge"):
    # A mutable branch or stale dispatch must not silently change the model label.
    stats["model_mismatch"] += 1
    log("MODEL_MISMATCH", asked, "expected", SERVED_AS)
    return web.json_response({"error": {"message": "Unexpected proxy model; restart against the pinned entry.",
                                        "type": "invalid_request_error"}}, status=400)
  if BACKEND == "local-qwen" and asked == SERVED_AS:
    return await local_agent(request, body)
  if CLOUD_DISABLED:
    return web.json_response({"error": {"message": "Cloud disabled in local-only smoke"}}, status=503)
  body["model"] = JUDGE_TARGET if asked.endswith("-judge") else TARGET
  sanitize(body)
  data = json.dumps(body).encode()
  start = time.monotonic()
  session: ClientSession = request.app["session"]
  transient_retries = 0
  while True:
    if daily_blocked(body["model"]):
      stats["daily_cached"] += 1
      return daily_response(body["model"])
    await pace()
    # Recheck after waiting: another request might have opened the circuit.
    if daily_blocked(body["model"]):
      stats["daily_cached"] += 1
      return daily_response(body["model"])
    stats["requests"] += 1
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    resp = await session.post(UPSTREAM, data=data, headers=headers)
    if resp.status == 429:
      text = await resp.text()
      resp.release()
      quota = ",".join(sorted(set(re.findall(r'quotaId"?\s*:\s*"([\w-]+)', text)))) or text[:200]
      if "perday" in quota.casefold() or "per day" in quota.casefold() or "daily" in quota.casefold():
        stats["daily"] += 1
        _daily_blocked[body["model"]] = quota_day()
        log("DAILY_QUOTA", asked, "upstream", body["model"], quota)
        return daily_response(body["model"])
      stats["rate_limited"] += 1
      delay = retry_delay(text)
      transient_retries += 1
      if transient_retries > MAX_TRANSIENT_RETRIES or time.monotonic() - start + delay > MAX_WAIT:
        log("GIVE_UP_429", asked)
        return web.Response(status=429, text=text, content_type="application/json")
      log(f"429 {quota}, waiting {delay:.0f}s ({asked})")
      await asyncio.sleep(delay)
      continue
    if (resp.status in (500, 502, 503, 504) and transient_retries < MAX_TRANSIENT_RETRIES
        and time.monotonic() - start + 20 <= MAX_WAIT):
      transient_retries += 1
      text = await resp.text()
      resp.release()
      log(f"{resp.status} upstream, retrying in 20s:", text[:200].replace("\n", " "))
      await asyncio.sleep(20)
      continue
    break
  if resp.status != 200:
    text = await resp.text()
    stats["errors"] += 1
    status = resp.status
    resp.release()
    log("ERROR", status, asked)
    return web.Response(status=status, text=text, content_type="application/json")
  stats["ok"] += 1
  if stats["ok"] % 20 == 0:
    log("stats", json.dumps(stats))
  return await forward_response(request, resp)


async def models(_request):
  return web.json_response({"object": "list", "data": [
      {"id": SERVED_AS, "object": "model"}, {"id": SERVED_AS + "-judge", "object": "model"}]})


async def health(_request):
  return web.json_response({"healthy": True, **stats, "served_as": SERVED_AS,
                            "agent_model": TARGET, "agent_backend": BACKEND, "judge_model": JUDGE_TARGET,
                            "daily_blocked_models": sorted(m for m in _daily_blocked if daily_blocked(m))})


async def startup(app):
  app["session"] = ClientSession(timeout=ClientTimeout(total=1800, sock_read=600))


async def cleanup(app):
  log("final stats", json.dumps(stats))
  await app["session"].close()


app = web.Application(client_max_size=256 * 1024 * 1024)
for path in ("/v1/chat/completions", "/chat/completions"):
  app.router.add_post(path, chat)
app.router.add_get("/v1/models", models)
app.router.add_get("/health/liveliness", health)
app.on_startup.append(startup)
app.on_cleanup.append(cleanup)

if __name__ == "__main__":
  # opt-in (FREE_EXTRA_DISK=1): on small runners, free more disk in the background (see free_disk.sh); off by
  # default because the background deletes slowed the build's git copy past its 300 s limit on 2026-12-17
  if os.environ.get("GITHUB_ACTIONS") == "true" and os.environ.get("FREE_EXTRA_DISK", "0") == "1":
    import subprocess
    subprocess.Popen(["bash", os.path.join(os.path.dirname(os.path.abspath(__file__)), "free_disk.sh")],
                     stdout=open("free_disk.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
  log(f"serving {SERVED_AS} -> {TARGET}, judge -> {JUDGE_TARGET}, one request per {INTERVAL:.1f}s, single authorized key")
  web.run_app(app, host="0.0.0.0", port=int(os.environ.get("PORT", "4000")), print=None)
