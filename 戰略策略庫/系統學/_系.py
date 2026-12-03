"""策略庫・系統學函的機。

  py -3 -X utf8 戰略策略庫/系統學/_系.py 驗        十五張模組卡：節、鏈、局、書證逐字、連結
  py -3 -X utf8 戰略策略庫/系統學/_系.py 驗庫      _庫/ 四張表（人物、戰役、模型、制度）＋不收＋人物總表
  py -3 -X utf8 戰略策略庫/系統學/_系.py 出        從卡長出 _庫/鏈.csv 局.csv 書證.csv 待決.csv 人物總表.csv 系統學.json

卡是唯一源。_庫/ 裡「鏈、局、書證、待決、人物總表、系統學.json」由本機生成，不手改；
「人物、戰役、模型、制度、不收」是庫工（Cursor）從人／局／策／制卡濃縮的，狀態一律「擬」。
鏈每列有級：制＝留下制度、過最後軍令三問；事＝一仗、一疏、一策，在這個模組露過臉但交不出制度。
級是「制」的人要在 人物.csv；不收.csv 的人在鏈上只准掛「事」。
人物總表一列一張人卡。收錄依序判：在人物.csv、不收.csv 的缺哪一問以「候朱」開頭、鏈上有他、其餘。
"""
import csv, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VAULT = HERE.parent
KU = HERE / "_庫"
MODS = list("勢兵奇克地糧調法御諫局變制引醫")
SYS_NAME = {"勢": "競爭系統", "兵": "力量組織系統", "奇": "非對稱系統", "克": "克制系統", "地": "地形系統",
            "糧": "補給系統", "調": "調度系統", "法": "控制系統", "御": "統御系統", "諫": "校正系統",
            "局": "認知系統", "變": "演化系統", "制": "制度系統", "引": "引力系統", "醫": "診斷系統"}
SECTIONS = ["問什麼", "在環上", "鏈", "局", "書證", "失效", "待決"]
LOCKED = {"制": "管仲", "奇": "韓信", "諫": "魏徵"}
REC_OK = ("人物誌", "候朱", "掛事", "不收")
ROSTER_COLS = ["人物", "收錄", "已鎖", "制列", "事列", "代表制度", "代表模型", "缺哪一問", "貼黃", "卡"]
LINK = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
CJK = re.compile(r"[㐀-鿿]")


def squash(s):
    return re.sub(r"\s+", "", s)


_idx = None
def index():
    """卡名 -> 路徑（全庫）。"""
    global _idx
    if _idx is None:
        _idx = {}
        for p in VAULT.rglob("*.md"):
            _idx.setdefault(p.stem, p)
    return _idx


def body_of(name):
    p = index().get(name)
    return p.read_text(encoding="utf-8", errors="replace") if p else None


def split_sections(text):
    out, cur, buf = {}, None, []
    for line in text.splitlines():
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            if cur is not None:
                out[cur] = "\n".join(buf)
            cur, buf = m.group(1), []
        elif cur is not None:
            buf.append(line)
    if cur is not None:
        out[cur] = "\n".join(buf)
    return out


def table_rows(sec):
    rows = []
    for line in sec.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|(?![^\[]*\]\])", line.strip("|"))]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
            continue
        rows.append(cells)
    return rows[1:] if rows else []


def quotes(sec):
    """書證節 -> [(書名行, 據卡, 引文)]。"""
    out, head, ju, buf = [], None, None, []
    def flush():
        if head is not None and buf:
            out.append((head, ju, "".join(buf)))
    for line in sec.splitlines():
        s = line.strip()
        if s.startswith("《"):
            flush()
            head, buf = s, []
            m = re.search(r"據\s*\[\[([^\]|]+)", s)
            ju = m.group(1) if m else None
        elif s.startswith(">"):
            buf.append(s.lstrip(">").strip())
    flush()
    return out


def parse_card(p):
    text = p.read_text(encoding="utf-8")
    fm = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    tags = re.findall(r"^\s*-\s*(.+?)\s*$", fm.group(1), re.M) if fm else []
    rest = text[fm.end():] if fm else text
    h1 = re.search(r"^#\s+(.+?)\s*$", rest, re.M)
    tie = re.search(r"^>\s*貼黃[：:]\s*(.+?)\s*$", rest, re.M)
    secs = split_sections(rest)
    pre = rest.split("\n## ", 1)[0]
    name_line = next((l.strip() for l in pre.splitlines() if "｜" in l and not l.startswith(">")), "")
    return {"path": p, "text": text, "rest": rest, "tags": tags, "h1": h1.group(1) if h1 else "",
            "tie": tie.group(1) if tie else "", "secs": secs, "order": [m for m in re.findall(r"^##\s+(.+?)\s*$", rest, re.M)],
            "name_line": name_line}


