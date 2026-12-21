/* Concept labs: the terminal. The outputs copy what real bash tools print. */
"use strict";

/* ---------- the pipe factory ---------- */
LAB("pipes", (L) => {
  const LINES = ["ana: too expensive", "luca: no offline mode", "sara: too expensive", "ugo: love it", "eva: no offline mode", "leo: too expensive", "gaia: confusing menu", "tom: love it"];
  const count = (x) => x.reduce((acc, l) => { const last = acc[acc.length - 1]; if (last && last[1] === l) last[0]++; else acc.push([1, l]); return acc; }, []).map(([n, l]) => String(n).padStart(7) + " " + l);
  const M = { // each machine: [what you type, what it does to the lines, explanation]
    grep: ["grep -v 'love it'", (x) => x.filter((l) => !l.includes("love it")), "drops the lines with 'love it'"],
    cut: ["cut -d: -f2", (x) => x.map((l) => (l.includes(":") ? l.split(":")[1] : l)), "keeps what comes after the colon"],
    sort: ["sort", (x) => [...x].sort((a, b) => a.trim().localeCompare(b.trim())), "puts equal lines next to each other"],
    uniq: ["uniq -c", count, "joins equal NEIGHBOURS and counts them"],
    sortn: ["sort -rn", (x) => [...x].sort((a, b) => (parseInt(b, 10) || 0) - (parseInt(a, 10) || 0) || b.localeCompare(a)), "biggest number first"],
    head: ["head -1", (x) => x.slice(0, 1), "keeps only the first line"] };
  const line = () => ["cat feedback.txt", ...Object.keys(M).filter((k) => L.v[k]).map((k) => M[k][0])].join(" | ");
  const cmd = L.div("lab-cmd"), belt = L.div("lab-belt"); let run = 0;
  const box = (name, note, rows) => `<div class="machine"><div class="machine-name">${esc(name)}</div><div class="small muted">${esc(note)}</div><pre>${rows.map((r) => `<span>${esc(r) || " "}</span>`).join("")}</pre></div>`;
  const go = async () => {
    const me = ++run; let x = LINES; cmd.innerHTML = `$ ${esc(line())}`; belt.innerHTML = box("cat feedback.txt", "the raw lines", x);
    for (const k of Object.keys(M).filter((q) => L.v[q])) {
      if (!(await L.wait(480)) || me !== run) return;
      x = M[k][1](x); belt.insertAdjacentHTML("beforeend", `<span class="pipe">|</span>` + box(M[k][0], M[k][2], x));
      belt.scrollLeft = calmMotion() ? belt.scrollWidth : belt.scrollLeft; belt.lastElementChild.scrollIntoView({ block: "nearest", inline: "end", behavior: calmMotion() ? "auto" : "smooth" });
    }
    const right = /^ +3 +too expensive$/.test(x[0] || "");
    L.say(`<div class="lab-big">${x.length} line${x.length === 1 ? "" : "s"} out</div><p>${right ? "<b class='good'>✔ The top problem:</b> 3 people say it's too expensive." : L.v.uniq && !L.v.sort ? "The same problem appears more than once: <code>uniq</code> only joins neighbours." : L.v.uniq && !L.v.cut ? "Every line still has a name in it, so no two lines are equal." : "Not there yet. Add or remove machines."}</p>`);
    L.check(right);
  };
  L.controls(Object.entries(M).map(([k, m]) => ({ id: k, type: "check", label: `<code>${esc(m[0])}</code>`, value: ["cut", "uniq"].includes(k) })), () => go());
  L.button("Run it again", go);
  L.div("small muted", `Now for real, on your own notebook: <button class="small" data-try="grep -h Category notebook/* | sort | uniq -c | sort -rn | head -3"><code>grep -h Category notebook/* | sort | uniq -c | sort -rn | head -3</code></button>`);
  go();
});

