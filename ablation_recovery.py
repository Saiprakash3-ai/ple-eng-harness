"""Synthetic real-filesystem tests of the actual agent dispatch and finish loop."""
import asyncio,json,os,sys,tempfile,types
from pathlib import Path
os.environ.update(TASK_TIME_CAP_MIN="0",VERIFY_ROUNDS="0",MODEL_NAME="offline-test",DELIVERY_GATE="1")
sdk=types.ModuleType("openai")
sdk.OpenAIError=type("OpenAIError",(Exception,),{})
sdk.APIStatusError=type("APIStatusError",(sdk.OpenAIError,),{})
sdk.AsyncOpenAI=lambda **_:None
sys.modules["openai"]=sdk
import serve,delivery_gate

class Session:
    mcp_servers=[]; limits={}; deadline=None
    instruction="Synthetic: create requested files, or explicitly respond with a message only."
    def __init__(self,root):
        self.workdir=str(root);self.final_message="";self.logs=[];self.left=1000
    def time_left(self):return self.left
    async def log(self,text):self.logs.append(text)
    async def write_file(self,path,content,append=False):
        p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('a' if append else 'w') as f:f.write(content)
        return p.stat().st_size
    async def read_file(self,path):return Path(path).read_bytes()
    async def exec(self,command,timeout):
        p=await asyncio.create_subprocess_shell(command,cwd=self.workdir,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE)
        out,_=await asyncio.wait_for(p.communicate(),timeout)
        return {"exit_code":p.returncode,"output":out.decode(),"timed_out":False}
def reply(text="",calls=()):
    r=serve.Reply();r.text=text;r.finish="tool_calls" if calls else "stop"
    for i,(name,args) in enumerate(calls):r.calls[i]={"id":f"call{i}","name":name,"arguments":json.dumps(args),"extra":{},"function_extra":{}}
    return r
def tools(*calls):return reply(calls=calls)
def declare(paths,mode='files'):return tools(('declare_delivery',{'mode':mode,'paths':paths}))
def write(p,c):return tools(('write_file',{'path':p,'content':c}))
def shell(command):return tools(('bash',{'command':command}))
class Agent(serve.Agent):
    def __init__(self,s,script):super().__init__(s);self.script=list(script);self.sent=[]
    async def complete(self,**kwargs):
        self.sent.append(json.loads(json.dumps(self.messages)))
        action=self.script.pop(0)
        if isinstance(action,Exception):raise action
        if callable(action):return action(self.session)
        return action

async def run_case(name,script,expect_ok,*,setup=None,repair=False,written=None):
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        if setup:setup(root)
        s=Session(root);a=Agent(s,script)
        actual=await a.run()
        assert a.delivery_verified==expect_ok,(name,actual)
        assert ("Delivery completion could not be verified" not in actual)==expect_ok,(name,actual)
        assert a.delivery_repair_attempted==repair,(name,a.delivery_repair_attempted)
        assert not a.script,(name,len(a.script))
        if written is not None:assert (str(root/'out.txt') in a.written)==written
        if repair:assert any('Delivery checkpoint is incomplete' in m.get('content','') for turn in a.sent for m in turn if m['role']=='user')
        print('PASS',name)

def deadline(s):s.left=2;return reply("Finished (unverified)")

async def main():
    with tempfile.TemporaryDirectory() as td:
        s=Session(Path(td)); done=reply('Success summary')
        script=[declare(['out.txt']),done,shell('pwd'),shell('ls'),
                shell('printf inspect'),shell('printf analysis'),
                shell('printf verification'),write('out.txt','verified synthetic content'),done]
        a=Agent(s,script)
        result=await a.run()
        print(json.dumps({'delivery_verified':a.delivery_verified,
            'output_exists':(Path(td)/'out.txt').exists(),
            'model_turns':len(script)-len(a.script),
            'remaining_replies':len(a.script)}))
asyncio.run(main())
