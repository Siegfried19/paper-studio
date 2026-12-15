import unittest

from studio import markdown

DOC = """# A title

> a note
> on two lines

## Section

Some text
on two lines.

- item one
  continued
- item two

1. first
2. second

| a | b \\| c |
| --- | --- |
| x | y |

```
code here
```
"""


class ParseTest(unittest.TestCase):
    def setUp(self):
        self.blocks = markdown.parse(DOC)

    def test_types_in_order(self):
        self.assertEqual([b["type"] for b in self.blocks],
                         ["h", "quote", "h", "p", "list", "list", "table", "code"])

    def test_line_ranges_cover_the_source(self):
        lines = DOC.split("\n")
        p = self.blocks[3]
        self.assertEqual(lines[p["start"]:p["end"]], ["Some text", "on two lines."])
        self.assertEqual(self.blocks[1]["text"], "a note\non two lines")

    def test_list_items_with_continuation(self):
        items = self.blocks[4]["items"]
        self.assertEqual([i["text"] for i in items], ["item one\ncontinued", "item two"])
        self.assertEqual(items[0]["end"] - items[0]["start"], 2)
        self.assertTrue(self.blocks[5]["ordered"])
        self.assertEqual(self.blocks[5]["items"][1]["marker"], "2.")

    def test_table_cells_and_escaped_bar(self):
        rows = self.blocks[6]["rows"]
        self.assertEqual(rows[0]["cells"], ["a", "b | c"])
        self.assertTrue(rows[1]["sep"])
        self.assertEqual(markdown.split_row(markdown.join_row(["p | q", "r"])), ["p | q", "r"])


class ReplaceTest(unittest.TestCase):
    def test_replace_keeps_everything_else(self):
        text = "one\ntwo\nthree\n"
        self.assertEqual(markdown.replace_lines(text, 1, 2, "TWO\nTWO-B"), "one\nTWO\nTWO-B\nthree\n")
        self.assertEqual(markdown.replace_lines(text, 1, 2, ""), "one\nthree\n")
        self.assertEqual(markdown.replace_lines(text, 3, 3, "four"), "one\ntwo\nthree\nfour\n")

    def test_no_trailing_newline_is_kept(self):
        self.assertEqual(markdown.replace_lines("a\nb", 0, 1, "A"), "A\nb")

    def test_out_of_range(self):
        with self.assertRaises(ValueError):
            markdown.replace_lines("a\n", 0, 5, "x")


if __name__ == "__main__":
    unittest.main()
