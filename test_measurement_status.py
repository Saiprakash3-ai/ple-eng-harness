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

    def test_export_categories(self):
        cases = {
            "its deliverables were not copied out of the task container (no capture.json)": "capture_missing",
            "its capture.json cannot be read": "capture_invalid",
            "copying its deliverables out failed: PRIVATE FILE": "capture_copy_failed",
            "its capture lacks PRIVATE FILE": "capture_file_missing",
            "it has no measured result in this run": "no_measured_trial",
            "new unrecognized reason with PRIVATE FILE": "unknown_export_failure",
        }
        for reason, expected in cases.items():
            with self.subTest(expected=expected):
                got=self.call(log="artifacts: none\n  fixture: not exported, "+reason)
                self.assertEqual(got["export_category"], expected)
                self.assertTrue(got["measurement_valid"])
                self.assertNotIn("PRIVATE FILE", str(got))
    def test_export_local_write_diagnostics(self):
        for text, category in [
            ("OSError: [Errno 28] No space left on device: PRIVATE FILE", "local_disk_full"),
            ("PermissionError: PRIVATE FILE", "local_write_permission"),
            ("OSError: PRIVATE FILE", "local_write_failed"),
        ]:
            self.assertEqual(self.call(log="the run's artifacts could not be written: "+text)["export_category"], category)
    def test_export_specific_review_unusable(self):
        self.assertEqual(self.call(log="fixture would count 0 on the server (see above)")["export_category"],"local_review_unusable")
        self.assertEqual(self.call(log="other would count 0 on the server (see above)")["export_category"],"unknown_export_failure")
    def test_export_refused(self):
        self.assertEqual(self.call(log="the server would refuse these artifacts (the REFUSED lines above)")["export_category"],"local_review_refused")
    def test_export_other_task_not_attributed(self):
        self.assertEqual(self.call(log="artifacts: none\n  other: not exported, its capture lacks PRIVATE FILE")["export_category"],"unknown_export_failure")
    def test_export_multiple(self):
        self.assertEqual(self.call(log="artifacts: none\n  fixture: not exported, its capture lacks PRIVATE FILE\nthe server would refuse these artifacts (the REFUSED lines above)")["export_category"],"multiple_export_failures")
    def test_export_success_not_failure(self):
        self.assertEqual(self.call(rc=0)["export_category"],"not_export_failure")
    def test_unknown_exit_not_misclassified(self):
        self.assertEqual(self.call(log="  fixture: not exported, its capture lacks PRIVATE FILE")["export_category"],"not_export_failure")
if __name__ == "__main__":
    unittest.main()
