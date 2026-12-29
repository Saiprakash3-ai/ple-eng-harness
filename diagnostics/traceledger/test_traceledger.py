import copy
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from traceledger import SCOPE, canonical, sha, snapshot_requirements, reconcile, naive_numeric_only, main

def fixture():
    rows = [
        dict(id="room", formula="room_rectangular_area",
             inputs={"length":{"value":"500","unit":"cm"},
                     "width":{"value":"4","unit":"m"}},
             output_unit="m2", absolute_tolerance="0.01"),
        dict(id="wall", formula="wall_rectangular_coverage",
             inputs={"length":{"value":"4","unit":"m"},
                     "height":{"value":"2500","unit":"mm"},
                     "fraction":{"value":"0.5","unit":"ratio"}},
             output_unit="m2", absolute_tolerance="0.001"),
        dict(id="storage", formula="nonhazardous_rectangular_storage_volume",
             inputs={"length":{"value":"2","unit":"m"},
                     "width":{"value":"100","unit":"cm"},
                     "height":{"value":"500","unit":"mm"}},
             output_unit="m3", absolute_tolerance="0.001"),
    ]
    src = {"scope":SCOPE, "requirements":rows}
    fixed = ["20", "5", "1"]
    ev = {"scope":SCOPE, "snapshot_sha256":sha(canonical(src)),
          "rows":[{"id":r["id"], "formula":r["formula"], "unit":r["output_unit"],
                   "value":v,"source_sha256":sha(canonical(r))}
                  for r,v in zip(rows,fixed)]}
    return src, ev

def cases():
    scenarios = []
    def case(name, valid, mutate):
        s,e=fixture(); mutate(s,e)
        scenarios.append((name, valid, canonical(s),canonical(e)))
    case("exact", True, lambda s,e: None)
    case("rounding_within_tolerance", True,
         lambda s,e:e["rows"][0].update(value="20.009"))
    case("reordered_evidence", True, lambda s,e:e["rows"].reverse())
    case("unit_substitution", False, lambda s,e:e["rows"][0].update(unit="cm2"))
    case("source_change_same_numeric_area", False,
         lambda s,e:s["requirements"][0]["inputs"].update(
             length={"value":"400","unit":"cm"},width={"value":"5","unit":"m"}))
    case("missing_source_trace", False, lambda s,e:e["rows"][0].pop("source_sha256"))
    case("wrong_values", False, lambda s,e:e["rows"][1].update(value="5.1"))
    case("duplicate_requirement_evidence", False,
         lambda s,e:e["rows"].append(copy.deepcopy(e["rows"][0])))
    case("unexpected_requirement", False, lambda s,e:e["rows"].append(dict(e["rows"][0],id="extra")))
    case("missing_requirement", False, lambda s,e:e["rows"].pop())
    case("wrong_formula", False, lambda s,e:e["rows"][2].update(formula="room_rectangular_area"))
    case("wrong_digest", False, lambda s,e:e["rows"][0].update(source_sha256="0"*64))
    case("missing_snapshot_trace", False, lambda s,e:e.pop("snapshot_sha256"))
    case("unrecognized_metadata", False, lambda s,e:e["rows"][0].update(note="untrusted"))
    case("invalid_numeric_type", False, lambda s,e:e["rows"][0].update(value=20))
    case("outside_tolerance", False, lambda s,e:e["rows"][0].update(value="20.0101"))
    case("bad_unit_in_source", False,
         lambda s,e:s["requirements"][0]["inputs"]["length"].update(unit="m3"))
    case("duplicate_requirement_source", False,
         lambda s,e:s["requirements"].append(copy.deepcopy(s["requirements"][0])))
    return scenarios

def metrics():
    result={k:{metric:0 for metric in ("TP","FP","TN","FN")} for k in ("naive","traceledger")}
    for _, truth, s,e in cases():
        for name, accepted in (("naive",naive_numeric_only(s,e)),
                               ("traceledger",reconcile(s,e)["accepted"])):
            key=("TP" if truth else "FP") if accepted else ("FN" if truth else "TN")
            result[name][key]+=1
    return result

class TraceTests(unittest.TestCase):
    def test_all_synthetic_cases(self):
        for name, expected, s,e in cases():
            with self.subTest(name=name):
                result=reconcile(s,e)
                self.assertEqual(result["accepted"], expected)
                self.assertEqual(result["verified_requirements"],3 if expected else 0)

    def test_exact_independent_quantities(self):
        s,e=fixture(); reqs,_=snapshot_requirements(canonical(s))
        self.assertEqual([r.expected for r in reqs],[20,5,1])
        s["requirements"][2]["inputs"]["height"]["value"]="1000"
        reqs,_=snapshot_requirements(canonical(s))
        self.assertEqual([r.expected for r in reqs],[20,5,2])
        self.assertFalse(reconcile(canonical(s),canonical(e))["accepted"])

    def test_confusion_matrix(self):
        self.assertEqual(metrics(), {
            "naive":{"TP":3,"FP":9,"TN":6,"FN":0},
            "traceledger":{"TP":3,"FP":0,"TN":15,"FN":0},
        })

    def test_duplicate_json_key(self):
        s,e=fixture()
        raw=canonical(e).replace(b'"scope":',b'"scope":"ignored","scope":',1)
        self.assertFalse(reconcile(canonical(s),raw)["accepted"])

    def test_unsupported_formula_and_tolerance(self):
        s,e=fixture(); s["requirements"][0]["formula"]="arbitrary"
        self.assertFalse(reconcile(canonical(s),canonical(e))["accepted"])
        s,e=fixture(); s["requirements"][0]["absolute_tolerance"]="100"
        e["snapshot_sha256"]=sha(canonical(s))
        self.assertFalse(reconcile(canonical(s),canonical(e))["accepted"])

    def test_cli_success_failure(self):
        s,e=fixture()
        for valid in [True,False]:
            out=io.StringIO()
            ev=copy.deepcopy(e)
            if not valid: ev["rows"][0]["unit"]="cm2"
            with patch("traceledger.read_bounded", side_effect=[canonical(s),canonical(ev)]), redirect_stdout(out):
                code=main(["independent.json","candidate.json"])
            self.assertEqual(code,0 if valid else 2)
            self.assertEqual(json.loads(out.getvalue())["accepted"],valid)

if __name__=="__main__":
    unittest.main(verbosity=2)
