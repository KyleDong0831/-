# -*- coding: utf-8 -*-
"""接手頁。把接棒.md、資料字典.md、總庫.db 的即時列數渲成一頁。

  py -3 -X utf8 中國系統學/_接棒頁.py
    → 中國系統學/_庫/接棒.html

色只從 翰林/色.json 取名，原始碼不寫色碼。INK 與 colors() 同 戰略策略庫/系統學/_頁.py。
接棒.md 或總庫.db 不在，仍出頁。
"""
import html
import json
import re
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
KU = HERE / "_庫"
INK = {"paper": "白天案", "ink": "松煙", "zu": "鏃綠", "wei": "甲韋", "shuang": "刃霜", "zhu": "紅纓"}
TITLE = "接棒"
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
PATH_RE = re.compile("C:[\\\\/]Users\\b[^\\s'\"<>]*", re.I)
LIST_RE = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")
HR_RE = re.compile(r"^\s*([-*_])\1{2,}\s*$")
FENCE_RE = re.compile(r"^```")
HEAD_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
SEP_CELL = re.compile(r":?-{3,}:?")


def esc(s):
    return html.escape(str(s), quote=True)


def q(name):
    return '"' + str(name).replace('"', '""') + '"'


def colors():
    inks = json.loads((ROOT / "翰林" / "色.json").read_text(encoding="utf-8"))["inks"]
    return {k: inks[v]["hex"] for k, v in INK.items()}


def author_name():
    path = ROOT / "戰略策略庫" / "系統學" / "中國系統學.md"
    if not path.is_file():
        return ""
    text = path.read_text(encoding="utf-8")
    m = re.search(r"^([\u4e00-\u9fff]{2})的書", text, re.M)
    return m.group(1) if m else ""


def ban_tokens():
    path = ROOT / "工坊" / "仗" / "1203_系統學接棒" / "1令" / "_分曹包_系統學接棒_20261203.md"
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8")
    m = re.search(r"禁字表至少含：([^。\n]+)", text)
    if not m:
        return []
    found = []
    for part in m.group(1).split("、"):
        for tok in re.findall(r"`([^`]+)`", part):
            if tok.endswith(".md") or tok.startswith("戰略策略庫"):
                continue
            if tok and tok not in found:
                found.append(tok)
    found.sort(key=len, reverse=True)
    return found


def scrub(text, name, tokens):
    text = EMAIL_RE.sub("〔略〕", text)
    text = PATH_RE.sub("〔本機〕", text)
    for tok in tokens:
        if tok:
            text = text.replace(tok, "〔略〕")
    if name:
        text = text.replace(name, "作者")
    return text


def find_bad(text, name, tokens):
    bad = []
    if name and name in text:
        bad.append("本名")
    if EMAIL_RE.search(text):
        bad.append("email")
    if PATH_RE.search(text):
        bad.append("路徑")
    if any(tok and tok in text for tok in tokens):
        bad.append("禁字")
    return bad


def inline(raw):
    s = str(raw)
    out = []
    i = 0
    n = len(s)
    while i < n:
        if s[i] == "`":
            j = s.find("`", i + 1)
            if j < 0:
                out.append(esc(s[i:]))
                break
            out.append("<code>" + esc(s[i + 1:j]) + "</code>")
            i = j + 1
            continue
        if s.startswith("**", i):
            j = s.find("**", i + 2)
            if j >= 0:
                out.append("<strong>" + inline(s[i + 2:j]) + "</strong>")
                i = j + 2
                continue
        if s[i] == "[":
            m = re.match(r"\[([^\]]+)\]\(([^)\s]+)\)", s[i:])
            if m:
                url = m.group(2)
                if re.match(r"(?i)(?:javascript|data):", url):
                    out.append(esc(m.group(1)))
                else:
                    out.append('<a href="' + esc(url) + '">' + inline(m.group(1)) + "</a>")
                i += m.end()
                continue
        nxt = i + 1
        while nxt < n and s[nxt] not in "`[*":
            nxt += 1
        out.append(esc(s[i:nxt]))
        i = nxt
    return "".join(out)


def is_cjk(ch):
    return "\u4e00" <= ch <= "\u9fff"


def join_lines(parts):
    out = parts[0]
    for part in parts[1:]:
        if out and part and (is_cjk(out[-1]) or is_cjk(part[0])):
            out += part
        else:
            out += " " + part
    return out


