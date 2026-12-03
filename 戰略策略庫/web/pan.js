/* 難經式盤。閱讀器內建（卡「難經式盤」）與獨立頁 nanjing-pan.html 共用。 */
(function () {
  const NS = "http://www.w3.org/2000/svg";
  const C = { x: 440, y: 440 };
  const INK = "#1A1A16", LAN = "#3D6B5A", BAND = "#2C4A40", BI = "#5E7F78",
        LAKE = "#B7C9C0", ZHU = "#9C2B24", SILK = "#F3EBD4", SIENNA = "#D4A090",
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

  window.buildPan = function (mount) {
    mount.innerHTML = "";
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 0 880 880");
    svg.setAttribute("class", "pan-svg");
    mount.appendChild(svg);
    const det = document.createElement("div");
    det.className = "pan-det";
    det.innerHTML = "<b>難經式盤</b>　天盤轉・地盤定。按住時環直拖、放手停季格；點字開卡；試讀一鍵走四時。";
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

    /* ── 地盤（方）：五門據四邊 ── */
    el("rect", { x: 14, y: 14, width: 852, height: 852, fill: "none", stroke: LAN, "stroke-width": 1.4 });
    el("rect", { x: 26, y: 26, width: 828, height: 828, fill: "none", stroke: LAN, "stroke-width": .6, "stroke-dasharray": "3 4" });

    /* 上邊：窗 */
    txt(440, 52, "窗", { "font-size": 15, fill: BAND, "font-weight": 600 });
    const chuang = ["獨取寸口", "四診", "色脈相應", "秋毫", "伏匿", "形脈相背", "五十動"];
    const tC = txt(440, 72, "", { "font-size": 11 });
    chuang.forEach((s, i) => {
      const sp = el("tspan", {}, tC);
      sp.textContent = (i ? "　" : "") + s;
      tap(sp, s);
    });

    /* 下邊：根 */
    txt(440, 842, "根", { "font-size": 15, fill: BAND, "font-weight": 600 });
    const gen = ["腎間動氣", "命門", "胃氣為本", "不食七日"];
    const tG = txt(440, 862, "", { "font-size": 11 });
    gen.forEach((s, i) => {
      const sp = el("tspan", {}, tG);
      sp.textContent = (i ? "　" : "") + s;
      tap(sp, s);
    });

    /* 右邊：刀（直排） */
    const dao = ["補母瀉子", "瀉南補北", "先補後瀉", "迎隨", "候氣", "信其左", "以滎代井", "中病即止"];
    txt(830, 120, "刀", { "font-size": 15, fill: BAND, "font-weight": 600, transform: "rotate(90 830 120)" });
    dao.forEach((s, i) => {
      const t = txt(848, 180 + i * 76, s, { "font-size": 11.5, transform: `rotate(90 848 ${180 + i * 76})` });
      tap(t, s);
    });

    /* 左邊：來（外行）、制（內行） */
    txt(50, 110, "來", { "font-size": 15, fill: BAND, "font-weight": 600, transform: "rotate(-90 50 110)" });
    const lai = ["五邪", "是動所生", "積聚", "五積", "七傳間藏", "厥痛真痛", "狂癲", "止而不移"];
    lai.forEach((s, i) => {
      const t = txt(34, 170 + i * 80, s, { "font-size": 11.5, transform: `rotate(-90 34 ${170 + i * 80})` });
      tap(t, s);
    });
    txt(66, 110, "制", { "font-size": 15, fill: BAND, "font-weight": 600, transform: "rotate(-90 66 110)" });
    const zhi = ["三焦", "奇經八脈", "七衝門", "井滎俞經合", "八會", "原穴"];
    zhi.forEach((s, i) => {
      const t = txt(62, 250 + i * 92, s, { "font-size": 11.5, transform: `rotate(-90 62 ${250 + i * 92})` });
      tap(t, s);
    });

    /* ── 天盤（圓）── */
    const RP = 306, RLAKE = 286, RSEASON = 238, RJING = 184, RZANG = 118;

    el("circle", { cx: C.x, cy: C.y, r: RP, fill: "none", stroke: LAN, "stroke-width": 1.6 });
    el("circle", { cx: C.x, cy: C.y, r: RP - 8, fill: "none", stroke: LAN, "stroke-width": .5 });
    txt(C.x, C.y - RP - 14, "圓者天盤，轉", { "font-size": 11, fill: FAINT });
    txt(C.x, C.y + RP + 22, "方者地盤，定", { "font-size": 11, fill: FAINT });

    /* 湖緣：奇經八脈 */
    const lakes = [["督", 0], ["陽維", 45], ["衝", 90], ["陽蹻", 135], ["任", 180], ["陰蹻", 225], ["帶", 270], ["陰維", 315]];
    lakes.forEach(([name, deg]) => {
      const [x, y] = pol(RLAKE, deg), [sx, sy] = pol(RJING + 8, deg);
      el("line", { x1: sx, y1: sy, x2: x, y2: y, stroke: BI, "stroke-width": .7, "stroke-dasharray": "2 3" });
      const g = el("g", {});
      el("ellipse", { cx: x, cy: y, rx: 26, ry: 13, fill: LAKE, stroke: LAN, "stroke-width": 1 }, g);
      const t = txt(x, y + 4, name, { "font-size": 11.5, fill: BAND }, g);
      t.setAttribute("pointer-events", "none");
      tap(g, "奇經八脈");
    });

    /* 時環：四時王脈（轉——季到寸口，讀當令之脈） */
    const seasons = [["夏 鉤", "夏", "鉤", "心", -38, 38], ["秋 毛", "秋", "毛", "肺", 52, 128], ["冬 石", "冬", "石", "腎", 142, 218], ["春 弦", "春", "弦", "肝", 232, 308]];
    const seasonEls = seasons.map(([lab, sj, pulse, organ, a0, a1]) => {
      const p = el("path", { fill: "none", stroke: HUANG, "stroke-width": 9, "stroke-linecap": "round", opacity: .55 });
      tap(p, "胃氣為本");
      const t = txt(0, 0, lab, { "font-size": 12.5, fill: BAND });
      tap(t, "胃氣為本");
      return { p, t, a0, a1, sj, pulse, organ };
    });
    const TUDE = [45, 135, 225, 315];
    const tuEls = TUDE.map(() => txt(0, 0, "土王四季", { "font-size": 9, fill: FAINT }));

    /* 經環：十二經流注 */
    el("circle", { cx: C.x, cy: C.y, r: RJING, fill: "none", stroke: BI, "stroke-width": 1.6 });
    const jing = ["肺", "大腸", "胃", "脾", "心", "小腸", "膀胱", "腎", "心包", "三焦", "膽", "肝"];
    jing.forEach((name, i) => {
      const deg = i * 30;
      const mid = deg + 15, [ax, ay] = pol(RJING, mid);
      const a = (mid - 90) * Math.PI / 180, tx = Math.cos(a + Math.PI / 2), ty = Math.sin(a + Math.PI / 2);
      el("path", { d: `M ${ax - tx * 7 - ty * 4} ${ay - ty * 7 + tx * 4} L ${ax + tx * 7 - ty * 4} ${ay + ty * 7 + tx * 4} L ${ax + ty * 4} ${ay - tx * 4} Z`, fill: BI });
      const [x, y] = pol(RJING, deg), [lx, ly] = pol(RJING + 18, deg);
      const g = el("g", {});
      el("circle", { cx: x, cy: y, r: 4.5, fill: PAPER, stroke: BI, "stroke-width": 1.4 }, g);
      txt(lx, ly + 4, name, { "font-size": 11.5 }, g);
      tap(g, "如環無端");
    });
    txt(C.x, C.y - RJING - 30, "十二經流注", { "font-size": 12, fill: BI, "font-weight": 600 });

    /* 藏環：五角五藏，外環生、內星剋 */
    const zang = [["心", 0, "厥痛真痛", "火"], ["脾", 72, "胃氣為本", "土"], ["肺", 144, "王者不受邪", "金"],
                  ["腎", 216, "五十動", "水"], ["肝", 288, "治未病", "木"]];
    el("circle", { cx: C.x, cy: C.y, r: RZANG, fill: "none", stroke: LAN, "stroke-width": 1.1 });
    zang.forEach((_, i) => {
      const mid = i * 72 + 36, [ax, ay] = pol(RZANG, mid);
      const a = (mid - 90) * Math.PI / 180, tx = Math.cos(a + Math.PI / 2), ty = Math.sin(a + Math.PI / 2);
      el("path", { d: `M ${ax - tx * 8 - ty * 4.5} ${ay - ty * 8 + tx * 4.5} L ${ax + tx * 8 - ty * 4.5} ${ay + ty * 8 + tx * 4.5} L ${ax + ty * 4.5} ${ay - tx * 4.5} Z`, fill: LAN });
    });
    const star = [0, 2, 4, 1, 3, 0].map(i => pol(RZANG - 26, zang[i][1]));
    el("path", { d: "M " + star.map(p => p.join(" ")).join(" L ") + " Z", fill: "none", stroke: SIENNA, "stroke-width": 1, "stroke-dasharray": "5 4" });
    txt(C.x + 88, C.y - 88, "剋", { "font-size": 10, fill: SIENNA });
    txt(C.x + 150, C.y - 40, "生", { "font-size": 10, fill: LAN });
    const zangRects = {};
    zang.forEach(([name, deg, id, el5]) => {
      const [x, y] = pol(RZANG, deg);
      const g = el("g", {});
      zangRects[name] = el("rect", { x: x - 16, y: y - 16, width: 32, height: 32, fill: SILK, stroke: BAND, "stroke-width": 1.3, rx: 3 }, g);
      txt(x, y + 5, name, { "font-size": 15, "font-weight": 600 }, g);
      const [ex, ey] = pol(RZANG + 20, deg);
      txt(ex, ey + 4, el5, { "font-size": 9.5, fill: FAINT }, g);
      tap(g, id);
    });

    /* 使：三焦別使，十二輻 */
    for (let i = 0; i < 12; i++) {
      const [x0, y0] = pol(52, i * 30), [x1, y1] = pol(RJING - 8, i * 30);
      el("line", { x1: x0, y1: y0, x2: x1, y2: y1, stroke: BI, "stroke-width": .7, opacity: .5 });
    }
    const [tx1, ty1] = pol(86, 150);
    tap(txt(tx1, ty1, "三焦別使", { "font-size": 11, fill: BI }), "三焦");

    /* 心：原氣 */
    const gc = el("g", {});
    el("circle", { cx: C.x, cy: C.y, r: 46, fill: PAPER, stroke: BAND, "stroke-width": 2 }, gc);
    el("circle", { cx: C.x, cy: C.y, r: 40, fill: "none", stroke: LAN, "stroke-width": .6 }, gc);
    txt(C.x, C.y - 8, "原氣", { "font-size": 15, "font-weight": 600 }, gc);
    txt(C.x, C.y + 10, "腎間動氣", { "font-size": 9.5, fill: FAINT }, gc);
    txt(C.x, C.y + 23, "命門", { "font-size": 9.5, fill: FAINT }, gc);
    tap(gc, "腎間動氣");

    /* 窗：寸口——百脈所朝 */
    const [gx, gy] = pol(RP + 34, 0);
    const gg = el("g", {});
    el("rect", { x: gx - 30, y: gy - 16, width: 60, height: 30, fill: SILK, stroke: ZHU, "stroke-width": 1.5, rx: 2 }, gg);
    txt(gx, gy + 4, "寸口", { "font-size": 14, "font-weight": 600, fill: ZHU }, gg);
    tap(gg, "獨取寸口");
    txt(gx + 72, gy + 4, "百脈所朝", { "font-size": 10.5, fill: FAINT, "text-anchor": "start" });
    el("line", { x1: gx - 8, y1: gy + 16, x2: gx - 8, y2: gy + 30, stroke: ZHU, "stroke-width": 1 });
    el("line", { x1: gx + 8, y1: gy + 16, x2: gx + 8, y2: gy + 30, stroke: ZHU, "stroke-width": 1 });

    /* ── 撥盤：時環轉，寸口讀當令。按鈕步進、拖盤直轉、←→ 鍵 ── */
    let rot = 0, anim = null, curS = null;
    const ZANGID = { "心": "厥痛真痛", "脾": "胃氣為本", "肺": "王者不受邪", "腎": "五十動", "肝": "治未病" };
    function applyRot() {
      seasonEls.forEach(s => {
        s.p.setAttribute("d", arcPath(RSEASON, s.a0 + rot, s.a1 + rot));
        const [x, y] = pol(RSEASON + 26, (s.a0 + s.a1) / 2 + rot);
        s.t.setAttribute("x", x); s.t.setAttribute("y", y);
      });
      tuEls.forEach((t, i) => {
        const [x, y] = pol(RSEASON + 26, TUDE[i] + rot);
        t.setAttribute("x", x); t.setAttribute("y", y);
      });
      let best = null, bd = 999;
      seasonEls.forEach(s => {
        let d = Math.abs((((s.a0 + s.a1) / 2 + rot) % 360 + 360) % 360);
        d = Math.min(d, 360 - d);
        if (d < bd) { bd = d; best = s; }
      });
      if (best && best !== curS) {
        curS = best;
        for (const k in zangRects) {
          zangRects[k].setAttribute("stroke", BAND);
          zangRects[k].setAttribute("stroke-width", 1.3);
        }
        const r = zangRects[best.organ];
        if (r) { r.setAttribute("stroke", ZHU); r.setAttribute("stroke-width", 2.2); }
        readEl.innerHTML = "當令｜";
        chip(`${best.sj}脈${best.pulse}`, "胃氣為本", readEl);
        chip(`${best.organ}王`, ZANGID[best.organ], readEl);
        const tu = document.createElement("span");
        tu.textContent = "・土王四季緩"; tu.style.color = FAINT;
        readEl.appendChild(tu);
      }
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
    b1.onclick = () => spin(-90); b2.onclick = () => spin(90);
    b0.onclick = () => spinTo(Math.round(rot / 360) * 360);
    const readEl = document.createElement("span");
    readEl.style.cssText = "color:#9C2B24;letter-spacing:1px;display:inline-flex;align-items:center;gap:4px;flex-wrap:wrap;";
    ctl.appendChild(b1); ctl.appendChild(readEl); ctl.appendChild(b2); ctl.appendChild(b0);
    mount.appendChild(ctl);
    applyRot();

    /* 拖盤直轉：按住時環一帶（r≈200–330）撥，放手就近停季格；拖過的 click 不吃 */
    (function () {
      let drag = null;
      function pos(e) {
        const r = svg.getBoundingClientRect();
        const k = 880 / r.width;
        return [(e.clientX - r.left) * k - C.x, (e.clientY - r.top) * k - C.y];
      }
      function angOf(e) { const [x, y] = pos(e); return Math.atan2(y, x) * 180 / Math.PI + 90; }
      svg.addEventListener("pointerdown", e => {
        const [x, y] = pos(e), rr = Math.hypot(x, y);
        if (rr < 195 || rr > RP + 30) return;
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
        if (drag.moved) { svg.__dragged = true; spinTo(Math.round(rot / 90) * 90); }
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
      if (e.key === "ArrowLeft") { spin(-90); e.preventDefault(); e.stopPropagation(); }
      if (e.key === "ArrowRight") { spin(90); e.preventDefault(); e.stopPropagation(); }
    });

    /* ── 試讀：四時一巡——把當季撥到寸口，讀當令之脈 ── */
    const SHI = [
      { rot: 90,   t: "春——弦脈，肝王。弦而胃少曰病，弦而無胃曰死。", ids: ["治未病", "胃氣為本"] },
      { rot: 0,    t: "夏——鉤脈，心王。來盛去衰，是謂之鉤。", ids: ["厥痛真痛", "胃氣為本"] },
      { rot: -90,  t: "秋——毛脈，肺王。浮短而澀，是謂之毛。", ids: ["王者不受邪"] },
      { rot: -180, t: "冬——石脈，腎王。沉濡而滑，是謂之石。", ids: ["五十動", "腎間動氣"] },
      { rot: -270, t: "一巡回春——土王四季，其脈曰緩，緩中有王。盤讀的是時位，不是斷語。", ids: ["胃氣為本", "獨取寸口", "難經式盤"] },
    ];
    const shi = document.createElement("div");
    shi.className = "pan-shi";
    const shiLab = document.createElement("span");
    shiLab.className = "pan-shi-lab"; shiLab.textContent = "試讀・四時一巡";
    shi.appendChild(shiLab);
    const shiCap = document.createElement("div");
    shiCap.className = "pan-shi-cap";
    let shiIdx = -1;
    const shiBtns = SHI.map((s, i) => {
      const b = document.createElement("button");
      b.type = "button"; b.className = "pan-chip"; b.textContent = s.t.split("——")[0].split("，")[0];
      b.onclick = () => shiGo(i);
      shi.appendChild(b);
      return b;
    });
    function shiGo(i) {
      shiIdx = i;
      shiBtns.forEach((b, j) => b.classList.toggle("on", j === i));
      spinTo(SHI[i].rot);
      shiCap.innerHTML = "";
      const t = document.createElement("span");
      t.textContent = `${i + 1}／${SHI.length}　${SHI[i].t}`;
      shiCap.appendChild(t);
      (SHI[i].ids || []).forEach(id => chip(id, id, shiCap));
    }
    mount.appendChild(shi);
    mount.appendChild(shiCap);

    /* 通：同一面盤，四種讀法 */
    const tong = document.createElement("div");
    tong.className = "pan-tong";
    tong.innerHTML = `
      <div class="pt-h">通　同一面盤，四種讀法</div>
      <table class="pt-t">
        <tr><th>盤上</th><th>身 · 醫</th><th>政 · 唐</th><th>兵 · 孫</th><th>數 · 壬遁</th></tr>
        <tr><td>心</td><td>原氣·命門</td><td>國本</td><td>中權</td><td>北極</td></tr>
        <tr><td>使</td><td>三焦別使</td><td>轉運使職</td><td>漕輜</td><td>天乙之使</td></tr>
        <tr><td>藏</td><td>五藏生剋</td><td>省部制衡</td><td>五勝</td><td>五將</td></tr>
        <tr><td>經</td><td>十二經如環</td><td>百司日課</td><td>正兵</td><td>十二月將</td></tr>
        <tr><td>時</td><td>四時王脈</td><td>時令施政</td><td>天時</td><td>六甲王</td></tr>
        <tr><td>湖</td><td>奇經八脈</td><td>漕渠常平</td><td>奇兵（正經滿溢）</td><td>八門之外</td></tr>
        <tr><td>窗</td><td>寸口</td><td>政事堂一窗</td><td>斥候一處</td><td>盤之驗</td></tr>
      </table>
      <div class="pt-l">往讀：
        <a href="/#大六壬">大六壬</a><a href="/#奇門遁甲">奇門遁甲</a><a href="/#六爻">六爻</a>
        <a href="/#奇正">奇正</a><a href="/#中書省">中書省</a><a href="/#勢時局">勢時局</a>
        <a href="/#盤譜">盤譜</a><a href="/#武經式盤">武經式盤</a><a href="/#壬遁式盤">壬遁式盤</a>
      </div>`;
    mount.appendChild(tong);
  };
})();
