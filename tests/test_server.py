"""The HTTP side: the guards, the paper list, an outline edit, a conflict; and a paper folder that keeps
the copy of the Overleaf project in a subfolder, with the Chinese and the notes beside it."""
import http.client
import json
import os
import subprocess
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path


def git(cwd, *args):
    return subprocess.run(["git", "-c", "user.name=T", "-c", "user.email=t@t", *args], cwd=cwd,
                          check=True, capture_output=True, text=True).stdout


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

    def _paper_with_subfolder(self, name):
        paper = Path(self.tmp.name) / name
        (paper / "zh").mkdir(parents=True)
        (paper / "zh/outline.md").write_text("# Two\n", encoding="utf-8")
        (paper / "notes/survey").mkdir(parents=True)
        (paper / "notes/claims.md").write_text("# What to show\n\n| a | b |\n| --- | --- |\n| 1 | 2 |\n", encoding="utf-8")
        (paper / "notes/survey/one.md").write_text("no heading here\n", encoding="utf-8")
        (paper / "paper-studio.json").write_text(json.dumps({"overleaf_dir": "overleaf", "tex_dir": "overleaf/en"}),
                                                 encoding="utf-8")
        return paper

    def test_4_overleaf_copy_in_a_subfolder(self):
        """The LaTeX page sees only the subfolder; the outline, the sections and the notes are read
        from the paper folder around it."""
        paper = self._paper_with_subfolder("paper2")
        (paper / "overleaf/en").mkdir(parents=True)
        (paper / "overleaf/main.tex").write_text("\\documentclass{article}\n", encoding="utf-8")
        st, p = self.req("POST", "/api/papers", {"path": str(paper)})
        self.assertEqual((st, p["overleaf_dir"], p["tex_dir"]), (200, "overleaf", "overleaf/en"))
        pid = p["id"]
        st, listed = self.req("GET", "/api/papers")
        self.assertTrue([x for x in listed if x["id"] == pid][0]["has_notes"])
        # the LaTeX page: paths are relative to the Overleaf copy, and nothing beside it is reachable
        st, tree = self.req("GET", f"/api/p/{pid}/tree")
        self.assertEqual([f["path"] for f in tree["files"]], ["main.tex"])
        st, f = self.req("GET", f"/api/p/{pid}/file?path=main.tex")
        self.assertEqual(st, 200)
        st, r = self.req("POST", f"/api/p/{pid}/op", {"op": "write_file", "file": "main.tex", "version": f["version"],
                                                      "text": "\\documentclass{article}\n% edited\n"})
        self.assertEqual(st, 200)
        self.assertIn("% edited", (paper / "overleaf/main.tex").read_text(encoding="utf-8"))
        self.assertFalse((paper / "main.tex").exists())
        self.assertEqual(self.req("GET", f"/api/p/{pid}/file?path=../notes/claims.md")[0], 400)
        self.assertEqual(self.req("POST", f"/api/p/{pid}/op", {"op": "write_file", "file": "../zh/x.md", "text": "x"})[0], 400)
        # the notes page and the outline: paths relative to the paper folder
        st, notes = self.req("GET", f"/api/p/{pid}/notes")
        self.assertEqual(notes, [{"file": "notes/claims.md", "title": "What to show"},
                                 {"file": "notes/survey/one.md", "title": "one"}])
        st, d = self.req("GET", f"/api/p/{pid}/md?file=notes/claims.md")
        self.assertEqual((st, [b["type"] for b in d["blocks"]]), (200, ["h", "table"]))
        st, v = self.req("GET", f"/api/p/{pid}/versions?also=main.tex")
        self.assertTrue({"zh/outline.md", "notes/claims.md", "notes/survey/one.md", "main.tex"} <= set(v), v)
        self.assertNotEqual(v["main.tex"], "missing")
        st, vs = self.req("GET", f"/api/p/{pid}/vcs")
        self.assertFalse(vs["connected"])

    def test_5_connect_into_the_subfolder(self):
        """Connecting makes the subfolder the clone. The paper folder around it is not turned into a
        repository, and a push sends nothing that lies beside the subfolder."""
        t = Path(self.tmp.name)
        remote = t / "overleaf.git"
        git(t, "init", "-q", "--bare", "-b", "main", str(remote))
        seed = t / "seed"
        git(t, "clone", "-q", str(remote), str(seed))
        (seed / "main.tex").write_text("\\documentclass{article}\nline one\n", encoding="utf-8")
        git(seed, "add", "-A")
        git(seed, "commit", "-q", "-m", "seed")
        git(seed, "push", "-q", "origin", "HEAD:main")
        paper = self._paper_with_subfolder("paper3")
        st, p = self.req("POST", "/api/papers", {"path": str(paper)})
        pid = p["id"]
        st, vs = self.req("POST", f"/api/p/{pid}/vcs", {"op": "connect", "link": str(remote)})
        self.assertEqual((st, vs["connected"]), (200, True), vs)
        self.assertTrue((paper / "overleaf/.git").is_dir())
        self.assertFalse((paper / ".git").exists())
        self.assertEqual((paper / "overleaf/main.tex").read_text(encoding="utf-8").splitlines()[1], "line one")
        st, f = self.req("GET", f"/api/p/{pid}/file?path=main.tex")
        self.req("POST", f"/api/p/{pid}/op", {"op": "write_file", "file": "main.tex", "version": f["version"],
                                              "text": "\\documentclass{article}\nline two\n"})
        (paper / "notes/claims.md").write_text("# Changed\n", encoding="utf-8")
        st, vs = self.req("POST", f"/api/p/{pid}/vcs", {"op": "push"})
        self.assertEqual((st, vs["ahead"], vs["changed"]), (200, 0, []), vs)
        self.assertEqual(git(remote, "ls-tree", "-r", "--name-only", "main").split(), ["main.tex"])
        self.assertIn("line two", git(remote, "show", "main:main.tex"))


if __name__ == "__main__":
    unittest.main()
