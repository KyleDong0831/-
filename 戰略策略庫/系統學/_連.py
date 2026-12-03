"""用法：py -3 -X utf8 戰略策略庫/系統學/_連.py

掃戰略策略庫全庫 .md，寫系統學/_庫/卡目.csv、連.csv。
路徑上任一段以 _ 開頭的檔與資料夾跳過。
目標卡先對檔名，再對該卡 front matter 的 aliases（檔名優先），再對一筆之差的異體（跟 _make_zongmu.py 同一組對，且只在恰好對上一張卡時）。對上了，目標卡改寫成那張卡的檔名。對不上，目標卡留連結原文、目標架填缺。
字數＝全檔落在 㐀–鿿 的字，含 front matter。
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VAULT = HERE.parent
OUT_DIR = HERE / "_庫"

# 跟 _make_zongmu.py 同一套，只用來跟總目的待立卡名對帳，不寫進 csv。
SKIP_DIRS = {".obsidian", "web", "templates", "assets", "__pycache__"}
META = {"00_入口", "架閣", "庫規", "總目", "專案日志"}
NAME_PAIRS = (
    ("里", "裏"), ("為", "爲"), ("伪", "僞"), ("跖", "蹠"), ("丑", "醜"),
    ("啟", "啓"), ("众", "衆"), ("眾", "衆"), ("群", "羣"), ("游", "遊"),
    ("准", "準"), ("范", "範"), ("余", "餘"), ("发", "發"),
)

LINK = re.compile(r"\[\[([^\]|#]+?)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
H2 = re.compile(r"^##\s+(.+?)\s*$")
FM = re.compile(r"^---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)", re.S)
TIE = re.compile(r"^>[^\S\n]*貼黃[：:][^\S\n]*(.*?)[^\S\n]*$", re.M)
CJK = re.compile(r"[㐀-鿿]")
KEY = re.compile(r"^([A-Za-z0-9_]+)\s*:\s*(.*)$")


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


def yaml_list(fm: str, key: str) -> list[str]:
    lines = fm.split("\n")
    for i, line in enumerate(lines):
        m = KEY.match(line)
        if not m or m.group(1) != key:
            continue
        rest = m.group(2).strip()
        if rest == "[]":
            return []
        if rest.startswith("[") and rest.endswith("]"):
            inner = rest[1:-1].strip()
            if not inner:
                return []
            return [x.strip().strip("'\"") for x in inner.split(",") if x.strip()]
        if rest:
            return [rest.strip().strip("'\"")]
        out = []
        for nxt in lines[i + 1:]:
            if nxt.strip() == "":
                break
            t = nxt.strip()
            if t.startswith("- "):
                item = t[2:].strip().strip("'\"")
                if item:
                    out.append(item)
                continue
            break
        return out
    return []


def jia_of(rel: Path) -> str:
    return rel.parts[0] if len(rel.parts) > 1 else ""


def skipped(rel: Path) -> bool:
    return any(part.startswith("_") for part in rel.parts)


def load_text(path: Path) -> str:
    text = path.read_text(encoding="utf-8-sig")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def parse_card(rel: Path, text: str) -> dict:
    fm_m = FM.match(text)
    fm = fm_m.group(1) if fm_m else ""
    tags = yaml_list(fm, "tags") if fm else []
    aliases = yaml_list(fm, "aliases") if fm else []
    tie_m = TIE.search(text)
    tie = tie_m.group(1).strip() if tie_m and tie_m.group(1).strip() else ""
    n_sec = 0
    n_zheng = 0
    sec = ""
    in_fence = False
    odd_zheng = []
    links = []
    for lineno, line in enumerate(text.split("\n"), 1):
        bare = line.strip()
        if bare.startswith("```"):
            in_fence = not in_fence
        if not in_fence:
            hm = H2.match(bare)
            if hm:
                sec = hm.group(1).strip()
                n_sec += 1
                if sec.startswith("書證") and sec != "書證":
                    odd_zheng.append(sec)
            if sec == "書證" and bare.startswith("《"):
                n_zheng += 1
        slot = "連" if bare.startswith("連：") else (sec or "卡首")
        for m in LINK.finditer(line):
            raw = m.group(1).strip()
            if not raw:
                continue
            links.append((raw, slot, lineno, m.start()))
    return {
        "stem": rel.stem,
        "rel": rel,
        "jia": jia_of(rel),
        "path": rel.as_posix(),
        "tags": tags,
        "aliases": aliases,
        "tie": tie,
        "chars": len(CJK.findall(text)),
        "n_sec": n_sec,
        "n_zheng": n_zheng,
        "odd_zheng": odd_zheng,
        "links": links,
        "link_n_full": len([m.group(1).strip() for m in LINK.finditer(text) if m.group(1).strip()]),
    }


def write_csv(path: Path, header: list[str], rows: list[list]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def read_csv(path: Path) -> list[list[str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f))


def zongmu_pending(text: str) -> tuple[str, list[str]]:
    """總目正文沒有「待立卡名」四字時，取查漏那一節的標題數字與名單。"""
    titled = ""
    m = re.search(r"待立卡名\s*(\d+)", text)
    if m:
        titled = m.group(1)
    hm = re.search(r"^### 庫想要還沒立的卡（(\d+)\s*名）\s*$", text, re.M)
    if hm and not titled:
        titled = hm.group(1)
    names: list[str] = []
    if hm:
        rest = text[hm.end():]
        nxt = re.search(r"^## ", rest, re.M)
        block = rest[: nxt.start()] if nxt else rest
        names = re.findall(r"^- (.+?)（\d+\s*次", block, re.M)
    return titled, names


def main() -> int:
    bad: list[str] = []
    cards: list[dict] = []
    for p in sorted(VAULT.rglob("*.md")):
        rel = p.relative_to(VAULT)
        if skipped(rel):
            continue
        try:
            text = load_text(p)
        except UnicodeDecodeError:
            bad.append(rel.as_posix())
            text = p.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
        cards.append(parse_card(rel, text))

    stems: dict[str, list[dict]] = {}
    for c in cards:
        stems.setdefault(c["stem"], []).append(c)
    dup_stems = sorted(k for k, v in stems.items() if len(v) > 1)

    owner: dict[str, str] = {}
    for c in cards:
        owner[c["stem"]] = c["stem"]
    alias_clash: list[tuple[str, str, str]] = []
    for c in cards:
        for a in c["aliases"]:
            if not a or a == c["stem"]:
                continue
            prev = owner.get(a)
            if prev is None:
                owner[a] = c["stem"]
            elif prev != c["stem"]:
                alias_clash.append((a, prev, c["stem"]))

    variant_used: dict[str, str] = {}
    variant_clash: set[str] = set()

    def resolve(raw: str) -> str:
        if raw in owner:
            return owner[raw]
        found: dict[str, str] = {}
        for v in name_variants(raw):
            if v != raw and v in owner:
                found[v] = owner[v]
        hits = set(found.values())
        if len(hits) == 1:
            stem = next(iter(hits))
            variant_used[raw] = stem
            return stem
        if len(hits) > 1:
            variant_clash.add(raw)
        return ""

    edges = []
    seen = set()
    full_mismatch = []
    for c in cards:
        if len(c["links"]) != c["link_n_full"]:
            full_mismatch.append((c["path"], len(c["links"]), c["link_n_full"]))
        for raw, slot, lineno, col in c["links"]:
            hit = resolve(raw)
            target = hit or raw
            jia = ""
            if hit:
                group = stems.get(hit, [])
                jias = []
                for g in group:
                    if g["jia"] not in jias:
                        jias.append(g["jia"])
                jia = "、".join(jias) if jias else ""
            else:
                jia = "缺"
            key = (c["stem"], target, slot)
            if key in seen:
                continue
            seen.add(key)
            edges.append({
                "src": c["stem"],
                "src_jia": c["jia"],
                "src_path": c["path"],
                "target": target,
                "raw": raw,
                "jia": jia,
                "slot": slot,
                "line": lineno,
                "col": col,
                "hit": hit,
                "top": c["rel"].parts[0] if len(c["rel"].parts) > 1 else "",
            })

    out_n: dict[str, int] = {}
    in_n: dict[str, int] = {}
    for e in edges:
        out_n[e["src"]] = out_n.get(e["src"], 0) + 1
        if e["hit"]:
            in_n[e["hit"]] = in_n.get(e["hit"], 0) + 1

    kamu = []
    for c in cards:
        tags = "、".join(c["tags"]) if c["tags"] else "缺"
        tie = c["tie"] or "缺"
        kamu.append([
            c["stem"], c["jia"], tags, tie, c["chars"], c["n_sec"], c["n_zheng"],
            out_n.get(c["stem"], 0), in_n.get(c["stem"], 0), c["path"],
        ])

    edges.sort(key=lambda e: (e["src_path"], e["line"], e["col"], e["target"], e["slot"]))
    lian = [[e["src"], e["src_jia"], e["target"], e["jia"], e["slot"]] for e in edges]

    kamu_path = OUT_DIR / "卡目.csv"
    lian_path = OUT_DIR / "連.csv"
    header_k = ["卡", "架", "標籤", "貼黃", "字數", "節數", "書證條數", "連出數", "連入數", "路徑"]
    header_l = ["源卡", "源架", "目標卡", "目標架", "節"]
    write_csv(kamu_path, header_k, kamu)
    write_csv(lian_path, header_l, lian)

    back_k = read_csv(kamu_path)
    back_l = read_csv(lian_path)
    fails = []
    if back_k[0] != header_k or len(back_k) - 1 != len(cards):
        fails.append(f"卡目回讀 {len(back_k) - 1} 列，掃到 {len(cards)}")
    if back_l[0] != header_l or len(back_l) - 1 != len(edges):
        fails.append(f"連回讀 {len(back_l) - 1} 列，邊 {len(edges)}")
    if sum(out_n.values()) != len(edges):
        fails.append("連出數加總不等於連列數")
    resolved_edges = sum(1 for e in edges if e["hit"])
    if sum(in_n.values()) != resolved_edges:
        fails.append("連入數加總不等於對得上的邊數")

    by_stem = {c["stem"]: c for c in cards if c["stem"] not in dup_stems}
    expect = []

    def need(cond: bool, msg: str) -> None:
        if not cond:
            expect.append(msg)

    g = by_stem.get("管仲")
    if not g:
        need(False, "沒有管仲")
    else:
        need(g["jia"] == "人", "管仲架")
        need(g["tags"] == ["人", "齊", "春秋", "商", "政"], f"管仲標籤 {g['tags']}")
        need(g["tie"].startswith("先讓國家有錢"), f"管仲貼黃 {g['tie']}")
        need(g["n_sec"] == 6, f"管仲節數 {g['n_sec']}")
        need(g["n_zheng"] == 1, f"管仲書證 {g['n_zheng']}")
        need(out_n.get("管仲") == 11, f"管仲連出 {out_n.get('管仲')}")
        got = {(e["target"], e["slot"]) for e in edges if e["src"] == "管仲"}
        for t, s in (
            ("輕重", "手上三刀"), ("尊王攘夷", "手上三刀"), ("管子", "手上三刀"),
            ("輕重", "連"), ("尊王攘夷", "連"), ("齊桓公霸業", "連"), ("管子", "連"),
            ("桑弘羊", "連"), ("范蠡", "連"), ("稷下學宮", "連"), ("人物先後", "連"),
        ):
            need((t, s) in got, f"管仲缺邊 {t}/{s}")

    shi = by_stem.get("系統學・勢")
    if not shi:
        need(False, "沒有系統學・勢")
    else:
        need(shi["n_sec"] == 7, f"勢節數 {shi['n_sec']}")
        need(shi["n_zheng"] == 3, f"勢書證 {shi['n_zheng']}")
        need(shi["tie"].startswith("勢是對手在場時的坡度"), "勢貼黃")
        got = {(e["target"], e["slot"]) for e in edges if e["src"] == "系統學・勢"}
        for t in ("勢", "勢篇", "遠交近攻"):
            need((t, "書證") in got, f"勢書證節缺 {t}")
        for t in ("中國系統學", "系統學・兵", "勢時局", "致人"):
            need((t, "連") in got, f"勢連行缺 {t}")

    seed = by_stem.get("新筆記")
    if not seed:
        need(False, "沒有模板新筆記")
    else:
        need(seed["jia"] == "templates", "新筆記架")
        need(seed["tie"] == "", "新筆記貼黃應空")
        need(seed["n_zheng"] == 1, f"新筆記書證 {seed['n_zheng']}")
        need(seed["tags"] == ["種子"], f"新筆記標籤 {seed['tags']}")
        hit = [e for e in edges if e["src"] == "新筆記"]
        need(len(hit) == 1 and hit[0]["raw"] == "筆記名" and hit[0]["slot"] == "連" and hit[0]["jia"] == "缺",
             f"新筆記邊 {hit}")

    miss_rows = [e for e in edges if e["jia"] == "缺"]
    miss_names = sorted({e["raw"] for e in miss_rows})

    zongmu_path = VAULT / "總目.md"
    ztext = load_text(zongmu_path)
    titled, listed = zongmu_pending(ztext)
    listed_set = set(listed)

    z_owner: dict[str, str] = {}
    for c in cards:
        top = c["rel"].parts[0] if len(c["rel"].parts) > 1 else ""
        if top in SKIP_DIRS or any(part.startswith(".") for part in c["rel"].parts):
            continue
        for k in {c["stem"], *c["aliases"]}:
            if not k:
                continue
            for kk in name_variants(k):
                z_owner.setdefault(kk, c["stem"])
    dead = set()
    dead_from: dict[str, set[str]] = {}
    for c in cards:
        if c["stem"] in META:
            continue
        top = c["rel"].parts[0] if len(c["rel"].parts) > 1 else ""
        if top in SKIP_DIRS or any(part.startswith(".") for part in c["rel"].parts):
            continue
        for raw, _slot, _ln, _col in c["links"]:
            if raw not in z_owner:
                dead.add(raw)
                dead_from.setdefault(raw, set()).add(c["stem"])

    def sources_of(raw: str) -> list[str]:
        return sorted({e["src"] for e in edges if e["raw"] == raw and e["jia"] == "缺"})

    def kinds_of(raw: str) -> set[str]:
        kinds = set()
        for c in cards:
            if not any(r == raw for r, *_ in c["links"]):
                continue
            top = c["rel"].parts[0] if len(c["rel"].parts) > 1 else ""
            if top in SKIP_DIRS:
                kinds.add("skip")
            elif c["stem"] in META:
                kinds.add("meta")
            else:
                kinds.add("real")
        return kinds

    both, meta_only, skip_only, meta_or_skip, extra = [], [], [], [], []
    for raw in miss_names:
        kinds = kinds_of(raw)
        if raw in listed_set:
            both.append(raw)
        elif kinds and kinds <= {"meta"}:
            meta_only.append(raw)
        elif kinds and kinds <= {"skip"}:
            skip_only.append(raw)
        elif kinds and kinds <= {"meta", "skip"}:
            meta_or_skip.append(raw)
        else:
            extra.append(raw)

    listed_missing_from_me = sorted(listed_set - set(miss_names))
    dead_not_listed = sorted(dead - listed_set)
    listed_not_dead = sorted(listed_set - dead)

    odd = sorted({s for c in cards for s in c["odd_zheng"]})
    tag_que = sum(1 for c in cards if not c["tags"])
    tie_que = sum(1 for c in cards if not c["tie"])

    print(f"掃到卡 {len(cards)}")
    print(f"卡目列 {len(back_k) - 1}")
    print(f"連列 {len(back_l) - 1}")
    print(f"標籤缺 {tag_que}  貼黃缺 {tie_que}")
    print(f"同名卡 {len(dup_stems)} {'、'.join(dup_stems[:12])}")
    print(f"別名撞車 {len(alias_clash)}")
    for a, prev, cur in alias_clash[:15]:
        print(f"  別名 {a}：已歸 {prev}，又見 {cur}")
    alias_edges = [e for e in edges if e["hit"] and e["raw"] != e["hit"] and e["raw"] not in variant_used]
    alias_raws = sorted({e["raw"] for e in alias_edges})
    print(f"別名連到檔名 {len(alias_raws)} 個、{len(alias_edges)} 邊")
    for raw in alias_raws[:20]:
        print(f"  別名 {raw} → {owner.get(raw)}")
    print(f"異體對上 {len(variant_used)}")
    for raw, stem in sorted(variant_used.items()):
        print(f"  異體 {raw} → {stem}")
    print(f"異體撞多張 {len(variant_clash)} {'、'.join(sorted(variant_clash))}")
    print(f"逐行連結與全文連結不一致 {len(full_mismatch)}")
    for row in full_mismatch[:8]:
        print(f"  {row}")
    print(f"書證節名不是「書證」 {len(odd)} {'、'.join(odd[:12])}")
    print(f"目標架缺 去重卡名 {len(miss_names)}")
    print(f"總目待立數字 {titled or '無'}  清單 {len(listed)} 名")
    print(f"按總目算法重算死連 {len(dead)}")
    print(f"缺名 ∩ 總目清單 {len(both)}")
    print(f"缺名只從 meta 五卡連出 {len(meta_only)} {'、'.join(meta_only)}")
    print(f"缺名只從總目跳過的資料夾連出 {len(skip_only)} {'、'.join(skip_only)}")
    print(f"缺名只從 meta 或跳過夾連出 {len(meta_or_skip)} {'、'.join(meta_or_skip)}")
    print(f"缺名其餘（總目清單沒有） {len(extra)}")
    for name in extra[:40]:
        print(f"  餘 {name} ← {'、'.join(sources_of(name)[:6])}")
    print(f"總目清單有、缺名沒有 {len(listed_missing_from_me)} {'、'.join(listed_missing_from_me[:20])}")
    print(f"重算死連有、總目清單沒有 {len(dead_not_listed)} {'、'.join(dead_not_listed[:20])}")
    print(f"總目清單有、重算死連沒有 {len(listed_not_dead)} {'、'.join(listed_not_dead[:20])}")
    if bad:
        print("解碼失敗 " + "、".join(bad))

    # 抽五列：從回讀的 csv 拿，避免只印記憶體
    idx = {r[0]: r for r in back_k[1:]}
    print("抽卡 管仲 " + " | ".join(idx.get("管仲", ["無"])))
    print("抽卡 系統學・勢 " + " | ".join(idx.get("系統學・勢", ["無"])))
    print("抽卡 廉頗藺相如列傳 " + " | ".join(idx.get("廉頗藺相如列傳", ["無"])))
    shown = 0
    for r in back_l[1:]:
        if r[0] == "管仲" and r[2] == "輕重" and r[4] == "手上三刀":
            print("抽邊 " + " | ".join(r))
            shown += 1
        if r[0] == "卷二 西山經" and r[2] == "崑崙":
            print("抽邊 " + " | ".join(r))
            shown += 1
    if shown < 2:
        fails.append("抽邊沒找齊")

    if expect:
        print("結構對不上：")
        for m in expect:
            print("  " + m)
        fails.extend(expect)
    if fails:
        print("自驗沒過 " + str(len(fails)))
        return 1
    print(f"卡目列數＝掃到的卡數 {len(cards)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
