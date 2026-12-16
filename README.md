# Filmworkbench: make AI short films on your own computer, with Claude Code, Codex or a local LLM

English · [简体中文](README.zh-CN.md)

https://github.com/user-attachments/assets/28314750-615b-4287-a2f8-99b2154dd6a7

**Cinema Is Alive**, a two-minute film made with Filmworkbench 0.3.1. Video, voices and sound: MiniMax H3, rendered locally on one RTX 5090. Start pictures: ChatGPT. Music: ElevenLabs. [Watch in 4K on YouTube](https://www.youtube.com/watch?v=lMsUwEkaOZ0)

**Open the unpacked folder in Claude Code, OpenAI Codex or an agent with a [local LLM](docs/LOCAL_LLM.md) and write your idea in your language.** You can ask for help before installing anything.

> Make a three-minute film: a woman brings her late father's pocket watch to an old watchmaker, and he recognises it.

- **New to AI video?** [Start here](docs/NEW_TO_AI_VIDEO.md). It explains in plain words what you can do in the browser, by hand or with an agent, also on a MacBook.
- **A smaller graphics card?** [Which files you need, and the times to expect](docs/HARDWARE.md).
- **Radeon, Mac, Intel Arc or Linux?** Experimental, but worth a look. [What is known, and what your agent can adapt](docs/OTHER_HARDWARE.md).
- **No Claude or Codex?** [It also works with a local LLM](docs/LOCAL_LLM.md), with more help from you.

If your agent doesn't read project instructions automatically, start with `Read AGENTS.md.` The agent checks what you have and asks before installing, downloading, uploading private material or spending money. Even without video models you can work on the story and [picture plan](docs/IMAGES.md).

The agent plans the shots and checks each clip. MiniMax H3 renders video and sound on your graphics card through ComfyUI. By default, the agent and the characters use your language. You can ask for a different dialogue language. We tested German films and short English scenes.

**[Download v0.3.5](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.3.5.zip)** · [What's new](#whats-new-in-v035) · [Current development snapshot](https://github.com/Mithoslol/Filmworkbench/archive/refs/heads/main.zip) · [Example clips](examples/README.md) · [Older version 0.3.4](https://github.com/Mithoslol/Filmworkbench/releases/tag/v0.3.4)

## Three stages

A film is made of short clips. Stage 1 makes all of them, so you get the whole film early. You can stop there, or let it become sharper.

| Stage | What you get | Time for a 3-minute film on an RTX 5090, from the start |
|---|---|---|
| 1 | **Fast film**: the complete film with sound, 960×544 | about 2 hours |
| 2 | **1080p master**: the same film in full HD, 1920×1080 | about 4 hours |
| 3 | **4K**: the same film in 3840×2160 | about 6 hours |

A normal request runs through stage 2. You can continue a quality film later if you keep its inputs, project and ComfyUI outputs, including latents. For 1080p or 4K, check that [each scene fits stage 2](docs/STAGES.md#planning-numbers) before you film it.

The targets come from one test film (3 minutes, 22 clips, RTX 5090), which took 2:06, 3:22 and 5:38 hours.

## What it solves

- **Long films from short clips.** Clips in a scene continue from one another instead of starting over.
- **Consistent characters and rooms** across shots, with dialogue, shot and reverse shot.
- **Faults caught early.** We counted 67 faults a viewer found in twelve AI films and built five checks around them. [Which faults, which checks](docs/WHY_THESE_CHECKS.md)
- **Sharper later.** The same takes become 1080p and 4K.

None of this is perfect. Acting has become much better, but a line or a face still goes stiff now and then. [What helps](docs/WHY_THESE_CHECKS.md#still-open-robotic-acting) Fights are the hardest. [What we tried](docs/TRIED_AND_OPEN.md#fights-and-other-action)

**What to expect.** A watchable three-minute film with dialogue, made without you, that looks good but not flawless. In our test film a background changed in one scene. Its 22 clips took 32 tries. Read the [v0.3.0 release notes](docs/RELEASE_NOTES_v0.3.0.md) for limits.

## What you need

- **A graphics card.** Best is one from NVIDIA. [AMD, Apple and Intel](docs/OTHER_HARDWARE.md) are experimental, and we couldn't test them. We use an RTX 5090 (32 GB) with 128 GB of RAM on Windows. That is our test computer, not the minimum. With the memory limited to that of an 8 GB card and 16 GB of RAM, the same model files still made two connected stage 1 clips with dialogue. A real smaller card takes longer, and we don't know of a whole film made on one yet. [Your computer](docs/HARDWARE.md) says which files to take, [how long it takes](docs/HARDWARE.md#times-to-expect), and has a short trial that shows what yours can do.
- **Disk:** about 55 GB of model files for stages 1 and 2, plus 24 GB for 4K. Allow twice that while downloading.
- **For autonomous production**, an agent with file and terminal access, vision and an independent reviewer. It works for hours on one film, so check the usage limits of your subscription. You can also approve work step by step, which we recommend with a [local LLM](docs/LOCAL_LLM.md).
- **Pictures** of the characters, rooms and scene openings, typically 10 to 20 for three minutes. Use existing pictures, an authorized image tool or your own local workflow. Not every agent can make pictures by itself. Then you make them in any picture service or with a free local model. Two of those also ran with our memory limited to that of an 8 GB card. [How to prepare them](docs/IMAGES.md). The times above assume the agent makes them.
- **The models.** You download them for free from their makers. Check that their licences allow your use. The [MiniMax H3 Community License](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/LICENSE) grants its rights only outside the European Union, the United Kingdom, the Republic of Korea and the United States. If you are there, ask MiniMax for a licence first. The author's personal authorization doesn't pass to you.

## Start

1. [Download the v0.3.5 release](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.3.5.zip) and unpack it.
2. Open the folder in your agent and describe the film. See [starter prompts](docs/STARTER_PROMPTS.md) for your client. Add "work with me step by step" to approve each clip.
3. Follow [Setup](docs/SETUP.md) with your agent for any missing parts. A first installation can take a while, mostly downloads.

## What's new in v0.3.5

**You don't need our computer, and you don't need Claude or Codex.** [Your computer](docs/HARDWARE.md) says which files to take on a smaller graphics card and [which times to expect](docs/HARDWARE.md#times-to-expect). It has a [short trial](docs/HARDWARE.md#3-the-short-trial) with pictures included. With the memory limited to 8 GB of VRAM and 16 GB of RAM, the standard files still made two connected clips. [Local LLM](docs/LOCAL_LLM.md) explains how a model on your own computer can do the agent's work, also on the same graphics card. If all of this is new to you, [start here](docs/NEW_TO_AI_VIDEO.md). There are also [two ways to get pictures without an image tool](docs/IMAGES.md#no-image-tool), a note on [what we tried and where we're stuck](docs/TRIED_AND_OPEN.md), and a [short start page in Chinese](README.zh-CN.md). Recipes, film rules and the five checks are unchanged. [Release notes](docs/RELEASE_NOTES_v0.3.5.md)

Earlier versions: [0.3.4](docs/RELEASE_NOTES_v0.3.4.md) (plainer limits, earlier warnings, one clip) · [0.3.3](docs/RELEASE_NOTES_v0.3.3.md) (directing: let the setting shape the scene) · [0.3.2](docs/RELEASE_NOTES_v0.3.2.md) (setup help, resuming after an added take) · [0.3.1](docs/RELEASE_NOTES_v0.3.1.md) (believable acting) · [0.3.0](docs/RELEASE_NOTES_v0.3.0.md) (three stages up to 4K, fewer reviews)

**Since v0.3.5**, so far only in the [development snapshot](https://github.com/Mithoslol/Filmworkbench/archive/refs/heads/main.zip): the runner no longer turns AMD, Intel and Apple graphics away, and [Other hardware](docs/OTHER_HARDWARE.md) tells you and your agent what is known about Radeon cards, Macs, Intel Arc and Linux, and what would have to be adapted. Experimental. Nothing changes on an NVIDIA card.

## Other ways to make a film

| Say | What happens |
|---|---|
| "stop after stage 1" | Fast film only. To keep 1080p open, [plan for stage 2](docs/STAGES.md#planning-numbers). |
| "in 4K" | Straight through to stage 3. |
| "fast mode" or "pi-H3" | The older [pi-H3 fast mode](docs/FAST.md), 1344×768. It needs an RTX 50-series card and its own models (53 GB, of which only 3 GB are shared with the stages above). It can't be raised to stage 2 or 3. |
| "with full review" | The [v0.2.0 quality path](docs/NEW_FILM.md#full-review) with more review steps. Slower. |
| "step by step" | You approve the plan and every clip. |
| "one clip" | A single clip, shown directly. [How](docs/NEW_FILM.md#one-clip) |
| "try my computer" | The [short trial](docs/HARDWARE.md#3-the-short-trial): two connected clips, pictures and prompts included. |

Why not faster, why not pi-H3 1.5, why not more reviewers, and what about fights? [What we tried, and where we're stuck](docs/TRIED_AND_OPEN.md)

## More

[New to AI video](docs/NEW_TO_AI_VIDEO.md) · [Local LLM](docs/LOCAL_LLM.md) · [Stages](docs/STAGES.md) · [Your computer](docs/HARDWARE.md) · [Other hardware](docs/OTHER_HARDWARE.md) · [Setup](docs/SETUP.md) · [Starter prompts](docs/STARTER_PROMPTS.md) · [Film rules](docs/FILM_RULES.md) · [Why these checks](docs/WHY_THESE_CHECKS.md) · [Directing](docs/DIRECTION.md) · [Pictures](docs/IMAGES.md) · [Technical workflow](docs/NEW_FILM.md) · [What was tested](docs/VALIDATION.md) · [Times](docs/PERFORMANCE.md)

Older example recipes and their replay tools are still here: [example quickstart](docs/QUICKSTART.md), [recipes](recipes/README.md).

[Code licence](LICENSE) · [Media terms](docs/MEDIA.md) · [Credits](docs/CREDITS.md) · [Releases](docs/DISTRIBUTION.md)
