"""Four neutral fixture guard/measurement checks, no model requests."""
import asyncio,os,pathlib,tempfile,types
import opaque_io as o
async def main():
    with tempfile.TemporaryDirectory() as td:
        root=pathlib.Path(td)
        value=b'1f9d25c4fbc06ea9\n'
        s=o.OpaqueSession(root,value)
        assert value.decode().strip() not in s.instruction
        try: await s.write_file(str(s.input),'wrong')
        except o.f.serve.taskbridge.TaskError: pass
        else: raise AssertionError('input mutation accepted')
        try: await s.write_file(str(s.output),'guess')
        except o.f.serve.taskbridge.TaskError: pass
        else: raise AssertionError('write before input read accepted')
        assert await s.read_file(str(s.input))==value
        await s.write_file(str(s.output),value.decode())
        a=types.SimpleNamespace(delivery=types.SimpleNamespace(paths=(str(s.output),)),delivery_verified=True)
        assert not o.exact_result(s,a,value)['readback']
        assert await s.read_file(str(s.output))==value
        assert all(o.exact_result(s,a,value).values())
        await s.write_file(str(s.output),value.decode())
        assert not o.exact_result(s,a,value)["readback"], "old read is not final readback"
        assert await s.read_file(str(s.output))==value
        assert all(o.exact_result(s,a,value).values())
        assert not o.exact_result(s,a,b'wrong\n')['exact_content']
    print('PASS: opaque values absent from prompts, input protected, read-before-write enforced, independent checks verify content/readback')
asyncio.run(main())
