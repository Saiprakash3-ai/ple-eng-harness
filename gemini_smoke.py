"""Test the Gemini judge endpoint with invented data only. Never log secrets/responses."""
import json
import os
import sys
import urllib.error
import urllib.request

ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
MODEL = "gemini-3.8-flash"
PAYLOAD = {
    "model": MODEL,
    "messages": [{"role": "user", "content": "Synthetic fixture only: 4 * 3 = 12. Return JSON label pass or fail and a short reason."}],
    "response_format": {"type": "json_schema", "json_schema": {
        "name": "fixture", "strict": True, "schema": {"type": "object",
            "properties": {"label": {"type": "string", "enum": ["pass", "fail"]},
                "reason": {"type": "string"}},
            "required": ["label", "reason"], "additionalProperties": False}}},
    "stream": False,
    "temperature": 0,
    "max_tokens": 512,
}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def run(key, free_confirmed, opener=None):
    report = {"scope": "synthetic compatibility only; no PLE data", "model": MODEL, "success": False}
    if free_confirmed != "true":
        return {**report, "status": "free_tier_not_confirmed"}
    if not key:
        return {**report, "status": "missing_secret"}
    request = urllib.request.Request(ENDPOINT, data=json.dumps(PAYLOAD).encode(),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"}, method="POST")
    try:
        with (opener or urllib.request.build_opener(NoRedirect())).open(request, timeout=90) as response:
            response_body = json.load(response)
        text = response_body["choices"][0]["message"]["content"]
        obj = json.loads(text)
        valid = (isinstance(obj, dict) and set(obj) == {"label", "reason"}
                 and obj["label"] == "pass" and isinstance(obj["reason"], str) and bool(obj["reason"].strip()))
        if not valid:
            return {**report, "status": "invalid_structured_response"}
        return {**report, "status": "synthetic_schema_pass", "success": True}
    except urllib.error.HTTPError as e:
        code = e.code
        status = {401: "authentication", 403: "access_denied", 429: "quota_or_rate_limit"}.get(code, "http_error")
        return {**report, "status": status, "http_status": code}
    except (urllib.error.URLError, TimeoutError, OSError):
        return {**report, "status": "transport_error"}
    except (KeyError, IndexError, TypeError, ValueError):
        return {**report, "status": "invalid_structured_response"}

if __name__ == "__main__":
    result = run(os.environ.get("GEMINI_API_KEY"), os.environ.get("GEMINI_FREE_TIER_CONFIRMED"))
    print(json.dumps(result))
    sys.exit(0 if result["success"] else 1)
