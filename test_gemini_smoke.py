import io
import json
import unittest
import urllib.error
from gemini_smoke import ENDPOINT, MODEL, run

class Fake:
    def __init__(self, result=None, status=None):
        self.result = result
        self.status = status
        self.calls = 0
    def open(self, request, timeout):
        self.calls += 1
        assert request.full_url == ENDPOINT
        assert request.get_header("Authorization") == "Bearer synthetic-fake-key"
        payload = json.loads(request.data)
        assert payload["model"] == MODEL
        assert "Synthetic fixture only" in payload["messages"][0]["content"]
        if self.status:
            raise urllib.error.HTTPError(ENDPOINT,self.status,"secret error text",{},None)
        return io.BytesIO(json.dumps(self.result).encode())

class TestSmoke(unittest.TestCase):
    def test_no_free_confirm(self):
        f = Fake()
        self.assertEqual(run("synthetic-fake-key","false",f)["status"],"free_tier_not_confirmed")
        self.assertEqual(f.calls,0)
    def test_no_key(self):
        f=Fake()
        self.assertEqual(run(None,"true",f)["status"],"missing_secret")
        self.assertEqual(f.calls,0)
    def test_pass(self):
        f=Fake({"choices":[{"message":{"content":json.dumps({"label":"pass","reason":"fixture"})}}]})
        self.assertTrue(run("synthetic-fake-key","true",f)["success"])
        self.assertEqual(f.calls,1)
    def test_quota_stop(self):
        f=Fake(status=429)
        r=run("synthetic-fake-key","true",f)
        self.assertEqual(r["status"],"quota_or_rate_limit")
        self.assertEqual(f.calls,1)
        self.assertNotIn("secret",json.dumps(r))
    def test_auth_stop(self):
        r=run("synthetic-fake-key","true",Fake(status=401))
        self.assertEqual(r["status"],"authentication")
        self.assertFalse(r["success"])
    def test_bad_json(self):
        r=run("synthetic-fake-key","true",Fake({"choices":[{"message":{"content":"not json"}}]}))
        self.assertEqual(r["status"],"invalid_structured_response")

if __name__ == "__main__":
    unittest.main()