/* ---------- stdout and stderr ---------- */
LAB("streams", (L) => {
  const OUT = "notes.md", ERR = "ls: cannot access 'ghost.md': No such file or directory", files = {};
  const WAYS = [["", "(nothing)"], ["> out.txt", "> out.txt"], [">> out.txt", ">> out.txt"], ["2> errors.log", "2> errors.log"], ["> out.txt 2> errors.log", "> out.txt 2> errors.log"], ["> out.txt 2>&1", "> out.txt 2>&1"], ["2> /dev/null", "2> /dev/null"]];
  const cmd = L.div("lab-cmd"), flow = L.div("lab-streams", `<div class="src"><b>ls</b><span class="small">notes.md exists, ghost.md doesn't</span></div>
    <div class="tubes"><div class="tube t1"><small>1 · output</small><i></i></div><div class="tube t2"><small>2 · errors</small><i></i></div></div>
    <div class="sinks"><div class="sink" data-k="screen"><b>🖥 screen</b><pre></pre></div><div class="sink" data-k="out.txt"><b>📄 out.txt</b><pre></pre></div><div class="sink" data-k="errors.log"><b>📄 errors.log</b><pre></pre></div></div>`);
  let run = 0;
  const show = (screen) => flow.querySelectorAll(".sink").forEach((s) => { const k = s.dataset.k, x = k === "screen" ? screen : files[k]; s.classList.toggle("none", x === undefined); s.querySelector("pre").textContent = x === undefined ? "(no such file)" : x.join("\n") || "(empty)"; });
  const go = async () => {
    const me = ++run, w = L.v.way; cmd.textContent = `$ ls notes.md ghost.md ${w}`;
    const to1 = w.startsWith(">") ? "out.txt" : "screen", to2 = w.includes("2>&1") ? "out.txt" : w.includes("2> errors.log") ? "errors.log" : w.includes("/dev/null") ? "nowhere" : "screen", screen = [];
    show([]); flow.classList.remove("run"); void flow.offsetWidth; flow.classList.add("run");           // restart the drops
    if (!(await L.wait(900)) || me !== run) return;
    if (to1 === "out.txt" && !w.startsWith(">>")) files["out.txt"] = [];                                // > empties the file first
    if (to2 === "errors.log") files["errors.log"] = [];
    const put = (k, t) => { if (k === "screen") screen.push(t); else if (k !== "nowhere") (files[k] = files[k] || []).push(t); };
    put(to2, ERR); put(to1, OUT); show(screen);
    flow.querySelectorAll(".sink").forEach((s) => s.classList.toggle("hit", s.dataset.k === to1 || s.dataset.k === to2));
    const place = (k) => ({ screen: "the screen", nowhere: "nowhere: /dev/null swallows it" }[k] || k);
    L.say(`<p><i class="dot s1"></i> Output goes to <b>${place(to1)}</b>.<br><i class="dot s2"></i> The error goes to <b>${place(to2)}</b>.</p>
      <p>${w.startsWith(">>") ? "Run it again: out.txt gets one line longer each time." : w.startsWith(">") ? "Run it again: out.txt is emptied and written again. It never grows." : w.includes("null") ? "Handy, but you'll never know what went wrong. Never let an agent hide its errors like this." : ""}</p><p class="small muted">Exit status: 2, because one of the files was missing. Check it with <code>echo $?</code>.</p>`);
    L.check(to1 === "out.txt" && to2 === "errors.log");
  };
  L.controls([{ id: "way", type: "select", label: "Redirection", value: "", options: WAYS }], () => go());
  L.button("Run it again", go, "primary"); L.button("Delete the files", () => { Object.keys(files).forEach((k) => delete files[k]); show([]); });
  L.redraw = () => {}; go();
});

/* ---------- chmod: three doors, three keys ---------- */
LAB("chmod", (L) => {
  const WHO = [["you", "🧑‍💻", "owner"], ["group", "👥", "your team"], ["others", "🌐", "everyone else"]], KEYS = [["r", 4, "read"], ["w", 2, "change"], ["x", 1, "run"]];
  let bits = [6, 4, 4];
  const doors = L.div("lab-doors"), cmd = L.div("lab-cmd");
  L.redraw = () => {
    const letters = bits.map((b) => KEYS.map(([k, v]) => (b & v ? k : "-")).join("")).join(""), octal = bits.join("");
    doors.innerHTML = WHO.map(([id, icon, name], i) => `<div class="door ${bits[i] & 1 ? "open" : ""}"><span class="door-who">${icon}</span><b>${id}</b><span class="small muted">${name}</span><div class="keys">${KEYS.map(([k, v, what]) => `<button data-door="${i}" data-key="${v}" aria-pressed="${Boolean(bits[i] & v)}" class="${bits[i] & v ? "in" : ""}" title="${what}">${k}<small>${v}</small></button>`).join("")}</div><div class="sum">${KEYS.map(([, v]) => (bits[i] & v ? v : 0)).join(" + ")} = <b>${bits[i]}</b></div></div>`).join("");
    cmd.innerHTML = `$ chmod ${octal} script.sh<br>$ ls -l script.sh<br>-<b>${letters}</b> 1 founder founder 113 script.sh<br>$ ./script.sh<br>${bits[0] & 1 && bits[0] & 4 ? "Hello from your script!" : "bash: ./script.sh: Permission denied"}`;
    L.say(`<div class="lab-big mono">${octal}</div>${WHO.map(([id], i) => { const can = KEYS.filter(([, v]) => bits[i] & v).map((k) => k[2]); return `<p><b>${id === "you" ? "You" : id === "group" ? "Your group" : "Others"}</b> can ${can.length ? can.join(", ") : "do nothing"}.</p>`; }).join("")}
      ${octal === "777" ? "<p class='bad'>⚠ 777 lets anybody change the file. If an agent suggests it, ask why.</p>" : ""}`);
    L.check(octal === "755");
  };
  doors.addEventListener("click", (e) => { const b = e.target.closest("[data-door]"); if (!b) return; bits[b.dataset.door] ^= Number(b.dataset.key); L.redraw(); doors.querySelector(`[data-door="${b.dataset.door}"][data-key="${b.dataset.key}"]`).focus(); });
  [["600", "600 secrets"], ["644", "644 normal file"], ["777", "777 everything"]].forEach(([o, t]) => L.button(t, () => { bits = [...o].map(Number); L.redraw(); }));
  L.redraw();
});

