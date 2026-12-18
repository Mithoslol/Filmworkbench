# The screen: every command in a browser

`ui/` is a browser screen for the Filmworkbench commands. It runs the same scripts you would type, with the same arguments, and shows their output, the project and ComfyUI's progress as they happen. It adds no features of its own. It never edits `plan.md`, `production.json` or pictures: the agent still writes those.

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

Open http://127.0.0.1:8790. Options: `--port`, and `--comfy-url` if ComfyUI is not at http://127.0.0.1:8188. The screen runs commands on this computer, so keep it on 127.0.0.1. Reach it from another computer through an SSH tunnel, for example `ssh -L 8790:127.0.0.1:8790 you@this-computer`.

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

## While something runs

The dock at the bottom shows the command, its output, and ComfyUI's step and time per step. A live picture appears when ComfyUI sends one. The screen only listens: Filmworkbench queues its jobs without a client ID, so ComfyUI sends progress to every connected page. Whether a picture arrives depends on ComfyUI's `--preview-method` and on the node. Without one you still see the steps, and the finished clip appears in the job list.

During a model download each file shows its percentage, speed and time left. These are read from the file growing in the download folder. The SHA-256 check after each file shows no percentage.

Only one command that renders or changes a project runs at a time, as on the command line. `status` and `trial_report.py --detect` may run beside it. After each command on a project the screen runs `status`.

**Stop** works like Ctrl+C: the command removes its lock and ends. A clip that ComfyUI already has keeps rendering. Afterwards run `status`, then `next`: it fetches the same job instead of starting it again. A second click kills the command at once.

## Where it keeps things

`projects/.ui/` holds the history and the output of every command. Nothing else is written by the screen. Its tests: `ui/.venv/bin/python -m unittest discover -s ui`.
