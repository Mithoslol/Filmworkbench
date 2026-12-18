/* Filmworkbench screen: every command as a form, its output live, the project read-only. No build step. */
"use strict";

// ================================================================================ basics
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
// append() and replaceChildren() skip null/false/undefined and flatten arrays, so optional parts can be written inline.
for (const name of ["append", "replaceChildren"]) {
  const native = Element.prototype[name];
  Element.prototype[name] = function (...kids) { return native.apply(this, kids.flat(Infinity).filter((k) => k !== null && k !== undefined && k !== false)); };
}
function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k === "class") el.className = v;
    else if (k === "style" && typeof v === "object") Object.assign(el.style, v);
    else if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2), v);
    else if (k in el && typeof v !== "string") el[k] = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const k of kids.flat(Infinity)) {
    if (k === null || k === undefined || k === false) continue;
    el.append(k instanceof Node ? k : document.createTextNode(String(k)));
  }
  return el;
}
function fmtTime(s) {
  if (s == null || !isFinite(s)) return "–";
  s = Math.max(0, s); const hr = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), r = Math.round(s % 60);
  return hr ? `${hr}h ${m}m` : m ? `${m}m ${r}s` : `${r}s`;
}
function fmtBytes(n) {
  if (n == null) return "–";
  const u = ["B", "KB", "MB", "GB", "TB"]; let i = 0;
  while (n >= 1000 && i < u.length - 1) { n /= 1000; i++; }
  return `${n.toFixed(i > 2 ? 2 : i ? 1 : 0)} ${u[i]}`;
}
function ago(t) { if (!t) return ""; const d = Date.now() / 1000 - t; if (d < 60) return "just now"; if (d < 3600) return `${Math.floor(d / 60)} min ago`; if (d < 86400) return `${Math.floor(d / 3600)} h ago`; return new Date(t * 1000).toLocaleString(); }
function debounce(fn, ms) { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; }
const fileUrl = (p) => `/api/file?path=${encodeURIComponent(p)}`;
const baseName = (p) => String(p || "").split(/[\\/]/).pop();

// ================================================================================ api
// The password for the chat and the handoff commands. The server keeps the login in a cookie.
function askPassword() {
  return new Promise((done, fail) => {
    const input = h("input", { type: "password", placeholder: "password", autocomplete: "current-password" });
    let ok = false;
    const close = modal("Password needed", h("div", { class: "col" },
      h("div", { class: "muted small" }, "It is in this file on the computer that runs the screen: ~/.config/filmworkbench-screen/password"), input),
      [["Log in", async () => { await API.post("/api/auth/login", { password: input.value }); ok = true; }, "primary"]]);
    close.back._onclose = () => (ok ? done() : fail(new Error("Password needed")));
    input.focus();
  });
}
const API = {
  async req(method, url, body, how = {}) {
    const opt = { method, headers: {} };
    if (body !== undefined) { opt.headers["content-type"] = "application/json"; opt.body = JSON.stringify(body); }
    const r = await fetch(url, opt);
    if (r.status === 401 && !how.quiet && !how.again) { await askPassword(); return this.req(method, url, body, { again: true }); }
    const text = await r.text();
    let data; try { data = text ? JSON.parse(text) : null; } catch { data = text; }
    if (!r.ok) throw new Error(data && data.detail ? (typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail)) : `HTTP ${r.status}`);
    return data;
  },
  get(u) { return this.req("GET", u); },
  post(u, b) { return this.req("POST", u, b ?? {}); },
};

// ================================================================================ ui helpers
function toast(msg, kind = "") {
  const t = h("div", { class: `toast ${kind}` }, msg);
  $("#toasts").append(t);
  setTimeout(() => t.remove(), kind === "err" ? 10000 : 5000);
}
function modal(title, body, buttons = [], wide = false) {
  const back = h("div", { class: "modal-back" });
  const close = () => { back.remove(); if (back._onclose) back._onclose(); };
  const foot = h("div", { class: "foot" }, h("button", { class: "ghost", onclick: close }, buttons.length ? "Cancel" : "Close"),
    buttons.map(([label, fn, cls]) => h("button", { class: cls || "", onclick: async () => { try { if ((await fn()) !== false) close(); } catch (e) { toast(e.message, "err"); } } }, label)));
  back.append(h("div", { class: `modal ${wide ? "wide" : ""}` }, h("h2", {}, title), body, foot));
  back.addEventListener("mousedown", (e) => { if (e.target === back) close(); });
  $("#modal-root").append(back);
  return Object.assign(close, { back });
}
function confirmBox(title, body, okLabel = "Run") {
  return new Promise((res) => {
    let done = false;
    const close = modal(title, body, [[okLabel, () => { done = true; res(true); }, "primary"]]);
    close.back._onclose = () => { if (!done) res(false); };
  });
}
function showMedia(path) {
  const isVideo = /\.(mp4|webm|mov|mkv)$/i.test(path), isAudio = /\.(wav|mp3|flac|m4a)$/i.test(path);
  const el = isVideo ? h("video", { class: "full", src: fileUrl(path), controls: true, autoplay: true })
    : isAudio ? h("audio", { src: fileUrl(path), controls: true, autoplay: true, style: { width: "100%" } })
    : h("img", { class: "full", src: fileUrl(path) });
  modal(baseName(path), h("div", { class: "col" }, el, h("div", { class: "faint small mono" }, path)), [], true);
}
async function showText(path, title) {
  try { const r = await API.get(`/api/text?path=${encodeURIComponent(path)}`); modal(title || baseName(path), h("pre", {}, r.text), [], true); }
  catch (e) { toast(e.message, "err"); }
}
function copyText(text) {
  // navigator.clipboard exists only on https or localhost; fall back to a selected text field.
  if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text).then(() => toast("Copied", "ok"));
  const t = h("textarea", { value: text, style: { position: "fixed", opacity: "0" } });
  document.body.append(t); t.select();
  try { document.execCommand("copy"); toast("Copied", "ok"); } finally { t.remove(); }
}
function badge(text, kind = "") { return h("span", { class: `badge ${kind}` }, text); }
function bar(pct, kind = "") { return h("div", { class: `bar ${kind}` }, h("i", { style: { width: `${Math.max(0, Math.min(100, pct || 0))}%` } })); }

// ================================================================================ state
const S = {
  schema: null, setup: null,
  runs: {}, logs: {}, after: {},
  follow: null, comfy: null, preview: null, gpu: null, download: null,
  page: null, refresh: null,
};

