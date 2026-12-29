"""Verify the actual command-line entry point with inert, local files."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
import unittest
from test_traceledger import fixture
from traceledger import canonical, MAX_BYTES

SCRIPT = Path(__file__).with_name("traceledger.py")

class DiskCLI(unittest.TestCase):
    def test_real_file_valid_and_invalid(self):
        src,ev = fixture()
        with TemporaryDirectory() as root:
            s=Path(root)/"trusted.json"; e=Path(root)/"candidate.json"
            s.write_bytes(canonical(src)); e.write_bytes(canonical(ev))
            def run():
                p = subprocess.run([sys.executable,"-B",str(SCRIPT),str(s),str(e)],
                                   capture_output=True,timeout=5,check=False)
                self.assertEqual(p.stderr,b"")
                return p.returncode,json.loads(p.stdout)
            code,data=run()
            self.assertEqual((code,data["accepted"],data["verified_requirements"]),(0,True,3))
            ev["rows"][0]["unit"]="cm2"
            e.write_bytes(canonical(ev))
            code,data=run()
            self.assertEqual((code,data["accepted"],data["reason"]),(2,False,"unit_mismatch"))
            e.write_bytes(b"x"*(MAX_BYTES+1))
            code,data=run()
            self.assertEqual((code,data["accepted"],data["reason"]),(2,False,"invalid_input"))

if __name__ == "__main__":
    unittest.main(verbosity=2)
