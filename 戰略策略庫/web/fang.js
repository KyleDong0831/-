// 直房手：批（夾注硃批）、呈袋（收牘傾袋）、廨印（哪省在值）、更籌（坐衙計牘）。
// 不動 app.js：全域函式外包一層掛件。三庫共用——批與袋按網址埠自動分省。

const Fang = (() => {
  const K_PI = "pi:";      // pi:<noteId> → [{b, f, t}]
  const K_DAI = "dai";     // dai → [{id, title, tie, ts}]
  const VAULT = (document.title.split("·")[0] || "庫").trim();

  const geng = { n: 0, seen: new Set() };

  /* ── 存取 ── */
  const load = (k, d) => {
    try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; }
  };
  const save = (k, v) => { try { localStorage.setItem(k, v); } catch {} };

  const piOf = (id) => load(K_PI + id, []);
  const piSave = (id, arr) => {
    if (arr.length) save(K_PI + id, JSON.stringify(arr));
    else localStorage.removeItem(K_PI + id);
    piIndex();
    lipCounts();
  };
  const daiArr = () => load(K_DAI, []);
  const daiSave = (a) => { save(K_DAI, JSON.stringify(a)); lipCounts(); };

  let PI_IDS = new Set();
  function piIndex() {
    PI_IDS = new Set();
    try {
      for (let i = 0; i < localStorage.length; i++) {
        const k = localStorage.key(i);
        if (k && k.startsWith(K_PI) && piOf(k.slice(K_PI.length)).length)
          PI_IDS.add(k.slice(K_PI.length));
      }
    } catch {}
  }

  /* ── 段標：renderNote 換牘後，給 #body 每段編號 ── */
  const blocks = () => {
    const b = document.getElementById("body");
    return b ? [...b.children].filter((el) => !el.classList.contains("pi") && !el.classList.contains("pi-ed") && !el.classList.contains("pi-loose-box") && !el.classList.contains("qian")) : [];
  };
  const finger = (el) => (el.textContent || "").replace(/\s+/g, "").slice(0, 12);

  function tagBlocks() {
    const b = document.getElementById("body");
    if (!b || (b.firstElementChild && b.firstElementChild.hasAttribute("data-b"))) return;
    blocks().forEach((el, i) => {
      el.dataset.b = i;
      if (!el.querySelector(":scope > .pi-add")) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "pi-add";
        btn.textContent = "批";
        btn.title = "這段下硃批";
        btn.dataset.for = i;
        el.appendChild(btn);
      }
    });
  }

  /* 批落段：先認段號，段號對不上按指紋找，找不到丟散批 */
  /* renderPiInto：editable=主案可改；副牘唯讀展示 */
  function renderPiInto(b, noteId, editable) {
    if (!b || !noteId) return;
    b.querySelectorAll(".pi, .pi-ed, .pi-loose-box, .pi-has").forEach((x) => x.remove());
    const arr = piOf(noteId);
    if (!arr.length) return;
    const bs = [...b.children].filter((el) =>
      !el.classList.contains("pi") && !el.classList.contains("pi-ed") &&
      !el.classList.contains("pi-loose-box") && !el.classList.contains("qian"));
    const loose = [];
    arr.forEach((pi) => {
      let host = bs[pi.b];
      if (!host || !finger(host).startsWith(pi.f.slice(0, 8))) {
        host = bs.find((el) => finger(el).startsWith(pi.f.slice(0, 8)));
      }
      if (!host) { loose.push(pi); return; }
      if (editable) {
        const dot = document.createElement("span");
        dot.className = "pi-has";
        host.appendChild(dot);
      }
      host.insertAdjacentElement("afterend", piNode(pi, editable));
    });
    if (loose.length) {
      const box = document.createElement("div");
      box.className = "pi-loose-box pi";
      box.innerHTML = `<b>散批（段已改，字還在）</b>` +
        loose.map((p) => `<div class="pi-loose">${esc(p.t)}${editable ? `<button class="pi-x" data-f="${esc(p.f)}" type="button">去</button>` : ""}</div>`).join("");
      b.appendChild(box);
    }
  }
  function renderPi() {
    renderPiInto(document.getElementById("body"), state.selected, true);
  }

  function piNode(pi, editable) {
    const el = document.createElement("div");
    el.className = "pi" + (editable ? "" : " ro");
    el.dataset.f = pi.f;
    el.dataset.b = pi.b;
    el.innerHTML = esc(pi.t) + (editable
      ? `<button class="pi-x" data-rm="${pi.b}" data-f="${esc(pi.f)}" type="button" title="抹掉">去</button>` : "");
    if (editable) el.title = "點了改批";
    return el;
  }

  function openEditor(host, pi) {
    const b = document.getElementById("body");
    b.querySelectorAll(".pi-ed").forEach((x) => x.remove());
    const ed = document.createElement("div");
    ed.className = "pi-ed";
    ed.innerHTML = `<textarea placeholder="硃批寫這裡。批是你的，不進庫。"></textarea>
      <div class="pi-ed-acts">
        <button type="button" class="save">落批</button>
        <button type="button" class="cancel">收筆</button>
      </div>`;
    const ta = ed.querySelector("textarea");
    if (pi) ta.value = pi.t;
    host.insertAdjacentElement("afterend", ed);
    ta.focus();
    ed.querySelector(".save").addEventListener("click", () => {
      const t = ta.value.trim();
      const arr = piOf(state.selected).filter((x) => !(pi && x.f === pi.f));
      if (t) arr.push({ b: +host.dataset.b, f: finger(host), t });
      piSave(state.selected, arr);
      ed.remove();
      renderPi();
      sweep();
      toast(t ? "批落了" : "批收了");
    });
    ed.querySelector(".cancel").addEventListener("click", () => ed.remove());
  }

  function removePi(b, f) {
    const arr = piOf(state.selected).filter((x) => !(x.b === +b && x.f === f) && x.f !== f);
    piSave(state.selected, arr);
    renderPi();
    sweep();
    toast("批抹了");
  }

  /* ── 呈袋 ── */
  function daiHas(id) { return daiArr().some((x) => x.id === id); }

  function collect() {
    if (!state.selected) return;
    const n = state.byId.get(state.selected);
    if (!n) return;
    let a = daiArr();
    if (daiHas(n.id)) {
      a = a.filter((x) => x.id !== n.id);
      daiSave(a);
      toast("從袋裡取出");
    } else {
      a.push({ id: n.id, title: n.title, tie: n.tiehuang || "", ts: Date.now() });
      daiSave(a);
      toast("收進呈袋");
    }
    sweep();
    renderDai();
  }

  function pour() {
    const a = daiArr();
    if (!a.length) { toast("袋是空的"); return; }
    const out = [`【呈袋 · ${VAULT}】${a.length} 牘`, ""];
    a.forEach((x, i) => {
      const n = state.byId.get(x.id);
      out.push(`${"一二三四五六七八九十"[i] || i + 1}、${x.title}`);
      out.push(`　貼黃：${x.tie || "（無）"}`);
      const z = n && typeof zhengText === "function" ? zhengText(n) : "";
      if (z) out.push(`　書證：${z.length > 260 ? z.slice(0, 260) + "…" : z}`);
      const ps = piOf(x.id);
      ps.forEach((p) => out.push(`　批：${p.t}`));
      out.push("");
    });
    copyText(out.join("\n"), "呈袋傾了，去貼呈件");
  }

  let daiPane = null;
  function renderDai() {
    if (!daiPane) return;
    const a = daiArr();
    daiPane.querySelector(".dai-n").textContent = `${a.length} 牘`;
    const list = daiPane.querySelector(".dai-list");
    list.innerHTML = a.length
      ? a.map((x) => {
          const ps = piOf(x.id);
          return `<div class="dai-it" data-id="${esc(x.id)}">
            <div class="t" data-go-dai="${esc(x.id)}">${esc(x.title)}</div>
            <div class="q">${esc(x.tie || "（無貼黃）")}</div>
            ${ps.length ? `<div class="dai-pi">${ps.map((p) => esc(p.t)).join("<br>")}</div>` : ""}
            <div class="dai-acts"><button type="button" data-out="${esc(x.id)}">出袋</button></div>
          </div>`;
        }).join("")
      : `<div class="dai-empty">袋是空的。案上這牘值得帶走就按 r。</div>`;
    lipCounts();
  }

  function toggleDai(on) {
    if (!daiPane) {
      daiPane = document.createElement("aside");
      daiPane.id = "dai-pane";
      daiPane.innerHTML = `
        <div class="dai-h"><b>呈袋</b><span class="dai-n"></span><button class="dai-x" type="button">收袋</button></div>
        <div class="dai-list"></div>
        <div class="dai-f">
          <button type="button" class="pour">傾袋（抄成呈件）</button>
          <button type="button" class="clear">清袋</button>
        </div>`;
      document.body.appendChild(daiPane);
      daiPane.querySelector(".dai-x").addEventListener("click", () => toggleDai(false));
      daiPane.querySelector(".pour").addEventListener("click", pour);
      const clr = daiPane.querySelector(".clear");
      clr.addEventListener("click", () => {
        if (clr.dataset.arm) {
          daiSave([]); renderDai(); sweep();
          clr.textContent = "清袋"; delete clr.dataset.arm;
          toast("袋清了");
        } else {
          clr.dataset.arm = "1"; clr.textContent = "再按清袋";
          setTimeout(() => { clr.textContent = "清袋"; delete clr.dataset.arm; }, 2400);
        }
      });
      daiPane.addEventListener("click", (e) => {
        const go = e.target.closest("[data-go-dai]");
        if (go) { openNote(go.dataset.goDai); return; }
        const out = e.target.closest("[data-out]");
        if (out) {
          daiSave(daiArr().filter((x) => x.id !== out.dataset.out));
          renderDai(); sweep(); toast("出袋");
        }
      });
    }
    const want = on === undefined ? !daiPane.classList.contains("on") : on;
    daiPane.classList.toggle("on", want);
    const bd = document.getElementById("btn-dai");
    if (bd) bd.classList.toggle("on", want);
    const ld = document.getElementById("lip-dai");
    if (ld) ld.classList.toggle("on", want);
    if (want) renderDai();
  }

  /* ── 印與點：批過的帶朱點、在袋裡的帶袋記 ── */
  function sweep() {
    document.querySelectorAll(
      "#list [data-id], #hans [data-id], #shelf [data-id], #nexts [data-id], #backs [data-id], #pins [data-id], #graph-list [data-id]"
    ).forEach((el) => {
      const id = el.dataset.id;
      const wantPi = PI_IDS.has(id);
      const wantDai = daiHas(id);
      let dp = el.querySelector(":scope > .mk-pi");
      let dd = el.querySelector(":scope > .mk-dai");
      if (wantPi && !dp) {
        dp = document.createElement("i");
        dp.className = "mk-pi";
        dp.title = "有硃批";
        el.appendChild(dp);
      } else if (!wantPi && dp) dp.remove();
      if (wantDai && !dd) {
        dd = document.createElement("i");
        dd.className = "mk-dai";
        dd.textContent = "袋";
        dd.title = "在呈袋裡";
        el.appendChild(dd);
      } else if (!wantDai && dd) dd.remove();
      // 翻過的淡掉，別再抽出來
      el.classList.toggle("was", geng.seen.has(id) || state.trail.includes(id));
      // 待往堆卡帶「對」記：攤去右邊當副牘
      if (el.closest("#nexts") && !el.querySelector(":scope > .mk-dui")) {
        const b2 = document.createElement("i");
        b2.className = "mk-dui";
        b2.dataset.dui = id;
        b2.textContent = "對";
        b2.title = "攤到右邊對讀";
        el.appendChild(b2);
      }
    });
  }

  function lipCounts() {
    const lp = document.getElementById("lip-pi");
    if (lp) {
      lp.textContent = `批·${PI_IDS.size}`;
      lp.classList.toggle("has", PI_IDS.size > 0);
    }
    const ld = document.getElementById("lip-dai");
    if (ld) ld.textContent = `袋·${daiArr().length}`;
  }

  /* ── 廨印：哪省在值亮哪顆 ── */
  function pingXie() {
    document.querySelectorAll(".xie-s").forEach((a) => {
      const port = a.dataset.port;
      if (port === location.port) { a.classList.add("lit", "here"); return; }
      const ctl = new AbortController();
      const t = setTimeout(() => ctl.abort(), 1400);
      fetch(`http://127.0.0.1:${port}/favicon.ico`, { mode: "no-cors", cache: "no-store", signal: ctl.signal })
        .then(() => a.classList.add("lit"))
        .catch(() => {})
        .finally(() => clearTimeout(t));
      a.addEventListener("click", (e) => {
        if (!a.classList.contains("lit")) {
          e.preventDefault();
          toast(`${a.textContent}落鎖——那隻 bat 沒開`);
        }
      });
    });
  }

  /* ── 夾注：連結在原地展開，經→注→疏一路串 ── */
  // 式盤卡展開也照樣把盤掛進去；各房只認得自己那面盤
  const PAN_BUILDERS = {
    難經式盤: "buildPan", 武經式盤: "buildWuPan", 壬遁式盤: "buildShuPan",
    味盤: "buildWeiPan", 分合環: "buildHuan",
  };
  const MAX_DEPTH = 2; // 經注疏三層封頂，再深跳走
  const qDepthOf = (el) => {
    const host = el.closest(".qian");
    return host ? (+host.dataset.depth || 1) : 0;
  };

  function expandLink(aEl) {
    const id = aEl.dataset.id;
    const n = state.byId.get(id);
    if (!n) { toast("查無此冊"); return; }
    if (qDepthOf(aEl) >= MAX_DEPTH) { openNote(id); return; }
    const bodyEl = document.getElementById("body");
    const exist = bodyEl.querySelector(`.qian[data-qid="${CSS.escape(id)}"]`);
    if (exist) {
      exist.scrollIntoView({ block: "nearest", behavior: "smooth" });
      exist.classList.remove("qian-flash");
      void exist.offsetWidth;
      exist.classList.add("qian-flash");
      return;
    }
    const host = aEl.closest("[data-b]") || aEl.parentElement;
    // 同段已展的夾頁、已落的批往後讓——保持「段→批→注」次序
    let anchor = host;
    while (anchor.nextElementSibling &&
           (anchor.nextElementSibling.classList.contains("qian") ||
            anchor.nextElementSibling.classList.contains("pi") ||
            anchor.nextElementSibling.classList.contains("pi-ed"))) {
      anchor = anchor.nextElementSibling;
    }
    const q = document.createElement("div");
    q.className = "qian";
    q.dataset.qid = id;
    q.dataset.depth = qDepthOf(aEl) + 1;
    q.innerHTML = `
      <div class="qian-h">
        <button class="qian-t" type="button" data-id="${esc(id)}" title="去這冊">${esc(n.title)}</button>
        <span class="qian-k">${esc(n.kind || "")}</span>
        <span class="qian-tie">${esc(n.tiehuang || "")}</span>
        <button class="qian-dui" type="button" data-dui="${esc(id)}" title="攤到右邊對讀">對</button>
        <button class="qian-x" type="button" title="收回去">收</button>
      </div>
      <div class="qian-md md">${md(n.body)}</div>`;
    q.querySelector(".qian-x").addEventListener("click", (ev) => {
      ev.stopPropagation();
      q.remove();
    });
    anchor.insertAdjacentElement("afterend", q);
    const mk = PAN_BUILDERS[id];
    if (mk && typeof window[mk] === "function") {
      const mount = document.createElement("div");
      mount.className = "pan-mount";
      q.querySelector(".qian-md").prepend(mount);
      try { window[mk](mount); } catch {}
    }
    if (q.querySelector(".mermaid") && typeof bootMermaid === "function") {
      bootMermaid().then(() => drawMermaid()).catch(() => {});
    }
    q.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }

  /* 一鍵展串：整篇的連結全部攤成夾注 */
  function expandAll() {
    const bodyEl = document.getElementById("body");
    if (!bodyEl) return;
    const seen = new Set();
    let n = 0;
    bodyEl.querySelectorAll("a.wiki[data-id]:not(.out)").forEach((a) => {
      const id = a.dataset.id;
      if (n >= 24 || seen.has(id) || !state.byId.has(id)) return;
      if (bodyEl.querySelector(`.qian[data-qid="${CSS.escape(id)}"]`)) return;
      seen.add(id); n++;
      expandLink(a);
    });
    toast(n ? `攤開 ${n} 冊夾注` : "沒得展");
  }

  /* ── 圖稿看診：畫圖排隊＋炸彈善後 ── */
  // mermaid 的 run/render 共時呼叫會撞內部暫存，一撞就吐炸彈圖。
  // 全庫畫圖走一道閘門，一次一個。
  let dmQ = Promise.resolve();
  function hookMermaid() {
    const dm = window.drawMermaid;
    if (typeof dm === "function" && !dm.__fang) {
      const wrapped = (...a) => { dmQ = dmQ.then(() => dm(...a)).catch(() => {}); return dmQ; };
      wrapped.__fang = true;
      window.drawMermaid = wrapped;
    }
  }
  // 炸彈善後：炸了的 pre 撈回源稿，重畫一次；還炸才降格成源碼框
  async function mendMermaid() {
    if (!window.mermaid) return;
    // 分層取源：主案的 pre 歸主案；夾注裡的 pre 歸它自己那冊；副牘歸副牘
    const zones = [];
    const bodyEl = document.getElementById("body");
    if (bodyEl) {
      zones.push({ pres: [...bodyEl.children].filter((el) => el.matches?.("pre.mermaid")), noteId: state.selected });
      bodyEl.querySelectorAll(".qian").forEach((q) => {
        const pres = [...q.querySelectorAll("pre.mermaid")].filter((p) => p.closest(".qian") === q);
        zones.push({ pres, noteId: q.dataset.qid });
      });
    }
    if (sideEl && !sideEl.hidden) {
      zones.push({ pres: [...sideEl.querySelectorAll(".du-body pre.mermaid")], noteId: sideId });
    }
    for (const z of zones) {
      const n = state.byId.get(z.noteId);
      const srcs = [...(n?.body || "").matchAll(/```mermaid\s*\n([\s\S]*?)```/g)].map((m) => m[1]);
      for (let i = 0; i < z.pres.length; i++) {
        const pre = z.pres[i];
        const bombed = pre.querySelector("[aria-roledescription='error']");
        const blank = !pre.querySelector("svg");
        if (!bombed && !blank) continue;
        const src = srcs[i] != null ? srcs[i].trim() : "";
        if (!src) continue;
        try {
          const out = await window.mermaid.render(`fang-fix-${Date.now()}-${i}`, src);
          pre.innerHTML = out.svg;
          pre.dataset.processed = "true";
        } catch {
          const dead = document.createElement("div");
          dead.className = "mermaid-dead";
          dead.innerHTML =
            `<div class="dead-h"><span>圖稿卡了</span><button type="button" class="dead-re" data-mi="${i}">重畫</button></div>` +
            `<pre class="dead-src">${esc(src)}</pre>`;
          pre.replaceWith(dead);
        }
      }
    }
  }
  async function retryDead(btn) {
    const box = btn.closest(".mermaid-dead");
    if (!box || !window.mermaid) return;
    const src = box.querySelector(".dead-src").textContent;
    try {
      const out = await window.mermaid.render(`fang-re-${Date.now()}`, src);
      const pre = document.createElement("pre");
      pre.className = "mermaid";
      pre.dataset.processed = "true";
      pre.innerHTML = out.svg;
      box.replaceWith(pre);
    } catch { toast("這稿本身有傷，重畫也救不了"); }
  }

  /* ── 對讀副牘：案右再攤一牘，自己捲、批照見、盤照活 ── */
  let sideEl = null, sideId = null;

  function openSide(id) {
    const n = state.byId.get(id);
    if (!n) { toast("查無此冊"); return; }
    sideId = id;
    if (!sideEl) {
      sideEl = document.createElement("div");
      sideEl.className = "du-side";
      sideEl.innerHTML = `
        <div class="du-h">
          <span class="du-lab">副牘</span>
          <button class="du-t" type="button" title="這冊提到主案"></button>
          <button class="du-x" type="button" title="合上副牘 (f)">合</button>
        </div>
        <div class="du-paper"><div class="du-tie"></div><div class="du-body md"></div></div>`;
      document.querySelector(".scroll").appendChild(sideEl);
      sideEl.querySelector(".du-t").addEventListener("click", () => sideId && openNote(sideId));
      sideEl.querySelector(".du-x").addEventListener("click", closeSide);
    }
    sideEl.querySelector(".du-t").textContent = n.title;
    sideEl.querySelector(".du-tie").textContent = n.tiehuang || "";
    const db = sideEl.querySelector(".du-body");
    db.innerHTML = md(n.body);
    renderPiInto(db, id, false);
    const mk = PAN_BUILDERS[id];
    if (mk && typeof window[mk] === "function") {
      const mount = document.createElement("div");
      mount.className = "pan-mount";
      db.prepend(mount);
      try { window[mk](mount); } catch {}
    }
    if (db.querySelector(".mermaid") && typeof bootMermaid === "function") {
      bootMermaid().then(() => {
        const nodes = db.querySelectorAll(".mermaid:not([data-processed])");
        if (nodes.length && window.mermaid) window.mermaid.run({ nodes });
      }).catch(() => {});
    }
    sideEl.hidden = false;
    document.body.classList.add("du-on");
    document.getElementById("btn-side")?.classList.add("on");
    toast(`副牘攤了「${n.title}」`);
  }

  function closeSide() {
    sideId = null;
    if (sideEl) sideEl.hidden = true;
    document.body.classList.remove("du-on");
    document.getElementById("btn-side")?.classList.remove("on");
  }

  function toggleSide() {
    if (sideId) { closeSide(); return; }
    const cur = state.byId.get(state.selected);
    let pick = null;
    if (cur && typeof sortedOuts === "function") {
      pick = sortedOuts(cur).find((x) => !geng.seen.has(x.id)) || sortedOuts(cur)[0];
    }
    if (!pick) {
      const rest = state.notes.filter((x) => x.id !== state.selected);
      pick = rest[0];
    }
    if (pick) openSide(pick.id);
  }

  /* ── 交班：值更簿，一坐翻過批過收過，抄走＋吐一份 md ── */
  function jiaoBan() {
    const d = new Date();
    const ymd = `${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, "0")}${String(d.getDate()).padStart(2, "0")}`;
    const L = [
      `# 值更簿 ${ymd}`,
      `坐衙翻過 ${geng.seen.size} 冊（共 ${geng.n} 翻）· 批 ${PI_IDS.size} 冊 · 袋 ${daiArr().length} 牘`,
      "",
      "## 翻過（按序）",
      ...[...geng.seen].map((id) => {
        const n = state.byId.get(id);
        return n ? `- [[${n.id}]]　${n.tiehuang || n.title}` : `- [[${id}]]`;
      }),
    ];
    if (PI_IDS.size) {
      L.push("", "## 硃批");
      PI_IDS.forEach((id) => {
        const n = state.byId.get(id);
        L.push(`### ${n ? n.title : id}`);
        piOf(id).forEach((p) => L.push(`- ${p.t}`));
      });
    }
    const a = daiArr();
    if (a.length) {
      L.push("", "## 呈袋");
      a.forEach((x, i) => {
        const n = state.byId.get(x.id);
        L.push(`${i + 1}. [[${x.id}]]　${x.tie || ""}`);
        const z = n && typeof zhengText === "function" ? zhengText(n) : "";
        if (z) L.push(`　書證：${z.length > 200 ? z.slice(0, 200) + "…" : z}`);
        piOf(x.id).forEach((p) => L.push(`　批：${p.t}`));
      });
    }
    const text = L.join("\n") + "\n";
    copyText(text, "交班簿已抄");
    try {
      const blob = new Blob([text], { type: "text/markdown;charset=utf-8" });
      const u = URL.createObjectURL(blob);
      const el = document.createElement("a");
      el.href = u;
      el.download = `值更簿_${ymd}.md`;
      el.click();
      setTimeout(() => URL.revokeObjectURL(u), 3000);
      toast("值更簿吐出去了，拖回庫就存檔");
    } catch {}
  }

  /* ── 更籌：這一坐翻過幾牘 ── */
  function gengCount() {
    geng.n++;
    if (state.selected) geng.seen.add(state.selected);
    const el = document.getElementById("lip-geng");
    if (el) el.textContent = `坐衙·${geng.n} 牘`;
  }

  /* ── 批手上這牘：找正在讀的那段下筆 ── */
  function piHere() {
    const sc = document.querySelector(".scroll");
    const bs = blocks();
    if (!bs.length) return;
    const top = sc ? sc.getBoundingClientRect().top + 40 : 0;
    let host = bs[0];
    for (const el of bs) {
      if (el.getBoundingClientRect().top <= top + 80) host = el;
      else break;
    }
    const existing = piOf(state.selected).find((x) => {
      const h = bs[x.b];
      return h === host || (h && finger(h).startsWith(x.f.slice(0, 8)));
    });
    openEditor(host, existing || null);
  }

  function copyMyPi() {
    if (!state.selected) return;
    const n = state.byId.get(state.selected);
    const arr = piOf(state.selected);
    if (!arr.length) { toast("這牘沒有你的批"); return; }
    const out = [`【批 · ${n.title}】`].concat(arr.map((p) => `－ ${p.t}`));
    copyText(out.join("\n"), "批已抄");
  }

  /* ── 掛鉤：包全域函式，app.js 一行不動 ── */
  function hook() {
    piIndex();
    lipCounts();
    pingXie();
    // 筆格補「對」、案頭補「交班」
    const acts = document.querySelector(".acts");
    if (acts && !document.getElementById("btn-side")) {
      const b = document.createElement("button");
      b.id = "btn-side"; b.type = "button"; b.textContent = "對";
      b.title = "攤副牘對讀 (f)";
      b.addEventListener("click", toggleSide);
      const h = document.getElementById("btn-help");
      acts.insertBefore(b, h || null);
    }
    const lipR = document.querySelector(".lip-right");
    if (lipR && !document.getElementById("lip-jiao")) {
      const j = document.createElement("button");
      j.id = "lip-jiao"; j.type = "button"; j.textContent = "交班";
      j.title = "值更簿：這一坐翻過批過收過一次抄走＋吐 md (E)";
      j.addEventListener("click", jiaoBan);
      lipR.prepend(j);
    }
    hookMermaid();
    const rn = window.renderNote;
    if (typeof rn === "function") {
      window.renderNote = function (back) {
        const r = rn.apply(this, arguments);
        tagBlocks(); renderPi(); sweep(); lipCounts();
        setTimeout(mendMermaid, 400);
        return r;
      };
    }
    ["renderList", "renderHans", "renderShelf", "renderPins", "renderGraph", "renderHubs"].forEach((k) => {
      const f = window[k];
      if (typeof f === "function") {
        window[k] = function () {
          const r = f.apply(this, arguments);
          sweep();
          return r;
        };
      }
    });
    const on = window.openNote;
    if (typeof on === "function") {
      window.openNote = function () {
        const r = on.apply(this, arguments);
        gengCount();
        return r;
      };
    }
    // renderNote 包住的是 load() 之後的換牘；開頭第一牘也要補
    setTimeout(() => { tagBlocks(); renderPi(); sweep(); mendMermaid(); }, 600);
    setTimeout(() => { tagBlocks(); renderPi(); sweep(); mendMermaid(); }, 1800);
  }

  /* ── 事件 ── */
  function bind() {
    // 夾注攔截：掛在 #body（比 app.js 的 body 委派深一層，先吃到）
    // 點連結＝原地展開；Ctrl/Shift＋點＝照舊跳走；到疏層放回去跳走
    const bodyEl = document.getElementById("body");
    if (bodyEl) {
      bodyEl.addEventListener("click", (e) => {
        const a = e.target.closest("a.wiki[data-id]:not(.out)");
        if (!a || !bodyEl.contains(a)) return;
        if (e.ctrlKey || e.metaKey || e.shiftKey) return;
        if (qDepthOf(a) >= MAX_DEPTH) return; // 疏以下照舊跳
        e.preventDefault();
        e.stopPropagation();
        expandLink(a);
      });
    }
    // 待往堆上的「對」記在 #pile 層先攔，不然冒到 app.js 就跳走了
    const pileEl = document.getElementById("pile");
    if (pileEl) {
      pileEl.addEventListener("click", (e) => {
        const d = e.target.closest(".mk-dui");
        if (d) { e.preventDefault(); e.stopPropagation(); openSide(d.dataset.dui); }
      });
    }
    document.body.addEventListener("click", (e) => {
      const dui = e.target.closest("[data-dui]");
      if (dui) { e.preventDefault(); e.stopPropagation(); openSide(dui.dataset.dui); return; }
      const dead = e.target.closest(".dead-re");
      if (dead) { retryDead(dead); return; }
      if (!e.target.closest("#body")) return; // 批的事只管主案
      const add = e.target.closest(".pi-add");
      if (add) {
        const host = add.closest("[data-b]");
        const arr = piOf(state.selected);
        const pi = arr.find((x) => x.b === +host.dataset.b) ||
          arr.find((x) => finger(host).startsWith(x.f.slice(0, 8)));
        openEditor(host, pi || null);
        return;
      }
      const rm = e.target.closest(".pi-x");
      if (rm) { removePi(rm.dataset.b, rm.dataset.f); return; }
      const piEl = e.target.closest(".pi");
      if (piEl && piEl.dataset.b !== undefined && !piEl.classList.contains("ro")) {
        const bs = blocks();
        const host = bs[+piEl.dataset.b] || bs.find((x) => finger(x).startsWith(piEl.dataset.f.slice(0, 8)));
        if (host) openEditor(host, piOf(state.selected).find((x) => x.f === piEl.dataset.f));
      }
    });
    const bd = document.getElementById("btn-dai");
    if (bd) bd.addEventListener("click", collect);
    const ld = document.getElementById("lip-dai");
    if (ld) ld.addEventListener("click", () => toggleDai());
    const cp = document.getElementById("btn-copy-pi");
    if (cp) cp.addEventListener("click", copyMyPi);
    const lp = document.getElementById("lip-pi");
    if (lp) lp.addEventListener("click", copyMyPi);

    window.addEventListener("keydown", (e) => {
      const tag = document.activeElement && document.activeElement.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA") {
        if (e.key === "Escape") document.activeElement.blur();
        return;
      }
      if (e.key === "r" && !e.shiftKey) collect();
      if (e.key === "R" || (e.key === "r" && e.shiftKey)) { e.preventDefault(); toggleDai(); }
      if (e.key === "p") piHere();
      if (e.key === "u") copyMyPi();
      if (e.key === "x") expandAll();
      if (e.key === "f") toggleSide();
      if (e.key === "E") jiaoBan();
      if (e.key === "Escape" && sideId) closeSide();
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => { hook(); bind(); });
  } else {
    hook(); bind();
  }

  return { collect, toggleDai, pour, piHere, renderPi, sweep, copyMyPi, expandLink, expandAll, openSide, closeSide, toggleSide, jiaoBan };
})();
window.Fang = Fang;

