#!/usr/bin/env python3
"""Paper Studio — the local server.

    python3 server.py                 # opens http://127.0.0.1:7838/ in the browser
    python3 server.py --port 8000 --no-browser
    python3 server.py add <folder>    # put a paper folder on this computer's list
    python3 server.py match <folder> <zh file> <paragraph id>
                                      # mark the English of a paragraph as matching its Chinese

Standard library only. It listens on 127.0.0.1, refuses requests whose Host is not this machine and
POSTs whose Origin is not this page, and reads and writes only inside the paper folders on its list.
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from studio import files, latex, markdown, registry, section, vcs

HERE = Path(__file__).resolve().parent
WEB = HERE / "web"
mimetypes.add_type("text/javascript", ".mjs")      # pdf.js comes as ES modules; not every system knows .mjs
mimetypes.add_type("image/vnd.microsoft.icon", ".ico")
DEFAULT_PORT = 7838

OUTLINE_SKELETON = """# （论文题目）

## 三句话

- 问题：
- 方法：
- 贡献：

## 几节

1. Introduction　引言

## 各节：要让读者信什么，靠什么

| 节 | 这一节要让读者信什么 | 靠什么 |
| --- | --- | --- |
| I. 引言 |  |  |
"""


class ApiError(Exception):
    def __init__(self, status: int, payload: dict):
        super().__init__(payload)
        self.status = status
        self.payload = payload


def _paper(pid: str) -> dict:
    p = registry.get(pid)
    if not p:
        raise ApiError(404, {"error": f"没有这一篇：{pid}"})
    if not p["exists"]:
        raise ApiError(404, {"error": f"文件夹不在了：{p['path']}"})
    return p


def _rel(paper: dict, rel: str | None) -> str:
    if not rel:
        raise ApiError(400, {"error": "要写明文件"})
    try:
        files.inside(Path(paper["path"]), rel)
    except files.OutsidePaper:
        raise ApiError(400, {"error": f"不在这一篇的文件夹里：{rel}"})
    return rel


def _tex(paper: dict) -> dict:
    """The paper as the LaTeX page and Overleaf see it: rooted at the copy of the Overleaf project (the
    paper folder itself, or its "overleaf_dir" subfolder). File paths on that page are relative to this
    root, and nothing outside it can be listed, opened, compiled or sent to Overleaf from there."""
    return dict(paper, path=str(registry.overleaf_root(paper)))


def api_get(path: str, query: dict) -> dict | list:
    parts = [unquote(x) for x in path.strip("/").split("/")]
    # /api/papers
    if parts == ["api", "papers"]:
        out = registry.papers()
        tex = bool(latex.latexmk())
        for p in out:
            p["vcs"] = _vcs_status(p) if p["exists"] else {"connected": False}
            p["tex"] = tex
            p["has_notes"] = bool(section.note_files(p)) if p["exists"] else False
        return out
    if len(parts) >= 4 and parts[:2] == ["api", "p"]:
        paper = _paper(parts[2])
        what = parts[3]
        q = {k: v[0] for k, v in query.items()}
        if what == "vcs":
            return _vcs_status(paper)
        if what == "md":
            rel = _rel(paper, q.get("file"))
            text, _, ver = files.read(files.inside(Path(paper["path"]), rel))
            return {"file": rel, "version": ver, "exists": ver != files.MISSING,
                    "blocks": markdown.parse(text)}
        if what == "sections":
            return section.list_sections(paper)
        if what == "section":
            return section.load_section(paper, _rel(paper, q.get("file")))
        if what == "notes":
            return section.list_notes(paper)
        if what == "versions":
            root = Path(paper["path"])
            out = {rel: files.version(files.inside(root, rel)) for rel in section.watched(paper)}
            if q.get("also"):                           # the file open on the LaTeX page
                tp = _tex(paper)
                rel = _rel(tp, q["also"])
                out[rel] = files.version(files.inside(Path(tp["path"]), rel))
            return out
        # the LaTeX page: everything here is inside the copy of the Overleaf project
        tp = _tex(paper)
        if what == "tree":
            return {"files": latex.tree(tp), "tex": bool(latex.latexmk())}
        if what == "file":
            rel = _rel(tp, q.get("path"))
            if latex.kind(rel) != "text":
                raise ApiError(400, {"error": f"不是文本文件：{rel}"})
            text, newline, ver = files.read(files.inside(Path(tp["path"]), rel))
            return {"path": rel, "version": ver, "text": text}
        if what == "raw":
            rel = _rel(tp, q.get("path"))
            p = files.inside(Path(tp["path"]), rel)
            if not p.is_file():
                raise ApiError(404, {"error": f"没有这个文件：{rel}"})
            return Raw(p.read_bytes(), mimetypes.guess_type(p.name)[0] or "application/octet-stream")
        if what == "pdf":
            p = latex.pdf_path(tp, _rel(tp, q.get("main")))
            if not p.is_file():
                raise ApiError(404, {"error": "还没有编译过"})
            return Raw(p.read_bytes(), "application/pdf")
        if what == "pdfinfo":
            return latex.last_pdf(tp, _rel(tp, q.get("main")))
    raise ApiError(404, {"error": f"没有这个地址：{path}"})


class Raw:
    """A response that is a file's bytes, not JSON."""

    def __init__(self, data: bytes, ctype: str):
        self.data, self.ctype = data, ctype