def strip_link(cell):
    return LINK.sub(lambda m: m.group(1), cell)


def check_card(mod):
    errs, warns = [], []
    p = HERE / f"系統學・{mod}.md"
    if not p.exists():
        return [f"缺檔 {p.name}"], warns, None
    c = parse_card(p)
    idx = index()
    if "系統學" not in c["tags"] or "模組" not in c["tags"]:
        errs.append("tags 要有 系統學、模組")
    if c["h1"] != f"系統學・{mod}":
        errs.append(f"h1 是「{c['h1']}」")
    if not c["tie"]:
        errs.append("沒有貼黃")
    elif c["tie"].rstrip().endswith(("？", "?")):
        errs.append("貼黃是問句")
    if SYS_NAME[mod] not in c["name_line"]:
        errs.append(f"模組名那一行要有「{mod}｜{SYS_NAME[mod]}」")
    order = [s for s in c["order"] if s in SECTIONS]
    if order != SECTIONS:
        errs.append(f"七節不齊或順序不對：{order}")
    # 鏈
    lian = table_rows(c["secs"].get("鏈", ""))
    if not 3 <= len(lian) <= 9:   # 第二稿：三問答不出的撤掉，料薄的模組寧可三列
        errs.append(f"鏈 {len(lian)} 列（要 3–9）")
    for i, r in enumerate(lian, 1):
        if len(r) < 5:
            errs.append(f"鏈第 {i} 列欄數 {len(r)}"); continue
        for col, label in ((0, "人物"), (4, "據")):
            ls = LINK.findall(r[col])
            if not ls:
                errs.append(f"鏈第 {i} 列「{label}」欄沒有連結")
            for l in ls:
                if l not in idx:
                    errs.append(f"鏈第 {i} 列「{label}」連不到 [[{l}]]")
    ren = {r["人物"] for r in (read_csv("人物.csv") or [])}
    for i, r in enumerate(lian, 1):
        if len(r) < 6 or r[5] not in ("制", "事"):
            errs.append(f"鏈第 {i} 列沒寫級（制／事）"); continue
        who = (LINK.findall(r[0]) or [""])[0]
        if r[5] == "制" and ren and who not in ren:
            errs.append(f"鏈第 {i} 列 {who} 級是「制」，人物.csv 卻沒有他")
    if mod in LOCKED and lian and LOCKED[mod] not in lian[0][0]:
        errs.append(f"已鎖：{LOCKED[mod]} 要排鏈第一列")
    # 局
    ju = table_rows(c["secs"].get("局", ""))
    if not 2 <= len(ju) <= 6:
        errs.append(f"局 {len(ju)} 列（要 2–6）")
    for i, r in enumerate(ju, 1):
        for l in LINK.findall(r[0]) if r else []:
            if l not in idx:
                errs.append(f"局第 {i} 列連不到 [[{l}]]")
        if r and not LINK.findall(r[0]):
            errs.append(f"局第 {i} 列沒有連結")
    # 書證
    qs = quotes(c["secs"].get("書證", ""))
    if not 2 <= len(qs) <= 4:
        errs.append(f"書證 {len(qs)} 條（要 2–4）")
    for head, src, q in qs:
        if not src:
            errs.append(f"書證「{head[:18]}」沒寫（據 [[卡]]）"); continue
        b = body_of(src)
        if b is None:
            errs.append(f"書證據卡不存在 [[{src}]]"); continue
        if squash(q) not in squash(re.sub(r"^\s*>\s?", "", b, flags=re.M)):
            errs.append(f"書證不逐字：{head[:18]}｜{q[:24]}…")
    # 連結
    links = [l for l in LINK.findall(c["rest"])]
    virtual = {"中國系統學", "系統學待決", "新稷下學宮", "文明五院"} | {f"系統學・{m}" for m in MODS}
    dead = sorted({l for l in links if l not in idx and l not in virtual})
    if dead:
        errs.append("死連：" + "、".join(dead))
    real = {l for l in links if l in idx and not l.startswith("系統學")}
    if len(real) < 8:
        errs.append(f"連出既有卡 {len(real)} 張（要 ≥8）")
    n = len(CJK.findall(re.sub(r"^\|.*$", "", c["rest"], flags=re.M)))
    if not 700 <= n <= 1400:
        warns.append(f"字數 {n}（表格外；要 700–1400）")
    for w in ("只有", "唯一", "從未", "所有", "一致"):
        k = c["rest"].count(w)
        if k:
            warns.append(f"「{w}」×{k}")
    return errs, warns, c


