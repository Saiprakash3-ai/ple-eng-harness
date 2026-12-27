import unittest
from measurement_status import classify

class StatusTests(unittest.TestCase):
    def setUp(self):
        self.s = {"task": "fixture", "kind": "ok", "measured": True, "score": 0}
        self.r = {"complete": True, "tasks": [{"id": "fixture", "kind": "ok", "measured": True, "score": 0}]}
    def call(self, rc=1, log="artifacts: none", collector=0):
        return classify(self.s, self.r, log, rc, collector)
    def test_measured_zero(self):
        self.assertEqual(self.call(rc=0)["status"], "measured_local_export_ok")
    def test_export_failure_separate(self):
        res = self.call()
        self.assertTrue(res["measurement_valid"])
        self.assertFalse(res["local_export_ok"])
    def test_rejected_artifacts(self):
        self.assertTrue(self.call(log="the server would refuse these artifacts (the REFUSED lines above)")["measurement_valid"])
    def test_unknown_exit(self):
        self.assertFalse(self.call(log="unrelated text")["measurement_valid"])
    def test_other_exit(self):
        self.assertFalse(self.call(rc=2)["measurement_valid"])
    def test_failed_collector(self):
        self.assertFalse(self.call(collector=2)["measurement_valid"])
    def test_unmeasured_zero(self):
        self.s["measured"] = False
        self.assertFalse(self.call()["measurement_valid"])
    def test_invalid_scores(self):
        for x in [None, True, -1, 2, float("nan")]:
            self.s["score"] = x
            self.assertFalse(self.call()["measurement_valid"])
    def test_incomplete_official_result(self):
        self.r["complete"] = False
        self.assertFalse(self.call()["measurement_valid"])
    def test_harness_outcome_can_have_real_grade(self):
        self.s["kind"] = self.r["tasks"][0]["kind"] = "harness"
        self.assertTrue(self.call(rc=0)["measurement_valid"])
    def test_task_identity(self):
        self.r["tasks"][0]["id"] = "other"
        self.assertFalse(self.call(rc=0)["measurement_valid"])
    def test_traceback_rejected(self):
        self.assertFalse(self.call(log="Traceback (most recent call last):\nartifacts: none")["measurement_valid"])
    def test_grade_failure_only_enum(self):
        self.s.update(kind="grader failed", measured=False, score=None)
        self.r["tasks"][0].update(kind="grader failed", status="grader failed: VerifierTimeoutError private detail")
        result = self.call()
        self.assertEqual(result["grader_category"], "timeout")
        self.assertFalse(result["measurement_valid"])
        self.assertNotIn("private detail", str(result))

if __name__ == "__main__":
    unittest.main()
