import json
import tempfile
import unittest
from pathlib import Path

from studio import files, section

ZH = """# I. Introduction

> notes about this section

## ¶ intro-1 Background

First paragraph,
two lines.

## ¶ intro-2 Learning

Second paragraph.
"""

TEX = r"""% header

%% ¶ intro-1
The first paragraph \cite{a}.
Second line.

\begin{figure}
\end{figure}
"""


class SectionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "zh").mkdir()
        (self.root / "en").mkdir()
        (self.root / "zh/01_introduction.md").write_text(ZH, encoding="utf-8")
        (self.root / "en/01_introduction.tex").write_text(TEX, encoding="utf-8")
        self.paper = {"path": str(self.root), "zh_dir": "zh", "tex_dir": "en"}
        self.zh = "zh/01_introduction.md"

    def tearDown(self):
        self.tmp.cleanup()

    def load(self):
        return section.load_section(self.paper, self.zh)

    def text(self, rel):
        return (self.root / rel).read_text(encoding="utf-8")

    def test_parse(self):
        d = self.load()
        self.assertEqual(d["title"], "I. Introduction")
        self.assertEqual(d["notes"]["text"], "> notes about this section")
        self.assertEqual([p["id"] for p in d["paras"]], ["intro-1", "intro-2"])
        self.assertEqual(d["paras"][0]["zh"], "First paragraph,\ntwo lines.")
        self.assertEqual(d["paras"][0]["en"], "The first paragraph \\cite{a}.\nSecond line.")
        self.assertEqual(d["paras"][0]["status"], "follow")      # never marked
        self.assertFalse(d["paras"][0]["marked"])
        self.assertEqual(d["paras"][1]["status"], "none")        # no English

    def test_mark_then_change_chinese(self):
        section.mark_match(self.paper, self.zh, "intro-1")
        self.assertEqual(self.load()["paras"][0]["status"], "match")
        self.assertTrue(self.load()["paras"][0]["marked"])
        v = self.load()["version"]
        section.set_zh(self.paper, self.zh, "intro-1", "Changed.", v)
        self.assertEqual(self.load()["paras"][0]["status"], "follow")
        self.assertIn("## ¶ intro-1 Background\n\nChanged.\n\n## ¶ intro-2", self.text(self.zh))

    def test_set_zh_last_paragraph_and_conflict(self):
        v = self.load()["version"]
        section.set_zh(self.paper, self.zh, "intro-2", "New\n\nwith a gap", v)
        self.assertTrue(self.text(self.zh).endswith("## ¶ intro-2 Learning\n\nNew\n\nwith a gap\n"))
        with self.assertRaises(files.Conflict):
            section.set_zh(self.paper, self.zh, "intro-2", "stale", v)

    def test_set_en_replaces_only_its_paragraph(self):
        v = self.load()["tex_version"]
        section.set_en(self.paper, self.zh, "intro-1", "Rewritten.\n\nNo blank lines kept.", v)
        t = self.text("en/01_introduction.tex")
        self.assertIn("%% ¶ intro-1\nRewritten.\nNo blank lines kept.\n\n\\begin{figure}", t)
        self.assertTrue(t.startswith("% header\n"))

    def test_set_en_new_paragraph_goes_after_the_previous_one(self):
        v = self.load()["tex_version"]
        section.set_en(self.paper, self.zh, "intro-2", "Second in English.", v)
        t = self.text("en/01_introduction.tex")
        self.assertIn("Second line.\n\n%% ¶ intro-2\nSecond in English.\n\n\\begin{figure}", t)
        self.assertEqual(self.load()["paras"][1]["status"], "follow")

    def test_set_en_creates_the_file(self):
        (self.root / "en/01_introduction.tex").unlink()
        section.set_en(self.paper, self.zh, "intro-2", "Only one.", files.MISSING)
        t = self.text("en/01_introduction.tex")
        self.assertIn("%% ¶ intro-2\nOnly one.\n", t)

    def test_pending_counts_as_not_written(self):
        (self.root / "en/01_introduction.tex").write_text("%% ¶ intro-1\n\\pending{later}\n", encoding="utf-8")
        self.assertEqual(self.load()["paras"][0]["status"], "none")

    def test_add_para_and_title(self):
        v = self.load()["version"]
        pid, v2 = section.add_para(self.paper, self.zh, "intro-1", "Inserted", v)
        self.assertEqual(pid, "intro-3")
        self.assertEqual([p["id"] for p in self.load()["paras"]], ["intro-1", "intro-3", "intro-2"])
        section.set_title(self.paper, self.zh, "intro-3", "Renamed  title", v2)
        self.assertIn("## ¶ intro-3 Renamed title\n", self.text(self.zh))

    def test_comments(self):
        section.add_comment(self.paper, "intro-2", "你", "第一条\n第二行")
        section.add_comment(self.paper, "intro-1", "Claude", "a reply")
        section.add_comment(self.paper, "intro-2", "Claude", "回复")
        c = self.load()["paras"]
        self.assertEqual([x["text"] for x in c[1]["comments"]], ["第一条\n第二行", "回复"])
        self.assertEqual(c[0]["comments"][0]["who"], "Claude")

    def test_crlf_file_stays_crlf(self):
        p = self.root / self.zh
        p.write_bytes(ZH.replace("\n", "\r\n").encode())
        v = self.load()["version"]
        section.set_zh(self.paper, self.zh, "intro-1", "x", v)
        self.assertIn(b"\r\n", p.read_bytes())
        self.assertNotIn(b"\r\r", p.read_bytes())
        self.assertNotIn(b"\n\n", p.read_bytes().replace(b"\r\n", b"R"))

    def test_list_sections_and_watched(self):
        (self.root / "zh/outline.md").write_text("# T\n", encoding="utf-8")
        s = section.list_sections(self.paper)
        self.assertEqual([x["file"] for x in s], ["zh/01_introduction.md"])
        self.assertIn("en/01_introduction.tex", section.watched(self.paper))

    def test_status_file_is_json(self):
        section.mark_match(self.paper, self.zh, "intro-1")
        data = json.loads(self.text("zh/status.json"))
        self.assertIn("intro-1", data)


class InsideTest(unittest.TestCase):
    def test_paths_cannot_leave_the_folder(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(files.OutsidePaper):
                files.inside(Path(d), "../x")
            self.assertEqual(files.inside(Path(d), "a/b.md"), Path(d).resolve() / "a/b.md")


if __name__ == "__main__":
    unittest.main()
