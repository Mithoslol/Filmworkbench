# Filmworkbench: make AI short films on your own computer, with Claude Code, Codex or a local LLM

English · [简体中文](README.zh-CN.md)

**Describe your idea in chat.** Your agent plans the shots and checks the clips. MiniMax H3 renders the film with dialogue and sound on your GPU.

[Download v0.5.1](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.5.1.zip) · [Watch the trial](#try-the-scene) · [Make your own film](#try-it-in-chat) · [Tutorial](#tutorial--eight-scene-recipes) · [Graufels](#example--graufels) · [What's new](#whats-new-in-v051) · [Five action videos](#five-action-videos-from-v044)

**Teaser · Cinema Is Alive** · 1:56 · [Watch in 4K on YouTube](https://www.youtube.com/watch?v=lMsUwEkaOZ0)

https://github.com/user-attachments/assets/deda294a-56ab-4019-ae45-d426a32c16f2

Made with Filmworkbench v0.3.1 on one RTX 5090. MiniMax H3 generated the video, voices and sound. ChatGPT supplied the starting images. ElevenLabs provided the music for this teaser.

## Try the scene

**[Watch The First Trip · 8 seconds](https://github.com/Mithoslol/Filmworkbench/releases/download/v0.4.0/Trial_8s_Step1.mp4)** · [Quick HD · 1080p](https://github.com/Mithoslol/Filmworkbench/releases/download/v0.4.0/Trial_8s_QuickHD.mp4) · No installation required

A boatbuilder tells a woman he’s repaired her father’s boat. Watch him smile at 5 seconds. The second clip takes over at 5.17 s, just before the close-up. Filmworkbench decodes both clips together and keeps their original dialogue.

**Try it on your computer.** The [trial](docs/HARDWARE.md#3-the-short-trial) includes five pictures and both prompts. Your agent chooses the size, shares the first clip as soon as it's ready and delivers the full scene plus a Quick HD copy. Quick HD enlarges and sharpens the finished scene on the CPU.

On our RTX 5090 the first clip took **51 seconds**. Both clips and assembly took **2 min 16 s** in total. Quick HD added **3.4 s**. [What we measured](docs/VALIDATION.md#the-eight-second-trial)

A fresh setup needs ComfyUI, a [model licence](docs/HARDWARE.md#6-licences) and about 55 GB of models. Allow [110 GB during download](docs/SETUP.md#4-models) plus space for outputs.

[Download the ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.5.1.zip), unpack it and open the folder in your agent. Paste this request.

> Read AGENTS.md. Check my computer and ask before installing or downloading anything. Run the short trial with Quick HD. Show me the first clip as soon as it's ready and estimate how long three minutes of stage 1 rendering would take here.

## From chat to film

Describe a film in your own language to Claude Code, OpenAI Codex or an agent running a [local LLM](docs/LOCAL_LLM.md). Filmworkbench gives the agent tools and [scene recipes](recipes/README.md) to plan shots, write prompts and check how the clips fit together. The workflow draws on [MiniMax’s official H3 prompting guide](https://github.com/MiniMax-AI/MiniMax-H3/blob/main/skills/h3-prompt-writing/SKILL.md) and [techniques from the ComfyUI community](docs/CREDITS.md).

1. **Generate the film.** MiniMax H3 runs in ComfyUI on your GPU. Each clip in a scene picks up where the previous one ended. You get the whole film at 960×544 with dialogue and sound.
2. **Upscale and refine.** The same takes become a **1080p master** with the original sound. [4K is optional](docs/STAGES.md).

Video renders locally. Your agent and image tools may use cloud services. You can also [supply your own images](docs/IMAGES.md) and approve each clip yourself.

## Tutorial · Eight scene recipes

**6:59 · English narration** · [Download 1080p](https://github.com/Mithoslol/Filmworkbench/releases/download/v0.3.6/Filmworkbench_0.2.0_Eight_Scene_Recipes_EN_1080p.mp4) · [English subtitles (SRT)](https://github.com/Mithoslol/Filmworkbench/releases/download/v0.3.6/Eight_Scene_Recipes_EN.srt)

How do you cut to the other side of a conversation and still recognize the room? At **1:01**, compare the starting images with the shots they produce. At **4:02**, see how the kitchen scene in *Graufels* came together.

https://github.com/user-attachments/assets/81461431-e0b8-4959-9f37-e3848516bf7d

Recorded with v0.2.0. [Explore all eight recipes and the marketplace example](recipes/README.md) · [Follow the current workflow](docs/NEW_FILM.md)

## Example · Graufels

**2:57 · German dialogue with English subtitles** · [Download 1080p](https://github.com/Mithoslol/Filmworkbench/releases/download/v0.3.6/Graufels_1080p_EN-Subs.mp4)

It’s Jon’s first night on watch at a lighthouse. While Hedda shows him how to keep the light running, the clockwork stops.

https://github.com/user-attachments/assets/e5c930b3-472b-465f-84a0-5fb38ce5c3b1

## Try it in chat

**Quality is our recommendation** for a finished film. Describe your film to let the agent make it autonomously. Say “step by step” to develop the characters and script together and approve the clips. You can ask it to [remember your choice](docs/HARDWARE.md#remember-a-choice) for future films.

| Ask for | What you get | Refine later? |
|---|---|---|
| **Quality** (default) | Your stage 1 film and a refined 1080p master | Yes, up to 4K |
| **Quick HD** | Your stage 1 film and a 1080p copy enlarged on the CPU | Yes, if the scenes fit stage 2 and you keep the project and intermediate files |
| **[Fast](docs/FAST.md)** | A whole film rendered once at 768p and enlarged to 1080p, about twice as fast as Quality in our lab. Same models, with a voice sample for every character. | No |

Start with a short scene in your own language. For example:

> Make a 30-second film in Quick HD. A woman asks a watchmaker to fix her watch. He listens, smiles and tells her it's ticking backwards.

For a longer film in Quality, simply describe it:

> Make a three-minute film: a woman brings her late father's pocket watch to an old watchmaker, and he recognises it.

If your agent doesn't read [project instructions](AGENTS.md) automatically, start with `Read AGENTS.md and tell me what my computer can do before downloading anything.` The agent checks what you have and asks before installing, downloading, uploading private material or spending money. Even without video models you can work on the story and [picture plan](docs/IMAGES.md). [Check model licences and disk space](#what-you-need).

- **New to AI video?** [Start here](docs/NEW_TO_AI_VIDEO.md). It explains in plain words what you can do in the browser, by hand or with an agent, also on a MacBook.
- **A smaller graphics card?** [Which files you need, and the times to expect](docs/HARDWARE.md).
- **Radeon, Mac, Intel Arc or Linux?** Experimental, but worth a look. [What is known, and what your agent can adapt](docs/OTHER_HARDWARE.md).
- **No Claude or Codex?** [It also works with a local LLM](docs/LOCAL_LLM.md), with more help from you.

By default, the agent and the characters use your language. You can ask for a different dialogue language. We tested German films and short English scenes.

[Current development snapshot](https://github.com/Mithoslol/Filmworkbench/archive/refs/heads/main.zip) · [Example clips](examples/README.md) · [Older version 0.3.6](https://github.com/Mithoslol/Filmworkbench/releases/tag/v0.3.6)

## Three stages

A film is made of short clips. Stage 1 makes all of them, so you get the whole film early. You can stop there, or let it become sharper.

| Stage | What you get | Time for a 3-minute film on an RTX 5090, from the start |
|---|---|---|
| 1 | **First film** with sound, 960×544 by default or 864×480 on smaller systems | about 2 hours at 960×544 |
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

1. [Download the v0.5.1 release](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.5.1.zip) and unpack it.
2. Open the folder in your agent and describe the film. See [starter prompts](docs/STARTER_PROMPTS.md) for your client. Add "work with me step by step" to approve each clip.
3. Follow [Setup](docs/SETUP.md) with your agent for any missing parts. A first installation can take a while, mostly downloads.

## What's new in v0.5.1

**When should we see the reaction?** A smile on the last word can make good news feel real. It can also give away a decision. Quality and Fast now ask what a shorter pause would cost the scene, even when nobody moves.

**Leave room for the dodge.** [One opening, three shots](docs/ACTION_STAGING.md) shows how a missed blow can become an escape route, with an English H3 prompt and editing choices. [Release notes](docs/RELEASE_NOTES_v0.5.1.md) · [What we tested](docs/VALIDATION.md)

## From v0.5.0

**[Fast](docs/FAST.md), for when Quality takes too long.** Say "make it in Fast". H3 renders the film once at 1344×768 with four steps, and the CPU enlarges it to 1080p. It needs no extra models, takes a voice sample for every character and can run a scene through several clips. We made a nine-minute film this way in our lab. The maintainer gave it 8 out of 10. Quality stays the default and is the only way to a refined 1080p or 4K version.

**Sharper film rules** from watching that film, for both ways: cut to the action when danger calls, show what a machine moves, show the whole jump, and choose voices that can't be confused.

**Less waiting before each clip.** The runner now asks ComfyUI only about the nodes it uses. On our installation that saves about 15 seconds per job. [Release notes](docs/RELEASE_NOTES_v0.5.0.md)

## From v0.4.9

**Less waiting in stage 2.** New Quality films at the default size decode each multi-clip scene once, at the end. In seven paired runs on our RTX 5090, [refining took 23% less time](docs/RELEASE_NOTES_v0.4.9.md).

## From v0.4.8

**[Long films and recurring characters](docs/LONG_FORM.md).** Pick up a film in a fresh chat, keep track of who knows what and bring a character back in the next episode. This is an experimental workflow. We have yet to test a complete series or feature film.

Long edits now assemble in batches to fit Windows command lines. Long pauses get several review sheets. The music tool protects existing WAVs and checks timing more closely. [Release notes](docs/RELEASE_NOTES_v0.4.8.md)

## From v0.4.7

**A world that stays the same.** While planning, the agent looks for shots that depend on each other. Only those get [an area plan or a check against the accepted clip](docs/FILM_RULES.md#places-and-changes-that-must-add-up-must-stages-1-to-3), so a fire that went out stays out. **Music written in code.** A finished film can get [a quiet score timed to its cut](docs/MUSIC.md) as a second file. [Release notes](docs/RELEASE_NOTES_v0.4.7.md)

## From v0.4.6

During planning the director asks [what each cut adds](docs/DIRECTION.md#give-each-cut-a-purpose). On a return, the director can use [four matching corners](docs/GROUND.md) to place a person or prop in a reverse view when distance matters. No extra installation. [Release notes](docs/RELEASE_NOTES_v0.4.6.md)

[Optional WAS for action](docs/NEW_FILM.md#optional-was-for-an-action-scene) remains available. Hybrid is the default.

## Five action videos from v0.4.4

**When is a take good enough?** Watch at normal speed before continuing. If the audience can follow the action and the next shot can build on it, keep a plausible surprise. When a crucial detail is missing, change the angle or the action at the first unclear moment.

| Download in 1080p | Length | What to watch for |
|---|---|---|
| [Breakwater](https://github.com/Mithoslol/Filmworkbench/releases/download/v0.4.4/01_Breakwater.mp4) | 20 s | Follow the yellow bridge through nine cuts. |
| [Landfall](https://github.com/Mithoslol/Filmworkbench/releases/download/v0.4.4/02_Landfall.mp4) | 20 s | Follow the wave after a single impact. Watch for the early boom. |
| [Whiteout](https://github.com/Mithoslol/Filmworkbench/releases/download/v0.4.4/03_Whiteout.mp4) | 20 s | Two exterior shots frame a cabin fight. A second upscale removed a grid near the boot. |
| [Viaduct](https://github.com/Mithoslol/Filmworkbench/releases/download/v0.4.4/04_Viaduct.mp4) | 20 s | A fast block reads clearly at speed. Look closely at the gap in contact. |
| [Courtyard orbit](https://github.com/Mithoslol/Filmworkbench/releases/download/v0.4.4/05_Orbit.mp4) | 12.92 s | A reverse view of the empty courtyard guides a continuous camera move. |

[Four action scenes and their limits](docs/ACTION.md) · [Planning a courtyard orbit](docs/ORBIT.md) · [What the reviewers saw](docs/VALIDATION.md) · [Release notes](docs/RELEASE_NOTES_v0.4.4.md)

### Previously in v0.4.3

**Directing a short duel.** The guard blocks a high cut. Her eyes follow the other blade down. When the attacker thrusts low, we understand why she is ready. [Two example prompts](docs/FIGHT_EXAMPLE.md) show how we staged it. We also [tested Singularity V3](docs/TRIED_AND_OPEN.md#fights-and-other-action) and kept Hybrid as the default. Weapon contact remains difficult. [Release notes](docs/RELEASE_NOTES_v0.4.3.md)

### Previously in v0.4.2

**Keep the action moving across cuts.** Two people run to a locked shutter. If they reach it early, their next shot can begin with the decision to turn back. The agent can now carry a review note and a clear view of their position into the next take, compare frames across cuts and drop a redundant approach. [How to check continuity](docs/NEW_FILM.md#check-continuity) · [Release notes](docs/RELEASE_NOTES_v0.4.2.md)

### Previously in v0.4.1

**Retake a scene and keep later scenes.** If the actor reaches for a letter too soon in clip four of a five-clip scene, the agent can redo clips four and five and keep the independent scenes that follow. This is now the default for a complete Quality preview before refinement. The agent checks the cuts and sound in the rebuilt film. [How retries work](docs/NEW_FILM.md#retake-part-of-a-scene) · [Release notes](docs/RELEASE_NOTES_v0.4.1.md)

### Previously in v0.4.0

[Watch the short trial](#try-the-scene) before you install. Then render it locally and get a time estimate from both clips. The trial includes a **Quick HD** copy of stage 1 at 1080p. For your own films you can request Quick HD whenever you want a quick export. Your agent can remember which version you prefer. [Release notes](docs/RELEASE_NOTES_v0.4.0.md)

### Previously in v0.3.6

**Radeon, Mac, Intel Arc or Linux? Worth a try.** The runner no longer turns AMD, Intel and Apple graphics away. It warns you and goes on. [Other hardware](docs/OTHER_HARDWARE.md) tells you and your agent what others report about these computers and what would have to be adapted. This is experimental: we have none of these devices and could only pretend on our own card. Nothing changes in how an NVIDIA card renders. [Release notes](docs/RELEASE_NOTES_v0.3.6.md)

**Introduced in v0.3.5:** you don't need our computer, and you don't need Claude or Codex. [Your computer](docs/HARDWARE.md) says which files to take on a smaller graphics card and [which times to expect](docs/HARDWARE.md#times-to-expect), with a [short trial](docs/HARDWARE.md#3-the-short-trial). [Local LLM](docs/LOCAL_LLM.md) explains how a model on your own computer can do the agent's work. If all of this is new to you, [start here](docs/NEW_TO_AI_VIDEO.md). There are also [two ways to get pictures without an image tool](docs/IMAGES.md#no-image-tool), a note on [what we tried and where we're stuck](docs/TRIED_AND_OPEN.md), and a [short start page in Chinese](README.zh-CN.md).

Earlier versions: [0.3.5](docs/RELEASE_NOTES_v0.3.5.md) (smaller cards, local LLMs, newcomers) · [0.3.4](docs/RELEASE_NOTES_v0.3.4.md) (plainer limits, earlier warnings, one clip) · [0.3.3](docs/RELEASE_NOTES_v0.3.3.md) (directing: let the setting shape the scene) · [0.3.2](docs/RELEASE_NOTES_v0.3.2.md) (setup help, resuming after an added take) · [0.3.1](docs/RELEASE_NOTES_v0.3.1.md) (believable acting) · [0.3.0](docs/RELEASE_NOTES_v0.3.0.md) (three stages up to 4K, fewer reviews)

## Other ways to make a film

| Say | What happens |
|---|---|
| "stop after stage 1" | First film only. To keep refinement open, [plan for stage 2](docs/STAGES.md#planning-numbers). |
| "Quick HD" | Export an enlarged 1080p copy of stage 1. Keep the saved data for later refinement. |
| "in 4K" | Straight through to stage 3. |
| "Fast" | [Rendered once at 1344×768](docs/FAST.md) with the Quality models, then enlarged to 1080p. It can't be raised to stage 2 or 3. |
| "pi-H3" | [The older fast mode](docs/PI_H3.md) with its own models (53 GB). RTX 50 series, [RTX 30 and 40](docs/PI_H3.md#experimental-rtx-30-and-40) experimental. |
| "with full review" | The [v0.2.0 quality path](docs/NEW_FILM.md#full-review) with more review steps. Slower. |
| "step by step" | You approve the plan and every clip. In Fast you approve whole scenes. |
| "one clip" | A single clip, shown directly. [How](docs/NEW_FILM.md#one-clip) |
| "try my computer" | The [short trial](docs/HARDWARE.md#3-the-short-trial): two connected clips, pictures and prompts included. |

Why not faster, why not pi-H3 1.5, why not more reviewers, and what about fights? [What we tried, and where we're stuck](docs/TRIED_AND_OPEN.md)

## More

[New to AI video](docs/NEW_TO_AI_VIDEO.md) · [Local LLM](docs/LOCAL_LLM.md) · [Stages](docs/STAGES.md) · [Your computer](docs/HARDWARE.md) · [Other hardware](docs/OTHER_HARDWARE.md) · [Setup](docs/SETUP.md) · [Starter prompts](docs/STARTER_PROMPTS.md) · [Film rules](docs/FILM_RULES.md) · [Why these checks](docs/WHY_THESE_CHECKS.md) · [Directing](docs/DIRECTION.md) · [Pictures](docs/IMAGES.md) · [Technical workflow](docs/NEW_FILM.md) · [What was tested](docs/VALIDATION.md) · [Times](docs/PERFORMANCE.md)

Older example recipes and their replay tools are still here: [example quickstart](docs/QUICKSTART.md), [recipes](recipes/README.md).

[Code licence](LICENSE) · [Media terms](docs/MEDIA.md) · [Credits](docs/CREDITS.md) · [Releases](docs/DISTRIBUTION.md)
