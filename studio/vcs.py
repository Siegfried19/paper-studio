"""Keep the copy of an Overleaf project in step with Overleaf through Overleaf's Git integration.

`folder` in every function here is that copy, a git clone of the Overleaf project. It is either the
paper folder itself, or one subfolder of it (the paper's "overleaf_dir" setting): then the Chinese
folder, the notes and everything else of the paper sit beside the clone and cannot reach Overleaf at
all. Where the paper folder itself is the clone, what must never reach Overleaf — the Chinese folder,
the program's own settings, temporary files — is listed in .git/info/exclude, which stays on this
computer (an ordinary .gitignore would be pushed to Overleaf and seen by every collaborator).

    connect(folder, link)   turn the folder into a clone of the project at `link` (files already in the
                            folder are kept; a file that Overleaf also has must be identical)
    status(folder)          {connected, branch, ahead, behind, changed: [...], last_fetch}
    pull(folder)            commit this side's edits, fetch, merge. A conflict is not left half-done:
                            the merge is undone and Conflicts lists the files
    push(folder)            pull, then send this side's commits to Overleaf
    resolve(folder, picks)  redo the merge, taking for each conflicting file this side's version
                            ("mine") or Overleaf's ("theirs")
    save_login(token)       give the Overleaf token to this computer's git credential store

Git runs with GIT_TERMINAL_PROMPT=0: it never waits for a password; a missing or rejected token comes
back as NeedLogin, and the page asks for one.
"""
from __future__ import annotations

import os
import re
import shutil
import stat
import subprocess
import sys
import time
from pathlib import Path

OVERLEAF_HOST = "git.overleaf.com"
EXCLUDE = ["# Paper Studio: kept on this computer, never sent to Overleaf",
           "/zh/", "/paper-studio.json", ".sync-trash/", ".~*", "*.~sync", "__pycache__/"]
COMMIT_MESSAGE = "Edits from Paper Studio"


class GitError(Exception):
    pass


class NeedLogin(GitError):
    """Overleaf asked for a token this computer does not have (or that was rejected)."""


class Conflicts(GitError):
    def __init__(self, files: list[str]):
        super().__init__("conflicting edits in: " + ", ".join(files))
        self.files = files


def git_exe() -> str:
    exe = os.environ.get("PAPER_STUDIO_GIT") or shutil.which("git")
    if not exe:
        raise GitError("git is not installed or not on PATH")
    return exe


def run(folder: Path, *args: str, input: str | None = None, check: bool = True, timeout: int = 120) -> subprocess.CompletedProcess:
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never", LC_ALL="C", LANG="C")
    kw = {}
    if os.name == "nt":
        kw["creationflags"] = 0x08000000            # CREATE_NO_WINDOW: no console flashes from pythonw
    r = subprocess.run([git_exe(), "-c", "core.quotepath=false", *args], cwd=str(folder), input=input,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
                       timeout=timeout, **kw)
    if check and r.returncode != 0:
        msg = (r.stderr or r.stdout).strip()
        if AUTH.search(msg):
            raise NeedLogin(msg)
        raise GitError(f"git {' '.join(args[:2])}: {msg}")
    return r


AUTH = re.compile(r"Authentication failed|could not read (Username|Password)|terminal prompts disabled|"
                  r"Invalid username or password|\b40[13]\b", re.I)


def project_url(link: str) -> str:
    """'https://www.overleaf.com/project/<id>' (or the git URL, or the bare id) -> the git URL.
    A local path or file:// URL is returned as it is (the tests use a local repository)."""
    link = link.strip()
    if link.startswith("file://") or os.path.isdir(link):
        return link
    m = re.search(r"([0-9a-f]{24})", link)
    if not m:
        raise ValueError(f"not an Overleaf project link: {link}")
    return f"https://git@{OVERLEAF_HOST}/{m.group(1)}"


def is_repo(folder: Path) -> bool:
    return (folder / ".git").is_dir()


