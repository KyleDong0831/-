"""系統學函的畫面。先跑 `_系.py 出`，再跑這支。

  py -3 -X utf8 戰略策略庫/系統學/_頁.py
    → 系統學/系統學.html        本機雙擊看（資料內嵌）
    → 系統學/_庫/成品.html      上 Artifact（資料走旁邊的 data.json）
    → 系統學/_庫/data.json

色只從 翰林/色.json 取名，原始碼不寫色碼。
"""
import html, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
KU = HERE / "_庫"
INK = {"paper": "白天案", "ink": "松煙", "zu": "鏃綠", "wei": "甲韋", "shuang": "刃霜", "zhu": "紅纓"}
PY = {"勢": "shi", "兵": "bing", "奇": "qi", "克": "ke", "地": "di", "糧": "liang", "調": "diao", "法": "fa",
      "御": "yu", "諫": "jian", "局": "ju", "變": "bian", "制": "zhi", "引": "yin", "醫": "yi"}
RING = list("勢兵地糧調法御諫局")
LAW = ["勢起於兵。", "兵行於地。", "地賴糧草。", "糧成於調度。", "調受於法。", "法運於御。", "御正於諫。", "諫明於局。",
       "局變成勢。", "勢久成引。", "引大為文明。"]
# Master Prompt 總圖，照原樣：頂、七行對、底
MAP_ROWS = [("制", "人"), ("諫", "局"), ("御", "變"), ("法", "糧"), ("調", "地"), ("克", "奇"), ("兵", "戰")]
DIMS = list("勢兵奇克地糧調法御諫")


def esc(s):
    return html.escape(str(s), quote=True)


def inline(s):
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return s


def md(text):
    """段、清單、引文、小標。夠這一函用。"""
    out, para, lst, quo = [], [], [], []
    def flush():
        nonlocal para, lst, quo
        if para:
            t = "".join(para)
            cls = ' class="an"' if t.startswith("按") else ""
            out.append(f"<p{cls}>{inline(t)}</p>")
        if lst:
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in lst) + "</ul>")
        if quo:
            out.append("<blockquote>" + "<br>".join(inline(x) for x in quo) + "</blockquote>")
        para, lst, quo = [], [], []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            flush()
        elif s.startswith("```"):
            flush()
        elif s.startswith("### "):
            flush(); out.append(f"<h5>{inline(s[4:])}</h5>")
        elif re.match(r"^([-*]|\d+\.)\s+", s):
            if para or quo:
                flush()
            lst.append(re.sub(r"^([-*]|\d+\.)\s+", "", s))
        elif s.startswith(">"):
            if para or lst:
                flush()
            quo.append(s.lstrip(">").strip())
        elif s.startswith("|"):
            continue
        else:
            if lst or quo:
                flush()
            para.append(s)
    flush()
    return "\n".join(out)


def table(head, rows, cls=""):
    th = "".join(f"<th>{esc(h)}</th>" for h in head)
    def td(c):
        if cls == "lian" and c in ("制", "事"):
            return f'<td><span class="chip {"on" if c == "制" else "off"}">{c}</span></td>'
        return f"<td>{inline(c)}</td>"
    body = "".join("<tr>" + "".join(td(c) for c in r) + "</tr>" for r in rows)
    return f'<div class="scroll"><table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'


def colors():
    inks = json.loads((ROOT / "翰林" / "色.json").read_text(encoding="utf-8"))["inks"]
    return {k: inks[v]["hex"] for k, v in INK.items()}