// ================================================================================ command forms
// workbench.py's subcommands carry no help text of their own. These lines repeat what the docs say they do.
const ABOUT = {
  setup: "Save your choices (image route, Fast route, local LLM) and report what is missing. Nothing is downloaded.",
  init: "Create a film project: production.json and progress.json.",
  doctor: "Check Python modules, ComfyUI nodes and models for a mode and stage, before planning.",
  approve: "Approve plan.md. After that the story, brief, mode, s1_format and reviewer family are fixed.",
  status: "Say where the film stands and what comes next.",
  check: "Check that a project can run. --online asks the running ComfyUI.",
  next: "Run the next job.",
  run: "Run jobs in a row. Stops at the target, at the next review, at the next take, or at any error.",
  accept: "Accept a reviewed result, with the real reviewer and a note.",
  retry: "Set aside a job and everything that depends on it, with the reason in --note.",
  stage: "Change how far the film goes: 1, 2 or 3.",
  "decode-fallback": "After a joint decode failed twice: join the single stage 2 clips instead. Look at each join before accepting.",
};
// What to put into a field, where the script's own help says nothing or too little.
const COMFY_ROOT = "The ComfyUI folder that holds input/ and output/. setup saves it and the forms fill it in.";
const FIELD_HINTS = {
  "tools/workbench.py": {
    "*": { comfy_root: COMFY_ROOT, online: "Ask the running ComfyUI. With handoff commands set, they start it first.",
      verify: "Also read every model file and check its SHA-256. Slow.", project: "The project folder, for example projects/my-film." },
    init: { project: "A new folder, for example projects/my-film. It must not exist yet.",
      brief: "The film idea in a few sentences, in your language. Fixed when the plan is approved.",
      family: "Who directs and reviews: claude, codex or local. Fixed at approval. In an autonomous film --by must start with it.",
      guided: "You approve every step yourself with --by user. Recommended with a local LLM.",
      mode: "quality: stages 1 to 3. fast: pi-H3 for short scenes, needs its own model files and can't go to stage 2 or 3.",
      stage: "How far a quality film goes. Fast has no stages." },
    setup: { family: "Not saved by setup. The family belongs to each project (init).", guided: "Not saved by setup. Choose it at init.",
      llm_server: "The program name of your local LLM as nvidia-smi shows it, for example llama-server. It may stay on the card while clips render.",
      image_route: "provided: you bring the pictures. local: your own Krea 2 / H3-Image in ComfyUI. subscription: your image tool.",
      fast_route: "standard is free. obvpm needs your own licensed provider. int8-sm86/sm89 are experimental for RTX 30/40." },
    doctor: { family: "Has no effect on the check.", guided: "Has no effect on the check." },
    next: { note: "For a new clip: what you checked in its start picture and prompt. Technical jobs need no note." },
    run: { note: "For a new clip: what you checked in its start picture and prompt." },
    approve: { note: "What was checked in plan.md and the shots." },
    accept: { note: "What you checked: picture, faces, voices, the lines spoken, the joins.", job: "The job that waits for review." },
    retry: { note: "What you corrected and why, for example \"seed 3213: the hands merged at 00:03\".", by: "Not checked by retry. You can leave it empty.",
      job: "This job and every later job that depends on it are set aside." },
    stage: { to: "1 stage 1 film · 2 1080p master · 3 4K", note: "Needed when you lower the stage." },
    "decode-fallback": { note: "The cause you found for the failed joint decode." },
  },
  "tools/trial_report.py": { "*": { init: "A new folder for the trial, for example projects/trial.", family: "The agent that runs the trial: claude, codex or local." } },
  "ui/make_image.py": { "*": { prompt: "What the picture shows, in English: framing, place, person, clothes, light. End with: no text, no logos.",
    ref: "Pictures whose person or room should be kept. Name them <image1>, <image2> in the prompt.", comfy_root: COMFY_ROOT } },
  "setup_models.py": { "*": { comfy_root: "The ComfyUI folder that holds models/.", cache: "Where hf keeps partial downloads. Default: COMFY_ROOT/.filmworkbench-downloads." } },
};
function fieldHint(script, command, dest) {
  const s = FIELD_HINTS[script] || {};
  const note = (s[command] || {})[dest] || (s["*"] || {})[dest];
  return note ? { note } : null;
}
function about(script, command, spec) {
  return spec.help || (script === "tools/workbench.py" && ABOUT[command]) || spec.description || "";
}
function cmdSpec(script, command) {
  const s = S.schema[script];
  if (!s) throw new Error(`Unknown script ${script}`);
  return command ? s.commands[command] : s;
}
function cleanValues(vals) {
  const out = {};
  for (const [k, v] of Object.entries(vals)) {
    if (v === undefined || v === null || v === false) continue;
    if (Array.isArray(v) && !v.length) continue;
    out[k] = v;
  }
  return out;
}
const SAFETY = {
  "setup_models.py": (c, v) => v.download && "This downloads the listed model files from Hugging Face. Check first that you may use these models: docs/MODELS.md lists each licence. hf keeps partial files in the cache folder, so the same download can resume after a stop.",
  "tools/workbench.py": (c, v) => ({
    retry: `Retry sets aside ${v.job || "this job"} and every later job that depends on it. Nothing is deleted: the old records stay in progress.json under retries, and their files stay in runs/.`,
    stage: "This changes how far the film goes. Lowering the stage needs a reason in --note.",
    "decode-fallback": "Only after a joint decode failed, its cause was investigated and one retry failed too. It joins the single clips instead; look at each join before you accept that (docs/NEW_FILM.md).",
  })[c],
  "film.py": (c, v) => v.command === "retry" && `Retry sets aside ${v.job || "this job"} and every job after it.`,
};

// One field for one argparse argument. vals is changed in place.
// extra (optional): {placeholder, note, check(value)} from the project, for example what --by must look like.
function argField(arg, vals, changed, extra) {
  const label = arg.positional ? arg.dest.toUpperCase() : arg.flag;
  const def = arg.default !== null && arg.default !== false && arg.default !== undefined && !(Array.isArray(arg.default) && !arg.default.length)
    ? `default: ${Array.isArray(arg.default) ? arg.default.join(" ") : arg.default}` : "";
  const hint = [arg.help, def, arg.metavar && !arg.positional ? `value: ${arg.metavar}` : ""].filter(Boolean).join(" · ");
  const warn = extra && extra.note ? h("span", { class: "hint" }, extra.note) : null;
  const judge = () => { if (warn && extra.check) warn.style.color = vals[arg.dest] && !extra.check(vals[arg.dest]) ? "var(--err)" : ""; };
  const set = (v) => { if (v === "" || v === undefined) delete vals[arg.dest]; else vals[arg.dest] = v; judge(); changed(); };
  if (arg.kind === "flag") {
    return h("label", { class: "chk" }, h("input", { type: "checkbox", checked: !!vals[arg.dest], onchange: (e) => set(e.target.checked || undefined) }),
      h("span", {}, h("span", { class: "mono" }, label), hint ? h("small", {}, hint) : null));
  }
  let input;
  if (arg.kind === "list" && arg.choices) {
    const chosen = new Set(Array.isArray(vals[arg.dest]) ? vals[arg.dest] : []);
    input = h("div", { class: "row", style: { gap: "6px" } }, arg.choices.map((c) => h("label", { class: "chk" },
      h("input", { type: "checkbox", checked: chosen.has(c), onchange: (e) => { e.target.checked ? chosen.add(c) : chosen.delete(c); set(arg.choices.filter((x) => chosen.has(x))); } }), c)));
  } else if (arg.choices) {
    input = h("select", { onchange: (e) => set(e.target.value) },
      arg.required ? null : h("option", { value: "" }, "(not given)"),
      arg.choices.map((c) => h("option", { value: c, selected: String(vals[arg.dest] ?? "") === c }, c)));
    if (arg.required && vals[arg.dest] === undefined) vals[arg.dest] = arg.choices[0];
  } else if (arg.kind === "append" || arg.kind === "list") {
    input = h("textarea", { placeholder: arg.kind === "append" ? "one value per line" : "values separated by spaces", value: (vals[arg.dest] || []).join(arg.kind === "append" ? "\n" : " "),
      oninput: (e) => set(e.target.value.split(arg.kind === "append" ? /\n/ : /\s+/).map((x) => x.trim()).filter(Boolean)) });
  } else if (arg.dest === "note" || arg.dest === "brief") {
    input = h("textarea", { value: vals[arg.dest] ?? "", oninput: (e) => set(e.target.value) });
  } else {
    input = h("input", { type: arg.kind === "int" || arg.kind === "float" ? "number" : "text", step: arg.kind === "float" ? "any" : null,
      value: vals[arg.dest] ?? "", placeholder: (extra && extra.placeholder) || arg.metavar || (arg.kind === "path" ? "path" : ""), oninput: (e) => set(e.target.value) });
  }
  // An option whose help shows "--flag=" can be passed with an empty value (for example --llm-server= forgets it).
  const empty = !arg.positional && arg.kind !== "flag" && (arg.help || "").includes(`${arg.flag}=`)
    ? h("label", { class: "chk small" }, h("input", { type: "checkbox", checked: vals[arg.dest] === "", onchange: (e) => {
      if (e.target.checked) { vals[arg.dest] = ""; input.disabled = true; } else { delete vals[arg.dest]; input.disabled = false; } changed(); } }), `pass ${arg.flag}= (empty)`)
    : null;
  if (vals[arg.dest] === "" && empty) input.disabled = true;
  judge();
  const wide = ["note", "brief"].includes(arg.dest) || arg.kind === "append" || (arg.kind === "list" && arg.choices);
  return h("label", { class: `f ${wide ? "wide" : ""}` }, h("span", {}, h("span", { class: "mono" }, label), arg.required ? h("span", { style: { color: "var(--err)" } }, " *") : null),
    input, empty, warn, hint ? h("span", { class: "hint" }, hint) : null);
}

