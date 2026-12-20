// What to do about an error: the messages of the Filmworkbench scripts, each with where to go and what to change.
// Loaded after app.js. The scripts' own message stays the authority; this only points to the place to fix it.
"use strict";

// go(kind, ...): a button. Kinds: page(hash) · tab(name) · again (the same form) · form(script, command, preset) · doc(path)
const FIXES = [
  [/Reviewer must be user \(guided\) or FAMILY\/reviewer-id/, "The reviewer name doesn't fit this film",
    "In a guided film --by is user. In an autonomous film it is FAMILY/reviewer-id, for example claude/reviewer-1: the reviewer who really checked it. The family is fixed in production.json.",
    [["again", "Open the form again"]]],
  [/Record actual review with --by and --note/, "--by and --note are missing",
    "Record who checked it (--by) and what was checked (--note). A new clip needs both before it renders.",
    [["again", "Open the form again"]]],
  [/Review plan\.md, then approve|Plan review required/, "The plan is not approved yet",
    "Read plan.md and the shots, then approve. In a guided film you approve with --by user.",
    [["tab", "Read the plan", "plan"], ["form", "approve…", "tools/workbench.py", "approve"]]],
  [/Write plan\.md/, "plan.md is empty",
    "The director (the agent) writes plan.md and the shots in production.json. The screen doesn't edit them.",
    [["tab", "Open the plan", "plan"], ["doc", "How to plan", "docs/NEW_FILM.md"]]],
  [/Plan already approved/, "The plan is approved already",
    "Nothing to do here. Continue with next. Later changes to the story go into corrections.md.",
    [["form", "next…", "tools/workbench.py", "next"]]],
  [/First start: run setup|Choose explicitly: setup --image-route/, "Setup choices are missing",
    "Run setup once and choose the picture route. A Fast film also needs --mode fast and a --fast-route. Nothing is downloaded.",
    [["page", "Open setup", "#/setup"]]],
  [/Specify --comfy-root|Use the ComfyUI base directory|--comfy-root must contain/, "--comfy-root is missing or wrong",
    "Give the ComfyUI folder that holds input/ and output/ (and models/ for setup_models.py). setup saves it, and the forms fill it in.",
    [["again", "Open the form again"], ["page", "See the saved choice", "#/setup"]]],
  [/no ComfyUI listens on 127\.0\.0\.1:8188|ComfyUI at .* is not reachable|Connection refused/, "ComfyUI is not running",
    "Start ComfyUI on 127.0.0.1:8188. If a local LLM and ComfyUI take turns on the graphics card, let the handoff commands start it before each render.",
    [["page", "Handoff commands", "#/settings"], ["doc", "Setup", "docs/SETUP.md"]]],
  [/another program computes on the graphics card/, "Another program uses the graphics card",
    "End it first: one GPU job at a time. If it is your local LLM: hand the card over with the handoff commands, or let it stay with setup --llm-server PROGRAM.",
    [["page", "Handoff commands", "#/settings"], ["page", "setup --llm-server", "#/setup"], ["doc", "Local LLM", "docs/LOCAL_LLM.md"]]],
  [/less than half of the graphics card is free/, "The local LLM didn't leave the card",
    "It must unload itself after a few idle seconds (--llm-sleeps), or the handoff commands must free the card.",
    [["page", "Handoff commands", "#/settings"], ["doc", "Local LLM", "docs/LOCAL_LLM.md"]]],
  [/ComfyUI is busy/, "ComfyUI has another job",
    "Wait until its queue is empty (the dock shows it), then run the command again.", []],
  [/Missing locally:|Missing Python module|Image weight:|Verify local image node|Missing .*node/, "Files or nodes are missing",
    "The report lists each missing model with its source and target folder. Download model files under Setup (with your permission and the licence checked). Install nodes into ComfyUI yourself.",
    [["page", "Setup and model files", "#/setup"], ["doc", "Setup", "docs/SETUP.md"]]],
  [/Changed inputs\. Retry (\S+)/, "Inputs changed after this job was made",
    "A picture, prompt or setting of $1 changed. Retry $1 with a note that says what changed.",
    [["retry", "retry $1…", "$1"]]],
  [/(?:Changed output|Changed trial latents|Changed context artifact|Missing trial output)\. Retry (\S+)/, "A result file changed or is missing",
    "The file of $1 doesn't match its record. Retry $1. The old record stays under retries.",
    [["retry", "retry $1…", "$1"]]],
  [/Another command is working on this film|Another controller is using this project/, "The project is locked",
    "Another command holds controller.lock. If nothing runs (see History), move controller.lock out of the project folder, then try again.",
    [["page", "History", "#/history"]]],
  [/(\S+) has no submission\.json/, "ComfyUI may already have this job",
    "Look at ComfyUI's queue and history first. Only if the job was rejected or lost: fix the cause and retry $1 with a note on what you checked.",
    [["retry", "retry $1…", "$1"]]],
  [/(\S+) failed before:.*(?:CUDA|memory)/i, "A CUDA or memory error",
    "Restart ComfyUI (with handoff commands, run their test), find the cause, then retry $1 with a note on what you fixed.",
    [["retry", "retry $1…", "$1"], ["page", "Handoff commands", "#/settings"]]],
  [/(\S+) failed before:/, "This job failed before",
    "Read the reason above. Fix it, then run next to resume, or retry $1 with a note.",
    [["retry", "retry $1…", "$1"]]],
  [/Render failed\./, "ComfyUI reported a failed render",
    "Read history.json in the job's runs/ folder (the path is above). After a CUDA or memory error restart ComfyUI.", []],
  [/Give the correction and reason with --note/, "--note is missing",
    "Write what you corrected and why, for example \"seed 3213: the hands merged at 00:03\".",
    [["again", "Open the form again"]]],
  [/No result for (\S+) yet/, "Nothing to retry yet",
    "Only a job that has a result can be retried. The message lists the jobs that have one.", [["tab", "Jobs", "jobs"]]],
  [/No matching review candidate|Review and accept or retry (\S+)/, "A job waits for its review",
    "Accept or retry the job that waits for review. accept --job must name exactly that job.", [["tab", "Jobs", "jobs"]]],
  [/Approved story, brief, mode, s1_format and reviewer family are fixed|trial_join is fixed/, "Something fixed at approval changed",
    "The story, brief, mode, frame size and reviewer family can't change after approval. Put the original back, log later corrections in corrections.md, or start a new project.",
    [["tab", "production.json", "json"]]],
  [/Change the target only with/, "The target changed in production.json",
    "Change how far the film goes only with stage --to.", [["form", "stage…", "tools/workbench.py", "stage"]]],
  [/Give the reason for the lower stage/, "A lower stage needs a reason",
    "Fill in --note.", [["again", "Open the form again"]]],
  [/Retry (\S+) first\. It belongs to an older version/, "Records from an older version",
    "Retry $1 first.", [["retry", "retry $1…", "$1"]]],
  [/Requires a failed joint decode|Investigate and retry joint decode once first/, "The decode fallback isn't due",
    "It is only for a joint decode that failed, was investigated and failed once more after a retry.", [["doc", "Stages", "docs/NEW_FILM.md"]]],
  [/Quick HD needs a reviewed and accepted stage 1 film/, "The stage 1 film isn't accepted",
    "Review the preview and accept it first.", [["tab", "Jobs", "jobs"]]],
  [/Use the supplied trial after accepting clip one/, "Not the moment for the voice sample",
    "trial_voice.py runs once: after accepting s1-0-0 and before s1-0-1 starts, on the unchanged trial.", [["tab", "Jobs", "jobs"]]],
  [/A voice sample or its receipt already exists/, "voice.wav exists already",
    "Listen to voice.wav. If the first line is clean, continue with next.", [["tab", "Pictures & sounds", "media"]]],
  [/Cannot match voice\.wav/, "voice.wav doesn't belong to the accepted first clip",
    "Start the trial again in a new folder.", [["page", "Projects", "#/"]]],
  [/Install Hugging Face CLI first/, "The Hugging Face CLI is missing",
    "Install it once with: python -m pip install -U huggingface_hub. Then download again.", [["page", "Setup", "#/setup"]]],
  [/Joint decode needs about ([\d.]+) GB free RAM/, "Not enough free memory",
    "The decode needs about $1 GB of free RAM. Close other programs and restart ComfyUI, then run next. If that isn't enough, shorten the scene.", []],
  [/No film project at|No Filmworkbench project in/, "No project in that folder",
    "Check the path. A project folder holds production.json (or film.json for the older recipes).", [["page", "Projects", "#/"]]],
  [/Use --init PROJECT and --family together/, "--init needs --family",
    "Choose the director family: claude, codex or local.", [["again", "Open the form again"]]],
  [/Unconfirmed submission|Changed pending graph/, "A job may be waiting in ComfyUI",
    "Look at ComfyUI's queue and history before you retry.", []],
  [/Experimental Fast requires|Fast requires SM120|Cannot verify SM120|Cannot verify Fast GPU/, "Fast doesn't match this graphics card",
    "Check the Fast route against the card in docs/FAST.md.", [["doc", "Fast", "docs/FAST.md"], ["page", "Setup", "#/setup"]]],
  [/Use 124\.\.345 frames|Plan at least one scene|Use 1 to 10 shots|Maximum three voice references|more than nine reference pictures|Invalid visible fast frame count|Missing project input|Quality trims the context|voice references require Quality/, "production.json needs a change",
    "The director corrects the shots in production.json. The screen shows them read only.",
    [["tab", "Shots", "shots"], ["tab", "Pictures & sounds", "media"], ["doc", "Technical workflow", "docs/NEW_FILM.md"]]],
  [/handoff command ended with/, "A handoff command failed",
    "Check the commands under Handoff and try them with the test button.", [["page", "Handoff commands", "#/settings"]]],
  [/the following arguments are required|error: argument|expected one argument/, "An option is missing or wrong",
    "The message names it. Open the form again and fill it in.", [["again", "Open the form again"]]],
  [/FileExistsError|File exists/, "That folder exists already",
    "A new project needs a new folder.", [["again", "Open the form again"]]],
];

