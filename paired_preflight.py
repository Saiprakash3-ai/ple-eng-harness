"""Actual synthetic model handshake, no engineering task or answers."""
import json,os,urllib.request
from pathlib import Path
BASE=os.environ["SERVED_AS"]
def call(model,body,timeout=360):
    req=urllib.request.Request("http://127.0.0.1:4000/v1/chat/completions",
      data=json.dumps({"model":model,**body}).encode(),
      headers={"Content-Type":"application/json","Authorization":"Bearer "+os.environ["MODEL_PROXY_KEY"]})
    return urllib.request.urlopen(req,timeout=timeout)
tool={"type":"function","function":{"name":"lookup","description":"Look up a synthetic key","parameters":{"type":"object","properties":{"key":{"type":"string"}},"required":["key"]}}}
calls=[]
with call(BASE,{"messages":[{"role":"user","content":"Call the lookup function with key 'synthetic-test'. Do not answer with text."}],
                "tools":[tool],"tool_choice":"auto","stream":True,"max_tokens":256}) as r:
    for raw in r:
        if not raw.startswith(b"data: "): continue
        part=raw[6:].strip()
        if part==b"[DONE]": break
        for choice in json.loads(part).get("choices",[]): calls+=choice.get("delta",{}).get("tool_calls",[])
agent_ok=any(x.get("function",{}).get("name")=="lookup" for x in calls)
schema={"type":"object","properties":{"label":{"type":"string","enum":["pass","fail"]},"reason":{"type":"string"}},"required":["label","reason"],"additionalProperties":False}
with call(BASE+"-judge",{"messages":[{"role":"user","content":"Synthetic format test only. Classify the statement 2+2=4 as pass and return JSON with label and a short reason."}],
                        "response_format":{"type":"json_schema","json_schema":{"name":"fixture","strict":True,"schema":schema}},
                        "stream":False,"temperature":0,"max_tokens":256}) as r:
    raw=json.load(r)["choices"][0]["message"]["content"]
try:
    obj=json.loads(raw)
    judge_ok=(isinstance(obj,dict) and set(obj)=={"label","reason"} and obj["label"]=="pass" and isinstance(obj["reason"],str))
except (TypeError,ValueError): judge_ok=False
report={"scope":"real local models on synthetic inputs, not engineering reward","agent_model":os.environ["LOCAL_AGENT_MODEL"],
        "judge_model":"qwen3-vl:8b-instruct","tool_stream":agent_ok,"judge_json":judge_ok}
Path("safe-evidence/preflight.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report))
assert agent_ok and judge_ok