// A form for one command. o: {script, command, preset, hide, only, runLabel, label, onDone, buttons(vals)}
function commandForm(o) {
  const spec = cmdSpec(o.script, o.command);
  const vals = Object.assign({}, o.preset || {});
  const hide = new Set(o.hide || []);
  const args = spec.args.filter((a) => !hide.has(a.dest) && (!o.only || o.only.includes(a.dest)));
  if (o.only) args.sort((a, b) => o.only.indexOf(a.dest) - o.only.indexOf(b.dest));
  const line = h("div", { class: "cmdline" }, h("span", {}, "…"));
  const handoffLine = h("div", {});
  const update = debounce(async () => {
    try {
      const r = await API.post("/api/preview-command", { script: o.script, command: o.command, values: cleanValues(vals) });
      line.className = "cmdline";
      line.replaceChildren(h("span", {}, r.display), h("button", { class: "sm ghost", title: "copy the command", onclick: () => copyText(r.display) }, "copy"),
        r.read_only ? badge("read only", "info") : null);
      handoffLine.replaceChildren(r.handoff ? h("div", { class: "note-box small" }, h("b", {}, "Handoff: "),
        r.handoff.lock_file ? `holds ${r.handoff.lock_file}; ` : "",
        r.handoff.before.length ? `before it runs ${r.handoff.before.join(" · ")}` : "", r.handoff.after.length ? `; after it ${r.handoff.after.join(" · ")}` : "",
        " ", h("a", { href: "#/settings" }, "change")) : null);
    } catch (e) { line.className = "cmdline bad"; line.replaceChildren(h("span", {}, e.message)); }
  }, 150);
  const groups = {};
  for (const a of spec.args) if (a.group !== null && a.group !== undefined) (groups[a.group] = groups[a.group] || []).push(a.positional ? a.dest.toUpperCase() : a.flag);
  const groupNotes = Object.values(groups).filter((g) => g.length > 1).map((g) => h("div", { class: "group-note" }, `Use only one of: ${g.join(", ")}`));
  const fields = h("div", { class: "fields" }, args.map((a) => argField(a, vals, update, Object.assign({}, fieldHint(o.script, o.command, a.dest), (o.hints || {})[a.dest]))));
  const run = async () => {
    const r = await runCommand(o.script, o.command, cleanValues(vals), { label: o.label, onDone: o.onDone });
    if (r && o.onStart) o.onStart(r);
    return r;
  };
  const buttons = h("div", { class: "row" },
    o.buttons ? o.buttons(vals, run) : h("button", { class: "primary", onclick: run }, o.runLabel || "Run"),
    h("span", { class: "faint small" }, about(o.script, o.command, spec).split("\n")[0]));
  update();
  const el = h("div", { class: "form" }, args.length ? fields : h("div", { class: "faint small" }, "No further options."), groupNotes, line, handoffLine, buttons);
  el.vals = vals; el.run = run;
  return el;
}

// Open a command form in a dialog. The dialog closes when the command starts.
function commandDialog(title, o, intro) {
  let close;
  const form = commandForm(Object.assign({}, o, { onStart: () => close && close() }));
  close = modal(title, h("div", { class: "col" }, intro ? h("div", { class: "note-box" }, intro) : null, form), [], true);
}

async function runCommand(script, command, values, opts = {}) {
  try {
    const pre = await API.post("/api/preview-command", { script, command, values });
    const warn = SAFETY[script] && SAFETY[script](command, values);
    if (warn || opts.confirm) {
      const ok = await confirmBox("Run this command?", h("div", { class: "col" }, h("div", { class: "note-box" }, warn || opts.confirm), h("div", { class: "cmdline" }, h("span", {}, pre.display))));
      if (!ok) return null;
    }
    const run = await API.post("/api/run", { script, command, values, label: opts.label });
    S.runs[run.id] = run;
    S.logs[run.id] = S.logs[run.id] || [];
    if (opts.onDone) S.after[run.id] = opts.onDone;
    if (!opts.quiet) { S.follow = run.id; dockState.min = false; }
    drawDock();
    return run;
  } catch (e) { toast(e.message, "err"); return null; }
}
const quick = (script, command, values, opts) => runCommand(script, command, values, opts);

// ================================================================================ live events
function connect() {
  const es = new EventSource("/api/events");
  es.onmessage = (ev) => {
    const m = JSON.parse(ev.data);
    const d = m.data;
    if (m.kind === "run") {
      const before = S.runs[d.id];
      S.runs[d.id] = d;
      S.logs[d.id] = S.logs[d.id] || [];
      if (d.status !== "running" && before && before.status === "running") finished(d);
      if (d.status === "running" && !before && !d.read_only && d.label !== "auto status") S.follow = d.id;
      drawDock();
    } else if (m.kind === "log") {
      const lines = (S.logs[d.run] = S.logs[d.run] || []);
      if (d.replace && lines.length) lines[lines.length - 1] = [d.stream, d.text, !d.final];
      else lines.push([d.stream, d.text, !d.final]);
      if (lines.length > 3000) lines.splice(0, 1000);
      drawDockSoon();
    } else if (m.kind === "comfy") { S.comfy = d; drawDockSoon(); drawSide(); updateLive(); }
    else if (m.kind === "preview") { S.preview = d; drawDockSoon(); drawSide(); updateLive(); }
    else if (m.kind === "gpu") { S.gpu = d; drawSide(); }
    else if (m.kind === "download") { S.download = d; drawDockSoon(); if (S.page === "setup") drawDownloads(); }
    else if (m.kind === "project") pageRefreshSoon();
  };
  es.onerror = () => { $("#side-comfy").textContent = "Screen server not reachable. Reconnecting…"; };
}
function finished(run) {
  const fn = S.after[run.id]; delete S.after[run.id];
  if (run.label !== "auto status") toast(`${run.status === "ok" ? "Done" : run.status === "stopped" ? "Stopped" : "Failed"}: ${run.display}`, run.status === "ok" ? "ok" : "err");
  if (fn) try { fn(run); } catch (e) { console.error(e); }
  pageRefreshSoon();
}
const pageRefreshSoon = debounce(() => { if (S.refresh) S.refresh(); }, 300);

function drawSide() {
  const c = S.comfy;
  const comfy = $("#side-comfy");
  if (c) {
    comfy.replaceChildren(
      h("div", { class: "row" }, h("span", {}, h("span", { class: `dot ${c.connected ? (c.prompt_id && !c.finished ? "run" : "ok") : "err"}` }), " ComfyUI"),
        h("b", {}, c.connected ? (c.queue ? `${c.queue} queued` : "idle") : "offline")),
      c.connected ? null : h("div", { class: "faint small" }, c.error || ""));
  }
  const g = S.gpu;
  $("#side-gpu").replaceChildren(...(g && g.length ? g.map((card) => h("div", { class: "col", style: { gap: "3px" } },
    h("div", { class: "row" }, h("span", {}, card.name.replace("NVIDIA GeForce ", "")), h("b", {}, `${card.util ?? "–"}%`)),
    bar(100 * card.used_mb / card.total_mb), h("div", { class: "faint small" }, `${(card.used_mb / 1024).toFixed(1)} / ${(card.total_mb / 1024).toFixed(1)} GB · ${card.temp ?? "–"}°C`)))
    : [h("span", { class: "faint" }, "No NVIDIA card reported")]));
  const mini = $("#mini-live");
  if (S.preview && S.comfy && S.comfy.prompt_id && !S.comfy.finished && S.page !== "project") {
    mini.classList.remove("hidden");
    mini.replaceChildren(h("img", { src: `data:${S.preview.mime};base64,${S.preview.b64}` }), h("div", { class: "cap" }, comfyLabel()));
    mini.onclick = () => { dockState.min = false; drawDock(); };
  } else mini.classList.add("hidden");
}
function comfyLabel() {
  const c = S.comfy; if (!c || !c.prompt_id) return "";
  const job = c.job ? `${c.job.name} · ${c.job.key || "job"}` : "other ComfyUI job";
  const step = c.max ? ` · step ${c.value}/${c.max}` : "";
  return `${job}${c.node_type ? " · " + c.node_type : ""}${step}`;
}

