"""Second independently constructed synthetic fixture set, not PLE data."""
import copy
from decimal import Decimal
from fractions import Fraction
from functools import reduce
from operator import mul
import unittest
from traceledger import SCOPE, canonical, sha, reconcile

# Independent rational oracle; values calculated explicitly as integer ratios.
def q(value, unit):
    return {"value": value, "unit": unit}

def row(name, formula, inputs, unit, tolerance="0"):
    return {"id":name,"formula":formula,"inputs":inputs,
            "output_unit":unit,"absolute_tolerance":tolerance}

def oracle(req):
    scale = {"m":Fraction(1), "cm":Fraction(1,100), "mm":Fraction(1,1000), "ratio":Fraction(1)}
    out_scale = {"m2":1,"cm2":10000,"mm2":1000000,"m3":1,"cm3":1000000,"mm3":1000000000}
    return reduce(mul,(Fraction(v["value"])*scale[v["unit"]] for v in req["inputs"].values()),Fraction(1))*out_scale[req["output_unit"]]

def terminating(value):
    # Multiply exact rational by 10 until integer; no Decimal implementation used.
    n,d=value.numerator,value.denominator
    k=0
    while n%d:
        n*=10; k+=1
        assert k<=36
    digits=str(n//d).zfill(k+1)
    return digits[:-k]+"."+digits[-k:] if k else digits

def fixtures():
    area="room_rectangular_area"
    coverage="wall_rectangular_coverage"
    box="nonhazardous_rectangular_storage_volume"
    return [
        row("exact-box",box,{"length":q("0.1234","m"),"width":q("0.2345","m"),"height":q("0.3456","m")},"m3"),
        row("min-box",box,{"length":q("0.000000001","mm"),"width":q("0.000000001","mm"),"height":q("0.000000001","mm")},"m3"),
        row("max-box",box,{"length":q("100000","m"),"width":q("100000","m"),"height":q("100000","m")},"mm3"),
        row("mixed-area",area,{"length":q("33.123456789","cm"),"width":q("0.456789123","m")},"cm2"),
        row("wall-fraction",coverage,{"length":q("1505.123456789","mm"),"height":q("2345.987654321","mm"),"fraction":q("0.123456789","ratio")},"m2"),
        row("empty-coverage",coverage,{"length":q("2","m"),"height":q("3","m"),"fraction":q("0","ratio")},"m2"),
        row("tolerance-edge",area,{"length":q("4","m"),"width":q("2.5","m")},"m2","0.01"),
    ]

def document(rows):
    s={"scope":SCOPE,"requirements":rows}
    e={"scope":SCOPE,"snapshot_sha256":sha(canonical(s)),"rows":[
        {"id":r["id"],"formula":r["formula"],"unit":r["output_unit"],
         "value":terminating(oracle(r)),"source_sha256":sha(canonical(r))} for r in rows]}
    return s,e

def strong_control(s,e):
    """Practical comparator for this fixture set: independent arithmetic,
    exact IDs/units/formulas and numerical tolerance, but no source hashes."""
    try:
        ids=[r["id"] for r in s["requirements"]]
        evidence=[r["id"] for r in e["rows"]]
        if len(set(ids))!=len(ids) or len(set(evidence))!=len(evidence) or set(ids)!=set(evidence):
            return False
        by_id={r["id"]:r for r in e["rows"]}
        return all(by_id[r["id"]]["unit"]==r["output_unit"] and
                   by_id[r["id"]]["formula"]==r["formula"] and
                   abs(Fraction(by_id[r["id"]]["value"])-oracle(r)) <= Fraction(r["absolute_tolerance"])
                   for r in s["requirements"])
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return False

def cases():
    result=[]
    for req in fixtures():
        s,e=document([req]); result.append((req["id"],True,s,e))
    s,e=document([fixtures()[-1]]); e["rows"][0]["value"]="10.01"
    result.append(("inside-edge",True,s,e))
    def corrupt(name, fn, which=0):
        s,e=document([fixtures()[which]]); fn(s,e); result.append((name,False,s,e))
    corrupt("rounded-zero-tolerance",lambda s,e:e["rows"][0].update(value="0.010000731"))
    corrupt("wrong-unit",lambda s,e:e["rows"][0].update(unit="cm3"))
    corrupt("missing-source-hash",lambda s,e:e["rows"][0].pop("source_sha256"))
    corrupt("changed-source-hash",lambda s,e:e["rows"][0].update(source_sha256="0"*64))
    corrupt("missing-snapshot-hash",lambda s,e:e.pop("snapshot_sha256"))
    corrupt("changed-snapshot-hash",lambda s,e:e.update(snapshot_sha256="0"*64))
    corrupt("same-area-changed-input",lambda s,e:s["requirements"][0]["inputs"].update(length=q("5","m"),width=q("2","m")),6)
    corrupt("outside-tolerance",lambda s,e:e["rows"][0].update(value="10.0101"),6)
    corrupt("duplicate",lambda s,e:e["rows"].append(copy.deepcopy(e["rows"][0])))
    corrupt("missing",lambda s,e:e["rows"].clear())
    corrupt("unexpected",lambda s,e:e["rows"].append(dict(e["rows"][0],id="other")))
    return result

def metrics():
    counts={k:dict(TP=0,FP=0,TN=0,FN=0) for k in ("strong_control","traceledger")}
    for _,truth,s,e in cases():
        for model,a in (("strong_control",strong_control(s,e)),("traceledger",reconcile(canonical(s),canonical(e))["accepted"])):
            counts[model][("TP" if truth else "FP") if a else ("FN" if truth else "TN")]+=1
    return counts

class PrecisionContract(unittest.TestCase):
    def test_exact_oracle_outputs(self):
        rs=fixtures()
        self.assertEqual(terminating(oracle(rs[0])),"0.01000073088")
        self.assertEqual(terminating(oracle(rs[1])),"0."+"0"*35+"1")
        self.assertEqual(terminating(oracle(rs[2])),"1"+"0"*24)
    def test_all_independent_fixtures(self):
        for name,truth,s,e in cases():
            with self.subTest(name=name):
                self.assertEqual(reconcile(canonical(s),canonical(e))["accepted"],truth)
    def test_output_grammar_bounded(self):
        for v in ["1"+"0"*25,"0."+"1"*37,"1e-20","+1","-1","00.1"]:
            s,e=document([fixtures()[0]]); e["rows"][0]["value"]=v
            with self.subTest(v=v):
                self.assertEqual(reconcile(canonical(s),canonical(e))["reason"],"numeric_type")
    def test_unchanged_input_grammar(self):
        s,e=document([fixtures()[0]])
        s["requirements"][0]["inputs"]["length"]["value"]="0.1234567891"
        self.assertEqual(reconcile(canonical(s),canonical(e))["reason"],"numeric_type")
    def test_stronger_control_confusion_matrix(self):
        self.assertEqual(metrics(),{
            "strong_control":dict(TP=8,FP=5,TN=6,FN=0),
            "traceledger":dict(TP=8,FP=0,TN=11,FN=0)})

if __name__=="__main__":
    unittest.main(verbosity=2)
