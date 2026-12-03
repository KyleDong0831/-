"""用法：py -3 -X utf8 中國系統學/_測.py
"""
import csv
import re
import sqlite3
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HAN = ROOT / "戰略策略庫" / "系統學"
HANKU = HAN / "_庫"
SHU = ROOT / "中國系統學"
SHUKU = SHU / "_庫"
REN = ROOT / "戰略策略庫" / "人"
VAULT = ROOT / "戰略策略庫"
MOD15 = list("勢兵奇克地糧調法御諫局變制引醫")
WEI10 = set("勢兵奇克地糧調法御諫")
LOCKED = (("管仲", "制"), ("韓信", "奇"), ("魏徵", "諫"))
STATES = {"OPEN", "RESEARCH", "VERIFY", "LOCKED"}
SHOULU = {"人物誌", "候朱", "掛事", "不收"}
HEX = re.compile("#" + "[0-9A-Fa-f]{6}(?![0-9A-Fa-f])")
LINK = re.compile(r"\[\[([^\]|#]+)")
_index = None
_plain = {}


def rel(path):
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    out = []
    for row in rows:
        out.append({k: ("" if v is None else v.strip()) for k, v in row.items()})
    return out


def ren_names():
    return {p.stem for p in REN.glob("*.md") if p.is_file()}


def squash(text):
    return re.sub(r"\s+", "", text)


def card_index():
    global _index
    if _index is None:
        idx = {}
        for p in VAULT.rglob("*.md"):
            parts = p.relative_to(VAULT).parts
            if any(part.startswith(".") for part in parts):
                continue
            idx.setdefault(p.stem, []).append(p)
        for paths in idx.values():
            paths.sort()
        _index = idx
    return _index


def plain_card(path):
    if path not in _plain:
        text = path.read_text(encoding="utf-8")
        _plain[path] = squash(re.sub(r"^\s*>\s?", "", text, flags=re.M))
    return _plain[path]


def quote_hit(name, quote):
    """回 (路徑或 None, 候選數)。候選 0 代表沒有這張卡。"""
    paths = card_index().get(name, [])
    q = squash(quote)
    for p in paths:
        if q and q in plain_card(p):
            return p, len(paths)
    return None, len(paths)


def split_cells(line):
    line = line.strip()
    if not line.startswith("|"):
        return None
    cells = [c.strip() for c in re.split(r"(?<!\\)\|(?![^\[]*\]\])", line.strip("|"))]
    if cells and all(re.fullmatch(r":?-{2,}:?", c or "") for c in cells):
        return []
    return cells


def section_lines(text, name):
    cur, buf, hit = None, [], []
    for line in text.splitlines():
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            if cur == name:
                hit = buf
            cur, buf = m.group(1).strip(), []
        elif cur is not None:
            buf.append(line)
    if cur == name:
        hit = buf
    return hit


def first_chain_person(mod):
    path = HAN / f"系統學・{mod}.md"
    text = path.read_text(encoding="utf-8")
    rows = []
    for line in section_lines(text, "鏈"):
        cells = split_cells(line)
        if cells:
            rows.append(cells)
    if len(rows) < 2 or not rows[1]:
        return ""
    m = LINK.search(rows[1][0])
    if not m:
        return rows[1][0].strip()
    return m.group(1).split("|", 1)[0].strip()


def first_of_mod(rows, mod):
    for row in rows:
        if row.get("模組", "") == mod:
            return row
    return None


def join_bad(items, limit=8):
    if not items:
        return ""
    head = "；".join(items[:limit])
    if len(items) > limit:
        head += f"；…共 {len(items)} 條"
    return head


def py_files():
    for root in (HAN, SHU):
        if not root.is_dir():
            continue
        for p in root.rglob("*.py"):
            if "__pycache__" in p.parts:
                continue
            yield p


class QuietResult(unittest.TestResult):
    def addSuccess(self, test):
        super().addSuccess(test)
        print(f"綠 {test.shortDescription()}")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        print(f"紅 {test.shortDescription()}")
        self._dump(err)

    def addError(self, test, err):
        super().addError(test, err)
        print(f"紅 {test.shortDescription()}")
        self._dump(err)

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        print(f"跳 {test.shortDescription()}　{reason}")

    def _dump(self, err):
        ex = err[1]
        if isinstance(ex, AssertionError):
            text = str(ex)
        else:
            text = f"{type(ex).__name__}: {ex}"
        lines = text.splitlines() or [""]
        for line in lines[:16]:
            print(f"    {line}")


