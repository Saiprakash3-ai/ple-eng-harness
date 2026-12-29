import copy
import hashlib
import io
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import zipfile
from unittest.mock import patch

from receipt_packager import InvalidMetadata, MAX_INPUT, main, pack_receipt, parse_metadata, receipt_members, emit_directory
from release_gate import FILES, assess
from test_release_gate import fixture, FLAGS

def metadata(reward=0.25, judge_used=True):
    p, run, artifact, data = fixture(reward, judge_used)
    s = data["results.json"]
    row = s["tasks"][0]
    d = dict(plan=p, ci=data["ci.json"], result=dict(
        id=row["id"], tasks_revision=s["tasks_revision"], model=s["model"],
        judge_model=s["judge_model"], reward=row["reward"], measured=row["measured"],
        kind=row["kind"], complete=s["complete"]), health=data["health.json"],
        review=data["review.json"])
    return d, run, artifact

def check(meta, run, artifact):
    bundle = pack_receipt(meta)
    a = dict(artifact, digest="sha256:" + hashlib.sha256(bundle).hexdigest())
    return assess(meta["plan"], run, a, bundle, **FLAGS)

class PackagerTests(unittest.TestCase):
    def test_exact_output_and_determinism(self):
        d, run, a = metadata()
        b = pack_receipt(d)
        self.assertEqual(b, pack_receipt(copy.deepcopy(d)))
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            self.assertEqual(set(z.namelist()), FILES)
            self.assertEqual(len(z.namelist()), 5)
            self.assertTrue(all(len(n.split("/")) == 1 for n in z.namelist()))
            self.assertNotIn(b"secret", b)
        self.assertTrue(check(d, run, a)["accepted"])

    def test_direct_members_match_zip(self):
        d, _, _ = metadata()
        expected = receipt_members(d)
        with zipfile.ZipFile(io.BytesIO(pack_receipt(d))) as z:
            self.assertEqual(expected, {n: z.read(n) for n in z.namelist()})

    def test_directory_exclusive_and_schema(self):
        d, _, _ = metadata()
        with TemporaryDirectory() as tmp:
            dest = Path(tmp) / "safe-receipt"
            emit_directory(d, dest)
            self.assertEqual({f.name: f.read_bytes() for f in dest.iterdir()}, receipt_members(d))
            with self.assertRaises(FileExistsError):
                emit_directory(d, dest)
            bad = copy.deepcopy(d)
            bad["result"]["unexpected"] = "raw"
            new = Path(tmp) / "rejected"
            with self.assertRaises(InvalidMetadata):
                emit_directory(bad, new)
            self.assertFalse(new.exists())

    def test_measured_zero(self):
        self.assertEqual(check(*metadata(0)), dict(accepted=True, measured=True, reward=0, reasons=[]))

    def test_no_judge(self):
        self.assertTrue(check(*metadata(judge_used=False))["accepted"])

    def test_unmeasured_not_zero(self):
        d, run, a = metadata()
        d["result"].update(reward=None, measured=False, kind="not started", complete=False)
        x = check(d, run, a)
        self.assertEqual((x["accepted"], x["measured"], x["reward"]), (False, False, None))

    def test_measured_failure_not_success(self):
        d, run, a = metadata()
        d["result"]["kind"] = "error"
        x = check(d, run, a)
        self.assertFalse(x["accepted"])
        self.assertTrue(x["measured"])

    def test_unknown_keys_rejected_in_each_section(self):
        for name in ("plan", "ci", "result", "health", "review"):
            with self.subTest(name=name):
                d, _, _ = metadata()
                d[name]["raw"] = "secret data"
                with self.assertRaises(InvalidMetadata):
                    pack_receipt(d)

    def test_unknown_top_level_key(self):
        d, _, _ = metadata()
        d["raw"] = {"f": "arbitrary"}
        with self.assertRaises(InvalidMetadata):
            pack_receipt(d)

    def test_slug_and_length_bound(self):
        for task in ("../path", "task\n", "a"*129, "secret arbitrary text"):
            with self.subTest(task=task[:20]):
                d, _, _ = metadata()
                d["plan"]["task_id"] = d["result"]["id"] = d["review"]["task_id"] = task
                with self.assertRaises(InvalidMetadata):
                    pack_receipt(d)

    def test_id_and_types(self):
        for bad in (True, -1, 0, 2**63, "42"):
            with self.subTest(bad=bad):
                d, _, _ = metadata()
                d["plan"]["run_id"] = bad
                with self.assertRaises(InvalidMetadata):
                    pack_receipt(d)

    def test_forged_separate_observations(self):
        for section, field, value in (("ci","model","gemini-3.5-flash-lite"),
                                      ("result","tasks_revision","f"*40),
                                      ("result","model","fake"),
                                      ("health","agent","unrelated"),
                                      ("review","task_id","other"),
                                      ("review","accepted",1)):
            with self.subTest(section=section,field=field):
                d, _, _ = metadata()
                d[section][field] = value
                with self.assertRaises(InvalidMetadata):
                    pack_receipt(d)

    def test_invalid_reward(self):
        for bad in (True, "0.2", -1, 2, float("nan"), float("inf"), 10**400):
            with self.subTest(bad=bad):
                d, _, _ = metadata()
                d["result"]["reward"] = bad
                with self.assertRaises(InvalidMetadata):
                    pack_receipt(d)

    def test_quota_and_inconsistent_success(self):
        for q in ("daily_quota", "unknown raw error text", [], {}):
            with self.subTest(q=q):
                d, _, _ = metadata()
                d["health"]["quota_blocked"] = q
                with self.assertRaises(InvalidMetadata):
                    pack_receipt(d)

    def test_duplicate_json_and_invalid_encoding(self):
        for raw in (b'{"outer":{"x":1,"x":2}}', b'{"x":NaN}', b'\xff', b'x',
                    b'x'*(MAX_INPUT+1), b'['*10000):
            with self.assertRaises(InvalidMetadata):
                parse_metadata(raw)

    def run_cli(self, raw):
        class Stream:
            def __init__(self, contents=b""):
                self.buffer = io.BytesIO(contents)
        inp, out, err = Stream(raw), Stream(), io.StringIO()
        with patch.object(sys, "stdin", inp), patch.object(sys, "stdout", out), patch.object(sys, "stderr", err):
            code = main([])
        return code, out.buffer.getvalue(), err.getvalue()

    def test_cli_exact_bundle(self):
        d, _, _ = metadata()
        code, bundle, err = self.run_cli(json.dumps(d).encode())
        self.assertEqual((code, bundle, err), (0, pack_receipt(d), ""))

    def test_cli_reject_without_payload_or_partial_zip(self):
        code, bundle, err = self.run_cli(b'{"secret":"untrusted credential"}')
        self.assertEqual((code, bundle), (2, b""))
        self.assertNotIn("credential", err)

if __name__ == "__main__":
    unittest.main(verbosity=2)
