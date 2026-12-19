// The dock at the bottom of every page: the command that runs, its output, ComfyUI's step progress, the live
// preview, download progress and Stop. It minimises to a pill (remembered). Loaded after app.js.
"use strict";

const dockState = { min: localStorage.getItem("fwDockMin") === "1", closed: null, stopAsked: {}, autoscroll: true, pending: false };

function drawDockSoon() {
  if (dockState.pending) return;
  dockState.pending = true;
  requestAnimationFrame(() => { dockState.pending = false; drawDock(); });
}

function dockRun() {
  const r = S.follow && S.runs[S.follow];
  if (r && dockState.closed !== r.id) return r;
  const running = Object.values(S.runs).filter((x) => x.status === "running" && !x.read_only).sort((a, b) => b.started - a.started)[0];
  return running || null;
}

async function stopRun(run) {
  const force = dockState.stopAsked[run.id];
  const ok = await confirmBox(force ? "Force the command to end?" : "Stop this command?", h("div", { class: "col" },
    h("div", { class: "cmdline" }, h("span", {}, run.display)),
    h("div", { class: "note-box" }, force
      ? "This kills the command and the programs it started at once, without cleaning up. Use it only if Stop did not end it. If controller.lock is left behind, the next command says how to move it away."
      : "Stop works like Ctrl+C. The command removes its lock and ends. A clip that ComfyUI already has keeps rendering there. Afterwards run status, then next: next fetches the same job instead of starting it again.")),
    force ? "Force stop" : "Stop");
  if (!ok) return;
  try { await API.post(`/api/stop/${run.id}?force=${force ? "true" : "false"}`); dockState.stopAsked[run.id] = true; toast(force ? "Killed" : "Stop sent (Ctrl+C)", "ok"); }
  catch (e) { toast(e.message, "err"); }
}

