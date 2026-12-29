import copy
import hashlib
import io
import json
import unittest
import zipfile
from release_gate import assess, assess_batch, artifact_name

FLAGS = dict(free_verified=True, terms_cleared=True, independently_reviewed=True)


def pack(data):
    f = io.BytesIO()
    with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z:
        for name, payload in data.items():
            z.writestr(name, json.dumps(payload))
    return f.getvalue()


def fixture(reward=0.25, judge_used=True):
    model, judge = "gemini-3.8-flash", "gemini-3.5-flash-lite" if judge_used else None
    p = dict(repository="example/inert", task_id="synthetic-fixture",
             candidate_sha="a"*40, evaluator_sha="b"*40, dataset_revision="c"*40,
             workflow_sha="d"*40, config_sha256="e"*64,
             model=model, judge=judge, judge_used=judge_used, run_id=101, run_attempt=2)
    r = dict(repository={"full_name": p["repository"]}, id=101,
             run_attempt=2, head_sha=p["workflow_sha"], status="completed", conclusion="success")
    d = {"manifest.json": copy.deepcopy(p),
         "ci.json": dict(model=model, judge=judge, judge_used=judge_used),
         "results.json": dict(model="google-cloud/"+model, judge_model=judge,
                              score=reward, complete=True, tasks_revision=p["dataset_revision"],
                              unmeasured=[], tasks=[dict(id=p["task_id"], reward=reward, measured=True,
                                                          score=reward, kind="ok")]),
         "health.json": dict(healthy=True, agent=model, judge=judge, quota_blocked=None),
         "review.json": dict(task_id=p["task_id"], accepted=True)}
    a = dict(id=808, name=artifact_name(p), expired=False,
             workflow_run={"id": 101, "head_sha": p["workflow_sha"]})
    return p, r, a, d


def materialize(p, r, a, d):
    b = pack(d)
    a = {**a, "digest": "sha256:"+hashlib.sha256(b).hexdigest()}
    return p, r, a, b