CSS = """
/* 版：一張總圖當門，十五模組一字一段往下排，洞與表殿後。紙是白天案，朱只落鎖、缺、洞。 */
:root{--paper:%(paper)s;--ink:%(ink)s;--zu:%(zu)s;--wei:%(wei)s;--shuang:%(shuang)s;--zhu:%(zhu)s;
 --sheet:color-mix(in srgb,var(--paper) 55%%,white);--line:color-mix(in srgb,var(--ink) 22%%,var(--paper));
 --soft:color-mix(in srgb,var(--ink) 62%%,var(--paper));--wash:color-mix(in srgb,var(--zu) 12%%,var(--paper));
 --disp:"Noto Serif TC","Songti TC","PMingLiU",serif;--body:"Noto Sans TC","PingFang TC","Microsoft JhengHei",sans-serif;
 --mono:ui-monospace,"Cascadia Mono",Consolas,monospace;color-scheme:light}
*{box-sizing:border-box}
body{background:var(--paper);color:var(--ink);font-family:var(--body);font-size:16px;line-height:1.75}
.wrap{max-width:1180px;margin:0 auto;padding-block:28px 72px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));display:flex;flex-direction:column;gap:56px}
h1,h2,h3{font-family:var(--disp);font-weight:700;margin:0;text-wrap:balance;line-height:1.25}
h1{font-size:clamp(34px,5.4vw,60px);letter-spacing:.04em}
h2{font-size:clamp(24px,3vw,34px)}
h5{font-family:var(--body);font-size:14px;margin:0;color:var(--soft)}
p{margin:0}a{color:inherit}
code{font-family:var(--mono);font-size:.86em;background:var(--wash);padding:1px 5px;border-radius:3px;overflow-wrap:anywhere}
.eyebrow{font-size:13px;letter-spacing:.18em;color:var(--soft)}
.top{display:flex;flex-direction:column;gap:14px;border-bottom:3px double var(--ink);padding-bottom:22px}
.thesis{font-family:var(--disp);font-size:clamp(18px,2.2vw,24px);line-height:1.6;max-width:30em}
.counts{display:flex;flex-wrap:wrap;gap:6px 22px;font-size:14px;color:var(--soft);font-variant-numeric:tabular-nums}
.counts b{color:var(--ink);font-size:18px;font-family:var(--disp);margin-right:3px}
.sec{display:flex;flex-direction:column;gap:20px}
.lede{max-width:40em;color:var(--soft);font-size:15px}
/* 總圖 */
.mapwrap{display:grid;grid-template-columns:minmax(0,560px) minmax(0,380px);gap:28px 64px;align-items:start}
.map{display:grid;grid-template-columns:1fr 1fr;gap:8px;max-width:560px}
.cell{display:flex;align-items:baseline;gap:10px;padding:10px 14px;border:1.5px solid var(--ink);background:var(--sheet);text-decoration:none;min-width:0}
.cell:hover,.cell:focus-visible{background:var(--wash);outline:2px solid var(--zu);outline-offset:1px}
.cell .z{font-family:var(--disp);font-size:30px;font-weight:700;line-height:1}
.cell .s{font-size:13px;color:var(--soft);min-width:0}
.cell .n{margin-left:auto;font-size:12px;color:var(--soft);font-variant-numeric:tabular-nums;white-space:nowrap}
.cell.span{grid-column:1/-1;justify-content:center}
.cell.span .n{margin-left:0}
.cell.ring{border-left:6px solid var(--zu)}
.cell.ghost{border-style:dashed;background:transparent;color:var(--soft)}
.cell.hole{border:1.5px dashed var(--zhu);background:transparent}
.cell.hole .s{color:var(--zhu)}
.holebox{margin-top:8px;max-width:560px;display:flex;flex-direction:column;gap:8px}
.key{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:13px;color:var(--soft)}
.key i{display:inline-block;width:18px;height:12px;vertical-align:-1px;margin-right:6px;border:1.5px solid var(--ink)}
.key .k1{border-left:6px solid var(--zu)}.key .k2{border-style:dashed}.key .k3{border:1.5px dashed var(--zhu)}
.law{display:flex;flex-direction:column;gap:0;border-top:1.5px solid var(--ink)}
.law li{list-style:none;display:flex;gap:12px;align-items:baseline;padding:7px 0;border-bottom:1px solid var(--line);font-family:var(--disp);font-size:19px}
.law{margin:0;padding:0}
.law .no{font-family:var(--mono);font-size:12px;color:var(--soft);width:1.6em}
.law .out{color:var(--wei)}
.law small{font-family:var(--body);font-size:12px;color:var(--soft);margin-left:auto}
/* 字帶 */
.strip{position:sticky;top:env(safe-area-inset-top,0px);z-index:5;background:var(--paper);border-block:1.5px solid var(--ink);display:flex;gap:2px;overflow-x:auto;padding:6px 0;margin-bottom:-24px}
body::before{content:"";position:fixed;inset:0 0 auto;height:env(safe-area-inset-top,0px);z-index:10;background:var(--paper)}
.strip a{flex:1 0 auto;min-width:40px;text-align:center;text-decoration:none;font-family:var(--disp);font-size:20px;font-weight:700;padding:4px 6px}
.strip a:hover,.strip a:focus-visible{background:var(--ink);color:var(--paper);outline:none}
.strip a.x{font-family:var(--body);font-size:13px;font-weight:400;align-self:center;color:var(--soft)}
/* 模組 */
.mod{display:flex;flex-direction:column;gap:18px;padding-top:26px;border-top:1.5px solid var(--ink);scroll-margin-top:64px}
.strip + .mod{border-top:0;padding-top:22px}
.mhead{display:grid;grid-template-columns:auto minmax(0,1fr);gap:8px 22px;align-items:start}
.mhead .big{font-family:var(--disp);font-size:clamp(72px,11vw,128px);font-weight:900;line-height:.9;grid-row:span 2}
.mhead .sys{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;font-size:14px;color:var(--soft);letter-spacing:.08em}
.chip{display:inline-block;font-size:12px;letter-spacing:.06em;padding:1px 8px;border:1px solid var(--ink);border-radius:2px;white-space:nowrap;color:var(--ink)}
.chip.on{background:var(--zu);border-color:var(--zu);color:var(--paper)}
.chip.off{border-style:dashed}
.chip.lock{border-color:var(--zhu);color:var(--zhu)}
.chip.open{background:var(--ink);color:var(--paper)}
.chip.res{border-color:var(--shuang);color:var(--shuang)}
.chip.ver{border-color:var(--wei);color:var(--wei)}
.tie{font-family:var(--disp);font-size:clamp(20px,2.5vw,28px);line-height:1.5;max-width:26em;text-wrap:balance}
.mbody{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:28px}
.col{display:flex;flex-direction:column;gap:18px;min-width:0}
.blk{display:flex;flex-direction:column;gap:8px;min-width:0}
.blk>h4{margin:0;font-size:13px;letter-spacing:.2em;color:var(--soft);font-weight:500;border-bottom:1px solid var(--line);padding-bottom:4px}
.blk p,.blk li{font-size:15px;max-width:38em}
.blk ul{margin:0;padding-left:1.2em;display:flex;flex-direction:column;gap:4px}
.blk p.an::first-letter{color:var(--wei)}
blockquote{margin:0;padding:6px 0 6px 14px;border-left:3px solid var(--zu);font-family:var(--disp);font-size:16px}
.q{display:flex;flex-direction:column;gap:4px}
.q .src{font-size:13px;color:var(--soft)}
.q .zhu{font-size:14px;color:var(--soft)}
.scroll{overflow-x:auto;max-width:100%%;min-width:0}
.wrap,.sec,.mod,.mbody,.col,.blk,.two,.mapwrap,.strip,.tools,.filters,.top{min-width:0}
table{border-collapse:collapse;width:100%%;font-size:14px;line-height:1.55}
th{text-align:left;font-weight:500;font-size:12px;letter-spacing:.12em;color:var(--soft);border-bottom:1.5px solid var(--ink);padding:5px 8px;white-space:nowrap}
td{border-bottom:1px solid var(--line);padding:7px 8px;vertical-align:top}
td:first-child{font-weight:700;white-space:nowrap}
table.lian td:nth-child(4){min-width:14em;color:var(--soft)}
table.lian td:nth-child(2),table.lian td:nth-child(3){min-width:7em}
table.lian td:nth-child(5){min-width:5em}
table.lian td:nth-child(6){white-space:nowrap}
.red{color:var(--zhu);font-size:13px}
/* 待決 */
.filters{display:flex;flex-wrap:wrap;gap:6px}
.filters button{font:inherit;font-size:13px;padding:3px 12px;border:1px solid var(--ink);background:transparent;color:var(--ink);cursor:pointer;border-radius:2px}
.filters button[aria-pressed="true"]{background:var(--ink);color:var(--paper)}
.filters button:focus-visible,input:focus-visible{outline:2px solid var(--zu);outline-offset:2px}
table.iss td:nth-child(1){font-family:var(--mono);font-size:12px;font-weight:400}
table.iss td:nth-child(3){font-weight:700;min-width:9em}
table.iss td:nth-child(5){min-width:16em;color:var(--soft)}
table.iss td:nth-child(6){min-width:18em}
table.iss td:nth-child(7){min-width:5em}
.zhubox{display:inline-block;width:100%%;min-height:1.6em;border-bottom:1px solid var(--zhu)}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%%,320px),1fr));gap:24px}
/* 戰役 */
table.zhan td,table.zhan th{text-align:center;padding:6px 5px}
table.zhan td:first-child,table.zhan th:first-child{text-align:left}
table.zhan td.core{background:var(--wash);font-weight:700}
table.zhan td.na{color:var(--line)}
table.zhan td:last-child,table.zhan th:last-child{text-align:left;min-width:16em;color:var(--soft)}
table.reads td,table.reads th{text-align:center;padding:6px 4px;font-size:13px}
table.reads td:first-child,table.reads th:first-child{text-align:left;white-space:nowrap}
table.reads td.hit{background:var(--wash);font-weight:500}
table.reads td:first-child .chip{font-family:var(--mono);font-size:10px;margin-left:6px;font-weight:400}
/* 人物 */
.tools{display:flex;flex-wrap:wrap;gap:10px;align-items:center}
input[type=search]{font:inherit;font-size:14px;padding:5px 10px;border:1px solid var(--ink);background:var(--sheet);color:var(--ink);min-width:0;width:min(100%%,240px);border-radius:2px}
table.ren td:nth-child(2),table.ren td:nth-child(3),table.ren td:nth-child(4),table.ren td:nth-child(5){white-space:nowrap}
table.ren td:nth-child(8),table.ren td:nth-child(9){color:var(--soft);font-weight:400}
.tall{max-height:560px;overflow:auto;border:1px solid var(--line);min-width:0;max-width:100%%}
.tall thead th{position:sticky;top:0;background:var(--paper)}
.note{font-size:13px;color:var(--soft);max-width:44em}
footer{font-size:13px;color:var(--soft);border-top:3px double var(--ink);padding-top:16px;display:flex;flex-direction:column;gap:4px}
@media (max-width:820px){
 .mapwrap,.mbody{grid-template-columns:minmax(0,1fr)}
 .cell .s{display:none}.cell.span .s,.cell.hole .s{display:inline}
 .tools{width:100%%}input[type=search]{width:100%%}
 table.ren{width:max-content;min-width:100%%}
 table.ren td:nth-child(6),table.ren td:nth-child(7){min-width:8em;max-width:14em}
 table.ren td:nth-child(8),table.ren td:nth-child(9){min-width:10em;max-width:16em}
}
@media (prefers-reduced-motion:no-preference){html{scroll-behavior:smooth}}
"""

