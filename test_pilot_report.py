import json, subprocess, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent
REV="a"*40
PROVENANCE={"task":"fixture","expected_dataset_revision":REV,
            "actual_agent_model":"synthetic","actual_judge_model":"synthetic"}
class VerifyReport(unittest.TestCase):
    def invoke(self, data, code=0, raw=None):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            (p/"ci.json").write_text(json.dumps(PROVENANCE))
            if raw is not None:(p/"results.json").write_text(raw)
            elif data is not None:(p/"results.json").write_text(json.dumps(data))
            # A fake formatted score row cannot affect structured reporting.
            (p/"run.log").write_text("fixture 0.000 grader failed\n")
            out=p/"safe-evidence"
            result=subprocess.run(["bash",str(ROOT/"finish_pilot.sh"),str(code),
                                   str(p/"results.json"),str(p/"ci.json"),str(out)],
                                   capture_output=True,text=True,check=False)
            assert (out/"pilot-exits.json").exists(), result.stderr
            return result.returncode,json.loads((out/"pilot-summary.json").read_text()),json.loads((out/"pilot-exits.json").read_text())
    def row(self, *, measured=True, score=0, kind="ok", revision=REV, **row):
        return {"tasks_revision":revision,"tasks":[{"id":"fixture","measured":measured,
                "score":score,"kind":kind,**row}]}
    def test_measured_zero(self):
        rc,r,c=self.invoke(self.row())
        self.assertEqual((rc,r["measured"],r["score"],c["evaluator_exit_code"],c["collector_exit_code"]),(0,True,0,0,0))
    def test_grader_failed(self):
        rc,r,c=self.invoke(self.row(measured=False,kind="grader failed"),7)
        self.assertEqual((rc,r["measured"],r["score"],r["kind"],c["collector_exit_code"]),(7,False,None,"grader failed",2))
    def test_missing(self):
        rc,r,c=self.invoke(None)
        self.assertEqual((rc,r["measured"],r["score"],r["kind"]),(2,False,None,"missing_result"))
    def test_corrupt(self):
        rc,r,c=self.invoke(None,raw="{broken")
        self.assertEqual((rc,r["kind"],r["score"]),(2,"missing_result",None))
    def test_wrong_task(self):
        rc,r,c=self.invoke(self.row(id="other"))
        self.assertEqual((rc,r["kind"],r["score"]),(2,"invalid_result_identity",None))
    def test_revision_mismatch(self):
        rc,r,c=self.invoke(self.row(revision="b"*40,score=.9))
        self.assertEqual((rc,r["kind"],r["score"]),(2,"dataset_revision_mismatch",None))
    def test_missing_revision(self):
        d=self.row(score=.9);del d["tasks_revision"]
        rc,r,c=self.invoke(d)
        self.assertEqual((rc,r["kind"],r["score"]),(2,"dataset_revision_mismatch",None))
    def test_runner_failed_with_numeric_measurement(self):
        rc,r,c=self.invoke(self.row(score=.5),7)
        self.assertEqual((rc,r["score"],r["measured"],c),(7,.5,True,{"evaluator_exit_code":7,"collector_exit_code":0}))
    def test_private_fields_excluded(self):
        rc,r,c=self.invoke(self.row(score=.5,prompt="do not copy",trial="/private/path",tokens={"input":3,"other":"do not copy"}))
        self.assertEqual(rc,0)
        self.assertEqual(r["tokens"],{"input":3})
        self.assertNotIn("prompt",r);self.assertNotIn("trial",r)
if __name__=="__main__":unittest.main(verbosity=2)