def _write_exclude(folder: Path) -> None:
    p = folder / ".git" / "info" / "exclude"
    p.parent.mkdir(parents=True, exist_ok=True)
    have = p.read_text(encoding="utf-8").splitlines() if p.exists() else []
    add = [l for l in EXCLUDE if l not in have]
    if add:
        p.write_text("\n".join(have + add) + "\n", encoding="utf-8")


def _remote_branch(folder: Path) -> str:
    r = run(folder, "ls-remote", "--symref", "origin", timeout=60)
    m = re.search(r"ref: refs/heads/(\S+)\s+HEAD", r.stdout)
    if m:
        return m.group(1)
    heads = re.findall(r"refs/heads/(\S+)", r.stdout)
    for name in ("main", "master"):
        if name in heads:
            return name
    if heads:
        return heads[0]
    raise GitError("the Overleaf project has no branch yet")


def _branch(folder: Path) -> str:
    return run(folder, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()


def connect(folder: Path, link: str) -> dict:
    folder = Path(folder)
    if is_repo(folder):
        raise GitError("this folder is already a git repository")
    url = project_url(link)
    run(folder, "init", "-q")
    try:
        run(folder, "remote", "add", "origin", url)
        _write_exclude(folder)
        run(folder, "config", "user.name", "Paper Studio")
        run(folder, "config", "user.email", "paper-studio@localhost")
        branch = _remote_branch(folder)
        run(folder, "fetch", "-q", "origin", timeout=300)
        # refuse rather than overwrite: a file here that Overleaf also has must be the same
        names = run(folder, "ls-tree", "-r", "--name-only", f"origin/{branch}").stdout.splitlines()
        differ = []
        for n in names:
            p = folder / n
            if p.exists():
                same = run(folder, "hash-object", "--", n).stdout.strip() == \
                    run(folder, "rev-parse", f"origin/{branch}:{n}").stdout.strip()
                if not same:
                    differ.append(n)
        if differ:
            raise GitError("these files exist here and on Overleaf with different content: " + ", ".join(differ))
        # -f only replaces files just shown to be identical; nothing here is tracked yet
        run(folder, "checkout", "-q", "-f", "-B", branch, "--track", f"origin/{branch}")
    except BaseException:
        _rmtree(folder / ".git")                       # leave the folder as it was
        raise
    return status(folder)


def _rmtree(path: Path) -> None:
    """Remove a folder even where Windows marks git's object files read-only."""
    def again(func, p, _exc):
        try:
            os.chmod(p, stat.S_IWRITE)
            func(p)
        except OSError:
            pass
    if not path.exists():
        return
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=again)
    else:
        shutil.rmtree(path, onerror=again)


def _changed(folder: Path) -> list[str]:
    out = run(folder, "status", "--porcelain=v1", "-uall").stdout.splitlines()
    return [l[3:].strip('"') for l in out if l.strip()]


def status(folder: Path) -> dict:
    folder = Path(folder)
    if not is_repo(folder):
        return {"connected": False}
    branch = _branch(folder)
    ahead = behind = 0
    r = run(folder, "rev-list", "--left-right", "--count", f"{branch}...origin/{branch}", check=False)
    if r.returncode == 0 and r.stdout.strip():
        ahead, behind = (int(x) for x in r.stdout.split())
    fetch_head = folder / ".git" / "FETCH_HEAD"
    return {"connected": True, "branch": branch, "ahead": ahead, "behind": behind,
            "changed": _changed(folder),
            "last_fetch": fetch_head.stat().st_mtime if fetch_head.exists() else None,
            "url": run(folder, "remote", "get-url", "origin").stdout.strip()}


def _commit_local(folder: Path) -> bool:
    if not _changed(folder):
        return False
    run(folder, "add", "-A")
    run(folder, "commit", "-q", "-m", COMMIT_MESSAGE)
    return True


def _merging(folder: Path) -> bool:
    return (folder / ".git" / "MERGE_HEAD").exists()