JS = """
(function(){
var D=null;
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function draw(){
 var recBtn=document.querySelector('#renr button[aria-pressed="true"]');
 var modBtn=document.querySelector('#renf button[aria-pressed="true"]');
 var rec=recBtn?recBtn.dataset.r:'', mod=modBtn?modBtn.dataset.m:'', q=document.getElementById('renq').value.trim();
 var rows=D.people.filter(function(r){
  if(rec&&r['收錄']!==rec)return false;
  if(mod){
   var bag=((r['制列']||'')+'、'+(r['事列']||'')).split('、');
   if(bag.indexOf(mod)<0)return false;
  }
  if(q&&Object.keys(r).map(function(k){return r[k]}).join(' ').indexOf(q)<0)return false;
  return true});
 var tone={'人物誌':'on','候朱':'res','掛事':'ver','不收':'off'};
 document.getElementById('renbody').innerHTML=rows.map(function(r){
  var lock=r['已鎖']?'<span class="chip lock">'+esc(r['已鎖'])+'</span>':'';
  var rc=tone[r['收錄']]||'';
  return '<tr><td>'+esc(r['人物'])+'</td><td><span class="chip '+rc+'">'+esc(r['收錄'])+'</span></td><td>'+lock+'</td><td>'+esc(r['制列'])+'</td><td>'+esc(r['事列'])+'</td><td>'+esc(r['代表制度'])+'</td><td>'+esc(r['代表模型'])+'</td><td>'+esc(r['缺哪一問'])+'</td><td>'+esc(r['貼黃'])+'</td></tr>';
 }).join('')||'<tr><td colspan="9">沒有符合的人。</td></tr>';
 document.getElementById('rencount').textContent=rows.length+' 人';
}
function boot(d){D=d;
 function bind(sel){document.querySelectorAll(sel).forEach(function(b){b.addEventListener('click',function(){
  document.querySelectorAll(sel).forEach(function(x){x.setAttribute('aria-pressed','false')});
  b.setAttribute('aria-pressed','true');draw();})});}
 bind('#renr button');bind('#renf button');
 document.getElementById('renq').addEventListener('input',draw);draw();}
var inl=document.getElementById('inline-data');
if(!document.getElementById('renr')){}
else if(inl){boot(JSON.parse(inl.textContent))}
else{fetch('data.json').then(function(r){return r.json()}).then(boot).catch(function(){document.getElementById('rencount').textContent='人物表載入失敗'})}
document.querySelectorAll('#issf button').forEach(function(b){b.addEventListener('click',function(){
 document.querySelectorAll('#issf button').forEach(function(x){x.setAttribute('aria-pressed','false')});b.setAttribute('aria-pressed','true');
 var s=b.dataset.s;document.querySelectorAll('table.iss tbody tr').forEach(function(tr){tr.hidden=!!s&&tr.dataset.s!==s})})});
})();
"""


