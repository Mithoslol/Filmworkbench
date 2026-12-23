# Filmworkbench 0.4.0 · Try one scene first

[Watch The First Trip](../README.md#try-the-scene). A boatbuilder has a surprise for a woman who thought her father's boat was gone. Watch him smile before the camera cuts to his face. Listen for his voice in the opening line and the reply.

## Your first run

Open the unpacked folder in Claude Code, Codex or a [local LLM agent](LOCAL_LLM.md). Ask it to check your computer before downloading anything. A fresh setup needs ComfyUI, about 55 GB of model files and permission to use them. [Requirements](../README.md#what-you-need)

- The [eight-second trial](HARDWARE.md#3-the-short-trial) includes five pictures and English dialogue. It selects 960×544 with at least 12 GiB of NVIDIA VRAM and 32 GiB of system RAM, otherwise 864×480.
- The agent links the first clip, checks a voice sample from it and makes the continuation. Two clips of 124 frames share 56 frames. The runner decodes the pictures together for the 192-frame scene. Accepting the preview creates a Quick HD copy automatically. You get links to both clips and both versions of the scene.
- The [report](HARDWARE.md#estimate-a-film) estimates the stage 1 render time for three minutes with the same mix of short clips and joins. Setup, reviews, retries, joint decoding, assembly and later exports take extra time.

## Choosing the finish

For your own films, **Quality** starts with a complete stage 1 film and continues by default to a 1080p master with detail refined by MiniMax H3. A later 4K pass is optional. Ask for [guided approval](NEW_FILM.md#1-create-the-project) to make decisions as you go.

**Quick HD** comes with the trial and is available on request for your films. It enlarges and sharpens the accepted stage 1 film on the CPU and keeps the audio. You can still refine the original takes if you [plan for stage 2](STAGES.md#planning-numbers) and keep the project, inputs and latents. The agent can [remember your choice](HARDWARE.md#remember-a-choice) for future films if you ask.

**Fast with pi-H3 1.5** is a separate choice for short scenes. RTX 50 keeps its existing default. RTX 30 and 40 users can explicitly try the [experimental INT8 routes](PI_H3.md#experimental-rtx-30-and-40). Each needs a matching Spark-H3 build and a separate model set. We have no render on a real RTX 30 or 40 card. Generating at 1344×768 can still be slow on small cards. Fast films cannot continue to Quality stages 2 or 3.

## What stays the same

Ordinary films retain [all five checks](FILM_RULES.md). The trial supplies the plan, pictures and prompts. Its short review is specific to this example. The [earlier 45-minute experiment](TRIED_AND_OPEN.md#quick-hd-experiment-with-a-shorter-review) used different preparation and review. For actual test conditions and limits see [validation](VALIDATION.md).
