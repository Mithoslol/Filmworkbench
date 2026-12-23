# AMD, Mac, Intel and Linux: experimental

Filmworkbench was built and tested on Windows with an NVIDIA card. That is where we know it works. It isn't a reason to stop on another computer: the story, the rules and the checks don't depend on the graphics card, and other people already run the same video model, MiniMax H3, on Radeon cards, Macs and Intel Arc.

**We have none of these computers.** What follows comes from the code, from tests on our own card, and from people who described their setup. So this is a starting point for your own try, not a promise.

**For the agent:** don't answer "that needs an NVIDIA card". Find the computer in the table, say that this is experimental and what is known, and offer to try. Adapting the code for this one user is welcome. [What to change](#if-you-adapt-it) names the places. Ask before installing or downloading, as always.

## Which computer

| Computer | Chance | How |
|---|---|---|
| Linux with an NVIDIA card | Good | As on Windows. Follow [Setup](SETUP.md). |
| Radeon RX 7000 or RX 9000, Radeon PRO of the same generations | Promising, with the same model files | ComfyUI with PyTorch for ROCm, then the [short trial](HARDWARE.md#3-the-short-trial). [More](#amd) |
| Ryzen AI Max (Strix Halo) | Possible, slow | The same way |
| Radeon RX 6000 | Needs work | Others use a [changed ComfyUI](https://github.com/rm-netsu/comfyui-rx6700xt-minimax-h3) with other model files. |
| Mac with Apple silicon, 24 GB of memory or more | Needs work | [Two ways](#mac) |
| Intel Arc | Needs work | [One setup that runs](#intel-arc), on Linux |
| Ordinary graphics inside a processor (Radeon 780M, Intel Iris Xe), Intel Mac | We know of nobody who did it | Plan the film here. Make the clips in the [browser](NEW_TO_AI_VIDEO.md#three-ways) or on another computer. |

The story, the shot list, the pictures you bring, the five checks and putting the film together run on all of them.

## What the runner does there

Before each render the runner asks `nvidia-smi` whether another program computes on the card. Without an answer it looks at the device that ComfyUI names. If that is an AMD, Intel or Apple device, it prints a warning and goes on. If ComfyUI names an NVIDIA card, or nothing clear, it stops as before. On an NVIDIA card the render itself hasn't changed.

- **You watch the card yourself.** The runner can't see other programs there. Close games, a local LLM and other AI programs before a render.
- **Missing kernels don't stop it.** Our recipe uses two fast kinds of attention, "comfy kitchen attention" and Block Sparse Attention. Where the kernels for them don't exist, ComfyUI itself uses the ordinary attention of PyTorch. That is slower.
- **One render may take an hour.** Then the command stops waiting, but ComfyUI goes on. Use `next` again: it waits for the same clip.
- **Only for NVIDIA:** the older [pi-H3 mode](PI_H3.md) (RTX 50 series by default, RTX 30 and 40 experimentally) and keeping a [local LLM](LOCAL_LLM.md#one-graphics-card-for-both) loaded during a render. Stage 3 wasn't looked at.

## AMD

These people described their setup. None of them used Filmworkbench.

| Card | What they report |
|---|---|
| Radeon AI PRO R9700, 32 GB, and RX 9060 XT, 16 GB, Windows 11 | [The standard INT8 text encoder](https://github.com/mitsuharu/ComfyUI-ROCm). 5 seconds at 1344×768 in 20 steps: about 5 minutes, and about 15 on the RX 9060 XT |
| Radeon AI PRO R9700, Linux | [Our INT8 format for video model and text encoder](https://github.com/Kaihui-AMD/ComfyUI-MiniMaxH3-MultiGPU). 5 seconds at 864×480 in 20 steps: 262 seconds |
| RX 9070 XT, 16 GB, with 32 GB of RAM, Linux | [The full-size files](https://github.com/0c33/minimax-h3-rdna4), 5 seconds at 1344×768: 29.5 minutes, 13 with their add-ons |
| Radeon Pro W7900D, 48 GB, Linux | [Reference pictures](https://github.com/GCStream/minimax-h3-rocm) work, with GGUF files |

Our stage 1 takes 8 steps instead of 20.

1. Install PyTorch for ROCm and ComfyUI from the instructions for your card and system. The Windows setup above uses Python 3.12. `python -c "import torch; print(torch.version.hip, torch.cuda.is_available())"` must print a version and `True`. PyTorch calls the card `cuda` even so.
2. Take the [standard files](MODELS.md#files-and-destinations) with the INT8 text encoder. The smaller NVFP4 one is a format for NVIDIA cards.
3. If ComfyUI crashes or reports `cuMemMap` while loading, start it with `--disable-dynamic-vram`. With ROCm 10 the Windows setup above needs that. Without dynamic VRAM a 16 GB card has less room, so begin with the short trial.
4. Make the [short trial](HARDWARE.md#3-the-short-trial).

## Mac

On a Mac our INT8 files (video model, text encoder and video VAE) are the wrong format: ComfyUI has no INT8 calculation for Apple's graphics and unpacks them layer by layer. The runner would let you try it, but it isn't the way others chose. Two projects run H3 on Apple silicon today:

| Way | What it can do | What it means for Filmworkbench |
|---|---|---|
| [MacMax](https://github.com/Bambushu/minimax-h3-mac): ComfyUI with smaller GGUF files, 37 GB | M5 Pro, 48 GB: 5 seconds at 480×864 in 13 minutes. 24 GB is the size they suggest at least. Clips can be continued, reference pictures work. | Nearer to our recipe. The nodes that load the models and the list of allowed files have to change. It uses `UnetLoaderGGUF` and `CLIPLoaderGGUF` from [ComfyUI-GGUF](https://github.com/city96/ComfyUI-GGUF), and the same Motion Context add-on as we do. |
| [MacH3 Metal](https://github.com/Bambushu/ComfyUI-MacH3-Metal): ComfyUI nodes around the program [h3.c](https://github.com/antirez/h3.c), 144 GB of files | M5 Pro, 48 GB: 5 seconds at 544×960 in about 6½ minutes. It continues a clip with the same reference pictures, and they measured the joins. | Faster, but a program of its own. It replaces our stage 1 graph, and our stages 2 and 3 can't follow. |

For a first clip use one of them as it is. For a film, let the agent plan it here and make the clips there, or adapt the runner.

## Intel Arc

[This setup](https://github.com/dtyssen/minimax-h3-intel-arc-b580-cookbook) runs H3 on an Arc B580 with 12 GB, on Ubuntu with Intel's ComfyUI package: 5 seconds at 864×480 in about 2 minutes, with a GGUF video model and another speed LoRA. Filmworkbench would need the same changes as for MacMax.

## If you adapt it

Work in a copy or a fork. The licence of the code allows it.

| Place | What is tied to NVIDIA or our files | What to do |
|---|---|---|
| `tools/wb_backend.py`, `render` | The question to `nvidia-smi`, then one job to ComfyUI, then `render.mp4` | Open for AMD, Intel and Apple. If you use a program other than ComfyUI, replace this function. It returns the finished MP4 clip. Stage 1 also needs the file in the next row. |
| `tools/wb_jobs.py`, last lines of the job function | After each clip of stages 1 and 2 the runner expects the saved latent (picture and sound) as `clip_00001.safetensors`, `clip_00002.safetensors` and so on, in the folder named there below ComfyUI's `output` | ComfyUI's node `MiniMaxH3MotionContextSaveLatent` writes it. Another program must write the same file, or you change this place and join clips from pictures. Without it even a single clip fails. |
| `tools/wb_graph.py`, `other_card` | Tells the cards apart from ComfyUI's `/system_stats` | Add your device if it is missing. |
| `tools/rezepte/production.json` | The graphs: `s11` for the first clip of a scene, `s12` for a clip that continues one, `s21` and `s22` for stage 2. `UNETLoader`, `CLIPLoader` and `VAELoader` load the models, `ModelAttentionBackend` and `BlockSparseAttention` speed them up. | Other formats such as GGUF need other loader nodes. Check that the speed LoRA (`LoraLoaderModelOnly`) still works with them. The two attention nodes may stay. |
| `tools/rezepte/weights.json` | Name, size and hash of every allowed model file | Enter the files you really use. Don't remove the check. `models` in `production.json` of a project can't do this: it only accepts the smaller text encoder. |
| `MinimaxH3LatentUpscaler3D` in the stage 2 graph | `device: cuda` | Right for ROCm too. Without such a card this node works on the processor. |
| Chains | The last 56 frames go to the next clip as saved data, not as a picture | Keep one video model, one pair of VAE files and one frame size within a scene. If your way can't continue a clip, plan one clip per scene and cut. |

Then run the tests, which need no graphics card, and the short trial:

```sh
python -m unittest discover
python -m unittest discover -s tools
```

Watch both people at the join, 5.17 seconds into the [eight-second trial](HARDWARE.md#3-the-short-trial). The cut to the boatbuilder follows shortly afterwards. Check for an unintended jump before that cut and listen for his whole reply.

## What we tested

These v0.3.6 tests used the earlier trial on 16 December 2026. On Windows with an RTX 5090, the runner made two connected clips with dialogue and five reference pictures.

| Pretended computer | Clips | Result |
|---|---|---|
| Ours, for comparison | 864×480, 243 frames | 71 and 68 seconds |
| A Radeon: ComfyUI reports that name, the runner finds no `nvidia-smi` | The same | 70 and 68 seconds. The runner warns and renders. |
| A card without our fast kernels: no INT8 calculation, no comfy kitchen attention, no sparse attention | The same | 138 and 176 seconds. Same files, same room and people, the join is as smooth. |
| The same card, up to 1080p | 158 frames | 225 and 348 seconds per clip in stage 2, and a finished film |

So on our card stage 1 took about 2 and 2½ times as long without these kernels, but the files and the chain work. The memory wasn't limited in these runs.

The runner was also started under Ubuntu 24.04 (in WSL, the Linux inside Windows) with Ubuntu's own FFmpeg. The v0.3.6 tests passed there, and the runner made and joined both clips of that trial. ComfyUI itself ran on the Windows side.

Not tested: any real AMD, Intel or Apple device, their drivers and kernels, ComfyUI itself on Linux or macOS, and stage 3.

If you try it, please send a [hardware report](https://github.com/Mithoslol/Filmworkbench/issues/new?template=hardware-report.md), also if it fails. A working change for your card is welcome as a pull request.