def api_post(path: str, body: dict) -> dict | list:
    parts = [unquote(x) for x in path.strip("/").split("/")]
    if parts == ["api", "papers"]:
        try:
            return registry.add(str(body.get("path", "")))
        except ValueError as e:
            raise ApiError(400, {"error": str(e)})
    if parts == ["api", "papers", "remove"]:
        registry.remove(str(body.get("id", "")))
        return {"ok": True}
    if len(parts) == 4 and parts[:2] == ["api", "p"] and parts[3] == "op":
        paper = _paper(parts[2])
        return do_op(paper, body)
    if len(parts) == 4 and parts[:2] == ["api", "p"] and parts[3] == "vcs":
        paper = _paper(parts[2])
        return do_vcs(paper, body)
    if len(parts) == 4 and parts[:2] == ["api", "p"] and parts[3] == "compile":
        tp = _tex(_paper(parts[2]))
        try:
            return latex.compile(tp, _rel(tp, body.get("main")), str(body.get("engine") or "pdflatex"))
        except ValueError as e:
            raise ApiError(400, {"error": str(e)})
    raise ApiError(404, {"error": f"没有这个地址：{path}"})


def _vcs_status(paper: dict) -> dict:
    try:
        st = vcs.status(registry.overleaf_root(paper))
    except vcs.GitError as e:
        return {"connected": False, "error": str(e)}
    st["last_fetch_text"] = vcs.last_fetch_text(st.get("last_fetch"))
    return st


def do_vcs(paper: dict, b: dict) -> dict:
    """Overleaf: connect | pull | push | resolve | login. Runs under the same lock as every save, so
    a merge never interleaves with a save from the page. Git only ever runs in the copy of the Overleaf
    project (registry.overleaf_root), never in the paper folder around it."""
    op = b.get("op")
    root = registry.overleaf_root(paper)
    try:
        with files.LOCK:
            if op == "login":
                vcs.save_login(str(b.get("token", "")), root if root.is_dir() else None)
                return {"ok": True}
            if op == "connect":
                root.mkdir(parents=True, exist_ok=True)     # a subfolder for the copy may not exist yet
                st = vcs.connect(root, str(b.get("link", "")))
            elif op == "pull":
                st = vcs.pull(root)
            elif op == "push":
                st = vcs.push(root)
            elif op == "resolve":
                st = vcs.resolve(root, dict(b.get("picks") or {}))
            else:
                raise ApiError(400, {"error": f"不认识的操作：{op}"})
        st["last_fetch_text"] = vcs.last_fetch_text(st.get("last_fetch"))
        return st
    except vcs.NeedLogin as e:
        raise ApiError(401, {"error": "login", "detail": str(e)[-300:]})
    except vcs.Conflicts as c:
        raise ApiError(409, {"error": "conflicts", "files": c.files, "both": vcs.theirs_and_mine(root, c.files)})
    except (vcs.GitError, ValueError) as e:
        raise ApiError(400, {"error": str(e)[-600:]})


def do_op(paper: dict, b: dict) -> dict:
    op = b.get("op")
    root = Path(paper["path"])
    try:
        if op == "replace_lines":
            rel = _rel(paper, b.get("file"))
            start, end, text = int(b["start"]), int(b["end"]), str(b.get("text", ""))
            ver = files.edit(root, rel, b.get("version"), lambda old: markdown.replace_lines(old, start, end, text))
            return {"versions": {rel: ver}}
        if op == "write_file":                          # the LaTeX page's editor: inside the Overleaf copy
            tp = _tex(paper)
            rel = _rel(tp, b.get("file"))
            if latex.kind(rel) != "text":
                raise ApiError(400, {"error": f"不是文本文件：{rel}"})
            text = str(b.get("text", ""))
            return {"versions": {rel: files.edit(Path(tp["path"]), rel, b.get("version"), lambda old: text)}}
        if op == "create_outline":
            rel = f"{paper['zh_dir']}/outline.md"
            if files.version(files.inside(root, rel)) != files.MISSING:
                raise ApiError(400, {"error": "已经有大纲了"})
            return {"versions": {rel: files.write(files.inside(root, rel), OUTLINE_SKELETON)}}
        zh_rel = _rel(paper, b.get("file"))
        pid = str(b.get("id", ""))
        if op == "set_zh":
            return {"versions": {zh_rel: section.set_zh(paper, zh_rel, pid, str(b.get("text", "")), b.get("version"))}}
        if op == "set_title":
            return {"versions": {zh_rel: section.set_title(paper, zh_rel, pid, str(b.get("title", "")), b.get("version"))}}
        if op == "add_para":
            new_id, ver = section.add_para(paper, zh_rel, b.get("after") or None, str(b.get("title", "")), b.get("version"))
            return {"id": new_id, "versions": {zh_rel: ver}}
        if op == "set_en":
            tex = section.tex_for(paper, zh_rel)
            return {"versions": {tex: section.set_en(paper, zh_rel, pid, str(b.get("text", "")), b.get("version"))}}
        if op == "mark_match":
            return {"versions": {f"{paper['zh_dir']}/status.json": section.mark_match(paper, zh_rel, pid)}}
        if op == "add_comment":
            ver = section.add_comment(paper, pid, str(b.get("who", "")) or "你", str(b.get("text", "")))
            return {"versions": {f"{paper['zh_dir']}/comments.md": ver}}
    except files.Conflict as c:
        raise ApiError(409, {"error": "conflict", "file": c.rel, "current": c.current})
    except (KeyError, ValueError) as e:
        raise ApiError(400, {"error": str(e)})
    raise ApiError(400, {"error": f"不认识的操作：{op}"})


