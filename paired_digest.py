"""Record actual local-model content digests; verify against real probe in batch."""
import json,os,re,sys,urllib.request
from pathlib import Path
models={x["name"]:x["digest"] for x in json.load(urllib.request.urlopen("http://127.0.0.1:11434/api/tags"))["models"]}
needed={os.environ["LOCAL_AGENT_MODEL"],"qwen3-vl:8b-instruct"}
assert needed<=models.keys()
result={k:models[k] for k in sorted(needed)}
assert all(re.fullmatch(r"(?:sha256:)?[0-9a-f]{64}",v) for v in result.values())
p=Path("safe-evidence/ci.json"); d=json.loads(p.read_text())
d["model_digests"]=result
if len(sys.argv)==2:
    probe=json.loads(Path(sys.argv[1]).read_text())
    assert probe["model_digests"]==result, "Model digest changed since actual probe"
p.write_text(json.dumps(d,indent=2)+"\n")
print("Verified model digest identity", sorted(result))
