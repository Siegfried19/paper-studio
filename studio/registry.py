"""Which papers this computer knows about.

The list lives in the program's own settings folder, not in any paper:
  Windows  %APPDATA%\\paper-studio\\papers.json
  macOS    ~/Library/Application Support/paper-studio/papers.json
  others   $XDG_CONFIG_HOME/paper-studio/papers.json (default ~/.config/...)
PAPER_STUDIO_HOME overrides the folder (the tests use it).

A paper is a folder. Its own settings are in `paper-studio.json` at the top of the folder (all keys
optional, all paths relative to the paper folder):
  "name"          short name shown on the home page (default: the folder's name)
  "zh_dir"        folder of the Chinese files (default "zh")
  "overleaf_dir"  the subfolder that is the copy of the Overleaf project (default "": the paper folder
                  itself is the copy). Overleaf sync and the LaTeX page work inside it and nowhere else,
                  so with a subfolder nothing beside it can ever be sent to Overleaf.
  "tex_dir"       folder of the English section files (default "sections" inside the Overleaf copy)
  "notes_dir"     folder of Markdown notes shown on the notes page (default "notes")
The paper's title is the first "# " line of <zh_dir>/outline.md.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

from . import files


def home() -> Path:
    if os.environ.get("PAPER_STUDIO_HOME"):
        return Path(os.environ["PAPER_STUDIO_HOME"])
    if sys.platform.startswith("win"):
        return Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / "paper-studio"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "paper-studio"
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "paper-studio"


def _list_path() -> Path:
    return home() / "papers.json"


def _load_paths() -> list[str]:
    try:
        data = json.loads(_list_path().read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    return [p for p in data.get("papers", []) if isinstance(p, str)]


def _save_paths(paths: list[str]) -> None:
    files.write(_list_path(), json.dumps({"papers": paths}, ensure_ascii=False, indent=2) + "\n")


def settings(folder: Path) -> dict:
    try:
        s = json.loads((folder / "paper-studio.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        s = {}
    s.setdefault("name", folder.name)
    s.setdefault("zh_dir", "zh")
    od = str(s.get("overleaf_dir") or "").replace("\\", "/").strip("/")
    if od == "." or any(part in ("", ".", "..") for part in od.split("/")):
        od = ""                                         # the paper folder itself; never a path out of it
    s["overleaf_dir"] = od
    s.setdefault("tex_dir", f"{od}/sections" if od else "sections")
    s.setdefault("notes_dir", "notes")
    return s


def overleaf_root(paper: dict) -> Path:
    """The folder that is the copy of the Overleaf project: the paper folder itself, or its
    "overleaf_dir" subfolder."""
    root = Path(paper["path"])
    return root / paper["overleaf_dir"] if paper.get("overleaf_dir") else root


def _slug(name: str, taken: set[str]) -> str:
    base = re.sub(r"[^A-Za-z0-9_-]+", "-", name).strip("-").lower() or "paper"
    slug, i = base, 2
    while slug in taken:
        slug, i = f"{base}-{i}", i + 1
    return slug


def papers() -> list[dict]:
    """[{id, path, name, title, exists}] in the order they were added."""
    out, taken = [], set()
    for p in _load_paths():
        folder = Path(p)
        s = settings(folder) if folder.is_dir() else {"name": folder.name, "zh_dir": "zh", "tex_dir": "sections",
                                                      "overleaf_dir": "", "notes_dir": "notes"}
        pid = _slug(folder.name, taken)
        taken.add(pid)
        title = ""
        outline = folder / s["zh_dir"] / "outline.md"
        if outline.is_file():
            for line in outline.read_text(encoding="utf-8").splitlines():
                if line.startswith("# "):
                    title = line[2:].strip()
                    break
        out.append({"id": pid, "path": str(folder), "name": s["name"], "title": title,
                    "zh_dir": s["zh_dir"], "tex_dir": s["tex_dir"], "overleaf_dir": s["overleaf_dir"],
                    "notes_dir": s["notes_dir"], "exists": folder.is_dir()})
    return out


def get(pid: str) -> dict | None:
    for p in papers():
        if p["id"] == pid:
            return p
    return None


def add(path: str) -> dict:
    """Register an existing folder. Returns the paper; ValueError if the folder does not exist."""
    raw = path.strip().strip("'\"“”‘’`")
    folder = Path(os.path.expanduser(raw)).resolve()
    if not folder.is_dir():
        raise ValueError(f"没有这个文件夹：{folder}")
    paths = _load_paths()
    if str(folder) not in paths:
        paths.append(str(folder))
        _save_paths(paths)
    for p in papers():
        if Path(p["path"]) == folder:
            return p
    raise AssertionError("just added")


def remove(pid: str) -> None:
    """Take a paper off the list. Nothing on disk is deleted."""
    p = get(pid)
    if p:
        _save_paths([x for x in _load_paths() if Path(x) != Path(p["path"])])
