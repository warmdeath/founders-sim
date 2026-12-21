/* Concept labs: small animations for ideas where MOVEMENT shows the mechanism.
 *
 * The labs are teaching toys. They never read or change the game (they can
 * only copy a few numbers out of the snapshot, for "use my company's
 * numbers"), so the rule "no game logic in JS" still holds.
 *
 * What a lab SAYS (title, prediction, challenge, simplifications) lives in
 * learn/media.py. What it DRAWS lives in labs-startup.js, labs-agents.js and
 * labs-shell.js as  LAB("id", (L) => {...}).  L is the toolbox made below.
 */
"use strict";

const LAB_DEFS = {};
const LAB = (id, mount) => { LAB_DEFS[id] = mount; };
let activeLab = null;                       // the toolbox of the lab on screen (one at a time)

const eur = (n) => {                         // compact euro: €950, €12.5k, €1.2M
  const a = Math.abs(n), s = n < 0 ? "-€" : "€";
  if (a >= 999500) return s + (a / 1e6).toFixed(a >= 1e7 ? 0 : 1).replace(/\.0$/, "") + "M";
  if (a >= 10000) return s + (a / 1e3).toFixed(a >= 1e5 ? 0 : 1).replace(/\.0$/, "") + "k";
  return s + Math.round(a).toLocaleString("en-US");
};
const rich = (text) => esc(text).replace(/`([^`]+)`/g, "<code>$1</code>");      // `code` in the texts of media.py
const num = (n, d = 0) => n.toLocaleString("en-US", { maximumFractionDigits: d, minimumFractionDigits: 0 });
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const cssVar = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const calmMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/* ------------------------------------------------------------------ the toolbox */
function makeLab(meta, root) {
  const L = {
    meta, alive: true, v: {}, stage: root.querySelector(".lab-stage"), redraw: () => {},
    say(html) { root.querySelector(".lab-say").innerHTML = html; },

    /* the challenge: tick it off once, the first time the condition is true */
    check(ok) {
      if (!ok || L.solved) return;
      L.solved = true;
      const c = root.querySelector(".lab-challenge");
      c.classList.add("solved");
      c.querySelector(".lab-ok").textContent = " ✔ Done!";
      rememberSolved(meta.id);
    },

    /* sliders, switches and selects. Values land in L.v[id]; every change calls onChange */
    controls(specs, onChange = () => {}) {
      const box = root.querySelector(".lab-controls");
      specs.forEach((c) => {
        L.v[c.id] = c.value;
        const row = document.createElement("label");
        const fmt = c.fmt || num;
        if (c.type === "check") {
          row.className = "lab-check";
          row.innerHTML = `<input type="checkbox" ${c.value ? "checked" : ""}> <span>${c.label}</span>`;
        } else if (c.type === "select") {
          row.className = "lab-field";
          row.innerHTML = `<span>${c.label}</span><select>${c.options.map(([k, t]) => `<option value="${esc(k)}" ${k === c.value ? "selected" : ""}>${esc(t)}</option>`).join("")}</select>`;
        } else {
          row.className = "lab-field";
          row.innerHTML = `<span class="spread"><span>${c.label}</span><b>${fmt(c.value)}</b></span><input type="range" min="${c.min}" max="${c.max}" step="${c.step || 1}" value="${c.value}">`;
        }
        const input = row.querySelector("input, select");
        const read = () => (c.type === "check" ? input.checked : c.type === "select" ? input.value : Number(input.value));
        const show = () => { const b = row.querySelector("b"); if (b) b.textContent = fmt(L.v[c.id]); };
        input.addEventListener("input", () => { L.v[c.id] = read(); show(); onChange(c.id); L.redraw(); });
        L.setters[c.id] = (value) => {
          if (c.type === "check") input.checked = value; else input.value = value;
          L.v[c.id] = read(); show();
        };
        box.appendChild(row);
      });
    },
    setters: {},
    set(values, onChange) { Object.entries(values).forEach(([k, x]) => L.setters[k](x)); if (onChange) onChange(); L.redraw(); },

    button(label, fn, cls = "") {
      const b = document.createElement("button");
      b.className = "small " + cls;
      b.textContent = label;
      b.addEventListener("click", fn);
      root.querySelector(".lab-buttons").appendChild(b);
      return b;
    },
    /* copy real numbers from the running company into the sliders */
    useMine(fn) {
      if (ui.state) L.button("Use my company's numbers", () => fn(ui.state));
    },

    /* a crisp canvas that follows the width of the page. draw(g, W, H) paints one frame */
    canvas(height, draw) {
      const c = document.createElement("canvas");
      c.setAttribute("role", "img");
      c.setAttribute("aria-label", meta.title + " animation. The text next to it says what is happening.");
      c.style.height = height + "px";
      L.stage.appendChild(c);
      const g = c.getContext("2d");
      const paint = () => {
        const ratio = window.devicePixelRatio || 1, W = c.clientWidth || 300;
        if (c.width !== Math.round(W * ratio)) { c.width = Math.round(W * ratio); c.height = Math.round(height * ratio); }
        g.setTransform(ratio, 0, 0, ratio, 0, 0);
        g.clearRect(0, 0, W, height);
        g.font = "13px " + cssVar("--sans");
        g.textBaseline = "middle";
        draw(g, W, height);
      };
      const ro = new ResizeObserver(paint);
      ro.observe(c);
      L.cleanup.push(() => ro.disconnect());
      return paint;
    },
    cleanup: [],

    /* run step(seconds) every frame, with a pause button. If the system asks for
       reduced motion the lab starts paused, and moves only when asked to */
    loop(step) {
      let last = null, running = !calmMotion();
      const b = L.button(running ? "Pause" : "Play", () => { running = !running; b.textContent = running ? "Pause" : "Play"; });
      const tick = (t) => {
        if (!L.alive) return;
        const dt = last === null ? 0 : Math.min(0.05, (t - last) / 1000);
        last = t;
        if (running && !document.hidden) step(dt);
        requestAnimationFrame(tick);
      };
      L.redraw = () => step(0);
      step(0);
      requestAnimationFrame(tick);
    },
    /* wait in an async animation; false = the lab was closed meanwhile */
    async wait(ms) { await new Promise((r) => setTimeout(r, calmMotion() ? ms / 4 : ms)); return L.alive; },
    div(cls = "", html = "") { const d = document.createElement("div"); d.className = cls; d.innerHTML = html; L.stage.appendChild(d); return d; },
    chart: (opts) => lineChartLab(L, opts),
  };
  return L;
}

/* ------------------------------------------------------------------ a line chart with crosshair, legend and table */
function niceStep(range, n) {
  const raw = range / n, p = 10 ** Math.floor(Math.log10(raw || 1));
  return [1, 2, 2.5, 5, 10].map((m) => m * p).find((s) => s >= raw) || raw;
}

/* returns update({series:[{name, slot, pts:[[x,y],...]}], marks:[{x,y,text}], zero:true}) */
function lineChartLab(L, { height = 260, xLabel, fmtX = num, fmtY = num }) {
  const box = L.div("lab-chart", `<div class="lab-legend"></div><div class="lab-plot"></div><details><summary class="small muted">Numbers as a table</summary><div class="lab-table"></div></details>`);
  const plot = box.querySelector(".lab-plot");
  const axis = (y) => (fmtY === eur && Math.abs(y) >= 1000 && Math.abs(y) < 10000 ? (y < 0 ? "-" : "") + `€${num(Math.abs(y) / 1000, 1)}k` : fmtY(y));   // €5k, not €5,000, next to €10k
  let data = null;
  const draw = () => {
    if (!data) return;
    const W = plot.clientWidth || 480, H = height, m = { l: 56, r: 16, t: 14, b: 34 };
    const xs = data.series.flatMap((s) => s.pts.map((p) => p[0])), ys = data.series.flatMap((s) => s.pts.map((p) => p[1])).concat(0);
    const x0 = Math.min(...xs), x1 = Math.max(...xs);
    const st = niceStep(Math.max(...ys) - Math.min(...ys) || 1, 4);
    const y0 = Math.floor(Math.min(...ys) / st) * st, y1 = Math.max(y0 + st, Math.ceil(Math.max(...ys) / st) * st);
    const X = (x) => m.l + ((x - x0) / (x1 - x0 || 1)) * (W - m.l - m.r), Y = (y) => H - m.b - ((y - y0) / (y1 - y0)) * (H - m.t - m.b);
    let svg = "";
    for (let y = y0; y <= y1 + st / 2; y += st) {
      const zero = Math.abs(y) < st / 1e6;
      svg += `<line x1="${m.l}" x2="${W - m.r}" y1="${Y(y)}" y2="${Y(y)}" stroke="${zero ? "var(--muted)" : "var(--line)"}"/><text x="${m.l - 8}" y="${Y(y) + 4}" text-anchor="end">${axis(zero ? 0 : y)}</text>`;
    }
    const xst = niceStep(x1 - x0, W < 420 ? 4 : 7);
    for (let x = x0; x <= x1 + xst / 1e3; x += xst) svg += `<text x="${X(x)}" y="${H - m.b + 16}" text-anchor="middle">${fmtX(x)}</text>`;
    svg += `<text x="${(m.l + W - m.r) / 2}" y="${H - 3}" text-anchor="middle">${xLabel}</text>`;
    data.series.forEach((s) => {
      svg += `<path d="${s.pts.map((p, i) => (i ? "L" : "M") + X(p[0]).toFixed(1) + " " + Y(p[1]).toFixed(1)).join("")}" fill="none" stroke="var(--s${s.slot})" stroke-width="2.5" stroke-linejoin="round" ${s.dash ? 'stroke-dasharray="6 5"' : ""}/>`;
    });
    (data.marks || []).forEach((k) => {
      if (k.x < x0 || k.x > x1) return;
      const right = X(k.x) > W * 0.62;
      svg += `<circle cx="${X(k.x)}" cy="${Y(k.y)}" r="6" fill="var(--text)" stroke="var(--panel)" stroke-width="2"/><text class="mark" x="${X(k.x) + (right ? -11 : 11)}" y="${Math.max(14, Y(k.y) - 11)}" text-anchor="${right ? "end" : "start"}">${esc(k.text)}</text>`;
    });
    const plane = data.icon ? `<text class="lab-icon" x="${X(data.icon.x)}" y="${Y(data.icon.y)}" text-anchor="middle">${data.icon.text}</text>` : "";
    plot.innerHTML = `<svg viewBox="0 0 ${W} ${H}" height="${H}" role="img" aria-label="${esc(L.meta.title)} chart; the table below has the numbers">${svg}${plane}<line class="cross" y1="${m.t}" y2="${H - m.b}" stroke="var(--muted)" visibility="hidden"/></svg><div class="lab-tip" hidden></div>`;
    box.querySelector(".lab-legend").innerHTML = data.series.length > 1 ? data.series.map((s) => `<span><i style="background:var(--s${s.slot})"></i>${esc(s.name)}</span>`).join("") : "";
    const main = data.series[0].pts, every = Math.max(1, Math.round(main.length / 10));
    box.querySelector(".lab-table").innerHTML = `<table><thead><tr><th>${xLabel}</th>${data.series.map((s) => `<th class="num">${esc(s.name)}</th>`).join("")}</tr></thead><tbody>${main.filter((_, i) => i % every === 0).map((p) => `<tr><td>${fmtX(p[0])}</td>${data.series.map((s) => { const q = nearest(s.pts, p[0]); return `<td class="num">${fmtY(q[1])}</td>`; }).join("")}</tr>`).join("")}</tbody></table>`;
    const cross = plot.querySelector(".cross"), tip = plot.querySelector(".lab-tip");
    plot.onpointermove = (e) => {
      const px = e.clientX - plot.getBoundingClientRect().left;
      const p = nearest(main, x0 + ((px - m.l) / (W - m.l - m.r)) * (x1 - x0));
      cross.setAttribute("x1", X(p[0])); cross.setAttribute("x2", X(p[0])); cross.setAttribute("visibility", "visible");
      tip.hidden = false;
      tip.innerHTML = `<b>${xLabel}: ${fmtX(p[0])}</b>` + data.series.map((s) => `<div><i style="background:var(--s${s.slot})"></i>${esc(s.name)} <b>${fmtY(nearest(s.pts, p[0])[1])}</b></div>`).join("");
      tip.style.left = clamp(X(p[0]) + (X(p[0]) > W / 2 ? -tip.offsetWidth - 12 : 12), 0, W - tip.offsetWidth) + "px";
    };
    plot.onpointerleave = () => { tip.hidden = true; cross.setAttribute("visibility", "hidden"); };
  };
  const ro = new ResizeObserver(draw);
  ro.observe(plot);
  L.cleanup.push(() => ro.disconnect());
  return (d) => { data = d; draw(); };
}
const nearest = (pts, x) => pts.reduce((a, b) => (Math.abs(b[0] - x) < Math.abs(a[0] - x) ? b : a));

/* ------------------------------------------------------------------ gallery, one lab, videos */
/* solved labs are a per-browser convenience only: mastery is earned in the game, not here */
function solvedLabs() { try { return JSON.parse(localStorage.getItem("fs_labs") || "[]"); } catch { return []; } }
function rememberSolved(id) { try { localStorage.setItem("fs_labs", JSON.stringify([...new Set([...solvedLabs(), id])])); } catch { /* private window */ } }

function closeLab() {
  if (!activeLab) return;
  activeLab.alive = false;
  activeLab.cleanup.forEach((fn) => fn());
  activeLab = null;
}

function renderLabGallery(host, media) {
  closeLab();
  const solved = solvedLabs();
  host.innerHTML = `<p class="muted">Ideas you understand by watching them move. Each lab goes the same way: <b>guess first</b>, then play, then a challenge. A wrong guess teaches more than no guess.</p>` +
    Object.entries(media.groups).map(([g, title]) => `<h2 class="lab-group">${esc(title)}</h2><div class="lab-gallery">${media.labs.filter((x) => x.group === g).map((x) => `<button class="lab-card" data-lab="${x.id}">
      <span class="lab-emoji">${x.icon}</span><span><b>${esc(x.title)}</b>${solved.includes(x.id) ? ' <span class="pill good">✔ solved</span>' : ""}<span class="small muted">${rich(x.metaphor)}</span></span></button>`).join("")}</div>`).join("");
}

const videoCard = (v) => `<a class="video-card" href="${esc(v.url)}" target="_blank" rel="noopener noreferrer"><span class="video-kind">${{ video: "▶ video", interactive: "◈ interactive", article: "¶ article" }[v.kind]}${v.lang === "it" ? " · in Italian" : ""}</span><b>${esc(v.title)}</b><span class="small muted">${esc(v.who)}</span><span class="small">${rich(v.why)}</span></a>`;

function renderVideos(host, media, state) {
  closeLab();
  const met = new Set(state.notebook.map((n) => n.key));
  const isNow = (v) => v.terms.some((t) => met.has(t)) || v.lessons.some((t) => met.has("sh_" + t));
  const now = media.videos.filter(isNow), later = media.videos.filter((v) => !isNow(v));
  host.innerHTML = `<p class="muted">Hand-picked, and opened to check the title and author (${esc(media.checked)}). They open in a new tab on the author's own site. In the terminal: <code>videos</code></p>
    ${now.length ? `<h2 class="lab-group">Fits what you're learning now</h2><div class="video-grid">${now.map(videoCard).join("")}</div>` : ""}
    <h2 class="lab-group">${now.length ? "For later" : "The whole library"}</h2><div class="video-grid">${later.map(videoCard).join("")}</div>`;
}

function renderLab(host, media, id, state) {
  closeLab();
  const x = media.labs.find((l) => l.id === id);
  if (!x || !LAB_DEFS[id]) return renderLabGallery(host, media);
  const names = Object.fromEntries(state.notebook.map((n) => [n.key, n.name]));
  const keys = [...x.terms, ...x.lessons.map((l) => "sh_" + l)];
  const chips = keys.map((k) => (names[k] ? `<button class="chip met" data-nb="${k}">${esc(names[k])}</button>` : `<span class="chip unseen" title="unlocks when the situation arises in the game">${esc(media.names[k])}</span>`)).join("");
  const vids = media.videos.filter((v) => v.terms.some((t) => x.terms.includes(t)) || v.lessons.some((t) => x.lessons.includes(t)))
    .map((v) => [v.terms.filter((t) => x.terms.includes(t)).length + v.lessons.filter((t) => x.lessons.includes(t)).length, v]).sort((a, b) => b[0] - a[0]).slice(0, 3).map((p) => p[1]);
  host.innerHTML = `<div class="card lab"><div class="spread"><button class="ghost small" data-lab="">◂ All labs</button><code class="small muted">lab ${x.id}</code></div>
    <h2 class="lab-title">${x.icon} ${esc(x.title)}</h2><p class="lab-metaphor">${rich(x.metaphor)}</p>
    <div class="lab-predict"><b>Guess first.</b> ${rich(x.predict)}<div class="row">${x.options.map((o, i) => `<button data-guess="${i}">${esc(o)}</button>`).join("")}</div><div class="lab-why" role="status"></div></div>
    <div class="lab-main"><div class="lab-stage"></div><div class="lab-side"><div class="lab-controls"></div><div class="lab-buttons row"></div><div class="lab-say"></div></div></div>
    <div class="lab-challenge" role="status"><b>Challenge:</b> ${rich(x.challenge)}<b class="lab-ok good"></b></div>
    <div class="grid g2"><div><h3>What to keep</h3><p>${rich(x.takeaway)}</p><p class="small muted"><b>Simplified:</b> ${rich(x.simplified)}</p>
      <p class="row">${x.command ? `<span class="small">Now for real:</span>${btn(`<code>${esc(x.command)}</code>`, x.command, { cls: "small" })}` : ""}</p><div class="chips">${chips}</div></div>
      <div>${vids.length ? `<h3>Watch next</h3><div class="video-list">${vids.map(videoCard).join("")}</div>` : ""}</div></div></div>`;
  host.querySelector(".lab-predict").addEventListener("click", (e) => {
    const b = e.target.closest("[data-guess]");
    if (!b) return;
    const right = Number(b.dataset.guess) === x.answer;
    host.querySelectorAll("[data-guess]").forEach((el, i) => { el.disabled = true; el.classList.toggle("right", i === x.answer); el.classList.toggle("wrong", el === b && !right); });
    host.querySelector(".lab-why").innerHTML = `<b class="${right ? "good" : "warn"}">${right ? "✔ Right." : "✗ Not quite, and now you'll remember it."}</b> ${rich(x.why)}`;
  });
  activeLab = makeLab(x, host);
  LAB_DEFS[id](activeLab);
}
