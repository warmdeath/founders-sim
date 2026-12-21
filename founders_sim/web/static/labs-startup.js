/* Concept labs: startup and money. See labs-core.js for the toolbox (L). */
"use strict";

/* ---------- the leaky bucket: customers(t+1) = customers + new - churn × customers ---------- */
LAB("bucket", (L) => {
  let c = 0, month = 0, drops = [], leaks = [], tap = 0, hole = 0;
  const ceiling = () => L.v.fresh / (L.v.churn / 100);
  const paint = L.canvas(330, (g, W, H) => {
    const bw = Math.min(280, W * 0.62), bx = W / 2 - bw / 2, top = 74, bot = H - 58, slope = 26;
    const max = Math.max(ceiling() * 1.25, c * 1.05, 50), level = bot - (c / max) * (bot - top), lineY = bot - (ceiling() / max) * (bot - top);
    const inset = (y) => ((y - top) / (bot - top)) * slope;
    // tap and falling drops
    g.fillStyle = cssVar("--muted"); g.fillRect(W / 2 - 46, 14, 54, 12); g.fillRect(W / 2 - 6, 14, 14, 24);
    g.fillStyle = cssVar("--s1");
    drops.forEach((d) => { g.beginPath(); g.arc(W / 2 + 1 + d.x, 40 + d.y * (level - 40), 4, 0, 7); g.fill(); });
    // water
    g.globalAlpha = 0.85; g.beginPath(); g.moveTo(bx + inset(level), level);
    const wave = calmMotion() ? 0 : 2.5;
    for (let i = 0; i <= 20; i++) g.lineTo(bx + inset(level) + (i / 20) * (bw - 2 * inset(level)), level + Math.sin(i * 0.9 + month * 6) * wave);
    g.lineTo(bx + bw - slope, bot); g.lineTo(bx + slope, bot); g.closePath(); g.fill(); g.globalAlpha = 1;
    // the bucket and its holes: more churn, more and bigger holes
    g.strokeStyle = cssVar("--text"); g.lineWidth = 3; g.beginPath(); g.moveTo(bx, top); g.lineTo(bx + slope, bot); g.lineTo(bx + bw - slope, bot); g.lineTo(bx + bw, top); g.stroke();
    const holes = Math.min(7, 1 + Math.floor(L.v.churn / 4)), gap = (bw - 2 * slope) / (holes + 1), size = 3 + L.v.churn / 6;
    for (let i = 1; i <= holes; i++) { g.fillStyle = cssVar("--panel"); g.fillRect(bx + slope + gap * i - size, bot - 3, size * 2, 6); }
    g.fillStyle = cssVar("--s2");
    leaks.forEach((d) => { g.beginPath(); g.arc(bx + slope + gap * (1 + (d.h % holes)), bot + 5 + d.y * 46, 3.5, 0, 7); g.fill(); });
    // the ceiling
    g.setLineDash([6, 5]); g.strokeStyle = cssVar("--text"); g.lineWidth = 1.5; g.beginPath(); g.moveTo(bx - 8, lineY); g.lineTo(bx + bw + 8, lineY); g.stroke(); g.setLineDash([]);
    g.fillStyle = cssVar("--text"); g.textAlign = "left"; g.fillText(`ceiling ${num(ceiling())}`, bx + bw - 84, lineY - 11);
    g.textAlign = "center"; g.font = "700 22px " + cssVar("--sans"); g.fillStyle = "#fff"; g.strokeStyle = "rgba(0,0,0,.55)"; g.lineWidth = 4;
    const ty = Math.min(bot - 18, level + 26); g.strokeText(num(c), W / 2, ty); g.fillText(num(c), W / 2, ty);
  });
  L.controls([{ id: "fresh", label: "New customers per month", min: 5, max: 150, value: 40 },
    { id: "churn", label: "Churn per month", min: 1, max: 30, step: 0.5, value: 10, fmt: (x) => x + "%" }]);
  L.button("Empty the bucket", () => { c = 0; month = 0; L.redraw(); });
  L.useMine((s) => {
    const h = s.history.slice(-4), fresh = h.length ? (h.reduce((a, w) => a + w.new, 0) / h.length) * 4.33 : 0;
    L.set({ fresh: clamp(Math.round(fresh), 5, 150), churn: clamp(s.kpi.churn * 100, 1, 30) }); c = s.kpi.customers; month = 0; L.redraw();
  });
  L.loop((dt) => {
    const m = dt * 1.6;                                        // 1.6 months per second
    month += m; c = Math.max(0, c + m * (L.v.fresh - c * (L.v.churn / 100)));
    tap += dt * Math.min(30, L.v.fresh / 4); hole += dt * Math.min(30, (c * L.v.churn) / 400);
    while (tap > 1) { drops.push({ x: Math.random() * 6 - 3, y: 0 }); tap--; }
    while (hole > 1) { leaks.push({ h: Math.floor(Math.random() * 99), y: 0 }); hole--; }
    drops.forEach((d) => (d.y += dt * 2.4)); drops = drops.filter((d) => d.y < 1);
    leaks.forEach((d) => (d.y += dt * 2)); leaks = leaks.filter((d) => d.y < 1);
    paint();
    const out = c * (L.v.churn / 100), full = c > ceiling() * 0.97;
    L.say(`<div class="lab-big">Month ${Math.floor(month)}</div><p><i class="dot s1"></i> in: <b>+${num(L.v.fresh)}</b> a month<br><i class="dot s2"></i> out: <b>-${num(out)}</b> a month</p>
      <p>${full ? "<b>Full.</b> The holes lose as much as the tap adds. More months won't help." : c > ceiling() * 1.03 ? "Above the ceiling, so the bucket is <b>draining</b>." : "Still filling, but slower every month."}</p><p class="small muted">ceiling = new / churn = ${num(L.v.fresh)} / ${L.v.churn}%</p>`);
    L.check(L.v.fresh <= 40 && ceiling() >= 800);
  });
});

