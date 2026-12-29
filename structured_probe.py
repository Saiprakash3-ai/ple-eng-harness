"""Inert local endpoint capability test. Never dispatches or exports model content."""
import asyncio,json,os
from pathlib import Path
from urllib.parse import urlparse
import serve,action_recovery
async def main():
    assert urlparse(os.environ["MODEL_BASE_URL"]).hostname=="127.0.0.1"
    tools=serve.TOOLS+[serve.DELIVERY_TOOL]
    expected=("write_file",{"path":"synthetic-probe.txt","content":"Synthetic check 42"})
    parts=[];finish=None;native=0
    stream=await serve.client.chat.completions.create(model=serve.MODEL,
        messages=[{"role":"system","content":"Return exactly one structured tool action. Do not execute it."},
          {"role":"user","content":"Inert example only: choose tool write_file with exact arguments path synthetic-probe.txt and content Synthetic check 42. Emit the JSON envelope, no prose. Tool signatures:\n"+action_recovery.structured_catalog(tools)}],
        response_format=action_recovery.structured_format(tools),stream=True,
        stream_options={"include_usage":True},max_completion_tokens=512)
    async for chunk in stream:
        if not chunk.choices: continue
        c=chunk.choices[0];parts.append(c.delta.content or "")
        native+=len(c.delta.tool_calls or []);finish=c.finish_reason or finish
    parsed=action_recovery.parse_action("".join(parts),tools)
    return {"schema":1,"synthetic_only":True,"valid_envelope":parsed is not None,
            "exact_expected_action":parsed==expected,"finish_stop":finish=="stop",
            "native_fragments":native,"passed":parsed==expected and finish=="stop" and native==0}
if __name__=="__main__":
    try: result=asyncio.run(asyncio.wait_for(main(),timeout=420))
    except Exception: result={"schema":1,"synthetic_only":True,"passed":False,"category":"endpoint_or_transport_failure"}
    Path("safe-evidence/structured-probe.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))
    raise SystemExit(0 if result["passed"] else 1)