/* ---------- walking the file tree ---------- */
LAB("paths", (L) => {
  const XY = { "/": [50, 22], "/etc": [20, 84], "/home": [66, 84], "/home/founder": [66, 146], "/home/founder/company": [66, 208], "/home/founder/company/inbox": [24, 274], "/home/founder/company/product": [70, 274], "/home/founder/company/product/specs": [70, 336] };
  const HOME = "/home/founder", START = HOME + "/company/inbox", GOAL = HOME + "/company/product/specs", up = (p) => p.replace(/\/[^/]+$/, "") || "/";
  let here = START, before = null, moves = 0, fromStart = true;
  const paint = L.canvas(364, (g, W) => {
    const at = (p) => [(XY[p][0] / 100) * W, XY[p][1]];
    Object.keys(XY).forEach((p) => { if (p === "/") return; const [x, y] = at(p), [a, b] = at(up(p)), onPath = (here + "/").startsWith(p + "/"); g.strokeStyle = cssVar(onPath ? "--s1" : "--line"); g.lineWidth = onPath ? 3.5 : 2; g.beginPath(); g.moveTo(a, b + 12); g.lineTo(x, y - 12); g.stroke(); });
    Object.keys(XY).forEach((p) => {
      const [x, y] = at(p), name = p === "/" ? "/" : p.split("/").pop() + (p === HOME ? "  (~)" : ""), w = Math.max(44, g.measureText(name).width + 22);
      g.fillStyle = cssVar(p === here ? "--s1" : "--panel-2"); g.strokeStyle = cssVar(p === GOAL ? "--s2" : "--line"); g.lineWidth = p === GOAL ? 2.5 : 1; g.beginPath(); g.roundRect(x - w / 2, y - 13, w, 26, 8); g.fill(); g.stroke();
      g.textAlign = "center"; g.fillStyle = p === here ? "#fff" : cssVar("--text"); g.fillText(name, x, y + 1);
      if (p === here) { g.font = "20px " + cssVar("--sans"); g.fillText("🧍", x + w / 2 + 14, y); g.font = "13px " + cssVar("--sans"); } else if (p === GOAL) g.fillText("🎯", x + w / 2 + 14, y);
    });
  });
  const term = L.div("lab-term", ""), form = document.createElement("form");
  form.className = "row lab-cdform"; form.innerHTML = `<code>$</code><input aria-label="cd command" spellcheck="false" autocapitalize="off" autocomplete="off" placeholder="cd ..">`;
  const input = form.querySelector("input");
  const resolve = (arg) => { // follow the path one step at a time, like the shell does
    let p = arg.startsWith("/") ? "/" : arg === "~" || arg.startsWith("~/") ? HOME : here;
    for (const step of arg.replace(/^~/, "").split("/").filter((s) => s && s !== ".")) { p = step === ".." ? up(p) : (p === "/" ? "" : p) + "/" + step; if (!XY[p]) return null; }
    return p;
  };
  const type = (line) => {
    const [name, arg, extra] = line.trim().split(/\s+/); if (!name) return;
    let msg = "";
    if (name === "pwd") msg = here;
    else if (name === "ls") msg = Object.keys(XY).filter((p) => p !== "/" && up(p) === here).map((p) => p.split("/").pop()).join("  ");
    else if (name !== "cd") msg = `${name}: only cd, pwd and ls work on this little tree`;
    else if (extra) msg = "bash: cd: too many arguments";
    else if (arg === "-" && !before) msg = "bash: cd: OLDPWD not set";
    else { const to = !arg ? HOME : arg === "-" ? before : resolve(arg); if (!to) msg = `bash: cd: ${arg}: No such file or directory`; else { const one = here === START && fromStart; if (arg === "-") msg = to; before = here; here = to; moves++; fromStart = false; L.check(to === GOAL && one); } }
    term.innerHTML += `<div class="cmd">$ ${esc(line)}</div>${msg ? `<div class="${msg.startsWith("bash") ? "err" : ""}">${esc(msg)}</div>` : ""}`; term.scrollTop = term.scrollHeight; L.redraw();
  };
  form.addEventListener("submit", (e) => { e.preventDefault(); e.stopPropagation(); type(input.value); input.value = ""; });
  L.stage.appendChild(form);
  ["cd ..", "cd ~", "cd /", "cd -", "ls"].forEach((c) => L.button(c, () => type(c)));
  L.button("Back to inbox", () => { here = START; before = null; moves = 0; fromStart = true; term.innerHTML = ""; L.redraw(); });
  L.redraw = () => { paint(); L.say(`<p>You are standing in<br><b class="mono">${here}</b></p><p>🎯 The goal is <span class="mono">specs</span>.<br>Full (absolute) path, works from anywhere:<br><code>${GOAL}</code></p><p>Steps so far: ${moves}</p><p class="small muted">Type your own <code>cd</code> under the tree. <code>..</code> = up, <code>~</code> = home, <code>-</code> = where you just were.</p>`); };
  L.redraw();
});
