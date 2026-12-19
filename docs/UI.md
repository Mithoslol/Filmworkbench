# The screen: every command in a browser

`ui/` is a browser screen for the Filmworkbench commands. It runs the same scripts you would type, with the same arguments, and shows their output, the project and ComfyUI's progress as they happen. The forms add nothing to the commands and never edit `plan.md` or `production.json`: the agent still writes those. Beyond the commands the screen has [handoff commands](#handoff-commands), a [chat](#chat) with an agent and a [picture script](#pictures).

## Start it

Once, in the Filmworkbench folder:

```sh
python -m venv --system-site-packages ui/.venv
ui/.venv/bin/pip install -r ui/requirements.txt
```

`--system-site-packages` lets the commands keep using the numpy, psutil and other modules you already installed for Filmworkbench. On Windows use `ui\.venv\Scripts\python` instead of `ui/.venv/bin/python`.

Then:

```sh
ui/.venv/bin/python ui/server.py
```

Open http://127.0.0.1:8790. Options: `--port`, and `--comfy-url` if ComfyUI is not at http://127.0.0.1:8188. The screen runs commands on this computer, so keep it on 127.0.0.1. The chat was tested on Linux only. Reach it from another computer through an SSH tunnel, for example `ssh -L 8790:127.0.0.1:8790 you@this-computer`.

## What is where

| Page | Commands |
|---|---|
| Projects | `init` and `trial_report.py --init`, then one page per project |
| Project | `approve`, `check`, `next`, `run`, `stage`, `quick-hd`, `decode-fallback`, `status`, and `accept` and `retry` for each job. For the trial also `trial_voice.py` and `trial_report.py PROJECT`. Read only: jobs with their clips, the films, `plan.md`, `corrections.md`, the shots of `production.json`, pictures and sounds, retries and stage changes. |
| Computer & setup | `trial_report.py --detect`, `doctor`, `doctor.py`, `setup`, `trial_report.py --remember`, `setup_models.py` (list, download, verify) and `check --online` |
| Tools | `wb_speech.py` and `wb_pauses.py list` and `trim` |
| Recipes (older) | `film.py`, `render_example.py` and `doctor.py` for projects with a `film.json` |
| All commands | A form for every script and subcommand, read from the scripts' own options |
| History | Every command run from the screen, with its output |

Each form shows the exact command before it runs, and it can be copied. `retry`, `stage`, `decode-fallback` and a model download ask first.

**Delete…** on a project's card or page removes its folder with everything in it, also for a project opened from elsewhere. It asks for the password and for the project's name, and there is no undo. It is refused while a command runs or the chat works, or while the project has a `controller.lock`. Files in ComfyUI's `input/` and `output/` folders stay.

## While something runs

The dock at the bottom shows the command, its output, and ComfyUI's step and time per step. A live picture appears when ComfyUI sends one. The screen only listens: Filmworkbench queues its jobs without a client ID, so ComfyUI sends progress to every connected page. Whether a picture arrives depends on ComfyUI's `--preview-method` and on the node. Without one you still see the steps, and the finished clip appears in the job list.

During a model download each file shows its percentage, speed and time left. These are read from the file growing in the download folder. The SHA-256 check after each file shows no percentage.

Only one command that renders or changes a project runs at a time, as on the command line. `status` and `trial_report.py --detect` may run beside it. After each command on a project the screen runs `status`.

**Stop** works like Ctrl+C: the command removes its lock and ends. A clip that ComfyUI already has keeps rendering. Afterwards run `status`, then `next`: it fetches the same job instead of starting it again. A second click kills the command at once.

## Chat

**✦ Chat** opens a small window with an agent that works in the Filmworkbench folder: plan a film, ask and answer questions, change files, find and fix faults, make pictures, restart jobs.