// ================================================================================ router
const PAGES = { "": pageProjects, setup: pageSetup, settings: pageSettings, tools: pageTools, recipes: pageRecipes, commands: pageCommands, history: pageHistory, project: pageProject };
function route() {
  const [path, query] = location.hash.replace(/^#\/?/, "").split("?");
  const params = new URLSearchParams(query || "");
  S.page = path || "projects"; S.refresh = null; S.live = null;
  $$("#nav a").forEach((a) => a.classList.toggle("active", a.dataset.nav === (path || "projects") || (path === "project" && a.dataset.nav === "projects")));
  const main = $("#main");
  main.replaceChildren(h("div", { class: "faint" }, "Loading…"));
  (PAGES[path] || pageProjects)(main, params).catch((e) => main.replaceChildren(h("div", { class: "err-box" }, e.message)));
  drawSide();
}

// ================================================================================ projects
async function pageProjects(main) {
  const list = await API.get("/api/projects");
  const openBox = h("input", { placeholder: "folder of a project elsewhere, for example D:/films/boat" });
  main.replaceChildren(
    h("div", { class: "page-head" }, h("h1", {}, "Projects"), h("div", { class: "grow" }),
      h("button", { class: "primary", onclick: newFilm }, "＋ New film (init)"),
      h("button", { onclick: newTrial }, "▶ New trial (8 s scene)")),
    list.length ? h("div", { class: "proj-grid" }, list.map(projectCard))
      : h("div", { class: "empty card" }, h("p", {}, "No projects in the projects folder yet."),
        h("p", { class: "faint small" }, "Start with the short trial, or create a film with init. The agent (Claude Code, Codex or a local model) writes plan.md and production.json; this screen runs the commands.")),
    h("div", { class: "card", style: { marginTop: "18px" } }, h("h2", {}, "Open a project folder"),
      h("div", { class: "row" }, h("div", { class: "grow" }, openBox), h("button", { onclick: async () => {
        try { const r = await API.post("/api/projects/open", { path: openBox.value.trim() }); location.hash = `#/project?path=${encodeURIComponent(r.path)}`; } catch (e) { toast(e.message, "err"); }
      } }, "Open"))));
  S.refresh = () => route();
}
function projectCard(p) {
  const pct = p.total ? Math.round(100 * p.done / p.total) : 0;
  return h("div", { class: "proj", onclick: () => { location.hash = `#/project?path=${encodeURIComponent(p.path)}`; } },
    h("div", { class: "thumb", style: p.thumb ? { backgroundImage: `url("${fileUrl(p.thumb)}")` } : {} }, p.thumb ? "" : "🎬"),
    h("div", { class: "body" },
      h("div", { class: "title" }, p.name),
      h("div", { class: "row", style: { gap: "4px" } },
        p.kind === "recipe" ? badge("recipe", "info") : null, p.trial ? badge("trial", "acc") : null,
        p.mode ? badge(p.mode) : null, p.target ? badge(`stage ${p.target}`) : null, p.review ? badge(p.review) : null,
        p.family ? badge(p.family) : null, p.kind === "workbench" ? (p.approved ? badge("plan approved", "ok") : badge("plan not approved", "warn")) : null),
      p.error ? h("div", { class: "faint small" }, p.error) : null,
      (p.errors || []).length ? h("div", { class: "small", style: { color: "var(--warn)" } }, p.errors[0]) : null,
      p.total ? h("div", { class: "col", style: { gap: "4px" } }, bar(pct, pct === 100 ? "ok" : ""), h("div", { class: "faint small" }, `${p.done}/${p.total} jobs accepted${p.next_job ? " · next " + p.next_job : ""}`)) : null,
      h("div", { class: "row" }, h("div", { class: "faint small grow" }, ago(p.changed)), deleteButton(p, route))));
}
function deleteProject(p, done) {
  const input = h("input", { placeholder: p.name, autocomplete: "off" });
  modal(`Delete ${p.name}?`, h("div", { class: "col" },
    h("div", { class: "err-box" }, `This deletes the folder with everything in it: plan, pictures, clips, films and records. There is no undo. Files in ComfyUI's own folders stay.\n${p.path}`),
    h("label", { class: "f" }, `Type ${p.name} to confirm`, input)),
    [["Delete", async () => { await API.post("/api/projects/delete", { path: p.path, name: input.value.trim() }); toast(`Deleted ${p.name}`, "ok"); done(); }, "danger"]]);
  input.focus();
}
function deleteButton(p, done) {
  return h("button", { class: "sm danger", onclick: (e) => { e.stopPropagation(); deleteProject(p, done); } }, "Delete…");
}
function setupValue(k) { return S.setup && S.setup.setup ? S.setup.setup[k] : undefined; }
function newFilm() {
  commandDialog("New film: init", {
    script: "tools/workbench.py", command: "init", preset: { project: "projects/" },
    onDone: (run) => { if (run.status === "ok") location.hash = `#/project?path=${encodeURIComponent(run.project)}`; },
  }, "Creates the project folder with production.json and progress.json. Then the agent writes plan.md and the shots in production.json. The saved setup (image route, Fast route) is applied, as on the command line.");
}
function newTrial() {
  commandDialog("New trial: trial_report.py --init", {
    script: "tools/trial_report.py", preset: { init: "projects/trial" }, hide: ["project", "detect", "remember"],
    onDone: (run) => { if (run.status === "ok") location.hash = `#/project?path=${encodeURIComponent(run.project)}`; },
  }, "Prepares the eight-second scene (docs/HARDWARE.md#3-the-short-trial) in a new folder: the supplied pictures, English lines and the size for this computer. --family names the agent that runs it.");
}

// ================================================================================ one project
async function pageProject(main, params) {
  const path = params.get("path");
  let tab = params.get("tab") || "jobs";
  const draw = async () => {
    const P = await API.get(`/api/project?path=${encodeURIComponent(path)}`);
    S.project = P;
    if (P.kind === "recipe") return drawRecipeProject(main, P);
    const history = (await API.get("/api/history?limit=400")).filter((r) => r.project === P.path);
    const status = history.find((r) => r.script === "tools/workbench.py" && r.command === "status" && r.status !== "running");
    const lastCmd = history.find((r) => r.label !== "auto status" && r.status !== "running");
    let failedBox = null;
    if (lastCmd && lastCmd.status === "failed") {
      let tail = []; try { tail = (await API.get(`/api/history/${lastCmd.id}?tail=30`)).log; } catch { /* gone */ }
      failedBox = h("div", { class: "card", style: { marginBottom: "14px", borderColor: "var(--err)" } },
        h("h3", {}, "The last command failed"), h("div", { class: "cmdline bad" }, h("span", {}, lastCmd.display)),
        h("pre", { style: { maxHeight: "120px", marginTop: "8px" } }, tail.slice(-6).join("\n")), fixBox(lastCmd, tail));
    }
    let statusLines = [];
    if (status) try { statusLines = (await API.get(`/api/history/${status.id}?tail=40`)).log; } catch { /* gone */ }
    const plan = P.plan;
    const pct = P.jobs.length ? Math.round(100 * P.done / P.jobs.length) : 0;
    const pre = { project: P.path };
    const comfyRoot = setupValue("comfy_root");
    const by = plan.review === "guided" ? "user" : undefined;
    const hints = { by: byHint(plan) };
    const act = (label, command, extra = {}, intro, hint) => h("button", { title: hint || "", onclick: () => commandDialog(`${label}`, Object.assign({ script: "tools/workbench.py", command, preset: Object.assign({}, pre, extra), hide: ["project"], hints }), intro) }, label);
    const tabs = [["jobs", "Jobs"], ["films", "Films"], ["plan", "Plan"], ["shots", "Shots"], ["media", "Pictures & sounds"], ["retries", "Retries & stages"], ["json", "production.json"], ["runs", "Commands"]];
    const body = h("div", {});
    main.replaceChildren(
      h("div", { class: "page-head" }, h("a", { href: "#/" }, "← Projects"), h("h1", {}, P.name),
        badge(plan.mode || "?"), P.target ? badge(`target: ${P.stage_names[P.target]}`, "acc") : null,
        badge(plan.review || "?"), badge(plan.family || "?"), plan.s1_format ? badge(plan.s1_format) : null, P.trial ? badge("trial", "acc") : null,
        P.approved ? badge(`plan approved by ${P.approved.by}`, "ok") : badge("plan not approved", "warn"),
        P.plan_changed ? badge("plan.md changed after approval", "err") : null,
        h("div", { class: "grow" }), deleteButton(P, () => { location.hash = "#/"; })),
      h("div", { class: "faint small mono", style: { marginTop: "-10px", marginBottom: "12px" } }, P.path),
      P.errors.length ? h("div", { class: "err-box", style: { marginBottom: "12px" } }, P.errors.join("\n")) : null,
      P.errors.length ? fixBox({ status: "failed", failure: P.errors.join("\n"), project: P.path, values: {}, display: "" }, []) : null,
      failedBox,
      h("div", { class: "grid g2" },
        h("div", { class: "card" }, h("h3", {}, "Where the film stands (status)"),
          statusLines.length ? h("pre", { style: { maxHeight: "160px" } }, statusLines.join("\n")) : h("div", { class: "faint small" }, "Not asked yet."),
          h("div", { class: "row", style: { marginTop: "8px" } }, h("button", { class: "sm", onclick: () => quick("tools/workbench.py", "status", pre) }, "status"),
            status ? h("span", { class: "faint small" }, ago(status.ended)) : null),
          h("div", { style: { marginTop: "12px" } }, h("div", { class: "row small" }, h("span", {}, `${P.done} of ${P.jobs.length} jobs accepted`), h("div", { class: "grow" }), P.next_job ? h("span", { class: "muted" }, `next: ${P.next_job}`) : null),
            bar(pct, pct === 100 ? "ok" : ""))),
        h("div", { class: "card", id: "live-box" })),
      h("div", { class: "card", style: { marginTop: "14px" } }, h("h3", {}, "Commands"),
        h("div", { class: "actions" },
          act("approve", "approve", { by }, "Approves plan.md. After approval plan.md, the brief, mode, s1_format and reviewer family are fixed. Record the real reviewer: --by user in a guided film, FAMILY/reviewer-id in an autonomous one."),
          act("check", "check", { comfy_root: comfyRoot }, "Checks that the project can run: models, nodes, inputs and memory. --online asks the running ComfyUI."),
          act("next", "next", { comfy_root: comfyRoot, by }, "Runs the next job. A new take (stage 1 or Fast clip) needs --by and --note: who checked its picture and prompt."),
          act("run", "run", { comfy_root: comfyRoot, by }, "Runs technical jobs in a row. Stops at the target, at the next review, at the next take, or at any error."),
          act("stage", "stage", {}, "Changes how far this film goes: 1 stage 1 film, 2 1080p master, 3 4K."),
          act("quick-hd", "quick-hd", {}, "Enlarges the accepted stage 1 film to 1080p on the CPU, keeping the audio."),
          act("decode-fallback", "decode-fallback", { by }, ABOUT["decode-fallback"]),
          P.trial ? h("button", { onclick: () => commandDialog("trial_voice.py", { script: "tools/trial_voice.py", preset: pre, hide: ["project"] }, "After accepting clip one: cuts the first 2.05 s of its sound into voice.wav for clip two. Listen to it before starting clip two.") }, "trial voice sample") : null,
          P.trial ? h("button", { onclick: () => quick("tools/trial_report.py", null, pre) }, "trial report") : null)),
      h("div", { class: "tabs" }, tabs.map(([k, label]) => h("a", { class: tab === k ? "on" : "", onclick: () => { tab = k; drawTab(); $$(".tabs a").forEach((a, i) => a.classList.toggle("on", tabs[i][0] === k)); } }, label))),
      body);
    const drawTab = () => body.replaceChildren(projectTab(tab, P, history, by, hints));
    drawTab();
    S.live = { project: P.path };
    updateLive();
  };
  S.refresh = () => draw().catch((e) => toast(e.message, "err"));
  await draw();
}

// What workbench.py's attestation() accepts as --by: user in a guided film, FAMILY/reviewer-id in an autonomous one.
function byHint(plan) {
  if (plan.review === "guided") return { note: "Guided film: --by user records your own decision.", check: (v) => v === "user" };
  const fam = plan.family || "FAMILY";
  return {
    placeholder: `${fam}/reviewer-id`,
    note: `Autonomous film: --by must be ${fam}/ and the id of the reviewer who really checked it, for example ${fam}/reviewer-1. Only a guided film accepts user.`,
    check: (v) => v.startsWith(`${fam}/`) && v.length > fam.length + 1,
  };
}
function statusBadge(s) {
  const kinds = { accepted: "ok", review: "acc", failed: "err", unconfirmed: "err", rendering: "info", started: "warn", waiting: "" };
  return badge(s, kinds[s] || "");
}
function projectTab(tab, P, history, by, hints) {
  const pre = { project: P.path };
  if (tab === "jobs") {
    const comfyJob = S.comfy && S.comfy.job && S.comfy.job.project === P.path && !S.comfy.finished ? S.comfy.job.key : null;
    return h("div", { class: "card" },
      h("table", { class: "jobs" }, h("tr", {}, ["Job", "What", "State", "Time", "Result", "Review", ""].map((x) => h("th", {}, x))),
        P.jobs.map((j) => h("tr", { class: j.key === P.next_job || j.key === comfyJob ? "now" : "" },
          h("td", { class: "mono" }, j.key),
          h("td", {}, j.label, j.technical ? h("div", { class: "faint small" }, "technical check") : null),
          h("td", {}, statusBadge(j.key === comfyJob ? "rendering" : j.status),
            j.key === comfyJob && S.comfy.max ? h("div", { class: "small muted" }, `step ${S.comfy.value}/${S.comfy.max}`) : null),
          h("td", { class: "small" }, j.elapsed_s ? fmtTime(j.elapsed_s) : j.live_s ? `${fmtTime(j.live_s)} so far` : ""),
          h("td", {}, j.file ? (/\.mp4$/i.test(j.file) ? h("video", { src: fileUrl(j.file), controls: true, preload: "metadata" }) : h("a", { onclick: () => showMedia(j.file) }, baseName(j.file))) : null,
            j.failure ? h("div", { class: "fail" }, j.failure) : null),
          h("td", { class: "small" }, j.accepted ? h("div", {}, h("b", {}, j.accepted.by), h("div", { class: "muted" }, j.accepted.note)) : null,
            j.input_review ? h("div", { class: "faint" }, `input: ${j.input_review.by}`) : null),
          h("td", {}, h("div", { class: "col" },
            j.status === "review" ? h("button", { class: "sm primary", onclick: () => commandDialog(`accept ${j.key}`, { script: "tools/workbench.py", command: "accept", preset: Object.assign({}, pre, { job: j.key, by }), hide: ["project"], hints }, "Accept only after the review. --by is the real reviewer: user in a guided film, FAMILY/reviewer-id in an autonomous one. --note says what was checked.") }, "accept…") : null,
            j.status !== "waiting" ? h("button", { class: "sm", onclick: () => commandDialog(`retry ${j.key}`, { script: "tools/workbench.py", command: "retry", preset: Object.assign({}, pre, { job: j.key }), hide: ["project"] }, "Change the prompt, seed or pictures of the take first (the agent does that in production.json). --note says what was corrected and why.") }, "retry…") : null))))),
      P.outdated.length ? h("div", { class: "note-box", style: { marginTop: "12px" } }, `Records from an older version of this film: ${P.outdated.join(", ")}. Retry the first of them.`) : null);
  }
  if (tab === "films") {
    const films = P.films.map((f) => h("div", { class: "card" }, h("h3", {}, f.name), h("video", { src: fileUrl(f.file), controls: true, preload: "metadata" }),
      h("div", { class: "row small", style: { marginTop: "6px" } }, f.accepted ? badge("accepted", "ok") : badge("waiting for review", "acc"), h("span", { class: "faint mono" }, baseName(f.file)))));
    if (P.quick_hd) films.push(h("div", { class: "card" }, h("h3", {}, "Quick HD (stage 1 enlarged to 1080p)"), h("video", { src: fileUrl(P.quick_hd.file), controls: true, preload: "metadata" }),
      h("div", { class: "faint small", style: { marginTop: "6px" } }, `exported in ${fmtTime(P.quick_hd.elapsed_s)}`)));
    const clips = P.jobs.filter((j) => j.file && /\.mp4$/i.test(j.file) && !["preview", "master", "final4k"].includes(j.type));
    return h("div", {}, films.length ? h("div", { class: "film-grid" }, films) : h("div", { class: "empty card" }, "No film yet."),
      P.delivered ? h("div", { class: "note-box", style: { marginTop: "12px" } }, `Delivered ${fmtTime(P.delivered.elapsed_since_init_s)} after init.`) : null,
      clips.length ? h("div", { style: { marginTop: "16px" } }, h("h3", {}, "Clips"), h("div", { class: "film-grid" }, clips.map((j) => h("div", { class: "card" }, h("div", { class: "row small" }, h("b", { class: "mono" }, j.key), statusBadge(j.status)), h("video", { src: fileUrl(j.file), controls: true, preload: "metadata", style: { marginTop: "6px" } }))))) : null);
  }
  if (tab === "plan") {
    const t = P.texts;
    return h("div", { class: "grid g2" },
      h("div", { class: "card" }, h("h3", {}, "plan.md"), t["plan.md"] ? h("pre", {}, t["plan.md"]) : h("div", { class: "faint" }, "plan.md is not written yet. The agent writes it.")),
      h("div", { class: "card" }, h("h3", {}, "corrections.md"), t["corrections.md"] ? h("pre", {}, t["corrections.md"]) : h("div", { class: "faint" }, "No corrections.md."),
        h("h3", { style: { marginTop: "14px" } }, "Brief"), h("pre", {}, P.plan.brief || "–")));
  }
  if (tab === "shots") {
    const scenes = P.plan.scenes || [];
    if (!scenes.length) return h("div", { class: "empty card" }, "No scenes in production.json yet.");
    return h("div", {}, scenes.map((c, ci) => h("div", { class: "card" },
      h("h2", {}, `Scene ${ci + 1}`, c.image ? h("span", { class: "muted small" }, ` · start picture ${c.image}`) : null),
      h("div", { class: "row small", style: { marginBottom: "10px" } }, (c.refs || []).map((r) => h("a", { onclick: () => showMedia(`${P.path}/${r}`), class: "badge" }, r)),
        Object.entries(c).filter(([k]) => !["shots", "refs", "image"].includes(k)).map(([k, v]) => badge(`${k}: ${JSON.stringify(v)}`))),
      (c.shots || []).map((s, si) => h("div", { class: "shot" },
        h("div", { class: "row small", style: { marginBottom: "6px" } }, h("b", {}, `Shot ${si + 1}`), badge(`${s.frames} frames`), badge(`seed ${s.seed}`),
          (s.voices || []).map((v) => h("a", { class: "badge info", onclick: () => showMedia(`${P.path}/${v}`) }, `voice ${v}`)),
          Object.entries(s).filter(([k]) => !["prompt", "frames", "seed", "voices"].includes(k)).map(([k, v]) => badge(`${k}: ${JSON.stringify(v)}`))),
        h("pre", {}, s.prompt || "")))))) ;
  }
  if (tab === "media") {
    const make = h("div", { class: "row", style: { marginBottom: "12px" } }, h("button", { onclick: () => commandDialog("Make a picture (Qwen Image 2.1)", { script: "ui/make_image.py",
      preset: { out: `${P.path}/images/picture_${Math.floor(Date.now() / 1000)}.png`, comfy_root: setupValue("comfy_root") } }) }, "Make a picture…"),
      h("span", { class: "faint small" }, "For start pictures, portraits and empty rooms. The chat can write the prompt and review the result."));
    if (!P.files.length) return h("div", {}, make, h("div", { class: "empty card" }, "No pictures or sounds in the project folder."));
    return h("div", {}, make, h("div", { class: "media-grid" }, P.files.map((f) => h("div", { class: "media" },
      f.kind === "picture" ? h("div", { class: "pic", onclick: () => showMedia(f.path) }, h("img", { src: fileUrl(f.path), loading: "lazy" })) : h("div", { style: { padding: "10px" } }, h("audio", { src: fileUrl(f.path), controls: true, preload: "none" })),
      h("div", { class: "info" }, h("b", {}, f.name), h("span", { class: "faint" }, fmtBytes(f.size)))))));
  }
  if (tab === "retries") {
    return h("div", { class: "grid g2" },
      h("div", { class: "card" }, h("h3", {}, "Retries"), P.retries.length ? P.retries.map((r, i) => h("div", { class: "note-box", style: { marginBottom: "8px" } }, h("b", {}, `${i + 1}. `), r.note || "(no note)", h("div", { class: "faint small mono" }, `set aside: ${r.jobs.join(", ") || "–"}${r.quick_hd ? " + Quick HD" : ""}`))) : h("div", { class: "faint" }, "No retries.")),
      h("div", { class: "card" }, h("h3", {}, "Stage changes"), P.stages.length ? P.stages.map((s) => h("div", { class: "note-box", style: { marginBottom: "8px" } }, `${s.before} → ${s.to}`, s.note ? ` · ${s.note}` : "", h("div", { class: "faint small" }, ago(s.at)))) : h("div", { class: "faint" }, "No stage changes.")));
  }
  if (tab === "json") return h("div", { class: "card" }, h("h3", {}, "production.json (read only)"), h("pre", { style: { maxHeight: "70vh" } }, JSON.stringify(P.plan, null, 2)));
  if (tab === "runs") return runTable(history);
  return h("div", {});
}

// Live preview on the project page: the ComfyUI job of this project, if one runs.
function updateLive() {
  const box = $("#live-box"); if (!box || !S.live) return;
  const c = S.comfy;
  const mine = c && c.job && c.job.project === S.live.project;
  const active = c && c.prompt_id && !c.finished;
  const pv = S.preview && active ? S.preview : null;
  box.replaceChildren(h("h3", {}, "Live from ComfyUI"),
    !c ? h("div", { class: "faint small" }, "Waiting for ComfyUI…")
      : !c.connected ? h("div", { class: "faint small" }, c.error || "ComfyUI is not connected.")
      : !active ? h("div", { class: "faint small" }, c.finished ? `Last job ${c.finished}.${c.error ? " " + c.error : ""}` : "Nothing renders right now.")
      : h("div", { class: "col" },
        h("div", { class: "row small" }, h("span", { class: "dot run" }), h("b", {}, mine ? `${c.job.key || "job"} of this film` : c.job ? `${c.job.name} · ${c.job.key || ""}` : "Another ComfyUI job"),
          c.node_type ? h("span", { class: "muted" }, c.node_type) : null, h("div", { class: "grow" }), c.eta ? h("span", { class: "muted" }, `about ${fmtTime(c.eta)} left in this node`) : null),
        c.max ? h("div", { class: "col", style: { gap: "3px" } }, bar(100 * c.value / c.max), h("div", { class: "faint small" }, `step ${c.value}/${c.max}${c.step_s ? ` · ${c.step_s.toFixed(1)} s per step` : ""}`)) : null,
        pv ? h("img", { src: `data:${pv.mime};base64,${pv.b64}`, style: { width: "100%", maxHeight: "260px", objectFit: "contain", background: "#000", borderRadius: "8px" } })
          : h("div", { class: "faint small" }, "No preview picture from this node. Progress is shown above; the finished clip appears in Jobs.")));
}

function drawRecipeProject(main, P) {
  const pre = { project: P.path };
  const forms = h("div", {});
  main.replaceChildren(
    h("div", { class: "page-head" }, h("a", { href: "#/recipes" }, "← Recipes"), h("h1", {}, P.name), badge("recipe", "info"), badge(P.plan.review_mode || ""), h("div", { class: "grow" }), deleteButton(P, () => { location.hash = "#/recipes"; })),
    h("div", { class: "faint small mono", style: { marginTop: "-10px", marginBottom: "12px" } }, P.path),
    P.errors.length ? h("div", { class: "err-box" }, P.errors.join("\n")) : null,
    h("div", { class: "card" }, h("h3", {}, "Jobs"), h("table", { class: "jobs" }, h("tr", {}, ["Job", "State", "Result", "Note"].map((x) => h("th", {}, x))),
      P.jobs.map((j) => h("tr", {}, h("td", { class: "mono" }, j.key), h("td", {}, statusBadge(j.status === "pending" ? "waiting" : j.status)),
        h("td", {}, j.video ? h("a", { onclick: () => showMedia(j.video) }, baseName(j.video)) : null), h("td", { class: "small" }, j.note || ""))))),
    h("div", { class: "card" }, h("h3", {}, "film.py"), forms));
  forms.append(commandForm({ script: "film.py", preset: Object.assign({ command: "status" }, pre), hide: ["project"] }));
  S.refresh = () => route();
}

function runTable(runs) {
  if (!runs.length) return h("div", { class: "empty card" }, "No commands run from this screen yet.");
  return h("div", { class: "card" }, h("table", { class: "jobs" }, h("tr", {}, ["When", "Command", "State", "Time", ""].map((x) => h("th", {}, x))),
    runs.map((r) => h("tr", {},
      h("td", { class: "small" }, ago(r.started)),
      h("td", { class: "mono small" }, r.display, r.label ? h("div", { class: "faint" }, r.label) : null),
      h("td", {}, badge(r.status, { ok: "ok", failed: "err", running: "info", stopped: "warn" }[r.status] || ""), r.code != null ? h("span", { class: "faint small" }, ` exit ${r.code}`) : null),
      h("td", { class: "small" }, r.ended ? fmtTime(r.ended - r.started) : ""),
      h("td", {}, h("div", { class: "row" }, h("button", { class: "sm", onclick: () => showLog(r.id) }, "log"),
        h("button", { class: "sm", onclick: () => runCommand(r.script, r.command, r.values) }, "run again")))))));
}
async function showLog(id) {
  try {
    const r = await API.get(`/api/history/${id}`);
    modal(r.run.display, h("div", { class: "col" }, h("div", { class: "row small" }, badge(r.run.status), h("span", { class: "faint" }, new Date(r.run.started * 1000).toLocaleString())),
      r.run.status === "failed" ? fixBox(r.run, r.log.slice(-30)) : null,
      h("pre", { style: { maxHeight: "60vh" } }, r.log.join("\n") || "(no output)")), [], true);
  } catch (e) { toast(e.message, "err"); }
}

// ================================================================================ setup
async function pageSetup(main) {
  S.setup = await API.get("/api/setup");
  const st = S.setup, saved = st.setup || {};
  const comfyRoot = saved.comfy_root;
  const inventory = saved.last_inventory;
  const savedView = Object.fromEntries(Object.entries(saved).filter(([k]) => k !== "last_inventory"));
  const modelsCard = h("div", { class: "card" });
  main.replaceChildren(
    h("div", { class: "page-head" }, h("h1", {}, "Computer & setup")),
    h("div", { class: "card" }, h("h3", {}, "This computer"), h("dl", { class: "kv" },
      h("dt", {}, "Filmworkbench"), h("dd", { class: "mono" }, st.root),
      h("dt", {}, "Python"), h("dd", { class: "mono" }, st.python),
      h("dt", {}, "Hugging Face CLI"), h("dd", {}, st.hf ? h("span", { class: "mono" }, st.hf) : badge("missing: needed for downloads", "warn")),
      h("dt", {}, "FFmpeg"), h("dd", {}, st.ffmpeg ? h("span", { class: "mono" }, st.ffmpeg) : badge("missing", "err")),
      h("dt", {}, "ComfyUI (progress)"), h("dd", { class: "mono" }, st.comfy_url))),
    h("div", { class: "steps", style: { marginTop: "14px" } },
      h("div", { class: "card" }, h("h2", {}, "What this computer can do"),
        h("p", { class: "muted small" }, "trial_report.py --detect shows the trial size for this graphics card and memory, without creating files. doctor checks Python modules, ComfyUI nodes and models before planning."),
        commandForm({ script: "tools/trial_report.py", preset: { detect: true }, only: ["detect", "nvidia_gb", "ram_gb"], runLabel: "Detect" }),
        h("details", { class: "cmd-card", style: { marginTop: "12px" } }, h("summary", {}, h("b", {}, "workbench.py doctor"), h("span", { class: "muted small" }, "check a mode and stage before planning")),
          commandForm({ script: "tools/workbench.py", command: "doctor", preset: { comfy_root: comfyRoot } })),
        h("details", { class: "cmd-card", style: { marginTop: "8px" } }, h("summary", {}, h("b", {}, "doctor.py"), h("span", { class: "muted small" }, "read-only report for the recipe workflow")),
          commandForm({ script: "doctor.py" }))),
      h("div", { class: "card" }, h("h2", {}, "Your choices (setup)"),
        h("p", { class: "muted small" }, "setup saves the image route, the Fast route and a local LLM that may share the graphics card, and reports what is missing. Nothing is downloaded."),
        commandForm({ script: "tools/workbench.py", command: "setup", preset: { comfy_root: comfyRoot }, onDone: () => route() }),
        h("div", { class: "grid g2", style: { marginTop: "14px" } },
          h("div", {}, h("h3", {}, "Saved choices"), Object.keys(savedView).length ? h("pre", {}, JSON.stringify(savedView, null, 2)) : h("div", { class: "faint small" }, "Nothing saved yet.")),
          h("div", {}, h("h3", {}, "Last inventory"), inventory ? inventorySummary(inventory) : h("div", { class: "faint small" }, "Run setup to scan."))),
        h("div", { style: { marginTop: "14px" } }, h("h3", {}, "Film preference for new films"),
          h("div", { class: "note-box", style: { marginBottom: "8px" } }, st.preference_text || st.preference || "–"),
          commandForm({ script: "tools/trial_report.py", only: ["remember"], runLabel: "Save preference", onDone: () => route() }))),
      modelsCard,
      h("div", { class: "card" }, h("h2", {}, "Check a project"),
        h("p", { class: "muted small" }, "check PROJECT --online asks the running ComfyUI for the nodes and models this film needs. Open the project for every other command."),
        commandForm({ script: "tools/workbench.py", command: "check", preset: { project: "projects/", comfy_root: comfyRoot, online: true } }))));
  drawModels(modelsCard, comfyRoot);
}
function inventorySummary(inv) {
  const issues = inv.issues || [], warns = inv.warnings || [], notes = inv.notes || [];
  const models = Object.keys(inv.models || {});
  return h("div", { class: "col" },
    issues.length ? h("div", { class: "err-box" }, issues.join("\n")) : badge("no issues", "ok"),
    warns.length ? h("div", { class: "note-box" }, warns.join("\n")) : null,
    notes.length ? h("div", { class: "faint small" }, notes.join("\n")) : null,
    h("details", {}, h("summary", { class: "muted small" }, `${models.length} model files, full report`), h("pre", {}, JSON.stringify(inv, null, 2))));
}

// Models: list the selection, download it with progress, verify it. All through setup_models.py.
let modelsState = { list: null, box: null, form: null };
function drawModels(card, comfyRoot) {
  const table = h("div", { id: "dl-box" });
  const form = commandForm({
    script: "setup_models.py", preset: { comfy_root: comfyRoot }, hide: ["download", "verify"],
    buttons: (vals) => [
      h("button", { onclick: async () => {
        try { modelsState.list = await API.post("/api/models/plan", { values: cleanValues(vals) }); S.download = null; drawDownloads(); } catch (e) { toast(e.message, "err"); }
      } }, "List files"),
      h("button", { class: "primary", onclick: async () => {
        let size = "";
        try { const l = await API.post("/api/models/plan", { values: cleanValues(vals) }); modelsState.list = l; size = fmtBytes(l.bytes); drawDownloads(); } catch (e) { toast(e.message, "err"); return; }
        runCommand("setup_models.py", null, cleanValues(Object.assign({}, vals, { download: true })),
          { confirm: `Download ${size} for ${modelsState.list.models.length} files.`, onDone: () => drawDownloads() });
      } }, "Download…"),
      h("button", { onclick: () => runCommand("setup_models.py", null, cleanValues(Object.assign({}, vals, { verify: true })), { onDone: () => drawDownloads() }) }, "Verify (SHA-256)"),
    ],
  });
  modelsState.box = table;
  card.replaceChildren(h("h2", {}, "Model files (setup_models.py)"),
    h("p", { class: "muted small" }, "List files shows the selection without downloading. Download needs the Hugging Face CLI (hf) and your permission to use the models (docs/MODELS.md). Verify reads every file and checks its SHA-256, which takes a while for about 55 GB."),
    form, table);
  drawDownloads();
}
function drawDownloads() {
  const box = modelsState.box || $("#dl-box"); if (!box) return;
  const d = S.download, list = modelsState.list;
  if (d) {
    const run = S.runs[d.run];
    box.replaceChildren(h("div", { class: "col", style: { marginTop: "14px" } },
      h("div", { class: "row" }, h("b", {}, d.mode === "verify" ? "Verifying" : "Downloading"), badge(run ? run.status : d.ended ? "ended" : "running", run && run.status === "ok" ? "ok" : run && run.status === "failed" ? "err" : "info"),
        h("div", { class: "grow" }), h("span", { class: "muted small" }, `${fmtBytes(d.got)} of ${fmtBytes(d.bytes)}${d.speed ? ` · ${fmtBytes(d.speed)}/s` : ""}${d.eta ? ` · about ${fmtTime(d.eta)} left` : ""}`)),
      bar(d.percent, d.models.every((m) => m.phase === "done") ? "ok" : ""),
      h("table", { class: "dl-table" }, h("tr", {}, ["File", "Size", "State", "Progress", "Speed", "Left"].map((x) => h("th", {}, x))),
        d.models.map((m) => h("tr", {}, h("td", { class: "mono small" }, m.file, m.reason ? h("div", { style: { color: "var(--err)" } }, m.reason) : null),
          h("td", { class: "small" }, fmtBytes(m.bytes)),
          h("td", {}, badge(m.status || m.phase, { done: "ok", failed: "err", downloading: "info", copying: "info", checking: "acc" }[m.phase] || "")),
          h("td", {}, bar(m.percent, m.phase === "done" ? "ok" : m.phase === "failed" ? "err" : ""), h("span", { class: "faint small" }, `${m.percent}%`)),
          h("td", { class: "small" }, m.speed ? `${fmtBytes(m.speed)}/s` : ""), h("td", { class: "small" }, m.eta ? fmtTime(m.eta) : ""))))));
  } else if (list) {
    box.replaceChildren(h("div", { class: "col", style: { marginTop: "14px" } }, h("b", {}, `${list.models.length} files, ${fmtBytes(list.bytes)} in total`),
      h("table", { class: "dl-table" }, h("tr", {}, ["File", "Size", "Target", "Source"].map((x) => h("th", {}, x))),
        list.models.map((m) => h("tr", {}, h("td", { class: "mono small" }, m.file), h("td", { class: "small" }, fmtBytes(m.bytes)), h("td", { class: "mono small" }, m.target),
          h("td", { class: "small" }, m.source ? h("a", { href: m.source, target: "_blank", rel: "noopener" }, "source") : ""))))));
  } else box.replaceChildren();
}

// ================================================================================ settings: handoff
async function pageSettings(main) {
  const st = await API.get("/api/settings");
  const ho = st.handoff;
  const lines = (x) => x.join("\n");
  const when = h("select", {}, [["off", "never"], ["local", "for films with family local (and --family local)"], ["always", "for every command that uses ComfyUI"]]
    .map(([v, t]) => h("option", { value: v, selected: ho.when === v }, t)));
  const before = h("textarea", { value: lines(ho.before), rows: 4, placeholder: "for example: curl -sf -m 1200 -X POST 'http://127.0.0.1:8600/api/comfyui/start?force=true&wait=true'" });
  const after = h("textarea", { value: lines(ho.after), rows: 2, placeholder: "usually empty" });
  const lock = h("input", { value: ho.lock_file, placeholder: "optional, an absolute path, for example /path/to/filmworkbench-gpu.lock" });
  const read = () => ({ handoff: { when: when.value, before: before.value.split("\n"), after: after.value.split("\n"), lock_file: lock.value } });
  main.replaceChildren(h("div", { class: "page-head" }, h("h1", {}, "Handoff commands")),
    h("div", { class: "card" },
      h("p", { class: "muted" }, "On a computer where a local LLM and ComfyUI take turns on the graphics card, something has to hand the card over before a render. Put your own shell commands here: the screen runs them before (and after) every command that uses ComfyUI: next, run, film.py next/retry/recover, render_example.py, and the --online checks."),
      h("p", { class: "muted small" }, "They run from the Filmworkbench folder. If one ends with an error, the film command does not run. Their output appears in the command's log with [handoff]. Stop also stops a handoff command that is still running."),
      h("div", { class: "form" }, h("div", { class: "fields" },
        h("label", { class: "f wide" }, "Run them", when, h("span", { class: "hint" }, "local: when the project's family is local, or the command's --family is local.")),
        h("label", { class: "f wide" }, "Before the command (one per line, in order)", before,
          h("span", { class: "hint" }, "For example: free the card from the LLM, then start ComfyUI and wait until it answers. Give curl a long -m: a start can wait for running LLM answers.")),
        h("label", { class: "f wide" }, "After the command (one per line)", after, h("span", { class: "hint" }, "Runs also when the command failed. Its failure doesn't change the command's result.")),
        h("label", { class: "f wide" }, "Hold this lock file while it runs", lock,
          h("span", { class: "hint" }, "An flock on this file is held from the first handoff command until the end. A GPU manager that watches the file can keep LLMs off the card for the whole run (run renders several jobs in a row)."))),
        h("div", { class: "row" },
          h("button", { class: "primary", onclick: async () => { try { await API.req("PUT", "/api/settings", read()); toast("Saved", "ok"); route(); } catch (e) { toast(e.message, "err"); } } }, "Save"),
          h("button", { onclick: async () => { try { await API.req("PUT", "/api/settings", read()); const r = await API.post("/api/settings/test-handoff"); S.runs[r.id] = r; S.logs[r.id] = []; S.follow = r.id; dockState.min = false; drawDock(); } catch (e) { toast(e.message, "err"); } } }, "Save and test"),
          h("span", { class: "faint small" }, "The test runs the commands without a film command.")))));
}

// ================================================================================ tools
async function pageTools(main) {
  const out = h("div", {});
  main.replaceChildren(h("div", { class: "page-head" }, h("h1", {}, "Tools")),
    h("div", { class: "card" }, h("h2", {}, "Transcript (wb_speech.py)"),
      h("p", { class: "muted small" }, "Transcribes a finished film on the CPU with a local openai-whisper checkpoint that you supply. The report is used by the pause tool."),
      commandForm({ script: "tools/wb_speech.py", onDone: (r) => { if (r.status === "ok" && r.values.report) showText(r.values.report, "Transcript report"); } })),
    h("div", { class: "card" }, h("h2", {}, "Pauses (wb_pauses.py)"),
      h("p", { class: "muted small" }, "list writes a picture and the lines around every pause of 2 s or more into --out. trim writes a new film without the stretches given with --remove. The film itself is never changed."),
      commandForm({ script: "tools/wb_pauses.py", preset: { command: "list" }, onDone: (r) => showPauses(r, out) }), out));
}
async function showPauses(run, box) {
  if (run.status !== "ok" || run.values.command !== "list" || !run.values.out) return;
  try {
    const files = await API.get(`/api/folder?path=${encodeURIComponent(run.values.out)}`);
    box.replaceChildren(h("h3", { style: { marginTop: "14px" } }, "Pauses"), h("div", { class: "media-grid" }, files.map((f) => /\.(png|jpe?g|webp)$/i.test(f)
      ? h("div", { class: "media" }, h("div", { class: "pic", onclick: () => showMedia(f) }, h("img", { src: fileUrl(f), loading: "lazy" })), h("div", { class: "info" }, baseName(f)))
      : h("div", { class: "media" }, h("div", { class: "info" }, h("a", { onclick: () => showText(f) }, baseName(f)))))));
  } catch (e) { toast(e.message, "err"); }
}

// ================================================================================ recipes
async function pageRecipes(main) {
  const list = (await API.get("/api/projects")).filter((p) => p.kind === "recipe");
  main.replaceChildren(h("div", { class: "page-head" }, h("h1", {}, "Recipes (older workflow)")),
    h("p", { class: "muted" }, "Projects with a film.json use the eight example recipes (docs/GATES.md)."),
    list.length ? h("div", { class: "proj-grid", style: { marginBottom: "16px" } }, list.map(projectCard)) : null,
    h("div", { class: "card" }, h("h2", {}, "film.py"), commandForm({ script: "film.py", preset: { command: "init", project: "projects/" } })),
    h("div", { class: "card" }, h("h2", {}, "render_example.py"), h("p", { class: "muted small" }, "The v0.1 dialogue starter. --check only reads; --run renders."), commandForm({ script: "render_example.py" })),
    h("div", { class: "card" }, h("h2", {}, "doctor.py"), commandForm({ script: "doctor.py" })));
}

// ================================================================================ all commands
async function pageCommands(main) {
  const groups = {};
  for (const [script, s] of Object.entries(S.schema)) (groups[s.group] = groups[s.group] || []).push(script);
  const card = (script, command, spec) => {
    const d = h("details", { class: "card cmd-card" }, h("summary", {}, h("b", {}, `${baseName(script)}${command ? " " + command : ""}`), h("span", { class: "muted small" }, about(script, command, spec).split("\n")[0])));
    d.addEventListener("toggle", () => { if (d.open && d.children.length === 1) d.append(commandForm({ script, command })); });
    return d;
  };
  main.replaceChildren(h("div", { class: "page-head" }, h("h1", {}, "All commands"), h("div", { class: "grow" }),
    h("button", { class: "sm", onclick: async () => { S.schema = await API.post("/api/schema/reload"); route(); } }, "Reload options from the scripts")),
    h("p", { class: "muted small" }, "Every command and option, read from the scripts themselves. Each form shows the exact command before it runs."),
    Object.entries(groups).map(([g, scripts]) => h("div", { style: { marginBottom: "18px" } }, h("h3", {}, g),
      scripts.flatMap((script) => { const s = S.schema[script]; return Object.keys(s.commands).length ? Object.entries(s.commands).map(([c, spec]) => card(script, c, spec)) : [card(script, null, s)]; }))));
}

async function pageHistory(main) {
  const runs = await API.get("/api/history?limit=500");
  main.replaceChildren(h("div", { class: "page-head" }, h("h1", {}, "History")), runTable(runs));
  S.refresh = () => route();
}

// ================================================================================ start
(async function start() {
  try {
    [S.schema, S.setup] = await Promise.all([API.get("/api/schema"), API.get("/api/setup")]);
    for (const r of await API.get("/api/history?limit=50")) { S.runs[r.id] = r; S.logs[r.id] = S.logs[r.id] || []; }
    const running = Object.values(S.runs).find((r) => r.status === "running" && !r.read_only);
    if (running) { S.follow = running.id; API.get(`/api/history/${running.id}?tail=300`).then((x) => { S.logs[running.id] = x.log.map((t) => ["out", t]); drawDock(); }); }
  } catch (e) { $("#main").replaceChildren(h("div", { class: "err-box" }, `Cannot reach the screen server: ${e.message}`)); return; }
  connect();
  window.addEventListener("hashchange", route);
  route();
})();