def cmd_yan(only=None):
    bad = 0
    for m in MODS:
        if only and m not in only:
            continue
        errs, warns, _ = check_card(m)
        mark = "✗" if errs else "✓"
        print(f"{mark} 系統學・{m}" + ("" if not warns else "　⚠ " + "；".join(warns)))
        for e in errs:
            print(f"    - {e}")
        bad += bool(errs)
    print(f"\n{'全綠' if not bad else f'紅 {bad} 張'}")
    return bad


def read_csv(name):
    p = KU / name
    if not p.exists():
        return None
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def names_in(cell):
    return [x.strip() for x in re.split(r"[、,，/／]", cell or "") if x.strip() and x.strip() != "缺"]


def person_tie(text):
    m = re.search(r"^>\s*貼黃[：:]\s*(.+?)\s*$", text, re.M)
    return m.group(1).strip() if m else ""


def build_roster():
    """人卡一張一列。收錄依序短路：人物.csv → 候朱開頭 → 鏈上有他 → 其餘。

    代表制度、代表模型只取人物.csv，沒有這列就空著。缺哪一問取不收.csv。貼黃取人卡。
    制列、事列按十五模組的固定次序接，不按鏈上出現的先後。
    """
    ren_rows = read_csv("人物.csv") or []
    bu_rows = read_csv("不收.csv") or []
    lian = read_csv("鏈.csv") or []
    ren = {r["人物"]: r for r in ren_rows}
    bu = {r["人物"]: r for r in bu_rows}
    zhi, shi, on_chain = {}, {}, set()
    for r in lian:
        who = (r.get("人物") or "").strip()
        if not who:
            continue
        on_chain.add(who)
        mod = (r.get("模組") or "").strip()
        grade = (r.get("級") or "").strip()
        bucket = zhi if grade == "制" else shi if grade == "事" else None
        if bucket is not None and mod and mod not in bucket.setdefault(who, []):
            bucket[who].append(mod)

    def mods_of(who, bucket):
        got = set(bucket.get(who, []))
        return "、".join(m for m in MODS if m in got)

    lock_who = {person: mod for mod, person in LOCKED.items()}
    out = []
    for p in (VAULT / "人").glob("*.md"):
        who = p.stem
        if who in ren:
            rec = "人物誌"
        else:
            qmiss = ((bu.get(who) or {}).get("缺哪一問") or "").strip()
            if qmiss.startswith("候朱"):
                rec = "候朱"
            elif who in on_chain:
                rec = "掛事"
            else:
                rec = "不收"
        src = ren.get(who) or {}
        bsrc = bu.get(who) or {}
        text = p.read_text(encoding="utf-8", errors="replace")
        out.append({
            "人物": who,
            "收錄": rec,
            "已鎖": lock_who.get(who, ""),
            "制列": mods_of(who, zhi),
            "事列": mods_of(who, shi),
            "代表制度": (src.get("代表制度") or "").strip(),
            "代表模型": (src.get("代表模型") or "").strip(),
            "缺哪一問": (bsrc.get("缺哪一問") or "").strip(),
            "貼黃": person_tie(text),
            "卡": p.relative_to(VAULT).as_posix(),
        })
    ren_i = {r["人物"]: i for i, r in enumerate(ren_rows)}
    bu_i = {r["人物"]: i for i, r in enumerate(bu_rows)}
    rec_i = {k: i for i, k in enumerate(REC_OK)}
    out.sort(key=lambda r: (rec_i[r["收錄"]], ren_i.get(r["人物"], 10**6), bu_i.get(r["人物"], 10**6), r["人物"]))
    return out