/* ---------- the funnel: every step multiplies ---------- */
LAB("funnel", (L) => {
  const names = ["Visitors", "Sign up", "Really try it", "Pay"];
  let dots = [], spawn = 0;
  const rates = () => [L.v.a / 100, L.v.b / 100, L.v.c / 100];
  const count = () => rates().reduce((acc, r) => [...acc, acc[acc.length - 1] * r], [1000]);
  const paint = L.canvas(340, (g, W, H) => {
    const cx = W / 2, rowH = (H - 40) / 4, w = (y) => 34 + (W * 0.42 - 34) * (1 - clamp(y / 4, 0, 1)) ** 1.4;
    g.fillStyle = cssVar("--panel-2"); g.beginPath(); g.moveTo(cx - w(0), 10);
    for (let i = 0; i <= 40; i++) g.lineTo(cx - w(i / 10), 10 + (i / 10) * rowH);
    for (let i = 40; i >= 0; i--) g.lineTo(cx + w(i / 10), 10 + (i / 10) * rowH);
    g.fill();
    dots.forEach((d) => {
      const lost = d.y > d.exit, over = lost ? d.y - d.exit : 0;
      const x = lost ? cx + d.side * (w(d.exit) + over * 90) : cx + d.x * w(d.y) * 0.85;
      g.globalAlpha = lost ? Math.max(0, 1 - over * 1.6) : 1;
      g.fillStyle = cssVar(d.exit > 4 ? "--s3" : lost ? "--s2" : "--s1");
      g.beginPath(); g.arc(x, 10 + (lost ? d.exit + over * 0.7 : d.y) * rowH, d.exit > 4 ? 5 : 3.5, 0, 7); g.fill();
    });
    g.globalAlpha = 1; g.textAlign = "center";
    count().forEach((n, i) => {
      const y = 10 + rowH * (i + 0.42);
      g.font = "700 17px " + cssVar("--sans"); g.lineWidth = 4; g.strokeStyle = cssVar("--panel-2"); g.fillStyle = cssVar("--text");
      const t = num(n, n < 10 ? 1 : 0); g.strokeText(t, cx, y); g.fillText(t, cx, y);
      g.font = "12px " + cssVar("--sans"); g.strokeText(names[i], cx, y + 18); g.fillText(names[i], cx, y + 18);
    });
  });
  const p = (x) => x + "%";
  L.controls([{ id: "a", label: "Visitors who sign up", min: 1, max: 30, value: 5, fmt: p }, { id: "b", label: "Sign-ups who really try it", min: 5, max: 90, value: 40, fmt: p },
    { id: "c", label: "Triers who pay", min: 2, max: 60, value: 25, fmt: p }]);
  L.loop((dt) => {
    spawn += dt * 46;
    while (spawn > 1) {
      spawn--; let exit = 1;
      for (const r of rates()) { if (Math.random() < r) exit++; else break; }
      dots.push({ x: Math.random() * 2 - 1, y: 0, exit: exit > 3 ? 9 : exit - 0.1, side: Math.random() < 0.5 ? -1 : 1 });
    }
    dots.forEach((d) => (d.y += dt * 0.95)); dots = dots.filter((d) => d.y < Math.min(4, d.exit + 0.7));
    paint();
    const n = count(), paid = n[3];
    L.say(`<div class="lab-big">${num(paid, 1)} customers</div><p>from 1,000 visitors: 1,000 × ${L.v.a}% × ${L.v.b}% × ${L.v.c}%</p>
      <p><i class="dot s3"></i> pays &nbsp; <i class="dot s2"></i> gives up</p><p>If visitors cost €1 each, one customer costs you <b>${paid > 0 ? eur(1000 / paid) : "∞"}</b>. That is your CAC.</p>`);
    L.check(paid >= 30);
  });
});

