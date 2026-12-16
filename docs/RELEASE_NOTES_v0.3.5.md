# Filmworkbench v0.3.5

16 December 2026 · [Download the ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.3.5.zip) · [Previous release](https://github.com/Mithoslol/Filmworkbench/releases/tag/v0.3.4)

You don't need our computer, and you don't need Claude or Codex. This release lays the groundwork for smaller graphics cards, explains how a local LLM can make the film, and has a start page for people who are new to AI video. Recipes, film rules and the five checks are unchanged. If you already use v0.3.4, keep your models and ComfyUI setup.

## Smaller graphics cards

- **[Your computer](https://github.com/Mithoslol/Filmworkbench/blob/v0.3.5/docs/HARDWARE.md)** is a new page for you and your agent: which files for which graphics card, what is known and what isn't, what to do if memory runs out, and which licences each person has to get.
- **The same files.** We limited the memory of our own computer to 8 GB of VRAM and 16 GB of RAM. The standard model files still made two connected ten-second clips with dialogue, in under two and a half minutes each on our fast card. [All measurements](https://github.com/Mithoslol/Filmworkbench/blob/v0.3.5/docs/HARDWARE.md#7-what-we-measured)
- **[Times to expect](https://github.com/Mithoslol/Filmworkbench/blob/v0.3.5/docs/HARDWARE.md#times-to-expect).** One clip of ten seconds takes about a minute on an RTX 5090, 7 minutes on an RTX 3060 with 12 GB and 10 to 15 minutes on cards with 8 GB. Our three-minute film has 22 clips and needed 32 tries. The numbers for small cards are estimates or come from others.
- **1080p** (stage 2) needs much more memory than stage 1. The page says [which clip lengths worked with which card](https://github.com/Mithoslol/Filmworkbench/blob/v0.3.5/docs/HARDWARE.md#1080p-on-a-smaller-card) and how to enlarge a stage 1 film instead.
- **The [short trial](https://github.com/Mithoslol/Filmworkbench/blob/v0.3.5/docs/HARDWARE.md#3-the-short-trial)** makes two connected clips. Pictures and prompts are included in `examples/trial`.
- **A smaller text encoder** is accepted if disk space is short: 15.7 instead of 27.1 GB, with `setup_models.py --small-encoder`.
- **Clearer message.** If the graphics card or the RAM runs out during a render, the runner says so and tells you where to read on.
- **Less RAM trouble at the end of stage 2.** If RAM is short before a scene is decoded, the runner now asks ComfyUI to let go of its models first. Until now it stopped there.

## A local LLM instead of Claude Code or Codex

[Local LLM](https://github.com/Mithoslol/Filmworkbench/blob/v0.3.5/docs/LOCAL_LLM.md) says what the model and the agent program must be able to do, and what we tried.

- **A local model did the short trial by itself.** Qwen3.8-27B shared our RTX 5090 with the video model. In eight minutes and without help it checked the computer, made two connected clips, looked at pictures from them and put them together. It hasn't made a whole film with this version yet.
- **Both on one graphics card.** Until now the runner refused to render while a local LLM was loaded. `python tools/workbench.py setup --llm-server llama-server.exe` lets this program stay. Everything else still stops a render.
- **Taking turns on a 24 GB card.** Some LLM servers can unload their model after a few idle seconds. With `--llm-sleeps` the runner waits until `nvidia-smi` reports at least half of the card as free, and frees the card again after the clip. We tried this with llama.cpp and 8 GB of our card blocked.

## New to AI video?

[Start here](https://github.com/Mithoslol/Filmworkbench/blob/v0.3.5/docs/NEW_TO_AI_VIDEO.md). The page compares the ways to make AI videos: in the browser, by hand in ComfyUI, or with an agent. It says which of them fits your computer, also a MacBook, what to expect at home, and what the words mean.

## No image tool?

[Two ways to get pictures](https://github.com/Mithoslol/Filmworkbench/blob/v0.3.5/docs/IMAGES.md#no-image-tool), one without any download and one with a model on your own card. Four models with size and licence.

## 中文

A [short start page in Chinese](https://github.com/Mithoslol/Filmworkbench/blob/v0.3.5/README.zh-CN.md). The other pages stay in English; the agent reads them and answers in your language.

## What we tried, and where we're stuck

[A note](https://github.com/Mithoslol/Filmworkbench/blob/v0.3.5/docs/TRIED_AND_OPEN.md) for forks and for agents that wonder whether something has been tried already: two quicker ways (pi-H3 1.5 in two steps, and a quick HD film), more reviewers, and fights. It changes nothing about how a film is made.

## Scope

All 125 automatic tests pass, 53 in the main folder and 72 in `tools`. [What was checked, and what wasn't](https://github.com/Mithoslol/Filmworkbench/blob/v0.3.5/docs/VALIDATION.md). No film was made for this release, and we don't know of anyone who has tried it on a real smaller card yet. Please send a [hardware report](https://github.com/Mithoslol/Filmworkbench/issues/new?template=hardware-report.md) if you do. The [earlier validation and known limits](https://github.com/Mithoslol/Filmworkbench/blob/v0.3.3/docs/RELEASE_NOTES_v0.3.3.md) still apply.
