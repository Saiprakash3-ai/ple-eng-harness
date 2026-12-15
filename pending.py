"""Prints the dev tasks still to run for the harness as it is committed now.

A task is done when artifacts/manifest.json has it ended "ok" and made by the current harness tree, with at least one output file
(kit.artifacts.harness_tree, the digest the kit checks). Never-run tasks come first, then failed or
stale ones. Run from the PLE repository: uv run python ../tools/pending.py ../entry [max_tasks]
"""
import json, pathlib, re, sys

sys.path.insert(0, ".")
from kit import artifacts as A

entry = pathlib.Path(sys.argv[1]).resolve()
limit = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2] else 0
ids = re.findall(r"^- id: (\S+)", open("eval/dev_set.yaml").read(), re.M)
git, problem = A.work_tree(entry)
assert not problem, problem
tree = A.harness_tree(A.worktree_entries(entry, git))
try:
  tasks = json.load(open(entry / "artifacts" / "manifest.json"))["tasks"]
except FileNotFoundError:
  tasks = {}
done = [t for t in ids if (tasks.get(t) or {}).get("ended") == "ok" and tasks[t].get("tree") == tree and tasks[t].get("files")]
todo = [t for t in ids if t not in tasks] + [t for t in ids if t in tasks and t not in done]
print(f"harness tree {tree[:12]}: {len(done)} done, {len(todo)} to run", file=sys.stderr)
print(json.dumps(todo[:limit] if limit else todo))
