# -*- coding: utf-8 -*-
"""本機策略庫。直讀旁邊的 md，Obsidian 與瀏覽器共用同一批檔。"""
from __future__ import annotations

import gzip
import json
import re
import sys
import threading
import traceback
import webbrowser
from datetime import datetime
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
PORT = 8765
SKIP_DIRS = {".obsidian", "web", "templates", "assets", "__pycache__"}

FM = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.S)
LI = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]")
H1 = re.compile(r"^#\s+(.+)$", re.M)
BQ = re.compile(r"^>\s*(?:貼黃：)?(.+)$", re.M)

# 里仁 / 裏仁、公孫丑 / 公孫醜：門上寫的字跟檔名常差一筆
NAME_PAIRS = (
    ("里", "裏"),
    ("為", "爲"),
    ("伪", "僞"),
    ("跖", "蹠"),
    ("丑", "醜"),
    ("啟", "啓"),
    ("众", "衆"),
    ("眾", "衆"),
    ("群", "羣"),
    ("游", "遊"),
    ("准", "準"),
    ("范", "範"),
    ("余", "餘"),
    ("发", "發"),
)


def name_variants(s: str) -> set[str]:
    out = {s}
    wave = {s}
    for a, b in NAME_PAIRS:
        nxt = set()
        for x in wave:
            if a in x:
                nxt.add(x.replace(a, b))
            if b in x:
                nxt.add(x.replace(b, a))
        wave |= nxt
        out |= nxt
    return out


def yaml_list(block: str, key: str) -> list[str]:
    m = re.search(rf"^{key}:\s*\n((?:\s+-\s+.+\n?)+)", block, re.M)
    if not m:
        line = re.search(rf"^{key}:\s*\[([^\]]*)\]", block, re.M)
        if not line:
            return []
        return [x.strip().strip("'\"") for x in line.group(1).split(",") if x.strip()]
    return [re.sub(r"^\s*-\s*", "", x).strip() for x in m.group(1).splitlines() if x.strip()]


def parse_note(path: Path) -> dict | None:
    raw = path.read_text(encoding="utf-8")
    tags, aliases = [], []
    body = raw
    fm = FM.match(raw)
    if fm:
        tags = yaml_list(fm.group(1), "tags")
        aliases = yaml_list(fm.group(1), "aliases")
        body = raw[fm.end() :]
    title_m = H1.search(body)
    title = title_m.group(1).strip() if title_m else path.stem
    tq = BQ.search(body)
    tiehuang = tq.group(1).strip() if tq else ""
    links = [x.strip() for x in LI.findall(body)]
    kind = next(
        (t for t in ("人", "書", "局", "器", "醫", "工", "制", "諸子", "文", "言", "策") if t in tags),
        "meta",
    )
    folder = path.parent.name if path.parent != ROOT else ""
    return {
        "id": path.stem,
        "title": title,
        "path": str(path.relative_to(ROOT)).replace("\\", "/"),
        "folder": folder,
        "tags": tags,
        "aliases": aliases,
        "kind": kind,
        "tiehuang": tiehuang,
        "links_raw": links,
        "body": body.strip(),
        "mtime": path.stat().st_mtime,
    }


def load_vault() -> dict:
    notes = []
    for p in ROOT.rglob("*.md"):
        if any(part in SKIP_DIRS for part in p.relative_to(ROOT).parts):
            continue
        if p.name.startswith("."):
            continue
        n = parse_note(p)
        if n:
            notes.append(n)
    alias_to_id = {}
    for n in notes:
        keys = {n["id"], n["title"], *n["aliases"]}
        for k in list(keys):
            keys |= name_variants(k)
        for k in keys:
            alias_to_id.setdefault(k, n["id"])
    for n in notes:
        resolved, seen = [], set()
        for raw in n["links_raw"]:
            rid = alias_to_id.get(raw)
            if rid and rid != n["id"] and rid not in seen:
                seen.add(rid)
                resolved.append(rid)
        n["links"] = resolved
        n.pop("links_raw", None)
    back: dict[str, list[str]] = {n["id"]: [] for n in notes}
    for n in notes:
        for t in n["links"]:
            if t in back:
                back[t].append(n["id"])
    for n in notes:
        n["backlinks"] = back.get(n["id"], [])
        n["degree"] = len(n["links"]) + len(n["backlinks"])
    notes.sort(key=lambda x: (-x["degree"], x["title"]))
    return {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "root": str(ROOT),
        "count": len(notes),
        "notes": notes,
    }