/* ---------- CAC payback: the hole each customer digs ---------- */
LAB("payback", (L) => {
  const chart = L.chart({ xLabel: "months since you won the customer", fmtY: eur });
  let shown = 24;
  L.controls([{ id: "cac", label: "Cost to win one customer (CAC)", min: 10, max: 600, step: 10, value: 120, fmt: eur }, { id: "price", label: "Price per month", min: 5, max: 200, value: 25, fmt: eur },
    { id: "margin", label: "Gross margin", min: 20, max: 95, step: 5, value: 80, fmt: (x) => x + "%" }, { id: "churn", label: "Churn per month", min: 1, max: 25, step: 0.5, value: 8, fmt: (x) => x + "%" }]);
  L.useMine((s) => L.set({ cac: clamp(s.kpi.cac || 120, 10, 600), price: clamp(s.kpi.customers ? s.kpi.mrr / s.kpi.customers : s.game.price, 5, 200), margin: clamp(s.kpi.margin * 100, 20, 95), churn: clamp(s.kpi.churn * 100, 1, 25) }));
  const draw = () => {
    const { cac, price, margin } = L.v, ch = L.v.churn / 100, gp = (price * margin) / 100;
    const earned = (t) => (gp * (1 - (1 - ch) ** t)) / ch;       // some customers are already gone, so each month brings a little less
    const pts = Array.from({ length: 37 }, (_, t) => [t, earned(t) - cac]).slice(0, Math.max(2, Math.ceil(shown) + 1));
    const real = pts.length < 37 ? null : pts.find((q) => q[1] >= 0), ltv = gp / ch, ratio = ltv / cac, simple = cac / gp;
    chart({ series: [{ name: "money back so far, per customer", slot: 1, pts }], marks: [{ x: 0, y: -cac, text: `you spend ${eur(cac)}` }, ...(real ? [{ x: real[0], y: real[1], text: `paid back: month ${real[0]}` }] : [])] });
    L.say(`<div class="lab-big">LTV:CAC ${num(ratio, 1)}</div><p>Gross profit per month: <b>${eur(gp)}</b><br>Lifetime value: ${eur(gp)} / ${L.v.churn}% = <b>${eur(ltv)}</b><br>Payback, simple formula: <b>${num(simple, 1)} months</b></p>
      <p>${ratio < 1 ? "You lose money on every customer. Growing makes it worse." : ratio < 3 ? "It works, but with little room. 3 or more is the usual target." : simple > 12 ? "A good ratio, but you wait more than a year for the money. Growth will need outside cash." : "Healthy: worth it, and the money comes back in time."}</p>
      <p class="small muted">The curve bends because some customers leave before paying you back.</p>`);
    L.check(ratio >= 3 && simple <= 12);
  };
  shown = calmMotion() ? 36 : 1;
  L.redraw = () => { shown = 36; draw(); };
  (async () => { while (shown < 36) { draw(); if (!(await L.wait(35))) return; shown += 1; } draw(); })();
});

