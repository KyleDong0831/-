/* 武經式盤。閱讀器內建（卡「武經式盤」）與獨立頁 wujing-pan.html 共用。
   天盤真轉：勢・變・野同一片圓盤；常環、盤心、地盤釘死——常者不動之法。 */
(function () {
  const NS = "http://www.w3.org/2000/svg";
  const C = { x: 440, y: 440 };
  const INK = "#1A1A16", LAN = "#3D6B5A", BAND = "#2C4A40", BI = "#5E7F78",
        ZHU = "#9C2B24", SILK = "#F3EBD4",
        HUANG = "#E4C56A", FAINT = "#6A726C", PAPER = "#EFE6D0";

  function tie(id) {
    try {
      if (typeof state !== "undefined" && state.byId) {
        const n = state.byId.get(id);
        if (n) return n.tiehuang || "";
      }
    } catch (e) {}
    return (window.__VAULT && window.__VAULT[id]) || "";
  }
  function go(id) { location.href = "/#" + encodeURIComponent(id); }

  window.buildWuPan = function (mount) {
    mount.innerHTML = "";
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 -24 880 956");
    svg.setAttribute("class", "pan-svg");
    mount.appendChild(svg);
    const det = document.createElement("div");
    det.className = "pan-det";
    det.innerHTML = "<b>武經式盤</b>　地盤五事・天盤三層。按住天盤直拖、放手就格；點字開卡；試讀一鍵走長平五步。";
    mount.appendChild(det);

    function el(t, a, p) {
      const e = document.createElementNS(NS, t);
      for (const k in a) e.setAttribute(k, a[k]);
      (p || svg).appendChild(e);
      return e;
    }
    function pol(r, deg) {
      const a = (deg - 90) * Math.PI / 180;
      return [C.x + r * Math.cos(a), C.y + r * Math.sin(a)];
    }
    function txt(x, y, s, o, p) {
      const t = el("text", Object.assign({ x, y, "font-size": 12, fill: INK, "text-anchor": "middle" }, o || {}), p);
      t.textContent = s;
      return t;
    }
    function tap(e, id) {
      e.classList.add("nd");
      e.style.cursor = "pointer";
      e.addEventListener("mouseenter", () => {
        const q = tie(id);
        det.innerHTML = `<b>${id}</b>　${q || "（點了開卡）"}`;
      });
      e.addEventListener("click", () => go(id));
      return e;
    }
    function chip(label, id, p) {
      const b = document.createElement("button");
      b.type = "button"; b.className = "pan-chip"; b.textContent = label;
      b.addEventListener("mouseenter", () => { det.innerHTML = `<b>${id}</b>　${tie(id) || "（點了開卡）"}`; });
      b.addEventListener("click", () => go(id));
      p.appendChild(b);
      return b;
    }
    function arcPath(r, a0, a1) {
      const [x0, y0] = pol(r, a0), [x1, y1] = pol(r, a1);
      return `M ${x0} ${y0} A ${r} ${r} 0 ${(a1 - a0) > 180 ? 1 : 0} 1 ${x1} ${y1}`;
    }
    function tickRow(x, y, items, size) {
      const row = txt(x, y, "", { "font-size": size || 11 });
      items.forEach(([s, id], i) => {
        const sp = el("tspan", {}, row);
        sp.textContent = (i ? "　" : "") + s;
        tap(sp, id);
      });
      return row;
    }

    /* ── 盤上曰道：紙上無字處 ── */
    txt(440, -8, "盤上曰道——不戰而全・忘戰而危。無字處，道居之。", { "font-size": 10.5, fill: FAINT });

    /* ── 地盤（方）：五事據四邊，道為樞 ── */
    el("rect", { x: 14, y: 14, width: 852, height: 852, fill: "none", stroke: LAN, "stroke-width": 1.4 });
    el("rect", { x: 26, y: 26, width: 828, height: 828, fill: "none", stroke: LAN, "stroke-width": .6, "stroke-dasharray": "3 4" });

    /* 上邊：天 */
    txt(440, 48, "天", { "font-size": 15, fill: BAND, "font-weight": 600 });
    tickRow(440, 70, [["天地孰得", "廟算"], ["陰陽・寒暑・時制", "計篇"]]);

    /* 下邊：地 */
    txt(440, 834, "地", { "font-size": 15, fill: BAND, "font-weight": 600 });
    tickRow(440, 858, [["遠近險易", "地形篇"], ["廣狹死生", "九地篇"]]);

    /* 左邊：法（文左） */
    txt(50, 116, "法", { "font-size": 15, fill: BAND, "font-weight": 600, transform: "rotate(-90 50 116)" });
    const fa = ["法令孰行", "兵眾孰強", "士卒孰練", "賞罰孰明"];
    fa.forEach((s, i) => {
      const t = txt(34, 240 + i * 110, s, { "font-size": 11.5, transform: `rotate(-90 34 ${240 + i * 110})` });
      tap(t, "廟算");
    });

    /* 右邊：將（武右） */
    txt(830, 116, "將", { "font-size": 15, fill: BAND, "font-weight": 600, transform: "rotate(90 830 116)" });
    const jiang = [["將孰有能", "廟算"], ["智・信・仁・勇・嚴", "論將"], ["五危在將", "五危"]];
    jiang.forEach(([s, id], i) => {
      const t = txt(848, 250 + i * 140, s, { "font-size": 11.5, transform: `rotate(90 848 ${250 + i * 140})` });
      tap(t, id);
    });

    /* 四隅四維：四本輔書 */
    const wei = [
      ["司馬法", "禮維", 96, 60], ["尉繚子", "令維", 784, 60],
      ["吳子", "治維", 96, 816], ["黃石公三略", "略維", 784, 816],
    ];
    wei.forEach(([id, w, x, y]) => {
      const g = el("g", {});
      el("rect", { x: x - 52, y: y - 24, width: 104, height: 48, fill: "none", stroke: LAN, "stroke-width": 1, rx: 2 }, g);
      txt(x, y - 2, w, { "font-size": 10, fill: FAINT }, g);
      txt(x, y + 16, id === "黃石公三略" ? "三略" : id, { "font-size": 12.5, fill: BAND, "font-weight": 600 }, g);
      tap(g, id);
    });
    /* 佚書之層：三略所引，書亡語存 */
    tap(txt(784, 852, "軍讖・軍勢・書亡語存", { "font-size": 9.5, fill: FAINT }), "上略");

    /* ── 天盤（圓）：轉的轉、定的定 ── */
    const RP = 300, RYE = 318, RMEN = 252, RSHI = 196, RCHANG = 128;
    el("circle", { cx: C.x, cy: C.y, r: RP, fill: "none", stroke: LAN, "stroke-width": 1.6 });
    el("circle", { cx: C.x, cy: C.y, r: RP - 8, fill: "none", stroke: LAN, "stroke-width": .5 });
    el("circle", { cx: C.x, cy: C.y, r: RMEN + 22, fill: "none", stroke: BI, "stroke-width": .7, "stroke-dasharray": "2 4" });
    el("circle", { cx: C.x, cy: C.y, r: RSHI, fill: "none", stroke: LAN, "stroke-width": 1.2 });
    el("circle", { cx: C.x, cy: C.y, r: RCHANG, fill: "none", stroke: BAND, "stroke-width": 1.1 });
    txt(C.x, C.y - RP + 26, "圓者天盤・轉", { "font-size": 11, fill: FAINT });
    txt(C.x, C.y + RP + 30, "方者地盤・五事七計・定", { "font-size": 11, fill: FAINT });

    /* 觀測口：問對——讀盤之口，下懸刻線 */
    const gx = 440, gy = 92;
    const gg = el("g", {});
    el("rect", { x: gx - 44, y: gy - 16, width: 88, height: 30, fill: SILK, stroke: ZHU, "stroke-width": 1.5, rx: 2 }, gg);
    txt(gx, gy + 4, "問對・辨", { "font-size": 14, "font-weight": 600, fill: ZHU }, gg);
    tap(gg, "李衛公問對");
    txt(gx + 96, gy + 4, "無不正無不奇", { "font-size": 10.5, fill: FAINT, "text-anchor": "start" });
    txt(gx - 96, gy + 4, "讀盤之口", { "font-size": 10.5, fill: FAINT, "text-anchor": "end" });
    el("line", { x1: gx, y1: gy + 16, x2: gx, y2: gy + 46, stroke: ZHU, "stroke-width": 1.6 });
    el("line", { x1: gx - 7, y1: gy + 34, x2: gx + 7, y2: gy + 34, stroke: ZHU, "stroke-width": 1.2 });

    /* ── 可動件登記簿：rot 加進角度，逐一重算 ── */
    const mov = [];
    function reg(e, kind, deg, r) { mov.push({ e, kind, deg, r }); return e; }

    /* 外緣六分野：六韜六門 */
    const ye = [
      ["文韜", "文師", 30], ["武韜", "文伐", 90], ["龍韜", "陰符", 150],
      ["虎韜", "絕道", 210], ["豹韜", "少眾", 270], ["犬韜", "分合", 330],
    ];
    ye.forEach(([name, show, mid]) => {
      const arc = reg(el("path", { fill: "none", stroke: HUANG, "stroke-width": 8, "stroke-linecap": "round", opacity: .5 }), "arc", mid, RYE);
      tap(arc, "六韜");
      const lab = reg(txt(0, 0, name, { "font-size": 12, fill: BAND, "font-weight": 600 }), "txt", mid, RYE + 14);
      tap(lab, "六韜");
      const dot = reg(el("circle", { r: 3.5, fill: PAPER, stroke: BI, "stroke-width": 1.2 }), "pt", mid, RP - 14);
      const sl = reg(txt(0, 0, show, { "font-size": 11, fill: BI }), "txt", mid, RP - 34);
      tap(dot, show); tap(sl, show);
    });

    /* 外環・變（策略層）：八門 */
    const men = [
      ["作戰", "費速", "作戰篇", 0], ["軍爭", "迂直", "軍爭篇", 45], ["九變", "不受", "九變篇", 90],
      ["行軍", "處軍", "行軍篇", 135], ["地形", "六形", "地形篇", 180], ["九地", "屈伸", "九地篇", 225],
      ["火攻", "五火", "火攻篇", 270], ["用間", "五間", "用間篇", 315],
    ];
    const menEls = [];
    men.forEach(([name, sub, id, deg]) => {
      const c = reg(el("circle", { r: 17, fill: SILK, stroke: BAND, "stroke-width": 1.2 }), "pt", deg, RMEN);
      const t = reg(txt(0, 0, name, { "font-size": 11.5, "font-weight": 600 }), "txt", deg, RMEN);
      const s = reg(txt(0, 0, sub, { "font-size": 9.5, fill: FAINT }), "txt", deg, RMEN + 38);
      menEls.push({ name, deg });
      tap(c, id); tap(t, id); tap(s, id);
    });
    txt(216, 300, "變・策略層", { "font-size": 10.5, fill: BI, "font-weight": 600 });

    /* 中環・勢（戰略層）：形→勢→虛實，奇正為樞 */
    const shiArcs = [[6, 84], [96, 174]].map(([a0, a1]) => {
      const p = reg(el("path", { fill: "none", stroke: LAN, "stroke-width": 1, opacity: .6 }), "a2", a0, a1);
      const head = reg(el("path", { fill: LAN, opacity: .7 }), "ahead", a1, RSHI);
      return { p, head };
    });
    const shi = [["形", "形篇", 0], ["勢", "勢篇", 90], ["虛實", "虛實篇", 180]];
    shi.forEach(([name, id, deg]) => {
      const w = name.length > 1 ? 44 : 40;
      const r2 = reg(el("rect", { width: w, height: 30, fill: SILK, stroke: BAND, "stroke-width": 1.2, rx: 3 }), "box", deg, RSHI);
      r2._w = w; r2._h = 30;
      const t = reg(txt(0, 0, name, { "font-size": name.length > 1 ? 13 : 15, "font-weight": 600 }), "txt", deg, RSHI);
      tap(r2, id); tap(t, id);
    });
    /* 奇正：相生雙環，致敵虛實之樞 */
    const qz = { deg: 270 };
    qz.c1 = reg(el("circle", { r: 14, fill: SILK, stroke: BAND, "stroke-width": 1.2 }), "pt", 270 - 3.4, RSHI);
    qz.c2 = reg(el("circle", { r: 14, fill: "none", stroke: ZHU, "stroke-width": 1.2, "stroke-dasharray": "4 3" }), "pt", 270 + 3.4, RSHI);
    qz.t1 = reg(txt(0, 0, "奇", { "font-size": 12, "font-weight": 600, fill: ZHU }), "txt", 270 - 3.4, RSHI);
    qz.t2 = reg(txt(0, 0, "正", { "font-size": 12, "font-weight": 600 }), "txt", 270 + 3.4, RSHI);
    [qz.c1, qz.c2, qz.t1, qz.t2].forEach(e => tap(e, "奇正"));
    qz.link = reg(el("path", { fill: "none", stroke: ZHU, "stroke-width": .9, "stroke-dasharray": "4 3" }), "qzlink", 0, 0);
    txt(306, 330, "勢・戰略層", { "font-size": 10.5, fill: LAN, "font-weight": 600 });

    /* 內環・常（兵法層）：四常釘地盤，不轉 */
    const chang = [["慎戰", "慎戰", 45], ["先知", "先知", 135], ["先勝", "先勝", 225], ["全勝", "全勝", 315]];
    chang.forEach(([name, id, deg]) => {
      const [x, y] = pol(RCHANG, deg);
      const g = el("g", {});
      el("rect", { x: x - 19, y: y - 19, width: 38, height: 38, fill: PAPER, stroke: BAND, "stroke-width": 1.4, rx: 2 }, g);
      txt(x, y + 5, name, { "font-size": 12.5, "font-weight": 600 }, g);
      tap(g, id);
    });
    txt(330, 540, "常・兵法層・不轉", { "font-size": 10.5, fill: BAND, "font-weight": 600 });

    /* 心：廟算。樞曰道 */
    const hc = el("g", {});
    el("circle", { cx: C.x, cy: C.y, r: 46, fill: PAPER, stroke: BAND, "stroke-width": 2 }, hc);
    el("circle", { cx: C.x, cy: C.y, r: 40, fill: "none", stroke: LAN, "stroke-width": .6 }, hc);
    txt(C.x, C.y - 4, "廟算", { "font-size": 16, "font-weight": 600 }, hc);
    txt(C.x, C.y + 14, "校計索情", { "font-size": 9.5, fill: FAINT }, hc);
    tap(hc, "廟算");
    el("line", { x1: C.x, y1: C.y + 46, x2: C.x, y2: C.y + 62, stroke: BAND, "stroke-width": 1.4 });
    tap(txt(C.x, C.y + 76, "樞曰道", { "font-size": 10, fill: BAND }), "計篇");

    /* ── 盤下曰器：選練教戒 ── */
    txt(160, 890, "盤下曰器", { "font-size": 11, fill: FAINT, "text-anchor": "start" });
    tickRow(300, 890, [["選將", "選將"], ["練士", "練士"], ["教戰", "教戰"], ["武鋒", "武鋒"]], 11);

    /* 盤外：官定不收的私學 */
    txt(160, 916, "盤外・官定不收", { "font-size": 11, fill: FAINT, "text-anchor": "start" });
    [["孫臏兵法", "必攻不守", 420], ["練兵實紀", "練將", 620]].forEach(([id, sub, x]) => {
      const g = el("g", {});
      el("rect", { x: x - 66, y: 900, width: 132, height: 30, fill: "none", stroke: BI, "stroke-width": 1, rx: 15, "stroke-dasharray": "5 3" }, g);
      txt(x, 919, `${id}・${sub}`, { "font-size": 11.5, fill: BAND }, g);
      tap(g, id);
    });

    /* ── 撥盤：天盤一片，rot 全盤同轉。按鈕步進、拖盤直轉、←→ 鍵 ── */
    let rot = 0, anim = null;
    const MENID = { "作戰": "作戰篇", "軍爭": "軍爭篇", "九變": "九變篇", "行軍": "行軍篇", "地形": "地形篇", "九地": "九地篇", "火攻": "火攻篇", "用間": "用間篇" };
    const SHIID = { "形": "形篇", "勢": "勢篇", "虛實": "虛實篇", "奇正": "奇正" };
    function applyRot() {
      mov.forEach(m => {
        const d = m.deg + rot;
        if (m.kind === "arc") {
          m.e.setAttribute("d", arcPath(m.r, d - 24, d + 24));
        } else if (m.kind === "a2") {
          m.e.setAttribute("d", arcPath(RSHI, d, m.r + rot - 8)); /* r 欄借放 a1 */
        } else if (m.kind === "ahead") {
          const [ex, ey] = pol(RSHI, d);
          const a = (d - 90) * Math.PI / 180, tx = Math.cos(a + Math.PI / 2), ty = Math.sin(a + Math.PI / 2);
          m.e.setAttribute("d", `M ${ex - tx * 8 - ty * 4} ${ey - ty * 8 + tx * 4} L ${ex + tx * 8 - ty * 4} ${ey + ty * 8 + tx * 4} L ${ex + ty * 4.5} ${ey - tx * 4.5} Z`);
        } else if (m.kind === "box") {
          const [x, y] = pol(m.r, d);
          m.e.setAttribute("x", x - m.e._w / 2); m.e.setAttribute("y", y - m.e._h / 2);
        } else if (m.kind === "qzlink") {
          const [qx, qy] = pol(RSHI, 270 + rot), [ax, ay] = pol(RSHI - 30, 240 + rot), [vx, vy] = pol(RSHI, 195 + rot);
          m.e.setAttribute("d", `M ${qx + 20} ${qy + 10} Q ${ax} ${ay} ${vx} ${vy}`);
        } else {
          const [x, y] = pol(m.r, d);
          if (m.kind === "pt") { m.e.setAttribute("cx", x); m.e.setAttribute("cy", y); }
          else { m.e.setAttribute("x", x); m.e.setAttribute("y", y + 4); }
        }
      });
      const gate = menEls.reduce((b, m) => {
        let diff = Math.abs(((m.deg + rot) % 360 + 360) % 360);
        diff = Math.min(diff, 360 - diff);
        return diff < b.d ? { d: diff, n: m.name } : b;
      }, { d: 999, n: "" });
      const yeN = ye.reduce((b, m) => {
        let diff = Math.abs(((m[2] + rot) % 360 + 360) % 360);
        diff = Math.min(diff, 360 - diff);
        return diff < b.d ? { d: diff, n: m[0] } : b;
      }, { d: 999, n: "" });
      const shiN = [["形", 0], ["勢", 90], ["虛實", 180], ["奇正", 270]].reduce((b, m) => {
        let diff = Math.abs(((m[1] + rot) % 360 + 360) % 360);
        diff = Math.min(diff, 360 - diff);
        return diff < b.d ? { d: diff, n: m[0] } : b;
      }, { d: 999, n: "" });
      readEl.innerHTML = "當口｜門 ";
      chip(gate.n, MENID[gate.n], readEl);
      const mid = document.createElement("span"); mid.textContent = "・野 "; readEl.appendChild(mid);
      chip(yeN.n, "六韜", readEl);
      const mid2 = document.createElement("span"); mid2.textContent = "・勢 "; readEl.appendChild(mid2);
      chip(shiN.n, SHIID[shiN.n], readEl);
    }
    function spinTo(to) {
      if (anim) cancelAnimationFrame(anim);
      const from = rot, t0 = performance.now(), T = 480;
      (function fr(now) {
        const k = Math.min(1, (now - t0) / T), e = 1 - Math.pow(1 - k, 3);
        rot = from + (to - from) * e;
        applyRot();
        if (k < 1) anim = requestAnimationFrame(fr); else anim = null;
      })(t0);
    }
    function spin(step) { spinTo(rot + step); }
    const ctl = document.createElement("div");
    ctl.style.cssText = "display:flex;align-items:center;gap:10px;margin:6px 0 10px;font-size:12px;flex-wrap:wrap;";
    const b1 = document.createElement("button"), b2 = document.createElement("button"), b0 = document.createElement("button");
    b1.textContent = "⟲ 逆撥"; b2.textContent = "順撥 ⟳"; b0.textContent = "歸正";
    [b1, b2, b0].forEach(b => { b.style.cssText = "font:inherit;padding:2px 12px;border:1px solid #3D6B5A;background:#F3EBD4;color:#2C4A40;cursor:pointer;border-radius:3px;"; });
    b1.onclick = () => spin(-15); b2.onclick = () => spin(15);
    b0.onclick = () => spinTo(Math.round(rot / 360) * 360);
    const readEl = document.createElement("span");
    readEl.style.cssText = "color:#2C4A40;letter-spacing:1px;display:inline-flex;align-items:center;gap:4px;flex-wrap:wrap;";
    ctl.appendChild(b1); ctl.appendChild(readEl); ctl.appendChild(b2); ctl.appendChild(b0);
    mount.appendChild(ctl);
    applyRot();

    /* 拖盤直轉：按住天盤（常環之外、圓緣之內）撥，放手就近停十五度格 */
    (function () {
      let drag = null;
      function pos(e) {
        const r = svg.getBoundingClientRect();
        const k = 880 / r.width;
        return [(e.clientX - r.left) * k - C.x, (e.clientY - r.top) * k - C.y - 24];
      }
      function angOf(e) { const [x, y] = pos(e); return Math.atan2(y, x) * 180 / Math.PI + 90; }
      svg.addEventListener("pointerdown", e => {
        const [x, y] = pos(e), rr = Math.hypot(x, y);
        if (rr < RCHANG + 20 || rr > RP + 40) return;
        drag = { a0: angOf(e), r0: rot, moved: false };
        svg.setPointerCapture(e.pointerId);
      });
      svg.addEventListener("pointermove", e => {
        if (!drag) return;
        const da = angOf(e) - drag.a0;
        if (Math.abs(da) > 2) drag.moved = true;
        if (drag.moved) { rot = drag.r0 + da; applyRot(); }
      });
      function up() {
        if (!drag) return;
        if (drag.moved) { svg.__dragged = true; spinTo(Math.round(rot / 15) * 15); }
        drag = null;
      }
      svg.addEventListener("pointerup", up);
      svg.addEventListener("pointercancel", up);
      svg.addEventListener("click", e => {
        if (svg.__dragged) { e.stopPropagation(); e.preventDefault(); svg.__dragged = false; }
      }, true);
    })();
    mount.tabIndex = 0;
    mount.addEventListener("keydown", e => {
      if (e.key === "ArrowLeft") { spin(-15); e.preventDefault(); e.stopPropagation(); }
      if (e.key === "ArrowRight") { spin(15); e.preventDefault(); e.stopPropagation(); }
    });

    /* ── 試讀：長平五步——拿一場戰把盤走一遍（式盤卡試讀段上盤） ── */
    const SHI = [
      { rot: 0,    t: "地盤先校——秦趙對校五事七計，趙在上黨糧道那格先虧。", ids: ["廟算", "計篇", "長平之戰"] },
      { rot: 0,    t: "常環對格——秦先知（范雎之間已進趙廷），趙失慎戰（四十萬傾國），兩格立分。", ids: ["先知", "慎戰"] },
      { rot: -90,  t: "勢環看形——王齕示怯、白起祕將，形人而我無形。", ids: ["形篇", "勢篇", "虛實篇"] },
      { rot: 45,   t: "變門兩轉——用間門反間換趙括，軍爭門迂直絕糧道。", ids: ["用間篇", "軍爭篇", "迂直"] },
      { rot: 150,  t: "外野當差——虎韜絕道，斷壁圍四十萬。", ids: ["六韜", "絕道"] },
      { rot: 0,    t: "觀測口讀——千章萬句不出致人：趙括四十萬，是被牽著走進谷的。", ids: ["致人", "李衛公問對"] },
    ];
    const shiRow = document.createElement("div");
    shiRow.className = "pan-shi";
    const shiLab = document.createElement("span");
    shiLab.className = "pan-shi-lab"; shiLab.textContent = "試讀・長平五步";
    shiRow.appendChild(shiLab);
    const shiCap = document.createElement("div");
    shiCap.className = "pan-shi-cap";
    const shiBtns = SHI.map((s, i) => {
      const b = document.createElement("button");
      b.type = "button"; b.className = "pan-chip"; b.textContent = s.t.split("——")[0];
      b.onclick = () => shiGo(i);
      shiRow.appendChild(b);
      return b;
    });
    function shiGo(i) {
      shiBtns.forEach((b, j) => b.classList.toggle("on", j === i));
      spinTo(SHI[i].rot);
      shiCap.innerHTML = "";
      const t = document.createElement("span");
      t.textContent = `${i + 1}／${SHI.length}　${SHI[i].t}`;
      shiCap.appendChild(t);
      (SHI[i].ids || []).forEach(id => chip(id, id, shiCap));
    }
    mount.appendChild(shiRow);
    mount.appendChild(shiCap);

    /* 通：同一面盤，四種讀法 */
    const tong = document.createElement("div");
    tong.className = "pan-tong";
    tong.innerHTML = `
      <div class="pt-h">通　同一面盤，四種讀法</div>
      <table class="pt-t">
        <tr><th>盤上</th><th>兵 · 原讀</th><th>政 · 朝廷</th><th>商 · 競逐</th><th>己 · 決策</th></tr>
        <tr><td>道・盤上</td><td>不戰而全</td><td>王霸之辨</td><td>使命</td><td>價值所據</td></tr>
        <tr><td>心・算</td><td>廟算</td><td>議於廟堂</td><td>本計先立</td><td>先問勝負的定義</td></tr>
        <tr><td>常・內環</td><td>慎戰・先知・先勝・全勝</td><td>國本不輕動</td><td>底線與護城河</td><td>先立於不敗</td></tr>
        <tr><td>勢・中環</td><td>形→勢→虛實，奇正為樞</td><td>制度造勢</td><td>定位與槓桿</td><td>這幾年的方向</td></tr>
        <tr><td>變・外環</td><td>八門諸術</td><td>敕令條目</td><td>打法清單</td><td>本週動作</td></tr>
        <tr><td>野・六分</td><td>六韜六門</td><td>六官分職</td><td>產品線分治</td><td>手邊六件事</td></tr>
        <tr><td>器・盤下</td><td>選練教戒</td><td>吏員日課</td><td>基本功</td><td>練習</td></tr>
        <tr><td>地盤</td><td>五事七計校敵我</td><td>考課之目</td><td>行業座標</td><td>身家盤點</td></tr>
        <tr><td>四維</td><td>禮・令・治・略</td><td>文官骨幹</td><td>合規與組織</td><td>自我紀律</td></tr>
        <tr><td>觀測口</td><td>問對之辨</td><td>封駁之口</td><td>複盤</td><td>自省</td></tr>
        <tr><td>盤外</td><td>孫臏・練兵</td><td>私學在官外</td><td>非典型打法</td><td>武功之外</td></tr>
      </table>
      <div class="pt-l">往讀：
        <a href="/#奇正">奇正</a><a href="/#致人">致人</a><a href="/#迂直">迂直</a>
        <a href="/#五危">五危</a><a href="/#詭道">詭道</a><a href="/#奪氣">奪氣</a>
        <a href="/#雜於利害">雜於利害</a><a href="/#因糧於敵">因糧於敵</a><a href="/#以治為勝">以治為勝</a><a href="/#大六壬">大六壬</a>
        <a href="/#奇門遁甲">奇門遁甲</a><a href="/#勢時局">勢時局</a><a href="/#中書省">中書省</a>
        <a href="/#待乏">待乏</a><a href="/#盤譜">盤譜</a><a href="/#難經式盤">難經式盤</a><a href="/#壬遁式盤">壬遁式盤</a>
      </div>`;
    mount.appendChild(tong);
  };
})();
