# Your computer: which files, what to expect

We made our films on an RTX 5090 (32 GB) with 128 GB of RAM. That is our test computer, not the minimum. ComfyUI passes the model files through the graphics card in pieces, so neither VRAM nor RAM has to hold them all. A smaller computer mostly needs more time.

**For the agent:** look at the computer (step 1), find its row (step 2), name the missing files with size, link and licence, ask before downloading, then make the short trial (step 3). Let the trial decide, not the data sheet. Where a row says "not tried", say so and offer the trial anyway.

## 1. Look at the computer

Find out the graphics card with its memory, total and free RAM, free space on the drive that holds `COMFY`, and whether that drive is an SSD.

```sh
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
```

If the computer doesn't know this command, look for the card in the system's own overview and go on with [Other hardware](OTHER_HARDWARE.md). Linux with an NVIDIA card uses the table below like Windows.

Ask which country the user is in, too. The [licence of MiniMax H3](#6-licences) depends on it.

## 2. Pick the files

| Graphics card | Start with | What we know |
|---|---|---|
| NVIDIA, 24 GB and more | The standard files, stages 1 to 3 | 32 GB is what we use. A 24 GB card, simulated with 32 GB of RAM: two connected clips of 243 frames went through stage 2, almost as fast. Stage 3 was not tried there. It needs about [60 GB of free RAM](STAGES.md#if-something-goes-wrong). |
| NVIDIA, 16 GB | The same files. For stage 2 [plan shorter clips](#1080p-on-a-smaller-card). | Simulated with 32 GB of RAM: two connected clips of 158 frames went through stage 2. With 243 frames the second one got stuck. |
| NVIDIA, 12 GB | The same files, stage 1. Then [enlarge the film](#1080p-on-a-smaller-card). | Simulated with 32 GB of RAM: two connected clips of the longest size, 345 frames, ran in stage 1. Stage 2 worked with 124 frames, not with 243. |
| NVIDIA, 8 GB | The same files, stage 1 with `--s1-format 864x480`. Then [enlarge the film](#1080p-on-a-smaller-card). | Simulated with 16 and with 32 GB of RAM: two connected clips with dialogue and five reference pictures ran. |
| NVIDIA, 4 or 6 GB | The same trial. If it fails, [other programs](#7-what-we-measured) can still make single clips. | Not tried |
| AMD, Apple or Intel | [Other hardware](OTHER_HARDWARE.md). Radeon RX 7000 and 9000: the same files and the same trial. Macs and Intel Arc: first adapt it, or make the clips with another program. | Experimental. Other people run H3 there. We have no such computer. |

So there is no special model for small cards. The [seven standard files](MODELS.md#files-and-destinations) are 54.5 GB for stages 1 and 2. Only one of them has a smaller version that the runner accepts, the text encoder: NVFP4 with 15.7 GB instead of INT8 with 27.1 GB. Take it if disk space or the download is the problem. In our 8 GB test it was neither faster nor easier on memory, and we have only used it in short tests on an RTX 50 card.

For the small one, add `--small-encoder` to the [download commands](SETUP.md#4-models) and enter it in `production.json` before the first clip:

```json
"models": {"qwen3vl_32b_minimax_h3_int8_convrot.safetensors": "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors"}
```

With only the small one installed, `setup` and `doctor` go on reporting the standard file as missing. That doesn't have to stop you: `check` on the project decides.

Also useful on a small computer:

- **An SSD** for the models. With little RAM they are read from the drive again and again.
- **About 30 GB free on the system drive**, with the Windows page file left on automatic.

Some guides say H3 needs 64 GB of RAM. That belongs to older ways of loading the model.

### Times to expect

For stage 1 at 864×480. One clip is about ten seconds long. Our three-minute film needed 32 tries for its 22 clips.

| Graphics card | One clip | 32 tries | Where the number comes from |
|---|---|---|---|
| RTX 5090, 32 GB | 1 minute | ½ hour | Measured by us |
| RTX 4090, 24 GB | 1½ minutes | ¾ hour | Our time × 1.3 |
| RTX 3090 Ti, 24 GB | 3 minutes | 1¾ hours | Our time × 2.9 |
| RTX 3060, 12 GB | 7 minutes | 3¾ hours | [Measured by someone else](https://github.com/Ajay9o9/minimax-h3-30series) |
| RTX 3060 Ti, 8 GB | 10 minutes | 5 hours | Our time × 9 |
| RTX 5060 Laptop, 8 GB, with 16 GB RAM | 14 minutes | 7½ hours | [Measured by someone else](https://github.com/FlowForgeLabAi/-h3-8gb-traps) |

The factors come from [a comparison of cards](https://huggingface.co/IHaBiS/MiniMax-H3-FITQ) that used a video model in our format. The two people who measured used their own workflows. So take these as a rough guide. Your own short trial gives you the real number.

Planning, pictures and checks come on top, more than an hour in our film. The larger size 960×544 takes about a third longer. 1080p took us [two to three minutes per clip](#1080p-on-a-smaller-card). Multiply that the same way.

## 3. The short trial

Two connected clips of ten seconds, 864×480, with dialogue. Pictures and prompts are included, so you need no picture tool for it. It answers the two questions that matter: does a clip finish, and does the next one continue it?

Finish [Setup](SETUP.md) first. Take the option `--image-route provided` there if nothing else is chosen yet, and add `--stage 1`. Then run the commands below. `COMFY` is the folder that contains `models`, `input` and `output`. `FAMILY` is `claude`, `codex` or `local`, whichever your agent is.

```sh
python tools/workbench.py init projects/trial --family FAMILY --stage 1 --s1-format 864x480 --brief "Hardware trial"
python examples/trial/make.py projects/trial
python tools/workbench.py approve projects/trial --by FAMILY/worker --note "hardware trial, no plan review"
python tools/workbench.py check projects/trial --comfy-root "COMFY" --online
python tools/workbench.py next projects/trial --comfy-root "COMFY" --by FAMILY/worker --note "hardware trial"
```

Look at the first clip, accept it, and do the same with the second. `run` then joins them.

```sh
python tools/workbench.py accept projects/trial --job s1-0-0 --by FAMILY/worker --note "what you saw"
python tools/workbench.py next projects/trial --comfy-root "COMFY" --by FAMILY/worker --note "hardware trial"
python tools/workbench.py accept projects/trial --job s1-0-1 --by FAMILY/worker --note "what you saw"
python tools/workbench.py run projects/trial --comfy-root "COMFY"
```

Lines that say `Fontconfig error` are harmless, unless the runner says that FFmpeg can't add the credit.

On a small card one clip can take a quarter of an hour, so give `next` a long time limit. If your agent program stopped the command anyway, ComfyUI goes on rendering. Make sure that the stopped command has really ended, move `controller.lock` out of the project folder and use `next` again: it waits for the same clip and fetches it.

Show the user the joined film and say:

- how long each clip took, and whether room, people and voices go on smoothly at second 10
- what a film would take: our three-minute film had 22 clips and needed 32 tries. Minutes per clip × 32 is the render time. You can stop after any clip and go on the next evening.

Whatever comes out, a [hardware report](https://github.com/Mithoslol/Filmworkbench/issues/new?template=hardware-report.md) helps the next person. Everyone runs the same two clips, so the reports can be compared.

## 4. If memory runs out

Accepted clips stay valid. Nothing is lost if a later one fails.

It shows in two ways: as an error, or on Windows as a clip that gets stuck. The step counter in ComfyUI's window then stands still for many minutes. `nvidia-smi` still says 99 % busy, but the card draws far less power than before, and it stays flat. ([Someone with a real 8 GB laptop](https://github.com/FlowForgeLabAi/-h3-8gb-traps) found the same sign. "Shared GPU memory" in Task Manager tells you little: several GB there are normal on a small card.) Stop such a clip and try these in order:

1. **Restart ComfyUI** and close other programs that use the graphics card, also browsers with many tabs.
2. **Check that ComfyUI loads in pieces.** Its log must say `DynamicVRAM support detected and enabled`. If not, remove `--highvram`, `--gpu-only`, `--novram`, `--cpu` and `--disable-dynamic-vram` from the start command, and use the PyTorch that came with ComfyUI 0.45.2. `--lowvram` isn't needed.
3. **Shorter clips**: 158 or 124 `frames` instead of 243. Split the action rather than squeezing it. A clip that follows another shows 56 frames less.
4. **The smaller frame size**, `--s1-format 864x480`. It belongs to `init` and stays the same for the whole film.
5. **If ComfyUI itself closes or the message names RAM or the page file**, close other programs and give the page file more room. With 16 GB of RAM also try `--disable-pinned-memory` in ComfyUI's start command. That laptop needed it.
6. **If single clips work but continuing one doesn't**, plan one clip per scene and cut between them. Each clip then begins with its own start picture, and nothing has to be handed over.

If you restarted ComfyUI in the middle of a clip, stop the command that is still waiting and `retry` that clip.

### 1080p on a smaller card

Stage 2 works on pictures four to five times as large, so it needs far more memory than stage 1. How long the clips are decides whether it fits. We saw this on our computer with its memory limited, with 32 GB of RAM. The runs with 243 frames used the small text encoder:

| Card | Clips of 243 frames | Shorter clips |
|---|---|---|
| 24 GB | 134 and 163 seconds | Not needed |
| 16 GB | The first one took 4 minutes, the one after it got stuck. | 158 frames: 84 and 123 seconds |
| 12 GB | Got stuck | 124 frames: 74 seconds and 5 minutes |
| 8 GB | Got stuck | 124 frames: got stuck too. Enlarge the film instead. |

Decide this before the first clip, because stage 2 refines the clips of stage 1 at the length they have. Shorter clips mean more of them. A clip that follows another repeats 56 frames, so three minutes take about 40 clips of 158 frames or 60 of 124, instead of 22 of 243.

At the end of stage 2 each scene is decoded in one go. That needs [free RAM](STAGES.md#will-this-scene-fit-1080p-or-4k), 12.6 GB for two clips of 158 frames. If there is too little, the runner first asks ComfyUI to let go of its models. If it still stops, close other programs, restart ComfyUI and use `next`.

**Or enlarge the film.** Finish it in stage 1 and let the processor do the rest. That takes a few minutes and works on any card:

```sh
ffmpeg -n -i film.mp4 -vf "scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,cas=0.5" -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -c:a copy film_1080p.mp4
```

In a blind comparison of short sections one viewer gave simple enlarging 7.7 and real stage 2 8.5. Stage 2 stays possible later: keep the project and ComfyUI's `output` folder.

## 5. Other model files: what stays and what breaks

**Stays:** the story, the film rules, the pictures, the five checks and putting the film together. The prompts are written for H3, not for one file format.

**Seamless chains** hand over the last 56 frames as saved data, not as a picture. They work as long as the video model, both VAE files and the frame size stay the same within a scene. Less memory changes none of that.

| If you use | Then |
|---|---|
| another H3 video model file (NVFP4, GGUF, W6A8, FITQ, or the full model) | The runner stops, because it checks the file. Most of these need other loaders, and the two LoRAs were made for this model. With the NVFP4 version of it, the picture was clearly worse in three of three comparisons. |
| a small replacement encoder (4B) | Spoken lines suffer. In one such project the encoder doesn't know the `<d>` tag for dialogue. |
| a newer Motion Context add-on | The runner names the missing inputs. Use the [pinned version](SETUP.md#3-add-ons). |
| pi-H3 [fast mode](FAST.md) | It needs an RTX 50 card and can't go on to stage 2. [Why it isn't the default](TRIED_AND_OPEN.md#why-not-faster-why-not-pi-h3-15) |
| a video model that isn't H3 | Story, pictures and checks carry over, prompts and joins don't. Use one clip per scene and cut. |

Testing another file is welcome. Treat it as your own experiment, compare it with the standard files on the trial, and tell the user about the change.

## 6. Licences

The models are free to download, without an account, but each person needs the right to use them.

- **MiniMax H3.** The [licence](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/LICENSE) covers neither use nor results in the European Union, the United Kingdom, the Republic of Korea and the United States. If you are there, get your own permission from MiniMax before you download. The licence names `api@minimax.io` with the subject "MiniMax H3 licensing - authorization request". We got ours by asking. It covers only us. If you want to earn money with the films there, ComfyUI's guide lists [who needs a paid licence](https://docs.comfy.org/tutorials/video/minimax/minimax-h3#commercial-licensing).
- **Picture models** have their own terms. [One is free for any use](IMAGES.md#no-image-tool).

## 7. What we measured

On 15 and 16 December 2026 we limited our own computer. Other programs held most of the graphics card's memory and of the RAM, and the normal runner made two connected clips with dialogue and five reference pictures. When ComfyUI started, 5.6, 10.1, 14.1 or 22.1 GiB of VRAM were free, about as much as a card with 8, 12, 16 or 24 GB has left for it, and about 10.5 or 24 GiB of RAM for a computer with 16 or 32 GB.

| Memory | Clips in stage 1 | First clip | Second clip |
|---|---|---|---|
| No limit | 864×480, 243 frames | 58 s | 69 s |
| 8 GB VRAM, 32 GB RAM | 864×480, 243 frames | 72 s | 85 s |
| 8 GB VRAM, 16 GB RAM | 864×480, 243 frames | 84 s | 98 s |
| 8 GB VRAM, 16 GB RAM | The short trial as printed above | 101 s | 142 s |
| 8 GB VRAM, 32 GB RAM | 960×544, 243 frames | 113 s | 355 s |
| 8 GB VRAM, 32 GB RAM, small text encoder | 960×544, 345 frames | 330 s | Got stuck |
| 12 GB VRAM, 32 GB RAM | 960×544, 345 frames | 122 s | 147 s |

The times for 1080p are [above](#1080p-on-a-smaller-card). Where two clips join, the picture goes on as smoothly with the limits as without them.

Only the memory was limited. The processor of the card, the bus and the SSD were ours, so a real small card takes longer. Nobody has sent us a report from a real one yet.

Others have made single H3 clips on real small cards, with their own workflows and partly other files:

| Computer | Result |
|---|---|
| RTX 5060 Laptop, 8 GB, 16 GB RAM | [ComfyUI, INT8 video model and the small text encoder](https://github.com/FlowForgeLabAi/-h3-8gb-traps): 10 seconds in about 14 minutes |
| RTX 3090, 24 GB, 32 GB RAM | [ComfyUI, INT8 video model and the small text encoder](https://github.com/yanbangqing-beep/h3-3090-bench): 5 seconds at 544×960 in about 2 minutes |
| RTX 3060 Ti, 8 GB, 48 GB RAM | [ComfyUI, small text encoder](https://github.com/UMEBOSHIISAN/minimax-h3-comfyui-runbook): 5 seconds in about 5 minutes |
| RTX 3060, 12 GB, 64 GB RAM | [ComfyUI, the standard text encoder](https://github.com/Ajay9o9/minimax-h3-30series): 10 seconds in about 7 minutes |
| RTX 3050 Laptop, 4 GB | [ComfyUI with FITQ files](https://huggingface.co/IHaBiS/MiniMax-H3-FITQ): 10 seconds at 640×384 in about 21 minutes |
| Cards with 4 GB | [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp/wiki/Run-MiniMax%E2%80%90H3-with-Only-4-GB-of-VRAM), a separate program |

MiniMax keeps a list of [ways to run H3 on other cards](https://github.com/MiniMax-AI/awesome-minimax-h3-integration/blob/main/docs/run-h3-locally.md). Most of them use other model files and workflows than ours.