/* ---------- price: profit is an area ---------- */
LAB("price", (L) => {
  const paint = L.canvas(330, (g, W, H) => {
    const { rise, lost } = L.v, cost = 100 - L.v.margin, bx = 52, by = H - 44, sw = (W - 80) / 1.0, sh = (H - 80) / 160;
    const box = (n, price, color, dashed) => {
      const w = sw * n, y = by - price * sh, h = (price - cost) * sh;
      if (dashed) { g.setLineDash([6, 5]); g.strokeStyle = cssVar("--text"); g.lineWidth = 2; g.strokeRect(bx, y, w, h); g.setLineDash([]); return; }
      g.fillStyle = cssVar("--panel-2"); g.fillRect(bx, by - cost * sh, w, cost * sh);
      g.fillStyle = cssVar(color); g.globalAlpha = 0.85; if (h > 0) g.fillRect(bx, y, w, h); g.globalAlpha = 1;
    };
    box(1 - lost / 100, 100 + rise, "--s1"); box(1, 100, "", true);
    g.strokeStyle = cssVar("--muted"); g.lineWidth = 1; g.beginPath(); g.moveTo(bx, 16); g.lineTo(bx, by); g.lineTo(W - 16, by); g.stroke();
    g.fillStyle = cssVar("--text"); g.textAlign = "center"; g.fillText("customers →", bx + sw / 2, by + 28);
    g.textAlign = "left"; g.fillText(`${num(100 - lost)} of 100 stay`, bx + 4, by + 12);
    if (cost * sh > 16) g.fillText("your costs", bx + 8, by - (cost * sh) / 2);
    g.save(); g.translate(20, by - 60); g.rotate(-Math.PI / 2); g.fillText("price →", 0, 0); g.restore();
    g.textAlign = "right"; g.fillText("dashed = before", W - 20, 14);
  });
  L.controls([{ id: "rise", label: "Price change", min: -40, max: 60, value: 25, fmt: (x) => (x > 0 ? "+" : "") + x + "%" }, { id: "lost", label: "Customers you lose because of it", min: 0, max: 60, value: 10, fmt: (x) => x + "%" },
    { id: "margin", label: "Gross margin before", min: 20, max: 100, step: 5, value: 80, fmt: (x) => x + "%" }]);
  L.useMine((s) => L.set({ margin: clamp(Math.round((s.kpi.margin * 100) / 5) * 5, 20, 100) }));
  L.redraw = () => {
    paint();
    const { rise, lost, margin } = L.v, before = margin, after = (1 - lost / 100) * (margin + rise), diff = after / before - 1, be = rise / (margin + rise);
    L.say(`<div class="lab-big ${Math.abs(diff) < 0.005 ? "" : diff > 0 ? "good" : "bad"}">${Math.abs(diff) < 0.005 ? "No change" : (diff > 0 ? "▲ +" : "▼ ") + num(diff * 100) + "% gross profit"}</div>
      <p>${rise > 0 ? `You can lose up to <b>${num(be * 100, 1)}%</b> of customers before this rise hurts.` : rise < 0 ? (margin + rise <= 0 ? "At this price every sale loses money." : `This discount only pays off if you win <b>${num((margin / (margin + rise) - 1) * 100)}% more</b> customers.`) : "Move the price."}</p>
      <p class="small muted">break-even loss = rise / (margin + rise)</p><p class="small muted">The blue area is what you keep. Compare it with the dashed one.</p>`);
    L.check(margin === 80 && rise > 0 && lost === 20 && Math.abs(diff) < 0.005);
  };
  L.redraw();
});

