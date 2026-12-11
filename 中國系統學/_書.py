# -*- coding: utf-8 -*-
"""中國系統學・書機。只用標準庫。

  py -3 -X utf8 中國系統學/_書.py 驗 [局檔…]   只驗，印報告，有紅 exit 1
  py -3 -X utf8 中國系統學/_書.py 出           驗 + 出資料庫 + 出畫面
  py -3.14 -X utf8 中國系統學/_書.py 截 [景id]  截四張全頁圖（playwright 只在 3.14）

局檔格式唯一規格：中國系統學/庫規.md 第四節。
色一律執行時讀 翰林/色.json，原始碼不寫色碼。
"""
import csv
import datetime
import html
import json
import math
import re
import sys
from pathlib import Path

書根 = Path(__file__).resolve().parent
專案根 = 書根.parent
庫 = 書根 / "_庫"
原文 = 專案根 / "工坊" / "原文抽取"
色檔 = 專案根 / "翰林" / "色.json"

七節 = ["## 一、問題", "## 二、歷史回答", "## 三、系統抽象化", "## 四、建立模型",
       "## 五、案例拆解", "## 六、現代映射", "## 七、本局總結"]
十維 = list("勢兵奇克地糧調法御諫")
人物五欄 = ["定位", "核心能力", "代表系統", "關鍵貢獻", "現代對應"]
總結三行 = ["一句結論", "一個公式", "一個模型"]
欄位 = ["卷", "卷名", "局", "局號", "名", "問", "判", "環段", "稿"]
環序 = ["局", "諫", "御", "法", "調", "糧", "地", "兵", "勢"]   # 順時針，從正上方起
過頭字 = ["唯一", "從未", "一致", "所有", "只有", "任何"]   # 庫規第六節點名的；引號外出現記警，不記紅
命題 = "勢起於兵。兵行於地。地賴糧草。糧成於調度。調受於法。法運於御。御正於諫。諫明於局。局變成勢。勢久成引。引大為文明。"
命題句 = [s + "。" for s in 命題.split("。") if s]
卷名表 = ["勢", "兵", "地", "糧", "調", "法", "御", "諫", "局", "引", "文明"]
沙盤類 = {"sp-hill", "sp-water", "sp-road", "sp-ours", "sp-foe", "sp-foe-camp", "sp-qi",
         "sp-arrow-ours", "sp-arrow-foe", "sp-flag", "sp-t", "sp-ts",
         "sp-mk-ours", "sp-mk-foe", "sp-mk-qi"}
色名 = {"paper": "白天案", "ink": "松煙", "zu": "鏃綠", "wei": "甲韋", "shuang": "刃霜", "zhu": "紅纓"}
中日韓 = re.compile(r"[㐀-䶿一-鿿豈-﫿぀-ヿ가-힯]")
數字 = "零一二三四五六七八九"


def 中數(n):
    n = int(n)
    if n < 10:
        return 數字[n]
    if n < 20:
        return "十" + (數字[n % 10] if n % 10 else "")
    return 數字[n // 10] + "十" + (數字[n % 10] if n % 10 else "")


def esc(s):
    return html.escape(str(s), quote=True)


def 行內(s):
    s = esc(s)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)


def 正規(s):
    s = s.replace("'''", "").replace("[[", "").replace("]]", "")
    s = s.replace("<u>", "").replace("</u>", "")
    return re.sub(r"\s+", "", s)


_原文快取 = {}


def 讀原文(檔名):
    if 檔名 not in _原文快取:
        p = 原文 / 檔名
        _原文快取[檔名] = 正規(p.read_text(encoding="utf-8")) if p.is_file() else None
    return _原文快取[檔名]


# ───────────────────────── 解析 ─────────────────────────