function drawDock() {
  const el = $("#dock");
  const run = dockRun();
  const c = S.comfy;
  const comfyActive = c && c.connected && c.prompt_id && !c.finished;
  if (!run && !comfyActive) { el.className = "hidden"; document.body.classList.remove("has-dock"); return; }
  const status = run ? run.status : "running";
  const kind = status === "running" ? "run" : status === "ok" ? "ok" : "err";
  const elapsed = run ? ((run.ended || Date.now() / 1000) - run.started) : 0;
  if (dockState.min) {
    el.className = `min ${kind}`;
    document.body.classList.remove("has-dock");
    el.replaceChildren(h("div", { class: "pill", onclick: () => { dockState.min = false; localStorage.setItem("fwDockMin", "0"); drawDock(); } },
      h("span", { class: `dot ${status === "running" ? "run" : status === "ok" ? "ok" : "err"}` }),
      h("b", {}, run ? (run.command || baseName(run.script)) : "ComfyUI"),
      comfyActive && c.max ? bar(100 * c.value / c.max) : null,
      h("span", { class: "muted" }, comfyActive && c.max ? `${c.value}/${c.max}` : run ? fmtTime(elapsed) : "")));
    return;
  }
  el.className = kind;
  document.body.classList.add("has-dock");
  const lines = run ? (S.logs[run.id] || []) : [];
  const log = h("div", { class: "log" }, lines.slice(-300).map(([stream, text, live]) => h("div", { class: `${stream === "err" ? "err" : stream === "note" ? "note" : ""} ${live ? "live" : ""}` }, text || " ")));
  const oldLog = $(".log", el);
  const keepBottom = !oldLog || oldLog.scrollTop + oldLog.clientHeight >= oldLog.scrollHeight - 30;
  const d = S.download && run && S.download.run === run.id ? S.download : null;
  const pv = comfyActive && S.preview ? S.preview : null;
  el.replaceChildren(h("div", { class: "dock-inner" },
    h("div", { class: "dock-main" },
      h("div", { class: "dock-head" },
        h("span", { class: `dot ${status === "running" ? "run" : status === "ok" ? "ok" : "err"}` }),
        run ? h("span", { class: "dock-cmd", title: run.display }, run.display) : h("span", { class: "dock-cmd" }, "No command from this screen is running"),
        run ? badge(status === "running" ? fmtTime(elapsed) : `${status}${run.code != null ? " · exit " + run.code : ""} · ${fmtTime(elapsed)}`, kind === "ok" ? "ok" : kind === "err" ? "err" : "info") : null,
        run && status === "running" && run.step && run.step.startsWith("handoff") ? badge(run.step, "acc") : null,
        run && status === "running" ? h("button", { class: "sm danger", onclick: () => stopRun(run) }, dockState.stopAsked[run.id] ? "Force stop" : "Stop") : null,
        run ? h("button", { class: "sm ghost", title: "full log", onclick: () => showLog(run.id) }, "log") : null,
        h("button", { class: "sm ghost", title: "minimise", onclick: () => { dockState.min = true; localStorage.setItem("fwDockMin", "1"); drawDock(); } }, "▁"),
        run && status !== "running" ? h("button", { class: "sm ghost", title: "close", onclick: () => { dockState.closed = run.id; S.follow = null; drawDock(); } }, "✕") : null),
      comfyActive ? h("div", { class: "dock-comfy" },
        h("b", {}, c.job ? `${c.job.name} · ${c.job.key || "job"}` : "Another ComfyUI job"),
        c.node_type ? h("span", { class: "muted" }, c.node_type) : c.node ? h("span", { class: "muted" }, `node ${c.node}`) : null,
        c.max ? bar(100 * c.value / c.max) : null,
        c.max ? h("span", {}, `step ${c.value}/${c.max}`) : h("span", { class: "muted" }, "working"),
        c.step_s ? h("span", { class: "muted" }, `${c.step_s.toFixed(1)} s/step`) : null,
        c.eta ? h("span", { class: "muted" }, `about ${fmtTime(c.eta)} left in this node`) : null,
        h("span", { class: "faint" }, `ComfyUI job for ${fmtTime(Date.now() / 1000 - c.started)}`)) : null,
      d ? h("div", { class: "dock-comfy" }, h("b", {}, d.mode === "verify" ? "Verify" : "Download"), bar(d.percent), h("span", {}, `${d.percent}% · ${fmtBytes(d.got)} of ${fmtBytes(d.bytes)}`),
        d.speed ? h("span", { class: "muted" }, `${fmtBytes(d.speed)}/s`) : null, d.eta ? h("span", { class: "muted" }, `about ${fmtTime(d.eta)} left`) : null,
        (() => { const m = d.models.find((x) => !["done", "failed", "waiting", "not started", "stopped"].includes(x.phase)); return m ? h("span", { class: "faint" }, `${m.phase} ${m.file} ${m.percent}%`) : null; })()) : null,
      run ? log : null,
      run && status === "failed" && typeof fixBox === "function" ? fixBox(run, lines.slice(-30).map((l) => l[1])) : null),
    h("div", { class: "dock-side" },
      h("div", { class: "dock-thumb", onclick: () => pv && modal("Live preview", h("img", { class: "full", src: `data:${pv.mime};base64,${pv.b64}` }), [], true) },
        pv ? h("img", { src: `data:${pv.mime};base64,${pv.b64}` }) : comfyActive ? "No preview picture from this node" : "Live preview appears while ComfyUI renders"),
      h("div", { class: "faint small" }, comfyActive ? comfyLabel() : c && !c.connected ? "ComfyUI not connected" : "ComfyUI idle"))));
  const newLog = $(".log", el);
  if (newLog) { if (keepBottom) newLog.scrollTop = newLog.scrollHeight; else if (oldLog) newLog.scrollTop = oldLog.scrollTop; }
}

// Elapsed times tick even without new output.
setInterval(() => { if (!dockState.min && dockRun() && dockRun().status === "running") drawDockSoon(); }, 1000);