class KuTests(unittest.TestCase):
    def _csv(self, path):
        if not path.is_file():
            self.fail(f"不在：{rel(path)}")
        return read_csv(path)

    def test_01_ren_partition(self):
        """人物.csv 與不收.csv 不重疊，合起來等於人卡"""
        ren_rows = self._csv(HANKU / "人物.csv")
        bu_rows = self._csv(HANKU / "不收.csv")
        a = [r["人物"] for r in ren_rows]
        b = [r["人物"] for r in bu_rows]
        cards = ren_names()
        dups = [k for k, n in (Counter(a) + Counter(b)).items() if n > 1]
        both = sorted(set(a) & set(b))
        union = set(a) | set(b)
        miss = sorted(cards - union)
        extra = sorted(union - cards)
        bad = []
        if dups:
            bad.append("重複 " + "、".join(dups[:12]))
        if both:
            bad.append("兩邊都有 " + "、".join(both[:12]))
        if miss:
            bad.append(f"人卡漏 {len(miss)}：{'、'.join(miss[:12])}")
        if extra:
            bad.append(f"多出來 {len(extra)}：{'、'.join(extra[:12])}")
        self.assertFalse(bad, "；".join(bad))

    def test_02_lian_ji(self):
        """鏈.csv 的級只有制／事；制的人在人物.csv；不收的人沒有制列"""
        chain = self._csv(HANKU / "鏈.csv")
        ren = {r["人物"] for r in self._csv(HANKU / "人物.csv")}
        bu = {r["人物"] for r in self._csv(HANKU / "不收.csv")}
        bad_ji, missing, banned = [], [], []
        for i, row in enumerate(chain, 2):
            who, ji = row["人物"], row["級"]
            if ji not in ("制", "事"):
                bad_ji.append(f"第{i}列 {who} 級「{ji}」")
            if ji == "制" and who not in ren:
                missing.append(who or f"第{i}列")
            if ji == "制" and who in bu:
                banned.append(who)
        bad = []
        if bad_ji:
            bad.append("級不對 " + join_bad(bad_ji))
        if missing:
            bad.append("制不在人物.csv " + "、".join(missing[:12]))
        if banned:
            bad.append("不收卻有制列 " + "、".join(banned[:12]))
        self.assertFalse(bad, "；".join(bad))

    def test_03_locked(self):
        """管仲、韓信、魏徵在人物.csv，模組第一字是制、奇、諫，且為該模組卡鏈第一列"""
        ren_rows = self._csv(HANKU / "人物.csv")
        chain = self._csv(HANKU / "鏈.csv")
        by_name = {r["人物"]: r for r in ren_rows}
        bad = []
        for who, mod in LOCKED:
            row = by_name.get(who)
            if row is None:
                bad.append(f"{who} 不在人物.csv")
                continue
            first = row["模組"][:1]
            if first != mod:
                bad.append(f"{who} 模組第一字是「{first or '空'}」，要「{mod}」")
            on_card = first_chain_person(mod)
            if on_card != who:
                bad.append(f"系統學・{mod} 鏈第一列是「{on_card or '空'}」，要「{who}」")
            on_csv = first_of_mod(chain, mod)
            got = on_csv["人物"] if on_csv else ""
            if got != who:
                bad.append(f"鏈.csv {mod} 第一列是「{got or '空'}」，要「{who}」")
        self.assertFalse(bad, "；".join(bad))

    def test_04_mods(self):
        """鏈.csv、局.csv、書證.csv 的模組欄正是那十五個字"""
        bad = []
        want = set(MOD15)
        for name in ("鏈.csv", "局.csv", "書證.csv"):
            rows = self._csv(HANKU / name)
            got = {r["模組"] for r in rows}
            extra = sorted(got - want)
            miss = [m for m in MOD15 if m not in got]
            if extra or miss:
                bad.append(f"{name} 多「{'、'.join(extra) or '無'}」缺「{''.join(miss) or '無'}」")
        self.assertFalse(bad, "；".join(bad))

    def test_05_quotes(self):
        """書證.csv 每條原文去空白後，是據卡去掉引號行與空白的子字串"""
        rows = self._csv(HANKU / "書證.csv")
        bad = []
        for i, row in enumerate(rows, 2):
            name, quote = row["據卡"], row["原文"]
            if not squash(quote):
                bad.append(f"第{i}列 據「{name}」原文空")
                continue
            hit, n = quote_hit(name, quote)
            if n == 0:
                bad.append(f"第{i}列 據卡「{name}」沒有這張卡")
            elif hit is None:
                bad.append(f"第{i}列 {row['模組']} 據「{name}」原文不是子字串")
        self.assertFalse(bad, join_bad(bad))

    def test_06_daijue(self):
        """待決.csv 29 列，號不重複，態只有 OPEN／RESEARCH／VERIFY／LOCKED"""
        rows = self._csv(HANKU / "待決.csv")
        bad = []
        if len(rows) != 29:
            bad.append(f"列數 {len(rows)}，要 29")
        ids = [r["號"] for r in rows]
        dups = sorted(k for k, n in Counter(ids).items() if n > 1)
        if dups:
            bad.append("號重複 " + "、".join(dups[:12]))
        weird = sorted({r["態"] for r in rows if r["態"] not in STATES})
        if weird:
            bad.append("態不對 " + "、".join(weird))
        self.assertFalse(bad, "；".join(bad))

    def test_07_hex(self):
        """系統學與中國系統學的 py 原始碼沒有 # 加六位色碼"""
        bad = []
        for path in py_files():
            for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                m = HEX.search(line)
                if m:
                    bad.append(f"{rel(path)}:{i}:{m.group()}")
        self.assertFalse(bad, join_bad(bad))

    def test_08_shu(self):
        """中國系統學局.csv 的檔都在；十維.csv 的維只有勢兵奇克地糧調法御諫"""
        ju = self._csv(SHUKU / "局.csv")
        wei = self._csv(SHUKU / "十維.csv")
        missing, bad_wei = [], []
        for i, row in enumerate(ju, 2):
            name = row["檔"]
            if not name or not (SHU / name).is_file():
                missing.append(name or f"第{i}列空")
        for i, row in enumerate(wei, 2):
            if row["維"] not in WEI10:
                bad_wei.append(f"第{i}列 {row['戰役']} 維「{row['維'] or '空'}」")
        bad = []
        if missing:
            bad.append("檔不在 " + join_bad(missing))
        if bad_wei:
            bad.append("維不對 " + join_bad(bad_wei))
        self.assertFalse(bad, "；".join(bad))

    def test_09a_zongbiao(self):
        """人物總表.csv 列數等於人卡數，收錄只有四值"""
        path = HANKU / "人物總表.csv"
        if not path.is_file():
            self.skipTest("戰略策略庫/系統學/_庫/人物總表.csv 不在")
        rows = read_csv(path)
        cards = ren_names()
        bad = []
        if len(rows) != len(cards):
            bad.append(f"列數 {len(rows)}，人卡 {len(cards)}")
        weird = sorted({r["收錄"] for r in rows if r["收錄"] not in SHOULU})
        if weird:
            bad.append("收錄不對 " + "、".join(weird))
        self.assertFalse(bad, "；".join(bad))

    def test_09b_renzhi(self):
        """人物志.csv 147 列"""
        path = HANKU / "人物志.csv"
        if not path.is_file():
            self.skipTest("戰略策略庫/系統學/_庫/人物志.csv 不在")
        rows = read_csv(path)
        self.assertEqual(len(rows), 147, f"列數 {len(rows)}，要 147")

    def test_09c_suoyin(self):
        """人物索引.csv 列數等於人卡數，人物集合等於人卡"""
        path = HANKU / "人物索引.csv"
        if not path.is_file():
            self.skipTest("戰略策略庫/系統學/_庫/人物索引.csv 不在")
        rows = read_csv(path)
        cards = ren_names()
        got = {r["人物"] for r in rows}
        bad = []
        if len(rows) != len(cards):
            bad.append(f"列數 {len(rows)}，人卡 {len(cards)}")
        if got != cards:
            bad.append(f"漏 {len(cards - got)} 多 {len(got - cards)}")
        self.assertFalse(bad, "；".join(bad))

    def test_09d_db(self):
        """總庫.db 開得起來，總_中繼每列的列數等於那張表的實際列數"""
        path = SHUKU / "總庫.db"
        if not path.is_file():
            self.skipTest("中國系統學/_庫/總庫.db 不在")
        uri = path.resolve().as_uri() + "?mode=ro"
        try:
            con = sqlite3.connect(uri, uri=True)
        except sqlite3.Error as e:
            self.fail(f"打不開：{e}")
        try:
            have = {
                r[0]
                for r in con.execute(
                    "SELECT name FROM sqlite_master WHERE type IN ('table','view')"
                )
            }
            if "總_中繼" not in have:
                self.fail("沒有表 總_中繼")
            cols = [r[1] for r in con.execute("PRAGMA table_info('總_中繼')")]
            if "表" not in cols or "列數" not in cols:
                self.fail("總_中繼欄是 " + "、".join(cols))
            bad = []
            for table, declared in con.execute("SELECT 表, 列數 FROM 總_中繼"):
                if table not in have:
                    bad.append(f"{table} 不在庫裡（中繼寫 {declared}）")
                    continue
                ident = '"' + str(table).replace('"', '""') + '"'
                try:
                    actual = con.execute(f"SELECT COUNT(*) FROM {ident}").fetchone()[0]
                except sqlite3.Error as e:
                    bad.append(f"{table} 數不到：{e}")
                    continue
                try:
                    want = int(declared)
                except (TypeError, ValueError):
                    bad.append(f"{table} 列數不是整數：{declared}")
                    continue
                if want != int(actual):
                    bad.append(f"{table} 中繼 {want} 實際 {actual}")
            self.assertFalse(bad, join_bad(bad))
        finally:
            con.close()

    def test_10a_page_han(self):
        """成品.html 沒有本機路徑與信箱"""
        self._page(HANKU / "成品.html", "戰略策略庫/系統學/_庫/成品.html")

    def test_10b_page_jie(self):
        """接棒.html 沒有本機路徑與信箱"""
        self._page(SHUKU / "接棒.html", "中國系統學/_庫/接棒.html")

    def _page(self, path, shown):
        if not path.is_file():
            self.skipTest(f"{shown} 不在")
        text = path.read_text(encoding="utf-8", errors="replace")
        needles = ("Users" "/User", "Users" "\\User", "@" "gmail")
        hit = [n for n in needles if n in text]
        self.assertFalse(hit, shown + " 有 " + "、".join(hit))