def 解析(path):
    """回傳一局的 dict。半成品也不丟例外。"""
    t = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    局 = {"檔": path, "相對": path.relative_to(書根).as_posix(), "fm": {}, "節": [], "項": [],
         "卷號": "", "錯": []}
    m = re.match(r"\d+", path.parent.name.replace("卷", ""))
    局["卷號"] = m.group(0).zfill(2) if m else "00"
    body = t
    fm = re.match(r"^---\n(.*?)\n---\n", t, re.S)
    if fm:
        for line in fm.group(1).split("\n"):
            if ":" in line:
                k, v = line.split(":", 1)
                局["fm"][k.strip()] = v.strip()
        body = t[fm.end():]
    局["body"] = body
    lines = body.split("\n")
    節 = "前"
    i, n = 0, len(lines)
    while i < n:
        line = lines[i]
        s = line.strip()
        if line.startswith("```"):
            info = line[3:].strip()
            名, _, 題 = info.partition(" ")
            buf = []
            i += 1
            while i < n and lines[i].strip() != "```":
                buf.append(lines[i])
                i += 1
            if i >= n:
                局["錯"].append(f"圍欄塊「{info}」沒收尾")
            局["項"].append({"型": "塊", "名": 名, "題": 題.strip(), "行": buf, "節": 節})
            i += 1
            continue
        if line.startswith("## "):
            節 = line.rstrip()
            局["節"].append(節)
            i += 1
            continue
        if line.startswith("### "):
            局["項"].append({"型": "h3", "文": line[4:].strip(), "節": 節})
            i += 1
            continue
        if s.startswith(">"):
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(re.sub(r"^\s*>\s?", "", lines[i]).rstrip())
                i += 1
            鍵 = ""
            if buf and re.fullmatch(r"〔(.+?)〕", buf[-1].strip()):
                鍵 = buf[-1].strip()[1:-1]
                buf = buf[:-1]
            局["項"].append({"型": "引", "行": buf, "鍵": 鍵, "節": 節})
            continue
        if s.startswith("|"):
            buf = []
            while i < n and lines[i].strip().startswith("|"):
                buf.append(lines[i].strip())
                i += 1
            局["項"].append({"型": "表", "行": buf, "節": 節})
            continue
        if re.match(r"^(- |\d+\. )", s):
            ol = bool(re.match(r"^\d+\. ", s))
            buf = []
            while i < n and re.match(r"^(- |\d+\. )", lines[i].strip()) and \
                    bool(re.match(r"^\d+\. ", lines[i].strip())) == ol:
                buf.append(re.sub(r"^(- |\d+\. )", "", lines[i].strip()))
                i += 1
            局["項"].append({"型": "ol" if ol else "ul", "行": buf, "節": 節})
            continue
        if not s:
            i += 1
            continue
        buf = []
        while i < n and lines[i].strip() and not re.match(r"^(```|## |### |>|\||- |\d+\. )", lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        if not buf:          # 防呆：怪行也吃掉
            buf.append(s)
            i += 1
        局["項"].append({"型": "段", "文": "".join(buf), "節": 節})
    # 抽塊
    局["塊"] = [x for x in 局["項"] if x["型"] == "塊"]
    局["書源"] = {}
    局["來源"] = {}
    for b in 局["塊"]:
        if b["名"] == "書源":
            for r in 列(b):
                if len(r) >= 3:
                    局["書源"][r[0]] = {"名": r[1], "檔": r[2]}
        if b["名"] == "來源":
            for r in 列(b):
                if r[:2] == ["鍵", "發布者"]:
                    continue
                if len(r) >= 5:
                    局["來源"][r[0]] = {"發布者": r[1], "標題": r[2], "日期": r[3], "網址": r[4]}
    for b in 局["塊"]:
        if b["名"] == "戰役":
            b["戰"] = 戰役(b)
    return 局


def 列(b):
    return [[c.strip() for c in l.split("｜")] for l in b["行"] if l.strip()]


def 戰役(b):
    d = {"題": b["題"], "年": "", "強": "", "弱": "", "勝": "", "結論": "", "斷": None, "維": []}
    for r in 列(b):
        k = r[0]
        if k in ("年", "強", "弱", "勝", "結論") and len(r) >= 2:
            d[k] = "｜".join(r[1:])
        elif k == "斷":
            d["斷"] = r
        elif k in 十維:
            d["維"].append(r)
    d["強名"] = re.split(r"[（(]", d["強"])[0].strip()
    d["弱名"] = re.split(r"[（(]", d["弱"])[0].strip()
    d["優"] = {r[0]: (r[1] if len(r) > 1 else "") for r in d["維"]}
    d["斷方"], d["斷點"], d["斷語"] = "", [], ""
    if d["斷"] and len(d["斷"]) >= 3:
        d["斷方"] = d["斷"][1]
        d["斷點"] = [x.strip() for x in re.split(r"→|->", d["斷"][2]) if x.strip()]
        d["斷語"] = "｜".join(d["斷"][3:])
    return d


# ───────────────────────── 驗 ─────────────────────────

def 驗局(局):
    條 = []

    def 記(號, 名, ok, 因):
        條.append({"條": 號, "名": 名, "綠紅": "綠" if ok else "紅", "因": 因})

    fm = 局["fm"]
    缺欄 = [k for k in 欄位 if not fm.get(k)]
    判 = fm.get("判", "")
    if not fm:
        記(1, "front matter", False, "沒有 front matter")
    elif 缺欄:
        記(1, "front matter", False, "缺欄：" + "、".join(缺欄))
    elif re.search(r"[？?]$", 判):
        記(1, "front matter", False, "判以問號結尾")
    else:
        記(1, "front matter", True, "九欄齊，判不是問句")

    有 = [h for h in 局["節"] if h in 七節]
    if 有 == 七節:
        記(2, "七節", True, "七節標題逐字、順序對")
    else:
        缺 = [h[3:] for h in 七節 if h not in 局["節"]]
        記(2, "七節", False, ("缺：" + "、".join(缺)) if 缺 else "順序不對：" + "／".join(h[3:] for h in 有))

    塊 = 局["塊"]
    四 = [b for b in 塊 if b["節"] == 七節[3]]
    模 = [b for b in 四 if b["名"] == "模型"]
    msg = []
    for b in 模:
        ks = {r[0] for r in 列(b)}
        if "定義" not in ks or "公式" not in ks:
            msg.append(f"模型「{b['題']}」缺定義或公式")
    if not 模:
        msg.append("第四節沒有模型塊")
    if not any(b["名"] == "結構圖" for b in 四):
        msg.append("第四節沒有結構圖")
    if not any(b["名"] == "沙盤" for b in 塊):
        msg.append("全檔沒有沙盤")
    記(3, "模型・圖・式・盤", not msg, "；".join(msg) or f"模型 {len(模)}、結構圖、公式、沙盤齊")

    五 = [b for b in 塊 if b["節"] == 七節[4]]
    c = {k: sum(1 for b in 五 if b["名"] == k) for k in ("戰役", "人物", "帳")}
    ok = all(c.values()) and sum(c.values()) >= 3
    記(4, "三案", ok, f"戰役 {c['戰役']}、人物 {c['人物']}、帳 {c['帳']}")

    戰塊 = [b for b in 塊 if b["名"] == "戰役"]
    msg = []
    for b in 戰塊:
        d = b["戰"]
        for k in ("年", "強", "弱", "勝", "結論"):
            if not d[k]:
                msg.append(f"「{d['題']}」缺{k}")
        if not d["斷"]:
            msg.append(f"「{d['題']}」缺斷")
        else:
            if d["斷方"] not in (d["強名"], d["弱名"]):
                msg.append(f"「{d['題']}」斷方「{d['斷方']}」不是強弱任一方")
            if len(d["斷點"]) != 2 or any(x not in 環序 for x in d["斷點"]):
                msg.append(f"「{d['題']}」斷點「{'→'.join(d['斷點'])}」不是環上兩節")
        序 = "".join(r[0] for r in d["維"])
        if 序 != "".join(十維):
            msg.append(f"「{d['題']}」十維是「{序}」")
        for r in d["維"]:
            if len(r) != 5:
                msg.append(f"「{d['題']}」{r[0]}維欄數 {len(r)}")
            elif r[1] not in (d["強名"], d["弱名"], "均"):
                msg.append(f"「{d['題']}」{r[0]}維優方「{r[1]}」不是強、弱或均")
    記(5, "戰役十維", bool(戰塊) and not msg, "；".join(msg) or f"{len(戰塊)} 場，十維齊、優方對")

    msg = []
    人 = [b for b in 塊 if b["名"] == "人物"]
    for b in 人:
        ks = {r[0]: r for r in 列(b)}
        缺 = [k for k in 人物五欄 if k not in ks or len(ks[k]) < 2 or not ks[k][1]]
        if 缺:
            msg.append(f"「{b['題']}」缺" + "、".join(缺))
    記(6, "人物五欄", bool(人) and not msg, "；".join(msg) or f"{len(人)} 人，五欄齊")

    六 = [x for x in 局["項"] if x["節"] == 七節[5] and x["型"] == "表"]
    七 = [x for x in 局["項"] if x["節"] == 七節[6]]
    msg = []
    if not 六:
        msg.append("第六節沒有對位表")
    結 = [x for x in 七 if x["型"] == "塊" and x["名"] == "總結"]
    if not 結:
        msg.append("第七節沒有總結塊")
    else:
        ks = [r[0] for r in 列(結[0]) if len(r) >= 2 and r[1]]
        缺 = [k for k in 總結三行 if k not in ks]
        if 缺:
            msg.append("總結缺" + "、".join(缺))
    if not any(x["型"] == "h3" and x["文"] == "反局" for x in 七):
        msg.append("第七節沒有 ### 反局")
    記(7, "對位表・總結・反局", not msg, "；".join(msg) or "對位表、總結三行、反局齊")

    # 8 書證
    壞 = []
    總 = 0
    局["書證"] = []

    def 核(文, 鍵, 類, 位):
        nonlocal 總
        總 += 1
        源 = 局["書源"].get(鍵)
        if not 源:
            res, 因 = False, f"書源鍵「{鍵}」沒登記"
        else:
            src = 讀原文(源["檔"])
            if src is None:
                res, 因 = False, f"原文檔不在：{源['檔']}"
            else:
                res = 正規(文) in src
                因 = "" if res else "不在原文"
        if not res:
            壞.append(f"{位}〔{鍵}〕{因}：{文}")
        局["書證"].append({"類": 類, "位": 位, "文": 文, "鍵": 鍵,
                          "檔": (源 or {}).get("檔", ""), "逐字": "是" if res else "否"})
        return res

    for x in 局["項"]:
        if x["型"] == "引":
            x["ok"] = 核("".join(x["行"]), x["鍵"], "引文", x["節"][3:] or "前")
    for b in 戰塊:
        b["戰"]["核"] = {}
        for r in b["戰"]["維"]:
            if len(r) >= 5 and r[3] != "缺":
                b["戰"]["核"][r[0]] = 核(r[3], r[4], "十維", f"{b['題']}・{r[0]}")
    記(8, "書證逐字", not 壞, ("；".join(壞)) if 壞 else f"{總} 條全在原文")

    # 9 帳
    msg = []
    n帳 = 0
    for b in 塊:
        if b["名"] != "帳":
            continue
        for r in 列(b):
            if r == ["項", "值", "as-of", "來源鍵"]:
                continue
            n帳 += 1
            if len(r) != 4:
                msg.append(f"「{b['題']}」一行 {len(r)} 欄：{r[0]}")
            elif r[1] == "缺":
                if r[2] != "—" or r[3] != "—":
                    msg.append(f"「{b['題']}」{r[0]} 值缺而後兩欄不是「—」")
            else:
                if r[3] not in 局["來源"]:
                    msg.append(f"「{b['題']}」{r[0]} 來源鍵「{r[3]}」不在來源塊")
                if not r[2] or r[2] == "—":
                    msg.append(f"「{b['題']}」{r[0]} as-of 空")
    記(9, "帳有源", not msg, "；".join(msg) or f"{n帳} 筆，有源有 as-of")

    # 10 字數
    t = 局["body"]
    t = re.sub(r"```(書源|來源)\n.*?\n```", "", t, flags=re.S)
    t = re.sub(r"<[^>]+>", "", t)
    字 = len(中日韓.findall(t))
    局["字數"] = 字
    記(10, "字數", 3000 <= 字 <= 6000, f"{字} 字（3000–6000）")

    # 11 SVG
    msg = []
    for b in 塊:
        if b["名"] != "沙盤":
            continue
        svg = "\n".join(b["行"])
        if "<svg" not in svg:
            continue
        for pat, 名 in ((r"\bfill\s*=", "fill="), (r"\bstroke\s*=", "stroke="), (r"\bstyle\s*=", "style="),
                       (r"(?<!url\()#[0-9A-Fa-f]{3,8}\b", "# 色碼"), (r"\b(?:rgb|hsl)a?\(", "色函式"),
                       (r"<script|\bon\w+\s*=", "腳本")):
            if re.search(pat, svg, re.I):
                msg.append(f"「{b['題']}」有 {名}")
        for cl in re.findall(r'class="([^"]*)"', svg):
            for c in cl.split():
                if c not in 沙盤類:
                    msg.append(f"「{b['題']}」class「{c}」不在庫規表")
        for tx in re.findall(r"<text\b[^>]*>", svg):
            if not re.search(r'class="[^"]*\bsp-ts?\b', tx):
                msg.append(f"「{b['題']}」有 <text> 沒給 sp-t／sp-ts")
                break
        b["svg壞"] = bool(re.search(r"<script|\bon\w+\s*=", svg, re.I))
    記(11, "沙盤 SVG", not msg, "；".join(dict.fromkeys(msg)) or "無寫死的色，class 全在表內")

    # 12 斷點相鄰（庫規第三節落環：斷在「哪兩節之間」）
    msg = []
    for b in 戰塊:
        dp = b["戰"]["斷點"]
        if len(dp) == 2 and all(x in 環序 for x in dp):
            i0 = 環序.index(dp[0])
            if 環序[(i0 + 1) % len(環序)] != dp[1]:
                msg.append(f"「{b['戰']['題']}」斷點「{dp[0]}→{dp[1]}」在環上不相鄰")
    記(12, "斷點相鄰", not msg, "；".join(msg) or "斷點都是環上相鄰兩節")

    # 13 對帳（庫規第三節：公式每一項在第六節對位表填得出）
    msg = []
    表文 = chr(10).join(chr(10).join(x["行"]) for x in 六)
    for b in 模:
        for r in 列(b):
            if r[0] != "公式" or len(r) < 2:
                continue
            右 = re.split(r"[＝=]", r[1])[1:]
            項們 = []
            for seg in 右:
                for t in re.split(r"[×÷＋+−\-–〔〕（）()\[\]；;，,：:\s]+", seg):
                    t = t.strip()
                    if not t or re.fullmatch(r"[\d.]+|min|max", t):
                        continue
                    if t not in 項們:
                        項們.append(t)
            # 「甲；乙 ＝ …」這種第二式的左項不算右項，但它若出現在第一式右邊已收
            for t in 項們:
                if t not in 表文:
                    msg.append(f"公式項「{t}」不在第六節對位表")
    記(13, "公式對帳", bool(模) and not msg, "；".join(msg) or "公式每一項在對位表都有一格")

    # 14 反局有據（庫規第三節：至少一條有書證或來源）
    反 = []
    進 = False
    for x in 七:
        if x["型"] == "h3":
            進 = (x["文"] == "反局")
            continue
        if 進:
            反.append(x)
    有據 = any(x["型"] == "引" for x in 反)
    if not 有據:
        文 = "".join(("".join(x["行"]) if "行" in x else x.get("文", "")) for x in 反)
        有據 = bool(re.search(r"「[^」]{4,}」", 文))
    記(14, "反局有據", 有據, "反局至少一條帶引文" if 有據 else "反局沒有一條帶書證或逐字短引")

    # 15 過頭字與刪節號黏引（庫規第四、六節）
    msg = []
    警 = {}
    for x in 局["項"]:
        if x["型"] in ("段", "ul", "ol", "表"):
            文 = "".join(x["行"]) if "行" in x else x["文"]
        elif x["型"] == "塊" and x["名"] in ("人物", "模型", "總結"):
            文 = "".join(x["行"])
        else:
            continue
        for m in re.findall(r"「[^」]*……[^」]*」", 文):
            msg.append(f"短引用刪節號黏接：{m[:24]}")
        外 = re.sub(r"「[^」]*」", "", 文)
        for w in 過頭字:
            k = 外.count(w)
            if k:
                警[w] = 警.get(w, 0) + k
    警語 = "、".join(f"{w} {k}" for w, k in 警.items())
    記(15, "過頭字・黏引", not msg, "；".join(dict.fromkeys(msg)) or ("無刪節號黏引" + (f"；警（引號外）：{警語}" if 警語 else "")))

    for e in 局["錯"]:
        記(0, "解析", False, e)
    局["驗"] = 條
    局["紅"] = [c for c in 條 if c["綠紅"] == "紅"]
    return 條


# ───────────────────────── 封駁 ─────────────────────────

def 讀封駁():
    p = 庫 / "封駁.jsonl"
    out = []
    if p.is_file():
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


def 駁否(r):
    try:
        分 = float(r.get("分", 0))
    except (TypeError, ValueError):
        分 = 0
    return r.get("判") == "不交" or 分 < 8.5


def 封駁狀態(rows):
    if not rows:
        return "未審", False
    r = sorted(rows, key=lambda x: (int(x.get("稿", 0) or 0), int(x.get("輪", 0) or 0)))[-1]
    駁 = 駁否(r)
    try:
        分 = f"{float(r.get('分', 0)):.1f}"
    except (TypeError, ValueError):
        分 = str(r.get("分", ""))
    return f"第 {r.get('輪', '?')} 輪 {分} {'駁回' if 駁 else '交'}", 駁


# ───────────────────────── 環 ─────────────────────────

CX, CY = 260, 235


def 點(R, i):
    a = math.radians(-90 + 40 * i)
    return CX + R * math.cos(a), CY + R * math.sin(a)


def 角點(R, deg):
    a = math.radians(deg)
    return CX + R * math.cos(a), CY + R * math.sin(a)


def 弧(R, d1, d2, cls):
    x1, y1 = 角點(R, d1)
    x2, y2 = 角點(R, d2)
    return (f'<path class="{cls}" fill="none" d="M{x1:.1f},{y1:.1f} '
            f'A{R},{R} 0 0 1 {x2:.1f},{y2:.1f}"/>')


def 環圖(uid, 戰=None):
    """全書環（戰=None）或斷環圖。"""
    o = [f'<svg viewBox="0 0 520 460" class="ring" role="img" aria-label="'
         + ("全書環：局諫御法調糧地兵勢，勢引文明" if 戰 is None else f"{esc(戰['題'])}斷環圖") + '">']
    o.append(f'<defs><marker id="{uid}m" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" '
             f'markerHeight="6" orient="auto"><path class="rg-mk" d="M0,0 L10,5 L0,10 z"/></marker></defs>')
    # 順時針小箭頭與上下游
    o.append(f'<path class="rg-flow" fill="none" marker-end="url(#{uid}m)" d="M{角點(214,-80)[0]:.1f},'
             f'{角點(214,-80)[1]:.1f} A214,214 0 0 1 {角點(214,-56)[0]:.1f},{角點(214,-56)[1]:.1f}"/>')
    x, y = 角點(212, 10)
    o.append(f'<text class="rg-small" x="{x:.0f}" y="{y:.0f}" text-anchor="middle">上游</text>')
    x, y = 角點(212, 170)
    o.append(f'<text class="rg-small" x="{x:.0f}" y="{y:.0f}" text-anchor="middle">下游</text>')

    def 標(R):
        for i, nm in enumerate(環序):
            x, y = 點(R + 30, i)
            o.append(f'<text class="rg-lab" x="{x:.1f}" y="{y + 6:.1f}" text-anchor="middle">{nm}</text>')

    if 戰 is None:
        R = 150
        for i in range(9):
            o.append(弧(R, -90 + 40 * i, -90 + 40 * (i + 1), "rg-arc-a"))
        x0, y0 = 點(R, 8)
        o.append(f'<path class="rg-tail" fill="none" d="M{x0:.1f},{y0:.1f} L72,112 L44,42"/>')
        for i in range(9):
            x, y = 點(R, i)
            o.append(f'<circle class="rg-node" cx="{x:.1f}" cy="{y:.1f}" r="7"/>')
        o.append('<circle class="rg-tailn" cx="72" cy="112" r="7"/>')
        o.append('<circle class="rg-tailn" cx="44" cy="42" r="7"/>')
        o.append('<text class="rg-lab" x="58" y="118" text-anchor="end">引</text>')
        o.append('<text class="rg-lab" x="58" y="48" text-anchor="start">文明</text>')
        標(R)
        o.append('</svg>')
        return "".join(o)

    方 = [("s", 150, 戰["強名"]), ("w", 104, 戰["弱名"])]
    斷 = 戰.get("斷點") or []
    斷段 = set()
    if len(斷) == 2 and all(x in 環序 for x in 斷):
        a, b = 環序.index(斷[0]), 環序.index(斷[1])
        步 = (b - a) % 9
        if 步 <= 4:
            斷段 = {(a + k) % 9 for k in range(步)}
        else:
            斷段 = {(b + k) % 9 for k in range(9 - 步)}
    # 局：兩環共用一個方塊
    xo, yo = 點(150, 0)
    xi, yi = 點(104, 0)
    o.append(f'<line class="rg-spoke" fill="none" x1="{xi:.1f}" y1="{yi:.1f}" x2="{xo:.1f}" y2="{yo:.1f}"/>')
    for 代, R, 名 in 方:
        缺此 = 名 == 戰.get("斷方")
        for i in range(9):
            d1, d2 = -90 + 40 * i, -90 + 40 * (i + 1)
            if 缺此 and i in 斷段:
                o.append(弧(R, d1 + 6, d1 + 13, "rg-gap"))
                o.append(弧(R, d2 - 13, d2 - 6, "rg-gap"))
                x, y = 角點(R, (d1 + d2) / 2)
                o.append(f'<text class="rg-gapt" x="{x:.1f}" y="{y + 6:.1f}" text-anchor="middle">斷</text>')
            else:
                o.append(弧(R, d1, d2, f"rg-arc-{代}"))
    for 代, R, 名 in 方:
        for i, nm in enumerate(環序):
            if nm == "局":
                continue
            x, y = 點(R, i)
            優 = 戰["優"].get(nm, "")
            if 優 == "均":
                o.append(f'<circle class="rg-on-{代}" cx="{x:.1f}" cy="{y:.1f}" r="6"/>')
            elif 優 == 名:
                o.append(f'<circle class="rg-on-{代}" cx="{x:.1f}" cy="{y:.1f}" r="9"/>')
            else:
                o.append(f'<circle class="rg-off-{代}" cx="{x:.1f}" cy="{y:.1f}" r="6"/>')
    xm, ym = 點(127, 0)
    o.append(f'<rect class="rg-ju" x="{xm - 7:.1f}" y="{ym - 7:.1f}" width="14" height="14"/>')
    標(150)
    o.append(f'<text class="rg-mid" x="{CX}" y="{CY - 4}" text-anchor="middle">外環　{esc(戰["強名"])}</text>')
    o.append(f'<text class="rg-mid" x="{CX}" y="{CY + 22}" text-anchor="middle">內環　{esc(戰["弱名"])}</text>')
    o.append('</svg>')
    return "".join(o)


# ───────────────────────── 畫面 ─────────────────────────

def 讀色():
    d = json.loads(色檔.read_text(encoding="utf-8"))
    return {k: d["inks"][v]["hex"] for k, v in 色名.items()}


def css(色):
    根 = ";".join(f"--{k}:{v}" for k, v in 色.items())
    return (":root{color-scheme:light;" + 根 + ";"
            "--ink2:color-mix(in srgb, var(--ink) 74%, var(--paper));"
            "--ink3:color-mix(in srgb, var(--ink) 52%, var(--paper));"
            "--line:color-mix(in srgb, var(--ink) 24%, var(--paper));"
            "--hair:color-mix(in srgb, var(--ink) 12%, var(--paper));"
            "--serif:\"Noto Serif TC\",\"Songti TC\",\"PMingLiU\",serif;"
            "--sans:\"Noto Sans TC\",\"PingFang TC\",\"Microsoft JhengHei\",sans-serif}\n" + 樣式)


樣式 = r"""
*{box-sizing:border-box}
html,body{margin:0}
body{background:var(--paper);color:var(--ink);font-family:var(--serif);font-size:17px;line-height:1.9;font-variant-numeric:tabular-nums;-webkit-text-size-adjust:100%}
a{color:var(--ink);text-decoration-color:var(--line);text-underline-offset:3px}
a:hover{text-decoration-color:var(--ink)}
.book{padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));padding-block:36px 72px;max-width:1220px;margin:0 auto}
.lab,.tb th,.mini,.crumb,.rail,.chip,.seal,.meta{font-family:var(--sans)}
.mini{font-size:13px;color:var(--ink2);line-height:1.7}
.zhu{color:var(--zhu)}
.m{max-width:36em}
h1,h2,h3{font-family:var(--serif);line-height:1.35;margin:0}
.sx{overflow-x:auto;max-width:100%}
/* 首頁 */
.cover{border-bottom:1px solid var(--ink);padding-bottom:22px;margin-bottom:34px}
.cover h1{font-size:clamp(38px,6vw,64px);font-weight:900;letter-spacing:.04em}
.cover .mini{margin-top:6px}
.hd{font-family:var(--sans);font-size:13px;font-weight:700;letter-spacing:.18em;color:var(--ink2);border-top:1px solid var(--line);padding-top:10px;margin:48px 0 18px}
.huan{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:28px 48px;align-items:center}
.huan .ring{width:100%;max-width:520px;height:auto;display:block}
.props{list-style:none;margin:0;padding:0;font-size:19px;line-height:1.75}
.props li{display:grid;grid-template-columns:2.6em minmax(0,1fr);border-bottom:1px solid var(--hair);padding:3px 0}
.props li span:first-child{font-family:var(--sans);font-size:12px;color:var(--ink3);padding-top:6px}
.props li.tail span:last-child{color:var(--ink2)}
.juml{margin:0;padding:0;list-style:none}
.juan-h{font-size:21px;font-weight:600;margin:6px 0 4px}
.juan-h .mini{font-weight:400;margin-left:10px}
.ju-row{display:grid;grid-template-columns:5.2em minmax(0,1fr);gap:4px 18px;border-top:1px solid var(--hair);padding:14px 0}
.ju-no{font-family:var(--sans);font-size:14px;color:var(--ink2);padding-top:5px}
.ju-no b{font-size:22px;color:var(--ink);font-weight:700;display:block;line-height:1.2}
.ju-main{min-width:0}
.ju-name{font-size:23px;font-weight:600}
.ju-pan{margin:2px 0 0}
.ju-wen{color:var(--ink2);margin:0}
.ni{font-family:var(--sans);font-size:11px;border:1px solid var(--line);padding:0 4px;margin-left:6px;color:var(--ink2);vertical-align:2px;font-weight:400}
.ledger{border-collapse:collapse;font-size:15px;min-width:820px}
.ledger th,.ledger td{border-bottom:1px solid var(--hair);padding:7px 8px;text-align:left;vertical-align:middle;white-space:nowrap}
.ledger thead th{border-bottom:1px solid var(--ink);font-weight:700}
.ledger .c0{position:sticky;left:0;background:var(--paper);z-index:1;border-right:1px solid var(--line);white-space:normal;min-width:9em}
.ledger td.cut{outline:2px solid var(--zhu);outline-offset:-4px}
.ledger td.dn{white-space:normal;min-width:9em;font-size:14px}
.juanmu{display:flex;flex-wrap:wrap;gap:8px 8px;list-style:none;margin:0;padding:0}
.juanmu li{border:1px solid var(--ink);padding:4px 12px;font-size:17px}
.juanmu li.xu{border:1px dashed var(--line);color:var(--ink3)}
/* 局景 */
.crumb{font-size:14px;display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:26px}
.head{border-bottom:1px solid var(--ink);padding-bottom:22px;margin-bottom:22px}
.eyebrow{font-family:var(--sans);font-size:14px;letter-spacing:.2em;color:var(--ink2)}
.head h1{font-size:clamp(36px,5.4vw,60px);font-weight:900;margin:6px 0 10px;letter-spacing:.03em}
.head .pan{font-size:clamp(20px,2.2vw,24px);font-weight:600;line-height:1.6;margin:0}
.head .wen{color:var(--ink2);margin:6px 0 0}
.band{display:flex;flex-wrap:wrap;gap:4px 2px;margin:0 0 34px;font-size:15px;line-height:1.6}
.band span{padding:2px 6px;color:var(--ink3)}
.band span.on{background:color-mix(in srgb, var(--zu) 18%, var(--paper));color:var(--ink);font-weight:600}
.ju-wrap{display:block}
.rail{display:none}
@media (min-width:1000px){
 .ju-wrap{display:grid;grid-template-columns:3.4em minmax(0,1fr);gap:0 44px}
 .rail{display:flex;flex-direction:column;gap:6px;position:sticky;top:20px;align-self:start;border-right:1px solid var(--line);padding-right:10px}
 .rail a{writing-mode:vertical-rl;text-decoration:none;font-size:14px;color:var(--ink3);padding:8px 4px;letter-spacing:.12em;border-left:2px solid transparent}
 .rail a[aria-current="true"]{color:var(--ink);font-weight:700;border-left-color:var(--zu);background:color-mix(in srgb, var(--zu) 10%, var(--paper))}
}
.sec{min-width:0;padding-top:8px;scroll-margin-top:12px}
.sec>h2{font-size:28px;font-weight:900;margin:44px 0 16px;display:flex;align-items:baseline;gap:14px}
.sec>h2 .lab{font-size:13px;font-weight:500;color:var(--ink3);letter-spacing:.12em}
.sec h3{font-size:21px;font-weight:600;margin:34px 0 10px}
p{margin:0 0 1em}
ul.m,ol.m{padding-left:1.4em;margin:0 0 1em}
.an{color:var(--ink2)}
.seal{display:inline-block;font-size:12px;line-height:1;padding:3px 3px;margin-right:8px;vertical-align:2px;font-weight:700}
.seal-an{border:1px solid var(--shuang);color:var(--ink2)}
.seal-zhu{border:1.5px solid var(--zhu);color:var(--zhu);font-size:14px;padding:4px}
blockquote{margin:6px 0 22px;padding:2px 0 2px 18px;border-left:2px solid var(--wei);font-family:var(--serif);font-size:18px;line-height:1.85;max-width:34em}
blockquote p{margin:0}
blockquote footer{text-align:right;font-family:var(--sans);font-size:12.5px;color:var(--ink2);margin-top:2px}
.weihe{font-family:var(--sans);font-size:12.5px;color:var(--zhu);font-weight:700;margin-left:8px}
pre.txt{font-family:var(--serif);font-size:16px;line-height:1.8;white-space:pre;margin:6px 0 22px;padding:14px 18px;border-left:1px solid var(--line);min-width:0}
.cap{font-family:var(--sans);font-size:12.5px;color:var(--ink2);letter-spacing:.1em;margin:22px 0 6px}
.sp{margin:6px 0 4px;border-top:1px solid var(--hair);border-bottom:1px solid var(--hair)}
.sp svg{display:block;width:100%;height:auto;max-width:900px}
@media (max-width:760px){.sp svg{min-width:680px}}
.sp text:not([class]){fill:var(--ink)}
.sp-hill{fill:color-mix(in srgb, var(--wei) 14%, var(--paper));stroke:none}
.sp-water{fill:none;stroke:var(--shuang);stroke-width:3}
.sp-road{fill:none;stroke:var(--ink);stroke-width:1.5;stroke-dasharray:6 5}
.sp-ours{fill:var(--zu)}
.sp-foe{fill:var(--wei)}
.sp-foe-camp{fill:none;stroke:var(--wei);stroke-width:2}
.sp-qi{fill:none;stroke:var(--zu);stroke-width:2;stroke-dasharray:7 5}
.sp-arrow-ours{fill:none;stroke:var(--zu);stroke-width:2.5}
.sp-arrow-foe{fill:none;stroke:var(--wei);stroke-width:2.5}
.sp-flag{fill:var(--zhu)}
.sp-t{font-family:var(--sans);font-size:15px;font-weight:500;fill:var(--ink)}
.sp-ts{font-family:var(--sans);font-size:12.5px;fill:var(--ink)}
.sp-mk-ours{fill:var(--zu)}
.sp-mk-foe{fill:var(--wei)}
.sp-mk-qi{fill:var(--zu)}
/* 環 */
.rg-arc-a,.rg-arc-w{fill:none;stroke:var(--zu);stroke-width:1.5}
.rg-arc-s{fill:none;stroke:var(--wei);stroke-width:1.5}
.rg-node{fill:var(--zu)}
.rg-on-s{fill:var(--wei)}
.rg-on-w{fill:var(--zu)}
.rg-off-s{fill:var(--paper);stroke:var(--wei);stroke-width:1.5}
.rg-off-w{fill:var(--paper);stroke:var(--zu);stroke-width:1.5}
.rg-tail{fill:none;stroke:var(--zu);stroke-width:1.5;stroke-dasharray:4 4}
.rg-tailn{fill:var(--paper);stroke:var(--zu);stroke-width:1.5}
.rg-ju{fill:var(--ink)}
.rg-spoke{fill:none;stroke:var(--ink);stroke-width:1}
.rg-gap{fill:none;stroke:var(--zhu);stroke-width:3}
.rg-gapt{fill:var(--zhu);font-family:var(--serif);font-size:18px;font-weight:900}
.rg-lab{fill:var(--ink);font-family:var(--serif);font-size:17px;font-weight:600}
.rg-small{fill:var(--ink2);font-family:var(--sans);font-size:12.5px}
.rg-mid{fill:var(--ink2);font-family:var(--sans);font-size:14px}
.rg-flow{fill:none;stroke:var(--ink3);stroke-width:1.2}
.rg-mk{fill:var(--ink3)}
/* 表 */
.tb{border-collapse:collapse;font-size:15px;line-height:1.65;width:100%}
.tb th{font-size:12.5px;font-weight:700;color:var(--ink2);text-align:left;border-bottom:1px solid var(--ink);padding:6px 10px 6px 0;white-space:nowrap}
.tb td{border-bottom:1px solid var(--hair);padding:8px 10px 8px 0;vertical-align:top;min-width:0}
.tb td:first-child{font-weight:600}
.dui{min-width:680px}
.chip{display:inline-block;font-size:13px;font-weight:700;line-height:1.5;padding:0 7px;white-space:nowrap}
.chip-s{background:var(--wei);color:var(--paper)}
.chip-w{background:var(--zu);color:var(--paper)}
.chip-j{border:1px solid var(--line);color:var(--ink2);font-weight:500}
.ju-quote{font-size:14px;color:var(--ink2)}
.ju-quote small{font-family:var(--sans);font-size:11.5px;color:var(--ink3);margin-left:4px}
.que{border:1.5px solid var(--zhu);color:var(--zhu);padding:0 5px;font-family:var(--sans);font-size:13px;font-weight:700;display:inline-block}
.battle{margin:16px 0 30px;padding-top:12px;border-top:1px solid var(--ink)}
.bt-title{font-size:22px;font-weight:600;margin:0}
.bt-meta{font-family:var(--sans);font-size:13.5px;color:var(--ink2);margin:2px 0 14px;line-height:1.8}
.bt-meta b{color:var(--ink);font-weight:500;margin-right:4px}
.bt-grid{display:grid;grid-template-columns:minmax(0,1fr);gap:18px}
@media (min-width:1000px){.bt-grid{grid-template-columns:minmax(0,1.45fr) minmax(0,1fr);align-items:start}}
.dims{min-width:560px}
.dims td.v{white-space:nowrap}
.dims td.cut{outline:2px solid var(--zhu);outline-offset:-3px;padding-left:6px}
.bt-ring{min-width:0}
.bt-ring .ring{width:100%;max-width:460px;height:auto;display:block;margin:0 auto}
.bt-ring p{text-align:center;font-family:var(--sans);font-size:13.5px;color:var(--ink2);margin:4px 0 0}
.bt-con{margin:14px 0 4px;max-width:40em}
.bt-dn{color:var(--zhu);margin:0;max-width:40em;font-weight:600}
dl.ren{display:grid;grid-template-columns:6.5em minmax(0,1fr);gap:0;margin:6px 0 26px;max-width:42em;border-top:1px solid var(--ink)}
dl.ren dt,dl.ren dd{border-bottom:1px solid var(--hair);padding:8px 0;margin:0;min-width:0}
dl.ren dt{font-family:var(--sans);font-size:13px;font-weight:700;color:var(--ink2);padding-top:11px}
dl.ren dt.shi{color:var(--zhu)}
.ren-h{font-size:20px;font-weight:600;margin:22px 0 4px}
.model{border:1px solid var(--ink);padding:22px 24px;margin:10px 0 26px;max-width:46em}
.model .mn{font-size:26px;font-weight:900;margin:0 0 10px}
.model .def{margin:0 0 14px}
.model .fx{font-size:clamp(19px,2.4vw,27px);font-weight:900;text-align:center;margin:8px 0 14px;padding:12px 0;border-top:1px solid var(--hair);border-bottom:1px solid var(--hair);line-height:1.5}
.model .pre{margin:0 0 14px;color:var(--ink2)}
.model ol{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:10px;counter-reset:g}
.model li{flex:1 1 11em;min-width:0;border-top:2px solid var(--zu);padding-top:6px;counter-increment:g;font-size:15px;line-height:1.6}
.model li::before{content:"閘" counter(g);font-family:var(--sans);font-size:12px;font-weight:700;color:var(--zu);display:block}
.model li b{display:block;font-size:17px}
.zj{border-top:3px double var(--ink);border-bottom:1px solid var(--ink);padding:22px 0;margin:12px 0 30px}
.zj .k{font-family:var(--sans);font-size:12.5px;color:var(--ink2);letter-spacing:.15em;display:block}
.zj .z1{font-size:clamp(24px,3.4vw,36px);font-weight:900;line-height:1.45;margin:2px 0 18px}
.zj .z2,.zj .z3{font-size:19px;font-weight:600;margin:2px 0 12px}
.zh-acc td{white-space:normal}
.zh-acc td.q{white-space:nowrap}
.colophon{margin-top:64px;border-top:1px solid var(--ink);padding-top:14px;font-family:var(--sans);font-size:13px;line-height:1.8;color:var(--ink2)}
.colophon h4{font-size:12.5px;letter-spacing:.15em;margin:18px 0 4px;color:var(--ink)}
.colophon ul{margin:0;padding-left:1.2em}
.colophon li{overflow-wrap:anywhere}
.colophon .red{color:var(--zhu)}
.scene[hidden]{display:none}
@media (max-width:760px){
 body{font-size:17px}
 .huan{grid-template-columns:minmax(0,1fr)}
 .props{font-size:17px}
 .sec>h2{font-size:24px}
 .model{padding:16px 14px}
 dl.ren{grid-template-columns:5.6em minmax(0,1fr)}
}
"""

腳本 = r"""
(function(){
 var scenes=[].slice.call(document.querySelectorAll('.scene'));
 var home=document.getElementById('home');
 var io=null;
 function watch(sc){
  if(io){io.disconnect();io=null;}
  if(!sc||!('IntersectionObserver' in window))return;
  var links=[].slice.call(sc.querySelectorAll('.rail a'));
  if(!links.length)return;
  var secs=[].slice.call(sc.querySelectorAll('.sec'));
  io=new IntersectionObserver(function(es){
   es.forEach(function(e){
    if(e.isIntersecting){
     links.forEach(function(a){a.setAttribute('aria-current',a.getAttribute('href')==='#'+e.target.id?'true':'false');});
    }
   });
  },{rootMargin:'-20% 0px -70% 0px'});
  secs.forEach(function(s){io.observe(s);});
 }
 function show(){
  var h=decodeURIComponent(location.hash.slice(1));
  var t=h?document.getElementById(h):null;
  var sc=t?(t.classList.contains('scene')?t:t.closest('.scene')):null;
  if(!sc)sc=home;
  scenes.forEach(function(s){s.hidden=(s!==sc);});
  if(!t||t===sc)window.scrollTo(0,0);else t.scrollIntoView();
  watch(sc);
 }
 window.addEventListener('hashchange',show);
 show();
})();
"""


def 景id(局):
    try:
        return f"ju-{局['卷號']}{int(局['fm'].get('局', '0')):02d}"
    except ValueError:
        return f"ju-{局['卷號']}{re.sub(r'[^0-9A-Za-z]', '', 局['fm'].get('局', 'x'))}"


def 優牌(v, 戰):
    if v == 戰["強名"]:
        return f'<span class="chip chip-s">{esc(v)}</span>'
    if v == 戰["弱名"]:
        return f'<span class="chip chip-w">{esc(v)}</span>'
    return f'<span class="chip chip-j">{esc(v or "—")}</span>'


def 畫戰役(b, 局, uid):
    d = b["戰"]
    斷 = set(d["斷點"])
    rows = []
    for r in d["維"]:
        r = r + [""] * (5 - len(r))
        維, 優, 理, 證, 鍵 = r[:5]
        if 證 == "缺":
            據 = '<span class="que">缺</span>'
        else:
            名 = 局["書源"].get(鍵, {}).get("名", 鍵)
            據 = f'「{esc(證)}」<small>{esc(名)}</small>'
            if d.get("核", {}).get(維) is False:
                據 += '<span class="weihe">未核</span>'
        cut = ' class="cut"' if 維 in 斷 else ""
        rows.append(f'<tr><td{cut}>{esc(維)}</td><td class="v">{優牌(優, d)}</td>'
                    f'<td>{行內(理)}</td><td class="ju-quote">{據}</td></tr>')
    外 = "　".join(f"{k}：{esc(d['優'].get(k, '—'))}" for k in ("奇", "克"))
    o = [f'<figure class="battle"><h4 class="bt-title">{esc(d["題"])}</h4>',
         f'<p class="bt-meta"><b>年</b>{esc(d["年"])}　<b>強</b>{esc(d["強"])}　<b>弱</b>{esc(d["弱"])}　<b>勝</b>{esc(d["勝"])}</p>',
         '<div class="bt-grid"><div class="sx"><table class="tb dims"><thead><tr><th>維</th><th>優</th><th>理由</th><th>據</th></tr></thead><tbody>',
         "".join(rows), '</tbody></table></div>',
         f'<div class="bt-ring">{環圖(uid, d)}<p>{外}</p></div></div>',
         f'<p class="bt-con">{行內(d["結論"])}</p>']
    if d["斷點"]:
        o.append(f'<p class="bt-dn">斷（{esc(d["斷方"])}）：{" → ".join(esc(x) for x in d["斷點"])}，{行內(d["斷語"])}</p>')
    o.append('</figure>')
    return "".join(o)


def 畫塊(b, 局, uid):
    名 = b["名"]
    rs = 列(b)
    if 名 == "戰役":
        return 畫戰役(b, 局, uid)
    if 名 == "人物":
        ds = []
        失 = None
        for r in rs:
            if r[0] == "失效":
                失 = r
                continue
            ds.append(f'<dt>{esc(r[0])}</dt><dd>{行內("｜".join(r[1:]))}</dd>')
        if 失:
            ds.append(f'<dt class="shi">失效</dt><dd>{行內("｜".join(失[1:]))}</dd>')
        return f'<p class="ren-h">人物　{esc(b["題"])}</p><dl class="ren">{"".join(ds)}</dl>'
    if 名 == "模型":
        kv = {}
        閘 = []
        for r in rs:
            if r[0] == "閘":
                閘.append(r)
            else:
                kv[r[0]] = "｜".join(r[1:])
        o = [f'<div class="model"><p class="mn">{esc(b["題"])}</p>']
        if kv.get("定義"):
            o.append(f'<p class="def">{行內(kv["定義"])}</p>')
        if kv.get("公式"):
            o.append(f'<p class="fx">{行內(kv["公式"])}</p>')
        if kv.get("前提"):
            o.append(f'<p class="pre"><span class="seal seal-an">前提</span>{行內(kv["前提"])}</p>')
        if 閘:
            o.append("<ol>" + "".join(
                f'<li><b>{esc(g[1] if len(g) > 1 else "")}</b>{行內("｜".join(g[2:]))}</li>' for g in 閘) + "</ol>")
        o.append("</div>")
        return "".join(o)
    if 名 == "結構圖":
        return f'<p class="cap">結構圖{("　" + esc(b["題"])) if b["題"] else ""}</p><div class="sx"><pre class="txt">{esc(chr(10).join(b["行"]))}</pre></div>'
    if 名 == "沙盤":
        raw = "\n".join(b["行"])
        cap = f'<p class="cap">沙盤　{esc(b["題"])}</p>'
        if "<svg" in raw and not b.get("svg壞"):
            return cap + f'<div class="sx sp">{raw}</div>'
        return cap + f'<div class="sx"><pre class="txt">{esc(raw)}</pre></div>'
    if 名 == "帳":
        trs = []
        for r in rs:
            if r == ["項", "值", "as-of", "來源鍵"]:
                continue
            r = r + [""] * (4 - len(r))
            項, 值, asof, 鍵 = r[:4]
            src = 局["來源"].get(鍵)
            if src:
                來 = f'<a href="{esc(src["網址"])}" target="_blank" rel="noopener">{esc(src["發布者"])}</a>'
            else:
                來 = esc(鍵)
            vv = '<span class="que">缺</span>' if 值 == "缺" else 行內(值)
            trs.append(f'<tr><td>{行內(項)}</td><td>{vv}</td><td class="q">{esc(asof)}</td><td>{來}</td></tr>')
        return (f'<p class="cap">帳　{esc(b["題"])}</p><div class="sx"><table class="tb zh-acc" style="min-width:560px">'
                if False else
                f'<p class="cap">帳　{esc(b["題"])}</p><div class="sx"><table class="tb zh-acc">') + \
            '<thead><tr><th>項</th><th>值</th><th>as-of</th><th>來源</th></tr></thead><tbody>' + "".join(trs) + "</tbody></table></div>"
    if 名 == "總結":
        kv = {r[0]: "｜".join(r[1:]) for r in rs}
        return ('<div class="zj">'
                f'<span class="k">一句結論</span><p class="z1">{行內(kv.get("一句結論", ""))}</p>'
                f'<span class="k">一個公式</span><p class="z2">{行內(kv.get("一個公式", ""))}</p>'
                f'<span class="k">一個模型</span><p class="z3">{行內(kv.get("一個模型", ""))}</p></div>')
    if 名 in ("書源", "來源"):
        return ""
    return f'<p class="cap">{esc(名)}　{esc(b["題"])}</p><div class="sx"><pre class="txt">{esc(chr(10).join(b["行"]))}</pre></div>'


def 畫表(rows):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    cells = [c for c in cells if not all(re.fullmatch(r":?-{2,}:?", x or "--") for x in c)]
    if not cells:
        return ""
    h, *body = cells
    wide = len(h) >= 4
    o = [f'<div class="sx"><table class="tb{" dui" if wide else ""}"><thead><tr>'
         + "".join(f"<th>{行內(x)}</th>" for x in h) + "</tr></thead><tbody>"]
    for r in body:
        o.append("<tr>" + "".join(f"<td>{行內(x)}</td>" for x in r) + "</tr>")
    o.append("</tbody></table></div>")
    return "".join(o)


def 畫局(局, 封):
    fm = 局["fm"]
    sid = 景id(局)
    try:
        號 = 中數(fm.get("局", "0"))
    except ValueError:
        號 = fm.get("局", "？")
    卷 = fm.get("卷", "？")
    環字 = [x.strip() for x in re.split(r"[,，、]", fm.get("環段", "")) if x.strip()]
    帶 = "".join(f'<span class="{"on" if any(c in s for c in 環字) else ""}">{esc(s)}</span>' for s in 命題句)
    o = [f'<section class="scene" id="{sid}" aria-label="{esc(fm.get("名", ""))}">',
         f'<nav class="crumb"><a href="#home">回書首</a><span class="mini">{esc(局["相對"])}</span></nav>',
         f'<header class="head"><div class="eyebrow">卷{esc(卷)}　{esc(fm.get("卷名", ""))}　第{號}局'
         + ('<span class="ni">擬</span>' if fm.get("局號") == "擬" else "") + '</div>',
         f'<h1>{esc(fm.get("名", 局["檔"].stem))}</h1>',
         f'<p class="pan">{行內(fm.get("判", ""))}</p><p class="wen">問：{行內(fm.get("問", ""))}</p></header>',
         f'<div class="band" aria-label="全書命題，本局環段：{esc("、".join(環字))}">{帶}</div>']
    節名 = [h[3:] for h in 局["節"] if h in 七節]
    rail = "".join(f'<a href="#{sid}-s{七節.index("## " + n) + 1}">{esc(n)}</a>' for n in 節名)
    o.append(f'<div class="ju-wrap"><nav class="rail" aria-label="節軌">{rail}</nav><div class="ju-body">')
    cur = None
    uid_n = 0
    for x in 局["項"]:
        節 = x["節"]
        if 節 == "## 附、源":
            continue
        if 節 != cur:
            if cur is not None:
                o.append("</section>")
            cur = 節
            if 節 in 七節:
                k = 七節.index(節) + 1
                o.append(f'<section class="sec" id="{sid}-s{k}"><h2><span class="lab">第{中數(k)}節</span>{esc(節[3:].split("、", 1)[-1])}</h2>')
            elif 節 == "前":
                o.append('<section class="sec">')
            else:
                o.append(f'<section class="sec"><h2>{esc(節[3:])}</h2>')
        t = x["型"]
        if t == "段":
            s = x["文"]
            if s.startswith("按："):
                o.append(f'<p class="m an"><span class="seal seal-an">按</span>{行內(s[2:])}</p>')
            else:
                o.append(f'<p class="m">{行內(s)}</p>')
        elif t == "h3":
            if x["文"] == "反局":
                o.append('<h3><span class="seal seal-zhu">反</span>反局</h3>')
            else:
                o.append(f'<h3 class="m">{行內(x["文"])}</h3>')
        elif t in ("ul", "ol"):
            o.append(f'<{t} class="m">' + "".join(f"<li>{行內(l)}</li>" for l in x["行"]) + f"</{t}>")
        elif t == "表":
            o.append(畫表(x["行"]))
        elif t == "引":
            src = 局["書源"].get(x["鍵"], {})
            wh = '<span class="weihe">未核</span>' if x.get("ok") is False else ""
            o.append(f'<blockquote><p>{"<br>".join(esc(l) for l in x["行"])}</p>'
                     f'<footer>{esc(src.get("名", x["鍵"]))}{wh}</footer></blockquote>')
        elif t == "塊":
            uid_n += 1
            o.append(畫塊(x, 局, f"r{sid[3:]}{uid_n}"))
    if cur is not None:
        o.append("</section>")
    o.append("</div></div>")
    o.append(版記(局, 封))
    o.append("</section>")
    return "".join(o)


def 版記(局, 封):
    紅 = 局["紅"]
    綠 = len(局["驗"]) - len(紅)
    o = ['<footer class="colophon">',
         f'<div>字數 {局.get("字數", 0)}　稿次 {esc(局["fm"].get("稿", "?"))}　驗：{綠} 綠 {len(紅)} 紅</div>']
    if 紅:
        o.append('<h4>驗紅</h4><ul>' + "".join(
            f'<li class="red">{c["條"]}・{esc(c["名"])}：{esc(c["因"])}</li>' for c in 紅) + "</ul>")
    o.append("<h4>封駁</h4>")
    if 封:
        li = []
        for r in sorted(封, key=lambda x: (int(x.get("稿", 0) or 0), int(x.get("輪", 0) or 0))):
            cls = ' class="red"' if 駁否(r) else ""
            li.append(f'<li{cls}>{esc(r.get("日", ""))}　稿{esc(r.get("稿", ""))}・第{esc(r.get("輪", ""))}輪　'
                      f'{esc(r.get("審者", ""))}　{esc(r.get("分", ""))}　{esc(r.get("判", ""))}　{esc(r.get("語", ""))}</li>')
        o.append("<ul>" + "".join(li) + "</ul>")
    else:
        o.append("<div>未審</div>")
    if 局["書源"]:
        o.append("<h4>書源</h4><ul>" + "".join(
            f'<li>{esc(k)}　{esc(v["名"])}　<span>工坊/原文抽取/{esc(v["檔"])}</span></li>' for k, v in 局["書源"].items()) + "</ul>")
    if 局["來源"]:
        o.append("<h4>來源</h4><ul>" + "".join(
            f'<li>{esc(k)}　{esc(v["發布者"])}，<a href="{esc(v["網址"])}" target="_blank" rel="noopener">{esc(v["標題"])}</a>，{esc(v["日期"])}</li>'
            for k, v in 局["來源"].items()) + "</ul>")
    o.append("</footer>")
    return "".join(o)


def 畫首頁(局們, 封表, 今日):
    o = ['<section class="scene" id="home" aria-label="書首">',
         '<header class="cover"><h1>中國系統學</h1>',
         f'<div class="mini">作者 著，Claude 共同作者　已寫 {len(局們)} 局　最後出檔 {今日}</div></header>',
         '<div class="huan">', 環圖("hm"),
         '<ol class="props">' + "".join(
             f'<li class="{"tail" if i >= 9 else ""}"><span>{i + 1:02d}</span><span>{esc(s)}</span></li>'
             for i, s in enumerate(命題句)) + '</ol></div>',
         '<h2 class="hd">局目</h2>']
    by卷 = {}
    for j in 局們:
        by卷.setdefault(j["卷號"], []).append(j)
    for 卷號 in sorted(by卷):
        js = sorted(by卷[卷號], key=lambda j: (int(j["fm"].get("局", "0")) if j["fm"].get("局", "").isdigit() else 999))
        fm0 = js[0]["fm"]
        o.append(f'<h3 class="juan-h">卷{esc(fm0.get("卷", 中數(int(卷號))))}　{esc(fm0.get("卷名", ""))}'
                 f'<span class="mini">{len(js)} 局　{sum(j.get("字數", 0) for j in js)} 字</span></h3><ul class="juml">')
        for j in js:
            fm = j["fm"]
            st, 駁 = 封駁狀態(封表.get(str(fm.get("局", "")), []))
            st_html = f'<span class="zhu">{esc(st)}</span>' if 駁 else esc(st)
            紅 = f'　<span class="zhu">驗 {len(j["紅"])} 紅</span>' if j["紅"] else "　驗全綠"
            o.append(
                f'<li class="ju-row"><div class="ju-no"><b>{esc(fm.get("局", "?"))}</b>'
                + ('擬號' if fm.get("局號") == "擬" else "定號") + '</div><div class="ju-main">'
                f'<a class="ju-name" href="#{景id(j)}">{esc(fm.get("名", j["檔"].stem))}</a>'
                f'<p class="ju-pan">{行內(fm.get("判", ""))}</p><p class="ju-wen">問：{行內(fm.get("問", ""))}</p>'
                f'<div class="mini">{j.get("字數", 0)} 字　稿 {esc(fm.get("稿", "?"))}　{st_html}{紅}</div></div></li>')
        o.append("</ul>")
    # 十維總帳
    o.append('<h2 class="hd">十維總帳</h2><div class="sx"><table class="ledger"><thead><tr><th class="c0">戰役</th>'
             + "".join(f"<th>{d}</th>" for d in 十維) + '<th>斷</th></tr></thead><tbody>')
    n = 0
    for j in sorted(局們, key=lambda j: 景id(j)):
        for b in j["塊"]:
            if b["名"] != "戰役":
                continue
            d = b["戰"]
            n += 1
            斷 = set(d["斷點"])
            cells = []
            for k in 十維:
                cls = ' class="cut"' if k in 斷 else ""
                cells.append(f'<td{cls}>{優牌(d["優"].get(k, ""), d)}</td>')
            tds = "".join(cells)
            dn = f'{esc(d["斷方"])}：{"→".join(esc(x) for x in d["斷點"])}' if d["斷點"] else "—"
            o.append(f'<tr><td class="c0"><a href="#{景id(j)}">{esc(d["題"])}</a>'
                     f'<div class="mini">局{esc(j["fm"].get("局", ""))}・強 {esc(d["強名"])}　弱 {esc(d["弱名"])}</div></td>'
                     f'{tds}<td class="dn"><span class="zhu">{dn}</span></td></tr>')
    if not n:
        o.append('<tr><td class="c0">尚無戰役</td>' + "<td></td>" * 11 + "</tr>")
    o.append('</tbody></table></div><p class="mini">格內是該維佔優的一方：甲韋為強方，鏃綠為弱方，框線為均。朱框是斷點所在兩維。</p>')
    # 卷目
    動 = {j["卷號"] for j in 局們}
    o.append('<h2 class="hd">卷目</h2><ul class="juanmu">')
    for i, nm in enumerate(卷名表):
        實 = f"{i + 1:02d}" in 動
        o.append(f'<li class="{"" if 實 else "xu"}">卷{中數(i + 1)}　{nm}' + ('<span class="ni">擬</span>' if i >= 1 else "") + "</li>")
    o.append("</ul></section>")
    return "".join(o)


FONTS = ('https://fonts.googleapis.com/css2?family=Noto+Serif+TC:wght@400;600;900'
         '&family=Noto+Sans+TC:wght@400;500;700&display=swap')


def 片段(局們, 封表, 今日):
    色 = 讀色()
    封by局 = 封表
    內 = [畫首頁(局們, 封by局, 今日)]
    for j in sorted(局們, key=景id):
        try:
            內.append(畫局(j, 封by局.get(str(j["fm"].get("局", "")), [])))
        except Exception as e:   # 半成品局檔也不准拖垮全書
            內.append(f'<section class="scene" id="{景id(j)}"><nav class="crumb"><a href="#home">回書首</a></nav>'
                      f'<p class="zhu">此局畫不出：{esc(type(e).__name__)} {esc(e)}</p></section>')
    return ('<title>中國系統學</title>\n'
            '<meta name="claude:viewport-fit-sides" content="cover">\n'
            f'<link rel="stylesheet" href="{esc(FONTS)}">\n'
            f'<style>{css(色)}</style>\n'
            f'<main class="book">{"".join(內)}</main>\n'
            f'<script>{腳本}</script>\n')


# ───────────────────────── 出庫 ─────────────────────────

def 寫csv(名, 頭, rows):
    with open(庫 / 名, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(頭)
        w.writerows(rows)


def 出庫(局們, 封表):
    局r, 戰r, 維r, 人r, 模r, 帳r, 證r, 源r = [], [], [], [], [], [], [], []
    for j in 局們:
        fm = j["fm"]
        g = fm.get("局", "")
        st, _ = 封駁狀態(封表.get(str(g), []))
        局r.append([fm.get("卷", ""), fm.get("卷名", ""), g, fm.get("局號", ""), fm.get("名", ""), fm.get("問", ""),
                   fm.get("判", ""), fm.get("環段", ""), j.get("字數", 0), fm.get("稿", ""), st,
                   "綠" if not j["紅"] else f"紅{len(j['紅'])}", j["相對"]])
        for b in j["塊"]:
            rs = 列(b)
            if b["名"] == "戰役":
                d = b["戰"]
                戰r.append([g, d["題"], d["年"], d["強"], d["弱"], d["勝"], d["斷方"], "→".join(d["斷點"]), d["斷語"], d["結論"]])
                for r in d["維"]:
                    r = r + [""] * (5 - len(r))
                    核 = d.get("核", {}).get(r[0])
                    維r.append([g, d["題"], r[0], r[1], r[2], r[3], r[4], "缺" if r[3] == "缺" else ("是" if 核 else "否")])
            elif b["名"] == "人物":
                kv = {r[0]: "｜".join(r[1:]) for r in rs}
                人r.append([g, b["題"]] + [kv.get(k, "") for k in 人物五欄] + [kv.get("失效", "")])
            elif b["名"] == "模型":
                kv = {r[0]: "｜".join(r[1:]) for r in rs if r[0] != "閘"}
                閘 = "；".join("：".join(r[1:3]) for r in rs if r[0] == "閘")
                模r.append([g, b["題"], kv.get("定義", ""), kv.get("公式", ""), kv.get("前提", ""), 閘])
            elif b["名"] == "帳":
                for r in rs:
                    if r == ["項", "值", "as-of", "來源鍵"]:
                        continue
                    r = r + [""] * (4 - len(r))
                    s = j["來源"].get(r[3], {})
                    帳r.append([g, b["題"], r[0], r[1], r[2], r[3], s.get("發布者", ""), s.get("網址", "")])
        for x in j.get("書證", []):
            證r.append([g, x["類"], x["位"], x["文"], x["鍵"], x["檔"], x["逐字"]])
        for k, v in j["來源"].items():
            源r.append([g, k, v["發布者"], v["標題"], v["日期"], v["網址"]])
    寫csv("局.csv", ["卷", "卷名", "局", "局號", "名", "問", "判", "環段", "字數", "稿", "封駁狀態", "驗", "檔"], 局r)
    寫csv("戰役.csv", ["局", "戰役", "年", "強", "弱", "勝", "斷方", "斷點", "斷語", "結論"], 戰r)
    寫csv("十維.csv", ["局", "戰役", "維", "優方", "理由", "書證", "書源", "逐字"], 維r)
    寫csv("人物.csv", ["局", "人物"] + 人物五欄 + ["失效"], 人r)
    寫csv("模型.csv", ["局", "模型", "定義", "公式", "前提", "閘"], 模r)
    寫csv("現代帳.csv", ["局", "帳", "項", "值", "as-of", "來源鍵", "發布者", "網址"], 帳r)
    寫csv("書證.csv", ["局", "類", "位置", "引文", "書源鍵", "書源檔", "逐字"], 證r)
    寫csv("來源.csv", ["局", "鍵", "發布者", "標題", "日期", "網址"], 源r)


# ───────────────────────── 指令 ─────────────────────────

def 掃(args):
    if args:
        ps = [Path(a).resolve() for a in args]
    else:
        ps = sorted(書根.glob("卷*/局*.md"))
    局們 = []
    for p in ps:
        try:
            局們.append(解析(p))
        except Exception as e:
            print(f"紅 {p.name} 讀不了：{type(e).__name__} {e}")
    return 局們


def 報告(局們):
    紅總 = 0
    for j in 局們:
        try:
            驗局(j)
        except Exception as e:
            j["驗"] = [{"條": 0, "名": "驗", "綠紅": "紅", "因": f"驗到一半當掉：{type(e).__name__} {e}"}]
            j["紅"] = j["驗"]
            j.setdefault("字數", 0)
            j.setdefault("書證", [])
        print(f"\n── {j['相對']}　局{j['fm'].get('局', '?')} {j['fm'].get('名', '')}")
        for c in j["驗"]:
            print(f"  {c['綠紅']} {c['條']:>2} {c['名']}：{c['因']}")
        紅總 += len(j["紅"])
    print(f"\n共 {len(局們)} 局，紅 {紅總} 條")
    return 紅總


def 寫驗json(局們):
    庫.mkdir(exist_ok=True)
    data = [{"檔": j["相對"], "局": j["fm"].get("局", ""), "名": j["fm"].get("名", ""),
             "字數": j.get("字數", 0), "條目": j["驗"]} for j in 局們]
    (庫 / "驗.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def 封表():
    t = {}
    for r in 讀封駁():
        t.setdefault(str(r.get("局", "")), []).append(r)
    return t


def 出():
    局們 = 掃([])
    報告(局們)
    寫驗json(局們)
    封 = 封表()
    出庫(局們, 封)
    今日 = datetime.date.today().isoformat()
    frag = 片段(局們, 封, 今日)
    (庫 / "成品.html").write_text(frag, encoding="utf-8")
    full = ('<!doctype html>\n<html lang="zh-Hant">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            + frag.split("<main", 1)[0] + "</head>\n<body>\n<main" + frag.split("<main", 1)[1] + "</body>\n</html>\n")
    (書根 / "中國系統學.html").write_text(full, encoding="utf-8")
    print(f"出：{庫 / '成品.html'}\n出：{書根 / '中國系統學.html'}")


def 截(景="ju-0114"):
    from playwright.sync_api import sync_playwright
    out = 庫 / "截圖"
    out.mkdir(parents=True, exist_ok=True)
    url = (書根 / "中國系統學.html").as_uri()
    壞 = []
    with sync_playwright() as p:
        br = p.chromium.launch()
        for 名, h in (("首頁", ""), (景, "#" + 景)):
            for w in (1280, 400):
                pg = br.new_page(viewport={"width": w, "height": 900})
                pg.goto(url + h)
                pg.evaluate("document.fonts.ready")
                pg.wait_for_timeout(1800)
                sw, iw = pg.evaluate("[document.documentElement.scrollWidth, innerWidth]")
                if sw > iw:
                    壞.append(f"{名} {w}px 橫捲：scrollWidth {sw} > innerWidth {iw}")
                f = out / f"{名}_{w}.png"
                pg.screenshot(path=str(f), full_page=True)
                print(f"截：{f}　scrollWidth {sw} / innerWidth {iw}")
                pg.close()
        br.close()
    for x in 壞:
        print("紅", x)
    assert not 壞, "頁面本體橫向捲動"


def main(argv):
    if not argv or argv[0] not in ("驗", "出", "截"):
        print(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]
    if cmd == "驗":
        局們 = 掃(rest)
        紅 = 報告(局們)
        if not rest:
            寫驗json(局們)
        return 1 if 紅 else 0
    if cmd == "出":
        出()
        return 0
    截(*(rest[:1] or []))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
