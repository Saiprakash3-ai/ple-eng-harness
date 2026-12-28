"""Synthetic-only actual SDK initial-turn comparison and real file loop."""
import asyncio,json,os,pathlib,tempfile,time
import live_delivery_preflight as f
import serve,harness
from tool_contract_probe import fetch, classify, MODEL, DIGEST, ALIAS

def inspect_reply(r):
    calls=list(r.calls.values())
    valid=[(c["name"],serve.parse_arguments(c)) for c in calls]
    valid=[(n,a) for n,a in valid if isinstance(a,dict)]
    declares=sum(n=="declare_delivery" and a.get("mode")=="files" and a.get("paths")==["result.txt"] for n,a in valid)
    return {"assembled":len(calls),"valid_objects":len(valid),"exact_declaration":declares,
            "finish":r.finish if r.finish in f.FINISH else "other",
            "text_present":bool(r.text)}

def raw_observe(rows):
    fragments=0;by_index={};text_present=False;fin=None
    for row in rows:
        for ch in row.get("choices") or []:
            d=ch.get("delta") or {}
            text_present|=bool(d.get("content"))
            if ch.get("finish_reason"): fin=ch["finish_reason"]
            for c in d.get("tool_calls") or []:
                fragments+=1
                part=by_index.setdefault(c.get("index",0),{"name":"","args":""})
                function=c.get("function") or {}
                part["name"]=part["name"] or function.get("name") or ""
                part["args"]+=function.get("arguments") or ""
    valid=declares=0
    for p in by_index.values():
        try:a=json.loads(p["args"])
        except (ValueError,TypeError):continue
        if isinstance(a,dict):
            valid+=1
            declares+=int(p["name"]=="declare_delivery" and a.get("mode")=="files" and a.get("paths")==["result.txt"])
    return {"raw_fragments":fragments,"assembled":len(by_index),"valid_objects":valid,
            "exact_declaration":declares,"finish":fin if fin in f.FINISH else "other","text_present":text_present}

async def initial(lean,one,raw):
    with tempfile.TemporaryDirectory(prefix="synthetic-initial-") as td:
        session=f.FixtureSession(td)
        harness.PLAN_PATH=str(session.root/"plan.md")
        harness.MANIFEST_PATH=str(session.root/"manifest.json")
        harness.MANIFEST_PROMPT=ORIGINAL_MANIFEST.replace("/tmp/ple_deliverables.json",harness.MANIFEST_PATH)
        harness.LEAN_SYSTEM=lean
        a=f.ObservedAgent(session);await a.start_conversation()
        if one:a.tools=[t for t in a.tools if t["function"]["name"]=="declare_delivery"]
        row={"prompt":"lean" if lean else "full","schema":"single" if one else "full","interface":"raw" if raw else "sdk",
             "prompt_chars":sum(len(m["content"]) for m in a.messages),"tools":len(a.tools)}
        t=time.monotonic()
        try:
            if raw:
                body={"model":serve.MODEL,"messages":serve.marked(a.messages),"tools":a.tools,
                      "tool_choice":"auto","stream":True,"stream_options":{"include_usage":True},
                      **a.effort,**{a.token_limit:a.output_limit()}}
                row.update(raw_observe(await asyncio.to_thread(fetch,"/v1/chat/completions",body,True,True)))
            else:
                reply=await asyncio.wait_for(a.stream(a.messages,"auto",180),timeout=110)
                row.update(inspect_reply(reply));row["parsed_fragments"]=session.count["tool_fragments"]
        except Exception as exc:row["error"]=type(exc).__name__
        row["elapsed_s"]=round(time.monotonic()-t,2)
        return row

ORIGINAL_MANIFEST=harness.MANIFEST_PROMPT
async def main():
    assert serve.DELIVERY_GATE and serve.MODEL==ALIAS
    tag=next(x for x in f.get_local_json("/api/tags")["models"] if x["name"]==MODEL)
    assert tag["digest"].removeprefix("sha256:")==DIGEST
    report={"scope":"synthetic agent prompt and SDK file delivery; not PLE dev or official score",
            "candidate_sha":os.environ.get("GITHUB_SHA"),"model_digest":DIGEST,
            "ollama_version":f.get_local_json("/api/version")["version"],"initial":[],"fixtures":[]}
    dest=pathlib.Path("lean-preflight-report.json")
    def save():dest.write_text(json.dumps(report,indent=2)+"\n")
    for lean,one,raw in [(False,False,False),(True,False,False),(False,True,False),(True,True,False),(False,False,True),(True,False,True)]:
        row=await initial(lean,one,raw)
        report["initial"].append(row);save()
    # Only a valid parsed first call with lean and the full available tool list
    # warrants another file loop. Do not hide a failed initial condition.
    candidate_ready=any(row["prompt"]=="lean" and row["schema"]=="full" and row["interface"]=="sdk" and row.get("valid_objects",0)>0 for row in report["initial"])
    if candidate_ready:
        harness.LEAN_SYSTEM=True
        harness.MANIFEST_PROMPT=ORIGINAL_MANIFEST
        report["fixtures"].append(await f.run_fixture(False));save()
        if report["fixtures"][0]["passed"]:
            harness.MANIFEST_PROMPT=ORIGINAL_MANIFEST
            report["fixtures"].append(await f.run_fixture(True));save()
    report["fixture_gate_passed"]=len(report["fixtures"])==2 and all(x["passed"] for x in report["fixtures"])
    save();print(json.dumps(report,indent=2))
if __name__=="__main__":asyncio.run(main())
