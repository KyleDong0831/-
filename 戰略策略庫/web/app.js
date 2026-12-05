// 架閣：左欄不再是寫死的門樹。整架書從 架閣.md 抽——
// ## 開函、### 開套、- [[卡|名]] 上冊、- @樞紐卡 冊目吃該卡連出。
// 「近收」函留空，仍從 00_入口 的 ## 近收 抽；「簽」函是標籤雲，自動生成。
// 架閣.md 不在，按資料夾自立一架。改完 md 存檔 F5，不用再碰這支程式。

const KIND_ORDER = ["書", "文", "言", "諸子", "人", "策", "局", "器", "制", "醫", "工", "meta"];

const state = {
  notes: [],
  byId: new Map(),
  alias: new Map(),
  query: "",
  tags: new Set(),
  selected: null,
  trail: [],
  openHans: new Set(),
  pins: new Set(loadJson("pins", [])),
  pos: new Map(loadJson("read.pos", [])),
  listIdx: -1,
};

function loadJson(k, d) {
  try {
    return JSON.parse(localStorage.getItem(k)) ?? d;
  } catch {
    return d;
  }
}

function debounce(fn, ms) {
  let t = 0;
  return (...args) => {
    clearTimeout(t);
    t = setTimeout(() => fn(...args), ms);
  };
}

function store(k, v) {
  try {
    localStorage.setItem(k, v);
  } catch {
    /* 隱私模式之類的就算了 */
  }
}

let SHELVES = [];