def chip_state(s):
    cls = {"OPEN": "open", "RESEARCH": "res", "VERIFY": "ver", "LOCKED": "lock"}.get(s, "")
    return f'<span class="chip {cls}">{esc(s)}</span>'


def build(inline_data):
    d = json.loads((KU / "系統學.json").read_text(encoding="utf-8"))
    mods = {m["字"]: m for m in d["模組"]}
    people, battles, models, insts, drop, issues = d["人物"], d["戰役"], d["模型"], d["制度"], d["不收"], d["待決"]
    roster = d.get("人物總表") or []
    REC = ("人物誌", "候朱", "掛事", "不收")
    rc = {k: sum(1 for r in roster if r.get("收錄") == k) for k in REC}
    n_lian = sum(len(m["鏈"]) for m in d["模組"])
    n_zhi = sum(1 for m in d["模組"] for r in m["鏈"] if r[-1] == "制")
    n_ju = sum(len(m["局"]) for m in d["模組"])
    n_q = sum(len(m["書證"]) for m in d["模組"])
    n_open = sum(1 for i in issues if i["態"] != "LOCKED")
    if roster:
        ku_counts = (f'<span><b>{len(roster)}</b>人入總表（人物誌 {rc["人物誌"]}・候朱 {rc["候朱"]}・掛事 {rc["掛事"]}・不收 {rc["不收"]}）</span>'
                     f'<span><b>{len(battles)}</b>仗</span><span><b>{len(models)}</b>模型</span>')
    elif people:
        ku_counts = (f'<span><b>{len(people)}</b>人進人物誌</span><span><b>{len(drop)}</b>人不收</span><span><b>{len(battles)}</b>仗</span><span><b>{len(models)}</b>模型</span>')
    else:
        ku_counts = ""
    P = []
    P.append('<title>中國系統學・十五模組</title>\n<meta name="claude:viewport-fit-sides" content="cover">')
    P.append('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+TC:wght@500;700;900&family=Noto+Sans+TC:wght@400;500;700&display=swap">')
    P.append("<style>" + CSS % colors() + "</style>")
    P.append('<div class="wrap">')
    # 頂
    P.append(f"""<header class="top"><div class="eyebrow">策略庫・系統學函　書的料櫃</div>
<h1>中國系統學</h1>
<p class="thesis">中國文明不是思想集合。中國文明是一套運行三千年的系統。</p>
<div class="counts"><span><b>15</b>模組</span><span><b>{n_lian}</b>條鏈（制 {n_zhi}・事 {n_lian - n_zhi}）</span><span><b>{n_ju}</b>局</span><span><b>{n_q}</b>條書證</span>
{ku_counts}<span><b>{len(issues)}</b>號待決表，{n_open} 號沒鎖</span></div></header>""")
    # 總圖
    def cell(z, extra=""):
        if z in mods:
            m = mods[z]
            ring = " ring" if z in RING else ""
            return (f'<a class="cell{ring}{extra}" href="#m-{PY[z]}"><span class="z">{z}</span><span class="s">{esc(m["系統"])}</span>'
                    f'<span class="n">鏈 {len(m["鏈"])}・局 {len(m["局"])}</span></a>')
        return f'<span class="cell ghost{extra}"><span class="z">{z}</span><span class="s">總圖有這格，十五模組沒有</span></span>'
    grid = [cell("引", " span")]
    for a, b in MAP_ROWS:
        grid += [cell(a), cell(b)]
    grid.append(cell("勢", " span"))
    yi = mods.get("醫")
    hole = (f'<a class="cell hole" href="#m-yi"><span class="z">醫</span><span class="s">診斷系統。十五模組有，總圖沒有這一格（CST-A-003）</span>'
            f'<span class="n">鏈 {len(yi["鏈"])}・局 {len(yi["局"])}</span></a>') if yi else ""
    law = "".join(f'<li><span class="no">{i:02d}</span><span class="{"out" if i > 9 else ""}">{esc(s)}</span>'
                  f'<small>{"成環" if i <= 9 else "出環"}</small></li>' for i, s in enumerate(LAW, 1))
    P.append(f"""<section class="sec" id="map"><h2>總圖</h2>
<p class="lede">Master Prompt 的「中國系統學核心模型」，格子照原樣排。點一格進那個模組。</p>
<div class="mapwrap"><div><div class="map">{''.join(grid)}</div>
<div class="holebox">{hole}
<div class="key"><span><i class="k1"></i>在十一句的環上</span><span><i></i>環外的模組</span><span><i class="k2"></i>不是模組</span><span><i class="k3"></i>圖上的洞</span></div></div></div>
<div class="sec" style="gap:10px"><div class="eyebrow">最高定律　十一句</div><ol class="law">{law}</ol>
<p class="note">前九句首尾相接；奇、克、變、制、醫五個模組不在十一句裡，各自掛在哪一節，看那個模組的「在環上」。</p></div></div></section>""")
    # 字帶
    P.append('<nav class="strip" aria-label="十五模組">' + "".join(f'<a href="#m-{PY[z]}">{z}</a>' for z in PY if z in mods)
             + '<a class="x" href="#issues">待決</a><a class="x" href="#reads">幾讀</a>' + ('<a class="x" href="#battles">戰役</a>' if battles else "")
             + ('<a class="x" href="#people">人物</a>' if roster or people else "") + '</nav>')
    # 模組
    for z in PY:
        m = mods.get(z)
        if not m:
            continue
        on = '<span class="chip on">環上</span>' if z in RING else ('<span class="chip">出環</span>' if z == "引" else '<span class="chip off">環外</span>')
        qs = "".join(f'<div class="q"><div class="src">{esc(q["書"])}　據〈{esc(q["據"])}〉</div><blockquote>{inline(q["文"])}</blockquote></div>' for q in m["書證"])
        red = f'<p class="red">機驗未過：{esc("；".join(m["紅"]))}</p>' if m["紅"] else ""
        P.append(f"""<section class="mod" id="m-{PY[z]}">
<div class="mhead"><div class="big">{z}</div><div class="sys"><span>{esc(m["系統"])}</span>{on}</div><p class="tie">{inline(m["貼黃"])}</p></div>{red}
<div class="mbody"><div class="col">
<div class="blk"><h4>問什麼</h4>{md(m["問"])}</div>
<div class="blk"><h4>在環上</h4>{md(m["環"])}</div>
<div class="blk"><h4>失效</h4>{md(m["失效"])}</div>
<div class="blk"><h4>待決</h4>{md(m["待決"])}</div>
</div><div class="col">
<div class="blk"><h4>鏈　人物 → 制度 → 模型　<span class="note">制 {sum(1 for r in m["鏈"] if r[-1] == "制")}・事 {sum(1 for r in m["鏈"] if r[-1] == "事")}</span></h4>{table(["人物", "制度或事件", "模型", "何以屬本模組", "據", "級"], m["鏈"], "lian")}</div>
<div class="blk"><h4>局　斷在哪</h4>{table(["局", "誰佔優", "斷在哪", "據"], m["局"])}</div>
<div class="blk"><h4>書證</h4>{qs}</div>
</div></div></section>""")
    # 待決
    rows = "".join(
        f'<tr data-s="{esc(i["態"])}"><td>{esc(i["號"])}</td><td>{chip_state(i["態"])}</td><td>{inline(i["題"])}</td><td>{esc(i["級"])}</td>'
        f'<td>{inline(i["候選或決議"])}</td><td>{inline(i["閣票"])}</td><td><span class="zhubox">{inline(i["朱"])}</span></td></tr>' for i in issues)
    states = ["OPEN", "RESEARCH", "VERIFY", "LOCKED"]
    fb = '<button type="button" id="iss-all" data-s="" aria-pressed="true">全部</button>' + "".join(
        f'<button type="button" id="iss-{s.lower()}" data-s="{s}" aria-pressed="false">{s} {sum(1 for i in issues if i["態"] == s)}</button>' for s in states)
    P.append(f"""<section class="sec" id="issues" style="scroll-margin-top:64px"><h2>待決</h2>
<p class="lede">底稿列的洞，追蹤表與 P0 板併成一張。「閣票」是內閣各席押的票，只是票擬。最右一欄留給朱批。</p>
<div class="filters" id="issf">{fb}</div>
<div class="scroll"><table class="iss"><thead><tr><th>號</th><th>態</th><th>題</th><th>級</th><th>候選或決議</th><th>閣票</th><th>朱</th></tr></thead><tbody>{rows}</tbody></table></div></section>""")
    # 一局幾讀
    claims = {}
    for z in PY:
        for r in (mods.get(z) or {"局": []})["局"]:
            claims.setdefault(re.sub(r"[（(].*$", "", r[0]).strip(), {})[z] = r
    cst = {"官渡之戰": "CST-D-001", "赤壁之戰": "CST-D-002", "井陘之戰": "CST-D-003", "長平之戰": "CST-D-004"}
    order = sorted(claims, key=lambda k: (-len(claims[k]), k))
    def ccell(k, z):
        r = claims[k].get(z)
        if not r:
            return "<td></td>"
        return f'<td class="hit" title="{esc(r[2])}">{esc(r[1][:5])}</td>'
    crow = "".join(f'<tr><td>{esc(k)}{" <span class=chip>" + cst[k] + "</span>" if k in cst else ""}</td>'
                   + "".join(ccell(k, z) for z in PY) + f"<td>{len(claims[k])}</td></tr>" for k in order)
    multi = sum(1 for k in claims if len(claims[k]) > 1)
    P.append(f"""<section class="sec" id="reads" style="scroll-margin-top:64px"><h2>一局幾讀</h2>
<p class="lede">十五張模組卡各自收了哪些局。一列是一局，有字的格子是那張模組卡說「這一局斷在我這裡」，字是它判的佔優方。{len(claims)} 局裡有 {multi} 局被兩張以上的卡收。官渡、赤壁、井陘、長平的核心模組是還沒決的四號，這張表是現在各卡的讀法，不是決議。</p>
<div class="scroll"><table class="reads"><thead><tr><th>局</th>{''.join(f'<th>{z}</th>' for z in PY)}<th>幾讀</th></tr></thead><tbody>{crow}</tbody></table></div></section>""")
    # 戰役
    def dim(r, k):
        v = (r.get(k) or "").strip()
        if not v or v == "缺":
            return '<td class="na">缺</td>'
        who, _, why = v.partition("｜")
        core = " class=\"core\"" if k == (r.get("核心模組") or "").strip() else ""
        return f'<td{core} title="{esc(why)}">{esc(who)}</td>'
    brow = "".join(f'<tr><td>{esc(r.get("戰役"))}</td>' + "".join(dim(r, k) for k in DIMS)
                   + f'<td>{esc(r.get("核心模組"))}</td><td>{esc(r.get("結論"))}</td></tr>' for r in battles)
    if battles:
        P.append(f"""<section class="sec" id="battles" style="scroll-margin-top:64px"><h2>戰役十維</h2>
<p class="lede">庫裡是打仗的局，一仗一列，十維各填誰佔優。底色那格是這一仗的核心模組。卡裡看不出來的填缺。十維每一格是庫工從那一仗自己的局卡讀的，不是從模組卡讀的，狀態「擬」。核心模組只在那張模組卡的局表真有這一仗時才填；官渡、赤壁、井陘、長平是待決號，其餘標待決的是原填的模組指不到。</p>
<div class="scroll"><table class="zhan"><thead><tr><th>戰役</th>{''.join(f'<th>{k}</th>' for k in DIMS)}<th>核心</th><th>結論</th></tr></thead><tbody>{brow}</tbody></table></div></section>""")
    # 人物
    if roster:
        def touches(r, z):
            return z in ((r.get("制列") or "") + "、" + (r.get("事列") or "")).split("、")
        cnt = {z: sum(1 for r in roster if touches(r, z)) for z in PY}
        rf = "".join(
            f'<button type="button" id="renr-{i}" data-r="{k}" aria-pressed="{"true" if i == 0 else "false"}">{esc(k)} {rc[k]}</button>'
            for i, k in enumerate(REC))
        pf = '<button type="button" id="ren-all" data-m="" aria-pressed="true">全部</button>' + "".join(
            f'<button type="button" id="ren-{PY[z]}" data-m="{z}" aria-pressed="false">{z} {cnt[z]}</button>' for z in PY)
        by_mod = {}
        for r in models:
            by_mod.setdefault(re.split(r"[、,，]", r.get("模組", "") or "缺")[0], []).append(r.get("模型", ""))
        mrows = [[z, str(len(by_mod.get(z, []))), "、".join(by_mod.get(z, [])) or "缺"] for z in PY]
        P.append(f"""<section class="sec" id="people" style="scroll-margin-top:64px"><h2>人物誌</h2>
<p class="lede">人卡 {len(roster)} 張進同一張總表。收錄照四步判：在人物表的記人物誌（{rc["人物誌"]}）；不收表的缺哪一問以「候朱」開頭的記候朱（{rc["候朱"]}）；鏈上有他的記掛事（{rc["掛事"]}）；其餘記不收（{rc["不收"]}）。已鎖三格：管仲是制、韓信是奇、魏徵是諫。制列、事列是他在鏈上的模組。代表制度、代表模型取人物表，表上沒有的留空。貼黃取人卡。狀態標「擬」。</p>
<div class="tools"><span class="note">收錄</span><div class="filters" id="renr" role="group" aria-label="收錄">{rf}</div><span class="note">模組</span><div class="filters" id="renf" role="group" aria-label="模組">{pf}</div><input type="search" id="renq" placeholder="找人、制度、模型、貼黃" aria-label="搜尋人物總表"><span class="note" id="rencount"></span></div>
<div class="tall"><table class="ren"><thead><tr><th>人物</th><th>收錄</th><th>已鎖</th><th>制列</th><th>事列</th><th>代表制度</th><th>代表模型</th><th>缺哪一問</th><th>貼黃</th></tr></thead><tbody id="renbody"><tr><td colspan="9">載入中</td></tr></tbody></table></div>
<div class="blk"><h4>模型　庫裡的策，按模組</h4>{table(["模組", "數", "模型"], mrows)}</div></section>""")
    elif people:
        P.append('<section class="sec" id="people" style="scroll-margin-top:64px"><h2>人物誌</h2><p class="lede">人物總表還沒長出來。先跑 <code>_系.py 出</code>。</p></section>')
    P.append(f"""<footer><span>卡是唯一源：<code>戰略策略庫/系統學/</code>　資料表：<code>系統學/_庫/*.csv</code>　機：<code>_系.py 驗｜驗庫｜出</code>、<code>_頁.py</code></span>
<span>底稿三份逐字存在 <code>中國系統學/規格/</code>。模型名帶「（擬）」的是蜂起的名，候朱批。</span></footer>""")
    P.append("</div>")
    payload = {"people": roster}
    if inline_data and roster:
        P.append('<script type="application/json" id="inline-data">' + json.dumps(payload, ensure_ascii=False).replace("</", "<\\/") + "</script>")
    P.append("<script>" + JS + "</script>")
    return "\n".join(P), payload


