"""用法：py -3 -X utf8 戰略策略庫/系統學/_證.py"""
import csv
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
VAULT = HERE.parent
KU = HERE / "_庫"
OUT = KU / "書證總表.csv"
SHELVES = ["人", "局", "制", "策", "書"]
# 令列 。；？！…。逗號也切開：一小句裡常包著對得上的半句，
# 不切開的話，遠交近攻整句對不上、兩半又都不是子字串，會落成文無。
SPLIT = re.compile(r"[。；？！…，]+")
NOTE = ("連：", "連:", "驗：", "驗:", "註：", "註:", "按：", "按:", "盤讀", "盤位")
HEAD = re.compile(r"^##\s+(.+?)\s*$")
PROBE = ["主父偃", "遠交近攻", "因糧於敵", "壹刑", "廟算"]


def squash(s):
    return "".join(ch for ch in s if not ch.isspace())


def is_source(st):
    if st.startswith(NOTE):
        return False
    return "《" in st


def quotes_of(text):
    """書證節 -> [(出處整行, 引文)]。引文是底下 > 行去掉記號後接起來。"""
    out = []
    in_sec = False
    head, buf = None, []

    def flush():
        nonlocal head, buf
        if head is not None:
            out.append((head, "".join(buf)))
        head, buf = None, []

    for line in text.splitlines():
        m = HEAD.match(line)
        if m:
            if in_sec:
                flush()
            in_sec = m.group(1).strip() == "書證"
            continue
        if not in_sec:
            continue
        st = line.strip()
        if not st:
            continue
        if st.startswith(">"):
            if head is not None:
                buf.append(st.lstrip(">").strip())
            continue
        if is_source(st):
            flush()
            head = st
    if in_sec:
        flush()
    return out


def norm_wen(text):
    parts = []
    for line in text.splitlines():
        if line.startswith(">"):
            line = line.lstrip(">").lstrip(" ")
        parts.append(line)
    return squash("".join(parts))


def load_wen():
    cards = []
    for p in sorted((VAULT / "文").glob("*.md"), key=lambda x: x.stem):
        if p.name.startswith("_"):
            continue
        cards.append((p.stem, norm_wen(p.read_text(encoding="utf-8-sig"))))
    return cards


def clauses_of(flat):
    # 。」 會把閉引號切成單獨一截。沒有字母的碎片不是小句，不計入一半。
    out = []
    for c in SPLIT.split(flat):
        if c and any(unicodedata.category(ch).startswith("L") for ch in c):
            out.append(c)
    return out


def judge(quote, wen):
    """回 (二層, 文卡, 差)。空引文不拿去對，記文無。"""
    flat = squash(quote)
    if not flat:
        return "文無", "", ""
    for name, body in wen:
        if flat in body:
            return "對上", name, ""
    parts = clauses_of(flat)
    if not parts:
        return "文無", "", ""
    best_name, best_hit, best_miss = "", -1, None
    for name, body in wen:
        miss = [c for c in parts if c not in body]
        hit = len(parts) - len(miss)
        if hit > best_hit or (hit == best_hit and best_name and name < best_name):
            best_name, best_hit, best_miss = name, hit, miss
        if hit == len(parts):
            break
    if best_hit * 2 >= len(parts) and best_hit > 0:
        return "字差", best_name, "｜".join(best_miss)
    return "文無", "", ""


def scan():
    rows = []
    bare = 0
    for shelf in SHELVES:
        for p in sorted((VAULT / shelf).glob("*.md"), key=lambda x: x.stem):
            if p.name.startswith("_"):
                continue
            text = p.read_text(encoding="utf-8-sig")
            for i, (head, quote) in enumerate(quotes_of(text), 1):
                if not head.startswith("《"):
                    bare += 1
                rows.append((p.stem, shelf, head, quote, i))
    return rows, bare


def main():
    wen = load_wen()
    raw, bare = scan()
    out_rows = []
    for name, shelf, head, quote, i in raw:
        layer, wen_name, diff = judge(quote, wen)
        out_rows.append([name, shelf, i, head, quote, layer, wen_name, diff])
    KU.mkdir(exist_ok=True)
    with OUT.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["卡", "架", "序", "出處", "引文", "二層", "文卡", "差"])
        w.writerows(out_rows)
    n = {"對上": 0, "字差": 0, "文無": 0}
    for r in out_rows:
        n[r[5]] += 1
    print(f"文卡 {len(wen)}")
    print(f"列 {len(out_rows)}　對上 {n['對上']}　字差 {n['字差']}　文無 {n['文無']}")
    print(f"出處不以《起頭 {bare}")
    by = {}
    for r in out_rows:
        by.setdefault(r[0], []).append(r)
    for name in PROBE:
        print(f"--- {name}")
        got = by.get(name)
        if not got:
            print("表內無列")
            continue
        for r in got:
            print(f"序{r[2]}　{r[5]}　文卡={r[6] or '—'}　差={r[7] or '—'}")
            print(f"出處 {r[3]}")
            print(f"引文 {r[4]}")
    extra = VAULT / "言" / "壹刑.md"
    if extra.exists() and "壹刑" not in by:
        print("--- 壹刑 不入表（言）")
        for i, (head, quote) in enumerate(quotes_of(extra.read_text(encoding="utf-8-sig")), 1):
            layer, wen_name, diff = judge(quote, wen)
            print(f"序{i}　{layer}　文卡={wen_name or '—'}　差={diff or '—'}")
            print(f"出處 {head}")
            print(f"引文 {quote}")


if __name__ == "__main__":
    main()
