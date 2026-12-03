# -*- coding: utf-8 -*-
"""情報台的料與色。改了總庫的表或色名，重跑這支；tai.html / tai.css / tai.js 不用動。

  py -3 -X utf8 戰略策略庫/web/_tai_build.py
    → web/tai_data.json   總庫各志、鏈、局、收錄、書證二層（哪張表不在就跳過）
    → web/tai_se.css      三班的色（宣德、夜、日）。色只從 翰林/色.json 取名，這裡不寫色碼。
"""
import csv, json, sys
from datetime import datetime
from pathlib import Path

WEB = Path(__file__).resolve().parent
VAULT = WEB.parent
KU = VAULT / "系統學" / "_庫"
SE = VAULT.parent / "翰林" / "色.json"

# 夜班：深絹上落冷字，不走黑底金字。日班：月白紙、松煙字。
YE = {"band": "三綠", "bandfg": "深絹夜頁", "bg": "深絹夜頁", "pane": "墨-絹", "fg": "月白", "dim": "天青", "mute": "三青", "acc": "飛白", "acc2": "縹淺",
      "ok": "三綠", "warn": "赭魁", "stamp": "褪朱", "deep": "松煙",
      "k-ren": "飛白", "k-ju": "褪朱", "k-zhi": "澄江", "k-ce": "三綠", "k-shu": "春風", "k-wen": "遠水",
      "k-yi": "客舍", "k-yan": "赭魁", "k-qi": "竹杖", "k-xi": "雨幕", "k-ta": "空紙"}
RI = {"band": "頭綠", "bandfg": "甜白", "bg": "月白二", "pane": "甜白", "fg": "松煙", "dim": "孤煙", "mute": "遠水", "acc": "霽青", "acc2": "石青",
      "ok": "頭綠", "warn": "朱拓", "stamp": "硃砂", "deep": "月白",
      "k-ren": "石青", "k-ju": "硃-封", "k-zhi": "花青", "k-ce": "石綠欄", "k-shu": "巷磚", "k-wen": "孤煙",
      "k-yi": "艾綠", "k-yan": "赭石", "k-qi": "封泥褐", "k-xi": "春潮", "k-ta": "遠水"}


# 宣德班：祭紅是釉、甜白是胎、霽青是青花。紅落在帶、線、印上，不鋪紙。
XU = {"band": "祭紅", "bandfg": "甜白", "bg": "牙色", "pane": "甜白", "fg": "松煙", "dim": "封泥褐", "mute": "敖塵",
      "acc": "祭紅", "acc2": "碑陰", "ok": "霽青", "warn": "朱拓", "stamp": "硃砂", "deep": "冷白",
      "k-ren": "霽青", "k-ju": "祭紅", "k-zhi": "花青", "k-ce": "石綠欄", "k-shu": "巷磚", "k-wen": "封泥褐",
      "k-yi": "艾綠", "k-yan": "赭石", "k-qi": "麻編", "k-xi": "石青", "k-ta": "遠水"}


def rd(name):
    p = KU / name
    if not p.exists():
        return None
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    inks = json.loads(SE.read_text(encoding="utf-8"))["inks"]
    def block(sel, m):
        return sel + "{" + ";".join(f"--{k}:{inks[v]['hex']}" for k, v in m.items()) + "}"
    (WEB / "tai_se.css").write_text(
        "/* 機出：_tai_build.py。色名在那支裡，值在 翰林/色.json。不手改。 */\n"
        + block(":root", XU) + "\n" + block(':root[data-ban="ye"]', YE) + "\n" + block(':root[data-ban="ri"]', RI) + "\n", encoding="utf-8")

    out, have, miss = {"gen": datetime.now().strftime("%Y-%m-%d %H:%M"), "zhi": {}}, [], []
    for jia, name, key in (("人", "人物志.csv", "人物"), ("策", "策志.csv", "模型"), ("局", "局志.csv", "局"),
                           ("制", "制志.csv", "制度"), ("書", "書志.csv", "書")):
        rows = rd(name)
        (have if rows is not None else miss).append(name)
        out["zhi"][jia] = {r[key]: {k: v for k, v in r.items() if k != key} for r in rows or []}
    for k, name in (("lian", "鏈.csv"), ("ju", "局.csv"), ("daijue", "待決.csv")):
        rows = rd(name)
        (have if rows is not None else miss).append(name)
        out[k] = rows or []
    # 收錄：有人物總表用它；沒有就從人物、不收兩張現算
    shou = {}
    zong = rd("人物總表.csv")
    if zong is not None:
        have.append("人物總表.csv")
        shou = {r["人物"]: [r["收錄"], r.get("缺哪一問", "")] for r in zong}
    else:
        miss.append("人物總表.csv")
        for r in rd("人物.csv") or []:
            shou[r["人物"]] = ["人物誌", ""]
        on = {r["人物"] for r in out["lian"]}
        for r in rd("不收.csv") or []:
            q = r.get("缺哪一問", "")
            shou[r["人物"]] = ["候朱" if q.startswith("候朱") else ("掛事" if r["人物"] in on else "不收"), q]
    out["shou"] = shou
    zheng = {}
    rows = rd("書證總表.csv")
    (have if rows is not None else miss).append("書證總表.csv")
    for r in rows or []:
        zheng.setdefault(r["卡"], []).append([r.get("二層", ""), r.get("文卡", ""), r.get("差", "")])
    out["zheng"] = zheng
    out["have"], out["miss"] = have, miss
    (WEB / "tai_data.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"tai_data.json {(WEB / 'tai_data.json').stat().st_size // 1024}KB　收：{'、'.join(have)}")
    if miss:
        print("還沒有、先跳過：" + "、".join(miss))


def chengpin():
    """Artifact 用的一包：單頁（樣式、程式內嵌）＋ vault.json ＋ tai_data.json。本機路徑不帶出去。"""
    sys.path.insert(0, str(VAULT))
    from serve import load_vault
    out = WEB / "_成品"
    out.mkdir(exist_ok=True)
    v = load_vault()
    v.pop("root", None)
    for n in v["notes"]:
        n.pop("path", None)
    (out / "vault.json").write_text(json.dumps(v, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (out / "tai_data.json").write_text((WEB / "tai_data.json").read_text(encoding="utf-8"), encoding="utf-8")
    html = (WEB / "tai.html").read_text(encoding="utf-8")
    body = html.split("<body>", 1)[1].split("<script", 1)[0]
    body = body.replace('<a href="/" title="回原來的門下直房">舊門</a>', "")
    js = (WEB / "tai.js").read_text(encoding="utf-8").replace("</", "<\\/")
    page = "\n".join([
        "<title>策略庫情報台</title>",
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+TC:wght@500;700;900&family=Noto+Sans+TC:wght@400;500;700&display=swap">',
        "<style>" + (WEB / "tai_se.css").read_text(encoding="utf-8") + (WEB / "tai.css").read_text(encoding="utf-8") + "</style>",
        body,
        "<script>window.TAI_VAULT='vault.json';window.TAI_DATA='tai_data.json';</script>",
        "<script>" + js + "</script>", ""])
    (out / "情報台.html").write_text(page, encoding="utf-8")
    print(f"成品：情報台.html {len(page) // 1024}KB　vault.json {(out / 'vault.json').stat().st_size // 1024}KB")


if __name__ == "__main__":
    main()
    if "--成品" in sys.argv:
        chengpin()