class GateTests(unittest.TestCase):
    def run_fixture(self, p, r, a, d, **flags):
        return assess(*materialize(p,r,a,d), **(flags or FLAGS))

    def test_exact_positive(self):
        self.assertEqual(self.run_fixture(*fixture()), dict(accepted=True, measured=True, reward=.25, reasons=[]))

    def test_exact_measured_zero(self):
        self.assertEqual(self.run_fixture(*fixture(0)), dict(accepted=True, measured=True, reward=0, reasons=[]))

    def test_checks_only_no_invented_judge(self):
        self.assertTrue(self.run_fixture(*fixture(judge_used=False))["accepted"])

    def test_unmeasured_not_zero(self):
        p,r,a,d=fixture(0)
        d["results.json"]["tasks"][0].update(reward=None, measured=False, kind="not started")
        d["results.json"]["unmeasured"]=[p["task_id"]]
        x=self.run_fixture(p,r,a,d)
        self.assertFalse(x["accepted"]); self.assertFalse(x["measured"]); self.assertIsNone(x["reward"])

    def test_wrong_task_and_dataset(self):
        p,r,a,d=fixture()
        d["results.json"]["tasks"][0]["id"]="unrelated"
        d["results.json"]["tasks_revision"]="f"*40
        self.assertIn("result_task_or_dataset_mismatch", self.run_fixture(p,r,a,d)["reasons"])

    def test_missing_and_wrong_manifest_fields(self):
        for key in ("candidate_sha","evaluator_sha","dataset_revision","workflow_sha","config_sha256","run_attempt"):
            with self.subTest(key=key):
                p,r,a,d=fixture(); del d["manifest.json"][key]
                self.assertIn("manifest_identity_mismatch", self.run_fixture(p,r,a,d)["reasons"])
                d["manifest.json"][key]="wrong"
                self.assertFalse(self.run_fixture(p,r,a,d)["accepted"])

    def test_old_attempt_artifact(self):
        p,r,a,d=fixture()
        r["run_attempt"]=1; a["name"]=artifact_name({**p,"run_attempt":1})
        x=self.run_fixture(p,r,a,d)
        self.assertIn("run_attempt_mismatch_or_incomplete", x["reasons"])
        self.assertIn("artifact_attempt_identity_or_expiry", x["reasons"])

    def test_wrong_run_or_commit(self):
        p,r,a,d=fixture(); a["workflow_run"]["id"]=102; r["head_sha"]="f"*40
        x=self.run_fixture(p,r,a,d)
        self.assertIn("run_attempt_mismatch_or_incomplete",x["reasons"])
        self.assertIn("artifact_run_mismatch",x["reasons"])

    def test_digest_mismatch(self):
        p,r,a,b=materialize(*fixture()); a["digest"]="sha256:"+"f"*64
        self.assertIn("artifact_digest_mismatch", assess(p,r,a,b,**FLAGS)["reasons"])

    def test_expired_artifact(self):
        p,r,a,d=fixture(); a["expired"]=True
        self.assertFalse(self.run_fixture(p,r,a,d)["accepted"])

    def test_model_and_judge_mismatch(self):
        p,r,a,d=fixture(); d["ci.json"]["model"]="unapproved-model"; d["ci.json"]["judge"]="unapproved-judge"
        self.assertIn("configuration_mismatch", self.run_fixture(p,r,a,d)["reasons"])

    def test_quota_and_missing_health(self):
        p,r,a,d=fixture(); d["health.json"]={}
        self.assertIn("health_identity_missing", self.run_fixture(p,r,a,d)["reasons"])
        d["health.json"]={"healthy":True,"agent":p["model"],"judge":p["judge"],"quota_blocked":"daily_quota"}
        self.assertFalse(self.run_fixture(p,r,a,d)["accepted"])

    def test_unverified_permissions_and_review(self):
        p,r,a,d=fixture()
        x=self.run_fixture(p,r,a,d,free_verified=False,terms_cleared=False,independently_reviewed=False)
        self.assertIn("free_tier_unverified", x["reasons"]); self.assertIn("data_terms_unverified",x["reasons"])
        self.assertIn("review_unverified",x["reasons"])

    def test_unexpected_member(self):
        p,r,a,d=fixture(); d["unexpected.txt"]={}
        self.assertIn("invalid_safe_archive",self.run_fixture(p,r,a,d)["reasons"])

    def test_unexpected_json_fields(self):
        p,r,a,d=fixture(); d["results.json"]["extra"]="synthetic extra payload"
        self.assertIn("unsafe_metadata_schema",self.run_fixture(p,r,a,d)["reasons"])
        d["results.json"].pop("extra")
        d["results.json"]["tasks"][0]["extra"]="synthetic extra payload"
        self.assertIn("unsafe_result_row_schema",self.run_fixture(p,r,a,d)["reasons"])

    def test_oversized_bundle_and_member(self):
        p,r,a,d=fixture()
        d["review.json"]["extra"]="x"*65536
        self.assertIn("invalid_safe_archive",self.run_fixture(p,r,a,d)["reasons"])
        p,r,a,b=materialize(*fixture())
        self.assertIn("invalid_safe_archive",assess(p,r,a,b"x"*(1024*1024+1),**FLAGS)["reasons"])

    def test_duplicate_json_key(self):
        p,r,a,d=fixture()
        f=io.BytesIO()
        with zipfile.ZipFile(f,"w") as z:
            for n,obj in d.items():
                z.writestr(n,'{"accepted":false,"accepted":true}' if n=="review.json" else json.dumps(obj))
        b=f.getvalue(); a["digest"]="sha256:"+hashlib.sha256(b).hexdigest()
        self.assertIn("invalid_safe_archive",assess(p,r,a,b,**FLAGS)["reasons"])

    def test_repeated_cell_and_artifact_id(self):
        record=(*materialize(*fixture()),FLAGS)
        results=assess_batch([record,record])
        self.assertTrue(all(not x["accepted"] and "duplicate_experiment_cell" in x["reasons"]
                            and "duplicate_artifact_id" in x["reasons"] for x in results))

    def test_distinct_cell_reused_archive_id(self):
        one=(*materialize(*fixture()),FLAGS)
        p,r,a,d=fixture(judge_used=False)
        two=(*materialize(p,r,a,d),FLAGS)
        results=assess_batch([one,two])
        self.assertTrue(all("duplicate_artifact_id" in x["reasons"] for x in results))

    def test_aggregate_inconsistent_and_bool(self):
        p,r,a,d=fixture()
        d["results.json"]["score"]=True
        self.assertIn("aggregate_score_mismatch",self.run_fixture(p,r,a,d)["reasons"])

    def test_failed_run_not_acceptance(self):
        p,r,a,d=fixture(); r["conclusion"]="failure"
        self.assertIn("run_not_successful",self.run_fixture(p,r,a,d)["reasons"])

    def test_malformed_types_fail_closed(self):
        p,r,a,d=fixture(); p["model"]=["not-a-string"]
        self.assertFalse(self.run_fixture(p,r,a,d)["accepted"])
        p,r,a,d=fixture(); d["ci.json"]["model"]=[]
        self.assertIn("malformed_metadata",self.run_fixture(p,r,a,d)["reasons"])

if __name__=="__main__":
    unittest.main(verbosity=2)
