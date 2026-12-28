import copy
import unittest
from provenance_guard import historical, validate_sweep


class TestProvenance(unittest.TestCase):
    def setUp(self):
        self.expected = [f"synthetic-{i}" for i in range(29)]
        self.identity = dict(entry_commit="1"*40, kit_commit="2"*40,
                             declared_model="google-cloud/example",
                             actual_agent_model="proxy-model", actual_judge_model="proxy-judge",
                             judge_label="example", round="A")
        self.dossiers = [(dict(self.identity, task=task),
                          dict(model=self.identity["declared_model"], judge_model="example",
                               no_export=True, complete=True, unmeasured=[],
                               tasks_repo="synthetic", tasks_revision="4"*40,
                               tasks=[dict(id=task, score=.5, measured=True, kind="ok", status="ok")]))
                         for task in self.expected]

    def check(self):
        return validate_sweep(self.expected, self.dossiers, self.identity)

    def test_complete_but_not_official(self):
        r = self.check()
        self.assertTrue(r["complete_clean_sweep"])
        self.assertEqual(r["mean"], .5)
        self.assertFalse(r["exact_agent_model_label"])
        self.assertFalse(r["submission_authorized"])

    def test_missing(self):
        self.dossiers.pop()
        self.assertIsNone(self.check()["mean"])

    def test_duplicate(self):
        self.dossiers[-1] = self.dossiers[0]
        self.assertFalse(self.check()["complete_clean_sweep"])

    def test_mixed_model(self):
        self.dossiers[0][0]["actual_agent_model"] = "another"
        self.assertIsNone(self.check()["mean"])

    def test_mixed_commit(self):
        self.dossiers[0][0]["entry_commit"] = "3"*40
        self.assertIsNone(self.check()["mean"])

    def test_unmeasured(self):
        self.dossiers[0][1]["tasks"][0]["measured"] = False
        self.assertIsNone(self.check()["mean"])

    def test_agent_error(self):
        self.dossiers[0][1]["tasks"][0]["kind"] = "harness"
        self.assertIsNone(self.check()["mean"])

    def test_invalid_numeric(self):
        self.dossiers[0][1]["tasks"][0]["score"] = float("nan")
        self.assertIsNone(self.check()["mean"])

    def test_replay_rejected(self):
        self.dossiers[0][1]["artifacts"] = True
        self.assertIsNone(self.check()["mean"])

    def test_mixed_dataset(self):
        self.dossiers[0][1]["tasks_revision"] = "5"*40
        self.assertIsNone(self.check()["mean"])

    def test_history(self):
        r = historical({"tasks": {"a": {"tree":"1","reward":1,"ended":"ok"},
                                  "b": {"tree":"2","reward":0,"ended":"failure"}}})
        self.assertTrue(r["mixed_tree"])
        self.assertEqual(len(r["groups"]), 2)


if __name__ == "__main__":
    unittest.main()