function linkItems(text) {
  const out = [];
  const re = /\[\[([^\]|#]+)(?:\|([^\]]+))?\]\]/g;
  let m;
  while ((m = re.exec(text))) {
    out.push({ id: m[1].trim(), label: m[2] ? m[2].trim() : undefined });
  }
  return out;
}

// 正文索引懶建：開機只建名籤（_t/_h），_b 兩千多篇全文的 lower 挪到閒置分批，
// 或在第一次搜尋時按篇即算。不然先點完庫才准讀第一頁。
function bkey(n) {
  if (n._b === undefined) n._b = n.body.toLowerCase();
  return n._b;
}
function warmBodies() {
  let i = 0;
  const step = () => {
    const t0 = performance.now();
    while (i < state.notes.length && performance.now() - t0 < 12) bkey(state.notes[i++]);
    if (i < state.notes.length) setTimeout(step, 60);
  };
  setTimeout(step, 400);
}

const mdMemo = new Map();
function md(src) {
  let out = mdMemo.get(src);
  if (out === undefined) {
    out = mdRender(src);
    mdMemo.set(src, out);
  }
  return out;
}

function mdRender(src) {
  const fences = [];
  let s = src.replace(/^---[\s\S]*?---\s*/, "");
  s = s.replace(/```mermaid\s*\n([\s\S]*?)```/g, (_, code) => {
    const i = fences.length;
    fences.push(code.trim());
    return `\n\n%%MERMAID${i}%%\n\n`;
  });
  s = s.replace(/&/g, "&amp;").replace(/</g, "&lt;");
  s = s.replace(/^# .+$/m, "");
  s = s.replace(/^>\s*貼黃：.+$/m, "");
  s = s.replace(/^## (.+)$/gm, "<h2>$1</h2>");
  s = s.replace(
    /^((?:[^《\n]*《[^》]+》)+[^\n]*)\n((?:>[^\n]*(?:\n|$))+)(?:註：([^\n]+)\n?)?/gm,
    (_, cite, qs, zhu) => {
      const text = qs
        .split("\n")
        .map((l) => l.replace(/^>\s*/, "").trim())
        .filter(Boolean)
        .join("<br>");
      const note = zhu ? `<p class="zhu">註：${zhu}</p>` : "";
      return `<figure class="zheng"><figcaption>${cite}</figcaption><blockquote>${text}</blockquote>${note}</figure>\n`;
    }
  );
  s = s.replace(/^>\s*(.+)$/gm, "<blockquote>$1</blockquote>");
  s = s.replace(/^註：(.+)$/gm, "<p class='zhu'>註：$1</p>");
  s = s.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  s = s.replace(/`([^`]+)`/g, "<code>$1</code>");
  s = s.replace(/\[([^\]]+)\]\((\/[^)]+)\)/g, '<a class="wiki out" href="$2">$1</a>');
  s = s.replace(/\[\[([^\]|#]+)(?:\|([^\]]+))?\]\]/g, (_, id, lab) => {
    const n = resolve(id);
    const real = n ? n.id : id;
    const miss = n ? "" : " miss";
    return `<a class="wiki${miss}" data-id="${real}">${lab || id}</a>`;
  });
  s = s.replace(/^連：(.+)$/gm, "<p><strong>連</strong> · $1</p>");
  s = s.replace(/^(反：.+)$/gm, "<p>$1</p>");
  s = s.replace(/^(忌：.+)$/gm, "<p>$1</p>");
  s = s.replace(/^(按：.+)$/gm, "<p class='an'>$1</p>");
  s = s
    .split(/\n{2,}/)
    .map((p) => {
      p = p.trim();
      if (!p) return "";
      if (p.startsWith("%%MERMAID")) return p;
      if (p.startsWith("<")) return p;
      if (p.startsWith("- ")) {
        const items = p
          .split("\n")
          .map((l) => l.replace(/^- /, ""))
          .map((l) => `<li>${l}</li>`)
          .join("");
        return `<ul>${items}</ul>`;
      }
      return `<p>${p.replace(/\n/g, "<br>")}</p>`;
    })
    .join("");
  fences.forEach((code, i) => {
    const escCode = code.replace(/&/g, "&amp;").replace(/</g, "&lt;");
    s = s.replace(`%%MERMAID${i}%%`, `<pre class="mermaid">${escCode}</pre>`);
  });
  return s;
}

let mermaidBooting = null;
async function drawMermaid() {
  const nodes = document.querySelectorAll("#body .mermaid");
  if (!nodes.length) return;
  if (!window.mermaid) {
    // 三 MB 的圖稿引擎不陪開機——第一張有圖的牘才叫它起床
    if (!mermaidBooting) mermaidBooting = bootMermaid();
    await mermaidBooting;
    if (!window.mermaid) return;
  }
  try {
    await window.mermaid.run({ nodes });
  } catch (err) {
    console.warn(err);
  }
}

function loadScript(src, ms = 2500) {
  return new Promise((res, rej) => {
    const s = document.createElement("script");
    const t = setTimeout(() => {
      s.remove();
      rej(new Error("timeout"));
    }, ms);
    s.src = src;
    s.onload = () => {
      clearTimeout(t);
      res();
    };
    s.onerror = () => {
      clearTimeout(t);
      rej(new Error("fail"));
    };
    document.head.appendChild(s);
  });
}

async function bootMermaid() {
  const urls = [
    "/mermaid.min.js",
    "https://cdn.jsdelivr.net/npm/mermaid@10.9.3/dist/mermaid.min.js",
    "https://unpkg.com/mermaid@10.9.3/dist/mermaid.min.js",
  ];
  for (const u of urls) {
    try {
      await loadScript(u, u.startsWith("/") ? 3000 : 2500);
      if (window.mermaid) break;
    } catch {
      /* try next */
    }
  }
  if (!window.mermaid) return;
  window.mermaid.initialize({
    startOnLoad: false,
    securityLevel: "strict",
    theme: "base",
    themeVariables: {
      background: "#f7f1dc",
      primaryColor: "#efe2c4",
      primaryTextColor: "#1a120c",
      primaryBorderColor: "#8b1510",
      lineColor: "#1e3a5f",
      secondaryColor: "#e8d5a3",
      tertiaryColor: "#f4e9d0",
      fontFamily: "Noto Serif TC, PMingLiU, serif",
    },
  });
}

const NAME_PAIRS = [
  ["里", "裏"],
  ["為", "爲"],
  ["跖", "蹠"],
  ["丑", "醜"],
  ["啟", "啓"],
  ["游", "遊"],
  ["准", "準"],
  ["范", "範"],
];

function nameKeys(s) {
  const out = new Set([s]);
  for (const [a, b] of NAME_PAIRS) {
    for (const x of [...out]) {
      if (x.includes(a)) out.add(x.split(a).join(b));
      if (x.includes(b)) out.add(x.split(b).join(a));
    }
  }
  return out;
}

function resolve(raw) {
  if (!raw) return null;
  for (const k of nameKeys(raw)) {
    const id = state.alias.get(k) || k;
    if (state.byId.has(id)) return state.byId.get(id);
  }
  return null;
}

function parseShelfFile() {
  const n = state.byId.get("架閣");
  if (!n) return null;
  const shelves = [];
  let han = null,
    tao = null;
  for (const raw of n.body.split("\n")) {
    const line = raw.trim();
    let m;
    if ((m = line.match(/^###\s+(.+)$/))) {
      if (han) {
        tao = { tao: m[1].trim(), kids: [] };
        han.kids.push(tao);
      }
    } else if ((m = line.match(/^##\s+(.+)$/))) {
      han = { label: m[1].trim(), kids: [] };
      shelves.push(han);
      tao = null;
    } else if (han && (m = line.match(/^[-*]\s+(.+)$/))) {
      const at = m[1].match(/^@(.+)$/);
      const items = at ? [{ auto: at[1].trim() }] : linkItems(m[1]);
      (tao || han).kids.push(...items);
    }
  }
  return shelves;
}

function recentIds() {
  const entry = state.byId.get("00_入口");
  if (!entry) return [];
  const m = entry.body.match(/## 近收\s*([\s\S]*?)(?:\n## |$)/);
  if (!m) return [];
  const seen = new Set();
  return linkItems(m[1])
    .map((x) => x.id)
    .filter((id) => {
      if (seen.has(id) || !resolve(id)) return false;
      seen.add(id);
      return true;
    });
}

function fallbackShelves() {
  const shelves = [
    { label: "入口", kids: [{ id: "00_入口", label: "入口" }] },
    { label: "近收", kids: [] },
  ];
  for (const k of KIND_ORDER) {
    if (k === "meta") continue;
    const kids = state.notes
      .filter((n) => n.kind === k)
      .slice(0, 18)
      .map((n) => ({ id: n.id }));
    if (kids.length) shelves.push({ label: k, kids });
  }
  return shelves;
}

function expandHan(han) {
  const groups = [{ tao: null, items: [] }];
  const flat = [];
  const seen = new Set();
  const push = (it, g) => {
    const xs = it.auto
      ? (resolve(it.auto)?.links || []).map((id) => ({ id }))
      : [it];
    for (const x of xs) {
      const n = resolve(x.id);
      if (!n || seen.has(n.id)) continue;
      seen.add(n.id);
      const item = { id: n.id, label: x.label };
      g.items.push(item);
      flat.push(item);
    }
  };
  const self = resolve(han.label);
  if (self) {
    seen.add(self.id);
    const item = { id: self.id };
    groups[0].items.push(item);
    flat.push(item);
  }
  for (const k of han.kids) {
    if (k.kids) {
      const g = { tao: k.tao, items: [] };
      for (const it of k.kids) push(it, g);
      if (g.items.length) groups.push(g);
    } else {
      push(k, groups[0]);
    }
  }
  return { groups: groups.filter((g) => g.items.length), flat };
}

function buildShelves() {
  const parsed = parseShelfFile();
  const shelves = parsed && parsed.length ? parsed : fallbackShelves();
  for (const han of shelves) {
    han.dyn = han.label === "近收";
    if (han.dyn) {
      han.flat = recentIds().map((id) => ({ id }));
      han.groups = [{ tao: null, items: han.flat }];
    } else {
      const ex = expandHan(han);
      han.groups = ex.groups;
      han.flat = ex.flat;
    }
    han.count = han.flat.length;
  }
  shelves.push({ label: "簽", dyn: true, tags: true, kids: [], groups: [], flat: [], count: 0 });
  SHELVES = shelves.filter((h) => h.dyn || h.flat.length);
}

function hanOpen(han) {
  if (han.tags) return state.openHans.has(han.label);
  if (state.openHans.has(han.label)) return true;
  if (han.dyn) return false;
  return han.flat.some((it) => it.id === state.selected);
}

function isLeaf(han) {
  return !han.tags && han.flat.length === 1;
}

function locate(id) {
  for (const han of SHELVES) {
    if (han.dyn || han.tags) continue;
    const idx = han.flat.findIndex((it) => it.id === id);
    if (idx < 0) continue;
    let tao = null;
    for (const g of han.groups) {
      if (g.items.some((it) => it.id === id)) {
        tao = g.tao;
        break;
      }
    }
    return { han, idx, tao };
  }
  return null;
}

function locateLoose(id) {
  for (const han of SHELVES) {
    if (han.dyn || han.tags) continue;
    for (const it of han.flat) {
      const n = state.byId.get(it.id);
      if (n && (n.links.includes(id) || n.backlinks.includes(id))) {
        return { han, via: it.id };
      }
    }
  }
  return null;
}

function itemName(it) {
  return it.label || state.byId.get(it.id)?.title || it.id;
}

function renderShelf() {
  const el = document.getElementById("shelf");
  if (!el) return;
  el.innerHTML = SHELVES.map((han) => {
    const home = !han.dyn && !han.tags && han.flat.some((it) => it.id === state.selected);
    const open = hanOpen(han);
    const cls = ["spine", isLeaf(han) ? "leaf" : "", home ? "home" : "", open ? "open" : "", han.dyn || han.tags ? "dyn" : ""]
      .filter(Boolean)
      .join(" ");
    const data = isLeaf(han)
      ? `data-id="${esc(han.flat[0].id)}"`
      : `data-han="${esc(han.label)}"`;
    const cnt = isLeaf(han) || han.tags ? "" : `<span class="n">${han.count}</span>`;
    return `<button type="button" class="${cls}" ${data}><span class="q">${esc(han.label)}</span>${cnt}</button>`;
  }).join("");
}

function renderHans() {
  const el = document.getElementById("hans");
  if (!el) return;
  el.innerHTML = SHELVES.filter((h) => hanOpen(h) && !isLeaf(h))
    .map((han) => {
      if (han.tags) {
        return `<div class="han" data-han-panel="簽"><div class="han-h"><span class="nm">簽</span><span class="ct">標籤雲</span></div><div id="tags" class="tags in-han"></div></div>`;
      }
      const body = han.groups
        .map((g) => {
          const head = g.tao ? `<div class="tao-h">${esc(g.tao)}</div>` : "";
          const slips = g.items
            .map((it) => {
              const n = state.byId.get(it.id);
              if (!n) return "";
              const on = it.id === state.selected ? "on" : "";
              return `<button type="button" class="slip ${on}" style="--k:${kindColor(n.kind)}" data-id="${esc(n.id)}" title="${esc(n.tiehuang || n.title)}">${esc(itemName(it))}</button>`;
            })
            .join("");
          return `${head}<div class="slips">${slips}</div>`;
        })
        .join("");
      return `<div class="han" data-han-panel="${esc(han.label)}"><div class="han-h"><span class="nm">${esc(han.label)}</span><span class="ct">${han.count} 冊</span><button type="button" class="juan-open" data-juan="${esc(han.label)}" title="整函攤成一卷">展</button></div>${body}</div>`;
    })
    .join("");
  renderTags();
}

function renderShimu() {
  const el = document.getElementById("shimu");
  if (!el) return;
  const n = state.byId.get(state.selected);
  if (!n) {
    el.innerHTML = "";
    return;
  }
  if (n.id === "00_入口") {
    el.innerHTML = `<div class="loc">總綱・這一架的根</div>`;
    return;
  }
  const loc = locate(n.id);
  if (!loc) {
    const loose = locateLoose(n.id);
    if (loose) {
      const via = state.byId.get(loose.via);
      el.innerHTML = `<div class="loc">未上架・${esc(n.kind)}｜附 <button type="button" class="where" data-han="${esc(loose.han.label)}">${esc(loose.han.label)}・${esc(via ? via.title : loose.via)}</button> 之下</div>`;
    } else {
      el.innerHTML = `<div class="loc">未上架・${esc(n.kind)}｜寫進 架閣.md 就有位</div>`;
    }
    return;
  }
  const { han, idx, tao } = loc;
  const pv = han.flat[idx - 1];
  const nx = han.flat[idx + 1];
  const btn = (it, cls, arrow) =>
    it
      ? `<button type="button" class="${cls}" data-id="${esc(it.id)}">${cls === "prev" ? "‹ " : ""}${esc(itemName(it))}${cls === "next" ? " ›" : ""}</button>`
      : `<span class="sib-none"></span>`;
  el.innerHTML = `<div class="loc">此冊在 <button type="button" class="where" data-han="${esc(han.label)}">${esc(han.label)}${tao ? "・" + esc(tao) : ""}</button> <span class="pos">${idx + 1}/${han.flat.length}</span></div>
  <div class="sib">${btn(pv, "prev")}${btn(nx, "next")}</div>`;
}

function renderPins() {
  const el = document.getElementById("pins");
  if (!el) return;
  const items = [...state.pins].map((id) => state.byId.get(id)).filter(Boolean);
  el.innerHTML = items.length
    ? `<span class="pins-lab">案頭</span>` +
        items
          .map(
            (n) =>
              `<button type="button" class="${n.id === state.selected ? "on" : ""}" data-id="${esc(n.id)}" title="${esc(n.tiehuang || n.title)}">${esc(n.title)}</button>`
          )
          .join("")
    : "";
}

function savePins() {
  store("pins", JSON.stringify([...state.pins]));
}

function togglePin() {
  if (!state.selected) return;
  if (state.pins.has(state.selected)) {
    state.pins.delete(state.selected);
    toast("拔釘");
  } else {
    state.pins.add(state.selected);
    toast("釘上案頭");
  }
  savePins();
  renderPins();
}

function renderRail() {
  renderShelf();
  renderHans();
  renderShimu();
  renderPins();
}

function queryTerms() {
  return state.query.trim().toLowerCase().split(/\s+/).filter(Boolean);
}

function visibleNotes() {
  let pool = state.notes;
  if (state.tags.size)
    pool = pool.filter((n) => n.tags.some((t) => state.tags.has(t)));
  const terms = queryTerms();
  if (!terms.length) return pool;
  const scored = [];
  for (const n of pool) {
    let s = 0;
    let ok = true;
    for (const t of terms) {
      if (n._t.includes(t)) s += 100;
      else if (n._h.includes(t)) s += 40;
      else if (bkey(n).includes(t)) s += 10;
      else {
        ok = false;
        break;
      }
    }
    if (ok) scored.push([s + Math.min(n.degree || 0, 24) * 0.5, n]);
  }
  scored.sort((a, b) => b[0] - a[0] || a[1].title.localeCompare(b[1].title, "zh"));
  return scored.map((x) => x[1]);
}

function markLine(raw, terms) {
  if (!terms.length) return esc(raw);
  const re = new RegExp(
    "(" + terms.map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|") + ")",
    "gi"
  );
  return raw
    .split(re)
    .map((seg, i) => (i % 2 ? `<mark>${esc(seg)}</mark>` : esc(seg)))
    .join("");
}

// 結果列小字：名中照舊露貼黃；黃中露貼黃；只中正文就抓那一行出來
function snipHtml(n, terms) {
  let line = n.tiehuang || "";
  let field = "";
  const bodyOnly = terms.some(
    (t) => !n._t.includes(t) && !n._h.includes(t) && bkey(n).includes(t)
  );
  if (bodyOnly || !line) {
    for (const t of terms) {
      const bi = bkey(n).indexOf(t);
      if (bi >= 0) {
        const s = n.body.lastIndexOf("\n", bi) + 1;
        let e = n.body.indexOf("\n", bi);
        if (e < 0) e = n.body.length;
        line = n.body
          .slice(s, e)
          .replace(/\[\[([^\]|]+)\|([^\]]+)\]\]/g, "$2")
          .replace(/\[\[|\]\]/g, "")
          .replace(/^#+\s*/, "")
          .replace(/^>\s*/, "")
          .trim();
        field = "文·";
        break;
      }
    }
  }
  if (!line) line = n.kind;
  if (line.length > 56) line = line.slice(0, 56) + "…";
  return field + markLine(line, terms);
}

function renderTags() {
  const el = document.getElementById("tags");
  if (!el) return;
  const freq = new Map();
  for (const n of state.notes) for (const t of n.tags) freq.set(t, (freq.get(t) || 0) + 1);
  const ranked = [...freq.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], "zh"));
  el.innerHTML = ranked
    .slice(0, 30)
    .map(
      ([t, c]) =>
        `<button class="tag ${state.tags.has(t) ? "on" : ""}" data-tag="${t}">${t} ${c}</button>`
    )
    .join("");
}

// 近收序一次算好：每翻一張牘都把全庫按 mtime 重排是白燒的。
let RECENT = null;
function recentNotes(limit = 15) {
  if (!RECENT) {
    RECENT = [...state.notes]
      .filter((n) => n.kind !== "meta")
      .sort((a, b) => (b.mtime || 0) - (a.mtime || 0) || a.title.localeCompare(b.title, "zh"));
  }
  return RECENT.slice(0, limit);
}

function renderList() {
  const searching = !!(state.query.trim() || state.tags.size);
  const vis = searching ? visibleNotes() : recentNotes();
  const terms = queryTerms();
  const mode = document.getElementById("list-mode");
  if (mode) mode.textContent = searching ? "搜到" : "近收";
  document.getElementById("count").textContent = vis.length;
  const shown = searching ? vis.slice(0, 40) : vis;
  document.getElementById("list").innerHTML = shown.length
    ? shown
        .map((n, i) => {
          const on = n.id === state.selected ? "on" : "";
          const cur = i === state.listIdx ? " cur" : "";
          return `<a href="#${encodeURIComponent(n.id)}" class="${on}${cur}" data-id="${n.id}">${esc(n.title)}<small>${snipHtml(n, terms)}</small></a>`;
        })
        .join("")
    : `<div class="empty">搜貼黃或人名。不搜時這裡只列新灌的。</div>`;
}

function renderTrail() {
  const el = document.getElementById("trail");
  if (!state.trail.length) {
    el.innerHTML = "";
    return;
  }
  el.innerHTML = state.trail
    .map((id, i) => {
      const n = state.byId.get(id);
      if (!n) return "";
      const last = i === state.trail.length - 1;
      const sep = i ? `<span class="sep">›</span>` : "";
      if (last) return `${sep}<span class="now">${n.title}</span>`;
      return `${sep}<button type="button" data-id="${id}">${n.title}</button>`;
    })
    .join("");
}

function esc(s) {
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/"/g, "&quot;");
}

function graphScore(center, x) {
  const boost = { 人: 8, 書: 7, 諸子: 7, 策: 6, 言: 5, 局: 5, 制: 4, 器: 4, 醫: 3, 工: 3, 文: 1, meta: 0 };
  let s = boost[x.kind] || 2;
  if (x.kind !== center.kind) s += 6;
  s += Math.min((x.backlinks || []).length, 8) * 0.25;
  return s;
}

function graphNeighbors(n, max = 14) {
  const seen = new Set([n.id]);
  const bag = [];
  const push = (id, rel) => {
    const x = state.byId.get(id);
    if (!x || seen.has(x.id)) return;
    seen.add(x.id);
    bag.push({ note: x, rel });
  };
  for (const id of n.links || []) push(id, "out");
  for (const id of n.backlinks || []) push(id, "in");
  bag.sort((a, b) => graphScore(n, b.note) - graphScore(n, a.note) || a.note.title.localeCompare(b.note.title, "zh"));
  return bag.slice(0, max);
}

function kindColor(kind) {
  const el = document.documentElement;
  const v = getComputedStyle(el).getPropertyValue(`--${kind}`).trim();
  return v || "#6a5a48";
}

function renderGraph() {
  const svgBox = document.getElementById("graph-svg");
  const list = document.getElementById("graph-list");
  const meta = document.getElementById("graph-meta");
  const n = state.byId.get(state.selected);
  if (!svgBox || !list || !meta) return;
  if (!n) {
    svgBox.innerHTML = "";
    list.innerHTML = "";
    meta.textContent = "";
    return;
  }
  const neigh = graphNeighbors(n, 14);
  meta.textContent = `只畫這張的鄰 · ${neigh.length} 點 · 出 ${n.links.length} · 回 ${n.backlinks.length}`;
  const W = 270;
  const H = neigh.length > 10 ? 310 : 270;
  const cx = W / 2;
  const cy = H / 2 - 6;
  const R = neigh.length > 10 ? 108 : neigh.length > 6 ? 100 : 88;
  let edges = "";
  let nodes = "";
  neigh.forEach((item, i) => {
    const a = -Math.PI / 2 + (i * 2 * Math.PI) / Math.max(neigh.length, 1);
    const x = cx + R * Math.cos(a);
    const y = cy + R * Math.sin(a);
    const cls = item.rel === "in" ? "g-edge in" : "g-edge";
    edges += `<line class="${cls}" x1="${cx.toFixed(1)}" y1="${cy.toFixed(1)}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}" />`;
    const label = item.note.title.length > 6 ? `${item.note.title.slice(0, 6)}` : item.note.title;
    const ty = y >= cy ? 22 : -16;
    nodes += `<g class="g-node" data-id="${esc(item.note.id)}">
      <circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="10" fill="${kindColor(item.note.kind)}" />
      <text x="${x.toFixed(1)}" y="${(y + ty).toFixed(1)}">${esc(label)}</text>
    </g>`;
  });
  const self = n.title.length > 5 ? n.title.slice(0, 5) : n.title;
  svgBox.innerHTML = `<svg class="local-graph" viewBox="0 0 ${W} ${H}" role="img">
    ${edges}
    <g class="g-node center" data-id="${esc(n.id)}">
      <circle cx="${cx}" cy="${cy}" r="16" fill="${kindColor(n.kind)}" />
      <text x="${cx}" y="${cy + 32}">${esc(self)}</text>
    </g>
    ${nodes}
  </svg>`;
  list.innerHTML = neigh
    .map((item) => {
      const on = item.note.id === state.selected ? "on" : "";
      const rel = item.rel === "in" ? "回" : "出";
      return `<button type="button" class="${on}" data-id="${esc(item.note.id)}"><span class="k">${item.note.kind}</span>${esc(item.note.title)}<span class="rel">${rel}</span></button>`;
    })
    .join("");
}

function card(n, withQuote) {
  const q = withQuote && n.tiehuang ? `<div class="q">${esc(n.tiehuang)}</div>` : "";
  return `<div class="cardw"><div class="card" role="button" tabindex="0" data-id="${esc(n.id)}">
    <div class="k">${esc(n.kind)}</div>
    <span class="t">${esc(n.title)}</span>
    ${q}
  </div><button class="xu" type="button" data-xu="${esc(n.id)}" title="就地攤開，不用走">展</button></div>`;
}

function renderNote(back) {
  const n = state.byId.get(state.selected);
  if (!n) return;
  document.title = `${n.title} · 戰略策略庫`;
  const reader = document.querySelector(".reader");
  reader.classList.remove("swap");
  void reader.offsetWidth;
  reader.classList.add("swap");
  document.getElementById("title").textContent = n.title;
  document.getElementById("tiehuang").textContent = n.tiehuang || "（這張沒寫貼黃）";
  document.getElementById("crumb").textContent = `${n.kind}  ·  ${n.path}  ·  連 ${n.links.length}  ·  回 ${n.backlinks.length}`;
  const bodyEl = document.getElementById("body");
  bodyEl.innerHTML = md(n.body);
  if (n.id === "難經式盤" && typeof window.buildPan === "function") {
    const mount = document.createElement("div");
    mount.className = "pan-mount";
    bodyEl.insertBefore(mount, bodyEl.firstChild);
    window.buildPan(mount);
  }
  if (n.id === "武經式盤" && typeof window.buildWuPan === "function") {
    const mount = document.createElement("div");
    mount.className = "pan-mount";
    bodyEl.insertBefore(mount, bodyEl.firstChild);
    window.buildWuPan(mount);
  }
  if (n.id === "壬遁式盤" && typeof window.buildShuPan === "function") {
    const mount = document.createElement("div");
    mount.className = "pan-mount";
    bodyEl.insertBefore(mount, bodyEl.firstChild);
    window.buildShuPan(mount);
  }
  drawMermaid();
  renderGraph();

  const outs = sortedOuts(n);
  const backs = n.backlinks.map((id) => state.byId.get(id)).filter(Boolean);
  document.getElementById("nexts").innerHTML = outs.length
    ? chainHtml(outs, true)
    : `<div class="empty">這張沒有往下的路。按「抽一張」，或抽左邊的函。</div>`;
  document.getElementById("backs").innerHTML = backs.length
    ? chainHtml(backs, false)
    : `<div class="empty">還沒有人指向這裡。</div>`;
  renderTrail();
  renderRail();
  renderList();
  const census = document.getElementById("census");
  if (census) census.textContent = `${state.notes.length} 張`;
  const sc = document.querySelector(".scroll");
  sc.scrollTop = back && state.pos.has(n.id) ? state.pos.get(n.id) : 0;
  renderJiedu(n);
  followRail();
  prewarm(n);
}

function zhengText(n) {
  const i = n.body.indexOf("## 書證");
  if (i < 0) return "";
  const chunk = n.body.slice(i).replace(/^連：.+$/m, "").trim();
  return chunk
    .replace(/^## 書證\s*/, "")
    .replace(/^>\s?/gm, "")
    .replace(/\n{2,}/g, "\n")
    .trim();
}

function toast(msg) {
  const el = document.getElementById("toast");
  if (!el) return;
  el.hidden = false;
  el.textContent = msg;
  clearTimeout(toast._t);
  toast._t = setTimeout(() => {
    el.hidden = true;
  }, 1400);
}

async function copyText(text, ok) {
  if (!text) {
    toast("這張沒有");
    return;
  }
  try {
    await navigator.clipboard.writeText(text);
    toast(ok);
  } catch {
    toast("抄不了，瀏覽器擋了剪貼簿");
  }
}

function copyTie() {
  const n = state.byId.get(state.selected);
  if (!n) return;
  copyText(n.tiehuang, "貼黃已抄");
}

function copyZheng() {
  const n = state.byId.get(state.selected);
  if (!n) return;
  copyText(zhengText(n), "書證已抄");
}

function copyCheng() {
  const n = state.byId.get(state.selected);
  if (!n) return;
  const z = zhengText(n);
  const text = `【貼黃】${n.title}\n${n.tiehuang || "（無）"}\n\n【書證】\n${z || "（無）"}\n`;
  copyText(text, "呈件已抄");
}

function kindRank(k) {
  const i = KIND_ORDER.indexOf(k);
  return i < 0 ? 99 : i;
}

function sortedOuts(n) {
  return n.links
    .map((id) => state.byId.get(id))
    .filter(Boolean)
    .sort((a, b) => kindRank(a.kind) - kindRank(b.kind) || a.title.localeCompare(b.title, "zh"));
}

// 卡鏈：先露六張，剩下的折進「其餘 N 張」
function chainHtml(notes, withQuote, cap = 6) {
  const shown = notes.slice(0, cap).map((x) => card(x, withQuote)).join("");
  const rest = notes.slice(cap);
  if (!rest.length) return shown;
  return (
    shown +
    `<details class="chain-more"><summary>其餘 ${rest.length} 張 ▸</summary>${rest
      .map((x) => card(x, withQuote))
      .join("")}</details>`
  );
}

function pickNext() {
  const n = state.byId.get(state.selected);
  if (!n) return null;
  const seen = new Set(state.trail);
  const ranked = sortedOuts(n);
  const fresh = ranked.filter((x) => !seen.has(x.id));
  if (fresh.length) return fresh[0];
  if (ranked[0]) return ranked[0];
  if (n.backlinks[0]) return state.byId.get(n.backlinks[0]);
  return null;
}

function openNote(id, pushTrail = true) {
  const n = resolve(id);
  if (!n) return;
  if (window.Juan) Juan.close(false);
  const sc = document.querySelector(".scroll");
  if (state.selected && sc) {
    state.pos.set(state.selected, sc.scrollTop);
    savePosMap();
  }
  const cut = pushTrail ? state.trail.indexOf(n.id) : -1;
  state.selected = n.id;
  if (pushTrail) {
    if (cut >= 0) state.trail = state.trail.slice(0, cut + 1);
    else {
      state.trail.push(n.id);
      if (state.trail.length > 16) state.trail.shift();
    }
  }
  location.hash = encodeURIComponent(n.id);
  store("read.last", n.id);
  renderNote(cut >= 0);
}

function savePosMap() {
  while (state.pos.size > 120) state.pos.delete(state.pos.keys().next().value);
  store("read.pos", JSON.stringify([...state.pos]));
}

// ── 接牘：紙尾不是死巷，是渡口 ──
function jieduWhy(cur, next) {
  const loc = locate(cur.id);
  if (loc) {
    const ni = loc.han.flat.findIndex((it) => it.id === next.id);
    if (ni === loc.idx + 1) return `同函「${loc.han.label}」順冊`;
    if (ni >= 0) return `同函「${loc.han.label}」`;
  }
  if ((cur.links || []).includes(next.id)) return "本文連出";
  if ((cur.backlinks || []).includes(next.id)) return "回指而來";
  return "順手抽的";
}

function renderJiedu(n) {
  const el = document.getElementById("jiedu");
  if (!el) return;
  el.classList.remove("primed");
  const next = pickNext();
  if (!next) {
    el.innerHTML = `<div class="jd-h"><span class="jd-lab">案盡</span><span class="jd-why">這條線走到頭了</span><button type="button" class="jd-rand" data-rand>抽一張換手</button></div>`;
    el.hidden = false;
    return;
  }
  const alt = sortedOuts(n).filter((x) => x.id !== next.id).slice(0, 3);
  el.innerHTML =
    `<div class="jd-h"><span class="jd-lab">接牘</span><span class="jd-why">${esc(jieduWhy(n, next))}</span>` +
    `<span class="jd-key">j · 滾過界 · 點卡，都接</span></div>` +
    card(next, true) +
    (alt.length
      ? `<div class="jd-alt">或往 ${alt.map((x) => `<button type="button" data-id="${esc(x.id)}">${esc(x.title)}</button>`).join("<i>·</i>")}</div>`
      : "");
  el.hidden = false;
}

// 架與列跟著這牘走：當冊籤、列上當條捲進視野，位置感不斷線
function followRail() {
  requestAnimationFrame(() => {
    const slip = document.querySelector("#hans .slip.on");
    if (slip) slip.scrollIntoView({ block: "nearest" });
    const li = document.querySelector("#list a.on");
    if (li) li.scrollIntoView({ block: "nearest" });
  });
}

// 預讀：下一牘、同函鄰、堆上幾張先渲進 memo——j 下去是零等待
function prewarm(n) {
  const cand = new Set();
  const nx = pickNext();
  if (nx) cand.add(nx.id);
  for (const x of sortedOuts(n).slice(0, 5)) cand.add(x.id);
  const loc = locate(n.id);
  if (loc) {
    for (const it of [loc.han.flat[loc.idx - 1], loc.han.flat[loc.idx + 1], loc.han.flat[loc.idx + 2]]) {
      if (it) cand.add(it.id);
    }
  }
  for (const id of (n.backlinks || []).slice(0, 3)) cand.add(id);
  const ids = [...cand];
  let i = 0;
  const step = () => {
    if (state.selected !== n.id) return;
    const t0 = performance.now();
    while (i < ids.length && performance.now() - t0 < 8) {
      const m = state.byId.get(ids[i++]);
      if (m) md(m.body);
    }
    if (i < ids.length) setTimeout(step, 50);
  };
  setTimeout(step, 40);
}

// 「,」「.」抽函：左架不動手，鍵盤一扇一扇推
function cycleHan(dir) {
  const hs = SHELVES.filter((h) => !isLeaf(h));
  if (!hs.length) return;
  let idx = -1;
  for (let i = hs.length - 1; i >= 0; i--) {
    if (state.openHans.has(hs[i].label)) {
      idx = i;
      break;
    }
  }
  if (idx < 0) {
    const loc = state.selected && locate(state.selected);
    if (loc) idx = hs.indexOf(loc.han);
    else idx = dir > 0 ? -1 : 0;
  }
  const h = hs[(idx + dir + hs.length) % hs.length];
  if (!h) return;
  state.openHans.add(h.label);
  renderRail();
  requestAnimationFrame(() => {
    const panel =
      document.querySelector(`[data-han-panel="${CSS.escape(h.label)}"]`) ||
      document.querySelector(`[data-han="${CSS.escape(h.label)}"]`);
    if (panel) panel.scrollIntoView({ block: "nearest" });
  });
}

async function load() {
  const data = await (await fetch("/api/vault")).json();
  state.notes = data.notes;
  const census = document.getElementById("census");
  if (census) census.textContent = `${data.notes.length} 張`;
  for (const n of state.notes) {
    n._t = [n.title, n.id, ...(n.aliases || []), ...(n.tags || [])]
      .join(" ")
      .toLowerCase();
    n._h = (n.tiehuang || "").toLowerCase();
  }
  state.byId = new Map(data.notes.map((n) => [n.id, n]));
  state.alias = new Map();
  for (const n of data.notes) {
    for (const k of [n.id, n.title, ...(n.aliases || [])]) {
      if (k && !state.alias.has(k)) state.alias.set(k, n.id);
      for (const v of nameKeys(k)) if (!state.alias.has(v)) state.alias.set(v, n.id);
    }
  }
  buildShelves();
  renderRail();
  renderList();
  const fromHash = decodeURIComponent((location.hash || "").replace(/^#/, ""));
  if (fromHash.startsWith("卷/")) {
    openNote("00_入口", true);
    if (window.Juan) Juan.fromHash(fromHash);
  } else if (fromHash && state.byId.has(fromHash)) {
    openNote(fromHash, true);
    const p = state.pos.get(fromHash);
    if (p) document.querySelector(".scroll").scrollTop = p;
  } else {
    // 坐衙續讀：沒點名進門，接上次讀到的那一牘、那一行
    const last = loadJson("read.last", "");
    const resume = last && state.byId.has(last) ? last : "00_入口";
    openNote(resume, true);
    const p = state.pos.get(resume);
    if (p && resume !== "00_入口") {
      document.querySelector(".scroll").scrollTop = p;
      toast(`接著上次讀到「${state.byId.get(resume).title}」`);
    }
  }
  drawMermaid();
  warmBodies();
}

const qEl = document.getElementById("q");
qEl.addEventListener(
  "input",
  debounce(() => {
    state.query = qEl.value;
    state.listIdx = -1;
    renderList();
  }, 120)
);
qEl.addEventListener("keydown", (e) => {
  const links = document.querySelectorAll("#list a");
  if (e.key === "ArrowDown" || e.key === "ArrowUp") {
    e.preventDefault();
    if (!links.length) return;
    state.listIdx =
      e.key === "ArrowDown"
        ? Math.min(state.listIdx + 1, links.length - 1)
        : Math.max(state.listIdx - 1, 0);
    links.forEach((a, i) => a.classList.toggle("cur", i === state.listIdx));
    links[state.listIdx].scrollIntoView({ block: "nearest" });
  } else if (e.key === "Enter") {
    e.preventDefault();
    const pick = links[state.listIdx >= 0 ? state.listIdx : 0];
    if (pick) openNote(pick.dataset.id);
  } else if (e.key === "Escape") {
    e.preventDefault();
    e.stopPropagation();
    qEl.value = "";
    state.query = "";
    state.listIdx = -1;
    renderList();
    qEl.blur();
  }
});

document.getElementById("btn-home").addEventListener("click", () => openNote("00_入口"));
document.getElementById("btn-prev").addEventListener("click", () => {
  if (state.trail.length < 2) return;
  openNote(state.trail[state.trail.length - 2]);
});
document.getElementById("btn-next").addEventListener("click", () => {
  const n = pickNext();
  if (n) openNote(n.id);
});
document.getElementById("btn-rand").addEventListener("click", () => {
  const vis = visibleNotes().filter((n) => n.kind !== "meta");
  if (!vis.length) return;
  openNote(vis[Math.floor(Math.random() * vis.length)].id);
});
document.getElementById("btn-copy-tie").addEventListener("click", copyTie);
document.getElementById("btn-copy-zheng").addEventListener("click", copyZheng);
document.getElementById("btn-copy-cheng").addEventListener("click", copyCheng);
document.getElementById("btn-pin").addEventListener("click", togglePin);
function setGraph(on) {
  document.body.classList.toggle("graph-on", on);
  document.getElementById("btn-graph").classList.toggle("on", on);
  store("graphOn", on ? "1" : "0");
}
document.getElementById("btn-graph").addEventListener("click", () => {
  setGraph(!document.body.classList.contains("graph-on"));
});
if (localStorage.getItem("graphOn") === "1") {
  document.body.classList.add("graph-on");
  document.getElementById("btn-graph").classList.add("on");
}
const ddCopy = document.getElementById("dd-copy");
ddCopy.addEventListener("click", (e) => {
  if (e.target.closest("button")) ddCopy.open = false;
});
document.addEventListener("click", (e) => {
  if (ddCopy.open && !ddCopy.contains(e.target)) ddCopy.open = false;
});
document.getElementById("btn-help").addEventListener("click", () => document.getElementById("help").showModal());
document.getElementById("btn-help-close").addEventListener("click", () => document.getElementById("help").close());
document.getElementById("list-juan").addEventListener("click", () => {
  if (!window.Juan) return;
  const searching = !!(state.query.trim() || state.tags.size);
  const vis = searching ? visibleNotes() : recentNotes(60);
  const label = searching ? `搜「${state.query.trim() || state.tags.size + " 簽"}」` : "近收";
  Juan.open(label, [{ items: vis.map((n) => ({ id: n.id })) }], { hash: false });
});

if (window.Juan) {
  Juan.source = (label) => {
    const han = SHELVES.find((h) => h.label === label && !h.tags);
    if (!han) return null;
    return han.groups.map((g) => ({ tao: g.tao, items: g.items.map((it) => ({ id: it.id, label: it.label })) }));
  };
  Juan.decorate = (art, n) => {
    const bd = art.querySelector(".jn-bd");
    if (!bd) return;
    if (n.id === "難經式盤" && typeof window.buildPan === "function") {
      const mount = document.createElement("div");
      mount.className = "pan-mount";
      bd.insertBefore(mount, bd.firstChild);
      window.buildPan(mount);
    }
    if (n.id === "武經式盤" && typeof window.buildWuPan === "function") {
      const mount = document.createElement("div");
      mount.className = "pan-mount";
      bd.insertBefore(mount, bd.firstChild);
      window.buildWuPan(mount);
    }
    if (n.id === "壬遁式盤" && typeof window.buildShuPan === "function") {
      const mount = document.createElement("div");
      mount.className = "pan-mount";
      bd.insertBefore(mount, bd.firstChild);
      window.buildShuPan(mount);
    }
  };
}

document.body.addEventListener("click", (e) => {
  if (window.Juan && Juan.click(e)) return;
  const tog = e.target.closest("[data-han]");
  if (tog) {
    const g = tog.dataset.han;
    if (state.openHans.has(g)) state.openHans.delete(g);
    else state.openHans.add(g);
    renderRail();
    if (state.openHans.has(g)) {
      const panel = document.querySelector(`[data-han-panel="${CSS.escape(g)}"]`);
      if (panel) panel.scrollIntoView({ block: "nearest" });
    }
    return;
  }
  const tag = e.target.closest("[data-tag]");
  if (tag) {
    const t = tag.dataset.tag;
    if (state.tags.has(t)) state.tags.delete(t);
    else state.tags.add(t);
    renderTags();
    renderList();
    return;
  }
  if (e.target.closest("[data-rand]")) {
    document.getElementById("btn-rand").click();
    return;
  }
  const a = e.target.closest("[data-id]");
  if (a && a.dataset.id) {
    e.preventDefault();
    openNote(a.dataset.id);
  }
});

window.addEventListener("hashchange", () => {
  const id = decodeURIComponent(location.hash.replace(/^#/, ""));
  if (id.startsWith("卷/")) {
    const label = id.slice(2);
    if (window.Juan && !Juan.is(label) && Juan.source(label)) Juan.open(label, Juan.source(label));
    return;
  }
  if (id && id !== state.selected && state.byId.has(id)) openNote(id);
});

window.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    const help = document.getElementById("help");
    if (help.open) help.close();
    document.getElementById("q").blur();
    return;
  }
  const ae = document.activeElement;
  if (/^(INPUT|TEXTAREA|SELECT)$/.test(ae.tagName) || ae.isContentEditable) return;
  const scEl = document.querySelector(".scroll");
  if (e.key === " " || e.key === "PageDown" || e.key === "PageUp") {
    e.preventDefault();
    const up = e.key === "PageUp" || e.shiftKey;
    scEl.scrollBy({ top: (up ? -1 : 1) * scEl.clientHeight * 0.88, behavior: "smooth" });
    return;
  }
  if (e.key === "Home" || e.key === "End") {
    e.preventDefault();
    scEl.scrollTo({ top: e.key === "End" ? scEl.scrollHeight : 0, behavior: "smooth" });
    return;
  }
  if (e.key === "Enter") {
    const c = e.target.closest && e.target.closest(".card[data-id]");
    if (c) { openNote(c.dataset.id); return; }
  }
  if (e.key === "/") {
    e.preventDefault();
    document.getElementById("q").focus();
  }
  if (e.key === "ArrowRight" || e.key === "j") {
    const n = pickNext();
    if (n) openNote(n.id);
  }
  if (e.key === "ArrowLeft" || e.key === "k") {
    if (state.trail.length >= 2) openNote(state.trail[state.trail.length - 2]);
  }
  if (e.key === "[" || e.key === "]" || e.key === "h" || e.key === "l") {
    const loc = locate(state.selected);
    if (loc) {
      const back = e.key === "[" || e.key === "h";
      const it = loc.han.flat[loc.idx + (back ? -1 : 1)];
      if (it) openNote(it.id);
    }
  }
  if (e.key === "," || e.key === ".") cycleHan(e.key === "," ? -1 : 1);
  if (e.key === "c" && !e.shiftKey) copyTie();
  if (e.key === "e") copyZheng();
  if (e.key === "C" || (e.key === "c" && e.shiftKey)) {
    e.preventDefault();
    copyCheng();
  }
  if (e.key === "?") {
    e.preventDefault();
    document.getElementById("help").showModal();
  }
  if (e.key === "b") togglePin();
  if (e.key === "g") setGraph(!document.body.classList.contains("graph-on"));
  if (e.key === "v" && window.Juan) {
    if (Juan.active()) Juan.close(true);
    else {
      const loc = locate(state.selected);
      if (loc) Juan.open(loc.han.label, loc.han.groups);
    }
  }
});

// 滾過紙尾＝翻牒：到底再撥一把就接下一牘；向上或停手就散勁
let overY = 0;
let overT = 0;
const scrollEl = document.querySelector(".scroll");
scrollEl.addEventListener(
  "wheel",
  (e) => {
    const jd = document.getElementById("jiedu");
    if (e.deltaY <= 0 || document.body.classList.contains("juan-on")) {
      overY = 0;
      if (jd) jd.classList.remove("primed");
      return;
    }
    if (scrollEl.scrollTop + scrollEl.clientHeight < scrollEl.scrollHeight - 6) {
      overY = 0;
      if (jd) jd.classList.remove("primed");
      return;
    }
    overY += e.deltaY;
    clearTimeout(overT);
    overT = setTimeout(() => {
      overY = 0;
      if (jd) jd.classList.remove("primed");
    }, 550);
    if (jd && !jd.hidden) jd.classList.add("primed");
    if (overY > 150) {
      overY = 0;
      const n = pickNext();
      if (n) {
        toast(`接「${n.title}」`);
        openNote(n.id);
      }
    }
  },
  { passive: true }
);
scrollEl.addEventListener(
  "scroll",
  debounce(() => {
    if (state.selected && !document.body.classList.contains("juan-on")) {
      state.pos.set(state.selected, scrollEl.scrollTop);
      savePosMap();
    }
  }, 500),
  { passive: true }
);
window.addEventListener("beforeunload", () => {
  if (state.selected) {
    state.pos.set(state.selected, scrollEl.scrollTop);
    store("read.last", state.selected);
    savePosMap();
  }
});

load().catch((err) => {
  document.getElementById("body").textContent = "庫沒開起來。雙擊 打開策略庫.bat。" + err;
});
