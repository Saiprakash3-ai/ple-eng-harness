import unittest
from task_gate import gate

def fixture():
    return "\n".join(f"- id: fixture-{i}\n  grading: {['checks','rubric','checks-judge'][i%3]}" for i in range(29))

class TestGate(unittest.TestCase):
    def test_local_checks(self):
        self.assertTrue(gate(fixture(),"fixture-0","local-qwen",True)["cloud_disabled"])
    def test_rubric(self):
        with self.assertRaises(AssertionError): gate(fixture(),"fixture-1","local-qwen",True)
    def test_hybrid(self):
        with self.assertRaises(AssertionError): gate(fixture(),"fixture-2","local-qwen",True)
    def test_cloud_backend(self):
        with self.assertRaises(AssertionError): gate(fixture(),"fixture-0","gemini",True)
    def test_incomplete_manifest(self):
        with self.assertRaises(AssertionError): gate(fixture().split("- id: fixture-28")[0],"fixture-0","local-qwen",True)
    def test_duplicate_id(self):
        with self.assertRaises(AssertionError): gate(fixture().replace("fixture-28","fixture-0"),"fixture-0","local-qwen",True)
    def test_unknown_task(self):
        with self.assertRaises(AssertionError): gate(fixture(),"missing","local-qwen",True)
    def test_normal_cloud_route(self):
        self.assertFalse(gate(fixture(),"fixture-1","gemini",False)["cloud_disabled"])

if __name__=="__main__": unittest.main(verbosity=2)