/* 刻本手：黃籤、書眉、檢字盤、淨案、鏡覽、書籤絲。包在 Fang 外頭，炸了直房還在。 */
const An = (() => {
  const $ = (s, r) => (r || document).querySelector(s);
  const $$ = (s, r) => [...(r || document).querySelectorAll(s)];
  const on = (el, ev, fn, opt) => el && el.addEventListener(ev, fn, opt);

  let io = null;
  let peekT = 0;
  let jianIdx = -1;
  let jianItems = [];

  function kindOf(n) {
    if (!n) return "#6a5a48";
    try { return typeof kindColor === "function" ? kindColor(n.kind) : "#6a5a48"; }
    catch { return "#6a5a48"; }
  }

  function dress() {
    try { dressInner(); } catch (e) { /* 無 DOM 的冒煙測過得去 */ }
  }
  function dressInner() {
    const n = state && state.byId ? state.byId.get(state.selected) : null;
    const tie = $("#tiehuang");
    const paper = $(".paper");
    const kou = $("#kou");
    const mei = $("#mei");
    const crumb = $("#crumb");
    const brand = $("#btn-home");
    const empty = !n || !n.tiehuang;
    const short = !empty && n.tiehuang.replace(/\s/g, "").length <= 12;
    if (tie) {
      tie.classList.toggle("tie-none", empty);
      tie.classList.toggle("tie-short", short);
      tie.classList.toggle("tie-long", !empty && !short);
      if (empty) tie.textContent = "";
      else tie.title = "點了抄貼黃 (c)";
    }
    if (paper && n && paper.style && typeof paper.style.setProperty === "function") {
      paper.style.setProperty("--k", kindOf(n));
    }
    if (kou) kou.textContent = n ? (n.kind || "") : "";
    if (mei) mei.classList.remove("stuck");
    if (crumb) {
      if (n) {
        let where = n.kind;
        try {
          const loc = typeof locate === "function" ? locate(n.id) : null;
          if (loc) where = loc.han.label + (loc.tao ? "・" + loc.tao : "");
        } catch {}
        crumb.textContent = `${n.kind} · ${where} · 連 ${n.links.length} · 回 ${n.backlinks.length}`;
      }
      crumb.dataset.orig = crumb.textContent || "";
      delete crumb.dataset.stuck;
    }
    const sec = $("#mei-sec");
    if (sec) sec.textContent = "";
    if (brand && state && state.notes) {
      brand.title = `回總綱 · ${state.notes.length} 張`;
    }
    const nexts = $("#nexts");
    const lab = $(".pile .chain-head span");
    if (lab && nexts) {
      const c = nexts.querySelectorAll(".cardw").length;
      lab.textContent = c ? `待往 · ${c}` : "待往";
    }
    const rib = $("#ribbon i");
    if (rib) rib.style.height = "0%";
    watchHeads();
    ribbon();
  }

  function watchHeads() {
    const sc = $(".scroll");
    const sec = $("#mei-sec");
    if (!sc || !sec || typeof IntersectionObserver !== "function") return;
    if (io) io.disconnect();
    io = new IntersectionObserver((ents) => {
      const hit = ents.filter((e) => e.isIntersecting).pop();
      if (hit) sec.textContent = (hit.target.textContent || "").slice(0, 8);
    }, { root: sc, rootMargin: "-12% 0px -70% 0px", threshold: 0 });
    $$("#body.md > h2").forEach((h) => io.observe(h));
  }

  function ribbon() {
    const sc = $(".scroll");
    const rib = $("#ribbon i");
    const mei = $("#mei");
    const title = $("#title");
    const crumb = $("#crumb");
    if (!sc) return;
    const max = sc.scrollHeight - sc.clientHeight;
    const p = max > 0 ? Math.min(1, sc.scrollTop / max) : 0;
    if (rib) rib.style.height = (p * 100).toFixed(1) + "%";
    const jing = document.body.classList.contains("jing");
    document.body.classList.toggle("deep", !jing && sc.scrollTop > 72);
    if (mei && title && crumb) {
      const gone = title.getBoundingClientRect().bottom < sc.getBoundingClientRect().top + 8;
      mei.classList.toggle("stuck", gone);
      if (gone && crumb.dataset.orig && !crumb.dataset.stuck) {
        crumb.dataset.stuck = "1";
        crumb.innerHTML = `<b>${esc(title.textContent)}</b> · ${esc(crumb.dataset.orig)}`;
      } else if (!gone && crumb.dataset.stuck) {
        crumb.textContent = crumb.dataset.orig;
        delete crumb.dataset.stuck;
      }
    }
  }

  /* ── 淨案 ── */
  function jingOn() { return document.body.classList.contains("jing"); }
  function setJing(on) {
    const want = on === undefined ? !jingOn() : on;
    document.body.classList.toggle("jing", want);
    document.body.classList.toggle("deep", false);
    const b = $("#btn-jing");
    if (b) b.classList.toggle("on", want);
    try { localStorage.setItem("jing", want ? "1" : "0"); } catch {}
    if (typeof toast === "function") toast(want ? "淨案。z 回桌" : "回桌");
  }

  /* ── 檢字盤 ── */
  function jianOpen() { return $("#jian") && $("#jian").classList.contains("on"); }
  function cmds() {
    return [
      { cmd: "jing", t: "淨案", q: "只留紙", kb: "z" },
      { cmd: "jie", t: "接牘", q: "往下一牘", kb: "j" },
      { cmd: "rand", t: "抽一張", q: "還沒走過的路", kb: "" },
      { cmd: "home", t: "回總綱", q: "00_入口", kb: "" },
      { cmd: "juan", t: "展卷", q: "這一函攤開", kb: "v" },
      { cmd: "dui", t: "對讀", q: "副牘攤右邊", kb: "f" },
      { cmd: "dai", t: "呈袋", q: "袋裡收了什麼", kb: "R" },
      { cmd: "jiao", t: "交班", q: "值更簿抄走＋吐 md", kb: "E" },
      { cmd: "graph", t: "這一圈", q: "只畫這張的鄰", kb: "g" },
    ];
  }
  function scoreNotes(q) {
    const terms = q.trim().toLowerCase().split(/\s+/).filter(Boolean);
    if (!terms.length) {
      const rec = typeof recentNotes === "function" ? recentNotes(8) : [];
      return rec;
    }
    const scored = [];
    for (const n of state.notes) {
      let s = 0, ok = true;
      for (const t of terms) {
        if (n._t && n._t.includes(t)) s += 100;
        else if (n._h && n._h.includes(t)) s += 40;
        else if ((typeof bkey === "function" ? bkey(n) : n._b || "").includes(t)) s += 10;
        else { ok = false; break; }
      }
      if (ok) scored.push([s, n]);
    }
    scored.sort((a, b) => b[0] - a[0] || a[1].title.localeCompare(b[1].title, "zh"));
    return scored.slice(0, 14).map((x) => x[1]);
  }
  function renderJian() {
    const box = $("#jian-list");
    const inp = $("#jian-in");
    if (!box) return;
    const q = (inp && inp.value) || "";
    const notes = scoreNotes(q);
    const showCmd = !q.trim();
    jianItems = [];
    let html = "";
    if (showCmd) {
      html += `<div class="jian-lab">令</div>`;
      cmds().forEach((c) => {
        jianItems.push(c);
        html += `<button type="button" class="jian-it" data-ji="${jianItems.length - 1}"><span class="k">令</span><span class="t">${esc(c.t)}</span><span class="q">${esc(c.q)}</span>${c.kb ? `<span class="kb">${esc(c.kb)}</span>` : ""}</button>`;
      });
      html += `<div class="jian-lab">近收</div>`;
    } else {
      html += `<div class="jian-lab">冊 · ${notes.length}</div>`;
    }
    notes.forEach((n) => {
      jianItems.push({ note: n });
      html += `<button type="button" class="jian-it" data-ji="${jianItems.length - 1}"><span class="k">${esc(n.kind || "")}</span><span class="t">${esc(n.title)}</span><span class="q">${esc(n.tiehuang || n.path || "")}</span></button>`;
    });
    if (!notes.length && q.trim()) html += `<div class="jian-lab">沒這冊</div>`;
    box.innerHTML = html;
    jianIdx = jianItems.length ? 0 : -1;
    paintJian();
  }
  function paintJian() {
    $$("#jian-list .jian-it").forEach((el, i) => el.classList.toggle("cur", i === jianIdx));
    const cur = $(`#jian-list .jian-it.cur`);
    if (cur && cur.scrollIntoView) cur.scrollIntoView({ block: "nearest" });
  }
  function runJian(item) {
    if (!item) return;
    closeJian();
    if (item.cmd === "jing") { setJing(true); return; }
    if (item.cmd === "jie") {
      const nx = typeof pickNext === "function" ? pickNext() : null;
      if (nx) openNote(nx.id);
      return;
    }
    if (item.cmd === "dui") { if (window.Fang) Fang.toggleSide(); return; }
    if (item.cmd === "dai") { if (window.Fang) Fang.toggleDai(); return; }
    if (item.cmd === "jiao") { if (window.Fang) Fang.jiaoBan(); return; }
    if (item.cmd === "rand") { $("#btn-rand") && $("#btn-rand").click(); return; }
    if (item.cmd === "home") { openNote("00_入口"); return; }
    if (item.cmd === "juan") {
      if (window.Juan && typeof locate === "function") {
        const loc = locate(state.selected);
        if (loc) Juan.open(loc.han.label, loc.han.groups);
      }
      return;
    }
    if (item.cmd === "graph") {
      if (typeof setGraph === "function") setGraph(!document.body.classList.contains("graph-on"));
      else $("#btn-graph") && $("#btn-graph").click();
      return;
    }
    if (item.note) openNote(item.note.id);
  }
  function openJian() {
    const el = $("#jian");
    const inp = $("#jian-in");
    if (!el) return;
    el.hidden = false;
    el.classList.add("on");
    if (inp) {
      inp.value = "";
      inp.focus();
    }
    renderJian();
  }
  function closeJian() {
    const el = $("#jian");
    if (!el) return;
    el.classList.remove("on");
    el.hidden = true;
    jianIdx = -1;
  }

  /* ── 鏡覽 ── */
  function showPeek(a) {
    const peek = $("#peek");
    if (!peek || !a) return;
    const n = state.byId.get(a.dataset.id);
    if (!n) return;
    peek.innerHTML = `<div class="k">${esc(n.kind || "")}</div><div class="t">${esc(n.title)}</div><div class="q">${esc(n.tiehuang || "（無貼黃）")}</div>`;
    peek.hidden = false;
    peek.classList.add("on");
    const r = a.getBoundingClientRect();
    let x = r.left;
    let y = r.bottom + 8;
    if (x + 236 > innerWidth) x = innerWidth - 248;
    if (y + 120 > innerHeight) y = r.top - 128;
    peek.style.left = Math.max(8, x) + "px";
    peek.style.top = Math.max(8, y) + "px";
  }
  function hidePeek() {
    const peek = $("#peek");
    if (!peek) return;
    peek.classList.remove("on");
    peek.hidden = true;
  }

  /* ── 選字 ── */
  function hideSel() {
    const b = $("#selbar");
    if (b) { b.classList.remove("on"); b.hidden = true; }
  }
  function showSel() {
    const bar = $("#selbar");
    const bodyEl = $("#body");
    if (!bar || !bodyEl || !window.getSelection) return;
    const sel = window.getSelection();
    if (!sel || sel.isCollapsed || !sel.rangeCount) { hideSel(); return; }
    if (!bodyEl.contains(sel.anchorNode)) { hideSel(); return; }
    const r = sel.getRangeAt(0).getBoundingClientRect();
    bar.hidden = false;
    bar.classList.add("on");
    bar.style.left = Math.max(8, r.left + r.width / 2 - 40) + "px";
    bar.style.top = Math.max(8, r.top - 36) + "px";
  }

  function hook() {
    const rn = window.renderNote;
    if (typeof rn === "function" && !rn.__an) {
      const wrapped = function () {
        const r = rn.apply(this, arguments);
        dress();
        return r;
      };
      wrapped.__an = true;
      window.renderNote = wrapped;
    }
    const acts = $(".acts");
    if (acts && !$("#btn-jing")) {
      const b = document.createElement("button");
      b.id = "btn-jing";
      b.type = "button";
      b.textContent = "淨";
      b.title = "淨案，只留紙 (z)";
      on(b, "click", () => setJing());
      const h = $("#btn-help");
      acts.insertBefore(b, h || null);
    }
    try {
      if (localStorage.getItem("jing") === "1") document.body.classList.add("jing");
    } catch {}
    setTimeout(dress, 700);
  }

  function bind() {
    on($("#mei-prev"), "click", () => $("#btn-prev") && $("#btn-prev").click());
    on($("#mei-next"), "click", () => $("#btn-next") && $("#btn-next").click());
    on($("#btn-jing-exit"), "click", () => setJing(false));
    on($("#tiehuang"), "click", () => {
      if (typeof copyTie === "function") copyTie();
    });
    on($(".scroll"), "scroll", ribbon, { passive: true });

    const bodyEl = $("#body");
    on(bodyEl, "mouseover", (e) => {
      const a = e.target.closest && e.target.closest("a.wiki[data-id]");
      if (!a) return;
      clearTimeout(peekT);
      peekT = setTimeout(() => showPeek(a), 360);
    });
    on(bodyEl, "mouseout", (e) => {
      const a = e.target.closest && e.target.closest("a.wiki[data-id]");
      if (!a) return;
      clearTimeout(peekT);
      hidePeek();
    });
    on(bodyEl, "mouseup", () => setTimeout(showSel, 10));
    on(document, "mousedown", (e) => {
      if (e.target.closest && e.target.closest("#selbar")) return;
      hideSel();
    });
    on($("#selbar"), "click", (e) => {
      const btn = e.target.closest("[data-sel]");
      if (!btn) return;
      const act = btn.dataset.sel;
      const sel = window.getSelection && window.getSelection();
      const text = sel ? String(sel) : "";
      if (act === "copy" && text && typeof copyText === "function") copyText(text, "已抄");
      if (act === "pi" && typeof Fang !== "undefined" && Fang.piHere) {
        if (text) {
          try { navigator.clipboard.writeText(text); } catch {}
        }
        Fang.piHere();
      }
      hideSel();
    });

    const slit = $("#search-slit");
    on(slit, "click", (e) => {
      if (e.target && e.target.id === "q") return;
      e.preventDefault();
      openJian();
    });
    on($("#q"), "focus", () => openJian());

    const jin = $("#jian-in");
    on(jin, "input", renderJian);
    on(jin, "keydown", (e) => {
      if (e.key === "ArrowDown") {
        e.preventDefault();
        jianIdx = Math.min(jianIdx + 1, jianItems.length - 1);
        paintJian();
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        jianIdx = Math.max(jianIdx - 1, 0);
        paintJian();
      } else if (e.key === "Enter") {
        e.preventDefault();
        runJian(jianItems[jianIdx] || jianItems[0]);
      } else if (e.key === "Escape") {
        e.preventDefault();
        closeJian();
      }
    });
    on($("#jian"), "click", (e) => {
      if (e.target.id === "jian") closeJian();
      const it = e.target.closest && e.target.closest("[data-ji]");
      if (it) runJian(jianItems[+it.dataset.ji]);
    });

    on(window, "keydown", (e) => {
      const tag = document.activeElement && document.activeElement.tagName;
      const typing = tag === "INPUT" || tag === "TEXTAREA";
      if (e.key === "/" && !typing && !e.ctrlKey && !e.metaKey) {
        e.preventDefault();
        e.stopImmediatePropagation();
        openJian();
        return;
      }
      if (e.key === "Escape" && jianOpen()) {
        e.preventDefault();
        closeJian();
        return;
      }
      if (typing) return;
      if (e.key === "z" && !e.ctrlKey && !e.metaKey) {
        e.preventDefault();
        setJing();
      }
    }, true);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => { hook(); bind(); });
  } else {
    hook(); bind();
  }
  return { dress, openJian, closeJian, setJing };
})();
window.An = An;
