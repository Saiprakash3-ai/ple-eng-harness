"""Controlled local text-action bridge tests. No model calls or gated inputs."""
import asyncio,json,tempfile
from pathlib import Path
from test_delivery_gate import Agent,Session,reply,declare,write
import action_recovery,serve
tools=serve.TOOLS+[serve.DELIVERY_TOOL]+serve.MCP_TOOLS
def act(name,args):
    return json.dumps({"tool":name,"arguments":args})
def model_action(name,args):
    return reply(act(name,args))
valid=act("bash",{"command":"pwd"})
assert action_recovery.parse_action(valid,tools)==("bash",{"command":"pwd"})
assert action_recovery.parse_action('```json\n'+valid+'\n```',tools)==("bash",{"command":"pwd"})
assert action_recovery.parse_action(act("declare_delivery",{"mode":"files","paths":["a.txt"]}),tools)
assert action_recovery.parse_action(act("mcp_call",{"tool":"synthetic","arguments":{"a":[1,"b"]}}),tools)
invalid=[
    'I will run '+valid, valid+'\nDone', '{}',
    act("not_offered",{}), act("bash",{}), act("bash",{"cmd":"pwd"}),
    act("bash",{"command":"pwd","timeout_sec":True}),
    act("bash",{"command":"pwd","extra":123}),
    act("declare_delivery",{"mode":"unknown","paths":[]}),
    act("declare_delivery",{"mode":"files","paths":[1]}),
    '{"tool":"bash","tool":"write_file","arguments":{"command":"pwd"}}',
    '{"tool":"bash","arguments":{"command":"pwd","timeout_sec":NaN}}',
    '{"tool":"mcp_call","arguments":{"tool":"x","arguments":{"bad":1e309}}}',
    act("write_file",{"path":"out.txt","content":"x"*33000}),
    act("mcp_call",{"tool":"x","arguments":{"nested": [[[[[[[[[[[[[[[[[[[1]]]]]]]]]]]]]]]]]]]}}),
]
assert all(action_recovery.parse_action(x,tools) is None for x in invalid)
assert action_recovery.parse_action(valid,[]) is None
assert action_recovery.parse_action(valid,[serve.TOOLS[0],serve.TOOLS[0]]) is None
print(f"PASS parser: 4 positive, {len(invalid)+2} rejection checks")

async def trial(name, script, enabled, expected, action_count, setup=None):
    serve.TEXT_ACTION_RECOVERY=enabled
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);s=Session(root);a=Agent(s,script)
        if setup: setup(root)
        result=await a.run()
        assert a.delivery_verified==expected,(name,result)
        assert (root/'out.txt').exists()==expected,(name,result)
        assert a.text_action_count==action_count,(name,a.text_action_count)
        if expected and action_count:
            assert (root/'out.txt').read_text()=="real synthetic content"
            assert any("Actual local tool result" in m.get("content","") for m in a.messages if m["role"]=="user")
            assert not any(m.get("tool_calls") for m in a.messages if m["role"]=="assistant")
        print(json.dumps({"case":name,"verified":expected,"text_actions":action_count,"remaining_replies":len(a.script)}))

async def main():
    done=reply("I completed the task.")
    script=[done,
      model_action("declare_delivery",{"mode":"files","paths":["out.txt"]}),
      model_action("write_file",{"path":"out.txt","content":"real synthetic content"}),
      model_action("read_file",{"path":"out.txt"}),
      done]
    await trial("V29 behavior flag off",script,False,False,0)
    await trial("V30 same script flag on",script,True,True,3)
    await trial("plain prose not executed",[done,reply("Please run echo test")],True,False,0)
    await trial("unknown tool rejected",[done,model_action("unoffered",{})],True,False,0)
    await trial("text action outside recovery not executed",
        [model_action("write_file",{"path":"out.txt","content":"real synthetic content"}),done],True,False,0)
    bad=reply(act("write_file",{"path":"out.txt","content":"real synthetic content"}));bad.finish="length"
    # A cut-off action is not executed even if its prefix is valid JSON.
    await trial("length truncated action rejected",[done,bad,done],True,False,0)
    await trial("native path unchanged",[declare(["out.txt"]),write("out.txt","data"),done],True,True,0)
    serve.TEXT_ACTION_RECOVERY=False
    print("7/7 controlled agent-loop cases passed")
asyncio.run(main())