/* ---------- runway: default alive or default dead ---------- */
LAB("runway", (L) => {
  const chart = L.chart({ xLabel: "month", fmtY: eur, height: 290 });
  let at = 0, run = 0;
  const path = () => {
    let cash = L.v.cash, rev = L.v.rev; const pts = [[0, cash]]; let profit = rev >= L.v.costs ? 0 : null, dead = null;
    for (let m = 1; m <= 36; m++) {
      cash += rev - L.v.costs; rev *= 1 + L.v.growth / 100;
      if (profit === null && rev >= L.v.costs) profit = m;
      pts.push([m, Math.max(0, cash)]);
      if (cash <= 0) { dead = m; break; }
    }
    return { pts, profit, dead };
  };
  const draw = () => {
    const { pts, profit, dead } = path(), i = Math.min(pts.length - 1, Math.floor(at)), burn = L.v.costs - L.v.rev;
    const low = pts.reduce((a, b) => (b[1] < a[1] ? b : a)), done = i >= pts.length - 1;
    const flat = burn > 0 ? L.v.cash / burn : Infinity, line = [];
    for (let m = 0; m <= Math.min(36, Math.ceil(flat)); m++) line.push([m, Math.max(0, L.v.cash - burn * m)]);
    if (line.length < 2) line.push([1, L.v.cash]);
    chart({ series: [{ name: "cash if revenue keeps growing", slot: 1, pts }, ...(burn > 0 ? [{ name: "cash if nothing changes", slot: 2, pts: line, dash: true }] : [])],
      icon: { x: pts[i][0], y: pts[i][1], text: done && dead ? "💥" : "🛩️" }, marks: done && !dead && low[0] > 0 ? [{ x: low[0], y: low[1], text: `lowest point ${eur(low[1])}` }] : [] });
    L.say(`<div class="lab-big ${dead ? "bad" : "good"}">${dead ? "✗ Default dead" : "✔ Default alive"}</div><p>Net burn today: <b>${burn > 0 ? eur(burn) : "none"}</b> a month<br>Simple runway (cash / burn): <b>${flat === Infinity ? "∞" : num(flat, 1) + " months"}</b></p>
      <p>${dead ? `The cash ends in <b>month ${dead}</b>${profit && profit < dead + 1 ? "" : ", before revenue covers the costs"}. Start raising or cutting at least 6 months earlier.` : profit === null ? "You don't break even in 3 years, but the cash lasts." : `Revenue covers costs from <b>month ${profit}</b>, and you never drop below ${eur(low[1])}.`}</p>`);
    L.check(!dead && L.v.growth === 5 && L.v.cash === 30000 && L.v.rev === 1000);
  };
  const fly = async () => {
    const me = ++run; at = 0;
    while (at < path().pts.length - 1) { draw(); if (!(await L.wait(70)) || me !== run) return; at += 1; }
    draw();
  };
  L.controls([{ id: "cash", label: "Cash in the bank", min: 5000, max: 200000, step: 1000, value: 30000, fmt: eur }, { id: "costs", label: "Costs per month", min: 500, max: 20000, step: 100, value: 3000, fmt: eur },
    { id: "rev", label: "Revenue per month", min: 0, max: 20000, step: 100, value: 1000, fmt: eur }, { id: "growth", label: "Revenue growth per month", min: 0, max: 30, value: 10, fmt: (x) => x + "%" }]);
  L.button("Fly again", fly);
  L.useMine((s) => { L.set({ cash: clamp(s.game.cash, 5000, 200000), rev: clamp(s.kpi.mrr, 0, 20000), costs: clamp(s.kpi.mrr + s.kpi.burn, 500, 20000), growth: clamp(Math.round(s.kpi.growth * 100), 0, 30) }); fly(); });
  L.redraw = () => { run++; at = 99; draw(); };
  fly();
});

/* ---------- dilution: the pizza ---------- */
LAB("dilution", (L) => {
  const START = [{ name: "You", share: 1, color: "--s1" }], COLORS = ["--s2", "--s3", "--s4"], NAMES = ["Pre-seed", "Seed", "Series A"];
  let who = START.map((x) => ({ ...x })), value = 0, rounds = 0, shown = null;
  const paint = L.canvas(330, (g, W, H) => {
    const r = clamp(58 + 21 * Math.log10(1 + value / 5e5) * 2, 58, H / 2 - 14), cx = W / 2, cy = H / 2;
    let a = -Math.PI / 2;
    (shown || who).forEach((h) => {
      const b = a + h.share * 2 * Math.PI, mid = (a + b) / 2, out = h.name === "You" && who.length > 1 ? 6 : 0;
      g.fillStyle = cssVar(h.color); g.beginPath(); g.moveTo(cx + Math.cos(mid) * out, cy + Math.sin(mid) * out); g.arc(cx + Math.cos(mid) * out, cy + Math.sin(mid) * out, r, a, b); g.closePath(); g.fill();
      g.strokeStyle = cssVar("--panel"); g.lineWidth = 2; if (who.length > 1) g.stroke();
      if (h.share > 0.05) {
        const x = cx + Math.cos(mid) * r * (who.length > 1 ? 0.64 : 0), y = cy + Math.sin(mid) * r * (who.length > 1 ? 0.64 : 0);
        g.textAlign = "center"; g.fillStyle = "#fff"; g.strokeStyle = "rgba(0,0,0,.6)"; g.lineWidth = 3; g.font = "700 14px " + cssVar("--sans");
        g.strokeText(num(h.share * 100, 1) + "%", x, y); g.fillText(num(h.share * 100, 1) + "%", x, y);
      }
      a = b;
    });
  });
  const text = () => {
    const me = who[0].share;
    L.say(`<div class="lab-big">You own ${num(me * 100, 1)}%</div><p>Company value: <b>${value ? eur(value) : "nobody has set a price yet"}</b>${value ? `<br>Your slice, on paper: <b>${eur(value * me)}</b>` : ""}</p>
      <table class="small"><tbody>${who.map((h) => `<tr><td><i class="dot" style="background:var(${h.color})"></i> ${h.name}</td><td class="num">${num(h.share * 100, 1)}%</td></tr>`).join("")}</tbody></table>
      ${rounds < 3 ? `<p class="small muted">Next round: selling ${num((L.v.raise / (L.v.pre + L.v.raise)) * 100, 1)}% = raise / (pre-money + raise)</p>` : "<p class='small muted'>Three rounds done. Start over to try another path.</p>"}`);
  };
  const raise = async () => {
    if (rounds >= 3) return;
    const old = who.map((h) => ({ ...h })), sold = L.v.raise / (L.v.pre + L.v.raise);
    const pool = L.v.pool ? Math.min(0.1, 1 - sold - 0.05) : 0;      // a new 10% pool, taken from the OLD owners (it's counted in the pre-money)
    who.forEach((h) => (h.share *= 1 - sold - pool));
    if (pool) { const p = who.find((h) => h.name === "Option pool"); if (p) p.share += pool; else who.push({ name: "Option pool", share: pool, color: "--muted" }); }
    who.push({ name: `${NAMES[rounds]} investors`, share: sold, color: COLORS[rounds] });
    value = L.v.pre + L.v.raise; rounds++; b.disabled = rounds >= 3; b.textContent = rounds < 3 ? `Close the ${NAMES[rounds]} round` : "Three rounds closed";
    const goal = who.map((h) => ({ ...h }));
    for (let t = 0.1; t < 1; t += 0.1) {
      shown = goal.map((h) => ({ ...h, share: h.share * t + ((old.find((o) => o.name === h.name) || { share: 0 }).share) * (1 - t) }));
      paint(); if (!(await L.wait(35))) return;
    }
    shown = null; L.check(rounds === 3 && who[0].share > 0.55);
    if (rounds < 3) L.set({ raise: [300000, 1500000, 5000000][rounds], pre: [2700000, 7000000, 25000000][rounds] });
    L.redraw();
  };
  L.controls([{ id: "raise", label: "Money you raise", min: 100000, max: 8000000, step: 50000, value: 300000, fmt: eur }, { id: "pre", label: "Pre-money valuation", min: 500000, max: 40000000, step: 100000, value: 2700000, fmt: eur },
    { id: "pool", type: "check", label: "Investors ask for a new 10% option pool", value: true }]);
  const b = L.button("Close the Pre-seed round", raise, "primary");
  L.button("Start over", () => { who = START.map((x) => ({ ...x })); value = 0; rounds = 0; b.disabled = false; b.textContent = "Close the Pre-seed round"; L.set({ raise: 300000, pre: 2700000 }); });
  L.redraw = () => { paint(); text(); };
  L.redraw();
});