def split_row(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def render_table(lines):
    parsed = [split_row(line) for line in lines if line.strip()]
    if not parsed:
        return ""
    body = parsed
    if len(parsed) >= 2 and all(SEP_CELL.fullmatch(c or "") for c in parsed[1]):
        head = parsed[0]
        body = parsed[2:]
    else:
        head = parsed[0]
        body = parsed[1:]
    width = max(len(head), max((len(r) for r in body), default=0))
    head = head + [""] * (width - len(head))
    th = "".join("<th>" + inline(c) + "</th>" for c in head)
    trs = []
    for row in body:
        cells = row + [""] * (width - len(row))
        trs.append("<tr>" + "".join("<td>" + inline(c) + "</td>" for c in cells[:width]) + "</tr>")
    table = (
        '<div class="frame"><div class="scroll"><table><tr>'
        + th
        + "</tr>"
        + "".join(trs)
        + "</table></div></div>"
    )
    if len(body) > 12:
        table = '<details class="fold"><summary>表　' + str(len(body)) + " 列</summary>" + table + "</details>"
    return table


def render_items(items):
    if not items:
        return ""
    base = items[0][0]
    tag = "ol" if re.match(r"\d", items[0][1]) else "ul"
    parts = ["<" + tag + ">"]
    i = 0
    while i < len(items):
        ind, _marker, text = items[i]
        if ind < base:
            break
        if ind > base:
            i += 1
            continue
        j = i + 1
        while j < len(items) and items[j][0] > base:
            j += 1
        child_items = items[i + 1:j]
        child = render_items(child_items) if child_items else ""
        parts.append("<li>" + inline(text) + child + "</li>")
        i = j
    parts.append("</" + tag + ">")
    return "".join(parts)


def render_md(text, fold_h2=False, live=None):
    lines = text.splitlines()
    out = []
    i = 0
    open_fold = False

    def close_fold():
        nonlocal open_fold
        if open_fold:
            out.append("</div></details>")
            open_fold = False

    while i < len(lines):
        line = lines[i]
        if FENCE_RE.match(line.strip()):
            i += 1
            buf = []
            while i < len(lines) and not FENCE_RE.match(lines[i].strip()):
                buf.append(lines[i])
                i += 1
            if i < len(lines):
                i += 1
            out.append("<pre><code>" + esc("\n".join(buf)) + "</code></pre>")
            continue
        if HR_RE.match(line):
            out.append("<hr>")
            i += 1
            continue
        if line.strip().startswith("|"):
            buf = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                buf.append(lines[i])
                i += 1
            out.append(render_table(buf))
            continue
        hm = HEAD_RE.match(line)
        if hm:
            level = len(hm.group(1))
            title = hm.group(2).strip()
            if fold_h2 and level == 2:
                close_fold()
                n = None if not live else live.get(title)
                meta = "即時缺" if n is None else "即時 " + str(n)
                out.append(
                    '<details class="fold"><summary>'
                    + inline(title)
                    + '　<span class="meta">'
                    + esc(meta)
                    + '</span></summary><div class="foldbody">'
                )
                open_fold = True
            else:
                if level < 2:
                    close_fold()
                tag = "h" + str(min(level + 2, 4))
                out.append("<" + tag + ">" + inline(title) + "</" + tag + ">")
            i += 1
            continue
        if line.lstrip().startswith(">"):
            buf = []
            while i < len(lines) and lines[i].lstrip().startswith(">"):
                buf.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            buf = [x for x in buf if x.strip()]
            if buf:
                out.append("<blockquote>" + inline(join_lines(buf)) + "</blockquote>")
            continue
        if LIST_RE.match(line):
            items = []
            while i < len(lines):
                m = LIST_RE.match(lines[i])
                if not m:
                    break
                items.append((len(m.group(1)), m.group(2), m.group(3)))
                i += 1
            out.append(render_items(items))
            continue
        if not line.strip():
            i += 1
            continue
        buf = []
        while i < len(lines) and lines[i].strip():
            nxt = lines[i]
            if (
                FENCE_RE.match(nxt.strip())
                or HR_RE.match(nxt)
                or nxt.strip().startswith("|")
                or HEAD_RE.match(nxt)
                or nxt.lstrip().startswith(">")
                or LIST_RE.match(nxt)
            ):
                break
            buf.append(nxt.strip())
            i += 1
        if buf:
            out.append("<p>" + inline(join_lines(buf)) + "</p>")
    close_fold()
    return "\n".join(out)


def read_text(path):
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8-sig")


def dict_counts(text):
    out = {}
    name = None
    if not text:
        return out
    for line in text.splitlines():
        m = re.match(r"^##\s+(\S+)\s*$", line)
        if m:
            name = m.group(1)
            out.setdefault(name, None)
        m2 = re.match(r"^-\s*列數：\s*(\d+)\s*$", line)
        if m2 and name:
            out[name] = int(m2.group(1))
    return out


def annotate_counts(text, live):
    if not text:
        return ""
    lines = []
    current = None
    for line in text.splitlines():
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            current = m.group(1).strip()
        m2 = re.match(r"^(-\s*列數：\s*)(\d+)(\s*)$", line)
        if m2 and current:
            n = None if not live else live.get(current)
            mark = "缺" if n is None else str(n)
            line = m2.group(1) + m2.group(2) + "（即時 " + mark + "）"
        lines.append(line)
    return "\n".join(lines)


def read_db(path):
    if not path.is_file():
        return {"error": "總庫.db 未落地", "rows": [], "when": None}
    try:
        con = sqlite3.connect(str(path))
    except sqlite3.Error:
        return {"error": "總庫.db 讀不到", "rows": [], "when": None}
    try:
        con.execute("PRAGMA query_only = ON")
        listed = con.execute(
            "SELECT type, name FROM sqlite_master "
            "WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
        rows = []
        for typ, name in listed:
            try:
                n = con.execute("SELECT COUNT(*) FROM " + q(name)).fetchone()[0]
            except sqlite3.Error:
                n = None
            rows.append((typ, name, n))
        when = None
        have = {name for _typ, name, _n in rows}
        if "總_中繼" in have:
            cols = [r[1] for r in con.execute("PRAGMA table_info(" + q("總_中繼") + ")")]
            if "出時" in cols:
                got = con.execute("SELECT " + q("出時") + " FROM " + q("總_中繼") + " LIMIT 1").fetchone()
                when = got[0] if got else None
        return {"error": "", "rows": rows, "when": when}
    except sqlite3.Error:
        return {"error": "總庫.db 讀不到", "rows": [], "when": None}
    finally:
        con.close()


def first_para(text):
    buf = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            if buf:
                break
            continue
        if s.startswith("#") or s.startswith("```") or s.startswith("|") or s.startswith(">") or LIST_RE.match(s):
            if buf:
                break
            continue
        buf.append(s)
    return join_lines(buf) if buf else ""


def machine_steps():
    path = ROOT / "open_xitong.py"
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8")
    steps = []
    for rel, args in re.findall(r'\("([^"]+)",\s*\[([^\]]*)\]\)', text):
        got = re.findall(r'"([^"]*)"', args)
        steps.append(rel if not got else rel + " " + " ".join(got))
    return steps


def how_open():
    items = []
    if (ROOT / "打開系統學.bat").is_file():
        items.append(("整攤", "雙擊根目錄 <code>打開系統學.bat</code>。它跑 <code>open_xitong.py</code>，腳本不在就印跳過，然後開本機頁。"))
    else:
        items.append(("整攤", "<code>打開系統學.bat</code> 未落地。"))
    items.append(("這一頁", "<code>py -3 -X utf8 中國系統學/_接棒頁.py</code> 寫出 <code>中國系統學/_庫/接棒.html</code>。"))
    pages = [
        "中國系統學/中國系統學.html",
        "戰略策略庫/系統學/系統學.html",
        "中國系統學/_庫/接棒.html",
    ]
    bits = []
    for rel in pages:
        if rel.endswith("接棒.html") or (ROOT / rel).is_file():
            bits.append("<code>" + esc(rel) + "</code>")
        else:
            bits.append("<code>" + esc(rel) + "</code>（未落地）")
    items.append(("本機頁", "、".join(bits)))
    items.append(("查", "<code>py -3 -X utf8 中國系統學/_總庫.py 查 詞</code>。欄義在 <code>中國系統學/_庫/資料字典.md</code>。"))
    art = "https://claude.ai/artifact/JFkFKC5qrRgysstW7jUoyg"
    items.append(("已發", '料櫃頁 <a href="' + art + '">' + art + "</a>。這一頁的 Artifact 網址在 <code>open_xitong.py</code> 的 ARTIFACT_接棒，現在是空的。"))
    return items


def count_table(rows, dcounts):
    seen = set()
    body = []
    for typ, name, n in rows:
        seen.add(name)
        d = dcounts.get(name) if name in dcounts else None
        known = name in dcounts
        body.append((name, "視圖" if typ == "view" else "表", n, d if known else None, known))
    for name in sorted(dcounts):
        if name not in seen:
            body.append((name, "庫無", None, dcounts[name], True))
    trs = []
    for name, kind, n, d, known in body:
        if n is None or not known or d is None:
            diff = None
            gap = True
        else:
            diff = n - d
            gap = diff != 0
        cls = ' class="gap"' if gap else ""
        diff_cell = '<td class="num">缺</td>' if diff is None else '<td class="num">' + str(diff) + "</td>"
        live_cell = '<td class="num">缺</td>' if n is None else '<td class="num">' + str(n) + "</td>"
        dict_cell = '<td class="num">缺</td>' if not known or d is None else '<td class="num">' + str(d) + "</td>"
        trs.append(
            "<tr" + cls + "><td>" + esc(name) + "</td><td>" + esc(kind) + "</td>"
            + live_cell + dict_cell + diff_cell + "</tr>"
        )
    head = "<tr><th>表</th><th>型</th><th class=\"num\">即時</th><th class=\"num\">字典</th><th class=\"num\">差</th></tr>"
    return (
        '<div class="frame"><div class="scroll"><table class="nums">'
        + head
        + "".join(trs)
        + "</table></div></div>"
    )


CSS = """
*{box-sizing:border-box}
html{background:var(--paper)}
html,body{margin:0}
body{background:var(--paper);color:var(--ink);font-family:var(--body);font-size:16px;line-height:1.75;overflow-wrap:anywhere}
.wrap{width:100%;max-width:880px;margin:0 auto;padding:28px 16px 72px;background:var(--paper);min-width:0}
h1,h2,h3,h4{font-family:var(--disp);font-weight:700;line-height:1.3;margin:0;overflow-wrap:anywhere}
h1{font-size:clamp(32px,8vw,56px);letter-spacing:.04em}
h2{font-size:clamp(22px,4vw,32px);border-bottom:1.5px solid var(--ink);padding-bottom:6px;margin-bottom:12px}
h3{font-size:20px;margin:16px 0 8px}
h4{font-size:16px;margin:12px 0 6px}
p{margin:0 0 10px}
a{color:inherit}
code{font-family:var(--mono);font-size:.86em;background:var(--wash);padding:1px 5px;border-radius:3px;overflow-wrap:anywhere}
pre{white-space:pre-wrap;overflow-wrap:anywhere;word-break:break-word;max-width:100%;margin:0 0 12px;background:var(--sheet);padding:10px 12px;border:1px solid var(--line)}
pre code{background:transparent;padding:0}
blockquote{margin:0 0 12px;padding:4px 0 4px 12px;border-left:3px solid var(--zu);font-family:var(--disp)}
hr{border:0;border-top:1px solid var(--line);margin:16px 0}
ul,ol{margin:0 0 12px;padding-left:1.2em}
li{margin:2px 0}
.eyebrow{font-size:13px;letter-spacing:.18em;color:var(--soft)}
.top{border-bottom:3px double var(--ink);padding-bottom:18px;margin-bottom:8px}
.thesis{font-family:var(--disp);font-size:clamp(18px,2.4vw,24px);line-height:1.6;max-width:36em;margin-top:10px}
.counts{display:flex;flex-wrap:wrap;gap:6px 18px;margin-top:14px;font-size:14px;color:var(--soft);font-variant-numeric:tabular-nums}
.counts b{color:var(--ink);font-family:var(--disp);font-size:22px;font-weight:700;margin-right:4px}
section{margin-top:32px;min-width:0;max-width:100%}
.lede{color:var(--soft);max-width:42em}
.miss{color:var(--zhu)}
.open{display:flex;flex-direction:column;gap:10px;margin:0}
.open div{display:grid;grid-template-columns:4.5em minmax(0,1fr);gap:4px 12px;align-items:baseline}
dt{font-family:var(--disp);font-weight:700}
dd{margin:0;min-width:0}
.frame{display:grid;grid-template-columns:minmax(0,1fr);width:100%;min-width:0}
.scroll{overflow-x:auto;max-width:100%;min-width:0}
table{border-collapse:collapse;width:max-content;min-width:100%;font-size:14px;line-height:1.55}
th,td{text-align:left;vertical-align:top;padding:6px 8px;border-bottom:1px solid var(--line)}
th{font-weight:500;font-size:12px;letter-spacing:.08em;color:var(--soft);border-bottom:1.5px solid var(--ink);white-space:nowrap}
.scroll td{white-space:nowrap}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
tr.gap td:first-child{box-shadow:inset 3px 0 0 var(--zhu)}
tr.gap .num{color:var(--zhu)}
details.fold{border-top:1px solid var(--line);padding:6px 0}
summary{cursor:pointer;font-family:var(--disp);font-weight:700;overflow-wrap:anywhere}
summary .meta{font-family:var(--body);font-weight:400;color:var(--soft);font-size:13px}
.foldbody{padding:8px 0 4px;min-width:0}
footer{margin-top:36px;padding-top:14px;border-top:3px double var(--ink);color:var(--soft);font-size:13px;display:flex;flex-direction:column;gap:4px}
footer p{margin:0}
"""


def css_text():
    c = colors()
    root = ";".join("--" + k + ":" + c[k] for k in ("paper", "ink", "zu", "wei", "shuang", "zhu"))
    extra = (
        "--sheet:color-mix(in srgb,var(--paper) 55%,white);"
        "--line:color-mix(in srgb,var(--ink) 22%,var(--paper));"
        "--soft:color-mix(in srgb,var(--ink) 62%,var(--paper));"
        "--wash:color-mix(in srgb,var(--zu) 12%,var(--paper));"
        '--disp:"Noto Serif TC","Songti TC","PMingLiU",serif;'
        '--body:"Noto Sans TC","PingFang TC","Microsoft JhengHei",sans-serif;'
        '--mono:ui-monospace,"Cascadia Mono",Consolas,monospace;'
        "color-scheme:light"
    )
    return ":root{" + root + ";" + extra + "}" + CSS


def dl(items):
    rows = []
    for key, html_dd in items:
        rows.append("<div><dt>" + esc(key) + "</dt><dd>" + html_dd + "</dd></div>")
    return '<dl class="open">' + "".join(rows) + "</dl>"


def build():
    name = author_name()
    tokens = ban_tokens()
    doc_path = HERE / "接棒.md"
    dict_path = KU / "資料字典.md"
    db_path = KU / "總庫.db"
    doc = read_text(doc_path)
    dictionary = read_text(dict_path)
    db = read_db(db_path)
    dcounts = dict_counts(dictionary)
    live = {name_: n for _typ, name_, n in db["rows"] if n is not None}
    tables = [(n, c) for typ, n, c in db["rows"] if typ == "table"]
    views = [(n, c) for typ, n, c in db["rows"] if typ == "view"]
    total = sum(c for _n, c in tables if c is not None)
    missing_n = sum(1 for _n, c in tables if c is None)

    if doc:
        thesis = first_para(doc) or "這一頁給接手的人看《中國系統學》：書、料櫃、總庫怎麼接。"
        doc_html = render_md(doc)
    else:
        thesis = "這一頁給接手的人看《中國系統學》：書、料櫃、總庫怎麼接。"
        doc_html = '<p class="miss">接棒.md 未落地</p>'
    if dictionary:
        dict_html = render_md(annotate_counts(dictionary, live), fold_h2=True, live=live)
    else:
        dict_html = '<p class="miss">資料字典.md 未落地</p>'

    if db["error"]:
        counts = '<div class="counts"><span class="miss">' + esc(db["error"]) + "，即時列數缺</span></div>"
        count_block = '<p class="miss">' + esc(db["error"]) + "</p>"
    else:
        when = esc(db["when"]) if db["when"] else "缺"
        extra = ""
        if missing_n:
            extra = "（" + str(missing_n) + " 張表的列數缺，未併進加總）"
        counts = (
            '<div class="counts"><span><b>' + str(len(tables)) + "</b>張表</span>"
            "<span><b>" + str(len(views)) + "</b>張視圖</span>"
            "<span><b>" + str(total) + "</b>列，表的列數加總，視圖不併進" + extra + "</span>"
            "<span>出時 " + when + "</span></div>"
        )
        count_block = count_table(db["rows"], dcounts)

    steps = machine_steps()
    step_html = ""
    if steps:
        lis = "".join("<li><code>" + esc(s) + "</code></li>" for s in steps)
        step_html = '<details class="fold"><summary>機的順序　' + str(len(steps)) + " 步</summary><ol>" + lis + "</ol></details>"

    parts = [
        "<title>" + TITLE + "</title>",
        '<meta name="claude:viewport-fit-sides" content="cover">',
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+TC:wght@500;700;900&family=Noto+Sans+TC:wght@400;500;700&display=swap">',
        "<style>" + css_text() + "</style>",
        '<div class="wrap" lang="zh-Hant">',
        '<header class="top"><div class="eyebrow">中國系統學・接手</div><h1>' + TITLE + "</h1>",
        '<p class="thesis">' + inline(thesis) + "</p>",
        counts,
        "</header>",
        "<section><h2>怎麼開</h2>",
        dl(how_open()),
        step_html,
        "</section>",
        "<section><h2>即時列數</h2>",
        '<p class="lede">即時是這次對總庫.db 下的 COUNT(*)。字典是資料字典.md 寫的列數。差＝即時減字典。差不為 0，或其中一邊缺，那一列標出來。</p>',
        count_block,
        "</section>",
        "<section><h2>接棒文件</h2>",
        doc_html,
        "</section>",
        "<section><h2>資料字典</h2>",
        dict_html,
        "</section>",
        "<footer><p>機 <code>中國系統學/_接棒頁.py</code>　字典 <code>中國系統學/_庫/資料字典.md</code>　庫 <code>中國系統學/_庫/總庫.db</code></p>",
        "<p>列數在產生這一頁時向資料庫現數。字典若舊，差不為 0。</p></footer>",
        "</div>",
    ]
    page = "\n".join(parts)
    page = scrub(page, name, tokens)
    bad = find_bad(page, name, tokens)
    if bad:
        print("頁面命中禁字：" + "、".join(bad))
        sys.exit(1)
    sample = "a@" + "b.co "
    sample += "C:" + "\\" + "Users" + "\\" + "x "
    sample += "C:" + "/Users/" + "x "
    if name:
        sample += name
    sample += "".join(tokens)
    cleaned = scrub(sample, name, tokens)
    bad = find_bad(cleaned, name, tokens)
    if bad:
        print("遮罩自測未過：" + "、".join(bad))
        sys.exit(1)
    return page, {
        "tables": len(tables),
        "views": len(views),
        "total": total,
        "doc": doc is not None,
        "db_error": db["error"],
    }


def check_page(text):
    low = text.lower()
    for tag in ("<!doctype", "<html", "<head", "<body"):
        if tag in low:
            print("頁內有標籤 " + tag)
            return False
    raw = text.encode("utf-8")
    head = raw[:8192]
    if b"<title>" not in head:
        print("title 不在檔頭 8KB")
        return False
    m = re.search(br"<title>([^<]*)</title>", head)
    if not m:
        print("title 未閉合於檔頭 8KB")
        return False
    title = m.group(1).decode("utf-8")
    if not (2 <= len(title) <= 4):
        print("title 字數 " + str(len(title)))
        return False
    if "Noto+Serif+TC" not in text or "Noto+Sans+TC" not in text:
        print("字型連結不在")
        return False
    if "body{background:var(--paper)" not in text.replace(" ", ""):
        print("body 沒有底色")
        return False
    return True


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    page, info = build()
    if not check_page(page):
        return 1
    KU.mkdir(exist_ok=True)
    out = KU / "接棒.html"
    out.write_text(page, encoding="utf-8", newline="\n")
    size = out.stat().st_size
    if info["db_error"]:
        db_note = info["db_error"]
    else:
        db_note = "表 " + str(info["tables"]) + "　視圖 " + str(info["views"]) + "　表列加總 " + str(info["total"])
    doc_note = "接棒.md 在" if info["doc"] else "接棒.md 未落地"
    print("接棒.html " + str(size) + " bytes　title " + TITLE + "　" + doc_note + "　" + db_note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
