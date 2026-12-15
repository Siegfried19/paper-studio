"""The HTTP side: the guards, the paper list, an outline edit, a conflict."""
import http.client
import json
import os
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path


class ServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        os.environ["PAPER_STUDIO_HOME"] = str(Path(cls.tmp.name) / "home")
        import server  # after PAPER_STUDIO_HOME is set
        cls.server_mod = server
        cls.paper = Path(cls.tmp.name) / "paper"
        (cls.paper / "zh").mkdir(parents=True)
        (cls.paper / "zh/outline.md").write_text("# The Title\n\n## Part\n\nText.\n", encoding="utf-8")
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls.port = cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        os.environ.pop("PAPER_STUDIO_HOME", None)
        cls.tmp.cleanup()

    def req(self, method, path, body=None, host=None, origin="self"):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        headers = {"Host": host or f"127.0.0.1:{self.port}"}
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        if origin == "self":
            headers["Origin"] = f"http://127.0.0.1:{self.port}"
        elif origin:
            headers["Origin"] = origin
        c.request(method, path, body=data, headers=headers)
        r = c.getresponse()
        out = r.status, json.loads(r.read() or b"null") if r.getheader("Content-Type", "").startswith("application/json") else None
        c.close()
        return out

    def test_1_guards(self):
        self.assertEqual(self.req("GET", "/api/papers", host="evil.example")[0], 403)
        self.assertEqual(self.req("POST", "/api/papers", {"path": "/"}, origin="http://evil.example")[0], 403)
        self.assertEqual(self.req("POST", "/api/papers", {"path": "/"}, origin=None)[0], 403)

    def test_2_add_and_edit(self):
        st, p = self.req("POST", "/api/papers", {"path": str(self.paper)})
        self.assertEqual(st, 200)
        self.assertEqual(p["title"], "The Title")
        st, d = self.req("GET", f"/api/p/{p['id']}/md?file=zh/outline.md")
        self.assertEqual(st, 200)
        para = [b for b in d["blocks"] if b["type"] == "p"][0]
        st, r = self.req("POST", f"/api/p/{p['id']}/op", {"op": "replace_lines", "file": "zh/outline.md",
                                                          "version": d["version"], "start": para["start"],
                                                          "end": para["end"], "text": "New text."})
        self.assertEqual(st, 200)
        self.assertIn("New text.", (self.paper / "zh/outline.md").read_text(encoding="utf-8"))
        # the same base version again is now stale
        st, r = self.req("POST", f"/api/p/{p['id']}/op", {"op": "replace_lines", "file": "zh/outline.md",
                                                          "version": d["version"], "start": 0, "end": 1, "text": "# X"})
        self.assertEqual(st, 409)
        self.assertEqual(r["error"], "conflict")
        # files outside the paper are refused
        st, _ = self.req("GET", f"/api/p/{p['id']}/md?file=../../etc/passwd")
        self.assertEqual(st, 400)
        st, v = self.req("GET", f"/api/p/{p['id']}/versions")
        self.assertIn("zh/outline.md", v)

    def test_3_static(self):
        st, _ = self.req("GET", "/")
        self.assertEqual(st, 200)
        st, _ = self.req("GET", "/../server.py")
        self.assertEqual(st, 404)


if __name__ == "__main__":
    unittest.main()
