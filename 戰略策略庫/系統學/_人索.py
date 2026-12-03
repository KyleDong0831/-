"""人卡索引。

  py -3 -X utf8 戰略策略庫/系統學/_人索.py

掃 戰略策略庫/人/*.md，寫 _庫/人物索引.csv（utf-8-sig）。
欄：人物,朝代,標籤,連出,連入數,模組卡,書中局,卡。
連入數掃全策略庫 *.md 的 [[ ]]，不讀 vault.json。
"""
import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VAULT = HERE.parent
ROOT = VAULT.parent
KU = HERE / "_庫"
BOOK = ROOT / "中國系統學" / "_庫" / "人物.csv"
MODS = list("勢兵奇克地糧調法御諫局變制引醫")

# 朝代字從庫規與實卡歸納，不把對不上的 tag 猜進去。
# 庫規題材（含「商」）與舉例朝代「宋」：常用 tag 不是朝代。
# 人物先後卡：「庫裡的人從春秋收到清。」春秋、戰國、清與漢／唐／宋同一格。
# 晉：王導、葛洪、謝安的時間 tag 就是這一字，與唐／宋同一格。
# 齊楚燕韓趙魏吳越鄭在卡上跟春秋或戰國並排，是諸侯國名，留在標籤。
# 儒道法醫名雜墨農陰陽工、meta 是家數或庫標，留在標籤。
DYNASTY = {
    "春秋", "戰國", "周", "秦", "漢", "漢末", "秦漢", "三國",
    "晉", "唐", "宋", "元", "明", "清",
}
LINK = re.compile(r"(?<!!)\[\[([^\]|#]+?)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
# 模組卡算「提到」：名字這幾個字在 系統學・X.md 裡出現（連出或正文都算）。
# 跳過的一處：名字前一字和名字頭一字拼成下面的詞。局卡「謹慎到」含「慎到」，不是提到慎到。
GLUE_BIGRAM = {"謹慎"}
FM = re.compile(r"^---\n(.*?)\n---\n", re.S)
HEADER = ["人物", "朝代", "標籤", "連出", "連入數", "模組卡", "書中局", "卡"]


def read_text(path):
    return path.read_text(encoding="utf-8-sig")


def tags_of(fm):
    if not fm:
        return []
    block = re.search(r"^tags:[ \t]*\n((?:[ \t]*-[^\n]*\n?)*)", fm, re.M)
    if block and block.group(1).strip():
        out = []
        for line in block.group(1).splitlines():
            s = line.strip()
            if not s.startswith("-"):
                continue
            s = s[1:].strip().strip("'\"")
            if s:
                out.append(s)
        return out
    inline = re.search(r"^tags:[ \t]*\[(.*)\][ \t]*$", fm, re.M)
    if not inline:
        return []
    return [x.strip().strip("'\"") for x in inline.group(1).split(",") if x.strip()]


def split_front(text):
    m = FM.match(text)
    if not m:
        return "", text
    return m.group(1), text[m.end():]


def targets(text):
    out = []
    for m in LINK.finditer(text):
        name = m.group(1).strip()
        if name:
            out.append(name)
    return out


def stem_key(target):
    t = target.strip().replace("\\", "/")
    if t.lower().endswith(".md"):
        t = t[:-3]
    if "/" in t:
        t = t.rsplit("/", 1)[-1]
    return t.strip()


def mentioned_in(name, text):
    start = 0
    while True:
        i = text.find(name, start)
        if i < 0:
            return False
        if i > 0 and text[i - 1:i + 1] in GLUE_BIGRAM:
            start = i + 1
            continue
        return True


def dedup(seq):
    seen = set()
    out = []
    for x in seq:
        if x in seen:
            continue
        seen.add(x)
        out.append(x)
    return out


def book_rows():
    got = {}
    if not BOOK.exists():
        print(f"缺 {BOOK}")
        return got
    with open(BOOK, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            who = (row.get("人物") or "").strip()
            ju = (row.get("局") or "").strip()
            if not who or not ju:
                continue
            bucket = got.setdefault(who, [])
            if ju not in bucket:
                bucket.append(ju)
    return got


def module_texts():
    out = {}
    for m in MODS:
        p = HERE / f"系統學・{m}.md"
        out[m] = read_text(p) if p.exists() else ""
    return out


def inbound_index(people):
    """stem -> 連到他的其他卡路徑。people: stem -> 人卡 resolved path。"""
    hit = {name: set() for name in people}
    for path in VAULT.rglob("*.md"):
        try:
            text = read_text(path)
        except UnicodeError:
            print(f"讀不了 {path}")
            continue
        rp = path.resolve()
        seen = set()
        for raw in targets(text):
            key = stem_key(raw)
            if key not in hit or key in seen:
                continue
            if people[key] == rp:
                continue
            seen.add(key)
            hit[key].add(rp)
    return hit


def main():
    cards = sorted((VAULT / "人").glob("*.md"), key=lambda p: p.stem)
    people = {p.stem: p.resolve() for p in cards}
    books = book_rows()
    mods = module_texts()
    inbound = inbound_index(people)
    rows = []
    blank = []
    for p in cards:
        text = read_text(p)
        fm, body = split_front(text)
        tags = tags_of(fm)
        dyn = [t for t in tags if t in DYNASTY]
        lab = [t for t in tags if t not in DYNASTY]
        if not dyn:
            blank.append(p.stem)
        link_out = dedup(targets(body))
        mentioned = [m for m in MODS if mentioned_in(p.stem, mods.get(m, ""))]
        rows.append([
            p.stem,
            "、".join(dyn),
            "、".join(lab),
            "、".join(link_out),
            str(len(inbound[p.stem])),
            "、".join(mentioned),
            "、".join(books.get(p.stem, [])),
            p.relative_to(VAULT).as_posix(),
        ])
    KU.mkdir(exist_ok=True)
    out = KU / "人物索引.csv"
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        w.writerows(rows)
    if blank:
        print("朝代空 " + "、".join(blank))
    print(f"人卡 {len(cards)}")
    print(f"列 {len(rows)}")
    return 0 if len(rows) == len(cards) else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
