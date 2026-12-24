"""Local dev-run proxy: serves google-cloud/<id> names from the free AI Studio Gemini API, paced for its quota.

Local dev runs only (docs/models.md allows any proxy that serves the sponsored names); it is not part of the
submitted harness. It forwards OpenAI Chat Completions requests to AI Studio's OpenAI-compatible endpoint and:
- paces all requests (harness and judge) to RPM per minute, since free-tier quotas are per project;
- on a per-minute 429, waits the server's retryDelay and retries instead of failing the harness;
- on a per-day 429, logs DAILY_QUOTA and returns 429 so the harness's own retries take over;
- serves `<model>-judge` (what eval/run.py asks a proxied judge for) with JUDGE_AISTUDIO_MODEL, else the same model.

Several keys (separate projects, so separate free quotas): GEMINI_API_KEY plus optional GEMINI_API_KEY_2..5;
on a per-day 429 the proxy moves that model to the next key, and only waits once every key is spent.

env: GEMINI_API_KEY[_2.._5], MODEL_PROXY_KEY, SERVED_AS, AISTUDIO_MODEL, RPM (default 5), PORT (default 4000)
"""
import asyncio
import json
import os
import re
import sys
import time

from aiohttp import ClientSession, ClientTimeout, web

UPSTREAM = os.environ.get("UPSTREAM_URL", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions")
KEYS = [os.environ["GEMINI_API_KEY"]] + [
    k for k in (os.environ.get(f"GEMINI_API_KEY_{i}", "").strip() for i in range(2, 6)) if k]
# (key index, upstream model) -> monotonic time its daily quota ran out
_spent: dict = {}
SPENT_FOR = float(os.environ.get("KEY_SPENT_SEC", "3600"))


def pick_key(model: str) -> int:
  now = time.monotonic()
  for i in range(len(KEYS)):
    t = _spent.get((i, model))
    if t is None or now - t > SPENT_FOR:
      return i
  return min(range(len(KEYS)), key=lambda i: _spent[(i, model)])
PROXY_KEY = os.environ.get("MODEL_PROXY_KEY", "")
SERVED_AS = os.environ["SERVED_AS"]
TARGET = os.environ.get("AISTUDIO_MODEL", SERVED_AS)
# a fixed judge model keeps scores comparable when the agent model changes between runs
JUDGE_TARGET = os.environ.get("JUDGE_AISTUDIO_MODEL") or TARGET
INTERVAL = 60.0 / float(os.environ.get("RPM", "5"))
# longest a request is held waiting for quota: below the harness's 900 s client timeout
MAX_WAIT = float(os.environ.get("MAX_WAIT_SEC", "840"))
DAILY_RETRY_SEC = float(os.environ.get("DAILY_RETRY_SEC", "120"))

_lock = asyncio.Lock()
_next = 0.0
stats = {"requests": 0, "ok": 0, "rate_limited": 0, "daily": 0, "errors": 0}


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


async def chat(request: web.Request) -> web.StreamResponse:
  if PROXY_KEY and request.headers.get("Authorization", "") != f"Bearer {PROXY_KEY}":
    return web.json_response({"error": {"message": "bad proxy key"}}, status=401)
  body = await request.json()
  asked = str(body.get("model", ""))
  if asked.removesuffix("-judge") != SERVED_AS:
    # a run planned before submission.yaml changed model may still start jobs on the new harness: answer any
    # sponsored name the same way rather than fail them
    log("serving", asked, "as", SERVED_AS)
  body["model"] = JUDGE_TARGET if asked.endswith("-judge") else TARGET
  sanitize(body)
  stream = bool(body.get("stream"))
  data = json.dumps(body).encode()
  start = time.monotonic()
  session: ClientSession = request.app["session"]
  while True:
    await pace()
    stats["requests"] += 1
    ki = pick_key(body["model"])
    headers = {"Authorization": f"Bearer {KEYS[ki]}", "Content-Type": "application/json"}
    resp = await session.post(UPSTREAM, data=data, headers=headers)
    if resp.status == 429:
      text = await resp.text()
      resp.release()
      quota = ",".join(sorted(set(re.findall(r'quotaId"?\s*:\s*"([\w-]+)', text)))) or text[:200]
      if "PerDay" in quota:
        # daily quota: hold the request and retry, so the harness waits instead of failing; the harness's own
        # retries extend this across several held requests
        stats["daily"] += 1
        log("DAILY_QUOTA", asked, f"key{ki + 1}", quota)
        _spent[(ki, body["model"])] = time.monotonic()
        if any(time.monotonic() - _spent.get((i, body["model"]), -1e9) > SPENT_FOR for i in range(len(KEYS))):
          log(f"key{ki + 1} spent for {body['model']}; switching key")
          continue
        delay = DAILY_RETRY_SEC
      else:
        stats["rate_limited"] += 1
        delay = retry_delay(text)
      if time.monotonic() - start + delay > MAX_WAIT:
        log("GIVE_UP_429", asked)
        return web.Response(status=429, text=text, content_type="application/json")
      log(f"429 {quota}, waiting {delay:.0f}s ({asked})")
      await asyncio.sleep(delay)
      continue
    if resp.status in (500, 502, 503, 504) and time.monotonic() - start < MAX_WAIT:
      text = await resp.text()
      resp.release()
      log(f"{resp.status} upstream, retrying in 20s:", text[:200].replace("\n", " "))
      await asyncio.sleep(20)
      continue
    break
  if resp.status != 200:
    text = await resp.text()
    stats["errors"] += 1
    log("ERROR", resp.status, asked, text[:500].replace("\n", " "))
    return web.Response(status=resp.status, text=text, content_type="application/json")
  stats["ok"] += 1
  out = web.StreamResponse(status=200, headers={"Content-Type": resp.headers.get("Content-Type", "application/json")})
  await out.prepare(request)
  async for chunk in resp.content.iter_any():
    await out.write(chunk)
  await out.write_eof()
  resp.release()
  if stats["ok"] % 20 == 0:
    log("stats", json.dumps(stats))
  return out


async def models(_request):
  return web.json_response({"object": "list", "data": [
      {"id": SERVED_AS, "object": "model"}, {"id": SERVED_AS + "-judge", "object": "model"}]})


async def health(_request):
  return web.json_response({"ok": True, **stats})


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
  log(f"serving {SERVED_AS} -> {TARGET}, judge -> {JUDGE_TARGET}, one request per {INTERVAL:.1f}s, {len(KEYS)} key(s)")
  web.run_app(app, host="0.0.0.0", port=int(os.environ.get("PORT", "4000")), print=None)