/* ---------- the exit waterfall ---------- */
LAB("waterfall", (L) => {
  const split = (price) => {
    const { debt, inv, own, mult, part } = L.v, s = own / 100, lenders = Math.min(price, debt), left = price - lenders, pref = Math.min(left, inv * mult);
    // participating: preference AND a share of the rest. Non-participating: whichever is worth more
    const investors = part ? pref + s * (left - pref) : Math.max(pref, s * left);
    return { lenders, investors, founders: left - investors, converts: !part && s * left > pref };
  };
  const tanks = L.div("lab-tanks", ["Lenders", "Investors", "Founders & team"].map((n, i) => `<div class="tank"><div class="tank-name">${n}</div><div class="tank-box"><i class="s${[3, 2, 1][i]}bg"></i></div><b></b></div>`).join(`<span class="tank-arrow">→</span>`));
  const chart = L.chart({ xLabel: "sale price", fmtX: eur, fmtY: eur, height: 220 });
  L.controls([{ id: "price", label: "Sale price", min: 0, max: 20000000, step: 100000, value: 2000000, fmt: eur }, { id: "inv", label: "Investors put in", min: 100000, max: 5000000, step: 100000, value: 2000000, fmt: eur },
    { id: "own", label: "Investors own", min: 5, max: 60, value: 20, fmt: (x) => x + "%" }, { id: "mult", label: "Liquidation preference", min: 1, max: 3, step: 0.5, value: 1, fmt: (x) => x + "x" }, { id: "debt", label: "Loans to repay", min: 0, max: 3000000, step: 100000, value: 0, fmt: eur },
    { id: "part", type: "check", label: "Participating (the investors are paid twice)", value: false }]);
  L.redraw = () => {
    const r = split(L.v.price), all = [r.lenders, r.investors, r.founders];
    tanks.querySelectorAll(".tank").forEach((t, i) => { t.querySelector("i").style.height = (L.v.price ? (all[i] / L.v.price) * 100 : 0) + "%"; t.querySelector(":scope > b").textContent = eur(all[i]); });
    const xs = Array.from({ length: 101 }, (_, i) => i * 200000), line = (k) => xs.map((x) => [x, split(x)[k]]);
    chart({ series: [{ name: "founders & team get", slot: 1, pts: line("founders") }, { name: "investors get", slot: 2, pts: line("investors") }], marks: [{ x: L.v.price, y: r.founders, text: `you: ${eur(r.founders)}` }] });
    const paper = 100 - L.v.own, real = L.v.price ? (r.founders / L.v.price) * 100 : 0;
    L.say(`<div class="lab-big">You get ${eur(r.founders)}</div><p>The cap table says ${paper}%. You really receive <b>${num(real)}%</b> of the price.</p>
      <p>${L.v.part ? "The investors take their money back <b>and</b> their share of the rest." : r.converts ? "The sale is big enough: the investors give up the preference and take their percentage." : "The investors take their money back, because it's worth more than their percentage."}</p>
      <p class="small muted">Order: loans → preference → everybody by shares.</p>`);
    L.check(L.v.price >= 5e6 && r.founders < 1e6);
  };
  L.redraw();
});