- **claude** is the `claude` program on this computer, with your account.
- **local** is the same program answered by a local model behind an Anthropic-compatible server, for example [llm-manager](https://github.com/chaoszero6/llm-manager).
- **codex** is the `codex` program. Run `codex login` once before.

In *ask before changes*, claude and local show **Allow** or **Deny** before they edit or run something, and their questions appear as buttons. *Plan only* lets them plan first. codex can't ask here, so it reads only until you choose *allow changes* for a message. **Stop** ends the work, **new** starts a new conversation, **↻** restarts the screen after changes to its code.

**Autonomous** is the third choice beside them. The screen allows the agent's actions itself, answers its questions with "decide yourself", and tells it to go on until it writes `DONE` or `NEEDS YOU`. You can close the browser; it goes on.

- **Pause** lets what is running finish and holds the next change or command. **Resume** goes on, or write what to do instead. **Stop** ends at once. codex can't be held in the middle of a turn: Pause keeps it from starting the next one.
- It still shows **Allow** or **Deny** for a sign-off in your name (`--by user`), installing, downloading, pushing or sending files elsewhere, stopping programs, and changes outside the Filmworkbench folder. This reads the command's words. It is not a sandbox: the agent has the rights of the screen. codex has no such question, only its own sandbox.
- It stops after two answers without any action, or after `auto_turns` continuations (40, in `chat.json`).

The agents run commands with `python ui/screen_run.py`, so you see their progress and the handoff commands run around them. When the local model asks for a picture or a clip, the handoff can wait until its answer has finished, give the card to ComfyUI, and take it back. The model then loads again and reviews the result.

**Password.** The chat and the handoff commands can run anything, so they ask for a password. The screen makes one on first start and keeps it in `~/.config/filmworkbench-screen/password`. The page is plain HTTP: don't open it over a network you don't trust. The other forms need no password, so keep `--host 127.0.0.1` unless everyone on your network may run Filmworkbench commands.

Optional `chat.json` beside the password:

| Name | Meaning | Default |
|---|---|---|
| `local_url` | the local model server | `http://127.0.0.1:8600` (llm-manager) |
| `local_model` | the model's name on that server | `current`, a name llm-manager knows; other servers need their own |
| `local_key_file` | a file with the server's key; `""` if it needs none | `/etc/llm-manager/api-key` |
| `claude_model`, `claude_bin`, `codex_bin` | | the programs' own |

The server has to speak the Anthropic Messages API. llm-manager is what the screen was tested with.

## Pictures

**Make a picture** on a project's Pictures tab, under All commands, or in the chat runs `ui/make_image.py` with Qwen Image 2.1 in your ComfyUI: from text, or with reference pictures to keep a person or a room. Each take is a new file with its prompt and seed beside it. Your ComfyUI must be new enough to have the Qwen Image 2.1 nodes, and needs these files:

- `qwen_image_2.1_int8_convrot.safetensors`, or another installed Qwen Image 2.1 model
- `qwen3vl_8b_int8_convrot.safetensors`
- `qwen_image_2.1_vae_bf16.safetensors`
- for `--turbo`, a Qwen Image 2.1 turbo LoRA

To fix your choice, write `picture.json` beside the password, for example `{"model": "...", "turbo_lora": "..."}` (also `text_encoder`, `vae`). Check the model's [licence](IMAGES.md#no-image-tool).

## A local model with llm-manager

[llm-manager](https://github.com/chaoszero6/llm-manager) runs local models on demand and decides whether an LLM or ComfyUI has the graphics card. With it, one card is enough for both the director and the renderer. For the best use:

1. **Model.** Set `local_model` in `chat.json` to a model that reads pictures and can call tools, so it can review what it renders. `smart-llm`, llm-manager's router, works too: requests with tools end at a local model unless a cloud provider that takes tools is switched on. Switch cloud providers off if nothing may leave the computer.
2. **The whole card.** Give that model a profile that takes turns with ComfyUI (*Share the card* off). Use the same profile for your other apps, or the card swaps between models.
3. **Handoff commands.** Enter the three commands below, and the `free` command after.
4. **Lock file.** Set one under Handoff commands, for example `projects/.ui/gpu.lock`, and add its full path to `media_hold_files` in llm-manager's `settings.json`. Then restart llm-manager. No model loads between the clips of a `run`.

A turn then goes like this: the model asks for a picture or a clip, the screen waits for the answer to end, hands the card to ComfyUI, renders, frees the card, and the model loads again to look at the result. Loading takes some seconds each time.

## Handoff commands

A local LLM and ComfyUI often can't share the graphics card. Under **Handoff commands** you can give your own shell commands. The screen runs them before, and if you like after, every command that uses ComfyUI: `next`, `run`, `film.py next`, `retry` and `recover`, `render_example.py`, and the `--online` checks. Choose whether they run for every such command, or only for films whose family is `local`.

- They run from the Filmworkbench folder, in order. If one ends with an error, the film command doesn't run. A failure after the command doesn't change its result.
- Their output appears in the command's log, marked `[handoff]`, and Stop also stops them.
- Optionally the screen holds an `flock` on a lock file from the first handoff command to the end. A GPU manager that watches this file can keep LLMs off the card while `run` renders several jobs in a row.
- **Save and test** runs the commands without a film command.

For example, with [llm-manager](https://github.com/chaoszero6/llm-manager) on port 8600: it stops the LLMs on the card, starts ComfyUI and waits until it answers.

```sh
timeout 600 sh -c 'while curl -sf -m 10 http://127.0.0.1:8600/api/status | grep -q "\"active_requests\": *[1-9]"; do sleep 2; done'
curl -sf -m 300 -X POST http://127.0.0.1:8600/api/gpu/yield
curl -sf -m 1200 -X POST 'http://127.0.0.1:8600/api/comfyui/start?force=true&wait=true'
```

The first line waits until no model is answering. After the command, `curl -sf -m 300 -X POST http://127.0.0.1:8600/api/comfyui/free` gives the model room again. Pictures get the handoff whenever it isn't set to never, and so does everything the local chat agent runs.

The settings are kept in `projects/.ui/settings.json`, on this computer only.

## When something fails

Under a failed command the screen says what the message means, where to change it and which form to open again. The scripts' own message stays above it, and it decides. Errors in `production.json` (frame counts, pictures, voices) are corrected by the director. The screen shows that file read only.

Each form field says what belongs in it. For `--by` it says what this film accepts: `user` in a guided film, `FAMILY/reviewer-id` in an autonomous one.

## Where it keeps things

`projects/.ui/` holds the history and the output of every command. `~/.config/filmworkbench-screen/` holds the password, the chats and the two settings files above. Pictures go where you name them. Its tests: `ui/.venv/bin/python -m unittest discover -s ui`.
