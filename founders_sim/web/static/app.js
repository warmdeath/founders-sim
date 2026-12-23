/* Founder's Sim - browser UI.
 *
 * The browser never decides game rules. Every button sends a real shell
 * command line to the server (exactly what a player would type in the
 * terminal game), and the server answers with the output as HTML plus a
 * fresh snapshot of the game state, which the views below draw.
 */
"use strict";

const ui = {
  state: null, tab: "company", sub: "overview", feature: null, specText: "", specFor: "", specDirty: false,
  specCheck: "", runFile: {}, termHistory: [], termIndex: 0, glossary: null, nbKey: null, nbText: "",
  question: null, focus: 0, busy: false, learnSub: "course", lab: null, media: null,
};

/* ------------------------------------------------------------------ helpers */
const $ = (sel, root = document) => root.querySelector(sel);
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const money = (n) => (n < 0 ? "-€" : "€") + Math.abs(Math.round(n)).toLocaleString("en-US");
const pct = (x, d = 1) => (x * 100).toFixed(d) + "%";
const shq = (s) => (/^[\w./~-]+$/.test(s) ? s : "'" + String(s).replace(/'/g, "'\\''") + "'");

async function api(path, body) {
  const opts = body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json", "X-Founders": "1" }, body: JSON.stringify(body) };
  const res = await fetch(path, opts);
  const data = await res.json().catch(() => ({ error: res.statusText }));
  if (!res.ok && data.error) throw new Error(data.error);
  return data;
}

function btn(label, cmd, opts = {}) {
  const cls = opts.cls ? ` class="${opts.cls}"` : "";
  const dis = opts.disabled ? " disabled" : "";
  const title = opts.title ? ` title="${esc(opts.title)}"` : ` title="${esc("$ " + cmd)}"`;
  return `<button${cls}${dis}${title} data-cmd="${esc(cmd)}">${label}</button>`;
}
const fileBtn = (label, path, cls = "ghost small") => `<button class="${cls}" data-file="${esc(path)}">${label}</button>`;
const pill = (text, kind = "") => `<span class="pill ${kind}">${esc(text)}</span>`;
/* the two pillars and the library: the label always carries the word, never only the colour (see learn/subjects.py) */
const SUBJECT_LABEL = { agents: "AGENTS", startup: "STARTUP", terminal: "TERMINAL" };
const subjectTag = (k) => k ? `<span class="subject s-${k}">${SUBJECT_LABEL[k]}</span>` : "";
/* "real bash" or "game command" for the line that was just run */
function commandKind(line) {
  const name = (line || "").trim().split(/\s+/)[0], games = (ui.state && ui.state.game_commands) || {};
  if (!name || name.startsWith("(")) return "";
  if (name in games) return `${subjectTag(games[name])} a command of this game, not of Linux`;
  return `${subjectTag("terminal")} real bash: works on any Linux computer`;
}
const barHtml = (frac, kind = "") => `<div class="bar ${kind}"><i style="width:${Math.max(0, Math.min(100, frac * 100)).toFixed(0)}%"></i></div>`;

/* ------------------------------------------------------------------ running commands */
async function runCommand(line, { quiet = false, recalled = false } = {}) {
  if (!line.trim() || ui.busy) return;
  if (!(await keepSpec())) return;                    // the command must see what the editor shows
  ui.busy = true;
  document.body.style.cursor = "progress";
  try {
    const res = await api("/api/command", { line, recalled });
    handleResult(res, line, quiet);
  } catch (e) {
    showResult(line, `<pre>${esc(e.message)}</pre>`);
  } finally {
    ui.busy = false;
    document.body.style.cursor = "";
  }
}

function handleResult(res, line, quiet, append = false) {
  ui.lastLine = line;
  if (res.html) {
    appendTerminal(res.html);
    if (!quiet && ui.tab !== "terminal") showResult(line, res.html, append);
  }
  if (res.question) {
    openQuestion(res.question);
  } else {
    closeModalIfQuestion();
  }
  if (res.state) setState(res.state);
  if (res.ended) showDebrief(res.html);
  else if (!res.question) openLabFromCommand(line);
}

async function answer(value) {
  ui.question = null;
  try {
    const res = await api("/api/answer", { value });
    handleResult(res, ui.lastLine, false, true);      // the answer continues the same command's output
  } catch (e) {
    alert(e.message);
  }
}

function showResult(line, html, append = false) {
  $("#drawer-cmd").textContent = line;
  $("#drawer-kind").innerHTML = commandKind(line);
  const out = $("#drawer-out");
  const before = out.scrollHeight;
  out.innerHTML = append ? out.innerHTML + html : html;
  $("#drawer").hidden = false;
  $("#drawer").classList.remove("min");
  out.scrollTop = append ? Math.max(0, before - 40) : 0;     // show where the new text starts, not the end
  padForDrawer();
}

function padForDrawer() {
  const d = $("#drawer");
  document.body.style.paddingBottom = d.hidden ? "40px" : d.offsetHeight + 24 + "px";
}

/* ------------------------------------------------------------------ state & rendering */
function setState(state) {
  ui.state = state;
  if (ui.feature && !state.features.find((f) => f.key === ui.feature)) ui.feature = null;
  renderAll();
  loadSpec();
}

function renderAll() {
  const s = ui.state;
  if (!s) return;
  renderTopbar(s);
  renderGuide(s);
  if (ui.tab === "company") renderCompany(s);
  if (ui.tab === "agents") renderAgents(s);
  if (ui.tab === "learn") renderLearn(s);
  $("#term-prompt").textContent = `founder@${s.game.company.toLowerCase()}:${s.game.cwd}$`;
  const inbox = s.emails.filter((e) => e.open).length;
  $("#badge-company").textContent = inbox || "";
  $("#badge-agents").textContent = s.runs.filter((r) => !r.merged && !r.discarded).length || "";
  $("#badge-learn").textContent = s.challenges.filter((c) => c.state === "open").length || "";
}

function renderTopbar(s) {
  const g = s.game, k = s.kpi;
  $("#tb-company").textContent = g.company;
  $("#tb-sub").textContent = `${g.tagline} · run ${g.run} · difficulty ${g.level}/5`;
  const runwayKind = k.runway === null ? "good" : k.runway > 9 ? "good" : k.runway > 4 ? "warn" : "bad";
  const energyKind = g.energy > 60 ? "good" : g.energy > 30 ? "warn" : "bad";
  $("#tb-stats").innerHTML = [
    `<div class="stat"><div class="k">Week</div><div class="v">${g.week} / ${g.max_weeks}</div></div>`,
    `<div class="stat"><div class="k">Cash</div><div class="v">${money(g.cash)}</div></div>`,
    `<div class="stat" title="cash / net monthly burn"><div class="k">Runway</div><div class="v ${runwayKind}">${k.runway === null ? "∞" : k.runway + " mo"}</div></div>`,
    `<div class="stat"><div class="k">MRR</div><div class="v">${money(k.mrr)}</div></div>`,
    `<div class="stat" title="hours left this week"><div class="k">Hours</div><div class="v">${g.hours} / ${g.hours_max}</div>${barHtml(g.hours / g.hours_max)}</div>`,
    `<div class="stat" title="energy/morale - 0 means burnout"><div class="k">Energy</div><div class="v">${g.energy}</div>${barHtml(g.energy / 100, energyKind)}</div>`,
  ].join("");
}

function renderGuide(s) {
  const m = s.guide.mission, tip = s.guide.tips[0];
  let html = "";
  if (m) {
    html = `<div class="guide"><div class="icon">🎯</div><div>${subjectTag(m.subject)} <b>Mission ${m.n}/${m.of}: ${esc(m.title)}</b><div>${esc(m.why)}</div>
      <div class="where"><b>Where:</b> ${esc(m.click)}</div></div></div>`;
  } else if (tip) {
    html = `<div class="guide"><div class="icon">🧭</div><div>${subjectTag(tip.subject)} <b>Tutor</b><div>${esc(tip.text)}</div></div></div>`;
  }
  $("#guide").innerHTML = ui.tab === "terminal" ? "" : html;
  $("#term-mission").innerHTML = m ? `🎯 ${subjectTag(m.subject)} <b>Mission ${m.n}: ${esc(m.title)}</b> - try: <code>${esc(m.how)}</code>` : "";
}

/* ------------------------------------------------------------------ COMPANY */
const COMPANY_SUBS = [["overview", "Overview"], ["customers", "Customers"], ["sales", "Sales"], ["funding", "Funding"], ["team", "Team"], ["inbox", "Inbox"]];

function renderCompany(s) {
  const open = s.emails.filter((e) => e.open).length;
  const subs = COMPANY_SUBS.map(([k, label]) => `<button class="${ui.sub === k ? "active" : ""}" data-sub="${k}">${label}${k === "inbox" && open ? ` <span class="badge">${open}</span>` : ""}</button>`).join("");
  const body = { overview: viewOverview, customers: viewCustomers, sales: viewSales, funding: viewFunding, team: viewTeam, inbox: viewInbox }[ui.sub](s);
  $("#view-company").innerHTML = `<div class="subtabs">${subs}</div>${body}`;
}

function lineChart(points, key, label, fmt) {
  if (points.length < 2) return `<div class="card chart"><div class="card-head"><h3>${label}</h3></div><p class="empty">Appears after a few weeks.</p></div>`;
  const vals = points.map((p) => p[key]);
  const min = Math.min(0, ...vals), max = Math.max(...vals, 1);
  const W = 300, H = 110;
  const xy = vals.map((v, i) => [(i / (vals.length - 1)) * W, H - ((v - min) / (max - min || 1)) * (H - 10) - 5]);
  const d = xy.map((p, i) => (i ? "L" : "M") + p[0].toFixed(1) + " " + p[1].toFixed(1)).join(" ");
  const area = d + ` L${W} ${H} L0 ${H} Z`;
  return `<div class="card chart"><div class="card-head"><h3>${label}</h3><span class="last">${fmt(vals[vals.length - 1])}</span></div>
    <svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="${label} over time">
      <path d="${area}" fill="var(--accent)" opacity=".12"></path>
      <path d="${d}" fill="none" stroke="var(--accent)" stroke-width="2" vector-effect="non-scaling-stroke"></path></svg>
    <div class="spread small muted"><span>week ${points[0].week}</span><span>max ${fmt(max)}</span><span>week ${points[points.length - 1].week}</span></div></div>`;
}

function viewOverview(s) {
  const k = s.kpi, g = s.game;
  const churnKind = k.churn < 0.06 ? "good" : k.churn < 0.12 ? "warn" : "bad";
  const kpi = (label, value, hint, cls = "") => `<div class="card kpi"><div class="k">${label}</div><div class="v ${cls}">${value}</div><div class="h">${hint}</div></div>`;
  const kpis = `<div class="grid g6">
    ${kpi("MRR", money(k.mrr), `growth ${k.growth >= 0 ? "+" : ""}${pct(k.growth, 0)} / month`)}
    ${kpi("Paying customers", k.customers, `LTV ${money(k.ltv)}${k.cac ? ` · CAC ${money(k.cac)}` : ""}`)}
    ${kpi("Churn / month", pct(k.churn), "share of customers leaving", churnKind)}
    ${kpi("Runway", k.runway === null ? "∞" : k.runway + " mo", `net burn ${money(k.burn)} / month`)}
    ${kpi("Product fit", k.fit + "/100", "do shipped features match real needs?")}
    ${kpi("Quality", k.quality + "/100", `${g.prod_bugs} bugs live · debt ${g.debt}/100`)}
  </div>`;
  const best = s.termsheets.filter((t) => t.kind === "priced" && t.status === "accepted").reduce((a, t) => Math.max(a, t.amount), 0);
  const goals = `<div class="card"><div class="card-head"><h2>Ways to win this run</h2><span class="muted small">week ${g.week} of ${g.max_weeks}</span></div>
    <div class="stack">
      <div><div class="spread"><b>1. Profitable company</b><span class="small">${money(k.mrr)} of ${money(k.profit_target)} MRR · streak ${k.profitable_weeks}/8 weeks</span></div>${barHtml(k.mrr / k.profit_target, "good")}</div>
      <div><div class="spread"><b>2. Successful raise</b><span class="small">${best ? money(best) : "no priced round yet"} of ${money(k.raise_target)} (SAFEs don't count)</span></div>${barHtml(best / k.raise_target)}</div>
      <div><div class="spread"><b>3. Acquisition</b><span class="small">at least ${money(k.exit_target)} reaching you after the waterfall</span></div>${s.offer ? `<span class="small">${esc(s.offer.buyer)} offers ${money(s.offer.price)} (${s.offer.kind}, ${s.offer.status})</span>` : '<span class="small muted">no offer yet</span>'}</div>
    </div></div>`;
  const charts = `<div class="grid g3">${lineChart(s.history, "mrr", "MRR", money)}${lineChart(s.history, "cash", "Cash", money)}${lineChart(s.history, "customers", "Customers", (v) => Math.round(v))}</div>`;
  const growth = `<div class="card"><div class="card-head"><h2>Growth diagnosis</h2></div><pre class="plain">${esc(s.growth.join("\n"))}</pre></div>`;
  const rows = s.metrics_rows.map(([n, v, w]) => `<tr><td>${esc(n)}</td><td class="num">${esc(v)}</td><td class="muted small">${esc(w)}</td></tr>`).join("");
  const table = `<div class="card"><div class="card-head"><h2>All metrics</h2>${btn("Explain my numbers", "metrics", { cls: "small" })}</div><table><tbody>${rows}</tbody></table></div>`;
  const here = s.map.phases[s.map.here];
  const mapLine = `<div class="card spread"><div><span class="muted small">Founder's map - you are in</span> <b>${esc(here.title)}</b><div class="small">${esc(here.goal)}</div></div><button class="small" data-gomap>See the real-world journey</button></div>`;
  return `<div class="stack">${mapLine}${kpis}<div class="grid g2">${goals}${growth}</div>${charts}${table}</div>`;
}

function viewCustomers(s) {
  const g = s.game;
  const ideas = s.ideas.map((i) => `<div class="list-item"><div class="spread"><div><b>${i.n}. ${esc(i.name)}</b> ${i.chosen ? pill("building this", "good") : ""}<div class="small">${esc(i.pitch)}</div>
      ${i.votes !== null ? `<div class="small muted">interviewees who really have this problem: ${i.votes}</div>` : `<div class="small muted">count the evidence yourself: <code>grep -l "behind '${esc(i.name)}'" customers/notes/* | wc -l</code></div>`}</div>
      ${i.chosen ? "" : btn(g.idea ? "Pivot to this" : "Pick", `idea pick ${i.n}`, { cls: "small" })}</div></div>`).join("");
  const leads = s.leads.map((l) => `<tr><td><b>${esc(l.name)}</b><div class="small muted">${esc(l.role)}</div></td>
      <td>${l.interviewed ? fileBtn("Read notes", `customers/notes/${l.key}.md`) : btn("Interview (3h)", `interview ${l.key}`, { cls: "small" })}</td></tr>`).join("");
  const done = s.leads.filter((l) => l.interviewed).length;
  return `<div class="grid g2">
    <div class="stack">
      <div class="card"><div class="card-head"><h2>Ideas</h2>${fileBtn("product/ideas.md", "product/ideas.md")}</div>${ideas}</div>
      <div class="card"><div class="card-head"><h2>Pricing</h2><span class="muted small">${esc(g.price_unit)}</span></div>
        <div class="row"><input type="number" step="any" min="0" id="in-price" value="${g.price}"> <button data-cmdtpl="price {in-price}">Set price</button></div>
        <p class="small muted">Interview notes hint at what people would pay: <code>grep -i pricing customers/notes/*</code></p></div>
      <div class="card"><h2>Get customers</h2>
        <div class="row"><input type="number" min="0" step="50" id="in-ads" value="${g.ad_budget}"> <button data-cmdtpl="ads {in-ads}">Set weekly ad budget</button></div>
        <div class="row" style="margin-top:8px">${btn("Write content (5h)", "content")} ${btn("Launch (8h)", "launch", { disabled: !g.live || !g.launch_ready, title: !g.live ? "ship your first feature first" : !g.launch_ready ? "you launched recently" : "$ launch" })} ${btn("Growth diagnosis", "growth", { cls: "ghost" })}</div>
        <p class="small muted">Audience from content: ${g.audience}. Content costs hours; ads cost cash; a launch is a one-time wave.</p></div>
    </div>
    <div class="card"><div class="card-head"><h2>People to talk to</h2><span class="muted small">${done} of ${s.leads.length} interviewed</span></div>
      <table><tbody>${leads}</tbody></table>
      <p class="small muted">Talk to customers before building: interviews reveal hidden needs (new roadmap features) and which idea's problem is real.</p></div>
  </div>`;
}

function viewSales(s) {
  const cols = s.stages.slice(0, 5).map((stage, i) => {
    const deals = s.deals.filter((d) => d.status === "open" && d.stage_i === i).map((d) => `<div class="deal"><b>${esc(d.company)}</b>
      <div class="small muted">${d.size} · ${money(d.mrr)}/mo</div>${d.needs ? `<div class="small warn">needs: ${esc(d.needs)}</div>` : ""}
      <div class="row" style="margin-top:6px">${btn("Work deal", `sales ${d.key}`, { cls: "small" })} ${fileBtn("file", `customers/pipeline/${d.key}.deal`)}</div></div>`).join("");
    return `<div class="col"><h3>${stage}</h3>${deals}</div>`;
  }).join("");
  const closed = s.deals.filter((d) => d.status !== "open").map((d) => `<tr><td>${esc(d.company)}</td><td>${d.size}</td><td class="num">${money(d.mrr)}/mo</td><td>${d.status === "won" ? pill("won", "good") : pill("lost", "bad")}</td></tr>`).join("");
  return `<div class="stack"><div class="card"><div class="card-head"><h2>B2B pipeline</h2>${btn("Find leads - outbound (5h)", "outbound")}</div>
    <div class="kanban">${cols}<div class="col"><h3>won / lost</h3>${s.deals.filter((d) => d.status !== "open").map((d) => `<div class="deal">${esc(d.company)} ${d.status === "won" ? pill("won", "good") : pill("lost", "bad")}</div>`).join("")}</div></div>
    <p class="small muted">Each step costs hours and moves a deal one stage. Bigger companies need weeks between steps (their sales cycle) and ask you questions.</p></div>
    ${closed ? `<div class="card"><h2>Closed deals</h2><table><tbody>${closed}</tbody></table></div>` : ""}</div>`;
}

function viewFunding(s) {
  const g = s.game;
  const deck = `<div class="card"><div class="card-head"><h2>Pitch deck</h2>${g.deck ? pill("strength " + pct(g.deck, 0), g.deck >= 0.7 ? "good" : "warn") : pill("none yet")}</div>
    <div class="row">${btn(g.deck ? "Rebuild deck (4h)" : "Build deck (4h)", "deck")} ${g.deck ? fileBtn("Read deck", "investors/deck.md", "ghost") : ""} ${btn("Network (6h)", "network", { cls: "ghost" })}</div>
    <p class="small muted">Investors ask about your numbers in the meeting - you can't look them up then. Study the Overview first.</p></div>`;
  const inv = s.investors.map((i) => `<div class="list-item"><div class="spread"><div><b>${esc(i.name)}</b> ${pill(i.kind)} ${i.warm ? pill("warm intro", "good") : pill("cold")} ${pill(i.status, i.status === "invested" ? "good" : i.status === "passed" ? "bad" : "")}
      <div class="small">${esc(i.firm)} · cheque ${esc(i.check)} · wants ${i.min_mrr ? money(i.min_mrr) + " MRR" : "no revenue needed"}</div><div class="small muted">cares about: ${esc(i.cares)}</div></div>
      <div class="row">${btn("Pitch (5h)", `pitch investors/${i.key}.txt`, { cls: "small", disabled: !i.can_pitch || !g.deck, title: !g.deck ? "build a deck first" : !i.can_pitch ? "not now" : `$ pitch investors/${i.key}.txt` })}</div></div></div>`).join("");
  const ts = s.termsheets.map((t) => `<div class="list-item"><div class="spread"><div><b>${esc(t.investor)}</b> ${pill(t.kind === "safe" ? "SAFE" : "priced round", "accent")} ${pill(t.status, t.status === "accepted" ? "good" : t.status === "open" ? "warn" : "")}
      <div class="small">${money(t.amount)} ${t.kind === "safe" ? `· cap ${money(t.cap)} · discount ${pct(t.discount, 0)}` : `at ${money(t.pre_money)} pre-money · ${t.liq_pref}x ${t.participating ? "participating" : "non-participating"} · pool ${pct(t.pool_pct, 0)} · board seat ${t.board_seat ? "yes" : "no"}`}</div>
      ${t.founder_after ? `<div class="small">you would own about <b>${pct(t.founder_after)}</b> after closing</div>` : ""}${t.status === "open" ? `<div class="small muted">expires week ${t.expires}</div>` : ""}</div>
      <div class="row">${fileBtn("Read", `investors/termsheets/${t.id}.txt`)}${t.status === "open" ? btn("Negotiate", `ts negotiate ${t.id}`, { cls: "small" }) + btn("Accept", `ts accept ${t.id}`, { cls: "small primary" }) + btn("Decline", `ts decline ${t.id}`, { cls: "small danger" }) : ""}</div></div></div>`).join("");
  const cap = s.captable.map((h) => `<tr><td>${esc(h.name)}</td><td class="num">${h.shares.toLocaleString("en-US")}</td><td class="num">${pct(h.pct)}</td><td class="num">${h.invested ? money(h.invested) : ""}</td></tr>`).join("");
  const safes = s.safes.map((x) => `<div class="small">SAFE ${esc(x.investor)}: ${money(x.amount)}, cap ${money(x.cap)} (~${pct(x.amount / x.cap)} if converted at the cap)</div>`).join("");
  const loans = s.loans.map((l) => `<div class="small">${esc(l.lender)} (${esc(l.kind)}): balance ${money(l.balance)}, ${money(l.payment)}/week${l.guarantee ? " · " + pill("personal guarantee", "bad") : ""}</div>`).join("");
  const offers = s.loan_offers.map((o) => `<div class="list-item"><div class="spread"><div><b>${esc(o.lender)}</b> ${pill(o.kind)}<div class="small">${money(o.amount)}</div></div>
      <div class="row">${fileBtn("Terms", `finance/bank/${o.key}.txt`)}${btn("Apply (3h)", `loan apply ${o.key}`, { cls: "small" })}</div></div></div>`).join("");
  const o = s.offer;
  const mna = `<div class="card"><div class="card-head"><h2>Selling the company</h2></div>${o ? `<p><b>${esc(o.buyer)}</b> offers <b>${money(o.price)}</b> (${o.kind}) - ${o.status}${o.status === "diligence" ? `, closing week ${o.close_week}` : ""}</p>
      <div class="row">${btn("Who gets what", "mna", { cls: "small" })}${o.status === "open" ? btn("Negotiate", "mna negotiate", { cls: "small" }) + btn("Accept LOI", "mna accept", { cls: "small primary" }) + btn("Decline", "mna decline", { cls: "small danger" }) : ""}</div>`
    : `<div class="row">${btn("Explore an acquisition (6h)", "mna explore")}</div>`}
    <div class="row" style="margin-top:8px"><input type="number" id="in-wf" placeholder="sale price" step="100000" min="0"> <button data-cmdtpl="waterfall {in-wf}">Simulate a sale</button></div></div>`;
  return `<div class="grid g2"><div class="stack">${deck}<div class="card"><h2>Investors you know</h2>${inv || '<p class="empty">None yet - try Network.</p>'}</div>
    <div class="card"><h2>Term sheets</h2>${ts || '<p class="empty">They arrive a week or two after a pitch that went well.</p>'}</div></div>
    <div class="stack"><div class="card"><div class="card-head"><h2>Cap table</h2><span class="small muted">you own ${pct(s.kpi.founder_pct)}</span></div><table><thead><tr><th>holder</th><th class="num">shares</th><th class="num">%</th><th class="num">invested</th></tr></thead><tbody>${cap}</tbody></table>${safes}</div>
    <div class="card"><h2>Loans</h2>${loans || '<p class="empty small">No loans.</p>'}${offers || '<p class="small muted">Banks make offers once you look bankable.</p>'}</div>${mna}</div></div>`;
}

function viewTeam(s) {
  const g = s.game;
  const people = s.hires.map((h) => `<div class="list-item"><div class="spread"><div><b>${esc(h.name)}</b> ${pill(h.role)} ${h.active ? pill("on the team", "good") : ""}
      <div class="small">${money(h.cost)}/week${h.equity ? ` · ${pct(h.equity)} equity (vesting)` : ""}</div><div class="small muted">${esc(h.blurb)}</div></div>
      ${h.active ? btn("Let go", `fire ${h.key}`, { cls: "small danger" }) : btn("Hire", `hire team/candidates/${h.key}.txt`, { cls: "small" })}</div></div>`).join("");
  return `<div class="grid g2"><div class="card"><h2>You</h2><p>Energy <b>${g.energy}/100</b> · ${g.hours} of ${g.hours_max} hours left this week</p>${barHtml(g.energy / 100, g.energy > 60 ? "good" : g.energy > 30 ? "warn" : "bad")}
    <div class="row" style="margin-top:10px">${btn("Rest (10h, +14 energy)", "rest")} ${btn("Crunch (+15h, -12 energy)", "crunch", { cls: "ghost" })}</div>
    <p class="small muted">Energy at 0 is burnout - the run ends. Unused hours are lost when the week ends.</p></div>
    <div class="card"><h2>Candidates</h2>${people}</div></div>`;
}

function viewInbox(s) {
  const items = s.emails.map((e) => {
    const action = e.open && e.kind === "decision" ? btn("Reply", `reply ${e.path}`, { cls: "small primary" })
      : e.open && e.kind === "challenge" ? `<button class="small" data-tab="learn">Answer in Learn</button>` : "";
    return `<div class="list-item"><div class="spread"><div>${e.open ? "● " : ""}<b>${esc(e.subject)}</b><div class="small muted">${esc(e.sender)} · week ${e.week}</div></div>
      <div class="row">${e.exists ? fileBtn("Read", e.path) : pill("archived")} ${action}</div></div></div>`;
  }).join("");
  return `<div class="card"><div class="card-head"><h2>Inbox</h2><span class="small muted"></span></div>${items || '<p class="empty">Empty.</p>'}</div>`;
}

/* ------------------------------------------------------------------ AGENTS */
function renderAgents(s) {
  const g = s.game;
  const statusOf = (f) => f.shipped ? pill(`live · quality ${Math.round(f.quality * 100)}%`, "good") : f.progress > 0 ? pill(`${Math.round(f.progress * 100)}% built`, "warn") : pill("idea");
  const rows = s.features.map((f) => `<tr class="feature-row ${ui.feature === f.key ? "selected" : ""}"><td><b>${esc(f.title)}</b><div class="small muted">${f.key} · size ${f.size}${f.asked ? " · " : ""}${f.asked ? '<span class="good">asked for by customers</span>' : ""}</div></td>
      <td>${statusOf(f)}</td><td>${f.shipped ? "" : `<button class="small" data-feature="${f.key}">${f.spec ? "Open spec" : "Write spec"}</button>`}</td></tr>`).join("");
  const health = `<div class="card"><h2>Codebase health</h2>
    <div class="spread small"><span>Technical debt</span><b>${g.debt}/100</b></div>${barHtml(g.debt / 100, g.debt > 50 ? "bad" : g.debt > 25 ? "warn" : "good")}
    <div class="spread small" style="margin-top:6px"><span>Bugs in production</span><b>${g.prod_bugs}</b></div>
    <div class="spread small"><span>Compute spent</span><b>${money(g.compute_total)}</b></div>
    <div class="row" style="margin-top:10px">${btn("Fix bugs (4h)", "fix", { cls: "small" })} ${btn("Refactor (6h)", "refactor", { cls: "small" })}</div></div>`;
  const ups = s.upgrades.map((u) => `<div class="list-item"><div class="spread"><div><b>${esc(u.title)}</b> ${u.installed ? pill("installed", "good") : ""}<div class="small muted">${esc(u.what)}</div></div>
      ${u.installed ? "" : btn(`${u.hours}h${u.cash ? " + " + money(u.cash) : ""}`, `upgrade ${u.key}`, { cls: "small", disabled: !u.available, title: u.available ? `$ upgrade ${u.key}` : `needs ${u.requires}` })}</div></div>`).join("");
  const runs = s.runs.slice().reverse().map(renderRun).join("");
  $("#view-agents").innerHTML = `<div class="grid g2">
    <div class="stack"><div class="card"><div class="card-head"><h2>Roadmap</h2>${fileBtn("roadmap.md", "product/roadmap.md")}</div>
      ${g.idea ? `<table><tbody>${rows}</tbody></table>` : '<p class="empty">Pick an idea first (Company → Customers). You can\'t specify a product you haven\'t chosen.</p>'}</div>
      ${ui.feature ? renderSpecEditor(s) : '<div class="card"><h2>How building works</h2><p>1. Write a <b>spec</b> for a feature customers asked for. 2. <b>Run agents</b> on it. 3. Check their evidence and <b>review</b>. 4. <b>Merge</b> to ship it.</p><p class="small muted">Agents do exactly what the spec says. Point the Context section at real interview notes.</p></div>'}
    </div>
    <div class="stack"><div class="card"><h2>Agent runs</h2>${runs || '<p class="empty">No runs yet.</p>'}</div>${health}<div class="card"><h2>Workflow upgrades</h2>${ups}</div></div>
  </div>`;
  const ta = $("#spec-text");
  if (ta) ta.addEventListener("input", () => { ui.specText = ta.value; ui.specDirty = true; $("#spec-state").textContent = SPEC_STATE.dirty; });
}

const SPEC_STATE = { dirty: "unsaved - saved for you before the next command", clean: "saved" };
function renderSpecEditor(s) {
  const f = s.features.find((x) => x.key === ui.feature);
  const others = s.features.filter((x) => x.spec && x.key !== f.key);
  const model = s.default_model;
  if (!f.spec) {
    return `<div class="card"><div class="card-head"><h2>Spec: ${esc(f.title)}</h2><button class="ghost small" data-feature="">close</button></div>
      <p>No spec yet. Start from the template${others.length ? " or copy the structure of one you wrote" : ""}.</p>
      <div class="row">${btn("New spec from template", `spec new ${f.key}`, { cls: "primary" })}
      ${others.length ? `<select id="in-from">${others.map((o) => `<option value="${esc(o.spec)}">${esc(o.title)}</option>`).join("")}</select> <button data-cmdtpl="spec new ${f.key} --from {in-from}">Copy structure</button>` : ""}</div></div>`;
  }
  const waiting = s.runs.find((r) => r.feature === f.key && !r.merged && !r.discarded);
  return `<div class="card"><div class="card-head"><h2>Spec: ${esc(f.title)}</h2><div class="row"><code class="small">${esc(f.spec)}</code><button class="ghost small" data-feature="">close</button></div></div>
    <textarea class="spec" id="spec-text" spellcheck="true" ${ui.specFor === f.spec ? "" : "disabled"}>${ui.specFor === f.spec ? esc(ui.specText) : "Loading..."}</textarea>
    <div class="row" style="margin-top:8px"><button data-spec-save>Save</button><button data-spec-check>Save & check spec</button>
      <span class="small muted" id="spec-state">${ui.specDirty ? SPEC_STATE.dirty : SPEC_STATE.clean}</span></div>
    ${ui.specCheck ? `<div class="output" style="margin-top:10px;background:var(--term-bg);color:var(--term-text);padding:10px;border-radius:8px">${ui.specCheck}</div>` : ""}
    <h3 style="margin-top:14px">Run agents on this spec</h3>
    <div class="row"><label>Agents <select id="in-agents">${[1, 2, 3, 4, 5, 6].map((n) => `<option>${n}</option>`).join("")}</select></label>
      <label>Model <select id="in-model"><option ${model === "fast" ? "selected" : ""}>fast</option><option ${model === "smart" ? "selected" : ""}>smart</option></select></label>
      <button class="primary" data-cmdtpl="agent run ${esc(f.spec)} --agents {in-agents} --model {in-model}" ${waiting ? "disabled title='review or merge the waiting run first'" : ""}>Run agents</button></div>
    <p class="small muted">fast: €${s.models.fast.cost_per_point}/work point, up to ${s.models.fast.points_per_agent} points per agent · smart: €${s.models.smart.cost_per_point}/point, up to ${s.models.smart.points_per_agent}, fewer bugs. More agents than tasks in the spec = conflicts.</p></div>`;
}

function renderRun(r) {
  const state = r.merged ? pill("merged", "good") : r.discarded ? pill("discarded") : pill("waiting for you", "warn");
  const open = !r.merged && !r.discarded;
  const current = ui.runFile[r.id];
  const tabs = r.files.map((f) => `<button class="small ${current && current.name === f ? "primary" : "ghost"}" data-runfile="${r.id}/${f}">${f}</button>`).join("");
  return `<div class="list-item"><div class="spread"><div><b>${r.id}</b> · ${esc(r.title)} ${state}
      <div class="small muted">week ${r.week} · ${r.agents}× ${r.model} · spec ${r.spec_score}/100 · did ${Math.round(r.work * 100)}% · ${money(r.cost)} · review: ${r.review}</div></div>
      ${open ? `<div class="row">${btn("Review (2h)", `review ${r.id}`, { cls: "small" })}${btn("Deep review (5h)", `review ${r.id} --deep`, { cls: "small" })}${btn("Merge", `merge ${r.id}`, { cls: "small primary" })}${btn("Discard", `agent discard ${r.id}`, { cls: "small danger" })}</div>` : ""}</div>
    ${open || current ? `<div class="filetabs">${tabs}</div>` : ""}${current ? `<pre class="plain small">${esc(current.content)}</pre>` : ""}</div>`;
}

async function openFeature(key) {
  if (!(await keepSpec())) return;
  ui.feature = key || null;
  ui.specCheck = ui.specFor = ui.specText = "";
  renderAgents(ui.state);
  await loadSpec();
}

/* the file is the truth: read it again after every command, unless there are unsaved edits */
async function loadSpec() {
  const find = () => ui.state && ui.state.features.find((x) => x.key === ui.feature);
  const f = find();
  if (!f || !f.spec || ui.specDirty) return;
  const res = await api("/api/file?path=" + encodeURIComponent(f.spec)).catch(() => null);
  const now = find();
  if (!res || ui.specDirty || !now || now.spec !== f.spec) return;
  if (ui.specFor === f.spec && ui.specText === res.content) return;
  ui.specFor = f.spec; ui.specText = res.content;
  if (ui.tab === "agents") renderAgents(ui.state);
}

/* save unsaved spec edits; false = it failed, so don't go on */
async function keepSpec() {
  if (!ui.specDirty) return true;
  try { await saveSpec(false); return true; } catch (e) { alert("Your spec could not be saved: " + e.message); return false; }
}

async function saveSpec(check) {
  const f = ui.state.features.find((x) => x.key === ui.feature);
  if (!f || !f.spec || ui.specFor !== f.spec) { ui.specDirty = false; return; }
  const text = ui.specText;
  await api("/api/file", { path: f.spec, content: text });
  if (ui.specText === text) ui.specDirty = false;
  if (check) {
    const res = await api("/api/command", { line: `spec check ${f.spec}` });
    appendTerminal(res.html);
    ui.specCheck = res.html;
    if (res.state) ui.state = res.state;
  }
  renderAll();
}

/* ------------------------------------------------------------------ LEARN */
const SHELF = {
  principle: "Principle - true in any year and any country",
  practice: "Current practice - the problem is permanent, the tools change",
  rules: "Law & numbers - dated; re-check the official source before acting",
};
const LEARN_SUBS = [["course", "🧗 Course"], ["current", "What's current"], ["path", "Map & notebook"], ["labs", "🎛 Concept lab"], ["videos", "▶ Videos"], ["library", "Library"]];
async function renderLearn(s) {
  if (!ui.media) ui.media = await api("/api/media");
  if (activeLab && ui.learnSub === "labs" && activeLab.meta.id === ui.lab && $("#learn-body")) return;   // don't restart a lab being played
  const subs = LEARN_SUBS.map(([k, label]) => `<button class="${ui.learnSub === k ? "active" : ""}" data-learn="${k}">${label}</button>`).join("");
  if (ui.learnSub === "path") return renderLearnPath(s, subs);
  $("#view-learn").innerHTML = `<div class="subtabs">${subs}</div><div id="learn-body"></div>`;
  const body = $("#learn-body");
  const page = { course: renderCourse, current: renderCurrent, library: renderLibrary }[ui.learnSub];
  if (page) { closeLab(); body.innerHTML = page(s); }
  else if (ui.learnSub === "videos") renderVideos(body, ui.media, s);
  else if (ui.lab) renderLab(body, ui.media, ui.lab, s);
  else renderLabGallery(body, ui.media);
}

function openLab(id) {
  closeLab();
  ui.learnSub = "labs"; ui.lab = id || null;
  switchTab("learn");
  window.scrollTo(0, 0);
}
/* `lab churn` typed as a command prints its text like any command, and here it also opens the lab */
async function openLabFromCommand(line) {
  const m = /^\s*lab\s+(\w+)\s*$/.exec(line || "");
  if (!m) return;
  if (!ui.media) ui.media = await api("/api/media");
  const hit = ui.media.labs.find((x) => x.id === m[1]) || ui.media.labs.find((x) => x.terms.includes(m[1]) || x.lessons.includes(m[1]));
  if (hit) { $("#drawer").hidden = true; padForDrawer(); openLab(hit.id); }
}
/* notebook text -> HTML with clickable links and lab buttons */
const linkify = (text) => esc(text).replace(/https:\/\/[^\s<]+/g, (u) => `<a href="${u}" target="_blank" rel="noopener noreferrer">${u}</a>`)
  .replace(/play: lab (\w+)/g, (_, id) => `<button class="small" data-lab="${id}">play: lab ${id}</button>`);

async function renderLearnPath(s, subs) {
  closeLab();
  if (!ui.glossary) ui.glossary = await api("/api/glossary");
  const gl = ui.glossary, p = s.profile;
  const tips = s.guide.tips.map((t) => `<li>${subjectTag(t.subject)} ${esc(t.text)}</li>`).join("");
  const tutor = `<div class="card"><h2>Tutor</h2>${s.guide.mission ? `<p>${subjectTag(s.guide.mission.subject)} <b>Mission ${s.guide.mission.n}: ${esc(s.guide.mission.title)}</b><br>${esc(s.guide.mission.why)}</p><p><code>${esc(s.guide.mission.how)}</code></p>` : ""}
    ${tips ? `<ul>${tips}</ul>` : ""}</div>`;
  const chal = s.challenges.map(challengeCard).join("");
  const practice = `<div class="card"><div class="card-head"><h2>Practice</h2>${btn("Quiz with your advisor (1h)", "quiz", { cls: "small" })}</div>
    <p class="small muted">Three questions on terms you haven't mastered yet. A term counts as mastered after two right answers.</p>
    <h3>Challenges</h3>${chal || '<p class="empty small">Your mentor sends one every few weeks.</p>'}</div>`;
  const nbChip = (n) => `<button class="chip met ${n.status}" data-nb="${n.key}">${esc(n.name)}</button>`;
  const notebook = Object.keys(SUBJECT_LABEL).map((k) => {
    const mine = s.notebook.filter((n) => n.subject === k).reverse();
    return mine.length ? `<div class="nbgroup">${subjectTag(k)} <span class="small muted">${mine.length}</span><div class="chips">${mine.map(nbChip).join("")}</div></div>` : "";
  }).join("");
  const reader = ui.nbKey ? `<pre class="plain" id="nb-reader" style="margin-top:10px">${linkify(ui.nbText)}</pre>` : "";
  const nbCard = `<div class="card"><div class="card-head"><h2>Founder's Notebook</h2><span class="small muted">${s.notebook.length} entries this run</span></div>
    ${notebook || '<span class="empty">Empty so far.</span>'}${reader}</div>`;
  const tiers = gl.tiers.map((t) => {
    const mastered = t.terms.filter((x) => x.status === "mastered").length;
    return `<div class="list-item"><div class="spread"><span>${subjectTag(t.subject)} <b>Stage ${t.tier}: ${esc(t.title)}</b></span><span class="small">${mastered}/${t.terms.length} mastered</span></div>${barHtml(mastered / t.terms.length, "good")}
      <div class="chips" style="margin-top:6px">${t.terms.map((x) => `<span class="chip ${x.status} ${x.met ? "met" : ""}" ${x.met ? `data-nb="${x.id}"` : ""} title="${SHELF[x.shelf]}">${esc(x.name)}${x.shelf === "rules" ? " §" : x.shelf === "practice" ? " ~" : ""}</span>`).join("")}</div></div>`;
  }).join("");
  const bars = Object.entries(p.subjects).filter(([k]) => k !== "terminal").map(([k, x]) => `<div class="subjectbar s-${k}">${subjectTag(k)}<div class="bar"><i style="width:${(100 * x.mastered / x.total).toFixed(0)}%"></i></div><span class="small">${x.mastered}/${x.total}</span></div>
    <div class="small muted subjectabout">${esc(s.subjects[k].about)}</div>`).join("");
  const map = `<div class="card"><div class="card-head"><h2>Your two pillars</h2><span class="small muted">mastered, over all runs</span></div>${bars}</div>
    <div class="card"><div class="card-head"><h2>Curriculum</h2><span class="small">${p.mastered}/${p.terms} terms mastered</span></div>
    <p class="small"><span class="chip mastered">mastered</span> <span class="chip practiced">practiced</span> <span class="chip seen">seen</span> <span class="chip unseen">not met yet</span></p>
    <p class="small muted">Unmarked terms are principles: true in any year, learn them once. <b>~</b> current practice: the problem is permanent, tools change. <b>§</b> law &amp; numbers: dated - re-check before acting.</p>
    ${tiers}</div>`;
  $("#view-learn").innerHTML = `<div class="subtabs">${subs}</div>${renderMap(s)}<div class="grid g2"><div class="stack">${tutor}${practice}${nbCard}</div><div class="stack">${map}</div></div>`;
}

/* The course: two pillars practised on the learner's own product, plus the optional library */
const tick = (ok) => `<span class="${ok ? "good" : "muted"}">${ok ? "✔" : "○"}</span>`;

function missionStep(x) {
  if (x.say) return `<li>Say to Claude: <button class="small ghost" data-copy="${esc(x.text)}">Copy</button><pre class="plain small say">${esc(x.text)}</pre></li>`;
  const [cmd, note] = x.text.split(/\s+# /);
  return `<li>${/^[a-z.]/.test(x.text) ? `<code>${esc(cmd)}</code> <span class="small muted">${esc(note || "")}</span>` : esc(x.text)}</li>`;
}

function missionCard(m, next) {
  const body = m.asks_product
    ? `<p class="small">This mission is about your product, so first:</p>${btn("What are you building?", "course product", { cls: "small" })}`
    : `<ol class="coursesteps">${m.steps.map(missionStep).join("")}</ol>
      ${m.files.map((f) => `<p class="small"><b>${esc(f.path)}</b> <button class="small ghost" data-copy="${esc(f.content)}">Copy</button></p><pre class="plain small">${esc(f.content)}</pre>`).join("")}
      ${m.example ? `<details style="margin-top:8px"><summary class="small">A finished example: the exam planner</summary><pre class="plain small">${esc(m.example)}</pre></details>` : ""}
      <p class="small"><b>Proof.</b> ${esc(m.ask)}</p>${m.done ? pill("done", "good") : btn("I did it: paste the proof", `course done ${m.id}`, { cls: "small" })}`;
  return `<details class="list-item" ${m.id === next ? "open" : ""}><summary>${tick(m.done)} <b>${m.id} · ${esc(m.title)}</b></summary><p class="small">${esc(m.why)}</p>${body}</details>`;
}

/* a challenge or drill that is open: its task, a button per file, and the answer */
function challengeCard(c) {
  const files = (c.files || []).slice(0, 10).map((f) => c.needs_value ? fileBtn(esc(f.split("/").pop()), f, "small")
    : btn(`Open ${esc(f.split("/").pop())}`, `nano ~/company/${f}`, { cls: "small" })).join(" ");
  const reply = c.needs_value ? `<input id="in-${c.id}" placeholder="your answer"> <button class="small primary" data-cmdtpl="answer ${c.id} {in-${c.id}}">Answer</button>`
    : btn("Check my work", `answer ${c.id}`, { cls: "small primary" });
  return `<div class="list-item">${subjectTag(c.subject)} <b>${c.id} · ${esc(c.title)}</b> ${c.state === "done" ? pill("solved", "good") : ""}<div class="small">${esc(c.text)}</div>
    ${c.state !== "open" ? "" : `${files && !c.terminal ? `<div class="row" style="margin-top:6px">${files}</div>` : ""}<div class="row" style="margin-top:6px">${reply}
      ${c.terminal ? '<button class="ghost small" data-tab="terminal">Open terminal</button>' : ""}</div>`}</div>`;
}

/* one stage of the course, or one shelf of the library */
function stageBody(s, st) {
  const c = s.course, p = st.progress, shelf = st.pillar === "terminal";
  const card = (title, count, body) => body ? `<div class="card"><div class="card-head"><h2>${title}</h2><span class="small">${count}</span></div>${body}</div>` : "";
  const missions = st.missions.map((m) => missionCard(m, c.next)).join("");
  const drills = st.drills.map((d) => {
    const open = d.open && s.challenges.find((x) => x.id === d.id);
    return `<div class="list-item"><div class="spread"><span>${tick(d.done)} <b>${d.id} · ${esc(d.title)}</b></span>${btn(d.open ? "Start over" : "Start", `course drill ${d.id}`, { cls: "small" })}</div></div>${open ? challengeCard(open) : ""}`;
  }).join("");
  const lessons = st.lessons.map((l) => `<div class="spread small courselesson"><span>${tick(["practiced", "mastered"].includes(l.status))} ${esc(l.title)}</span>
      <button class="small ghost" data-try="${esc(l.try)}">Try</button></div>`).join("");
  const ideas = st.ideas.map((x) => `<button class="chip small" data-nb="${esc(x.id)}">${tick(x.done)} ${esc(x.title)}</button>`).join(" ");
  const src = st.sources.length ? `<details><summary class="small">Sources</summary><ul class="small">${st.sources.map((x) => `<li><a href="${esc(x.url)}" target="_blank" rel="noopener noreferrer">${esc(x.title)}</a></li>`).join("")}</ul></details>` : "";
  const line = (label, text) => text ? `<br><b>${label}:</b> ${esc(text)}` : "";
  const about = `<h3>${shelf ? "Library" : "Stage"} ${st.n}: ${esc(st.title)}</h3><p><i>${esc(st.picture)}</i></p><p>${esc(st.goal)}</p>
    <p class="small"><b>What lasts:</b> ${esc(st.lasts)}${line("Tools we use for it now", st.tools)}${line("In the game", st.game.replace(/`/g, ""))}${line("For your product", st.yours)}${line("In the example, the exam planner", st.example)}</p>${src}`;
  if (st.state === "planned") return { about: about + '<p class="empty small">This stage is planned, not built yet.</p>', cards: "" };
  const where = shelf ? "Type these in your real terminal, in a second window." : 'These happen in the Claude app: <a href="https://claude.ai/code" target="_blank" rel="noopener noreferrer">claude.ai/code</a>.';
  const cards = `<div class="grid g2"><div class="stack">${card(shelf ? "In your own terminal" : "On your own product", `${p.missions}/${p.missions_total}`,
      `<p class="small muted">${where} The game cannot see what you do there; you paste one line back, and it is not kept.</p>${missions}`)}</div>
    <div class="stack">${card(shelf ? "Puzzles" : "Drills: small disasters, safe to fail", `${p.drills}/${p.drills_total}`, drills)}
      ${card("Ideas from the game", `${p.ideas}/${p.ideas_total}`, ideas && `<div class="row">${ideas}</div>`)}
      ${card(shelf ? "Lessons" : "The few commands worth knowing", `${p.lessons}/${p.lessons_total}`, lessons)}</div></div>`;
  return { about, cards };
}

function renderCourse(s) {
  const c = s.course;
  if (ui.stage === undefined) ui.stage = Math.max(0, c.stages.findIndex((x) => x.missions.some((m) => m.id === c.next)));
  const step = (x) => { const i = c.stages.indexOf(x); return `<button class="mapstep ${i === ui.stage ? "open" : ""} ${x.state === "ready" ? "here" : ""}" data-stage="${i}">
      <span class="n">${x.n}</span><span>${esc(x.title)}${x.state === "ready" ? "" : '<br><span class="small muted">planned</span>'}</span></button>`; };
  const known = s.profile.subjects.startup;
  const pillars = Object.entries(c.pillars).map(([k, title]) => `<div class="pillar"><div class="small">${subjectTag(k)} <b>${esc(title)}</b>${k === "startup"
      ? ` <span class="muted">learned by playing: ${known.mastered}/${known.total} words mastered</span>` : ""}</div>
      <div class="mapsteps coursemap">${c.stages.filter((x) => x.pillar === k).map(step).join("")}</div></div>`).join("");
  const building = c.product.kind
    ? `<p class="small">You are building <b>${esc(c.product.name)}</b>${c.product.kind === "example" ? " (the course's example)" : ""}, for ${esc(c.product.who)}. ${btn("Change", "course product change", { cls: "small ghost" })}</p>` : "";
  const body = stageBody(s, c.stages[ui.stage]);
  return `<div class="card founder-map"><div class="card-head"><h2>The course</h2><span class="small muted">two pillars, one real product</span></div>
    ${building}${pillars}${body.about}</div>${body.cards}`;
}

function renderLibrary(s) {
  const shelves = s.course.library, i = ui.shelf || 0, body = stageBody(s, shelves[i]);
  const steps = shelves.map((x, k) => `<button class="mapstep ${k === i ? "open" : ""}" data-shelf="${k}"><span class="n">${x.n}</span><span>${esc(x.title)}</span></button>`).join("");
  return `<div class="card founder-map"><div class="card-head"><h2>${subjectTag("terminal")} The library</h2><span class="small muted">optional</span></div>
    <p class="small">Nothing here is required. Take a book from it on the day you need it.</p><div class="mapsteps coursemap">${steps}</div>${body.about}</div>${body.cards}`;
}

function renderCurrent(s) {
  const c = s.course.current;
  const rows = c.rows.map((r) => `<div class="card"><h2>${esc(r.title)}</h2><p><b>Lasts:</b> ${esc(r.lasts)}</p><p><b>Now:</b> ${esc(r.now)}</p>
    <ul class="small">${r.sources.map((x) => `<li><a href="${esc(x.url)}" target="_blank" rel="noopener noreferrer">${esc(x.title)}</a></li>`).join("")}</ul></div>`).join("");
  return `<div class="card founder-map"><div class="card-head"><h2>What's current</h2></div><p>Learn the first line of each card once. The second line changes every few months.</p>
    <p class="small ${c.stale ? "warn" : "muted"}">${esc(c.note)}</p></div><div class="grid g2">${rows}</div>`;
}

/* The Founder's map: the real-world journey, with "you are here" from the game state */
function renderMap(s) {
  const mp = s.map;
  if (ui.mapOpen === undefined) ui.mapOpen = mp.here;
  const steps = mp.phases.map((p, i) => `<button class="mapstep ${i === mp.here ? "here" : i < mp.here ? "past" : ""} ${i === ui.mapOpen ? "open" : ""}" data-map="${i}">
      <span class="n">${i < mp.here ? "✔" : i + 1}</span><span>${esc(p.title.replace(/^\d+\. /, ""))}</span></button>`).join("");
  const p = mp.phases[ui.mapOpen];
  const list = (xs) => `<ul>${xs.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>`;
  const cross = Object.entries(p.crossing).map(([k, v]) => `<div class="cross">${subjectTag(k)}<span>${esc(v)}</span></div>`).join("");
  const src = p.sources.length ? `<details><summary class="small">Sources (checked ${esc(mp.checked)})</summary><ul class="small">${p.sources.map((x) => `<li><a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.title)}</a> <span class="muted">[${x.kind}]</span></li>`).join("")}</ul></details>` : "";
  const terms = p.terms.map((t) => { const met = s.notebook.find((n) => n.key === t); return met ? `<button class="chip met ${met.status}" data-nb="${t}">${esc(met.name)}</button>` : `<span class="chip unseen" title="unlocks when the situation arises in the game">${esc(t.replace(/_/g, " "))}</span>`; }).join("");
  return `<div class="card founder-map"><div class="card-head"><h2>The Founder's map</h2><span class="small muted">the real journey of a solo founder · Italy/EU · checked ${esc(mp.checked)} · terminal: <code>map</code></span></div>
    <div class="mapsteps">${steps}</div>
    <div class="mapbody"><div><h3>${esc(p.title)} ${ui.mapOpen === mp.here ? pill("you are here", "accent") : ""}</h3><p>${esc(p.goal)}</p>
      <h4>What the work really is</h4>${list(p.work)}<h4>Time and numbers</h4><p>${esc(p.time)}</p><h4>Italy &amp; EU</h4>${list(p.italy)}</div>
      <div><h4>Where the two pillars meet</h4>${cross}<h4>You're done when</h4><p>${esc(p.done_when)}</p><h4>The classic mistake</h4><p class="warn">${esc(p.trap)}</p>
      <h4>Practise it in the game</h4><p>${p.game.map((c) => `<code>${esc(c)}</code>`).join(" ")}</p><h4>Notebook</h4><div class="chips">${terms}</div>${src}</div></div></div>`;
}

async function openNotebook(key) {
  ui.nbKey = key;
  ui.nbText = (await api("/api/notebook?key=" + encodeURIComponent(key))).text;
  ui.learnSub = "path";
  if (ui.tab !== "learn") switchTab("learn");
  await renderLearn(ui.state);
  const r = $("#nb-reader");
  if (r) r.scrollIntoView({ block: "center" });
}

/* ------------------------------------------------------------------ TERMINAL */
function appendTerminal(html) {
  const log = $("#term-log");
  const div = document.createElement("div");
  div.className = "output";
  div.innerHTML = html;
  log.appendChild(div);
  while (log.children.length > 400) log.removeChild(log.firstChild);
  const t = $("#terminal");
  t.scrollTop = t.scrollHeight;
}

function setupTerminal() {
  const input = $("#term-input");
  $("#term-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const line = input.value;
    input.value = "";
    $("#term-complete").textContent = "";
    if (!line.trim()) return;
    ui.termHistory.push(line);
    ui.termIndex = ui.termHistory.length;
    if (line.trim() === "clear") { $("#term-log").innerHTML = ""; return; }
    runCommand(line, { quiet: true, recalled: !!ui.recalled });
    ui.recalled = false;
  });
  input.addEventListener("keydown", async (e) => {
    if (e.key === "ArrowUp" && ui.termIndex > 0) { ui.recalled = true; ui.termIndex--; input.value = ui.termHistory[ui.termIndex]; e.preventDefault(); }
    else if (e.key === "ArrowDown") { ui.termIndex = Math.min(ui.termHistory.length, ui.termIndex + 1); input.value = ui.termHistory[ui.termIndex] || ""; e.preventDefault(); }
    else if (e.key === "l" && e.ctrlKey) { $("#term-log").innerHTML = ""; e.preventDefault(); }
    else if (e.key === "Tab") {
      e.preventDefault();
      const text = input.value.slice(0, input.selectionStart);
      const res = await api("/api/complete?text=" + encodeURIComponent(text));
      const opts = res.options || [];
      if (!opts.length) return;
      const prefix = opts.reduce((a, b) => { let i = 0; while (i < a.length && a[i] === b[i]) i++; return a.slice(0, i); });
      const head = text.slice(0, text.length - res.fragment.length);
      if (opts.length === 1 || prefix.length > res.fragment.length) {
        input.value = head + (opts.length === 1 ? opts[0] : prefix) + input.value.slice(input.selectionStart);
        $("#term-complete").textContent = "";
      } else {
        $("#term-complete").textContent = opts.join("   ");
      }
    }
  });
  $("#terminal").addEventListener("click", () => { if (!window.getSelection().toString()) input.focus(); });
}

/* ------------------------------------------------------------------ questions & modals */
function openModal(title, html) {
  $("#modal-title").textContent = title;
  $("#modal-body").innerHTML = html;
  $("#modal").hidden = false;
}
function closeModal() { $("#modal").hidden = true; ui.question = null; }
function closeModalIfQuestion() { if ($("#modal").dataset.kind === "question") { $("#modal").hidden = true; $("#modal").dataset.kind = ""; } }

function openQuestion(q) {
  ui.question = q;
  ui.focus = q.default || 0;
  $("#modal").dataset.kind = "question";
  // show the conversation so far (e.g. the investor's earlier questions) above the question
  const context = $("#drawer-out").innerHTML;
  const lastLines = context ? `<div class="output qcontext" style="max-height:34vh;overflow:auto;background:var(--term-bg);color:var(--term-text);padding:8px 10px;border-radius:8px;margin-top:8px">${context}</div>` : "";
  setTimeout(() => { const c = document.querySelector(".qcontext"); if (c) c.scrollTop = c.scrollHeight; }, 0);
  if (q.kind === "choose") {
    openModal(q.title, `${lastLines}<div class="choices">${q.options.map((o, i) => `<button data-choice="${i}" class="${i === ui.focus ? "focus" : ""}"><span class="muted">${i + 1}.</span> ${esc(o)}</button>`).join("")}</div>
      <p class="small muted">↑/↓ and Enter, or press a number.</p>`);
  } else if (q.kind === "ask") {
    openModal(q.title, `${lastLines}<form id="ask-form" class="row" style="margin-top:12px"><input id="ask-input" style="flex:1" autocomplete="off" placeholder="${/^Paste/.test(q.title) ? "paste here" : /^course/.test(ui.lastLine) ? "your answer" : "your answer, e.g. 12k, 8%, 3.5"}"><button class="primary">Answer</button></form>`);
    setTimeout(() => $("#ask-input").focus(), 30);
  } else if (q.kind === "edit") {
    openModal("Editing " + q.title, `<textarea class="spec" id="edit-text">${esc(q.text)}</textarea><div class="row" style="margin-top:8px"><button class="primary" data-edit-save>Save</button><button data-edit-cancel>Cancel</button></div>`);
  }
}

async function openFile(path) {
  try {
    const res = await api("/api/file?path=" + encodeURIComponent(path));
    $("#modal").dataset.kind = "file";
    openModal(path, `<pre class="plain">${esc(res.content)}</pre><p class="small muted">In the terminal: <code>cat ${esc(path)}</code></p>`);
  } catch (e) { openModal(path, `<p class="bad">${esc(e.message)}</p>`); }
}

function showDebrief(html) {
  $("#modal").dataset.kind = "debrief";
  openModal("The run is over", `<div class="output">${html}</div><div class="row" style="margin-top:12px"><button class="primary" data-newrun>Start the next run</button></div>`);
}

/* ------------------------------------------------------------------ start screen */
async function showStart() {
  const info = await api("/api/start-info");
  if (info.question) return resumeQuestion(info.question);
  $("#start").hidden = false;
  const scen = info.scenarios.map((sc) => `<label class="scenario"><input type="radio" name="scenario" value="${sc.id}" ${sc.id === info.recommended ? "checked" : ""}>
      <div><b>${esc(sc.company)}</b> ${sc.id === info.recommended ? pill("recommended", "accent") : ""} ${sc.played ? pill(`played ${sc.played}×`) : ""}<div class="small">${esc(sc.tagline)}</div></div></label>`).join("");
  const p = info.profile;
  $("#start-body").innerHTML = `${info.save ? `<div class="card" style="margin:14px 0"><div class="spread"><div><b>Continue ${esc(info.save.company)}</b><div class="small muted">run ${info.save.run}, week ${info.save.week}</div></div><button class="primary" data-start="continue">Continue</button></div></div>` : ""}
    <div class="card"><h2>${info.save ? "Or start a new run" : "Start your first run"}</h2>
    ${info.first_run ? '<p>Your first run is a guided tutorial with <b>Focusly</b>, a study app for students.</p>' : `<p class="small muted">Recommended: the company that practises what you haven't done yet.</p>${scen}`}
    ${info.save ? '<p class="small warn">Starting a new run replaces the saved one.</p>' : ""}
    <button class="${info.save ? "" : "primary"}" data-start="new">Start new run</button></div>
    <p class="small muted" style="margin-top:12px">Progress across runs: ${p.mastered}/${p.terms} terms mastered · ${info.runs} run(s) completed.</p>`;
}

function showGame() {
  $("#start").hidden = true;
  ["#topbar", "#tabs", "#main"].forEach((id) => ($(id).hidden = false));
}
/* the page was reloaded while the game was waiting for an answer: ask again */
function resumeQuestion(q) {
  showGame();
  ui.lastLine = "(continue)";
  openQuestion(q);
}

async function start(mode) {
  const sel = document.querySelector("input[name=scenario]:checked");
  let res;
  try { res = await api("/api/start", { mode, scenario: sel ? sel.value : null }); }
  catch (e) { alert("Not possible right now: " + e.message); return showStart(); }
  showGame();
  $("#term-log").innerHTML = "";
  // nothing of the previous company may stay on screen
  Object.assign(ui, { glossary: null, feature: null, specText: "", specFor: "", specDirty: false, specCheck: "", runFile: {},
    nbKey: null, nbText: "", mapOpen: undefined, stage: undefined, shelf: 0 });
  handleResult(res, mode === "new" ? "(new run)" : "(continue)", false);
}

/* ------------------------------------------------------------------ tabs & events */
function switchTab(tab) {
  ui.tab = tab;
  document.querySelectorAll("#tabs button").forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
  ["company", "agents", "terminal", "learn"].forEach((t) => ($("#view-" + t).hidden = t !== tab));
  if (tab === "terminal") { $("#drawer").hidden = true; padForDrawer(); setTimeout(() => $("#term-input").focus(), 20); }
  if (tab === "learn") ui.glossary = null; else closeLab();
  renderAll();
}

document.addEventListener("click", async (e) => {
  const t = e.target.closest("button, .chip, [data-nb]");
  if (!t) return;
  const d = t.dataset;
  if (d.cmd) return runCommand(d.cmd);
  if (d.cmdtpl) {
    let line = d.cmdtpl, missing = false;
    line = line.replace(/\{([\w-]+)\}/g, (_, id) => { const el = document.getElementById(id); const v = el ? el.value.trim() : ""; if (!v) missing = true; return shq(v); });
    if (missing) return alert("Fill in the field first.");
    return runCommand(line);
  }
  if (d.tab) return switchTab(d.tab);
  if (d.sub) { ui.sub = d.sub; return renderCompany(ui.state); }
  if (d.file) return openFile(d.file);
  if ("feature" in d) return openFeature(d.feature);
  if ("specSave" in d) return saveSpec(false);
  if ("specCheck" in d) return saveSpec(true);
  if (d.runfile) {
    const [id, name] = d.runfile.split("/");
    const res = await api("/api/file?path=" + encodeURIComponent(`agents/runs/${id}/${name}`));
    ui.runFile[id] = ui.runFile[id] && ui.runFile[id].name === name ? null : { name, content: res.content };
    return renderAgents(ui.state);
  }
  if (d.nb) return openNotebook(d.nb);
  if (d.learn) { ui.learnSub = d.learn; ui.lab = null; closeLab(); return renderLearn(ui.state); }
  if (d.copy !== undefined) {
    try { await navigator.clipboard.writeText(d.copy); t.textContent = "Copied"; } catch { t.textContent = "Select it and press Ctrl+C"; }
    return;
  }
  if (d.lab !== undefined) return openLab(d.lab);
  if (d.stage !== undefined) { ui.stage = Number(d.stage); return renderLearn(ui.state); }
  if (d.shelf !== undefined) { ui.shelf = Number(d.shelf); return renderLearn(ui.state); }
  if (d.map !== undefined) { ui.mapOpen = Number(d.map); return renderLearn(ui.state); }
  if ("gomap" in d) { ui.learnSub = "path"; ui.mapOpen = ui.state.map.here; switchTab("learn"); window.scrollTo(0, 0); return; }
  if (d.try) { switchTab("terminal"); $("#term-input").value = d.try; return; }
  if (d.choice !== undefined) { closeModalIfQuestion(); return answer(Number(d.choice)); }
  if ("editSave" in d) { const v = $("#edit-text").value; closeModalIfQuestion(); return answer(v); }
  if ("editCancel" in d) { closeModalIfQuestion(); return answer(null); }
  if ("save" in d) { const res = await api("/api/save", {}); return handleResult(res, "save", false); }
  if (d.start) return start(d.start);
  if ("newrun" in d) { closeModal(); return showStart(); }
});

document.addEventListener("submit", (e) => {
  if (e.target.id === "ask-form") {
    e.preventDefault();
    const v = $("#ask-input").value;
    closeModalIfQuestion();
    answer(v);
  }
});

document.addEventListener("keydown", (e) => {
  const q = ui.question;
  if (!q || q.kind !== "choose" || $("#modal").hidden) return;
  const n = q.options.length;
  if (e.key === "ArrowDown") ui.focus = (ui.focus + 1) % n;
  else if (e.key === "ArrowUp") ui.focus = (ui.focus - 1 + n) % n;
  else if (e.key === "Enter") { closeModalIfQuestion(); return answer(ui.focus); }
  else if (/^[1-9]$/.test(e.key) && Number(e.key) <= n) { closeModalIfQuestion(); return answer(Number(e.key) - 1); }
  else return;
  e.preventDefault();
  document.querySelectorAll("[data-choice]").forEach((b, i) => b.classList.toggle("focus", i === ui.focus));
});

$("#drawer-close").addEventListener("click", () => { $("#drawer").hidden = true; padForDrawer(); });
$("#drawer-min").addEventListener("click", () => { $("#drawer").classList.toggle("min"); padForDrawer(); });
$("#modal-close").addEventListener("click", () => {
  if (ui.question) return;      // a question must be answered - the game is waiting for it
  closeModal();
});

window.addEventListener("beforeunload", (e) => { if (ui.specDirty) e.preventDefault(); });

setupTerminal();
showStart().catch((e) => ($("#start-body").textContent = "Could not reach the game server: " + e.message));