CACHE: dict = {"sig": None, "raw": b"", "gz": b""}


def vault_signature() -> tuple:
    """廉價髒檢查：只 stat 不讀。檔數＋最新 mtime＋總量＋路徑清單雜湊。"""
    count = 0
    maxmt = 0.0
    total = 0
    names = []
    for p in ROOT.rglob("*.md"):
        rel = p.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if p.name.startswith("."):
            continue
        st = p.stat()
        count += 1
        total += st.st_size
        if st.st_mtime > maxmt:
            maxmt = st.st_mtime
        names.append(rel.as_posix())
    return (count, maxmt, total, hash(tuple(sorted(names))))


def vault_payload() -> tuple[bytes, bytes]:
    """指紋沒變就直接回快取；變了才重掃全庫。"""
    sig = vault_signature()
    if CACHE["sig"] != sig:
        raw = json.dumps(load_vault(), ensure_ascii=False).encode("utf-8")
        CACHE["sig"] = sig
        CACHE["raw"] = raw
        CACHE["gz"] = gzip.compress(raw, compresslevel=6)
    return CACHE["raw"], CACHE["gz"]


class VaultServer(ThreadingHTTPServer):
    # Windows 的 SO_REUSEADDR 會讓多個實例同綁一埠、連線隨機分發——
    # 關掉才會乖乖退到下一個埠。
    allow_reuse_address = False


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        try:
            sys.stderr.write("%s\n" % (fmt % args))
            sys.stderr.flush()
        except OSError:
            pass

    def send_json(self, obj, code=200):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_vault(self):
        raw, gz = vault_payload()
        if "gzip" in self.headers.get("Accept-Encoding", ""):
            data, enc = gz, "gzip"
        else:
            data, enc = raw, None
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        if enc:
            self.send_header("Content-Encoding", enc)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_bytes(self, data: bytes, mime: str, cache=False):
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store" if not cache else "public, max-age=60")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        try:
            self._do_GET()
        except Exception:
            sys.stderr.write(traceback.format_exc())
            try:
                self.send_error(500)
            except OSError:
                pass

    def _do_GET(self):
        u = urlparse(self.path)
        path = unquote(u.path)
        if path in ("/", "/index.html"):
            p = WEB / "index.html"
            self.send_bytes(p.read_bytes(), "text/html; charset=utf-8")
            return
        if path == "/api/vault":
            self.send_vault()
            return
        if path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        if path.startswith("/web/"):
            path = path[4:]
        rel = path.lstrip("/").replace("\\", "/")
        if not rel or rel.startswith(".") or ".." in rel.split("/"):
            self.send_error(404)
            return
        fp = WEB / rel
        if fp.is_file():
            mime = {
                ".html": "text/html; charset=utf-8",
                ".css": "text/css; charset=utf-8",
                ".js": "text/javascript; charset=utf-8",
                ".svg": "image/svg+xml",
                ".png": "image/png",
                ".jpg": "image/jpeg",
            }.get(fp.suffix.lower(), "application/octet-stream")
            self.send_bytes(fp.read_bytes(), mime)
            return
        self.send_error(404)


def main():
    sys.stdout.reconfigure(encoding="utf-8") if hasattr(sys.stdout, "reconfigure") else None
    WEB.mkdir(exist_ok=True)
    if not (WEB / "index.html").is_file():
        print("找不到 web/index.html。serve.py 要放在 戰略策略庫 資料夾裡跑。")
        sys.exit(1)
    vault = load_vault()
    (ROOT / "vault.json").write_text(
        json.dumps(vault, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    port = PORT
    httpd = None
    last_err = None
    for try_port in range(PORT, PORT + 8):
        try:
            httpd = VaultServer(("127.0.0.1", try_port), Handler)
            port = try_port
            break
        except OSError as e:
            last_err = e
            httpd = None
    if httpd is None:
        print(f"埠 {PORT} 起開不了：{last_err}")
        print("多半是舊的黑窗還佔著。把先前那個「戰略策略庫」視窗關掉再雙擊一次。")
        sys.exit(1)
    url = f"http://127.0.0.1:{port}"
    print(f"庫：{vault['count']} 張筆記")
    print(f"開：{url}")
    print("這個視窗不要關。Ctrl+C 才關掉伺服器。")
    sys.stdout.flush()
    threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n關了")
        httpd.server_close()


if __name__ == "__main__":
    main()
