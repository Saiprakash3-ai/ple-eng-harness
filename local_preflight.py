"""Test a real local model through the guarded proxy on synthetic tool and image inputs."""
import base64
import json
import os
import struct
import urllib.request
import zlib
from pathlib import Path

def invoke(body,stream=False):
    req=urllib.request.Request('http://127.0.0.1:4000/v1/chat/completions',
        data=json.dumps({'model':os.environ['SERVED_AS'],**body,'stream':stream}).encode(),
        headers={'Content-Type':'application/json','Authorization':'Bearer '+os.environ['MODEL_PROXY_KEY']})
    return urllib.request.urlopen(req,timeout=360)

calls=[]
with invoke({'messages':[{'role':'user','content':'Call the lookup tool for the key test. Do not answer in plain text.'}],
    'tools':[{'type':'function','function':{'name':'lookup','description':'Retrieve a value by key',
      'parameters':{'type':'object','properties':{'key':{'type':'string'}},'required':['key']}}}],
    'tool_choice':'auto','max_completion_tokens':256,'stream_options':{'include_usage':True}},True) as resp:
    for line in resp:
        if not line.startswith(b'data: '):continue
        part=line[6:].strip()
        if part==b'[DONE]':break
        for choice in json.loads(part).get('choices',[]):
            calls.extend(choice.get('delta',{}).get('tool_calls',[]))
tool_ok=any(c.get('function',{}).get('name')=='lookup' for c in calls)
def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b)&0xffffffff)
w=h=64
img=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress((b'\x00'+b'\xff\x00\x00'*w)*h))+chunk(b'IEND',b'')
with invoke({'messages':[{'role':'user','content':[{'type':'text','text':'Name the dominant color in this image in one word.'},
    {'type':'image_url','image_url':{'url':'data:image/png;base64,'+base64.b64encode(img).decode()}}]}],'max_tokens':64}) as resp:
    content=json.load(resp)['choices'][0]['message']['content']
vision_ok=isinstance(content,str) and 'red' in content.lower()
report={'scope':'actual local model on synthetic inputs; not an engineering reward',
        'actual_model':os.environ['LOCAL_MODEL'],'tool_stream':tool_ok,'vision':vision_ok}
Path('safe-evidence/local-model-preflight.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
assert tool_ok and vision_ok
