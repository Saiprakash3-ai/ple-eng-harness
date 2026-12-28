import asyncio,os,sys,types
os.environ.update(MODEL_NAME="offline-test",DELIVERY_GATE="1",ARTIFACT_MANIFEST="1",PLAN_FIRST="1")
sdk=types.ModuleType("openai")
sdk.OpenAIError=type("OpenAIError",(Exception,),{})
sdk.APIStatusError=type("APIStatusError",(sdk.OpenAIError,),{})
sdk.AsyncOpenAI=lambda **_:None
sys.modules["openai"]=sdk
import serve,harness
class Session:
    mcp_servers=[]; workdir="/app"; instruction="Synthetic original instruction"
    def time_left(self):return 1200
async def main():
    harness.LEAN_SYSTEM=False
    baseline=serve.Agent(Session());await baseline.start_conversation()
    harness.LEAN_SYSTEM=True
    lean=serve.Agent(Session());await lean.start_conversation()
    old,new=[x["content"] for x in baseline.messages],[x["content"] for x in lean.messages]
    assert len(new[0])<len(old[0]) and len(new[1])<len(old[1])
    assert old[1].startswith(Session.instruction) and new[1].startswith(Session.instruction)
    assert baseline.tools==lean.tools
    for phrase in ("declare_delivery","exact required outputs","not a licensed engineer","never create dummy files","manifest"):
        assert phrase.lower() in new[0].lower(),phrase
    assert "short checklist" in new[1]
    print("PASS compact prompt preserves original task, tools, delivery and safety constraints")
    print("Prompt chars",sum(map(len,old)),sum(map(len,new)))
asyncio.run(main())
