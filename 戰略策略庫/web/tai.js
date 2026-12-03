/* 情報台。一次讀進全庫，之後翻卷、篩、連線、對照、路徑都在本機算，不再跟伺服要。
   卡從 /api/vault 來；總庫的志、鏈、收錄、書證二層從 tai_data.json 來（_tai_build.py 出）。 */
(function () {
'use strict';
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const KIND = { 人: 'ren', 局: 'ju', 制: 'zhi', 策: 'ce', 書: 'shu', 文: 'wen', 醫: 'yi', 言: 'yan', 器: 'qi', 系統學: 'xi' };
const kc = f => KIND[f] || 'ta';
const MODS = [...'勢兵奇克地糧調法御諫局變制引醫'];
const ROW = 30;
const store = {
  get(k, d) { try { const v = localStorage.getItem('tai.' + k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem('tai.' + k, JSON.stringify(v)); } catch (e) { /* 存不了就算了 */ } }
};

let N = [], T = { zhi: {}, lian: [], ju: [], shou: {}, zheng: {}, daijue: [] };
const byId = new Map(), alias = new Map(), out = new Map(), inn = new Map(), adj = new Map();
let cur = null, pin = null, pathMode = false, pathRes = null;
let view = [], sel = -1, sort = '連', tab = null;
let hist = store.get('hist', []), hpos = hist.length - 1;

/* ── 開機 ── */
document.documentElement.dataset.ban = store.get('ban', 'xu');
['w1', 'w3'].forEach(k => { const v = store.get(k, 0); if (v) document.documentElement.style.setProperty('--' + k, v + 'px'); });
tick(); setInterval(tick, 20000);
Promise.all([
  fetch(window.TAI_VAULT || '/api/vault').then(r => r.json()),
  fetch(window.TAI_DATA || '/tai_data.json').then(r => r.json()).catch(() => null)
]).then(([v, t]) => { if (t) T = Object.assign(T, t); boot(v); })
  .catch(e => { $('#file').innerHTML = '<p class="boot">庫沒讀進來：' + esc(e.message) + '。伺服（8765）還開著嗎？</p>'; });

function tick() {
  const d = new Date(), p = n => String(n).padStart(2, '0');
  $('#ban-clock').textContent = `${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
}

function boot(v) {
  N = v.notes;
  const perShelf = {};
  N.forEach(n => { n.F = (n.folder || '').split('/')[0] || '其他'; byId.set(n.id, n); (perShelf[n.F] = perShelf[n.F] || []).push(n); });
  N.forEach(n => { (n.aliases || []).forEach(a => { if (!byId.has(a)) alias.set(a, n.id); }); if (n.title !== n.id && !byId.has(n.title)) alias.set(n.title, n.id); });
  Object.values(perShelf).forEach(a => a.sort((x, y) => x.title.localeCompare(y.title, 'zh-Hant')).forEach((n, i) => { n.no = n.F + '·' + String(i + 1).padStart(a.length > 999 ? 4 : 3, '0'); }));
  N.forEach(n => {
    const o = new Set((n.links || []).map(res).filter(Boolean)); o.delete(n.id);
    const i = new Set((n.backlinks || []).map(res).filter(Boolean)); i.delete(n.id);
    out.set(n.id, o); inn.set(n.id, i); adj.set(n.id, new Set([...o, ...i]));
    n.lo = (n.title + ' ' + (n.aliases || []).join(' ') + ' ' + (n.tiehuang || '')).toLowerCase();
  });
  $('#ban-count').textContent = N.length + ' 卷・' + String(v.generated || '').slice(5, 16).replace('T', ' ') + ' 點庫';
  wire();
  search();
  const h = decodeURIComponent(location.hash.slice(1));
  open(res(h) || (hist[hpos] && res(hist[hpos])) || res('中國系統學') || res('00_入口') || N[0].id);
}
function res(name) { return byId.has(name) ? name : alias.get(name) || null; }

/* ── 名冊 ── */
function parse(q) {
  const f = {}, w = [];
  q.trim().split(/\s+/).forEach(t => { const m = t.match(/^(架|朝|標|模|留|收)[:：](.+)$/); if (m) f[m[1] === '標' ? '朝' : m[1]] = m[2]; else if (t) w.push(t.toLowerCase()); });
  return { f, w };
}
function zrow(n) { const z = T.zhi[n.F]; return z ? z[n.title] : null; }
function modsOf(n) {
  const hard = new Set(), soft = new Set(), t = n.title;
  T.lian.forEach(r => { if (r['人物'] === t || (r['制度或事件'] || '').includes(t) || (r['模型'] || '').includes(t) || r['據'] === t) hard.add(r['模組']); });
  T.ju.forEach(r => { if ((r['局'] || '').startsWith(t) || r['據'] === t) hard.add(r['模組']); });
  const m = n.F === '系統學' && t.match(/^系統學・(.)$/); if (m) hard.add(m[1]);
  const z = zrow(n), zm = z && (z['對應模組'] || z['核心模組']);
  if (zm && zm !== '缺') zm.split('、').forEach(x => { if (!hard.has(x)) soft.add(x); });
  return { hard, soft };
}
function search() {
  const { f, w } = parse($('#q').value);
  let pool = [];
  for (const n of N) {
    if (f['朝'] && !(n.tags || []).includes(f['朝'])) continue;
    if (f['模']) { const m = modsOf(n); if (!m.hard.has(f['模']) && !m.soft.has(f['模'])) continue; }
    if (f['留']) { const z = zrow(n); if (!z || z['留下'] !== f['留']) continue; }
    if (f['收']) { const s = T.shou[n.title]; if (n.F !== '人' || !s || s[0] !== f['收']) continue; }
    let sc = 0, ok = true;
    for (const x of w) {
      if (n.title.toLowerCase() === x) sc += 9; else if (n.lo.includes(x)) sc += n.title.toLowerCase().includes(x) ? 5 : 3;
      else if ((n.body || '').toLowerCase().includes(x)) sc += 1; else { ok = false; break; }
    }
    if (ok) { n._s = sc; pool.push(n); }
  }
  const counts = {}; pool.forEach(n => { counts[n.F] = (counts[n.F] || 0) + 1; });
  if (f['架']) pool = pool.filter(n => n.F === f['架']);
  const key = { 連: (a, b) => b.degree - a.degree, 名: (a, b) => a.title.localeCompare(b.title, 'zh-Hant'), 近: (a, b) => b.mtime - a.mtime }[sort];
  pool.sort((a, b) => (b._s - a._s) || key(a, b));
  view = pool; sel = cur ? view.indexOf(cur) : -1;
  $('#facets').innerHTML = Object.entries(counts).sort((a, b) => b[1] - a[1]).map(([k, c]) =>
    `<button type="button" class="fc k-${kc(k)}" data-f="${esc(k)}" aria-pressed="${f['架'] === k}"><b>${esc(k)}</b>${c}</button>`).join('');
  $('#rcount').textContent = view.length + ' 卷';
  $('#qn').textContent = $('#q').value.trim() ? view.length : '';
  $('#rows-in').style.height = view.length * ROW + 'px';
  $('#rows').scrollTop = 0; drawRows();
}
function drawRows() {
  const box = $('#rows'), a = Math.max(0, Math.floor(box.scrollTop / ROW) - 10), b = Math.min(view.length, Math.ceil((box.scrollTop + box.clientHeight) / ROW) + 10);
  const top = view.length ? view[0].degree || 1 : 1;
  $('#rows-sl').style.transform = `translateY(${a * ROW}px)`;
  $('#rows-sl').innerHTML = view.slice(a, b).map((n, i) => {
    const k = a + i;
    return `<a class="row k-${kc(n.F)}${n === cur ? ' on' : ''}${n === pin ? ' pin' : ''}" href="#${encodeURIComponent(n.id)}" data-id="${esc(n.id)}" data-i="${k}">` +
      `<span class="no">${esc(n.no)}</span><span class="nm">${esc(n.title)}</span><span class="th">${esc(n.tiehuang || '')}</span>` +
      `<span class="dg" style="--p:${Math.min(100, Math.round(100 * n.degree / Math.max(top, 40)))}%">${n.degree}</span></a>`;
  }).join('') || '<p class="none">沒有符合的卷。把條件拿掉一個再試。</p>';
}
function reveal() {
  if (sel < 0) return;
  const box = $('#rows'), y = sel * ROW;
  if (y < box.scrollTop) box.scrollTop = y; else if (y + ROW > box.scrollTop + box.clientHeight) box.scrollTop = y + ROW - box.clientHeight;
  drawRows();
}
function setFacet(k) {
  const q = $('#q'), has = new RegExp('(^|\\s)架[:：]' + k + '(?=\\s|$)').test(q.value);
  q.value = (q.value.replace(/(^|\s)架[:：]\S+/g, '').trim() + (has ? '' : ' 架:' + k)).trim();
  search();
}

/* ── 開卷 ── */
function open(id, push = true) {
  const n = byId.get(id); if (!n) return;
  if (pathMode && cur && n !== cur) { pathRes = findPath(cur.id, n.id); pathRes.to = n; pathMode = false; tab = '路徑'; say(''); drawIntel(); drawTrail(); return; }
  cur = n; pathRes = null;
  if (push) { hist = hist.slice(0, hpos + 1); if (hist[hist.length - 1] !== id) hist.push(id); if (hist.length > 60) hist = hist.slice(-60); hpos = hist.length - 1; store.set('hist', hist); }
  try { if (decodeURIComponent(location.hash.slice(1)) !== id) history.replaceState(null, '', '#' + encodeURIComponent(id)); } catch (e) { /* 嵌在別人框裡改不了網址就算了 */ }
  document.title = n.title + '・情報台';
  $('#ban-file').textContent = n.no + '　' + n.title;
  drawFile(); if (!tabsFor().includes(tab)) tab = null; drawIntel(); drawTrail();
  sel = view.indexOf(n); reveal();
  $('#file').scrollTop = 0; $$('.dos', $('#file')).forEach(d => { d.scrollTop = 0; });
}
function drawFile() {
  const box = $('#file'), two = pin && pin !== cur;
  box.classList.toggle('two', !!two);
  box.innerHTML = (two ? dossier(pin, '甲') : '') + dossier(cur, two ? '乙' : '');
}
function linkTo(name, label) {
  const id = res(name);
  if (!id) return `<span class="wl dead" title="庫裡還沒有這張卡">${esc(label || name)}</span>`;
  return `<a class="wl k-${kc(byId.get(id).F)}" href="#${encodeURIComponent(id)}" data-id="${esc(id)}">${esc(label || name)}</a>`;
}
function val(v, linkify) {
  if (v == null || v === '') return '';
  if (v === '缺') return '<span class="redact" title="卡上沒有，不補"><span>缺</span></span>';
  if (!linkify) return esc(v);
  return v.split('、').map(x => { const base = x.replace(/（.*?）/g, '').trim(); return res(base) ? linkTo(base, x) : esc(x); }).join('、');
}
function strip(n) {
  const m = modsOf(n); if (!m.hard.size && !m.soft.size) return '';
  return '<div class="mods" title="實心：系統學的鏈或局表掛了它。空心：志上擬的對應模組。">' + MODS.map(x =>
    `<a class="mc${m.hard.has(x) ? ' on' : m.soft.has(x) ? ' soft' : ''}" href="#${encodeURIComponent('系統學・' + x)}" data-id="系統學・${x}">${x}</a>`).join('') + '</div>';
}
function facts(n) {
  const z = zrow(n), rows = [];
  const add = (k, v, cls) => { if (v) rows.push(`<div class="fx${cls ? ' ' + cls : ''}"><dt>${k}</dt><dd>${v}</dd></div>`); };
  if (n.F === '人') {
    const s = T.shou[n.title];
    if (s) add('系統學', `<span class="chip s-${{ 人物誌: 'in', 候朱: 'hou', 掛事: 'shi', 不收: 'no' }[s[0]] || 'no'}">${esc(s[0])}</span>${s[1] ? '<span class="why">' + esc(s[1].replace(/^候朱：/, '')) + '</span>' : ''}`, 'wide');
    if (z) {
      add('代表事件', val(z['代表事件'], true)); add('代表制度', val(z['代表制度'], true));
      add('留下', z['留下'] && z['留下'] !== '無制' ? `<span class="chip l-${{ 留: 'ok', 沒留: 'no', 兩說: 'two', 卡沒寫: 'un' }[z['留下']]}">${esc(z['留下'])}</span>` +
        (z['留下據'] ? z['留下據'].split('｜').filter(Boolean).map(x => `<q>${esc(x)}</q>`).join('') : '') : '', 'wide');
      add('代表模型', val(z['代表模型'], true));
    }
  } else if (z && n.F === '策') { add('代表人物', val(z['代表人物'], true)); add('出處', val(z['書證出處'])); }
  else if (z && n.F === '局') { add('強方', val(z['強方'], true)); add('弱方', val(z['弱方'], true)); add('勝方', val(z['勝方'], true)); add('出處', val(z['書證出處'])); }
  else if (z && n.F === '制') {
    add('朝代', val(z['朝代'])); add('立者', val(z['立者'], true));
    add('留下', `<span class="chip l-${{ 留: 'ok', 沒留: 'no', 兩說: 'two', 卡沒寫: 'un' }[z['留下']] || 'un'}">${esc(z['留下'])}</span>` + (z['留下據'] ? z['留下據'].split('｜').filter(Boolean).map(x => `<q>${esc(x)}</q>`).join('') : ''), 'wide');
  } else if (z && n.F === '書') { add('朝代', val(z['朝代'])); add('作者', val(z['作者'], true)); }
  return rows.length ? `<dl class="facts">${rows.join('')}</dl>` : '';
}
function dossier(n, slot) {
  const o = out.get(n.id).size, i = inn.get(n.id).size, d = new Date(n.mtime * 1000), p = x => String(x).padStart(2, '0');
  return `<article class="dos k-${kc(n.F)}" data-id="${esc(n.id)}">
<header class="dh">
  <div class="dh-top">${slot ? `<span class="slot">${slot}</span>` : ''}<span class="no">${esc(n.no)}</span><span class="jia">${esc(n.F)}</span>` +
    (n.tags || []).filter(t => t !== n.F).map(t => `<button type="button" class="tg" data-tag="${esc(t)}">${esc(t)}</button>`).join('') +
    `<span class="mt">出 ${o}・入 ${i}・${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}</span></div>
  <h1>${esc(n.title)}</h1>` + ((n.aliases || []).length ? `<p class="aka">又名　${esc(n.aliases.join('、'))}</p>` : '') +
    (n.tiehuang ? `<p class="zy"><b>摘由</b><span>${inline(n.tiehuang)}</span></p>` : '') + strip(n) + `
</header>${facts(n)}<div class="md">${md(n)}</div></article>`;
}

/* ── 卡文 ── */
function inline(s) {
  return esc(s).replace(/\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|([^\]]+))?\]\]/g, (m, a, b) => linkTo(a.trim(), b || a))
    .replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/`([^`]+)`/g, '<code>$1</code>');
}
function md(n) {
  const lines = (n.body || '').replace(/^---\n[\s\S]*?\n---\n/, '').split('\n');
  const zh = T.zheng[n.title] || []; let zi = 0;
  const outp = []; let para = [], list = null, quote = null, table = null, sec = 0, secName = '';
  const flushP = () => { if (para.length) { let t = inline(para.join('')); t = t.replace(/^按：/, '<span class="an">按</span>').replace(/^註：/, '<span class="an">註</span>'); outp.push('<p>' + t + '</p>'); para = []; } };
  const flushL = () => { if (list) { outp.push('<' + list.t + '>' + list.i.map(x => '<li>' + inline(x).replace(/^按：/, '<span class="an">按</span>') + '</li>').join('') + '</' + list.t + '>'); list = null; } };
  const flushQ = () => {
    if (!quote) return;
    let st = '';
    if (secName === '書證') { const z = zh[zi++]; if (z) st = stamp(z); }
    outp.push('<blockquote>' + quote.map(inline).join('<br>') + st + '</blockquote>'); quote = null;
  };
  const flushT = () => { if (table) { const [h, ...b] = table; outp.push('<div class="tw"><table><thead><tr>' + h.map(c => '<th>' + inline(c) + '</th>').join('') + '</tr></thead><tbody>' + b.map(r => '<tr>' + r.map(c => '<td>' + inline(c) + '</td>').join('') + '</tr>').join('') + '</tbody></table></div>'); table = null; } };
  const flush = () => { flushP(); flushL(); flushQ(); flushT(); };
  for (const raw of lines) {
    const l = raw.replace(/\s+$/, '');
    if (/^#\s/.test(l)) continue;
    if (/^>\s*貼黃[：:]/.test(l)) continue;
    let m;
    if ((m = l.match(/^##+\s+(.+)$/))) { flush(); sec++; secName = m[1].trim(); outp.push(`${sec > 1 ? '</section>' : ''}<section class="sec"><h3><i>${String(sec).padStart(2, '0')}</i>${esc(secName)}</h3>`); continue; }
    if (!l.trim()) { flush(); continue; }
    if (/^---+$/.test(l)) { flush(); outp.push('<hr>'); continue; }
    if ((m = l.match(/^>\s?(.*)$/))) { flushP(); flushL(); flushT(); (quote = quote || []).push(m[1]); continue; }
    if (/^\|/.test(l)) { flushP(); flushL(); flushQ(); const cells = l.replace(/^\||\|$/g, '').split(/(?<!\\)\|(?![^\[]*\]\])/).map(c => c.trim()); if (cells.every(c => /^:?-{2,}:?$/.test(c))) continue; (table = table || []).push(cells); continue; }
    if ((m = l.match(/^\s*[-*]\s+(.+)$/))) { flushP(); flushQ(); flushT(); if (!list || list.t !== 'ul') { flushL(); list = { t: 'ul', i: [] }; } list.i.push(m[1]); continue; }
    if ((m = l.match(/^\s*\d+[.、]\s*(.+)$/))) { flushP(); flushQ(); flushT(); if (!list || list.t !== 'ol') { flushL(); list = { t: 'ol', i: [] }; } list.i.push(m[1]); continue; }
    if (/^《/.test(l)) { flush(); outp.push('<p class="src">' + inline(l) + '</p>'); continue; }
    if (/^連[：:]/.test(l)) { flush(); continue; }
    flushL(); flushQ(); flushT(); para.push(l);
  }
  flush(); if (sec) outp.push('</section>');
  return outp.join('');
}
function stamp(z) {
  if (z[0] === '對上') return `<span class="st ok" title="這一句在 文/${esc(z[1])} 裡逐字找得到">原書對上・${esc(z[1])}</span>`;
  if (z[0] === '字差') return `<span class="st warn" title="跟 文/${esc(z[1])} 對不上的小句：${esc(z[2])}">字差・${esc(z[1])}</span>`;
  return '<span class="st no" title="文/ 裡沒有這一句，原書還沒入庫或舊卡待校">原書未入庫</span>';
}

/* ── 右欄 ── */
function tabsFor() {
  const t = [];
  if (pathRes) t.push('路徑');
  if (pin && pin !== cur) t.push('共同');
  if (chainRows(cur).length || juRows(cur).length) t.push('鏈');
  t.push('連出', '連入');
  return t;
}
function chainRows(n) { const t = n.title, m = n.F === '系統學' && t.match(/^系統學・(.)$/); return T.lian.filter(r => m ? r['模組'] === m[1] : (r['人物'] === t || (r['制度或事件'] || '').includes(t) || (r['模型'] || '').includes(t) || r['據'] === t)); }
function juRows(n) { const t = n.title, m = n.F === '系統學' && t.match(/^系統學・(.)$/); return T.ju.filter(r => m ? r['模組'] === m[1] : ((r['局'] || '').startsWith(t) || r['據'] === t)); }
function drawIntel() {
  if (!cur) return;
  drawGraph();
  const ts = tabsFor(); if (!tab || !ts.includes(tab)) tab = ts[0];
  const cnt = { 連出: out.get(cur.id).size, 連入: inn.get(cur.id).size };
  $('#tabs').innerHTML = ts.map((t, i) => `<button type="button" role="tab" data-t="${t}" aria-selected="${t === tab}"><kbd>${i + 1}</kbd>${t}${cnt[t] != null ? '<i>' + cnt[t] + '</i>' : ''}</button>`).join('');
  $('#tabbody').innerHTML = { 路徑: tabPath, 共同: tabCommon, 鏈: tabChain, 連出: () => tabList(out.get(cur.id)), 連入: () => tabList(inn.get(cur.id)) }[tab]();
  $('#tabbody').scrollTop = 0;
}
function mini(id, extra) { const n = byId.get(id); return `<a class="mini k-${kc(n.F)}" href="#${encodeURIComponent(id)}" data-id="${esc(id)}"><span class="jia">${esc(n.F)}</span><span class="nm">${esc(n.title)}</span><span class="th">${esc(extra != null ? extra : n.tiehuang || '')}</span></a>`; }
function tabList(set) {
  const g = {}; [...set].map(id => byId.get(id)).filter(Boolean).forEach(n => { (g[n.F] = g[n.F] || []).push(n); });
  const ks = Object.keys(g).sort((a, b) => g[b].length - g[a].length);
  return ks.map(k => `<h4 class="k-${kc(k)}"><b>${esc(k)}</b>${g[k].length}</h4>` + g[k].sort((a, b) => b.degree - a.degree).map(n => mini(n.id)).join('')).join('') || '<p class="none">沒有。</p>';
}
function tabChain() {
  const c = chainRows(cur), j = juRows(cur), cell = v => (v || '').split('、').map(x => { const b = x.replace(/（.*$/, '').trim(); return res(b) ? linkTo(b, x) : esc(x); }).join('、');
  let h = '';
  if (c.length) h += `<h4><b>鏈</b>${c.length}　人物 → 制度 → 模型</h4>` + c.map(r =>
    `<div class="ch"><a class="mc on" href="#${encodeURIComponent('系統學・' + r['模組'])}" data-id="系統學・${r['模組']}">${r['模組']}</a><div class="ch-b"><div class="ch-l">${cell(r['人物'])}<s>→</s>${cell(r['制度或事件'])}<s>→</s>${cell(r['模型'])}</div><p>${esc(r['何以屬本模組'] || '')}</p></div><span class="chip g-${r['級'] === '制' ? 'zhi' : 'shi'}" title="${r['級'] === '制' ? '留下制度，三問答得完' : '一仗、一疏、一策，沒留下制度'}">${esc(r['級'] || '')}</span></div>`).join('');
  if (j.length) h += `<h4><b>局</b>${j.length}　這一仗在哪個模組斷</h4>` + j.map(r =>
    `<div class="ch"><a class="mc on" href="#${encodeURIComponent('系統學・' + r['模組'])}" data-id="系統學・${r['模組']}">${r['模組']}</a><div class="ch-b"><div class="ch-l">${cell(r['局'])}<s>·</s>${esc(r['誰佔優'] || '')}</div><p>${esc(r['斷在哪'] || '')}</p></div></div>`).join('');
  return h;
}
function tabCommon() {
  const a = adj.get(pin.id), b = adj.get(cur.id), both = [...a].filter(x => b.has(x) && byId.get(x).kind !== 'meta');
  const direct = a.has(cur.id);
  return `<p class="sum"><b>${esc(pin.title)}</b> 與 <b>${esc(cur.title)}</b>：${direct ? '兩卷直接相連。' : '兩卷沒有直接相連。'}共同連到 <b>${both.length}</b> 張；甲另有 ${a.size - both.length} 張，乙另有 ${b.size - both.length} 張。</p>` +
    both.map(id => byId.get(id)).sort((x, y) => y.degree - x.degree).map(n => mini(n.id)).join('');
}
function findPath(a, b) {
  const prev = new Map([[a, null]]); let q = [a];
  while (q.length && !prev.has(b)) {
    const nx = [];
    for (const x of q) for (const y of adj.get(x) || []) {
      if (prev.has(y)) continue; const n = byId.get(y); if (!n || (n.kind === 'meta' && y !== b)) continue;
      prev.set(y, x); nx.push(y);
    }
    q = nx;
  }
  if (!prev.has(b)) return { hops: null, from: byId.get(a) };
  const chain = []; for (let x = b; x != null; x = prev.get(x)) chain.unshift(x);
  return { hops: chain.length - 1, chain, from: byId.get(a) };
}
function tabPath() {
  const p = pathRes;
  if (p.hops == null) return `<p class="sum"><b>${esc(p.from.title)}</b> 到 <b>${esc(p.to.title)}</b>：連不到。兩卷之間沒有一條卡連卡的路。</p>`;
  return `<p class="sum"><b>${esc(p.from.title)}</b> 到 <b>${esc(p.to.title)}</b>：隔 <b>${p.hops}</b> 手。總綱、架閣這類目錄卡不算路。</p><ol class="path">` +
    p.chain.map((id, i) => { const nx = p.chain[i + 1]; const dir = nx == null ? '' : out.get(id).has(nx) ? (inn.get(id).has(nx) ? '互連' : '連出') : '被連入'; return `<li>${mini(id)}${dir ? `<span class="hop">${dir}</span>` : ''}</li>`; }).join('') + '</ol>';
}

/* 連線圖：這一卷居中，鄰卷照架分扇區排兩圈。位置是算的，不是彈簧抖出來的，同一卷每次開都長一樣。 */
function drawGraph() {
  const n = cur, O = out.get(n.id), I = inn.get(n.id);
  let nb = [...adj.get(n.id)].map(id => byId.get(id)).filter(x => x && x.kind !== 'meta');
  const total = nb.length;
  nb.sort((a, b) => ((O.has(b.id) && I.has(b.id)) - (O.has(a.id) && I.has(a.id))) || b.degree - a.degree);
  nb = nb.slice(0, 40);
  const order = {}; nb.forEach(x => { order[x.F] = (order[x.F] || 0) + 1; });
  nb.sort((a, b) => (order[b.F] - order[a.F]) || a.F.localeCompare(b.F) || b.degree - a.degree);
  const two = nb.length > 14, R1 = two ? 96 : 128, R2 = 150, pos = new Map();
  nb.forEach((x, i) => { const a = -Math.PI / 2 + (i + .5) * 2 * Math.PI / nb.length, r = two && i % 2 ? R2 : R1; pos.set(x.id, { x: Math.cos(a) * r * 1.25, y: Math.sin(a) * r, a, n: x }); });
  let s = `<g class="rings"><ellipse rx="${R1 * 1.25}" ry="${R1}"/>${two ? `<ellipse rx="${R2 * 1.25}" ry="${R2}"/>` : ''}<path d="M-262 0H262M0 -192V192"/></g>`;
  let cross = '';
  nb.forEach(a => { out.get(a.id).forEach(bid => { const pb = pos.get(bid), pa = pos.get(a.id); if (pb) cross += `<line class="x" x1="${pa.x.toFixed(1)}" y1="${pa.y.toFixed(1)}" x2="${pb.x.toFixed(1)}" y2="${pb.y.toFixed(1)}" data-a="${esc(a.id)}" data-b="${esc(bid)}"/>`; }); });
  s += '<g>' + cross + '</g><g>';
  pos.forEach((p, id) => { const cls = O.has(id) && I.has(id) ? 'mu' : O.has(id) ? 'ou' : 'in'; s += `<line class="e ${cls}" x1="0" y1="0" x2="${p.x.toFixed(1)}" y2="${p.y.toFixed(1)}" data-b="${esc(id)}"/>`; });
  s += '</g><g>';
  pos.forEach((p, id) => {
    const r = (3 + Math.min(5, Math.sqrt(p.n.degree) / 2)).toFixed(1), right = p.x >= 0, t = p.n.title.length > 7 ? p.n.title.slice(0, 6) + '…' : p.n.title;
    s += `<a class="nd k-${kc(p.n.F)}" href="#${encodeURIComponent(id)}" data-id="${esc(id)}"><circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${r}"/><text x="${(p.x + (right ? 9 : -9)).toFixed(1)}" y="${(p.y + 4).toFixed(1)}" text-anchor="${right ? 'start' : 'end'}">${esc(t)}</text></a>`;
  });
  s += `</g><g class="me k-${kc(n.F)}"><circle r="15"/><circle r="5.5" class="dot"/><path d="M-22 0h-8M22 0h8M0 -22v-8M0 22v8"/></g>`;
  $('#graph').innerHTML = s;
  $('#gcap').textContent = `連線　${total} 卷` + (total > nb.length ? `，圖上 ${nb.length}` : '');
  const fs = Object.keys(order).sort((a, b) => order[b] - order[a]);
  $('#glegend').innerHTML = fs.map(k => `<span class="k-${kc(k)}"><i></i>${esc(k)} ${order[k]}</span>`).join('') + '<span class="lg-e"><i class="mu"></i>互連<i class="ou"></i>連出<i class="in"></i>連入</span>';
}
function hot(id) {
  $$('#graph .nd, #graph line').forEach(e => e.classList.remove('hot', 'cold'));
  if (!id) return;
  const keep = new Set([id]);
  $$('#graph line.x').forEach(l => { if (l.dataset.a === id || l.dataset.b === id) { l.classList.add('hot'); keep.add(l.dataset.a); keep.add(l.dataset.b); } });
  $$('#graph line.e').forEach(l => { if (l.dataset.b === id) l.classList.add('hot'); });
  $$('#graph .nd').forEach(a => a.classList.add(keep.has(a.dataset.id) ? 'hot' : 'cold'));
}

/* ── 底欄、提示、偷看 ── */
function drawTrail() {
  const a = hist.slice(Math.max(0, hpos - 5), hpos + 1);
  $('#trail').innerHTML = '<b>調閱</b>' + a.map((id, i) => { const n = byId.get(id); return n ? `<a class="${i === a.length - 1 ? 'now ' : ''}k-${kc(n.F)}" href="#${encodeURIComponent(id)}" data-id="${esc(id)}">${esc(n.title)}</a>` : ''; }).join('<s>›</s>');
  $('#b-back').disabled = hpos <= 0; $('#b-fwd').disabled = hpos >= hist.length - 1;
  $('#b-cmp').setAttribute('aria-pressed', !!pin); $('#b-path').setAttribute('aria-pressed', pathMode);
}
function say(t) { $('#msg').textContent = t; }
let peekT = 0;
function peek(a, ev) {
  clearTimeout(peekT);
  const n = byId.get(a.dataset.id), box = $('#peek'); if (!n || n === cur) { box.hidden = true; return; }
  peekT = setTimeout(() => {
    const z = zrow(n), s = n.F === '人' && T.shou[n.title];
    box.className = 'peek k-' + kc(n.F);
    box.innerHTML = `<div class="pk-t"><span class="no">${esc(n.no)}</span><span class="mt">出 ${out.get(n.id).size}・入 ${inn.get(n.id).size}</span></div><b>${esc(n.title)}</b>` +
      (n.tiehuang ? `<p>${esc(n.tiehuang)}</p>` : '') + (s ? `<p class="pk-s">系統學：${esc(s[0])}${z && z['代表制度'] && z['代表制度'] !== '缺' ? '　制度：' + esc(z['代表制度']) : ''}</p>` : '');
    box.hidden = false;
    const r = a.getBoundingClientRect(), w = box.offsetWidth, h = box.offsetHeight;
    let x = Math.min(window.innerWidth - w - 8, Math.max(8, r.left)), y = r.bottom + 6; if (y + h > window.innerHeight - 30) y = r.top - h - 6;
    box.style.left = x + 'px'; box.style.top = y + 'px';
  }, 220);
}

/* ── 接線 ── */
function go(d) { if (!view.length) return; sel = Math.max(0, Math.min(view.length - 1, (sel < 0 ? (d > 0 ? -1 : 0) : sel) + d)); open(view[sel].id); }
function back(d) { const p = hpos + d; if (p < 0 || p >= hist.length) return; hpos = p; const id = res(hist[p]); if (id) open(id, false); }
function toggleCmp() { pin = pin ? null : cur; say(pin ? `對照：已釘〈${pin.title}〉，再開一卷排在右邊。` : ''); drawFile(); tab = null; drawIntel(); drawTrail(); drawRows(); }
function togglePath() { pathMode = !pathMode; pathRes = null; say(pathMode ? `路徑：從〈${cur.title}〉出發，開哪一卷就算到哪一卷。` : ''); drawTrail(); if (!pathMode) drawIntel(); }
function wire() {
  const q = $('#q'); let st = 0;
  q.addEventListener('input', () => { clearTimeout(st); st = setTimeout(() => { st = 0; search(); sel = -1; }, 60); });
  q.addEventListener('keydown', e => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); if (!view.length) return; sel = Math.max(0, Math.min(view.length - 1, sel + (e.key === 'ArrowDown' ? 1 : -1))); $$('#rows .row').forEach(r => r.classList.toggle('kb', +r.dataset.i === sel)); reveal(); $$('#rows .row').forEach(r => r.classList.toggle('kb', +r.dataset.i === sel)); }
    else if (e.key === 'Enter') { e.preventDefault(); if (st) { clearTimeout(st); st = 0; search(); sel = -1; } const n = view[sel >= 0 ? sel : 0]; if (n) { open(n.id); q.blur(); } }
    else if (e.key === 'Escape') { q.blur(); }
  });
  $('#rows').addEventListener('scroll', drawRows, { passive: true });
  window.addEventListener('resize', drawRows);
  document.addEventListener('click', e => {
    const a = e.target.closest('[data-id]');
    if (a && !e.ctrlKey && !e.metaKey) { e.preventDefault(); $('#peek').hidden = true; const id = res(a.dataset.id); if (id) open(id); else say('庫裡還沒有「' + a.dataset.id + '」這張卡。'); return; }
    const f = e.target.closest('[data-f]'); if (f) { setFacet(f.dataset.f); return; }
    const tg = e.target.closest('[data-tag]'); if (tg) { q.value = '朝:' + tg.dataset.tag; search(); return; }
    const sb = e.target.closest('[data-s]'); if (sb) { sort = sb.dataset.s; $$('#sorts button').forEach(b => b.setAttribute('aria-pressed', b === sb)); search(); return; }
    const tb = e.target.closest('[data-t]'); if (tb) { tab = tb.dataset.t; drawIntel(); return; }
    if (e.target.closest('#help') && !e.target.closest('.help-in')) $('#help').hidden = true;
  });
  document.addEventListener('mouseover', e => { const a = e.target.closest('a[data-id]'); if (!a) return; if (a.closest('#graph')) hot(a.dataset.id); if (!a.closest('.rows')) peek(a, e); });
  document.addEventListener('mouseout', e => { const a = e.target.closest('a[data-id]'); if (!a) return; clearTimeout(peekT); $('#peek').hidden = true; if (a.closest('#graph')) hot(null); });
  $('#home').onclick = () => { q.value = ''; search(); open(res('00_入口') || res('架閣') || N[0].id); };
  $('#b-back').onclick = () => back(-1); $('#b-fwd').onclick = () => back(1);
  $('#b-cmp').onclick = toggleCmp; $('#b-path').onclick = togglePath;
  $('#b-ban').onclick = ban; $('#b-help').onclick = () => { $('#help').hidden = !$('#help').hidden; };
  window.addEventListener('hashchange', () => { const id = res(decodeURIComponent(location.hash.slice(1))); if (id && (!cur || id !== cur.id)) open(id); });
  document.addEventListener('keydown', e => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); q.focus(); q.select(); return; }
    if (e.target === q || e.ctrlKey || e.metaKey || e.altKey) return;
    const k = e.key;
    if (k === '/') { e.preventDefault(); q.focus(); q.select(); }
    else if (k === 'j' || k === 'ArrowDown') { e.preventDefault(); go(1); }
    else if (k === 'k' || k === 'ArrowUp') { e.preventDefault(); go(-1); }
    else if (k === '[') back(-1); else if (k === ']') back(1);
    else if (k === 'd') toggleCmp(); else if (k === 'p') togglePath(); else if (k === 't') ban();
    else if (k === '?') $('#help').hidden = !$('#help').hidden;
    else if (/^[1-4]$/.test(k)) { const ts = tabsFor(); if (ts[+k - 1]) { tab = ts[+k - 1]; drawIntel(); } }
    else if (k === 'Escape') { $('#help').hidden = true; if (pathMode || pathRes) { pathMode = false; pathRes = null; say(''); drawIntel(); drawTrail(); } else if (pin) toggleCmp(); }
  });
  $$('.grip').forEach(g => g.addEventListener('pointerdown', e => {
    const k = g.dataset.g, x0 = e.clientX, root = document.documentElement, w0 = parseFloat(getComputedStyle(root).getPropertyValue('--' + k)) || (k === 'w1' ? 330 : 420);
    g.setPointerCapture(e.pointerId); g.classList.add('drag');
    const mv = ev => { const w = Math.max(220, Math.min(640, w0 + (k === 'w1' ? 1 : -1) * (ev.clientX - x0))); root.style.setProperty('--' + k, w + 'px'); };
    const up = () => { g.removeEventListener('pointermove', mv); g.classList.remove('drag'); store.set(k, parseFloat(root.style.getPropertyValue('--' + k))); drawRows(); };
    g.addEventListener('pointermove', mv); g.addEventListener('pointerup', up, { once: true });
  }));
}
const BAN = { xu: '宣德班', ye: '夜班', ri: '日班' };
function ban() { const r = document.documentElement, o = ['xu', 'ye', 'ri'], v = o[(o.indexOf(r.dataset.ban) + 1) % 3]; r.dataset.ban = v; store.set('ban', v); say(BAN[v]); }
})();