_AUTHOR = None
def author_name():
    """對外頁不寫作者名字。兩字從 meta 卡「□□的書」讀，原始碼不寫死。"""
    global _AUTHOR
    if _AUTHOR is None:
        t = (HERE / "中國系統學.md").read_text(encoding="utf-8")
        m = re.search(r"^([\u4e00-\u9fff]{2})的書", t, re.M)
        _AUTHOR = m.group(1) if m else ""
    return _AUTHOR


def mask_name(s):
    n = author_name()
    return s.replace(n, "作者") if n else s


def mask_tree(o):
    if isinstance(o, str):
        return mask_name(o)
    if isinstance(o, list):
        return [mask_tree(x) for x in o]
    if isinstance(o, dict):
        return {k: mask_tree(v) for k, v in o.items()}
    return o


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    page, payload = build(True)
    page = mask_name(page)
    (HERE / "系統學.html").write_text('<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head><body style="margin:0">\n' + page + "\n</body></html>", encoding="utf-8")
    page2, _ = build(False)
    page2 = mask_name(page2)
    (KU / "成品.html").write_text(page2, encoding="utf-8")
    payload = mask_tree(payload)
    (KU / "data.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    print(f"系統學.html {len(page)//1024}KB　成品.html {len(page2)//1024}KB　data.json {(KU/'data.json').stat().st_size//1024}KB　名字遮罩 {len(author_name())} 字")
