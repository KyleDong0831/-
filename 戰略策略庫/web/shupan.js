/* 壬遁式盤。閱讀器內建（卡「壬遁式盤」）與獨立頁 shushi-pan.html 共用。
   左：六壬——地盤十二支方定，天盤十二月將真轉（月將加時），外環十二天將。
   右：奇門——地盤九宮洛書，天盤九星、人盤八門、神盤八神，星門各自撥。
   中：六爻六位當一梯（時層）。盤上善不占，盤下式器，盤外太乙虛位。 */
(function () {
  const NS = "http://www.w3.org/2000/svg";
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

  window.buildShuPan = function (mount) {
    mount.innerHTML = "";
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 -40 1540 850");
    svg.setAttribute("class", "pan-svg");
    mount.appendChild(svg);
    const det = document.createElement("div");
    det.className = "pan-det";
    det.innerHTML = "<b>壬遁式盤</b>　勢時局三讀在盤，道器虛三外在緣。按住壬盤直拖、放手停支格；點字開卡；試讀一鍵走月將加時。";
    mount.appendChild(det);

    function el(t, a, p) {
      const e = document.createElementNS(NS, t);
      for (const k in a) e.setAttribute(k, a[k]);
      (p || svg).appendChild(e);
      return e;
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
    /* deg: 0=上（南），順時針為正 */
    function pol(cx, cy, r, deg) {
      const a = (deg - 90) * Math.PI / 180;
      return [cx + r * Math.cos(a), cy + r * Math.sin(a)];
    }

    /* ── 盤上曰道 ── */
    tap(txt(770, -18, "盤上曰道——善為易者不占。術數者，存其機於未萌，及其成功，在人事而已。", { "font-size": 12, fill: FAINT }), "善不占");

    /* ════════ 左：六壬式盤 ════════ */
    const LC = { x: 355, y: 430 };
    const LW = 235;                       /* 地盤半寬 */
    const ZHI = ["午","未","申","酉","戌","亥","子","丑","寅","卯","辰","巳"]; /* 0°起順行 */
    const JIANG = { /* 月將名：支→將 */
      "亥":"登明","子":"神后","丑":"大吉","寅":"功曹","卯":"太沖","辰":"天罡",
      "巳":"太乙","午":"勝光","未":"小吉","申":"傳送","酉":"從魁","戌":"河魁" };
    const TIAN = ["貴人","螣蛇","朱雀","六合","勾陳","青龍","天空","白虎","太常","玄武","太陰","天后"];

    txt(LC.x, 26, "六壬式盤・讀勢", { "font-size": 14, "font-weight": 600, fill: BAND });
    txt(LC.x, 44, "地盤方定・天盤月將轉・天將乘神", { "font-size": 10.5, fill: FAINT });

    /* 地盤方板 */
    el("rect", { x: LC.x - LW, y: LC.y - LW, width: LW * 2, height: LW * 2, fill: "none", stroke: LAN, "stroke-width": 1.6 });
    el("rect", { x: LC.x - LW + 12, y: LC.y - LW + 12, width: LW * 2 - 24, height: LW * 2 - 24, fill: "none", stroke: LAN, "stroke-width": .6, "stroke-dasharray": "3 4" });
    txt(LC.x - LW + 26, LC.y - LW + 30, "地盤", { "font-size": 11, fill: BAND, "font-weight": 600 });
    txt(LC.x + LW - 30, LC.y + LW - 16, "定", { "font-size": 11, fill: FAINT });

    /* 十二支位：等角 30°，射線打方邊 */
    function sqHit(deg) {
      const a = (deg - 90) * Math.PI / 180;
      const c = Math.cos(a), s = Math.sin(a);
      const t = LW / Math.max(Math.abs(c), Math.abs(s));
      return [LC.x + t * c, LC.y + t * s];
    }
    ZHI.forEach((z, i) => {
      const [x, y] = sqHit(i * 30);
      const g = el("g", {});
      el("rect", { x: x - 15, y: y - 14, width: 30, height: 28, fill: PAPER, stroke: BAND, "stroke-width": 1.1, rx: 2 }, g);
      txt(x, y + 5, z, { "font-size": 14, "font-weight": 600 }, g);
      tap(g, "天地盤");
    });
    /* 四隅：天門（戌亥）・地戶（辰巳）・人門（丑寅）・鬼門（未申） */
    [["天門", 135], ["鬼門", 45], ["人門", 225], ["地戶", 315]].forEach(([name, deg]) => {
      const [x, y] = sqHit(deg);
      const ix = x + (LC.x - x) * 0.16, iy = y + (LC.y - y) * 0.16;
      txt(ix, iy + 4, name, { "font-size": 10, fill: FAINT });
    });
    /* 方位小字 */
    txt(LC.x, LC.y - LW - 8, "南", { "font-size": 10, fill: FAINT });
    txt(LC.x, LC.y + LW + 16, "北", { "font-size": 10, fill: FAINT });
    txt(LC.x - LW - 14, LC.y + 4, "東", { "font-size": 10, fill: FAINT });
    txt(LC.x + LW + 14, LC.y + 4, "西", { "font-size": 10, fill: FAINT });

    /* 天盤圓環：十二月將真轉 */
    const RLR = 175;
    const lRen = el("g", {});
    el("circle", { cx: LC.x, cy: LC.y, r: RLR, fill: "none", stroke: LAN, "stroke-width": 1.2 }, lRen);
    el("circle", { cx: LC.x, cy: LC.y, r: RLR - 8, fill: "none", stroke: LAN, "stroke-width": .5, "stroke-dasharray": "2 4" }, lRen);
    /* 天盤上的月將：node i 的支是 ZHI[i]，將名 JIANG[ZHI[i]]；盤轉 rot 度 */
    const lrNodes = [];
    ZHI.forEach((z, i) => {
      const g = el("g", {});
      el("circle", { r: 17, fill: SILK, stroke: BAND, "stroke-width": 1.1 }, g);
      const t1 = txt(0, -1, JIANG[z], { "font-size": 10, "font-weight": 600 }, g);
      const t2 = txt(0, 10, z + "將", { "font-size": 8.5, fill: FAINT }, g);
      tap(g, "天地盤");
      lrNodes.push({ g, home: i * 30 });
      lRen.appendChild(g);
    });
    /* 天盤中心：日干支錨 */
    const lrC = el("g", {});
    el("circle", { cx: LC.x, cy: LC.y, r: 46, fill: PAPER, stroke: BAND, "stroke-width": 1.8 }, lrC);
    txt(LC.x, LC.y - 12, "日幹日支", { "font-size": 13, "font-weight": 600 }, lrC);
    txt(LC.x, LC.y + 6, "四課", { "font-size": 11, fill: BI }, lrC);
    txt(LC.x, LC.y + 22, "三傳", { "font-size": 11, fill: BI }, lrC);
    tap(lrC, "四課");

    /* 十二天將：外環定盤（力的圖譜，貴人起午） */
    const RG = 205;
    const gods = [];
    TIAN.forEach((g2, i) => {
      const deg = i * 30;
      const [x, y] = pol(LC.x, LC.y, RG, deg);
      const t = txt(x, y + 4, g2, { "font-size": 11, fill: g2 === "貴人" ? ZHU : BI, "font-weight": g2 === "貴人" ? 600 : 400 });
      tap(t, "十二天將");
      gods.push(t);
    });
    txt(LC.x, LC.y - RG - 6, "十二天將", { "font-size": 10, fill: BI });

    /* 六壬觀測口：盤頂（午位方向） */
    const gx = LC.x, gy = LC.y - LW - 40;
    const gg = el("g", {});
    el("rect", { x: gx - 40, y: gy - 15, width: 80, height: 28, fill: SILK, stroke: ZHU, "stroke-width": 1.5, rx: 2 }, gg);
    txt(gx, gy + 4, "占時・讀", { "font-size": 13, "font-weight": 600, fill: ZHU }, gg);
    tap(gg, "大六壬");
    el("line", { x1: gx, y1: gy + 15, x2: gx, y2: gy + 40, stroke: ZHU, "stroke-width": 1.4 });

    /* 六壬撥盤：天盤月將 ±30° */
    let rotL = 0;
    function applyL() {
      lrNodes.forEach(n => {
        const [x, y] = pol(LC.x, LC.y, RLR, n.home + rotL);
        n.g.setAttribute("transform", `translate(${x} ${y})`);
      });
      /* 當口：最近 0° 的將 */
      let best = null;
      lrNodes.forEach(n => {
        let d = ((n.home + rotL) % 360 + 360) % 360;
        d = Math.min(d, 360 - d);
        if (!best || d < best.d) best = { d, n };
      });
      const z = ZHI[best.n.home / 30];
      const g = JIANG[z];
      /* 將加於何支：將現在所站的角度 = best 支位 */
      const overDeg = ((best.n.home + rotL) % 360 + 360) % 360;
      const overZhi = ZHI[Math.round(overDeg / 30) % 12];
      readL.innerHTML = "當口｜";
      chip(`${g}（${z}將）加${overZhi}`, "天地盤", readL);
      const sep = document.createElement("span"); sep.textContent = "——將到支，看乘承"; sep.style.color = FAINT; readL.appendChild(sep);
      chip("四課三傳", "四課", readL);
    }

    /* ════════ 中：六爻梯 ════════ */
    const LX = 770;
    txt(LX, 140, "六爻・讀時", { "font-size": 13, "font-weight": 600, fill: BAND });
    txt(LX, 158, "走到第幾爻", { "font-size": 10, fill: FAINT });
    const YAO = [["上爻","亢","戀棧"],["五爻","飛","在田"],["四爻","躍","試深"],["三爻","坎","多凶"],["二爻","見","出潛"],["初爻","潛","勿用"]];
    YAO.forEach(([yn, yn2, hint], i) => {
      const y = 190 + i * 62;
      const g = el("g", {});
      el("rect", { x: LX - 34, y, width: 68, height: 50, fill: i === 0 ? SILK : PAPER, stroke: BAND, "stroke-width": 1.1, rx: 2 }, g);
      txt(LX, y + 19, yn + "・" + yn2, { "font-size": 12.5, "font-weight": 600 }, g);
      txt(LX, y + 36, hint, { "font-size": 9.5, fill: FAINT }, g);
      tap(g, "六爻");
    });
    txt(LX, 590, "初爻衝・上爻戀", { "font-size": 10, fill: FAINT });
    txt(LX, 606, "死的人最多", { "font-size": 10, fill: FAINT });

    /* ════════ 右：奇門盤 ════════ */
    const RC = { x: 1175, y: 430 };
    const CS = 165;                       /* 九宮半寬 */
    txt(RC.x, 26, "奇門盤・讀局", { "font-size": 14, "font-weight": 600, fill: BAND });
    txt(RC.x, 44, "地盤九宮・天盤星、人盤門、神盤神各自撥", { "font-size": 10.5, fill: FAINT });

    /* 九宮格（後天八卦，上南下北左東右西） */
    const PAL = [ /* [宮,卦,方,地盤儀奇（一局）, col,row] */
      ["巽四","巽","東南","辛",0,0], ["離九","離","南","乙",1,0], ["坤二","坤","西南","己",2,0],
      ["震三","震","東","庚",0,1],   ["中五","中","","壬",1,1],   ["兌七","兌","西","丁",2,1],
      ["艮八","艮","東北","丙",0,2], ["坎一","坎","北","戊",1,2], ["乾六","乾","西北","癸",2,2],
    ];
    const cellC = {};   /* 宮序(0..8 外圈順時針序) → cell center */
    /* 外圈順序（離起順時針）：離9 坤2 兌7 乾6 坎1 艮8 震3 巽4 */
    const OUTER = ["離九","坤二","兌七","乾六","坎一","艮八","震三","巽四"];
    PAL.forEach(([gong, gua, fang, stem, col, row]) => {
      const x0 = RC.x - CS + col * (CS * 2 / 3), y0 = RC.y - CS + row * (CS * 2 / 3);
      const w = CS * 2 / 3;
      const g = el("g", {});
      el("rect", { x: x0, y: y0, width: w, height: w, fill: "none", stroke: LAN, "stroke-width": 1.1 }, g);
      if (gong === "中五") {
        txt(x0 + w / 2, y0 + w / 2 - 14, "中五", { "font-size": 13, "font-weight": 600 }, g);
        txt(x0 + w / 2, y0 + w / 2 + 4, "甲遁於此", { "font-size": 10.5, fill: ZHU }, g);
        txt(x0 + w / 2, y0 + w / 2 + 20, "看見的都是儀", { "font-size": 9, fill: FAINT }, g);
        tap(g, "遁甲");
      } else {
        txt(x0 + 26, y0 + 20, gong, { "font-size": 12, "font-weight": 600, fill: BAND }, g);
        txt(x0 + w - 20, y0 + 20, fang, { "font-size": 9.5, fill: FAINT }, g);
        txt(x0 + w - 20, y0 + w - 12, stem, { "font-size": 12, fill: BI }, g);
        txt(x0 + 22, y0 + w - 12, "地盤", { "font-size": 8.5, fill: FAINT }, g);
        tap(g, "九宮");
      }
      cellC[gong] = [x0 + w / 2, y0 + w / 2];
    });
    /* 門/星符號寄放格的中心已由 cellC 記 */

    /* 天盤九星（蓬1坎 任8艮 衝3震 輔4巽 英9離 芮2坤 柱7兌 心6乾，禽寄坤） */
    const STAR_HOME = { "天蓬":"坎一","天任":"艮八","天衝":"震三","天輔":"巽四","天英":"離九","天芮":"坤二","天柱":"兌七","天心":"乾六" };
    /* 人盤八門（休1坎 生8艮 傷3震 杜4巽 景9離 死2坤 驚7兌 開6乾） */
    const DOOR_HOME = { "休門":"坎一","生門":"艮八","傷門":"震三","杜門":"巽四","景門":"離九","死門":"坤二","驚門":"兌七","開門":"乾六" };
    /* 八神：值符起值符星所在，順布 */
    const GOD8 = ["值符","螣蛇","太陰","六合","白虎","玄武","九地","九天"];

    /* 每層一個 shift（格步，順時針+） */
    let shStar = 0, shDoor = 0;
    function shiftPal(home, sh) {
      const i = OUTER.indexOf(home);
      return OUTER[(i + sh + 800) % 8];
    }
    /* 標記層：星（左上）、門（左下）、神（右上角小字） */
    const tokG = el("g", {});
    const starToks = Object.keys(STAR_HOME).map(name => {
      const e = txt(0, 0, name.slice(1), { "font-size": 12, "font-weight": 600, fill: INK }, tokG);
      const u = txt(0, 0, "星", { "font-size": 7.5, fill: FAINT }, tokG);
      tap(e, "九星"); tap(u, "九星");
      return { name, e, u };
    });
    /* 天禽寄坤小字 */
    const qin = txt(0, 0, "禽", { "font-size": 9, fill: FAINT }, tokG);
    tap(qin, "九星");
    const doorToks = Object.keys(DOOR_HOME).map(name => {
      const e = txt(0, 0, name[0], { "font-size": 13, "font-weight": 600, fill: BAND }, tokG);
      tap(e, "八門");
      return { name, e };
    });
    const godToks = GOD8.map(name => {
      const e = txt(0, 0, name, { "font-size": 8.5, fill: name === "值符" ? ZHU : BI, "font-weight": name === "值符" ? 600 : 400 }, tokG);
      tap(e, "八神");
      return { name, e };
    });

    /* 奇門觀測口：盤頂對離宮 */
    const qx = RC.x, qy = RC.y - CS - 40;
    const qg = el("g", {});
    el("rect", { x: qx - 44, y: qy - 15, width: 88, height: 28, fill: SILK, stroke: ZHU, "stroke-width": 1.5, rx: 2 }, qg);
    txt(qx, qy + 4, "離宮・口", { "font-size": 13, "font-weight": 600, fill: ZHU }, qg);
    tap(qg, "奇門遁甲");
    el("line", { x1: qx, y1: qy + 15, x2: qx, y2: qy + 40, stroke: ZHU, "stroke-width": 1.4 });

    function applyQ() {
      /* 星：shiftPal(home, shStar) 落該宮 */
      const w = CS * 2 / 3;
      starToks.forEach(t => {
        const pal = shiftPal(STAR_HOME[t.name], shStar);
        const [cx, cy] = cellC[pal];
        t.e.setAttribute("x", cx - 16); t.e.setAttribute("y", cy - 8);
        t.u.setAttribute("x", cx - 30); t.u.setAttribute("y", cy - 8);
        if (t.name === "天芮") { /* 天禽寄坤：跟芮 */
          qin.setAttribute("x", cx - 2); qin.setAttribute("y", cy - 18);
        }
      });
      doorToks.forEach(t => {
        const pal = shiftPal(DOOR_HOME[t.name], shDoor);
        const [cx, cy] = cellC[pal];
        t.e.setAttribute("x", cx - 16); t.e.setAttribute("y", cy + 24);
      });
      /* 神：值符跟天蓬（一局值符星）所臨宮，順布 */
      const zfPal = shiftPal(STAR_HOME["天蓬"], shStar);
      const zi = OUTER.indexOf(zfPal);
      godToks.forEach((t, i) => {
        const pal = OUTER[(zi + i) % 8];
        const [cx, cy] = cellC[pal];
        t.e.setAttribute("x", cx + w / 2 - 14); t.e.setAttribute("y", cy - w / 2 + 14);
      });
      /* 當口：離宮 occupants */
      const sAt = starToks.find(t => shiftPal(STAR_HOME[t.name], shStar) === "離九");
      const dAt = doorToks.find(t => shiftPal(DOOR_HOME[t.name], shDoor) === "離九");
      const gName = godToks.find((t, i) => OUTER[(zi + i) % 8] === "離九");
      readQ.innerHTML = "當口｜離宮 ";
      chip(sAt ? sAt.name : "—", "九星", readQ);
      const m1 = document.createElement("span"); m1.textContent = "・"; readQ.appendChild(m1);
      chip(dAt ? dAt.name : "—", "八門", readQ);
      const m2 = document.createElement("span"); m2.textContent = "・"; readQ.appendChild(m2);
      chip(gName ? gName.name : "—", "八神", readQ);
      chip(`值符在${zfPal}`, "八神", readQ);
    }

    /* ── 撥盤控件 ── */
    function mkBtn(label) {
      const b = document.createElement("button");
      b.textContent = label;
      b.style.cssText = "font:inherit;padding:2px 12px;border:1px solid #3D6B5A;background:#F3EBD4;color:#2C4A40;cursor:pointer;border-radius:3px;";
      return b;
    }
    function mkRead() {
      const s = document.createElement("span");
      s.style.cssText = "color:#2C4A40;letter-spacing:1px;display:inline-flex;align-items:center;gap:4px;flex-wrap:wrap;";
      return s;
    }
    const ctlL = document.createElement("div");
    ctlL.style.cssText = "display:flex;align-items:center;gap:10px;margin:10px 0 4px;font-size:12px;flex-wrap:wrap;";
    const bl1 = mkBtn("⟲ 逆撥"), bl2 = mkBtn("順撥 ⟳"), bl0 = mkBtn("歸正"), labL = mkBtn("");
    labL.textContent = "六壬"; labL.disabled = true; labL.style.opacity = ".75"; labL.style.cursor = "default";
    const readL = mkRead();
    bl1.onclick = () => { rotL -= 30; applyL(); };
    bl2.onclick = () => { rotL += 30; applyL(); };
    bl0.onclick = () => { rotL = Math.round(rotL / 360) * 360; applyL(); };
    ctlL.appendChild(labL); ctlL.appendChild(bl1); ctlL.appendChild(readL); ctlL.appendChild(bl2); ctlL.appendChild(bl0);
    mount.appendChild(ctlL);

    const ctlQ = document.createElement("div");
    ctlQ.style.cssText = "display:flex;align-items:center;gap:10px;margin:4px 0 10px;font-size:12px;flex-wrap:wrap;";
    const labQ = mkBtn(""); labQ.textContent = "奇門"; labQ.disabled = true; labQ.style.opacity = ".75"; labQ.style.cursor = "default";
    const bq1 = mkBtn("星⟲"), bq2 = mkBtn("星⟳"), bq3 = mkBtn("門⟲"), bq4 = mkBtn("門⟳");
    const readQ = mkRead();
    bq1.onclick = () => { shStar -= 1; applyQ(); };
    bq2.onclick = () => { shStar += 1; applyQ(); };
    bq3.onclick = () => { shDoor -= 1; applyQ(); };
    bq4.onclick = () => { shDoor += 1; applyQ(); };
    [labQ, bq1, bq2, bq3, bq4].forEach(b => ctlQ.appendChild(b));
    ctlQ.appendChild(readQ);
    mount.appendChild(ctlQ);

    applyL(); applyQ();

    /* 拖盤直轉：按住壬盤天環一帶撥，放手就近停支格（三十度） */
    (function () {
      let drag = null;
      function pos(e) {
        const r = svg.getBoundingClientRect();
        const k = 1540 / r.width;
        return [(e.clientX - r.left) * k - LC.x, (e.clientY - r.top) * k - LC.y - 40];
      }
      function angOf(e) { const [x, y] = pos(e); return Math.atan2(y, x) * 180 / Math.PI + 90; }
      svg.addEventListener("pointerdown", e => {
        const [x, y] = pos(e), rr = Math.hypot(x, y);
        if (rr < RLR - 45 || rr > RLR + 55) return;
        drag = { a0: angOf(e), r0: rotL, moved: false };
        svg.setPointerCapture(e.pointerId);
      });
      svg.addEventListener("pointermove", e => {
        if (!drag) return;
        const da = angOf(e) - drag.a0;
        if (Math.abs(da) > 2) drag.moved = true;
        if (drag.moved) { rotL = drag.r0 + da; applyL(); }
      });
      function up() {
        if (!drag) return;
        if (drag.moved) { svg.__dragged = true; rotL = Math.round(rotL / 30) * 30; applyL(); }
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
      if (e.key === "ArrowLeft") { rotL -= 30; applyL(); e.preventDefault(); e.stopPropagation(); }
      if (e.key === "ArrowRight") { rotL += 30; applyL(); e.preventDefault(); e.stopPropagation(); }
    });

    /* ── 試讀：月將加時——亥將登明加占時，看乘承怎麼變 ── */
    const SHI = [
      { lab: "定盤", t: "地盤千載不動。正月雨水後，亥將登明值月——將就是當令之支。", run: () => { rotL = 0; applyL(); }, ids: ["天地盤", "大六壬"] },
      { lab: "加卯", t: "占時卯——撥天盤，亥將登明壓上地盤卯位。月將加時，天地盤成。", run: () => { rotL = 120; applyL(); }, ids: ["天地盤", "四課"] },
      { lab: "加午", t: "換占時午——亥將加午。同一個將，時一換，乘承全變。", run: () => { rotL = -150; applyL(); }, ids: ["四課", "三傳"] },
      { lab: "帶神", t: "奇門這面：星盤順撥兩格——值符帶八神跟星走，門自走。", run: () => { shStar += 2; applyQ(); }, ids: ["九星", "八神", "遁甲"] },
      { lab: "讀時", t: "中梯讀時：事走到第幾爻。盤上善不占——存其機於未萌而已。", run: () => {}, ids: ["六爻", "善不占", "勢時局"] },
    ];
    const shi = document.createElement("div");
    shi.className = "pan-shi";
    const shiLab = document.createElement("span");
    shiLab.className = "pan-shi-lab"; shiLab.textContent = "試讀・月將加時";
    shi.appendChild(shiLab);
    const shiCap = document.createElement("div");
    shiCap.className = "pan-shi-cap";
    const shiBtns = SHI.map((s, i) => {
      const b = document.createElement("button");
      b.type = "button"; b.className = "pan-chip"; b.textContent = s.lab;
      b.onclick = () => shiGo(i);
      shi.appendChild(b);
      return b;
    });
    function shiGo(i) {
      shiBtns.forEach((b, j) => b.classList.toggle("on", j === i));
      SHI[i].run();
      shiCap.innerHTML = "";
      const t = document.createElement("span");
      t.textContent = `${i + 1}／${SHI.length}　${SHI[i].t}`;
      shiCap.appendChild(t);
      (SHI[i].ids || []).forEach(id => chip(id, id, shiCap));
    }
    mount.appendChild(shi);
    mount.appendChild(shiCap);

    /* ── 盤下曰器・盤外虛位 ── */
    txt(80, 780, "盤下曰器", { "font-size": 11, fill: FAINT, "text-anchor": "start" });
    tap(txt(80, 800, "雷擊棗木・珊瑚珠・十二籌――式是官器，不是太歲頭上動土的土偶", { "font-size": 11, fill: FAINT, "text-anchor": "start" }), "壬遁式盤");
    txt(980, 780, "盤外虛位", { "font-size": 11, fill: FAINT, "text-anchor": "start" });
    tap(txt(980, 800, "太乙・明天道・書亡於庫・虛位", { "font-size": 11, fill: FAINT, "text-anchor": "start" }), "太乙");
    tap(txt(1260, 800, "孤虛・尉繚子之戒", { "font-size": 11, fill: FAINT, "text-anchor": "start" }), "孤虛");

    /* ── 通欄 ── */
    const tong = document.createElement("div");
    tong.className = "pan-tong";
    tong.innerHTML = `
      <div class="pt-h">通　壬遁一櫃，四種讀法</div>
      <table class="pt-t">
        <tr><th>盤上</th><th>兵 · 原讀</th><th>政 · 決策</th><th>商 · 競逐</th><th>己 · 判斷</th></tr>
        <tr><td>道・盤上</td><td>術數存機於未萌</td><td>存其機</td><td>留可選項</td><td>善不占</td></tr>
        <tr><td>六壬・左</td><td>月將加時・四課三傳</td><td>底盤對得上意圖嗎</td><td>我的位置×當令的勢</td><td>我跟事各讀陰陽兩面</td></tr>
        <tr><td>六爻・中</td><td>六位進退</td><td>任期段落</td><td>產品週期</td><td>走到第幾爻</td></tr>
        <tr><td>奇門・右</td><td>八門九星・甲遁</td><td>路徑與掩體</td><td>開口在哪・誰是替身</td><td>主客先後</td></tr>
        <tr><td>器・盤下</td><td>式是官器</td><td>制度化的決策儀</td><td>分析框架</td><td>思考工具</td></tr>
        <tr><td>虛・盤外</td><td>太乙國運・孤虛之戒</td><td>量不了的層級</td><td>市場之上還有大氣候</td><td>工具不是判官</td></tr>
      </table>
      <div class="pt-l">往讀：
        <a href="/#大六壬">大六壬</a><a href="/#天地盤">天地盤</a><a href="/#四課">四課</a>
        <a href="/#三傳">三傳</a><a href="/#十二天將">十二天將</a><a href="/#課體">課體</a>
        <a href="/#類神">類神</a><a href="/#空亡">空亡</a><a href="/#奇門遁甲">奇門遁甲</a>
        <a href="/#遁甲">遁甲</a><a href="/#九宮">九宮</a><a href="/#八門">八門</a>
        <a href="/#九星">九星</a><a href="/#八神">八神</a><a href="/#三奇六儀">三奇六儀</a>
        <a href="/#陰陽遁">陰陽遁</a><a href="/#九遁">九遁</a><a href="/#主客">主客</a>
        <a href="/#三勝五不擊">三勝五不擊</a><a href="/#六爻">六爻</a><a href="/#六親">六親</a>
        <a href="/#世應">世應</a><a href="/#善不占">善不占</a><a href="/#太乙">太乙</a>
        <a href="/#孤虛">孤虛</a><a href="/#勢時局">勢時局</a><a href="/#盤譜">盤譜</a>
        <a href="/#虛乘">虛乘</a><a href="/#難經式盤">難經式盤</a><a href="/#武經式盤">武經式盤</a>
      </div>`;
    mount.appendChild(tong);
  };
})();
