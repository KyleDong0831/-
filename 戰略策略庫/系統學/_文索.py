"""用法：py -3 -X utf8 戰略策略庫/系統學/_文索.py"""
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
VAULT = HERE.parent
WEN = VAULT / "文"
KU = HERE / "_庫"
MODS = list("勢兵奇克地糧調法御諫局變制引醫")
CJK = re.compile(r"[㐀-鿿]")
LINK = re.compile(r"\[\[([^\]|#]+?)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
JU = re.compile(r"（據\s*\[\[([^\]|#]+?)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]\s*）")
FM = re.compile(r"^---\n(.*?)\n---\n", re.S)
H1 = re.compile(r"^#\s+(.+?)\s*$", re.M)
TIE = re.compile(r"^>\s*貼黃[：:]\s*(.*?)\s*$", re.M)


def load(p):
    return p.read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")


def is_card(rel):
    return not any(part.startswith("_") or part.startswith(".") for part in rel.parts)


def all_cards():
    out = []
    for p in VAULT.rglob("*.md"):
        rel = p.relative_to(VAULT)
        if p.suffix.lower() == ".md" and is_card(rel):
            out.append(p)
    return out


def tags_of(fm):
    lines = fm.splitlines()
    idx = next((i for i, line in enumerate(lines) if line.startswith("tags:")), None)
    if idx is None:
        return []
    first = lines[idx].split(":", 1)[1].strip()
    if first.startswith("[") and first.endswith("]"):
        inner = first[1:-1].strip()
        if not inner:
            return []
        return [t.strip().strip("'\"") for t in inner.split(",") if t.strip()]
    if first:
        return [first.strip().strip("'\"")]
    out = []
    for line in lines[idx + 1:]:
        if re.match(r"^\S", line):
            break
        m = re.match(r"^\s*-\s*(.+?)\s*$", line)
        if m and m.group(1).strip():
            out.append(m.group(1).strip().strip("'\""))
    return out


def aliases_of(fm):
    lines = fm.splitlines()
    idx = next((i for i, line in enumerate(lines) if line.startswith("aliases:")), None)
    if idx is None:
        return []
    out = []
    for line in lines[idx + 1:]:
        if re.match(r"^\S", line):
            break
        m = re.match(r"^\s*-\s*(.+?)\s*$", line)
        if m and m.group(1).strip():
            out.append(m.group(1).strip().strip("'\""))
    return out


def first_source(text):
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("《"):
            return s
    return ""


def book_name(source):
    m = re.search(r"《([^》]*)》", source)
    if not m:
        return ""
    return m.group(1).strip().split("·", 1)[0].strip()


def link_targets(text):
    out = []
    for raw in LINK.findall(text):
        t = raw.strip().replace("\\", "/")
        if t.endswith(".md"):
            t = t[:-3]
        t = t.split("/")[-1].strip()
        if t:
            out.append(t)
    return out


def write_csv(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    with path.open(encoding="utf-8-sig", newline="") as f:
        got = list(csv.reader(f))
    if got[0] != header or len(got) != len(rows) + 1 or any(len(r) != len(header) for r in got):
        raise SystemExit(f"回讀欄數不對：{path.name}")


def main():
    wen_paths = [p for p in WEN.rglob("*.md") if is_card(p.relative_to(VAULT))]
    wen_paths.sort(key=lambda p: p.stem)
    by_stem = {}
    h1_to_stem = {}
    alias_to = defaultdict(list)
    parsed = []
    rare = []
    for p in wen_paths:
        text = load(p)
        fm = FM.match(text)
        fm_txt = fm.group(1) if fm else ""
        rest = text[fm.end():] if fm else text
        h1m = H1.search(rest)
        h1 = h1m.group(1).strip() if h1m else ""
        tiem = TIE.search(text)
        tie = tiem.group(1).strip() if tiem else ""
        rec = {
            "stem": p.stem,
            "h1": h1,
            "tags": tags_of(fm_txt) if fm else [],
            "tie": tie,
            "zi": len(CJK.findall(text)),
            "src": first_source(text),
            "path": p.relative_to(VAULT).as_posix(),
        }
        parsed.append(rec)
        by_stem[p.stem] = rec
        if h1 and h1 != p.stem:
            h1_to_stem[h1] = p.stem
        for a in aliases_of(fm_txt) if fm else []:
            if a != p.stem:
                alias_to[a].append(p.stem)
        for ch in text:
            if ord(ch) >= 0x20000:
                rare.append((p.stem, ch, f"U+{ord(ch):X}"))

    def resolve(target):
        if target in by_stem:
            return target
        return h1_to_stem.get(target)

    incoming = defaultdict(set)
    alias_only = defaultdict(set)
    n_cards = 0
    for p in all_cards():
        n_cards += 1
        rel = p.relative_to(VAULT).as_posix()
        targets = link_targets(load(p))
        hit = set()
        for t in targets:
            stem = resolve(t)
            if stem and rel != by_stem[stem]["path"]:
                hit.add(stem)
                incoming[stem].add(rel)
        for t in targets:
            owners = alias_to.get(t) or []
            if len(owners) != 1:
                continue
            stem = owners[0]
            if stem in hit or rel == by_stem[stem]["path"]:
                continue
            alias_only[stem].add(rel)

    cited = defaultdict(set)
    for m in MODS:
        p = HERE / f"系統學・{m}.md"
        if not p.exists():
            continue
        for t in JU.findall(load(p)):
            stem = resolve(t.strip())
            if stem:
                cited[stem].add(m)

    rows = []
    for rec in parsed:
        mods = [m for m in MODS if m in cited[rec["stem"]]]
        rows.append([
            rec["stem"],
            "、".join(rec["tags"]) if rec["tags"] else "缺",
            rec["tie"] or "缺",
            str(rec["zi"]),
            rec["src"] or "缺",
            "、".join(mods) if mods else "缺",
            str(len(incoming[rec["stem"]])),
            rec["path"],
        ])

    books = defaultdict(lambda: [0, 0])
    no_book = []
    for rec in parsed:
        if not rec["src"]:
            no_book.append(rec["stem"])
            continue
        name = book_name(rec["src"])
        if not name:
            no_book.append(rec["stem"])
            continue
        books[name][0] += 1
        books[name][1] += rec["zi"]
    book_rows = [
        [name, str(n), str(z)]
        for name, (n, z) in sorted(books.items(), key=lambda kv: (-kv[1][0], -kv[1][1], kv[0]))
    ]

    write_csv(KU / "文志.csv", ["文", "標籤", "貼黃", "字數", "書證出處", "被引為據", "被連入數", "路徑"], rows)
    write_csv(KU / "文志_書.csv", ["出處書名", "文卡數", "總字數"], book_rows)

    print(f"文卡 {len(wen_paths)}")
    print(f"文志 {len(rows)}")
    print("列數相符" if len(rows) == len(wen_paths) else "列數不符")
    print(f"全庫卡 {n_cards}")
    print(f"書證出處缺 {len(no_book)}")
    taken = sum(int(r[1]) for r in book_rows)
    print(f"書組 {len(book_rows)} 納入 {taken}")
    print("前十書")
    for i, r in enumerate(book_rows[:10], 1):
        print(f"{i}\t{r[0]}\t{r[1]}\t{r[2]}")
    mismatch = [f"{rec['stem']}｜{rec['h1']}" for rec in parsed if rec["h1"] != rec["stem"]]
    print("h1與檔名不同 " + ("、".join(mismatch) if mismatch else "0"))
    if alias_only:
        bits = [f"{by_stem[k]['stem']}+{len(v)}" for k, v in sorted(alias_only.items(), key=lambda kv: -len(kv[1]))]
        print("別名未計入被連入 " + "、".join(bits))
    else:
        print("別名未計入被連入 0")
    if rare:
        print("擴展字 " + "、".join(f"{a} {b} {c}" for a, b, c in rare))
    else:
        print("擴展字 0")
    return 0 if len(rows) == len(wen_paths) else 1


if __name__ == "__main__":
    sys.exit(main())
