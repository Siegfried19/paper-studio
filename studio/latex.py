"""Compile a paper with the computer's own TeX, and list the paper's files for the LaTeX page.

Compiling runs latexmk (pdfLaTeX by default, like Overleaf) in the paper folder, with every file it
makes — .aux, .log, the PDF — going to a build folder outside the paper (so nothing extra reaches
Overleaf):  <cache>/build/<paper id>/<main file's name>/ , where <cache> is %LOCALAPPDATA%\\paper-studio
on Windows, ~/Library/Caches/paper-studio on macOS, $XDG_CACHE_HOME/paper-studio (~/.cache/...) elsewhere.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from . import files, registry

TEXT_EXT = {".tex", ".bib", ".cls", ".sty", ".bst", ".bbx", ".cbx", ".md", ".txt", ".json", ".cfg", ".def", ".csv"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"}
ENGINES = {"pdflatex": "-pdf", "xelatex": "-xelatex", "lualatex": "-lualatex"}
_locks: dict[str, threading.Lock] = {}
_locks_guard = threading.Lock()


def cache_home() -> Path:
    if os.environ.get("PAPER_STUDIO_HOME"):
        return Path(os.environ["PAPER_STUDIO_HOME"]) / "cache"
    if sys.platform.startswith("win"):
        return Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "paper-studio"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Caches" / "paper-studio"
    return Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "paper-studio"


def latexmk() -> str | None:
    return os.environ.get("PAPER_STUDIO_LATEXMK") or shutil.which("latexmk")


def kind(name: str) -> str:
    ext = os.path.splitext(name)[1].lower()
    if ext in TEXT_EXT or name in (".gitignore", "latexmkrc", ".latexmkrc"):
        return "text"
    if ext in IMAGE_EXT:
        return "image"
    if ext == ".pdf":
        return "pdf"
    return "other"


def is_main(path: Path) -> bool:
    """A .tex file that starts a document (\\documentclass before \\begin{document})."""
    try:
        with path.open(encoding="utf-8", errors="replace") as f:
            for i, line in enumerate(f):
                code = line.split("%", 1)[0]
                if "\\documentclass" in code:
                    return True
                if "\\begin{document}" in code or i > 300:
                    return False
    except OSError:
        pass
    return False


def tree(paper: dict) -> list[dict]:
    """Every file of the paper folder except hidden ones (.git, .sync-trash, ...): [{path, kind, main}]."""
    root = Path(paper["path"])
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith(".") and d != "__pycache__")
        for name in sorted(filenames):
            if name.startswith((".~",)) or name.endswith(".~sync"):
                continue
            full = Path(dirpath) / name
            rel = full.relative_to(root).as_posix()
            if name.startswith(".") and name != ".gitignore":
                continue
            k = kind(name)
            out.append({"path": rel, "kind": k, "main": k == "text" and name.endswith(".tex") and is_main(full)})
    return out


def build_dir(paper: dict, main_rel: str) -> Path:
    stem = re.sub(r"[^A-Za-z0-9_.-]+", "_", Path(main_rel).with_suffix("").as_posix())
    return cache_home() / "build" / paper["id"] / stem


def pdf_path(paper: dict, main_rel: str) -> Path:
    return build_dir(paper, main_rel) / (Path(main_rel).stem + ".pdf")


ERROR_FLE = re.compile(r"^(.+?\.(?:tex|sty|cls|bib)):(\d+): (.+)$")
WARNING = re.compile(r"^(?:LaTeX|Package \S+|Class \S+) Warning: (.+?)(?: on input line (\d+))?\.?$")
PAGES = re.compile(r"Output written on .*?\((\d+)\s+pages?", re.S)


def parse_log(log: str, root: Path) -> dict:
    """Errors (file, line, message) and warnings from a -file-line-error log."""
    errors, warnings = [], []
    lines = log.splitlines()
    for i, line in enumerate(lines):
        m = ERROR_FLE.match(line)
        if m:
            f = m.group(1)
            if f.startswith("./"):
                f = f[2:]
            try:
                f = Path(f).resolve().relative_to(root.resolve()).as_posix() if os.path.isabs(f) else f
            except ValueError:
                pass
            msg = m.group(3)
            more = lines[i + 1].strip() if i + 1 < len(lines) and lines[i + 1].startswith("l.") else ""
            errors.append({"file": f, "line": int(m.group(2)), "message": msg + (f"  ({more})" if more else "")})
            continue
        if line.startswith("! ") and not errors:
            errors.append({"file": None, "line": None, "message": line[2:]})
            continue
        w = WARNING.match(line.strip())
        if w:
            # a warning's text can run onto the next lines; keep the first line, it says what it is
            warnings.append({"line": int(w.group(2)) if w.group(2) else None, "message": w.group(1)})
    m = PAGES.search(log)
    return {"errors": errors[:50], "warnings": warnings[:100], "pages": int(m.group(1)) if m else None}


def compile(paper: dict, main_rel: str, engine: str = "pdflatex", timeout: int = 300) -> dict:
    exe = latexmk()
    if not exe:
        return {"ok": False, "no_tex": True, "errors": [], "warnings": [], "pages": None}
    root = Path(paper["path"])
    src = files.inside(root, main_rel)
    if not src.is_file():
        raise ValueError(f"没有这个文件：{main_rel}")
    out = build_dir(paper, main_rel)
    out.mkdir(parents=True, exist_ok=True)
    key = f"{paper['id']}::{main_rel}"
    with _locks_guard:
        lock = _locks.setdefault(key, threading.Lock())
    with lock:
        t0 = time.time()
        kw = {"creationflags": 0x08000000} if os.name == "nt" else {}
        # TeX wraps its log at 79 characters by default, which splits file names and messages
        env = dict(os.environ, max_print_line="10000", error_line="254", half_error_line="238")
        cmd = [exe, ENGINES.get(engine, "-pdf"), "-interaction=nonstopmode", "-file-line-error",
               "-synctex=1", f"-outdir={out}", main_rel]
        try:
            r = subprocess.run(cmd, cwd=str(root), capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=timeout, env=env, **kw)
            code, tail = r.returncode, (r.stdout + r.stderr)[-4000:]
        except subprocess.TimeoutExpired:
            code, tail = -1, f"latexmk did not finish within {timeout} s"
        secs = round(time.time() - t0, 1)
        log_file = out / (Path(main_rel).stem + ".log")
        log = log_file.read_text(encoding="utf-8", errors="replace") if log_file.exists() else ""
        parsed = parse_log(log, root)
        pdf = pdf_path(paper, main_rel)
        return {"ok": code == 0 and not parsed["errors"], "exit": code, "seconds": secs,
                "pdf": pdf.exists(), "pdf_time": pdf.stat().st_mtime if pdf.exists() else None,
                "log_tail": tail if code != 0 else "", **parsed}


def last_pdf(paper: dict, main_rel: str) -> dict:
    pdf = pdf_path(paper, main_rel)
    return {"pdf": pdf.exists(), "pdf_time": pdf.stat().st_mtime if pdf.exists() else None,
            "tex": bool(latexmk())}