def cmd_yanku():
    idx = index()
    bad = 0
    def red(msg):
        nonlocal bad
        bad += 1
        print("    - " + msg)
    spec = {"人物.csv": ("人物", ["模組"], ["人物", "據卡"]),
            "戰役.csv": ("戰役", ["核心模組"], ["戰役", "據卡"]),
            "模型.csv": ("模型", ["模組"], ["模型", "據卡", "代表人物", "代表局"]),
            "制度.csv": ("制度", ["模組"], ["制度", "據卡", "代表人物"]),
            "不收.csv": ("人物", [], ["人物", "據卡"])}
    rows_all = {}
    for name, (key, modcols, namecols) in spec.items():
        rows = read_csv(name)
        if rows is None:
            print(f"✗ {name} 不在"); bad += 1; continue
        rows_all[name] = rows
        print(f"{name}　{len(rows)} 列")
        for i, r in enumerate(rows, 2):
            if None in r or any(v is None for v in r.values()):
                red(f"第 {i} 行欄數不對"); continue
            for mc in modcols:
                ms = names_in(r.get(mc, ""))
                if not ms:
                    red(f"第 {i} 行 {r.get(key)}：{mc} 空")
                for m in ms:
                    if m not in MODS and not (name == "戰役.csv" and m == "待決"):
                        red(f"第 {i} 行 {r.get(key)}：{mc} 填了「{m}」")
            for nc in namecols:
                for n in names_in(r.get(nc, "")):
                    if n not in idx:
                        red(f"第 {i} 行 {r.get(key)}：{nc}「{n}」庫裡沒這張卡")
    if "人物.csv" in rows_all and "不收.csv" in rows_all:
        n_card = len(list((VAULT / "人").glob("*.md")))
        got = {r["人物"] for r in rows_all["人物.csv"]} | {r["人物"] for r in rows_all["不收.csv"]}
        miss = sorted(p.stem for p in (VAULT / "人").glob("*.md") if p.stem not in got)
        if miss:
            red(f"人卡 {n_card} 張，漏了：{'、'.join(miss[:20])}")
        for who, m in (("管仲", "制"), ("韓信", "奇"), ("魏徵", "諫")):
            r = next((r for r in rows_all["人物.csv"] if r["人物"] == who), None)
            if not r:
                red(f"已鎖的 {who} 不在人物.csv")
            elif not r["模組"].startswith(m):
                red(f"已鎖：{who} 的模組第一字要是 {m}，現在是 {r['模組']}")
    if "人物.csv" in rows_all:
        ji = {}
        for m in MODS:
            pc = HERE / f"系統學・{m}.md"
            if not pc.exists():
                continue
            for r in table_rows(parse_card(pc)["secs"].get("鏈", "")):
                if len(r) >= 6:
                    ji.setdefault((LINK.findall(r[0]) or [""])[0], set()).add(r[5])
        bu = {r["人物"] for r in rows_all.get("不收.csv", [])}
        print("鏈對人物表")
        for who, g in sorted(ji.items()):
            if "制" in g and who in bu:
                red(f"{who} 鏈上是「制」卻在不收.csv")
        shi = sorted(w for w in ji if w in bu)
        n_zhi = sum("制" in g for g in ji.values())
        print(f"    鏈上 {len(ji)} 人：{n_zhi} 人有「制」列；{len(shi)} 人在不收、鏈上只掛「事」")
    n_card = len(list((VAULT / "人").glob("*.md")))
    roster_file = read_csv("人物總表.csv")
    print("人物總表")
    if roster_file is None:
        red("人物總表.csv 不在")
    else:
        print(f"    {len(roster_file)} 列，人卡 {n_card} 張")
        if len(roster_file) != n_card:
            red(f"人物總表 {len(roster_file)} 列，人卡 {n_card} 張")
        names = [(r.get("人物") or "").strip() for r in roster_file]
        stems = {p.stem for p in (VAULT / "人").glob("*.md")}
        seen = {}
        for n in names:
            seen[n] = seen.get(n, 0) + 1
        dups = sorted(n for n, k in seen.items() if k > 1)
        miss = sorted(stems - set(names))
        extra = sorted(set(names) - stems)
        if dups or miss or extra:
            red("人物總表與人卡對不上"
                + (f"；缺 {'、'.join(miss[:12])}" if miss else "")
                + (f"；多 {'、'.join(extra[:12])}" if extra else "")
                + (f"；重複 {'、'.join(dups[:12])}" if dups else ""))
        illegal = sorted({(r.get("收錄") or "").strip() for r in roster_file} - set(REC_OK))
        if illegal:
            red("收錄出現四值以外：" + "、".join(x or "（空）" for x in illegal))
        expect = {r["人物"]: r for r in build_roster()}
        bad_n = 0
        for r in roster_file:
            e = expect.get((r.get("人物") or "").strip())
            if e is None:
                continue
            for k in ROSTER_COLS:
                if k == "人物":
                    continue
                if (r.get(k) or "").strip() != (e.get(k) or ""):
                    bad_n += 1
                    if bad_n <= 6:
                        red(f"{r.get('人物')} 的{k}：檔「{(r.get(k) or '').strip()}」／判定「{e.get(k) or ''}」")
                    break
        if bad_n > 6:
            red(f"人物總表另有 {bad_n - 6} 人與判定不符")
        buckets = {k: sum(1 for r in roster_file if (r.get("收錄") or "").strip() == k) for k in REC_OK}
        print("    " + "　".join(f"{k} {buckets[k]}" for k in REC_OK))
    print(f"\n{'全綠' if not bad else f'紅 {bad} 條'}")
    return bad