function fixesFor(text, run) {
  const found = [];
  for (const [re, title, fix, gos] of FIXES) {
    const m = text.match(re);
    if (!m) continue;
    const sub = (s) => String(s).replace(/\$(\d)/g, (_, i) => m[+i] ?? "");
    found.push({ title, fix: sub(fix), gos: gos.map((g) => g.map(sub)), run });
    if (found.length >= 2) break;
  }
  return found;
}

function fixButton([kind, label, a, b], run) {
  const project = run && run.project;
  const go = {
    page: () => { location.hash = a; },
    tab: () => { if (project) location.hash = `#/project?path=${encodeURIComponent(project)}&tab=${a}`; },
    again: () => run && commandDialog(run.display, { script: run.script, command: run.command, preset: run.values, hide: run.values.project ? ["project"] : [], hints: projectHints(run) }),
    form: () => commandDialog(b, { script: a, command: b, preset: project ? { project, comfy_root: setupValue("comfy_root") } : {}, hide: project ? ["project"] : [], hints: projectHints(run) }),
    retry: () => project && commandDialog(`retry ${a}`, { script: "tools/workbench.py", command: "retry", preset: { project, job: a }, hide: ["project"] }),
    doc: () => showText(a, a),
  }[kind];
  if (kind === "tab" && !project) return null;
  return h("button", { class: "sm", onclick: go }, label);
}

// The box shown under a failed command.
function fixBox(run, lines) {
  const text = [run.failure || "", ...(lines || [])].join("\n");
  const found = fixesFor(text, run);
  if (!found.length) {
    if (run.status !== "failed") return null;
    return h("div", { class: "fix-box" }, h("b", {}, "The command failed"),
      h("div", {}, "Read its last lines above: the scripts say what went wrong. The full output is under log."),
      h("div", { class: "row" }, h("button", { class: "sm", onclick: () => showLog(run.id) }, "full log"), h("button", { class: "sm", onclick: () => fixButton(["again"], run).click() }, "Open the form again")));
  }
  return h("div", { class: "fix-box" }, found.map((f) => h("div", { class: "col", style: { gap: "4px" } },
    h("b", {}, `How to fix: ${f.title}`), h("div", {}, f.fix), h("div", { class: "row" }, f.gos.map((g) => fixButton(g, run))))));
}

// The --by hint of the run's project, for "Open the form again".
function projectHints(run) {
  const P = S.project && run && S.project.path === run.project ? S.project : null;
  return P && P.plan ? { by: byHint(P.plan) } : {};
}