class Handler(BaseHTTPRequestHandler):
    server_version = "PaperStudio/0.1"

    def log_message(self, fmt, *args):  # quiet: only errors (and none when there is no console)
        if sys.stderr and args and str(args[1]).startswith(("4", "5")):
            sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    # -- guards
    def _host_ok(self) -> bool:
        host = (self.headers.get("Host") or "").lower()
        port = self.server.server_address[1]
        return host in {f"127.0.0.1:{port}", f"localhost:{port}", f"[::1]:{port}"}

    def _origin_ok(self) -> bool:
        origin = self.headers.get("Origin")
        port = self.server.server_address[1]
        return origin in {f"http://127.0.0.1:{port}", f"http://localhost:{port}", f"http://[::1]:{port}"}

    def _send(self, status: int, body: bytes, ctype: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, data) -> None:
        self._send(status, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    # -- methods
    def do_GET(self):
        if not self._host_ok():
            return self._json(403, {"error": "host"})
        url = urlparse(self.path)
        if url.path.startswith("/api/"):
            try:
                res = api_get(url.path, parse_qs(url.query))
                if isinstance(res, Raw):
                    return self._send(200, res.data, res.ctype)
                return self._json(200, res)
            except ApiError as e:
                return self._json(e.status, e.payload)
            except Exception as e:  # noqa: BLE001 — report, do not crash the server
                return self._json(500, {"error": f"{type(e).__name__}: {e}"})
        rel = "index.html" if url.path in ("/", "") else unquote(url.path.lstrip("/"))
        try:
            f = files.inside(WEB, rel)
        except files.OutsidePaper:
            return self._json(404, {"error": "not found"})
        if not f.is_file():
            return self._json(404, {"error": "not found"})
        ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript",):
            ctype += "; charset=utf-8"
        self._send(200, f.read_bytes(), ctype)

    def do_POST(self):
        if not self._host_ok() or not self._origin_ok():
            return self._json(403, {"error": "origin"})
        if not (self.headers.get("Content-Type") or "").startswith("application/json"):
            return self._json(415, {"error": "json only"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
            return self._json(200, api_post(urlparse(self.path).path, body))
        except ApiError as e:
            return self._json(e.status, e.payload)
        except Exception as e:  # noqa: BLE001
            return self._json(500, {"error": f"{type(e).__name__}: {e}"})


def serve(port: int | None, open_browser: bool) -> None:
    """No --port: 7838, or the next free one of the 20 after it. --port given: that port or nothing,
    so a tunnel or shortcut that points at it never ends up at a different server."""
    candidates = [port] if port else range(DEFAULT_PORT, DEFAULT_PORT + 20)
    httpd = None
    for p in candidates:
        try:
            httpd = ThreadingHTTPServer(("127.0.0.1", p), Handler)
            break
        except OSError:
            continue
    if httpd is None:
        sys.exit(f"port {port} is taken" if port else f"ports {DEFAULT_PORT}-{DEFAULT_PORT + 19} are all taken")
    url = f"http://127.0.0.1:{httpd.server_address[1]}/"
    print(f"Paper Studio: {url}   (Ctrl+C to stop)", flush=True)
    if open_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


def main(argv=None) -> None:
    for stream in (sys.stdout, sys.stderr):        # a Windows console in GBK must not crash on a name
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Paper Studio local server")
    sub = ap.add_subparsers(dest="cmd")
    a = sub.add_parser("add", help="put a paper folder on this computer's list")
    a.add_argument("folder")
    m = sub.add_parser("match", help="mark the English of a paragraph as matching its Chinese")
    m.add_argument("folder")
    m.add_argument("zh_file", help="e.g. zh/01_introduction.md")
    m.add_argument("id", help="e.g. intro-2")
    ap.add_argument("--port", type=int, default=None, help=f"exactly this port (default: {DEFAULT_PORT} or the next free one)")
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd == "add":
        p = registry.add(args.folder)
        print(f"added: {p['name']}  ({p['path']})")
        return
    if args.cmd == "match":
        folder = Path(args.folder).expanduser().resolve()
        s = registry.settings(folder)
        paper = {"path": str(folder), "zh_dir": s["zh_dir"], "tex_dir": s["tex_dir"]}
        section.mark_match(paper, args.zh_file, args.id)
        print(f"marked {args.id} as matching")
        return
    serve(args.port, not args.no_browser)


if __name__ == "__main__":
    main()