/* ---------- VC power law: simulated funds ---------- */
LAB("powerlaw", (L) => {
  // [share of companies, lowest multiple, highest multiple]: illustrative odds
  const ODDS = [[0.52, 0, 0], [0.24, 0.2, 1], [0.14, 1, 3], [0.065, 3, 10], [0.03, 10, 50], [0.005, 50, 150]];
  const pick = () => { let r = Math.random(); for (const [p, a, b] of ODDS) { if (r < p) return a === 0 ? 0 : a * (b / a) ** Math.random(); r -= p; } return 0; };
  let fund = [], funds = 0, good = 0, grow = 1;
  const total = (f) => f.reduce((a, x) => a + x, 0) / f.length;
  const paint = L.canvas(300, (g, W, H) => {
    const best = Math.max(...fund), sum = fund.reduce((a, x) => a + x, 0);
    const scale = Math.min((H * 0.44) / Math.sqrt(best || 1), Math.sqrt((W * H * 0.42) / (Math.PI * (sum || 1))), 26);
    const placed = [];
    [...fund].sort((a, b) => b - a).forEach((x) => {        // biggest in the middle, the others spiral out until they fit
      const full = Math.max(4, Math.sqrt(x) * scale); let px = W / 2, py = H / 2;
      for (let a = 0; a < 400; a += 0.35) {
        px = W / 2 + Math.cos(a) * a * 1.9 * (W / H) * 0.6; py = H / 2 + Math.sin(a) * a * 1.5;
        if (px > full + 1 && px < W - full - 1 && py > full + 1 && py < H - full - 1 && placed.every((q) => Math.hypot(q[0] - px, q[1] - py) > q[2] + full + 2)) break;
      }
      placed.push([px, py, full]); const r = full * grow;
      g.beginPath(); g.arc(px, py, r, 0, 7);
      g.fillStyle = cssVar(x === best && x > 1 ? "--s2" : x < 1 ? "--muted" : "--s1"); g.globalAlpha = x < 1 ? 0.45 : 0.88; g.fill(); g.globalAlpha = 1;
      g.strokeStyle = cssVar("--panel"); g.lineWidth = 2; g.stroke();
      if (r > 17) { g.textAlign = "center"; g.fillStyle = "#fff"; g.strokeStyle = "rgba(0,0,0,.6)"; g.lineWidth = 3; g.font = "700 13px " + cssVar("--sans"); const t = num(x, x < 10 ? 1 : 0) + "x"; g.strokeText(t, px, py); g.fillText(t, px, py); }
    });
  });
  const text = () => {
    const t = total(fund), best = Math.max(...fund), dead = fund.filter((x) => x === 0).length;
    L.say(`<div class="lab-big">Fund returns ${num(t, 1)}x</div><p><i class="dot s2"></i> The best company alone brings <b>${num((best / fund.length / (t || 1)) * 100)}%</b> of all the money.<br>Without it, the fund returns <b>${num(t - best / fund.length, 1)}x</b>.</p>
      <p><i class="dot" style="background:var(--muted)"></i> ${dead} of ${fund.length} companies returned nothing.</p><p class="small muted">Simulated. Circle area = money returned. ${funds} fund${funds === 1 ? "" : "s"} so far, ${good} returned 3x or more.</p>`);
  };
  const go = async () => {
    fund = Array.from({ length: L.v.n }, pick); funds++; if (total(fund) >= 3) { good++; L.check(funds > 1); }          // the one on opening is only a demo
    text();
    if (!calmMotion()) for (grow = 0.05; grow < 1; grow += 0.07) { paint(); if (!(await L.wait(16))) return; }
    grow = 1; paint();
  };
  L.controls([{ id: "n", label: "Companies in the fund", min: 5, max: 60, value: 25 }], () => { fund = Array.from({ length: L.v.n }, pick); });
  L.button("Run a new fund (10 years)", go, "primary");
  L.button("Run 1,000 funds", () => {
    const res = Array.from({ length: 1000 }, () => total(Array.from({ length: L.v.n }, pick))).sort((a, b) => a - b), over = res.filter((x) => x >= 3).length;
    L.say(`<div class="lab-big">1,000 funds</div><p>Return 3x or more: <b>${num(over / 10)}%</b><br>Lose money: <b>${num(res.filter((x) => x < 1).length / 10)}%</b><br>The middle fund: <b>${num(res[500], 1)}x</b><br>The best fund: <b>${num(res[999], 1)}x</b></p><p class="small muted">Simulated, before fees. Now change the number of companies and run it again: more bets, fewer disasters.</p>`);
  });
  L.redraw = () => { paint(); text(); };
  go();
});

