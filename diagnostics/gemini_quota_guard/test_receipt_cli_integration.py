"""Exercise the actual packager CLI on inert synthetic metadata only."""
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import zipfile

from release_gate import FILES
from test_receipt_packager import metadata

SCRIPT = Path(__file__).with_name("receipt_packager.py")

def invoke(raw, *args):
    return subprocess.run([sys.executable, "-B", str(SCRIPT), *map(str, args)],
                          input=raw, capture_output=True, timeout=15)

class ActualCLI(unittest.TestCase):
    def setUp(self):
        self.raw = json.dumps(metadata()[0]).encode()

    def test_fresh_directory_contains_only_expected_regular_files(self):
        with TemporaryDirectory() as tmp:
            dest = Path(tmp) / "receipt"
            result = invoke(self.raw, "--directory", dest)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"", b""))
            self.assertEqual({p.name for p in dest.iterdir()}, FILES)
            self.assertTrue(all(p.is_file() and not p.is_symlink() for p in dest.iterdir()))

    def test_zip_has_exact_same_bytes_as_directory(self):
        with TemporaryDirectory() as tmp:
            dest = Path(tmp) / "receipt"
            self.assertEqual(invoke(self.raw, "--directory", dest).returncode, 0)
            zipped = invoke(self.raw)
            self.assertEqual((zipped.returncode, zipped.stderr), (0, b""))
            with zipfile.ZipFile(io.BytesIO(zipped.stdout)) as archive:
                self.assertEqual(len(archive.namelist()), 5)
                self.assertEqual({name: archive.read(name) for name in archive.namelist()},
                                 {p.name: p.read_bytes() for p in dest.iterdir()})

    def test_rejection_creates_no_output_and_does_not_echo_input(self):
        with TemporaryDirectory() as tmp:
            dest = Path(tmp) / "rejected"
            result = invoke(b'{"untrusted":"synthetic private text"}', "--directory", dest)
            self.assertEqual((result.returncode, result.stdout), (2, b""))
            self.assertNotIn(b"private text", result.stderr)
            self.assertFalse(dest.exists())

if __name__ == "__main__":
    unittest.main(verbosity=2)
