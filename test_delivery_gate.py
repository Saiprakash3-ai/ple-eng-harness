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
    done=reply('Success summary')
    await run_case('no declaration, bounded repair fails',[done,done],False,repair=True)
    await run_case('summary with no output, then actual repair',[declare(['out.txt']),done,write('out.txt','real synthetic'),done],True,repair=True)
    # V28 stopped after five repair turns even with genuine tool work.
    # More than five concrete tool replies are needed in this fixture.
    await run_case('multi-step corrective delivery within bounded budget',[
        declare(['out.txt']),done,
        shell('pwd'),shell('ls'),shell('printf inspection'),shell('printf analysis'),
        shell('printf verification'),write('out.txt','verified synthetic content'),done
    ],True,repair=True)
    assert delivery_gate.recovery_budget(89,0)==(0,0)
    assert delivery_gate.recovery_budget(100,10)==(90,12)
    assert delivery_gate.recovery_budget(1000,100)==(180,12)
    assert delivery_gate.recovery_budget(10000,100)==(900,12)
    assert delivery_gate.recovery_budget(None,90)==(300,12)
    assert delivery_gate.recovery_budget(float('nan'),0)==(0,0)
    assert delivery_gate.recovery_budget(1000,float('inf'))==(0,0)
    # Keep hard turn cap and second unsupported stop fail-closed.
    await run_case('repair turn cap',[declare(['out.txt']),done]+[shell('pwd')]*12,False,repair=True)
    await run_case('wrong path',[declare(['out.txt']),write('wrong.txt','data'),done,done],False,repair=True)
    await run_case('empty file',[declare(['out.txt']),write('out.txt',''),done,done],False,repair=True)
    await run_case('stale pre-existing file',[declare(['out.txt']),done,done],False,setup=lambda r:(r/'out.txt').write_text('old'),repair=True)
    await run_case('unchanged touched file',[declare(['out.txt']),shell('touch out.txt'),done,done],False,setup=lambda r:(r/'out.txt').write_text('old'),repair=True)
    await run_case('shell-created file not in write ledger',[declare(['out.txt']),shell("printf '%s' 'actual synthetic' > out.txt"),done],True,written=False)
    await run_case('multiple outputs one missing',[declare(['out.txt','second.txt']),write('out.txt','data'),done,done],False,repair=True)
    await run_case('message-only explicit no file',[declare([],mode='message_only'),done],True)
    await run_case('transport failure before verified',[declare(['out.txt']),sdk.OpenAIError('offline failure')],False)
    await run_case('deadline before verification',[declare(['out.txt']),deadline],False)
    await run_case('late declaration after confirmed direct write',[write('out.txt','valid synthetic'),declare(['out.txt']),done],True,written=True)
    await run_case('late declaration after unchanged direct write',[write('out.txt','old'),declare(['out.txt']),done,done],False,setup=lambda r:(r/'out.txt').write_text('old'),repair=True)
    await run_case('late declaration after shell write alone',[shell("printf 'actual synthetic' > out.txt"),declare(['out.txt']),done,done],False,repair=True)
    await run_case('late declaration after direct write then restored stale contents',[write('out.txt','new'),write('out.txt','old'),declare(['out.txt']),done,done],False,setup=lambda r:(r/'out.txt').write_text('old'),repair=True)
    await run_case('late declaration after confirmed edit',[tools(('edit_file',{'path':'out.txt','old_text':'old','new_text':'new'})),declare(['out.txt']),done],True,setup=lambda r:(r/'out.txt').write_text('old'))
    def unavailable_snapshot(s):
        original=s.exec
        async def first_failure(cmd,timeout):
            s.exec=original
            return {'exit_code':1,'output':'','timed_out':False}
        s.exec=first_failure
        return write('out.txt','new')
    await run_case('failed prewrite probe cannot retroactively accept',[unavailable_snapshot,declare(['out.txt']),done,done],False,repair=True)
    await run_case('late declaration multiple paths remains incomplete',[write('out.txt','valid'),declare(['out.txt','second.txt']),done,done],False,repair=True)
    await run_case('clean success no extra round',[declare(['out.txt']),write('out.txt','valid synthetic'),done],True,written=True)
    await run_case('cannot drop required paths',[declare(['out.txt','second.txt']),declare(['out.txt']),write('out.txt','valid synthetic'),done,done],False,repair=True)
    await run_case('cannot relabel file task as memo',[declare(['out.txt']),declare([],mode='message_only'),done,done],False,repair=True)
    serve.harness.VERIFY_ROUNDS=1
    try:
        await run_case('verified draft then provider failure in review',[declare(['out.txt']),write('out.txt','valid synthetic'),done,sdk.OpenAIError('offline failure')],False)
    finally:
        serve.harness.VERIFY_ROUNDS=0
    print('24/24 controlled actual agent-loop cases and 7 recovery-budget assertions passed')
if __name__ == "__main__":
    asyncio.run(main())
