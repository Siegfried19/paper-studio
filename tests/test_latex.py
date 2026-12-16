import os
import tempfile
import unittest
from pathlib import Path

from studio import latex

LOG = r"""This is pdfTeX, Version 3.141592653
(./main.tex
./sections/intro.tex:12: Undefined control sequence.
l.12 \foo
         {bar}
LaTeX Warning: Reference `fig:x' on page 1 undefined on input line 34.
Package natbib Warning: Citation `abc' on page 2 undefined on input line 40.
Output written on /tmp/x/main.pdf (9 pages, 123456 bytes).
"""


class LatexTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "paper"
        (self.root / "sections").mkdir(parents=True)
        (self.root / ".git").mkdir()
        (self.root / ".git/config").write_text("x")
        (self.root / ".sync-trash").mkdir()
        (self.root / ".sync-trash/old.tex").write_text("x")
        (self.root / "main.tex").write_text("% a comment\n\\documentclass{article}\n\\begin{document}\n\\input{sections/intro}\n\\end{document}\n")
        (self.root / "sections/intro.tex").write_text("Hello \\emph{world}.\n")
        (self.root / "fig.png").write_bytes(b"\x89PNG")
        self.old_home = os.environ.get("PAPER_STUDIO_HOME")
        os.environ["PAPER_STUDIO_HOME"] = str(Path(self.tmp.name) / "home")
        self.paper = {"id": "p", "path": str(self.root), "zh_dir": "zh", "tex_dir": "en"}

    def tearDown(self):
        if self.old_home is None:
            os.environ.pop("PAPER_STUDIO_HOME", None)
        else:
            os.environ["PAPER_STUDIO_HOME"] = self.old_home
        self.tmp.cleanup()

    def test_tree(self):
        t = {f["path"]: f for f in latex.tree(self.paper)}
        self.assertEqual(set(t), {"main.tex", "sections/intro.tex", "fig.png"})
        self.assertTrue(t["main.tex"]["main"])
        self.assertFalse(t["sections/intro.tex"]["main"])
        self.assertEqual(t["fig.png"]["kind"], "image")

    def test_parse_log(self):
        r = latex.parse_log(LOG, self.root)
        self.assertEqual(r["pages"], 9)
        self.assertEqual(r["errors"][0]["file"], "sections/intro.tex")
        self.assertEqual(r["errors"][0]["line"], 12)
        self.assertIn("Undefined control sequence", r["errors"][0]["message"])
        self.assertEqual([w["line"] for w in r["warnings"]], [34, 40])

    def test_build_files_stay_out_of_the_paper(self):
        self.assertNotIn(str(self.root), str(latex.build_dir(self.paper, "main.tex")))

    @unittest.skipUnless(latex.latexmk(), "no TeX on this computer")
    def test_compile(self):
        r = latex.compile(self.paper, "main.tex")
        self.assertTrue(r["pdf"], r)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["pages"], 1)
        self.assertEqual(sorted(p.name for p in self.root.iterdir() if not p.name.startswith(".")),
                         ["fig.png", "main.tex", "sections"])          # nothing new in the paper folder
        (self.root / "sections/intro.tex").write_text("Hello \\nosuchcommand{world}.\n")
        r = latex.compile(self.paper, "main.tex")
        self.assertFalse(r["ok"])
        self.assertEqual((r["errors"][0]["file"], r["errors"][0]["line"]), ("sections/intro.tex", 1))


if __name__ == "__main__":
    unittest.main()
