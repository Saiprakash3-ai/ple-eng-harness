import json
import tempfile
from pathlib import Path
from kit import artifacts
from safe_artifact_review import review_summary

T = 'synthetic-check'
S = 'synthetic-rubric'
D = {T: artifacts.DevTask(T, deliverables=('/out/report.txt',)),
     S: artifacts.DevTask(S,grading='rubric',final_message=True)}

def run(files, status, *, target=T, setup=None):
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        for name, value in files.items():
            p = root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(value)
        if setup: setup(root)
        result = review_summary(root, target, D)
        assert result.get('target_status') == status, result
        encoded = json.dumps(result)
        for private in ('synthetic-check', 'synthetic-rubric', '/out/', 'SECRET_SENTINEL', str(root)):
            assert private not in encoded, result
        return result

prefix='artifacts/'+T+'/'
a=run({}, 'missing'); assert a['accepted'] is False and a['run_artifacts_present'] is False
b=run({prefix+'trajectory.json':'SECRET_SENTINEL'}, 'empty'); assert b['global_no_usable_marker'] and b['target_problem_categories']==['no_deliverable_or_message']
c=run({prefix+'final_message.md':'SECRET_SENTINEL'}, 'empty'); assert c['global_no_usable_marker'] and c['target_message_nonempty'] and c['target_problem_categories']==['no_declared_deliverable']
d=run({prefix+'files/out/report.txt':'SECRET_SENTINEL'}, 'ok'); assert d['accepted'] and d['target_deliverable_count']==1
r=run({'artifacts/'+S+'/final_message.md':'SECRET_SENTINEL'},'ok',target=S); assert r['accepted'] and r['target_message_nonempty']
def symlink(root):
    p=root/prefix/'files/out/report.txt';p.parent.mkdir(parents=True,exist_ok=True);p.symlink_to('/missing')
e=run({},'refused',setup=symlink);assert 'nonregular_file' in e['target_problem_categories'] and e['global_no_usable_marker']
f=run({prefix+'files/unexpected/SECRET_SENTINEL':'SECRET_SENTINEL'},'empty'); assert f['target_deliverable_count']==0
with tempfile.TemporaryDirectory() as td:
    r=review_summary(Path(td),'not-present',D);assert r['diagnostic']=='unknown_task'
print('8 synthetic official-kit review scenarios passed; no paths or raw messages emitted')
