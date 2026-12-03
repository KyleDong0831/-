# -*- coding: utf-8 -*-
"""總目生成器。掃全庫 → 寫 總目.md。

函 → 書 → 篇 三層全目錄，外加查漏（無人連入／沒上架／死連／史館）。
灌完跑一次：python _make_zongmu.py
總目.md 是產物，手改會被洗掉。要改架構去改 架閣.md。
"""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT.parent / "源"
SKIP_DIRS = {".obsidian", "web", "templates", "assets", "__pycache__"}
META = {"00_入口", "架閣", "庫規", "總目", "專案日志"}

FM = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.S)
LI = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]")
ALI = re.compile(r"^aliases:\s*\n((?:\s+-\s+.+\n)+)", re.M)
ALI2 = re.compile(r"^\s+-\s+(.+)$", re.M)

# 跟 serve.py 同一套：門上字跟檔名差一筆的對表
NAME_PAIRS = (
    ("里", "裏"), ("為", "爲"), ("伪", "僞"), ("跖", "蹠"), ("丑", "醜"),
    ("啟", "啓"), ("众", "衆"), ("眾", "衆"), ("群", "羣"), ("游", "遊"),
    ("准", "準"), ("范", "範"), ("余", "餘"), ("发", "發"),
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


def load():
    notes = {}
    for p in sorted(ROOT.rglob("*.md")):
        rel = p.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if p.name.startswith("."):
            continue
        txt = p.read_text(encoding="utf-8", errors="replace")
        fm = FM.match(txt)
        aliases = []
        if fm:
            m = ALI.search(fm.group(1))
            if m:
                aliases = [x.strip() for x in ALI2.findall(m.group(1))]
        notes[p.stem] = {
            "path": str(rel).replace("\\", "/"),
            "dir": rel.parts[0] if len(rel.parts) > 1 else "",
            "links_raw": [m.group(1).strip() for m in LI.finditer(txt)],
            "aliases": aliases,
        }
    alias_to_id = {}
    for stem, n in notes.items():
        for k in {stem, *n["aliases"]}:
            for kk in name_variants(k):
                alias_to_id.setdefault(kk, stem)
    for stem, n in notes.items():
        seen, resolved = set(), []
        for raw in n["links_raw"]:
            rid = alias_to_id.get(raw)
            if rid and rid != stem and rid not in seen:
                seen.add(rid)
                resolved.append(rid)
        n["links"] = resolved
    inbound = {k: [] for k in notes}
    for stem, n in notes.items():
        for t in n["links"]:
            inbound[t].append(stem)
    for stem, n in notes.items():
        n["inbound"] = inbound[stem]
    return notes, alias_to_id


def parse_shelf(notes, alias_to_id):
    """架閣.md → [(函, [(套|None, [冊...])])]；冊 = 卡名 或 @樞紐。"""
    shelf = ROOT / "架閣.md"
    cases = []
    cur_case = None
    cur_set = None
    for line in shelf.read_text(encoding="utf-8").split("\n"):
        if line.startswith("## "):
            cur_case = line[3:].strip()
            cases.append([cur_case, []])
            cur_set = None
        elif line.startswith("### ") and cur_case:
            cur_set = line[4:].strip()
            cases[-1][1].append([cur_set, []])
        elif line.strip().startswith("- ") and cur_case:
            target = cases[-1][1][-1][1] if cases[-1][1] else None
            if target is None:
                cases[-1][1].append([None, []])
                target = cases[-1][1][-1][1]
            for m in LI.finditer(line):
                target.append(m.group(1).strip())
            for m in re.finditer(r"@(\S+)", line):
                target.append("@" + m.group(1))
    return cases


def main():
    notes, alias_to_id = load()
    cases = parse_shelf(notes, alias_to_id)

    on_shelf = []          # 實際上架的卡（解析成功）
    dead_shelf = []        # 架閣寫了但庫裡沒有
    case_of = {}           # 卡 → 函名
    for cname, sets in cases:
        if cname in ("近收", "簽"):
            continue
        if cname in notes:  # 函名撞卡名，自動補第一冊
            if not any(cname in s[1] for s in sets):
                sets.insert(0, [None, [cname]])
        for sname, vols in sets:
            for v in vols:
                hub = v[1:] if v.startswith("@") else v
                rid = alias_to_id.get(hub)
                if rid:
                    on_shelf.append((cname, sname, rid, v.startswith("@")))
                    case_of.setdefault(rid, cname)
                else:
                    dead_shelf.append(f"{cname}／{sname or '頂'}／{v}")

    shelved_ids = {rid for _, _, rid, _ in on_shelf}
    # 附：架上卡連出去的文卡，自動附到該冊之下（跟閱讀器同規矩）
    attached = set(shelved_ids)
    for rid in shelved_ids:
        attached.update(notes[rid]["links"])

    out = []
    out.append("---")
    out.append("tags:")
    out.append("  - meta")
    out.append("---")
    out.append("")
    out.append("# 總目")
    out.append("")
    out.append("本卡由 `_make_zongmu.py` 掃全庫生成，手改會被洗掉。要改架構去 [[架閣]]。")
    out.append(f"生成：{datetime.now():%Y-%m-%d %H:%M}。庫 {len(notes)} 張。")
    out.append("")

    # ── 史館 ──────────────────────────────
    out.append("## 史館")
    out.append("")
    out.append("源/ 原書。等級與已灌見 `源/說明.md`。")
    out.append("")
    if SRC.is_dir():
        for f in sorted(SRC.iterdir()):
            if f.is_file() and f.suffix.lower() in (".epub", ".mobi", ".azw3", ".pdf", ".djvu"):
                size = f.stat().st_size / 1048576
                out.append(f"- {f.name}（{size:.0f}MB）")
    out.append("")

    # ── 函架全目 ──────────────────────────
    out.append("## 函架")
    out.append("")
    for cname, sets in cases:
        if cname == "簽":
            continue
        if cname == "近收":
            out.append(f"## {cname}")
            out.append("")
            out.append("從 [[00_入口]] 近收抽，不在這裡列。")
            out.append("")
            continue
        n_vols = sum(1 for c, _, _, _ in on_shelf if c == cname)
        out.append(f"## {cname}（{n_vols} 冊）")
        out.append("")
        for sname, vols in sets:
            if sname:
                out.append(f"### {sname}")
            for v in vols:
                hub = v[1:] if v.startswith("@") else v
                rid = alias_to_id.get(hub)
                if not rid:
                    continue
                chapters = [t for t in notes[rid]["links"] if notes[t]["dir"] == "文"]
                star = " @冊目" if v.startswith("@") else ""
                if chapters:
                    out.append(f"- [[{rid}]]（{len(chapters)} 篇）{star}")
                    out.append(f"  - {' '.join('[[' + c + ']]' for c in chapters)}")
                else:
                    out.append(f"- [[{rid}]]{star}")
            out.append("")

    # ── 查漏 ──────────────────────────────
    out.append("## 查漏")
    out.append("")
    unattached = [k for k in notes if k not in attached and k not in META and notes[k]["dir"] != "inbox"]
    zero_in = [k for k in notes if not notes[k]["inbound"] and k not in META]
    dead_count = {}
    dead_from = {}
    for stem, n in notes.items():
        if stem in META:
            continue
        for raw in n["links_raw"]:
            if raw not in alias_to_id:
                dead_count[raw] = dead_count.get(raw, 0) + 1
                dead_from.setdefault(raw, []).append(stem)
    shu_unshelved = [k for k in notes if notes[k]["dir"] == "書" and k not in shelved_ids]

    if unattached:
        out.append(f"### 上不了架（架上冊沒連到它，{len(unattached)}）")
        for k in unattached:
            out.append(f"- [[{k}]]（{notes[k]['path']}）")
        out.append("")
    if zero_in:
        out.append(f"### 無人連入（{len(zero_in)}）")
        for k in zero_in:
            out.append(f"- [[{k}]]（{notes[k]['path']}）")
        out.append("")
    if shu_unshelved:
        out.append(f"### 書卡沒上架（{len(shu_unshelved)}）")
        for k in shu_unshelved:
            out.append(f"- [[{k}]]")
        out.append("")
    if dead_shelf:
        out.append(f"### 架閣死連（{len(dead_shelf)}）")
        for d in dead_shelf:
            out.append(f"- {d}")
        out.append("")
    if dead_count:
        out.append(f"### 庫想要還沒立的卡（{len(dead_count)} 名）")
        out.append("")
        out.append("被連但不存在的卡名。次數多＝該立；只被連一次的先看是不是寫錯字。")
        out.append("")
        for name, cnt in sorted(dead_count.items(), key=lambda x: (-x[1], x[0])):
            refs = "、".join("[[" + s + "]]" for s in dead_from[name][:4])
            out.append(f"- {name}（{cnt} 次；從 {refs}）")
        out.append("")
    if not (unattached or zero_in or shu_unshelved or dead_shelf or dead_count):
        out.append("全庫通透。每張卡都上得了架、有人連入、沒有死連。")
        out.append("")

    (ROOT / "總目.md").write_text("\n".join(out), encoding="utf-8")
    print(f"總目.md 寫好。庫 {len(notes)} 張；上不了架 {len(unattached)}；零連入 {len(zero_in)}；書卡沒上架 {len(shu_unshelved)}；架閣死連 {len(dead_shelf)}；待立卡名 {len(dead_count)}。")


if __name__ == "__main__":
    main()
