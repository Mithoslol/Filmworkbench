// The chat window: claude, codex or the local model, working in the Filmworkbench folder.
// Loaded after app.js. Everything from the agents is put into the page as text, never as HTML.
"use strict";

const CHAT = {
  open: localStorage.getItem("fwChatOpen") === "1", big: localStorage.getItem("fwChatBig") === "1",
  agent: localStorage.getItem("fwChatAgent") || "claude", mode: {}, data: null, source: null, locked: false,
  drafts: {}, picks: {},
};
const CHAT_MODES = { ask: { claude: "ask before changes", local: "ask before changes", codex: "read only" }, plan: "plan only", write: "allow changes", auto: "autonomous" };

// ------------------------------------------------------------------ a little markdown, built from text nodes
function chatInline(text) {
  const out = []; let last = 0;
  const re = /(`[^`\n]+`)|(\*\*[^*\n]+\*\*)|\[([^\]\n]+)\]\((https?:\/\/[^\s)]+)\)|(https?:\/\/[^\s<>()"']+[^\s<>()"'.,;:])/g;
  for (const m of text.matchAll(re)) {
    out.push(text.slice(last, m.index)); last = m.index + m[0].length;
    if (m[1]) out.push(h("code", {}, m[1].slice(1, -1)));
    else if (m[2]) out.push(h("b", {}, m[2].slice(2, -2)));
    else out.push(chatLink(m[4] || m[5], m[3] || m[5]));
  }
  out.push(text.slice(last));
  return out;
}
function chatLink(url, label) {
  const link = h("a", { href: url, target: "_blank", rel: "noopener noreferrer" }, label);
  let parsed; try { parsed = new URL(url); } catch { return link; }
  // A file of this screen: show the picture or the video right in the chat.
  if (parsed.host !== location.host || parsed.pathname !== "/api/file") return link;
  const path = parsed.searchParams.get("path") || "";
  if (/\.(png|jpe?g|webp)$/i.test(path)) return h("div", {}, link, h("img", { src: parsed.pathname + parsed.search, loading: "lazy" }));
  if (/\.(mp4|webm)$/i.test(path)) return h("div", {}, link, h("video", { src: parsed.pathname + parsed.search, controls: true, preload: "metadata" }));
  return link;
}
function chatMarkdown(text) {
  const parts = String(text).split(/^```[^\n]*$/m);
  return parts.map((part, i) => i % 2
    ? h("pre", {}, part.replace(/^\n|\n$/g, ""))
    : h("div", { class: "chat-text" }, chatInline(part.replace(/^\n+|\n+$/g, "").replace(/^#{1,4} (.*)$/gm, "**$1**"))));
}

// ------------------------------------------------------------------ server
async function chatLoad() {
  try {
    CHAT.data = await API.req("GET", "/api/chat/state", undefined, { quiet: true });
    CHAT.locked = false;
    for (const [a, t] of Object.entries(CHAT.data.talks)) CHAT.mode[a] = CHAT.mode[a] || t.mode;
    chatListen();
  } catch (e) {
    CHAT.locked = true;
    if (!/Password/.test(e.message)) toast(e.message, "err");
  }
  chatDraw();
}
function chatListen() {
  if (CHAT.source) return;
  const source = new EventSource("/api/chat/events");
  CHAT.source = source;
  let lost = false;
  source.onmessage = (m) => chatEvent(JSON.parse(m.data));
  source.onerror = () => { lost = true; if (source.readyState === EventSource.CLOSED) { CHAT.source = null; setTimeout(chatLoad, 3000); } };
  source.onopen = () => { if (lost) { lost = false; chatLoad(); } };
}
function chatEvent(e) {
  const d = CHAT.data; if (!d) return;
  const talk = e.agent ? d.talks[e.agent] : null;
  if (e.type === "item") {
    const i = talk.items.findIndex((x) => x.id === e.item.id);
    if (i < 0) talk.items.push(e.item); else talk.items[i] = e.item;
  } else if (e.type === "delta") {
    const item = talk.items.find((x) => x.id === e.id);
    if (item) item.text += e.text;
  } else if (e.type === "busy") talk.busy = e.busy;
  else if (e.type === "ask") d.pending.push(e.ask);
  else if (e.type === "answered") d.pending = d.pending.filter((p) => p.id !== e.id);
  else if (e.type === "mode") CHAT.mode[e.agent] = e.mode;
  else if (e.type === "run") { talk.mode = e.mode; talk.paused = e.paused; }
  else if (e.type === "reset") talk.items = [];
  chatDrawSoon();
}
async function chatPost(url, body) {
  try { await API.post(url, body); return true; } catch (e) { toast(e.message, "err"); return false; }
}

// ------------------------------------------------------------------ window
let chatTimer = null;
function chatDrawSoon() { if (!chatTimer) chatTimer = setTimeout(() => { chatTimer = null; chatDraw(); }, 80); }

function chatToggle(open) {
  CHAT.open = open === undefined ? !CHAT.open : open;
  localStorage.setItem("fwChatOpen", CHAT.open ? "1" : "0");
  chatDraw();
  if (CHAT.open && !CHAT.data) chatLoad();
}

function chatItem(item) {
  if (item.kind === "tool") {
    const open = CHAT.picks[item.id];
    return h("div", { class: `chat-tool ${item.status}` },
      h("div", { class: "head", onclick: () => { CHAT.picks[item.id] = !open; chatDraw(); } },
        h("span", { class: `dot ${item.status === "running" ? "run" : item.status === "failed" ? "err" : "ok"}` }),
        h("b", {}, item.name), h("span", { class: "what" }, item.text)),
      open ? h("pre", {}, item.text + (item.output ? `\n\n${item.output}` : "")) : null);
  }
  if (item.kind === "user") return h("div", { class: "chat-msg user" }, item.text);
  if (item.kind === "error") return h("div", { class: "chat-msg error" }, item.text);
  if (item.kind === "note") return h("div", { class: "chat-note" }, item.text);
  return item.text ? h("div", { class: "chat-msg" }, chatMarkdown(item.text)) : null;
}

function chatQuestions(ask) {
  const picked = CHAT.picks[ask.id] = CHAT.picks[ask.id] || {};
  const questions = ask.input.questions || [];
  const value = (q) => { const p = picked[q.question] || {}; return [...(p.options || []), p.other].filter(Boolean).join(", "); };
  return h("div", { class: "chat-ask" }, questions.map((q) => {
    const p = picked[q.question] = picked[q.question] || { options: [], other: "" };
    return h("div", { class: "q" }, h("b", {}, q.question),
      (q.options || []).map((o) => h("button", { class: `opt ${p.options.includes(o.label) ? "on" : ""}`, title: o.description || "",
        onclick: () => {
          p.options = q.multiSelect ? (p.options.includes(o.label) ? p.options.filter((x) => x !== o.label) : [...p.options, o.label]) : [o.label];
          p.other = ""; chatDraw();
        } }, h("span", {}, o.label), o.description ? h("small", {}, o.description) : null)),
      h("input", { id: `chat-other-${ask.id}-${questions.indexOf(q)}`, placeholder: "or type your own answer", value: p.other,
        oninput: (e) => { p.other = e.target.value; if (!q.multiSelect) p.options = []; } }));
  }),
    h("div", { class: "row" }, h("button", { class: "primary sm", onclick: () => {
      const answers = {};
      for (const q of questions) { if (!value(q)) return toast(`Answer: ${q.question}`, "err"); answers[q.question] = value(q); }
      chatPost("/api/chat/answer", { id: ask.id, allow: true, answers });
    } }, "Send answer"), h("button", { class: "sm ghost", onclick: () => chatPost("/api/chat/answer", { id: ask.id, allow: false }) }, "Skip")));
}

function chatAsk(ask) {
  if (ask.tool === "AskUserQuestion") return chatQuestions(ask);
  const plan = ask.tool === "ExitPlanMode";
  const why = h("input", { id: `chat-why-${ask.id}`, placeholder: plan ? "what to change in the plan" : "if not: what instead (optional)", value: CHAT.drafts[ask.id] || "",
    oninput: (e) => { CHAT.drafts[ask.id] = e.target.value; } });
  const answer = (allow, always) => chatPost("/api/chat/answer", { id: ask.id, allow, always, message: CHAT.drafts[ask.id] || "" });
  return h("div", { class: "chat-ask" },
    h("b", {}, plan ? "Start working on this plan?" : `${ask.agent} wants to use ${ask.tool}`),
    ask.why ? h("div", { class: "small" }, ask.why) : null,
    plan ? h("div", { class: "plan" }, chatMarkdown(ask.input.plan || "")) : h("pre", {}, ask.tool === "Bash" ? ask.input.command : JSON.stringify(ask.input, null, 1)),
    why,
    h("div", { class: "row" },
      h("button", { class: "primary sm", onclick: () => answer(true, false) }, plan ? "Start" : "Allow"),
      !plan && ask.suggestions.length ? h("button", { class: "sm", onclick: () => answer(true, true), title: "Don't ask again for this kind of call in this conversation" }, "Allow for this chat") : null,
      h("button", { class: "sm", onclick: () => answer(false, false) }, plan ? "Keep planning" : "Deny")));
}

function chatLogin() {
  const input = h("input", { type: "password", id: "chat-password", placeholder: "password", autocomplete: "current-password" });
  const go = async () => { if (await chatPost("/api/auth/login", { password: input.value })) chatLoad(); };
  input.addEventListener("keydown", (e) => { if (e.key === "Enter") go(); });
  return h("div", { class: "chat-login" }, h("p", {}, "The chat can change files and run commands on the computer, so it asks for the password."),
    h("p", { class: "faint small" }, "It is in this file on the computer that runs the screen: ~/.config/filmworkbench-screen/password"),
    input, h("button", { class: "primary", onclick: go }, "Open the chat"));
}

function chatDraw() {
  const box = $("#chat");
  box.className = CHAT.open ? (CHAT.big ? "open big" : "open") : "";
  if (!CHAT.open) { box.replaceChildren(h("button", { class: "chat-fab", onclick: () => chatToggle(true) }, "✦ Chat")); return; }

  const focus = document.activeElement && box.contains(document.activeElement) ? { id: document.activeElement.id, at: document.activeElement.selectionStart } : null;
  const old = $(".chat-body", box);
  const atEnd = !old || old.scrollHeight - old.scrollTop - old.clientHeight < 60;
  const top = old ? old.scrollTop : 0;

  const d = CHAT.data, agent = CHAT.agent;
  const talk = d ? d.talks[agent] : null;
  const busy = talk && talk.busy;
  const not = d ? d.ready[agent] : null;
  const modes = d ? d.modes[agent] : ["ask"];
  if (!modes.includes(CHAT.mode[agent])) CHAT.mode[agent] = "ask";

  const pick = h("select", { id: "chat-agent", title: "Who answers", onchange: (e) => { CHAT.agent = e.target.value; localStorage.setItem("fwChatAgent", CHAT.agent); chatDraw(); } },
    ["claude", "codex", "local"].map((a) => h("option", { value: a, selected: a === agent }, a + (d && d.talks[a].busy ? " …" : ""))));
  const mode = h("select", { id: "chat-mode", title: "What it may do", onchange: (e) => { CHAT.mode[agent] = e.target.value; } },
    modes.map((m) => h("option", { value: m, selected: m === CHAT.mode[agent] }, m === "ask" ? CHAT_MODES.ask[agent] : CHAT_MODES[m])));
  mode.addEventListener("change", chatDraw);

  const head = h("div", { class: "chat-head" }, pick, CHAT.locked ? null : mode, h("span", { class: "grow" }),
    CHAT.locked ? null : [
      h("button", { class: "sm ghost", title: "New conversation", onclick: () => { if (confirm(`Start a new conversation with ${agent}? This one is removed from the window.`)) chatPost("/api/chat/reset", { agent }); } }, "new"),
      h("button", { class: "sm ghost", title: "Restart the screen, after changes to its code", onclick: async () => { if (await chatPost("/api/restart", {})) toast("The screen restarts…", "ok"); } }, "↻")],
    h("button", { class: "sm ghost", title: CHAT.big ? "Smaller" : "Larger", onclick: () => { CHAT.big = !CHAT.big; localStorage.setItem("fwChatBig", CHAT.big ? "1" : "0"); chatDraw(); } }, CHAT.big ? "▾" : "▴"),
    h("button", { class: "sm ghost", title: "Close", onclick: () => chatToggle(false) }, "✕"));

  let body, foot = null;
  if (CHAT.locked) body = h("div", { class: "chat-body" }, chatLogin());
  else if (!d) body = h("div", { class: "chat-body" }, h("div", { class: "faint" }, "Loading…"));
  else {
    const asks = d.pending.filter((p) => p.agent === agent);
    body = h("div", { class: "chat-body" },
      not ? h("div", { class: "chat-msg error" }, not) : null,
      talk.items.length ? talk.items.map(chatItem) : h("div", { class: "faint small" }, "Plan a film, ask a question, have a picture made, find and fix a fault, or restart a job."),
      asks.map(chatAsk),
      talk.paused ? h("div", { class: "chat-paused" }, busy ? "Paused. What is running finishes; nothing new starts. Resume, or write what to do instead." : "Paused. Resume to go on.")
        : busy && !asks.length ? h("div", { class: "faint small chat-wait" }, h("span", { class: "dot run" }), ` ${agent} is working${talk.mode === "auto" ? " on its own" : ""}…`) : null);
    const input = h("textarea", { id: "chat-input", rows: 2, placeholder: talk.paused ? "What to do instead" : `Message ${agent} (Enter sends, Shift+Enter: new line)`, value: CHAT.drafts[agent] || "",
      oninput: (e) => { CHAT.drafts[agent] = e.target.value; } });
    const send = async () => {
      const text = (CHAT.drafts[agent] || "").trim(); if (!text || (busy && !talk.paused)) return;
      CHAT.drafts[agent] = ""; input.value = "";
      if (!await chatPost("/api/chat/send", { agent, text, mode: CHAT.mode[agent] })) { CHAT.drafts[agent] = text; chatDraw(); }
    };
    input.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(); } });
    const pause = (paused) => chatPost("/api/chat/pause", { agent, paused });
    foot = h("div", { class: "chat-foot" }, input,
      talk.paused ? h("button", { class: "sm primary", onclick: () => pause(false) }, "▶ Resume") : null,
      !talk.paused && busy && talk.mode === "auto" ? h("button", { class: "sm", onclick: () => pause(true) }, "⏸ Pause") : null,
      !busy || talk.paused ? h("button", { class: "sm", onclick: send, disabled: !!not }, "Send") : null,
      busy ? h("button", { class: "sm danger", onclick: () => chatPost("/api/chat/stop", { agent }) }, "Stop") : null);
  }
  const warn = !CHAT.locked && CHAT.mode[agent] === "auto"
    ? h("div", { class: "chat-auto" }, "Autonomous: changes files and runs commands without asking. Installs, downloads, pushes and your sign-off still wait for you.") : null;
  box.replaceChildren(...[head, warn, body, foot].filter(Boolean));
  body.scrollTop = atEnd ? body.scrollHeight : top;
  if (focus && focus.id) { const el = document.getElementById(focus.id); if (el) { el.focus(); if (focus.at != null && el.setSelectionRange) try { el.setSelectionRange(focus.at, focus.at); } catch { /* not a text field */ } } }
}

chatDraw();
if (CHAT.open) chatLoad();
