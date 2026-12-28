"""Synthetic inert contract observations. Never dispatch tool-shaped content."""
import json, hashlib, pathlib, time, urllib.request, urllib.error

MODEL="llama3.1:8b"
DIGEST="46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e"
ALIAS="gemini-3.8-flash"
TOOL={"type":"function","function":{"name":"lookup_color","description":"Return the color for one synthetic sample.","parameters":{"type":"object","properties":{"item":{"type":"string"}},"required":["item"],"additionalProperties":False}}}
MESSAGES=[{"role":"system","content":"Use the supplied tool to look up the sample. After the tool result, answer the color; do not call again."},{"role":"user","content":"Look up the color of blue-sample with lookup_color. Do not guess."}]
MAX=262144
def fetch(path,body=None,proxy=False,stream=False):
    port=4000 if proxy else 11434
    headers={"Content-Type":"application/json"}
    if proxy:headers["Authorization"]="Bearer synthetic-local-only"
    req=urllib.request.Request(f"http://127.0.0.1:{port}"+path,
                               data=None if body is None else json.dumps(body).encode(),headers=headers)
    rows=[];size=0
    with urllib.request.urlopen(req,timeout=100) as response:
        if not stream:return [json.loads(response.read(MAX))]
        for line in response:
            size+=len(line)
            if size>MAX or len(rows)>4096:raise ValueError("response bound")
            s=line.strip()
            if not s:continue
            if s.startswith(b"data:"):s=s[5:].strip()
            if s==b"[DONE]":break
            rows.append(json.loads(s))
    return rows
def classify(rows,native):
    call_fields=0; parts={}; text=""; finishes=[]
    for row in rows:
        if native:
            m=row.get("message",{})
            fin=row.get("done_reason")
        else:
            choices=row.get("choices") or []
            if not choices:continue
            c=choices[0];m=c.get("delta") or c.get("message") or {};fin=c.get("finish_reason")
        if fin:finishes.append(fin if fin in {"stop","tool_calls","length","content_filter"} else "other")
        text+=(m.get("content") or "")
        for i,call in enumerate(m.get("tool_calls") or []):
            call_fields+=1
            idx=call.get("index",i); p=parts.setdefault(idx,{"name":"","args":"","id":""})
            f=call.get("function",{})
            p["name"]=p["name"] or (f.get("name") or "")
            p["id"]=p["id"] or (call.get("id") or "")
            a=f.get("arguments")
            if isinstance(a,dict):p["args"]=json.dumps(a)
            elif isinstance(a,str):p["args"]+=a
    exact=[]
    for p in parts.values():
        try:a=json.loads(p["args"])
        except ValueError:continue
        if p["name"]=="lookup_color" and a=={"item":"blue-sample"}:exact.append(p)
    try:
        t=json.loads(text.strip())
        text_shape=isinstance(t,dict) and t.get("name")=="lookup_color" and t.get("parameters",t.get("arguments"))=={"item":"blue-sample"}
    except ValueError:text_shape=False
    return dict(raw_call_fields=call_fields,assembled_calls=len(parts),exact_expected_call=len(exact)==1 and len(parts)==1,
                response_text_present=bool(text.strip()),text_is_exact_tool_shaped_json=text_shape,
                final_color_text=text.strip().lower().rstrip(".")=="blue",finish=finishes[-1] if finishes else "absent"),exact
def run_case(name,native,stream,proxy=False,tools=True):
    p="/api/chat" if native else "/v1/chat/completions"
    body={"model":ALIAS if proxy else MODEL,"messages":MESSAGES,"stream":stream}
    if native:body["options"]={"num_predict":128,"temperature":0,"seed":42}
    else:body.update(max_tokens=128,temperature=0,seed=42)
    if tools:
        body["tools"]=[TOOL]
        if not native:body["tool_choice"]="auto"
    start=time.monotonic()
    try:
        result,calls=classify(fetch(p,body,proxy,stream),native)
        out=dict(case=name,phase="initial",**result,elapsed_s=round(time.monotonic()-start,2))
    except Exception as e:
        return [dict(case=name,phase="initial",error=type(e).__name__,elapsed_s=round(time.monotonic()-start,2))]
    rows=[out]
    if not tools or not result["exact_expected_call"]:return rows
    # Replay a fixed synthetic response to a known inert call (not a tool execution).
    call=calls[0]
    fun={"name":"lookup_color","arguments":{"item":"blue-sample"} if native else json.dumps({"item":"blue-sample"})}
    if native:
        assistant={"role":"assistant","content":"","tool_calls":[{"function":fun}]}
        tool={"role":"tool","tool_name":"lookup_color","content":"blue"}
    else:
        if not call["id"]:return rows+[{"case":name,"phase":"continuation","error":"missing_call_id"}]
        assistant={"role":"assistant","content":None,"tool_calls":[{"id":call["id"],"type":"function","function":fun}]}
        tool={"role":"tool","tool_call_id":call["id"],"content":"blue"}
    body["messages"]=MESSAGES+[assistant,tool]
    start=time.monotonic()
    try:
        result,_=classify(fetch(p,body,proxy,stream),native)
        rows.append(dict(case=name,phase="continuation",**result,elapsed_s=round(time.monotonic()-start,2)))
    except Exception as e:rows.append(dict(case=name,phase="continuation",error=type(e).__name__,elapsed_s=round(time.monotonic()-start,2)))
    return rows
def main():
    tags=fetch("/api/tags")[0]["models"]
    model=next(x for x in tags if x["name"]==MODEL)
    assert model["digest"].removeprefix("sha256:")==DIGEST
    show=fetch("/api/show",{"model":MODEL})[0]
    template=show.get("template","")
    report={"scope":"synthetic inert tool contract; no dev task, no score, no tool execution",
            "model_digest":DIGEST,"ollama_version":fetch("/api/version")[0]["version"],
            "template_sha256":hashlib.sha256(template.encode()).hexdigest(),"template_nonempty":bool(template),
            "cases":[]}
    for name,native,stream,proxy,tools in [
        ("native_json",True,False,False,True),("native_stream",True,True,False,True),
        ("openai_json",False,False,False,True),("openai_stream",False,True,False,True),
        ("proxy_stream",False,True,True,True),("native_no_tools",True,False,False,False)]:
        report["cases"].extend(run_case(name,native,stream,proxy,tools))
        pathlib.Path("tool-contract-report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
