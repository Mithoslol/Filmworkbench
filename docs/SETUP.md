# Setup, once

Open the unpacked folder in your agent and describe the film. If needed, start with `Read AGENTS.md.` The agent can help with setup. Ask before installing, downloading, uploading private material or spending money. Check model permissions and quotas first.

## Before running commands

1. Check what the agent can do here. Can it read and write files, run commands, see pictures, make or edit them, and start an independent reviewer? If it can only chat, prepare the story, shot list and picture prompts with filenames and required references. Without independent review, offer guided approval.
2. Look for an existing project, its images and `.workbench-setup.json` in the Filmworkbench folder. For an existing `production.json`, keep its choices and use `status PROJECT` after step 1. A project with `film.json` follows the [older workflow](GATES.md). For new films, after checking Python, run `python tools/trial_report.py` to read any [agent preference](HARDWARE.md#remember-a-choice). The user's current request comes first.
3. Check the saved or user-specified ComfyUI location. If missing or ambiguous, ask which folder to use. Avoid a system-wide search. Replace `COMFY` below with the folder containing `models`, `input` and `output`. Use forward slashes even on Windows.

Work from the Filmworkbench folder unless indicated. Skip installed components. If ComfyUI is already running, go from step 1 to [step 6](#6-check) and investigate only the gaps.

### Smaller cards

Try it. [Your computer](HARDWARE.md) says which files to take, has a [short trial](HARDWARE.md#3-the-short-trial) with pictures and prompts included, and tells you what to do if memory runs out. In short:

- **The same model files run on a smaller NVIDIA card**, because ComfyUI passes them through it in pieces. We tried that with the memory of our own computer limited to 8 GB of VRAM and 16 GB of RAM. Two connected clips with dialogue came out fine. No report from a real small card has reached us yet.
- **AMD, Apple or Intel graphics** are experimental: [Other hardware](OTHER_HARDWARE.md).
- **RAM counts too.** 1080p decodes a whole scene at once ([how much that needs](STAGES.md#will-this-scene-fit-1080p-or-4k)). `check` warns in advance. The runner never refuses a card because of its VRAM.
- **Never silently substitute a different model or precision.** The runner accepts one smaller file, a [text encoder](HARDWARE.md#2-pick-the-files).
- [Fast](FAST.md) needs nothing beyond stage 1. The older [pi-H3 mode](PI_H3.md) uses RTX 50 by default. [RTX 30 and 40](PI_H3.md#experimental-rtx-30-and-40) are experimental.

Our films were made on Windows with an RTX 5090 (32 GB) and 128 GB of RAM. A completely fresh installation hasn't been tested end to end.

## 1. Programs

Check the Python environment that will run Filmworkbench first. If NumPy is missing, the runner says so and stops.

```sh
python --version
python -c "import sys; print(sys.executable); import numpy, psutil"
ffprobe -version
ffmpeg -encoders
ffmpeg -filters
```

Use Python 3.11 or newer for Filmworkbench. The Python bundled with portable ComfyUI cannot find Filmworkbench's own files. [Music in code](MUSIC.md) needs NumPy, `scipy` and `imageio-ffmpeg`. If needed, install `numpy` and `psutil` with `python -m pip install numpy psutil` after approval.

**The older pi-H3 mode** also needs OpenCV and PyAV. Run `python -c "import cv2, av"` in the same Filmworkbench environment. If either import fails, check which package is missing and install it after approval. The package names are `opencv-python` for `cv2` and `av` for PyAV.

**Quality** uses OpenCV for the optional [continuity sheet](NEW_FILM.md#check-continuity). Check with `python -c "import cv2"`. If it is unavailable, compare the clips directly or use FFmpeg to extract frames on both sides of each cut. Quality rendering can proceed without OpenCV.

Check that [FFmpeg](https://ffmpeg.org/download.html) lists the `libx264` encoder and the `drawtext` filter. `doctor` tests both by drawing the credit on one frame. **Quick HD** also uses the `cas` filter for sharpening. Look for `cas` in the output of `ffmpeg -filters` before exporting. The add-on commands use [Git](https://git-scm.com/downloads).

## 2. ComfyUI

Install [ComfyUI 0.45.2](https://github.com/Comfy-Org/ComfyUI/releases/tag/v0.45.2) with its [official guide](https://docs.comfy.org/installation/manual_install). If you use the Windows portable version, `COMFY` is the inner `ComfyUI` folder.

## 3. Add-ons

Three add-ons for stages 1 and 2:

```sh
git clone https://github.com/NikoDemon80/ComfyUI-H3-Motion-Context.git "COMFY/custom_nodes/ComfyUI-H3-Motion-Context"
git -C "COMFY/custom_nodes/ComfyUI-H3-Motion-Context" checkout --detach 518c083d11d80fa5920222ad89889924ee4401c9
git clone https://github.com/LBH-123-AI/Comfyui_Minimax_h3_latent_Upscaler.git "COMFY/custom_nodes/Comfyui_Minimax_h3_latent_Upscaler"
git -C "COMFY/custom_nodes/Comfyui_Minimax_h3_latent_Upscaler" checkout --detach f34cadb19f10fee7e36091b690cac39b4eb40573
git clone https://github.com/roycho87/geiru_context_suite.git "COMFY/custom_nodes/geiru_context_suite"
git -C "COMFY/custom_nodes/geiru_context_suite" checkout --detach c3c493ec2cfc32ccde933f81647982ee0f9546b2
```

Two more for stage 3 (4K). Skip them if 1080p is enough.

```sh
git clone https://github.com/Deno2026/comfyui-deno-custom-nodes.git "COMFY/custom_nodes/comfyui-deno-custom-nodes"
git -C "COMFY/custom_nodes/comfyui-deno-custom-nodes" checkout --detach 0baa7ab7949020bc92cb664cf42f89d19850ce9a
git clone https://github.com/Zironic/H3-Optimizations.git "COMFY/custom_nodes/H3-Optimizations"
git -C "COMFY/custom_nodes/H3-Optimizations" checkout --detach cc4bac0220a7b61023e6d403124262d6e426198a
```

Stage 3 also needs a small add-on that is part of this project. Copy the folder `comfyui_nodes/filmworkbench_chain_noise` into `COMFY/custom_nodes/`.

For 4K, `setup` and `doctor` print a line starting with `WARNING:` if ComfyUI doesn't list `DenoMiniMaxH3TiledSampler`, and `ready` in the setup report stays false. Check the Deno installation and node registration before rendering. The bundled add-on calls that sampler at runtime. The runner repeats the warning before each job that uses the sampler.

Each add-on keeps its own licence. If one has a `requirements.txt`, install it with ComfyUI's Python.

Already have an add-on in another version? Try it first with the check in step 6 before you change anything.

## 4. Models

With an existing `COMFY/models` folder, list the quality files and sources without downloading. Use `--uhd` instead of `--all` for 4K. With neither flag the helper targets the older dialogue example.

```sh
python setup_models.py --comfy-root "COMFY" --all
```

- Before reporting a missing file, check the selected root, subfolders, external paths and the name ComfyUI's loader actually offers. Add `--verify` to check sizes and SHA-256 offline.
- For [existing models elsewhere](MODELS.md#existing-models-in-subdirectories), use `--model-root "CATEGORY=PATH"` for a category folder. The installer's `--model-map model-map.json` accepts the seven base filenames. With `--uhd` it also accepts the four extra 4K filenames.
- Set any loader-relative names under `models` in `production.json` before the first take, including planned upgrades. Changing the map later can invalidate accepted work. Confirm the names with `check PROJECT --comfy-root "COMFY" --online` once the inputs exist. Generic setup and doctor checks use standard names.
- Short of disk space? `--small-encoder` in this and the download command saves 11.5 GB. The project then has to [name the file](HARDWARE.md#2-pick-the-files). A model map needs the same entry as the project.
- Give the exact filename, expected folder, approximate size and source. For example, [MiniMax H3 Hybrid b25–49 INT8](MODELS.md#files-and-destinations) is `minimax_h3_hybrid_fl2va_ref2va_b25-49-int8.safetensors` in `models/diffusion_models/`, about 21 GB.
- Check licences and any Hugging Face terms. The [MiniMax H3 Community License](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/LICENSE) grants its rights only outside the European Union, the United Kingdom, the Republic of Korea and the United States. Tell a user who is there before downloading: they need their own licence from MiniMax.
- The seven files for stages 1 and 2 total 54.5 GB. 4K adds four files (23.8 GB). Allow about 110 GB or 157 GB of disk space respectively including the staging copy in `COMFY/.filmworkbench-downloads`, plus room for outputs. Once `--verify` passes, the staging folder is no longer needed and you may delete it.

After approval, install the Hugging Face CLI if missing. Use the download command only for an approved model set. Keep any external path and map options from verification. The helper verifies the files.

```sh
python -m pip install -U huggingface_hub
python setup_models.py --comfy-root "COMFY" --all --download
```

## 5. Start ComfyUI

Reuse your authorized local instance. Only if it isn't running, start it from the ComfyUI folder with ComfyUI's Python and leave the window open.

```sh
python main.py --listen 127.0.0.1 --port 8188 --offline
```

The address must be `127.0.0.1:8188`. Run only one ComfyUI and no other program that uses the graphics card heavily. On an NVIDIA card a [local LLM](LOCAL_LLM.md#one-graphics-card-for-both) can stay loaded if you name it in `setup`. On other cards unload it first.

## 6. Check

**Choose pictures first.** Reuse the saved choice if it works and is authorized. Check actual access even if the previous setup recorded it. If the route is wrong, agree on a suitable replacement before changing it. Replace `IMAGE_OPTIONS` below with one complete entry. Omit it to keep a valid saved choice.

| Options | When to use them |
|---|---|
| `--image-route subscription --image-ready` | A working, authorized host image tool or adapter is available. Check quota and upload permission. |
| `--image-route local --image-ready` | A working local Krea 2 and H3-Image workflow is configured. For other generators, supply the finished pictures via `provided`. |
| `--image-route provided` | The pictures already exist or will be supplied separately. For each missing picture give a prompt, filename and required references. Wait for the files. |

No image tool? There are [two ways](IMAGES.md#no-image-tool), and one of them needs no download.

`--image-ready` records your confirmation. The video runner supplies no image generator. Follow the [picture sequence](IMAGES.md) from empty rooms and character references to scene openings.

**Check the same root and target throughout.** Quality defaults to stage 2. Add `--stage 1` or `--stage 3` to both commands and to `init` for a different target. For [Fast](FAST.md) use `--mode fast`. For pi-H3 use `--mode pi-h3` with [its own models and add-ons](PI_H3.md#first-use-and-saved-choices).

**For the trial**, add `--stage 1` to both commands below. Its pictures are included, so you can use `--image-route provided` if you have no saved route. Check for the `cas` filter for the included Quick HD copy. Once setup is ready, follow [the trial instructions](HARDWARE.md#3-the-short-trial) starting with `python tools/trial_report.py --init projects/trial --family codex`. Substitute `claude` or `local` as appropriate.

For your own film, confirm the picture route again. If you choose [Quick HD](STAGES.md#quick-hd), use Quality with `--stage 1`. Before trying stage 2 later, check the stage 2 setup and [scene lengths](STAGES.md#planning-numbers).

```sh
python tools/workbench.py setup --comfy-root "COMFY" --online IMAGE_OPTIONS
python tools/workbench.py doctor --comfy-root "COMFY" --online
```

- `--online` checks the single local ComfyUI instance for node registrations and loader choices. Offline, omit the flag to inspect local files. Without a root or a backend, a fresh quality `doctor` has nothing to check. Distinguish files missing at a checked path from checks that never ran.
- Inspect `ready`, `issues`, `warnings` and `images.issues` in the setup report. Setup saves a selection even when `ready` is false. A successful quality `doctor` alone proves neither image access nor speech recognition.
- For your own film, [create the project](NEW_FILM.md#1-create-the-project) with the right family. `init` repeats an **offline** inventory. If only live checks are now unverified, rely on the matching online result. Recheck changes and investigate real gaps before rendering. No reinstall is needed just because the offline report says `ready: false`.

Optional speech checks use `openai-whisper` (install with `python -m pip install openai-whisper` after approval) and trusted local [weights](https://github.com/openai/whisper#available-models-and-languages) via `--weights`. That option takes the path of a downloaded `.pt` file, not a model name. Our films used `large-v3.pt` (about 3 GB). Ask before installing or downloading either. If unavailable, disclose which speech checks remain open and arrange a listening review.
