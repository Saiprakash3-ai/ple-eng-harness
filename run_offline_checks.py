"""Run standalone fixture suites in fresh interpreters, not shared discovery."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SUITES = sorted(ROOT.glob("test_*.py"))
failed = []
for path in SUITES:
    print(f"=== {path.name} ===", flush=True)
    try:
        result = subprocess.run([sys.executable, str(path)], cwd=ROOT, timeout=120)
        if result.returncode:
            failed.append(path.name)
    except subprocess.TimeoutExpired:
        failed.append(path.name)
print(f"{len(SUITES)-len(failed)}/{len(SUITES)} isolated suites passed")
if failed:
    print("Failed:", ", ".join(failed))
sys.exit(bool(failed) or not SUITES)
