"""One section of the paper, paragraph by paragraph: the Chinese, the English, comments, and whether
the English has caught up with the Chinese.

Files (paths inside the paper folder; zh_dir and tex_dir come from paper-studio.json):

  <zh_dir>/01_introduction.md      the Chinese of a section. "# " line: the section's title. Each
                                    paragraph starts with a line "## ¶ <id> <title>", e.g.
                                    "## ¶ intro-2 模仿学习和强化学习"; its text runs to the next "## ".
                                    Lines between the title and the first paragraph are notes.
  <tex_dir>/01_introduction.tex    the English of the same section (same name, .tex). A line
                                    "%% ¶ <id>" marks the English of that paragraph: the lines after it,
                                    up to the first blank line (one LaTeX paragraph).
  <zh_dir>/comments.md             comments, under "## <id>", one "- <who> · <MM-DD HH:MM>：<text>" each.
  <zh_dir>/status.json             for each id, the Chinese text (its hash) the English was last marked
                                    as matching. A paragraph whose Chinese has changed since is "follow".

Status of a paragraph: "none" (no English yet, or only \\pending{...}), "match" (the Chinese is the one
the English was marked against), "follow" (the Chinese changed since, or it was never marked).
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import re
from pathlib import Path

from . import files

PARA = re.compile(r"^##\s+¶\s*(\S+)\s*(.*?)\s*$")
H2 = re.compile(r"^##?\s")          # a "# " or "## " line ends a paragraph
TEX_MARK = re.compile(r"^\s*%%\s*¶\s*(\S+)")
ONLY_PENDING = re.compile(r"^\s*\\pending\{.*\}\s*$", re.S)
SECTION_FILE = re.compile(r"^\d+[_-].*\.md$")
COMMENT = re.compile(r"^(.+?) · (\d\d-\d\d \d\d:\d\d)：(.*)$", re.S)


# ---------------------------------------------------------------- parsing

def parse_zh(text: str) -> dict:
    lines = files.splitlines(text)
    title, title_line = "", None
    heads = []
    for i, l in enumerate(lines):
        if l.startswith("# ") and title_line is None:
            title, title_line = l[2:].strip(), i
        m = PARA.match(l)
        if m:
            heads.append((i, m.group(1), m.group(2)))
    paras = []
    for k, (h, pid, ptitle) in enumerate(heads):
        nxt = len(lines)
        for j in range(h + 1, len(lines)):
            if H2.match(lines[j]):
                nxt = j
                break
        body = lines[h + 1:nxt]
        a, b = 0, len(body)
        while a < b and not body[a].strip():
            a += 1
        while b > a and not body[b - 1].strip():
            b -= 1
        paras.append({"id": pid, "n": k + 1, "title": ptitle, "heading_line": h, "next_line": nxt,
                      "zh": "\n".join(body[a:b])})
    notes = None
    first = heads[0][0] if heads else len(lines)
    start = (title_line + 1) if title_line is not None else 0
    s, e = start, first
    while s < e and not lines[s].strip():
        s += 1
    while e > s and not lines[e - 1].strip():
        e -= 1
    if e > s:
        notes = {"start": s, "end": e, "text": "\n".join(lines[s:e])}
    return {"title": title, "title_line": title_line, "notes": notes, "paras": paras}


def parse_tex(text: str) -> dict:
    """{id: (marker_line, block_start, block_end, text)}"""
    lines = files.splitlines(text)
    out = {}
    for i, l in enumerate(lines):
        m = TEX_MARK.match(l)
        if not m:
            continue
        j = i + 1
        while j < len(lines) and lines[j].strip() and not TEX_MARK.match(lines[j]):
            j += 1
        out[m.group(1)] = (i, i + 1, j, "\n".join(lines[i + 1:j]))
    return out


def parse_comments(text: str) -> dict:
    out: dict[str, list] = {}
    cur = None
    item = None
    for l in files.splitlines(text):
        m = re.match(r"^##\s+(\S+)", l)
        if m:
            cur = out.setdefault(m.group(1), [])
            item = None
            continue
        if cur is None:
            continue
        if l.startswith("- "):
            item = [l[2:]]
            cur.append(item)
        elif item is not None and l.startswith((" ", "\t")) and l.strip():
            item.append(l.strip())
    result = {}
    for pid, items in out.items():
        lst = []
        for it in items:
            raw = "\n".join(it)
            m = COMMENT.match(raw)
            lst.append({"who": m.group(1), "when": m.group(2), "text": m.group(3)} if m
                       else {"who": "", "when": "", "text": raw})
        result[pid] = lst
    return result


def zh_hash(text: str) -> str:
    norm = "\n".join(l.rstrip() for l in text.strip().split("\n"))
    return hashlib.sha1(norm.encode("utf-8")).hexdigest()[:12]


def status_of(zh: str, en: str | None, marked: str | None) -> str:
    if en is None or not en.strip() or ONLY_PENDING.match(en):
        return "none"
    return "match" if marked == zh_hash(zh) else "follow"


# ---------------------------------------------------------------- paths

def _zh_dir(paper: dict) -> str:
    return paper["zh_dir"]


def tex_for(paper: dict, zh_rel: str) -> str:
    return f"{paper['tex_dir']}/{Path(zh_rel).stem}.tex"


def _status_rel(paper: dict) -> str:
    return f"{_zh_dir(paper)}/status.json"


def _comments_rel(paper: dict) -> str:
    return f"{_zh_dir(paper)}/comments.md"


def _load_status(root: Path, paper: dict) -> tuple[dict, str]:
    text, _, ver = files.read(files.inside(root, _status_rel(paper)))
    try:
        return (json.loads(text) if text.strip() else {}), ver
    except json.JSONDecodeError:
        return {}, ver


# ---------------------------------------------------------------- reading

def list_sections(paper: dict) -> list[dict]:
    root = Path(paper["path"])
    zdir = files.inside(root, _zh_dir(paper))
    out = []
    if not zdir.is_dir():
        return out
    status, _ = _load_status(root, paper)
    for f in sorted(p for p in zdir.iterdir() if p.is_file() and SECTION_FILE.match(p.name)):
        rel = f"{_zh_dir(paper)}/{f.name}"
        zh = parse_zh(files.read(f)[0])
        tex = parse_tex(files.read(files.inside(root, tex_for(paper, rel)))[0])
        paras = []
        for p in zh["paras"]:
            en = tex.get(p["id"])
            paras.append({"id": p["id"], "n": p["n"], "title": p["title"],
                          "status": status_of(p["zh"], en[3] if en else None, status.get(p["id"], {}).get("zh"))})
        out.append({"file": rel, "title": zh["title"] or f.stem, "paras": paras})
    return out


def load_section(paper: dict, zh_rel: str) -> dict:
    root = Path(paper["path"])
    zh_text, _, zh_ver = files.read(files.inside(root, zh_rel))
    tex_rel = tex_for(paper, zh_rel)
    tex_text, _, tex_ver = files.read(files.inside(root, tex_rel))
    com_text, _, com_ver = files.read(files.inside(root, _comments_rel(paper)))
    status, st_ver = _load_status(root, paper)
    zh = parse_zh(zh_text)
    tex = parse_tex(tex_text)
    comments = parse_comments(com_text)
    paras = []
    for p in zh["paras"]:
        en = tex.get(p["id"])
        paras.append({
            "id": p["id"], "n": p["n"], "title": p["title"], "heading_line": p["heading_line"],
            "zh": p["zh"],
            "en": en[3] if en else None,
            "en_lines": [en[1] + 1, en[2]] if en else None,      # 1-based, for showing "lines a–b"
            "status": status_of(p["zh"], en[3] if en else None, status.get(p["id"], {}).get("zh")),
            "marked": p["id"] in status,                       # ever marked as matching
            "comments": comments.get(p["id"], []),
        })
    return {"file": zh_rel, "version": zh_ver, "title": zh["title"], "title_line": zh["title_line"],
            "notes": zh["notes"], "tex_file": tex_rel, "tex_version": tex_ver,
            "comments_file": _comments_rel(paper), "comments_version": com_ver,
            "status_file": _status_rel(paper), "status_version": st_ver, "paras": paras}


# ---------------------------------------------------------------- editing

def _find(zh: dict, pid: str) -> dict:
    for p in zh["paras"]:
        if p["id"] == pid:
            return p
    raise KeyError(f"no paragraph {pid}")


def _clean(text: str) -> list[str]:
    lines = [l.rstrip() for l in text.replace("\r\n", "\n").strip("\n").split("\n")]
    return lines if any(l.strip() for l in lines) else []


def set_zh(paper: dict, zh_rel: str, pid: str, text: str, base: str | None) -> str:
    """Replace the Chinese text of paragraph `pid`. Returns the new version of the file."""
    def change(old: str) -> str:
        lines = files.splitlines(old)
        p = _find(parse_zh(old), pid)
        body = _clean(text)
        at_end = p["next_line"] >= len(lines)
        new = [""] + body + ([] if at_end else [""]) if body else ([] if at_end else [""])
        lines[p["heading_line"] + 1:p["next_line"]] = new
        return files.joinlines(lines)
    return files.edit(Path(paper["path"]), zh_rel, base, change)


def set_title(paper: dict, zh_rel: str, pid: str, title: str, base: str | None) -> str:
    def change(old: str) -> str:
        lines = files.splitlines(old)
        p = _find(parse_zh(old), pid)
        lines[p["heading_line"]] = f"## ¶ {pid} {' '.join(title.split())}".rstrip()
        return files.joinlines(lines)
    return files.edit(Path(paper["path"]), zh_rel, base, change)


def _new_id(zh: dict, zh_rel: str) -> str:
    ids = [p["id"] for p in zh["paras"]]
    nums = {}
    for i in ids:
        m = re.match(r"^(.*?)-(\d+)$", i)
        if m:
            nums.setdefault(m.group(1), []).append(int(m.group(2)))
    if nums:
        prefix = max(nums, key=lambda k: len(nums[k]))
        n = max(nums[prefix]) + 1
    else:
        prefix = re.sub(r"^\d+[_-]", "", Path(zh_rel).stem) or "p"
        n = 1
    while f"{prefix}-{n}" in ids:
        n += 1
    return f"{prefix}-{n}"


def add_para(paper: dict, zh_rel: str, after: str | None, title: str, base: str | None) -> tuple[str, str]:
    """Add an empty paragraph after paragraph `after` (None: at the end). Returns (id, new version)."""
    made = {}

    def change(old: str) -> str:
        zh = parse_zh(old)
        lines = files.splitlines(old)
        pid = _new_id(zh, zh_rel)
        made["id"] = pid
        head = f"## ¶ {pid} {title}".rstrip()
        if after:
            at = _find(zh, after)["next_line"]
        else:
            at = len(lines)
        block = [head, ""]
        if at > 0 and lines[at - 1].strip():
            block = [""] + block
        lines[at:at] = block
        return files.joinlines(lines)

    ver = files.edit(Path(paper["path"]), zh_rel, base, change)
    return made["id"], ver


def set_en(paper: dict, zh_rel: str, pid: str, text: str, base: str | None) -> str:
    """Replace (or first write) the English of paragraph `pid`. Blank lines are dropped: one marker is
    one LaTeX paragraph. Returns the new version of the .tex file."""
    root = Path(paper["path"])
    zh = parse_zh(files.read(files.inside(root, zh_rel))[0])
    order = [p["id"] for p in zh["paras"]]
    if pid not in order:
        raise KeyError(f"no paragraph {pid}")
    body = [l for l in _clean(text) if l.strip()]

    def change(old: str) -> str:
        lines = files.splitlines(old)
        tex = parse_tex(old)
        if pid in tex:
            _, a, b, _ = tex[pid]
            lines[a:b] = body
            return files.joinlines(lines)
        if not lines:
            lines = [f"% {zh['title']}: the English of {zh_rel}. A line '%% ¶ <id>' starts the English of the",
                     "% Chinese paragraph with that id; the paragraph runs to the next blank line."]
        k = order.index(pid)
        at = None
        for prev in reversed(order[:k]):                # after the English of the paragraph before
            if prev in tex:
                at = tex[prev][2]
                break
        if at is None:
            for nxt in order[k + 1:]:                   # or before the English of the one after
                if nxt in tex:
                    at = tex[nxt][0]
                    break
        if at is None:
            at = len(lines)
        block = [f"%% ¶ {pid}"] + body
        if at > 0 and lines[at - 1].strip():
            block = [""] + block
        if at < len(lines) and lines[at].strip():
            block = block + [""]
        lines[at:at] = block
        return files.joinlines(lines)

    return files.edit(root, tex_for(paper, zh_rel), base, change)


def mark_match(paper: dict, zh_rel: str, pid: str) -> str:
    """Record that the English of `pid` now matches its Chinese as it is. Returns the status version."""
    root = Path(paper["path"])
    p = _find(parse_zh(files.read(files.inside(root, zh_rel))[0]), pid)

    def change(old: str) -> str:
        try:
            data = json.loads(old) if old.strip() else {}
        except json.JSONDecodeError:
            data = {}
        data[pid] = {"zh": zh_hash(p["zh"]), "at": _dt.datetime.now().strftime("%Y-%m-%d %H:%M")}
        return json.dumps(dict(sorted(data.items())), ensure_ascii=False, indent=1) + "\n"

    return files.edit(root, _status_rel(paper), None, change)


def add_comment(paper: dict, pid: str, who: str, text: str) -> str:
    """Append a comment under "## <pid>" in the comments file. Returns its new version."""
    when = _dt.datetime.now().strftime("%m-%d %H:%M")
    body = _clean(text)
    if not body:
        raise ValueError("empty comment")
    item = [f"- {who} · {when}：{body[0]}"] + [f"  {l}" for l in body[1:]]

    def change(old: str) -> str:
        lines = files.splitlines(old)
        if not lines:
            lines = ["# 批注", "", "> 按段分开：“## 段的编号”下面一条一行，“- 谁 · 月-日 时:分：话”。", ""]
        head = None
        for i, l in enumerate(lines):
            if re.match(rf"^##\s+{re.escape(pid)}\s*$", l):
                head = i
                break
        if head is None:
            if lines and lines[-1].strip():
                lines.append("")
            lines += [f"## {pid}"] + item
            return files.joinlines(lines)
        end = len(lines)
        for j in range(head + 1, len(lines)):
            if lines[j].startswith("## ") or lines[j].startswith("# "):
                end = j
                break
        at = end
        while at > head + 1 and not lines[at - 1].strip():
            at -= 1
        lines[at:at] = item
        return files.joinlines(lines)

    return files.edit(Path(paper["path"]), _comments_rel(paper), None, change)


def note_files(paper: dict) -> list[str]:
    """The Markdown files under the paper's notes folder (settings key "notes_dir"), as paths relative
    to the paper folder. Hidden files and folders are left out."""
    d = paper.get("notes_dir") or ""
    if not d:
        return []
    root = Path(paper["path"]).resolve()
    try:
        folder = files.inside(root, d)
    except files.OutsidePaper:
        return []
    if not folder.is_dir():
        return []
    out = []
    for p in sorted(folder.rglob("*.md")):
        rel = p.relative_to(root).as_posix()
        if p.is_file() and not any(part.startswith(".") for part in rel.split("/")):
            out.append(rel)
    return out


def list_notes(paper: dict) -> list[dict]:
    """[{file, title}] for the notes page; the title is the file's first "# " line, or its name."""
    root = Path(paper["path"])
    out = []
    for rel in note_files(paper):
        title = next((l[2:].strip() for l in files.read(files.inside(root, rel))[0].splitlines()
                      if l.startswith("# ")), "")
        out.append({"file": rel, "title": title or Path(rel).stem})
    return out


def watched(paper: dict) -> list[str]:
    """The files a page may be showing, for the poll that notices changes made outside the page."""
    root = Path(paper["path"])
    out = []
    for d, pat in ((paper["zh_dir"], "*.md"), (paper["zh_dir"], "*.json"), (paper["tex_dir"], "*.tex")):
        folder = files.inside(root, d)
        if folder.is_dir():
            out += [f"{d}/{p.name}" for p in sorted(folder.glob(pat)) if p.is_file()]
    return out + [n for n in note_files(paper) if n not in out]
