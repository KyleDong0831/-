// 展卷：一函攤成一卷，貼黃本文全攤在紙上，用滾的不用點的。
// 三庫共用。各 app.js 要有：state, resolve, md, esc, openNote。
// 各 app 設 Juan.source(label) → [{tao, items:[{id,label}]}] 養函進來；
// 可設 Juan.decorate(articleEl, note) 掛式盤／色案這種活件。
const Juan = (() => {
  const S = {
    label: "",
    groups: [], // [{tao, items:[{id,label}]}]
    mode: "juan", // mu=目（只露貼黃，點冊攤身）｜ juan=卷（全攤）
    hashLabel: "",
  };
  let io = null;

  const box = () => document.getElementById("juan");
  const flat = () => S.groups.flatMap((g) => g.items);
  const active = () => document.body.classList.contains("juan-on");
  const is = (label) => active() && S.label === label;

  function open(label, groups, opts = {}) {
    const clean = (groups || [])
      .map((g) => ({
        tao: g.tao || null,
        items: (g.items || [])
          .map((it) => (typeof it === "string" ? { id: it } : it))
          .map((it) => (resolve(it.id) ? { id: resolve(it.id).id, label: it.label } : null))
          .filter(Boolean),
      }))
      .filter((g) => g.items.length);
    if (!clean.length) return false;
    S.label = label;
    S.groups = clean;
    S.mode = opts.mode || (flat().length >= 40 ? "mu" : "juan");
    S.hashLabel = opts.hash === false ? "" : label;
    document.body.classList.add("juan-on");
    if (S.hashLabel) location.hash = "卷/" + encodeURIComponent(S.hashLabel);
    render();
    document.querySelector(".scroll").scrollTop = 0;
    return true;
  }

  function close(nav) {
    if (!active()) return;
    S.label = "";
    S.groups = [];
    document.body.classList.remove("juan-on");
    const b = box();
    if (b) {
      b.hidden = true;
      b.innerHTML = "";
    }
    if (nav && state.selected) openNote(state.selected, false);
  }

  function render() {
    const b = box();
    if (!b) return;
    b.hidden = false;
    b.className = `juan ${S.mode === "mu" ? "mu" : "full"}`;
    let i = 0;
    const notesHtml = S.groups
      .map((g) => {
        const ns = g.items
          .map((it) => {
            const n = state.byId.get(it.id);
            if (!n) return "";
            i++;
            return `<article class="jn" data-nid="${esc(n.id)}">
              <header class="jn-h">
                <span class="jn-i">${String(i).padStart(2, "0")}</span>
                <span class="jn-k">${esc(n.kind)}</span>
                <h3 class="jn-t" data-go="${esc(n.id)}" title="走進這張">${esc(it.label || n.title)}</h3>
                <button type="button" class="jn-tog">${S.mode === "mu" ? "展" : "收"}</button>
              </header>
              <div class="jn-tie">${esc(n.tiehuang || "（這張沒寫貼黃）")}</div>
              <div class="jn-bd md">${md(n.body)}</div>
            </article>`;
          })
          .join("");
        return (g.tao ? `<div class="juan-tao">${esc(g.tao)}</div>` : "") + ns;
      })
      .join("");
    const toc = flat()
      .map((it, k) => {
        const n = state.byId.get(it.id);
        if (!n) return "";
        return `<button type="button" data-anchor="${esc(n.id)}"><i>${k + 1}</i>${esc(it.label || n.title)}</button>`;
      })
      .join("");
    b.innerHTML = `
      <div class="juan-bar">
        <button type="button" id="juan-close" class="juan-x">收卷</button>
        <span class="juan-name">${esc(S.label)}</span>
        <span class="juan-cnt">${flat().length} 冊</span>
        <span class="juan-modes">
          <button type="button" data-jm="mu" class="${S.mode === "mu" ? "on" : ""}">目</button>
          <button type="button" data-jm="juan" class="${S.mode === "juan" ? "on" : ""}">卷</button>
        </span>
      </div>
      <div class="juan-wrap">
        <nav class="juan-toc">${toc}</nav>
        <div class="juan-notes">${notesHtml}</div>
      </div>`;
    b.querySelectorAll(".jn").forEach((el) => {
      const n = state.byId.get(el.dataset.nid);
      if (n && typeof Juan.decorate === "function") Juan.decorate(el, n);
    });
    watch();
    if (window.mermaid) {
      try {
        window.mermaid.run({ nodes: b.querySelectorAll(".mermaid") });
      } catch (err) {
        console.warn(err);
      }
    }
  }

  function watch() {
    if (io) io.disconnect();
    const root = document.querySelector(".scroll");
    io = new IntersectionObserver(
      (es) => {
        es.forEach((en) => {
          if (!en.isIntersecting) return;
          const id = en.target.dataset.nid;
          const cur = box().querySelector(".juan-toc .now");
          if (cur) cur.classList.remove("now");
          const t = box().querySelector(`.juan-toc [data-anchor="${CSS.escape(id)}"]`);
          if (t) t.classList.add("now");
        });
      },
      { root, rootMargin: "-8% 0px -82% 0px" }
    );
    box().querySelectorAll(".jn").forEach((el) => io.observe(el));
  }

  function foldHtml(n) {
    return `<div class="fold-h"><span class="fold-k">${esc(n.kind)}</span><b>${esc(n.title)}</b>
      <span class="fold-acts"><button type="button" data-go="${esc(n.id)}">去</button><button type="button" data-fx>收</button></span></div>
      <div class="fold-tie">${esc(n.tiehuang || "（這張沒寫貼黃）")}</div>
      <div class="fold-bd md">${md(n.body)}</div>`;
  }

  function toggleFold(anchorEl, host) {
    const n = resolve(anchorEl.dataset.id || anchorEl.dataset.xu);
    if (!n) return false;
    const next = host.nextElementSibling;
    if (next && next.classList.contains("fold") && next.dataset.for === n.id) {
      next.remove();
      return false;
    }
    const fold = document.createElement("div");
    fold.className = "fold";
    fold.dataset.for = n.id;
    fold.innerHTML = foldHtml(n);
    host.insertAdjacentElement("afterend", fold);
    return true;
  }

  // 卡上「展」：出口就地攤開
  function unfoldCard(btn) {
    const w = btn.closest(".cardw");
    if (!w) return;
    const opened = toggleFold(btn, w);
    btn.classList.toggle("on", opened);
    btn.textContent = opened ? "收" : "展";
  }

  // 卷裡／折裡的連結：原地攤一折，不走
  function unfoldLink(a) {
    const host = a.closest("p,li,blockquote,h2,figcaption,td,figure") || a.parentElement;
    toggleFold(a, host);
  }

  function click(e) {
    const ju = e.target.closest("[data-juan]");
    if (ju) {
      if (typeof Juan.source === "function") {
        const g = Juan.source(ju.dataset.juan);
        if (g) open(ju.dataset.juan, g);
      }
      return true;
    }
    const jm = e.target.closest("[data-jm]");
    if (jm) {
      S.mode = jm.dataset.jm;
      render();
      return true;
    }
    if (e.target.closest("#juan-close")) {
      close(true);
      return true;
    }
    const xu = e.target.closest("[data-xu]");
    if (xu) {
      unfoldCard(xu);
      return true;
    }
    const go = e.target.closest("[data-go]");
    if (go) {
      openNote(go.dataset.go);
      return true;
    }
    const fx = e.target.closest("[data-fx]");
    if (fx) {
      fx.closest(".fold").remove();
      return true;
    }
    const an = e.target.closest("[data-anchor]");
    if (an) {
      const t = box().querySelector(`.jn[data-nid="${CSS.escape(an.dataset.anchor)}"]`);
      if (t) t.scrollIntoView({ behavior: "smooth", block: "start" });
      return true;
    }
    const jh = e.target.closest(".jn-h");
    if (jh && box() && box().contains(jh)) {
      const art = jh.parentElement;
      if (S.mode === "mu") art.classList.toggle("open");
      else art.classList.toggle("closed");
      const opened = S.mode === "mu" ? art.classList.contains("open") : !art.classList.contains("closed");
      const tb = jh.querySelector(".jn-tog");
      if (tb) tb.textContent = opened ? "收" : "展";
      return true;
    }
    const a = e.target.closest("a.wiki[data-id]");
    if (a && (a.closest("#juan") || a.closest(".fold"))) {
      e.preventDefault();
      unfoldLink(a);
      return true;
    }
    return false;
  }

  // 從網址 #卷/函名 回卷。raw 可傳 app 先抓好的 hash（openNote 會改網址）。
  function fromHash(raw) {
    const h = raw !== undefined ? raw : decodeURIComponent((location.hash || "").replace(/^#/, ""));
    if (!h.startsWith("卷/")) return false;
    const label = h.slice(2);
    if (typeof Juan.source !== "function") return false;
    const g = Juan.source(label);
    if (!g) return false;
    if (!state.selected && state.byId.has("00_入口")) state.selected = "00_入口";
    return open(label, g);
  }

  return { open, close, click, render, fromHash, active, is, S };
})();
window.Juan = Juan;
