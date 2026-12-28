"""Controlled tests for independently integrated source review fixes."""
import asyncio,os,sys,types
os.environ.update(MODEL_NAME="offline-test",VERIFY_ROUNDS="5")
sdk=types.ModuleType("openai")
sdk.OpenAIError=type("OpenAIError",(Exception,),{})
sdk.APIStatusError=type("APIStatusError",(sdk.OpenAIError,),{})
sdk.AsyncOpenAI=lambda **_:None
sys.modules["openai"]=sdk
import serve,harness,taskbridge
def test_final():
    n=taskbridge.MAX_FINAL_CHARS
    assert taskbridge._final('x'*n)=='x'*n
    result=taskbridge._final('x'*(n+10))
    assert len(result)==n and result.endswith('[... the rest of this message was cut]')
def test_rounds():
    for i in range(1,6):
        assert f'Review {i} of 5:' in harness.verify_prompt(i)
    for i in (0,6,True,1.5):
        try:harness.verify_prompt(i)
        except ValueError:pass
        else:raise AssertionError(i)
class Session:
    async def log(self,text):pass
class Server:
    async def call(self,name,args):
        assert isinstance(args,dict)
        return "success"
async def test_mcp():
    agent=serve.Agent(Session())
    agent.mcp={"example":(Server(),{"name":"example","annotations":{"readOnlyHint":True}})}
    for x in ([],[1],0,False,None,"[]","null","0","true",'"text"'):
        result=await agent.run_tool("mcp_call",{"tool":"example","arguments":x})
        assert result.startswith("error:"),(x,result)
    assert await agent.run_tool("mcp_call",{"tool":"example","arguments":"{}"})=="success"
    assert await agent.run_tool("mcp_call",{"tool":"example"})=="success"
    assert await agent.run_tool("mcp_call",{"tool":"example","arguments":{}})=="success"
    weird=object()
    result=await agent.run_tool("no_such_tool",{"arg":weird})
    assert result.startswith("error:")
if __name__=="__main__":
    test_final();print("PASS final message limit")
    test_rounds();print("PASS configured review numbering")
    asyncio.run(test_mcp());print("PASS MCP argument validation and logging")