/* ---------- a loan: same payment, changing mix ---------- */
LAB("loan", (L) => {
  const plan = () => {
    const n = L.v.years * 12, r = L.v.rate / 1200, pay = r ? (L.v.amount * r) / (1 - (1 + r) ** -n) : L.v.amount / n; let bal = L.v.amount; const rows = [];
    for (let i = 1; i <= n; i++) { const interest = bal * r, principal = pay - interest; bal -= principal; rows.push({ i, interest, principal, bal: Math.max(0, bal) }); }
    return { n, pay, rows, interest: pay * n - L.v.amount };
  };
  const paint = L.canvas(230, (g, W, H) => {
    const { rows, n, pay } = plan(), bw = (W - 20) / n, sh = (H - 46) / pay;
    rows.forEach((x, i) => {
      const px = 10 + i * bw, w = Math.max(1, bw - (bw > 5 ? 2 : 0.5)), ip = x.interest * sh, pp = x.principal * sh, now = i + 1 === month();
      g.globalAlpha = i < month() ? 1 : 0.28;
      g.fillStyle = cssVar("--s1"); g.fillRect(px, H - 26 - pp, w, pp);
      g.fillStyle = cssVar("--s2"); g.fillRect(px, H - 26 - pp - ip, w, Math.max(0, ip - 1));
      g.globalAlpha = 1; if (now) { g.fillStyle = cssVar("--text"); g.beginPath(); g.moveTo(px + w / 2, H - 20); g.lineTo(px + w / 2 - 6, H - 10); g.lineTo(px + w / 2 + 6, H - 10); g.fill(); }
    });
    g.textAlign = "left"; g.fillStyle = cssVar("--text"); g.fillText(`every bar = one payment of ${eur(pay)}`, 10, 9);
  });
  const month = () => Math.min(L.v.years * 12, Math.max(1, Math.round((L.v.at / 100) * L.v.years * 12)));
  const chart = L.chart({ xLabel: "month", fmtY: eur, height: 200 });
  L.controls([{ id: "at", label: "Move through the loan", min: 0, max: 100, value: 50, fmt: (x) => x + "%" }, { id: "amount", label: "Loan", min: 5000, max: 100000, step: 1000, value: 10000, fmt: eur },
    { id: "years", label: "Years", min: 1, max: 10, value: 5 }, { id: "rate", label: "Interest rate per year", min: 1, max: 15, step: 0.5, value: 8, fmt: (x) => x + "%" }]);
  L.redraw = () => {
    paint();
    const p = plan(), m = month(), x = p.rows[m - 1];
    chart({ series: [{ name: "still owed", slot: 1, pts: [[0, L.v.amount], ...p.rows.map((q) => [q.i, q.bal])] }], marks: [{ x: m, y: x.bal, text: `month ${m}: ${eur(x.bal)}` }] });
    L.say(`<div class="lab-big">${eur(p.pay)} a month</div><p>Payment number ${m}:<br><i class="dot s1"></i> pays back the loan: <b>${eur(x.principal)}</b><br><i class="dot s2"></i> interest, the bank's price: <b>${eur(x.interest)}</b></p>
      <p>You have paid ${num((m / p.n) * 100)}% of the payments and still owe <b>${num((x.bal / L.v.amount) * 100)}%</b> of the loan.</p><p>Total interest: <b>${eur(p.interest)}</b></p>`);
    L.check(L.v.amount >= 20000 && p.pay < 400 && p.interest < 4000);
  };
  L.redraw();
});