def write_csv(name, header, rows):
    KU.mkdir(exist_ok=True)
    with open(KU / name, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def parse_issues():
    p = HERE / "系統學待決.md"
    if not p.exists():
        return []
    out = []
    for r in table_rows(p.read_text(encoding="utf-8")):
        if len(r) >= 6 and re.match(r"CST-[A-F]-\d{3}", r[0]):
            out.append({"號": r[0], "類": r[1], "題": strip_link(r[2]), "級": r[3], "態": r[4],
                        "候選或決議": strip_link(r[5]), "閣票": strip_link(r[6]) if len(r) > 6 else "",
                        "朱": r[7] if len(r) > 7 else ""})
    return out


def cmd_chu():
    data = {"模組": [], "待決": parse_issues()}
    lian_rows, ju_rows, q_rows = [], [], []
    for m in MODS:
        errs, warns, c = check_card(m)
        if c is None:
            continue
        secs = c["secs"]
        def para(name):
            return strip_link(secs.get(name, "").strip())
        lian = [[strip_link(x) for x in r[:6]] for r in table_rows(secs.get("鏈", "")) if len(r) >= 6]
        ju = [[strip_link(x) for x in r[:4]] for r in table_rows(secs.get("局", "")) if len(r) >= 4]
        qs = [{"書": re.sub(r"[（(]\s*據.*$", "", h).strip(), "據": s or "", "文": q} for h, s, q in quotes(secs.get("書證", ""))]
        data["模組"].append({"字": m, "系統": SYS_NAME[m], "貼黃": c["tie"], "問": para("問什麼"), "環": para("在環上"),
                           "鏈": lian, "局": ju, "書證": qs, "失效": para("失效"), "待決": para("待決"), "紅": errs})
        lian_rows += [[m, *r] for r in lian]
        ju_rows += [[m, *r] for r in ju]
        q_rows += [[m, q["書"], q["據"], q["文"]] for q in qs]
    write_csv("鏈.csv", ["模組", "人物", "制度或事件", "模型", "何以屬本模組", "據", "級"], lian_rows)
    write_csv("局.csv", ["模組", "局", "誰佔優", "斷在哪", "據"], ju_rows)
    write_csv("書證.csv", ["模組", "書", "據卡", "原文"], q_rows)
    write_csv("待決.csv", ["號", "類", "題", "級", "態", "候選或決議", "閣票", "朱"],
              [[i[k] for k in ("號", "類", "題", "級", "態", "候選或決議", "閣票", "朱")] for i in data["待決"]])
    # 鏈.csv 先落檔，總表才讀得到這一輪的級。同夾別的 csv（人物索引等）不刪、不覆寫。
    roster = build_roster()
    write_csv("人物總表.csv", ROSTER_COLS, [[r[c] for c in ROSTER_COLS] for r in roster])
    for name in ("人物.csv", "戰役.csv", "模型.csv", "制度.csv", "不收.csv"):
        data[name[:-4]] = read_csv(name) or []
    data["人物總表"] = roster
    (KU / "系統學.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    buckets = {k: sum(1 for r in roster if r["收錄"] == k) for k in REC_OK}
    print(f"鏈 {len(lian_rows)}　局 {len(ju_rows)}　書證 {len(q_rows)}　待決 {len(data['待決'])}　"
          f"人物 {len(data['人物'])}　戰役 {len(data['戰役'])}　模型 {len(data['模型'])}　制度 {len(data['制度'])}　不收 {len(data['不收'])}")
    print("人物總表 " + str(len(roster)) + "　" + "　".join(f"{k} {buckets[k]}" for k in REC_OK))
    print(f"寫好 {KU}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cmd = sys.argv[1] if len(sys.argv) > 1 else "驗"
    if cmd == "驗":
        sys.exit(1 if cmd_yan(set(sys.argv[2:]) or None) else 0)
    elif cmd == "驗庫":
        sys.exit(1 if cmd_yanku() else 0)
    elif cmd == "出":
        cmd_chu()
    else:
        print(__doc__)
