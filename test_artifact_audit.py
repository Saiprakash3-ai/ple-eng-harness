"""Actual read-only parser checks on synthetic local files, never PLE data."""
import json,subprocess,tempfile,unittest,zipfile,warnings
from pathlib import Path
import artifact_audit as a
class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def check(self,name,bytes_=None,status="basic_ok"):
        p=self.root/name
        if bytes_ is not None:p.write_bytes(bytes_)
        q=subprocess.run(a.command([str(p)]),shell=True,capture_output=True,text=True,timeout=15)
        self.assertEqual(q.returncode,0,q.stderr)
        row=json.loads(q.stdout)[0];self.assertEqual(row["status"],status,row)
        return p
    def test_missing(self):self.check("missing.py",status="review")
    def test_empty(self):self.check("empty.py",b"",status="review")
    def test_valid_python_does_not_execute(self):
        p=self.root/"side-effect"
        self.check("script.py",f"open({str(p)!r},'w').write('x')".encode())
        self.assertFalse(p.exists())
    def test_bad_python(self):self.check("wrong.py",b"x = (",status="review")
    def test_valid_json(self):self.check("ok.json",b'{"x":0}')
    def test_nonfinite_json(self):self.check("nan.json",b'{"x":NaN}',status="review")
    def test_malformed_csv(self):self.check("wrong.csv",b'a,b\n"no-close',status="review")
    def test_zip(self):
        p=self.root/"z.zip"
        with zipfile.ZipFile(p,"w") as z:z.writestr("a","b")
        self.check("z.zip")
    def test_malformed_xlsx(self):
        p=self.root/"z.xlsx"
        with zipfile.ZipFile(p,"w") as z:z.writestr("a","b")
        self.check("z.xlsx",status="review")
    def test_unknown_format(self):self.check("output.bin",b"x",status="unknown")
    def test_pdf_marker(self):self.check("false.pdf",b"x",status="review")
    def test_symlink_not_followed(self):
        target=self.root/"target.json";target.write_bytes(b'not json')
        p=self.root/"link.json";p.symlink_to(target)
        self.check("link.json",status="unknown")
    def test_quoted_path_never_executed(self):
        self.check("quote'$(touch x).json",b'{}')
        self.assertFalse((self.root/"x").exists())
    def test_bound_and_plan(self):
        paths,omitted=a.select_paths({"/tmp/plan":None,**{f"/work/f{i}":None for i in range(20)}},"/tmp/plan")
        self.assertEqual(len(paths),16);self.assertEqual(omitted,4);self.assertNotIn("/tmp/plan",paths)
    def test_report_identity(self):
        self.assertIn("identity mismatch",a.summarize({"exit_code":0,"output":'[{"path":"/different","status":"basic_ok","detail":"sample"}]'},["/expected"]))
    def test_nonzero_is_unknown(self):
        self.assertIn("unavailable",a.summarize({"exit_code":1,"output":"bad"},["/path"]))
    def test_csv_valid(self):self.check("ok.csv",b"a,b\n1,2\n")
    def test_csv_single_row(self):self.check("header.csv",b"a,b\n",status="review")
    def test_csv_ragged(self):self.check("ragged.csv",b"a,b\n1,2,3\n",status="review")
    def test_tsv_ragged(self):self.check("ragged.tsv",b"a\tb\n1\n",status="review")
    def office(self,name,body,status):
        with zipfile.ZipFile(self.root/name,"w") as z:
            z.writestr("[Content_Types].xml","<Types/>")
            z.writestr("xl/workbook.xml",body)
        self.check(name,status=status)
    def test_office_valid_xml(self):self.office("ok.xlsx","<workbook/>","basic_ok")
    def test_office_bad_core(self):self.office("bad.xlsx","<broken","review")
    def test_office_bounded(self):self.office("large.xlsx","x"*(1024*1024+1),"unknown")
    def test_duplicate_zip_members(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore",UserWarning)
            with zipfile.ZipFile(self.root/"dupe.zip","w") as z:
                z.writestr("a","a");z.writestr("a","b")
        self.check("dupe.zip",status="review")
    def test_manifest_normalized_dedup(self):
        self.assertEqual(a.parse_manifest('["solver.csv","./solver.csv","//tmp/report.pdf"]',"/work"),["/work/solver.csv","/tmp/report.pdf"])
    def test_manifest_invalid(self):
        for obj in [{"path":"a"},[1],["../a"],["//etc/shadow"],["/var/run/secrets/x"],["/proc/self"],["a\ny"],["x"*513],["x"]*65]:
            with self.subTest(obj=str(obj)[:80]):self.assertIsNone(a.parse_manifest(json.dumps(obj),"/work"))
    def test_manifest_priority_and_exclusion(self):
        paths,omitted=a.select_paths({f"/work/w{i}":None for i in range(20)},"/tmp/plan",["/tmp/plan","/tmp/meta","/work/solver.csv"],"/tmp/meta")
        self.assertEqual(paths[0],"/work/solver.csv")
        self.assertEqual((len(paths),omitted),(16,5))
        self.assertNotIn("/tmp/meta",paths)
if __name__=="__main__":unittest.main(verbosity=2)
