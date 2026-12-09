# Setup, once

You can do this yourself or ask your agent: "Read docs/SETUP.md and set this up with me. Ask before each download." Nothing here installs itself.

Commands are for a terminal in the Filmworkbench folder. Replace `COMFY` with the path of your ComfyUI folder, the one that contains `models`, `input` and `output`. Use `/` in paths, also on Windows.

Tested on Windows with an RTX 5090 (32 GB) and 128 GB RAM. The maintainer's installation grew over time; a completely fresh one hasn't been tested from start to finish.

## 1. Programs

- Python 3.11 or newer, then: `python -m pip install numpy psutil`
- [FFmpeg](https://ffmpeg.org/download.html). Both `ffmpeg` and `ffprobe` must work in the terminal.
- [Git](https://git-scm.com/downloads)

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

Each add-on keeps its own licence. If one has a `requirements.txt`, install it with ComfyUI's Python.

Already have an add-on in another version? Try it first with the check in step 6 before you change anything.

## 4. Models

Read the [model page](MODELS.md) and the licences. You may need to accept terms on Hugging Face first. Then:

```sh
python -m pip install -U huggingface_hub
python setup_models.py --comfy-root "COMFY" --all
python setup_models.py --comfy-root "COMFY" --all --download
```

The first `setup_models` call only shows the list. The second downloads seven files (54.5 GB) and checks them. For 4K use `--uhd` instead of `--all`; it adds four files (23.8 GB). The downloads stay in `COMFY/.filmworkbench-downloads` until you delete them, so plan for about twice the space.

## 5. Start ComfyUI

Run this in the ComfyUI folder, with ComfyUI's Python, and leave the window open:

```sh
python main.py --listen 127.0.0.1 --port 8188 --offline
```

The address must be `127.0.0.1:8188`. Run only one ComfyUI and no other program that uses the graphics card heavily.

## 6. Check

```sh
python tools/workbench.py setup --comfy-root "COMFY" --online --image-route provided
python tools/workbench.py doctor --comfy-root "COMFY" --online
```

Add `--stage 3` to both for 4K. `doctor` ends without an error when everything is there. Otherwise it names the missing file or add-on and where to get it.

`--image-route` says where your start pictures come from:

| Value | Meaning |
|---|---|
| `subscription` | Your agent has its own image tool, for example in Codex. Add `--image-ready`. |
| `local` | You have your own local image workflow (Krea 2, H3-Image). Add `--image-ready`. |
| `provided` | You make the pictures elsewhere, such as in ChatGPT, and put them in the project folder. The agent writes the image prompts for you. |

Optional: `python -m pip install openai-whisper` gives the reviewer a transcript of the speech. It needs a speech model too, for example [large-v3](https://github.com/openai/whisper#available-models-and-languages); pass its file with `--weights`.

For the older pi-H3 fast mode you need other models and add-ons. Our download helper doesn't cover them: see [Fast mode](FAST.md#first-use-and-saved-choices).

Next: [paste a starter prompt](STARTER_PROMPTS.md).
