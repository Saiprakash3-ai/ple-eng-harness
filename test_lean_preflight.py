import os,sys,types
os.environ.update(MODEL_BASE_URL="http://127.0.0.1:4000/v1",MODEL_NAME="gemini-3.8-flash",DELIVERY_GATE="1")
sdk=types.ModuleType("openai");sdk.OpenAIError=type("OpenAIError",(Exception,),{});sdk.APIStatusError=type("APIStatusError",(sdk.OpenAIError,),{});sdk.AsyncOpenAI=lambda **_:None
sys.modules["openai"]=sdk
from lean_preflight import raw_observe
rows=[{"choices":[{"delta":{"tool_calls":[{"index":0,"function":{"name":"declare_delivery","arguments":"{\"mode\":\"files\","}}]}}]},
      {"choices":[{"delta":{"tool_calls":[{"index":0,"function":{"arguments":"\"paths\":[\"result.txt\"]}"}}]},"finish_reason":"tool_calls"}]}]
r=raw_observe(rows)
assert r["raw_fragments"]==2 and r["assembled"]==r["valid_objects"]==r["exact_declaration"]==1
r=raw_observe([{"choices":[{"delta":{"content":"tool-shaped text"},"finish_reason":"stop"}]}])
assert r["assembled"]==0 and r["text_present"]
print("PASS raw response classification")
