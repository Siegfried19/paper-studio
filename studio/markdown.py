"""Split a Markdown file into blocks that the page can show and edit one at a time.

Each block carries the line range it came from (0-based, end exclusive), so an edit replaces exactly
those lines and leaves the rest of the file byte for byte as it was. Only the plain Markdown we write
is understood: headings, paragraphs, quotes, lists (one level; indented lines continue an item),
tables, fenced code and horizontal rules. Anything else is a paragraph.
"""
from __future__ import annotations

import re

HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
LIST_ITEM = re.compile(r"^(\s{0,3})([-*+]|\d+[.)])\s+(.*)$")
HR = re.compile(r"^\s{0,3}([-*_])(\s*\1){2,}\s*$")
FENCE = re.compile(r"^\s{0,3}(```|~~~)")
TABLE_SEP = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")


def split_row(line: str) -> list[str]:
    """Cells of a table row; '\\|' inside a cell is a literal bar."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    cells = re.split(r"(?<!\\)\|", s)
    return [c.strip().replace("\\|", "|") for c in cells]


def join_row(cells: list[str]) -> str:
    return "| " + " | ".join(c.replace("\n", " ").replace("|", "\\|").strip() for c in cells) + " |"


def parse(text: str) -> list[dict]:
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    blocks: list[dict] = []
    i, n = 0, len(lines)
    while i < n:
        line = lines[i]
        if line.strip() == "":
            i += 1
            continue
        if FENCE.match(line):
            fence = FENCE.match(line).group(1)
            j = i + 1
            while j < n and not lines[j].strip().startswith(fence):
                j += 1
            j = min(j + 1, n)
            blocks.append({"type": "code", "start": i, "end": j, "text": "\n".join(lines[i:j])})
            i = j
            continue
        m = HEADING.match(line)
        if m:
            blocks.append({"type": "h", "level": len(m.group(1)), "start": i, "end": i + 1, "text": m.group(2)})
            i += 1
            continue
        if HR.match(line):
            blocks.append({"type": "hr", "start": i, "end": i + 1, "text": line})
            i += 1
            continue
        if line.lstrip().startswith(">"):
            j = i
            while j < n and lines[j].lstrip().startswith(">"):
                j += 1
            body = [re.sub(r"^\s*>\s?", "", l) for l in lines[i:j]]
            blocks.append({"type": "quote", "start": i, "end": j, "text": "\n".join(body)})
            i = j
            continue
        if line.lstrip().startswith("|"):
            j = i
            rows = []
            while j < n and lines[j].lstrip().startswith("|"):
                rows.append({"line": j, "sep": bool(TABLE_SEP.match(lines[j])), "cells": split_row(lines[j])})
                j += 1
            blocks.append({"type": "table", "start": i, "end": j, "rows": rows})
            i = j
            continue
        m = LIST_ITEM.match(line)
        if m:
            ordered = m.group(2)[0].isdigit()
            items = []
            j = i
            while j < n:
                m = LIST_ITEM.match(lines[j])
                if not m or m.group(2)[0].isdigit() != ordered:
                    break
                k = j + 1
                body = [m.group(3)]
                # continuation: indented, non-blank lines that do not start a new item
                while k < n and lines[k].strip() and lines[k].startswith((" ", "\t")) and not LIST_ITEM.match(lines[k]):
                    body.append(lines[k].strip())
                    k += 1
                items.append({"start": j, "end": k, "marker": m.group(1) + m.group(2), "text": "\n".join(body)})
                j = k
            blocks.append({"type": "list", "ordered": ordered, "start": i, "end": j, "items": items})
            i = j
            continue
        j = i
        while j < n and lines[j].strip() and not (
            HEADING.match(lines[j]) or FENCE.match(lines[j]) or lines[j].lstrip().startswith((">", "|"))
            or LIST_ITEM.match(lines[j]) or HR.match(lines[j])
        ):
            j += 1
        j = max(j, i + 1)
        blocks.append({"type": "p", "start": i, "end": j, "text": "\n".join(lines[i:j])})
        i = j
    return blocks


def replace_lines(text: str, start: int, end: int, new: str) -> str:
    """Replace lines [start, end) with the lines of `new` ('' removes them)."""
    lines = text.split("\n")
    trailing = bool(lines) and lines[-1] == ""
    if trailing:
        lines.pop()
    if not (0 <= start <= end <= len(lines)):
        raise ValueError(f"lines {start}-{end} outside a file of {len(lines)} lines")
    lines[start:end] = new.split("\n") if new != "" else []
    return "\n".join(lines) + ("\n" if trailing or not text else "")
