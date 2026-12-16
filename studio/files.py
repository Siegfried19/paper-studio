"""Reading and writing the paper's text files.

Every file is read as UTF-8 and handled internally with '\n' line ends; on writing, the line ends the
file had (or '\n' for a new file) are put back, so a file checked out with CRLF on Windows stays CRLF.
A save names the version of the file it was based on; if the file changed on disk since (another tab,
git, or Claude editing the file directly), the save is refused with Conflict and nothing is written.
"""
from __future__ import annotations

import hashlib
import os
import tempfile
import threading
from pathlib import Path

# One lock for every write in the process: saves are short, and one lock rules out interleaving.
LOCK = threading.RLock()

MISSING = "missing"


class Conflict(Exception):
    """The file changed on disk after the version the caller based its edit on."""

    def __init__(self, rel: str, current: str):
        super().__init__(f"{rel} changed on disk (now {current})")
        self.rel = rel
        self.current = current


class OutsidePaper(Exception):
    """A path that does not lie inside the paper's folder."""


def version(path: Path) -> str:
    """A short content hash; MISSING if there is no file."""
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return MISSING
    return hashlib.sha1(data).hexdigest()[:16]


def read(path: Path) -> tuple[str, str, str]:
    """(text with '\n' line ends, the file's own line end, version). A missing file reads as ''."""
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return "", "\n", MISSING
    text = data.decode("utf-8-sig")      # a BOM (some Windows editors add one) is dropped, not shown
    newline = "\r\n" if "\r\n" in text else "\n"
    return text.replace("\r\n", "\n"), newline, hashlib.sha1(data).hexdigest()[:16]


def write(path: Path, text: str, newline: str = "\n") -> str:
    """Write atomically (temp file in the same folder, then replace). Returns the new version."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = text.replace("\r\n", "\n").replace("\n", newline).encode("utf-8")
    fd, tmp = tempfile.mkstemp(prefix=".~", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass
        raise
    return hashlib.sha1(data).hexdigest()[:16]


def inside(root: Path, rel: str) -> Path:
    """The absolute path of `rel` under `root`; OutsidePaper if it would leave the folder."""
    root = root.resolve()
    p = (root / rel).resolve()
    if p != root and root not in p.parents:
        raise OutsidePaper(rel)
    return p


def edit(root: Path, rel: str, base: str | None, change) -> str:
    """Read `rel`, check it is still at version `base` (None: do not check), let `change(text)` return
    the new text, write it. Returns the new version. Raises Conflict without writing if `base` is stale."""
    path = inside(root, rel)
    with LOCK:
        text, newline, cur = read(path)
        if base is not None and base != cur:
            raise Conflict(rel, cur)
        new = change(text)
        if new == text and cur != MISSING:
            return cur
        return write(path, new, newline)


def splitlines(text: str) -> list[str]:
    """Lines without their ends; '' gives []. A final '\n' does not make an extra empty line."""
    if text == "":
        return []
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    return lines


def joinlines(lines: list[str]) -> str:
    return "\n".join(lines) + ("\n" if lines else "")
