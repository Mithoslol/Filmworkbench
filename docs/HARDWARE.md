# Your computer: which files, what to expect

We made our films on an RTX 5090 (32 GB) with 128 GB of RAM. That is our test computer, not the minimum. ComfyUI passes the model files through the graphics card in pieces, so neither VRAM nor RAM has to hold them all. A smaller computer mostly needs more time.

**For the agent.** On first use, look at the computer (step 1), find its row (step 2), name missing files with size, link and licence, then recommend one option. Offer the short trial (step 3). Only run it when requested. A hardware question alone requires no downloads, installation or rendering.

**Watch first.** [The First Trip](../README.md#try-the-scene) is available in its original size and in Quick HD before setup.

## 1. Look at the computer

Find out the graphics card with its memory, total and free RAM, free space on the drive that holds `COMFY`, and whether that drive is an SSD.

```sh
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
```

If the computer doesn't know this command, look for the card in the system's own overview and go on with [Other hardware](OTHER_HARDWARE.md). Linux with an NVIDIA card uses the table below like Windows.

Ask which country the user is in, too. The [licence of MiniMax H3](#6-licences) depends on it.

### What to recommend

Quality to stage 2 is our general recommendation. For someone with a smaller card or little time, suggest Quick HD. It keeps the full stage 1 film and adds a CPU-enlarged copy. Tell them before filming which clip lengths could also work for [later refinement](#1080p-on-a-smaller-card). A successful stage 1 trial only demonstrates the first stage.

The agent can check a suggestion before any model download. For example, for one NVIDIA GPU with 16 GB of VRAM and a computer with 32 GB of RAM:

```sh
python tools/trial_report.py --nvidia-gb 16 --ram-gb 32
```

These two options take the installed totals in whole GiB. You can also use them to check a hypothetical computer. To see the trial size on this one, run `python tools/trial_report.py --detect`. It reads the total VRAM of a single NVIDIA GPU with `nvidia-smi` and the system RAM with `psutil`, rounding each to the nearest GiB. It creates no project.

- With at least 24 GB of VRAM and 32 GB of system RAM, start with Quality.
- Below 8 GB of VRAM or 16 GB of system RAM, try the trial before planning a whole film.
- In between, start with Quick HD. On an 8 GB card, create the film with `init --stage 1 --s1-format 864x480`.

For other GPUs, see [Other hardware](OTHER_HARDWARE.md). [Fast](FAST.md) uses the same files as stage 1 but renders larger pictures, so it needs more graphics memory. We only ran it on our 32 GB card. [pi-H3](PI_H3.md) needs separate setup. Neither can go on to stage 2.

## 2. Pick the files

| Graphics card | Start with | What we know |
|---|---|---|
| NVIDIA, 24 GB and more | The standard files, stages 1 to 3 | 32 GB is what we use. A 24 GB card, simulated with 32 GB of RAM: two connected clips of 243 frames went through stage 2, almost as fast. Stage 3 was not tried there. It needs about [60 GB of free RAM](STAGES.md#if-something-goes-wrong). |
| NVIDIA, 16 GB | The same files. Try Quick HD. For stage 2 [plan shorter clips](#1080p-on-a-smaller-card). | Simulated with 32 GB of RAM: two connected clips of 158 frames went through stage 2. With 243 frames the second one got stuck. |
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

For the eight-second scene see [the measured times](VALIDATION.md#the-eight-second-trial). The table below uses earlier examples with clips around ten seconds each. Our three-minute film needed 32 tries for its 22 clips. The 16 GB cards vary widely, so use the [two-clip estimate](#estimate-a-film) on your own computer.

| Graphics card | One clip | 32 tries | Where the number comes from |
|---|---|---|---|
| RTX 5090, 32 GB | 1.4 minutes | 44 minutes | [Two earlier tea scene jobs](VALIDATION.md#the-tea-scene), extrapolated to 32 |
| RTX 4090, 24 GB | 1½ minutes | ¾ hour | Earlier timing × 1.3 |
| RTX 3090 Ti, 24 GB | 3 minutes | 1¾ hours | Earlier timing × 2.9 |
| RTX 3060, 12 GB | 7 minutes | 3¾ hours | [Four steps, text to video](https://github.com/Ajay9o9/minimax-h3-30series). Our eight steps and references may take longer. |
| RTX 3060 Ti, 8 GB | 10 minutes | 5 hours | Earlier timing × 9 |
| RTX 5060 Laptop, 8 GB, with 16 GB RAM | 14 minutes | 7½ hours | [Eight steps at 768×1024](https://github.com/FlowForgeLabAi/-h3-8gb-traps), larger than the trial |

The estimates for other cards exclude some of the work recorded by the runner. The factors come from [a comparison of cards](https://huggingface.co/IHaBiS/MiniMax-H3-FITQ) that used a video model in our format. The two people who measured used their own workflows. So take these as a rough guide. The trial measures two short jobs on your own computer.

Planning, pictures and checks took more than an hour on top of rendering in our film. At 960×544, allow roughly a third more rendering time than at 864×480. A memory bottleneck can make it much slower. [Stage 2](#1080p-on-a-smaller-card) needs a separate estimate.

## 3. The short trial

[The First Trip](../README.md#try-the-scene) uses five supplied pictures and two connected clips with English dialogue. Each has 124 frames. The second uses 56 frames of context, leaving 192 visible frames at 24 fps, exactly eight seconds. Keep the supplied lines and explain the result in the user's language.

Finish [setup](SETUP.md#6-check) for Quality with `--stage 1`. If you have no picture setup, use `--image-route provided`. Check for FFmpeg's `cas` filter for the included Quick HD copy. Use an unused path and replace `COMFY` with the folder containing `models`, `input` and `output`. Replace `codex` throughout with `claude` or `local` if appropriate. Replace each example note with your observation.

### First clip

`--init` prepares the project, pictures and plan. It selects **960×544** with at least 12 GiB of NVIDIA VRAM and 32 GiB of system RAM, **864×480** otherwise, including when either total is unknown. Check compatibility separately on [other hardware](OTHER_HARDWARE.md).

```sh
python tools/trial_report.py --init projects/trial --family codex
python tools/workbench.py check projects/trial --comfy-root "COMFY" --online
```

Review the supplied plan and pictures, then approve and render.

```sh
python tools/workbench.py approve projects/trial --by codex/worker --note "what you checked in the plan"
python tools/workbench.py next projects/trial --comfy-root "COMFY" --by codex/worker --note "what you checked before rendering"
```

Watch and listen. The boatbuilder says “Your dad's boat is ready.” Check that the first 2.05 seconds contain his full line with no other speaker. She replies “I thought we'd lost her for good.” Look for the window on screen right in her close-up and his reaction when both reappear. Give the user a playable link to this clip as soon as you check it. Say that the continuation comes next.

### Continuation

Only accept a good take. The voice tool extracts seconds 0–2.05 of the accepted clip into `projects/trial/voice.wav` and sets up the second prompt.

```sh
python tools/workbench.py accept projects/trial --job s1-0-0 --by codex/worker --note "what you saw and heard"
python tools/trial_voice.py projects/trial
```

Listen to the WAV. Continue only if his line is clean and complete. If you need a new first take after creating the sample, start the trial in a new project folder. The sample belongs to the original take.

```sh
python tools/workbench.py check projects/trial --comfy-root "COMFY" --online
python tools/workbench.py next projects/trial --comfy-root "COMFY" --by codex/worker --note "what you heard in the voice sample"
```

Check the close-up with the door on screen left. Listen for the same voice and the entire reply, including the first word of “I saved the first trip for you.” Give a playable link marked **continuation**. After a successful review, accept it and run the remaining jobs.

```sh
python tools/workbench.py accept projects/trial --job s1-0-1 --by codex/worker --note "what you saw and heard"
python tools/workbench.py run projects/trial --comfy-root "COMFY"
```

### Complete scene and Quick HD

For this trial, `run` decodes the pictures for both clips together from the saved latents (`s1decode-0`) and assembles the film with the original sound (`preview`). Watch the full scene. Check the join at 5.17 seconds, the cut to his face, both voices and the MiniMax H3 credit. Give the user a playable link to the complete scene and mention any issues.

Accept the preview only after review. **For this stage 1 trial, acceptance also creates the Quick HD copy automatically.** This CPU export keeps the original film.

```sh
python tools/workbench.py accept projects/trial --job preview --by codex/worker --note "what you verified in the film"
```

Check the 1080p copy and link it as an extra. To repeat a failed export after fixing the cause, resume an interrupted export or verify it again, use `python tools/workbench.py quick-hd projects/trial`. It reuses a matching copy. You can keep the accepted scene.

Mention [guided approval](NEW_FILM.md#1-create-the-project) for the user's own film with `init --guided`. [Stage 2](STAGES.md#choose-how-far-to-go) is a separate, optional refinement.

**If interrupted**, use `python tools/workbench.py status projects/trial` and check the queue. On a small card one clip can take a quarter of an hour. Allow a long timeout. Only move `controller.lock` aside once the controller has ended. If ComfyUI still has the submission, use `next` to fetch it. [Inspect failures](STAGES.md#if-something-goes-wrong) before retrying the affected job, including `s1decode-0`. Check the credit if FFmpeg prints a font warning.

### Estimate a film

Run the report after any render for the paths to the available videos. It gives a render estimate after both clips are accepted.

```sh
python tools/trial_report.py projects/trial
```

For three minutes at the same size and with the same pattern of short clips and joins, the report adds the two accepted stage 1 render times and **multiplies the sum by 22.5** (180 ÷ 8). For example, [50.81 and 64.97 seconds](VALIDATION.md#the-eight-second-trial) give about 43 minutes of stage 1 rendering. Different shot lengths can change this substantially.

The recorded times can include loading, queue waits and interruptions. Explain unusual delays. Allow extra time for setup, planning, pictures, retries, review, joint decoding, assembly, Quick HD and any later stages.

### Remember a choice

Only when the user explicitly asks to remember a choice, run one command such as:

```sh
python tools/trial_report.py --remember quick-hd
```

The choices are `quick-hd`, `quality`, `fast`, `pi-h3` and `default` (reset). If you saved `fast` before v0.5.0, it still means pi-H3. Run `python tools/trial_report.py` to read it. The agent uses this local preference in `projects/.film-preference.json` for new films in this copy. An explicit request always wins. The tool leaves existing films, setup choices and the runner's command-line defaults untouched. This preference grants no download or installation permission.

Whatever comes out, a [hardware report](https://github.com/Mithoslol/Filmworkbench/issues/new?template=hardware-report.md) helps the next person. Include the trial version and frame size so others can compare similar runs.

## 4. If memory runs out

Accepted clips stay valid. Nothing is lost if a later one fails.

It shows in two ways: as an error, or on Windows as a clip that gets stuck. The step counter in ComfyUI's window then stands still for many minutes. `nvidia-smi` still says 99 % busy, but the card draws far less power than before, and it stays flat. ([Someone with a real 8 GB laptop](https://github.com/FlowForgeLabAi/-h3-8gb-traps) found the same sign. "Shared GPU memory" in Task Manager tells you little: several GB there are normal on a small card.) Stop such a clip and try these in order:

1. **Restart ComfyUI** and close other programs that use the graphics card, also browsers with many tabs.
2. **Check that ComfyUI loads in pieces.** Its log must say `DynamicVRAM support detected and enabled`. If not, remove `--highvram`, `--gpu-only`, `--novram`, `--cpu` and `--disable-dynamic-vram` from the start command, and use the PyTorch that came with ComfyUI 0.45.2. `--lowvram` isn't needed.
3. **Shorter clips**: 158 or 124 `frames` instead of 243. Split the action rather than squeezing it. A clip that follows another shows 56 frames less.
4. **The smaller frame size**, `--s1-format 864x480`. It belongs to `init` and stays the same for the whole film.
5. **If ComfyUI itself closes or the message names RAM or the page file**, close other programs and give the page file more room. With 16 GB of RAM also try `--disable-pinned-memory` in ComfyUI's start command. That laptop needed it.
6. **If single clips work but continuing one doesn't**, plan one clip per scene and cut between them. Each clip then begins with its own start picture, and nothing has to be handed over.

After a CUDA or memory error, inspect the failed job and restart ComfyUI. If you restarted ComfyUI in the middle of a clip, stop the waiting command and check the queue and history. Once the job is confirmed failed or lost and the cause has been resolved, use [`retry` with a note](STAGES.md#if-something-goes-wrong) for that job.

### 1080p on a smaller card

Stage 2 works on pictures four to five times as large, so it needs far more memory than stage 1. How long the clips are decides whether it fits. We saw this on our computer with its memory limited, with 32 GB of RAM. The runs with 243 frames used the small text encoder:

| Card | Clips of 243 frames | Shorter clips |
|---|---|---|
| 24 GB | 134 and 163 seconds | Not needed |
| 16 GB | The first one took 4 minutes, the one after it got stuck. | 158 frames: 84 and 123 seconds |
| 12 GB | Got stuck | 124 frames: 74 seconds and 5 minutes |
| 8 GB | Got stuck | 124 frames: got stuck too. Enlarge the film instead. |

Decide this before the first clip, because stage 2 refines the clips of stage 1 at the length they have. Shorter clips mean more of them. A clip that follows another repeats 56 frames, so three minutes take about 40 clips of 158 frames or 60 of 124, instead of 22 of 243.

**For dialogue**, a [continuation starts speaking at second 5](FILM_RULES.md#2-dialogue-rhythm-must). At 124 frames the clip ends at 5.17 seconds. At 158 frames there is room for about two German words once you allow a second at the end. Use these short continuations for reactions or movement. Put dialogue in the opening clip when it fits, or use longer clips in Quick HD and explain the limits on later refinement. The eight-second trial is a specific exception. Its reply starts at second 3 of the raw continuation. Check the first sound carefully, as other lines may get clipped.

At the end of stage 2 each scene is decoded in one go. That needs [free RAM](STAGES.md#will-this-scene-fit-1080p-or-4k), 12.6 GB for two clips of 158 frames. If there is too little, the runner first asks ComfyUI to let go of its models. If it still stops, close other programs, restart ComfyUI and use `next`.

**Quick HD** enlarges the accepted stage 1 film on the CPU and keeps the original file. Run this with your project folder:

```sh
python tools/workbench.py quick-hd PROJECT
```

In a blind comparison of short sections one viewer gave simple enlargement 7.7 and stage 2 refinement 8.5. To continue later, keep the project, all inputs and ComfyUI's `output` folder with the saved latents. [Check that each scene fits](STAGES.md#planning-numbers) and that stage 2 can run on your hardware.

## 5. Other model files: what stays and what breaks

**Stays:** the story, the film rules, the pictures, the five checks and putting the film together. The prompts are written for H3, not for one file format.

**Seamless chains** hand over the last 56 frames as saved data, not as a picture. They work as long as the video model, both VAE files and the frame size stay the same within a scene. Less memory changes none of that.

| If you use | Then |
|---|---|
| another H3 video model file (NVFP4, GGUF, W6A8, FITQ, or the full model) | The runner stops, because it checks the file. Most of these need other loaders, and the two LoRAs were made for this model. With the NVFP4 version of it, the picture was clearly worse in three of three comparisons. |
| a small replacement encoder (4B) | Spoken lines suffer. In one such project the encoder doesn't know the `<d>` tag for dialogue. |
| a newer Motion Context add-on | The runner names the missing inputs. Use the [pinned version](SETUP.md#3-add-ons). |
| The older [pi-H3 mode](PI_H3.md) | The standard route needs RTX 50. [RTX 30 and 40](PI_H3.md#experimental-rtx-30-and-40) are experimental. No stage 2. [Why it isn't the default](TRIED_AND_OPEN.md#why-not-faster-why-not-pi-h3-15) |
| a video model that isn't H3 | Story, pictures and checks carry over, prompts and joins don't. Use one clip per scene and cut. |

Testing another file is welcome. Treat it as your own experiment, compare it with the standard files on the trial, and tell the user about the change.

## 6. Licences

The models are free to download, without an account, but each person needs the right to use them.

- **MiniMax H3.** The [licence](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/LICENSE) covers neither use nor results in the European Union, the United Kingdom, the Republic of Korea and the United States. If you are there, get your own permission from MiniMax before you download. The licence names `api@minimax.io` with the subject "MiniMax H3 licensing - authorization request". We got ours by asking. It covers only us. If you want to earn money with the films there, ComfyUI's guide lists [who needs a paid licence](https://docs.comfy.org/tutorials/video/minimax/minimax-h3#commercial-licensing).
- **Picture models** have their own terms. [One is free for any use](IMAGES.md#no-image-tool).

## 7. What we measured

These are earlier memory tests with longer clips. For the new trial see [The eight-second trial](VALIDATION.md#the-eight-second-trial).

On 15 and 16 December 2026 we limited our own computer. Other programs held most of the graphics card's memory and of the RAM, and the normal runner made two connected clips with dialogue and five reference pictures. When ComfyUI started, 5.6, 10.1, 14.1 or 22.1 GiB of VRAM were free, about as much as a card with 8, 12, 16 or 24 GB has left for it, and about 10.5 or 24 GiB of RAM for a computer with 16 or 32 GB.

| Memory | Clips in stage 1 | First clip | Second clip |
|---|---|---|---|
| No limit | 864×480, 243 frames | 58 s | 69 s |
| 8 GB VRAM, 32 GB RAM | 864×480, 243 frames | 72 s | 85 s |
| 8 GB VRAM, 16 GB RAM | 864×480, 243 frames | 84 s | 98 s |
| 8 GB VRAM, 16 GB RAM | v0.3.5 trial, 864×480, 243 frames | 101 s | 142 s |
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