def count_line(path):
    if not path.is_file():
        return "不在"
    try:
        return str(len(read_csv(path)))
    except (OSError, csv.Error, UnicodeError) as e:
        return f"讀不到（{type(e).__name__}）"


def print_spot():
    print("\n列數")
    pairs = [
        ("人卡", None),
        ("人物.csv", HANKU / "人物.csv"),
        ("不收.csv", HANKU / "不收.csv"),
        ("鏈.csv", HANKU / "鏈.csv"),
        ("局.csv", HANKU / "局.csv"),
        ("書證.csv", HANKU / "書證.csv"),
        ("待決.csv", HANKU / "待決.csv"),
        ("人物志.csv", HANKU / "人物志.csv"),
        ("人物總表.csv", HANKU / "人物總表.csv"),
        ("人物索引.csv", HANKU / "人物索引.csv"),
        ("中國系統學/局.csv", SHUKU / "局.csv"),
        ("十維.csv", SHUKU / "十維.csv"),
    ]
    print(f"人卡 {len(ren_names())}")
    for label, path in pairs[1:]:
        print(f"{label} {count_line(path)}")
    db = SHUKU / "總庫.db"
    if not db.is_file():
        print("總庫.db 不在")
    else:
        try:
            con = sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)
            try:
                n = con.execute("SELECT COUNT(*) FROM 總_中繼").fetchone()[0]
            finally:
                con.close()
            print(f"總庫.db 在　總_中繼 {n}")
        except sqlite3.Error as e:
            print(f"總庫.db 在　總_中繼讀不到（{e}）")

    print("\n抽核")
    try:
        chain = read_csv(HANKU / "鏈.csv")
        for n, (who, mod) in enumerate(LOCKED, 1):
            row = first_of_mod(chain, mod)
            card = first_chain_person(mod)
            if row is None:
                print(f"{n}. 鏈.csv {mod} 第一列 缺；卡第一列 {card or '缺'}")
            else:
                same = "對上" if row["人物"] == who and card == who else "沒對上"
                print(
                    f"{n}. 鏈.csv {mod} 第一列 人物={row['人物']} 級={row['級']}；"
                    f"卡第一列={card or '缺'}；要 {who} {same}"
                )
        quotes = read_csv(HANKU / "書證.csv")
        row = next((r for r in quotes if r["據卡"] == "遠交近攻"), None)
        if row is None:
            print("4. 書證.csv 據卡=遠交近攻 缺")
        else:
            hit, npath = quote_hit(row["據卡"], row["原文"])
            mark = "對上" if hit else "沒對上"
            where = rel(hit) if hit else f"候選 {npath}"
            snippet = squash(row["原文"])[:24]
            print(f"4. 書證.csv 據卡=遠交近攻 原文={snippet}… {mark} {where}")
        issues = read_csv(HANKU / "待決.csv")
        row = next((r for r in issues if r["號"] == "CST-C-006"), None)
        if row is None:
            print("5. 待決.csv CST-C-006 缺")
        else:
            print(f"5. 待決.csv 號={row['號']} 態={row['態']} 題={row['題']}")
    except (OSError, csv.Error, UnicodeError, KeyError) as e:
        print(f"抽核讀不到：{type(e).__name__}: {e}")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    suite = unittest.TestLoader().loadTestsFromTestCase(KuTests)
    result = QuietResult()
    suite.run(result)
    red = len(result.failures) + len(result.errors)
    green = result.testsRun - red - len(result.skipped)
    print(f"\n綠 {green}　紅 {red}　跳 {len(result.skipped)}")
    print_spot()
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())
