"""Pull, push, conflicts and the never-to-Overleaf files, against a local bare repository standing in
for the Overleaf project (two folders play two computers)."""
import subprocess
import tempfile
import unittest
from pathlib import Path

from studio import vcs


def git(cwd, *args):
    return subprocess.run(["git", "-c", "user.name=T", "-c", "user.email=t@t", *args], cwd=cwd,
                          check=True, capture_output=True, text=True).stdout


class VcsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.remote = t / "overleaf.git"
        git(t, "init", "-q", "--bare", "-b", "main", str(self.remote))
        seed = t / "seed"
        git(t, "clone", "-q", str(self.remote), str(seed))
        (seed / "en").mkdir()
        (seed / "main.tex").write_text("\\documentclass{article}\nline one\n", encoding="utf-8")
        (seed / "en/01_introduction.tex").write_text("%% ¶ intro-1\nHello.\n", encoding="utf-8")
        git(seed, "add", "-A")
        git(seed, "commit", "-q", "-m", "seed")
        git(seed, "push", "-q", "origin", "HEAD:main")
        self.a, self.b = t / "A", t / "B"
        for f in (self.a, self.b):
            (f / "zh").mkdir(parents=True)
            (f / "zh/outline.md").write_text("# 题目\n", encoding="utf-8")
            (f / "paper-studio.json").write_text("{}\n", encoding="utf-8")
            vcs.connect(f, str(self.remote))

    def tearDown(self):
        self.tmp.cleanup()

    def remote_files(self):
        return git(self.remote, "ls-tree", "-r", "--name-only", "main").split()

    def test_connect_keeps_local_files_and_checks_out(self):
        self.assertEqual((self.a / "main.tex").read_text(encoding="utf-8").splitlines()[1], "line one")
        self.assertTrue((self.a / "zh/outline.md").exists())
        st = vcs.status(self.a)
        self.assertTrue(st["connected"])
        self.assertEqual(st["branch"], "main")
        self.assertEqual(st["changed"], [])                  # zh/ and paper-studio.json are excluded

    def test_chinese_never_reaches_the_remote(self):
        (self.a / "zh/outline.md").write_text("# 改了\n", encoding="utf-8")
        (self.a / "en/01_introduction.tex").write_text("%% ¶ intro-1\nChanged.\n", encoding="utf-8")
        vcs.push(self.a)
        files = self.remote_files()
        self.assertIn("en/01_introduction.tex", files)
        self.assertFalse(any(f.startswith("zh/") or f == "paper-studio.json" for f in files), files)

    def test_push_then_pull_on_the_other_computer(self):
        (self.a / "en/02_task.tex").write_text("New section.\n", encoding="utf-8")
        st = vcs.push(self.a)
        self.assertEqual((st["ahead"], st["behind"]), (0, 0))
        vcs.pull(self.b)
        self.assertEqual((self.b / "en/02_task.tex").read_text(encoding="utf-8"), "New section.\n")

    def test_conflict_is_stopped_and_both_sides_kept(self):
        (self.a / "main.tex").write_text("\\documentclass{article}\nline from A\n", encoding="utf-8")
        vcs.push(self.a)
        (self.b / "main.tex").write_text("\\documentclass{article}\nline from B\n", encoding="utf-8")
        with self.assertRaises(vcs.Conflicts) as cm:
            vcs.push(self.b)
        self.assertEqual(cm.exception.files, ["main.tex"])
        # nothing half-merged: B's own text is still there, and nothing went to the remote
        self.assertIn("line from B", (self.b / "main.tex").read_text(encoding="utf-8"))
        self.assertFalse((self.b / ".git/MERGE_HEAD").exists())
        both = vcs.theirs_and_mine(self.b, ["main.tex"])[0]
        self.assertIn("line from B", both["mine"])
        self.assertIn("line from A", both["theirs"])
        vcs.resolve(self.b, {"main.tex": "theirs"})
        self.assertIn("line from A", (self.b / "main.tex").read_text(encoding="utf-8"))
        st = vcs.push(self.b)
        self.assertEqual(st["behind"], 0)

    def test_resolve_keeping_mine(self):
        (self.a / "main.tex").write_text("A\n", encoding="utf-8")
        vcs.push(self.a)
        (self.b / "main.tex").write_text("B\n", encoding="utf-8")
        with self.assertRaises(vcs.Conflicts):
            vcs.pull(self.b)
        vcs.resolve(self.b, {"main.tex": "mine"})
        vcs.push(self.b)
        vcs.pull(self.a)
        self.assertEqual((self.a / "main.tex").read_text(encoding="utf-8"), "B\n")

    def test_resolve_needs_a_pick_for_every_file(self):
        (self.a / "main.tex").write_text("A\n", encoding="utf-8")
        vcs.push(self.a)
        (self.b / "main.tex").write_text("B\n", encoding="utf-8")
        with self.assertRaises(vcs.Conflicts):
            vcs.pull(self.b)
        with self.assertRaises(vcs.Conflicts):
            vcs.resolve(self.b, {})
        self.assertFalse((self.b / ".git/MERGE_HEAD").exists())

    def test_connect_refuses_a_different_local_file(self):
        c = Path(self.tmp.name) / "C"
        c.mkdir()
        (c / "main.tex").write_text("something else\n", encoding="utf-8")
        with self.assertRaises(vcs.GitError):
            vcs.connect(c, str(self.remote))
        self.assertFalse((c / ".git").exists())
        self.assertEqual((c / "main.tex").read_text(encoding="utf-8"), "something else\n")

    def test_connect_accepts_an_identical_local_file(self):
        c = Path(self.tmp.name) / "C"
        c.mkdir()
        (c / "main.tex").write_text("\\documentclass{article}\nline one\n", encoding="utf-8")
        vcs.connect(c, str(self.remote))
        self.assertEqual(vcs.status(c)["changed"], [])

    def test_save_login_uses_git_credential_store(self):
        import os
        home = Path(self.tmp.name) / "home"
        home.mkdir()
        saved = {k: os.environ.get(k) for k in ("HOME", "USERPROFILE", "GIT_CONFIG_NOSYSTEM", "XDG_CONFIG_HOME")}
        os.environ.update(HOME=str(home), USERPROFILE=str(home), GIT_CONFIG_NOSYSTEM="1")
        os.environ.pop("XDG_CONFIG_HOME", None)
        try:
            vcs.save_login("tok-123", home)
            self.assertIn("https://git:tok-123@git.overleaf.com", (home / ".git-credentials").read_text())
            with self.assertRaises(ValueError):
                vcs.save_login("  ")
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    def test_project_url(self):
        self.assertEqual(vcs.project_url("https://www.overleaf.com/project/0123456789abcdef01234567"),
                         "https://git@git.overleaf.com/0123456789abcdef01234567")
        with self.assertRaises(ValueError):
            vcs.project_url("https://example.com/nothing")


if __name__ == "__main__":
    unittest.main()
