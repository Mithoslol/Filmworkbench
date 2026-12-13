# Setup, once

Open the unpacked folder in your agent and describe the film. If needed, start with `Read AGENTS.md.` The agent can help with setup. Ask before installing, downloading, uploading private material or spending money. Check model permissions and quotas first.

## Before running commands

1. Check what the agent can do here. Can it read and write files, run commands, see pictures, make or edit them, and start an independent reviewer? If it can only chat, prepare the story, shot list and picture prompts with filenames and required references. Without independent review, offer guided approval.
2. Look for an existing project, its images and `.workbench-setup.json` in the Filmworkbench folder. For an existing `production.json`, keep its choices and use `status PROJECT` after step 1. A project with `film.json` follows the [older workflow](GATES.md).
3. Check the saved or user-specified ComfyUI location. If missing or ambiguous, ask which folder to use. Avoid a system-wide search. Replace `COMFY` below with the folder containing `models`, `input` and `output`. Use forward slashes even on Windows.

Work from the Filmworkbench folder unless indicated. Skip installed components. If ComfyUI is already running, go from step 1 to [step 6](#6-check) and investigate only the gaps.

### Smaller cards

Can you use 8, 12 or 16 GB of VRAM? Nobody has run the complete workflow on such a card yet. A single clip on a smaller card tells us little about continuing a scene with references, sound and saved latents through 1080p.

| | |
|---|---|
| **Tested** | One computer: RTX 5090 (32 GB), 128 GB RAM, Windows. |
| **Follows from the code** | Every card has to load the same files: six for stage 1 (53.9 GB), seven with stage 2 (54.5 GB). The two largest are the text encoder (27.1 GB) and the video model (21.0 GB). The runner expects exactly these files and reports a file of another size as the wrong model version. |
| | The runner never checks VRAM. It checks free RAM before the 1080p decode of a scene and before each 4K piece, and `check` warns about both in advance. [How much a scene needs](STAGES.md#will-this-scene-fit-1080p-or-4k) |
| | pi-H3 [fast mode](FAST.md) needs an RTX 50-series card. |
| **Reported by others, single clips** | Not Filmworkbench, and text to video only. [RTX 3060 (12 GB) with 64 GB RAM](https://github.com/Ajay9o9/minimax-h3-30series): 864×480 with sound, the same text encoder, about 46 GB of RAM in use. [RTX 3060 Ti (8 GB) with 48 GB RAM](https://github.com/UMEBOSHIISAN/minimax-h3-comfyui-runbook): 768×512, with a smaller text encoder than the quality path expects. Both used their own workflows, another video model file than Filmworkbench and special loading for weights that don't fit on the card (a MultiGPU allocation, `--lowvram`). |
| **Unknown** | Whether stage 1 with reference pictures, continued clips and sound runs on 8 to 16 GB, how long it takes, whether stage 2 works there at all, and what happens with 32 GB of RAM. |

On a smaller card, start with stage 1 and [one clip](NEW_FILM.md#one-clip) before you plan a film. Check the exact model, loaders, hardware and target stage. Never silently substitute a different model or precision. If you try it, a [hardware report](https://github.com/Mithoslol/Filmworkbench/issues/new?template=hardware-report.md) helps the next person.

Tested on Windows with an RTX 5090 (32 GB) and 128 GB RAM. A completely fresh installation hasn't been tested end to end.

## 1. Programs

Check the Python environment that will run Filmworkbench first. If NumPy is missing, the runner says so and stops.

```sh
python --version
python -c "import sys; print(sys.executable); import numpy, psutil"
ffprobe -version
ffmpeg -encoders
ffmpeg -filters
```

Use Python 3.11 or newer. For missing modules, install with `python -m pip install numpy psutil` after approval. Check that [FFmpeg](https://ffmpeg.org/download.html) lists `libx264` and `drawtext`. `doctor` tests both by drawing the credit on one test frame. The add-on commands use [Git](https://git-scm.com/downloads).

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

The address must be `127.0.0.1:8188`. Run only one ComfyUI and no other program that uses the graphics card heavily.

## 6. Check

**Choose pictures first.** Reuse the saved choice if it works and is authorized. Check actual access even if the previous setup recorded it. If the route is wrong, agree on a suitable replacement before changing it. Replace `IMAGE_OPTIONS` below with one complete entry. Omit it to keep a valid saved choice.

| Options | When to use them |
|---|---|
| `--image-route subscription --image-ready` | A working, authorized host image tool or adapter is available. Check quota and upload permission. |
| `--image-route local --image-ready` | A working local Krea 2 and H3-Image workflow is configured. For other generators, supply the finished pictures via `provided`. |
| `--image-route provided` | The pictures already exist or will be supplied separately. For each missing picture give a prompt, filename and required references. Wait for the files. |

`--image-ready` records your confirmation. The video runner supplies no image generator. Follow the [picture sequence](IMAGES.md) from empty rooms and character references to scene openings.

**Check the same root and target throughout.** Quality defaults to stage 2. Add `--stage 1` or `--stage 3` to both commands and to `init` for a different target. For pi-H3 use [Fast setup](FAST.md#first-use-and-saved-choices) with `--mode fast` and its own models and add-ons.

```sh
python tools/workbench.py setup --comfy-root "COMFY" --online IMAGE_OPTIONS
python tools/workbench.py doctor --comfy-root "COMFY" --online
```

- `--online` checks the single local ComfyUI instance for node registrations and loader choices. Offline, omit the flag to inspect local files. Without a root or a backend, a fresh quality `doctor` has nothing to check. Distinguish files missing at a checked path from checks that never ran.
- Inspect `ready`, `issues`, `warnings` and `images.issues` in the setup report. Setup saves a selection even when `ready` is false. A successful quality `doctor` alone proves neither image access nor speech recognition.
- [Create the project](NEW_FILM.md#1-create-the-project) with the right family. `init` repeats an **offline** inventory. If only live checks are now unverified, rely on the matching online result. Recheck changes and investigate real gaps before rendering. No reinstall is needed just because the offline report says `ready: false`.

Optional speech checks use `openai-whisper` (install with `python -m pip install openai-whisper` after approval) and trusted local [weights](https://github.com/openai/whisper#available-models-and-languages) via `--weights`. That option takes the path of a downloaded `.pt` file, not a model name. Our films used `large-v3.pt` (about 3 GB). Ask before installing or downloading either. If unavailable, disclose which speech checks remain open and arrange a listening review.