def pull(folder: Path) -> dict:
    folder = Path(folder)
    if _merging(folder):
        run(folder, "merge", "--abort", check=False)
    branch = _branch(folder)
    _commit_local(folder)
    run(folder, "fetch", "-q", "origin", timeout=300)
    r = run(folder, "merge", "--no-edit", "-q", f"origin/{branch}", check=False)
    if r.returncode != 0:
        files = run(folder, "diff", "--name-only", "--diff-filter=U").stdout.split()
        run(folder, "merge", "--abort", check=False)
        if files:
            raise Conflicts(files)
        raise GitError((r.stderr or r.stdout).strip())
    return status(folder)


def push(folder: Path) -> dict:
    folder = Path(folder)
    for attempt in range(2):
        pull(folder)
        st = status(folder)
        if st["ahead"] == 0:
            return st
        r = run(folder, "push", "-q", "origin", f"HEAD:{st['branch']}", check=False, timeout=300)
        if r.returncode == 0:
            run(folder, "fetch", "-q", "origin", timeout=300)
            return status(folder)
        msg = (r.stderr or r.stdout).strip()
        if AUTH.search(msg):
            raise NeedLogin(msg)
        if attempt == 0 and re.search(r"rejected|fetch first|non-fast-forward", msg, re.I):
            continue                                    # Overleaf moved on meanwhile: pull again
        raise GitError(msg)
    raise GitError("Overleaf kept changing while pushing; try again")


def theirs_and_mine(folder: Path, files: list[str]) -> list[dict]:
    """Both versions of each conflicting file, for the page to show side by side."""
    folder = Path(folder)
    branch = _branch(folder)
    out = []
    for f in files:
        mine = run(folder, "show", f"HEAD:{f}", check=False)
        theirs = run(folder, "show", f"origin/{branch}:{f}", check=False)
        out.append({"file": f, "mine": mine.stdout if mine.returncode == 0 else None,
                    "theirs": theirs.stdout if theirs.returncode == 0 else None})
    return out


def resolve(folder: Path, picks: dict[str, str]) -> dict:
    """picks: {file: 'mine' | 'theirs'} for every conflicting file."""
    folder = Path(folder)
    branch = _branch(folder)
    _commit_local(folder)
    r = run(folder, "merge", "--no-edit", "-q", f"origin/{branch}", check=False)
    if r.returncode == 0:
        return status(folder)
    files = run(folder, "diff", "--name-only", "--diff-filter=U").stdout.split()
    missing = [f for f in files if picks.get(f) not in ("mine", "theirs")]
    if missing:
        run(folder, "merge", "--abort", check=False)
        raise Conflicts(missing)
    for f in files:
        side = "--ours" if picks[f] == "mine" else "--theirs"
        if run(folder, "checkout", side, "--", f, check=False).returncode == 0:
            run(folder, "add", "--", f)
        else:                                           # the picked side deleted the file
            run(folder, "rm", "-q", "--cached", "--ignore-unmatch", "--", f)
            (folder / f).unlink(missing_ok=True)
    run(folder, "commit", "-q", "--no-edit")
    return status(folder)


def save_login(token: str, folder: Path | None = None) -> None:
    """Hand the token to git's credential store for git.overleaf.com. If this computer has no
    credential helper for Overleaf (Windows has Git Credential Manager), use git's file store."""
    token = token.strip()
    if not token or "\n" in token:
        raise ValueError("empty token")
    cwd = Path(folder) if folder else Path.home()
    url = f"https://{OVERLEAF_HOST}"
    helper = run(cwd, "config", "--get-urlmatch", "credential.helper", url, check=False).stdout.strip()
    if not helper:
        run(cwd, "config", "--global", f"credential.{url}.helper", "store")
    run(cwd, "credential", "approve",
        input=f"protocol=https\nhost={OVERLEAF_HOST}\nusername=git\npassword={token}\n\n")


def last_fetch_text(ts: float | None) -> str:
    return time.strftime("%m-%d %H:%M", time.localtime(ts)) if ts else ""
