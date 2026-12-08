# Filmworkbench

Make a short film in Codex or Claude Code. The chat agent directs the film. MiniMax H3 renders the picture and sound locally in ComfyUI.

[Download current source](https://github.com/martinsommer3-oss/Filmworkbench/archive/refs/heads/main.zip) · [Archived v0.2.0](https://github.com/martinsommer3-oss/Filmworkbench/releases/tag/v0.2.0) · [Watch example films](examples/README.md) · [Setup and commands](docs/NEW_FILM.md)

Extract the source ZIP, open the folder as a project and ask for a film.

> Make a three-minute horror film about a woman who trades places with her portrait.

That's a **Quality** request. The agent checks your setup, plans the story, reviews the first cut and delivers a 1080p film. To make decisions yourself, add “Work with me step by step.” German briefs work too.

| Add to the brief | How the film is made |
|---|---|
| Nothing | **Quality / Qualitätsmodus**. Two passes, motion context between clips, independent review, first-pass audio and a shared decode per scene |
| “Use Fast mode” or “im Schnellmodus” | **Fast**. Free pi-H3 1.5 DWD at 1344×768 with native sound and character references. Recommend at most three consecutive clips per scene, then a cut/new opening. Optional licensed PMD held detail better in one short test, with higher render cost |
| “Finish in 4K” or “in Superqualität” | **Quality + Deno 4K**. Experimental extra pass from accepted S2 latents. Keeps the 1080p master and its soundtrack |

Try [drama, horror, science fiction, anime fantasy or 3D comedy](docs/DIRECTION.md). See [what has been tested](docs/VALIDATION.md) before choosing a configuration. Three minutes describes the film's runtime. Production can take hours.

**Quality's S2 upscale already uses public nodes; no paid OBVPM extension is required.** The current public runner uses LBH latent upscale and ComfyUI's AV join. Older private instructions may name the licensed `H3StageLatent` helper. [Free S2 and setup](docs/NEW_FILM.md#quality-s2-without-a-paid-extension).

**Time reference, not a public-runner guarantee:** ten earlier private Quality productions of roughly three minutes had a median of **5 h 47 min from registration**, after the historical pause adjustment. Three older Fast films took about **64–91 min after interruptions**. Planning, images, reviews, retries and handoffs matter alongside rendering. The benefit of every separate review pass has not been established by a controlled comparison. [Measurement boundaries, breakdowns and open optimization candidates](docs/PERFORMANCE.md).

**Fast continuity limit:** reliably drift-free long seamless chains have not been established. Recommend up to **three clips per continuous scene**, roughly 3×15seconds; with the current maximum raw length and default trim this is **42.75 seconds**. A whole film can contain many such scenes. Three clips are a planning recommendation, not guaranteed clean output or a new runtime block. Optional PMD scored 7 versus 6.5 in one short scene; its roughly 2.3× render cost extrapolates to about 18 extra render minutes for three screen minutes, not 2.3× total production time. [Evidence, calculation and limits](docs/FAST.md).

## What you need

- An agent with file, terminal and media access. For autonomous Quality it must be able to commission a separate review. Image generation uses your configured service or local tools. You can bring your own references.
- A local ComfyUI installation, licensed model access and the nodes for your chosen mode. **No model weights, plugins, external services or personal authorizations are included.**
- Python 3.11+, NumPy, psutil, FFmpeg and ffprobe. Fast also needs PyAV, OpenCV, NVENC and SM120 kernels. The reference computer has an RTX 5090 with 32 GB VRAM and 128 GB RAM. Smaller cards are unverified.

Build empty location views and character references, then compose a reviewed opening frame for each scene. Prefer your authorized subscription image tool; Krea2 + H3-Image is the local alternative. [Image steps and tested settings](docs/IMAGES.md).

On first use, inspect the setup and explicitly choose image and Fast routes. The free **standard** route runs without a paid extension. [Saved choices and optional OBVPM PMD](docs/FAST.md). Nothing downloads or installs automatically.

```sh
python tools/workbench.py setup --mode fast --comfy-root "PATH" --online
python tools/workbench.py setup --mode fast --image-route provided --fast-route standard --comfy-root "PATH" --online
```

Run the read-only video inventory without starting a render.

```sh
python tools/workbench.py doctor
python tools/workbench.py doctor --mode fast
python tools/workbench.py doctor --uhd
```

Add `--online` to query your local ComfyUI. Add `--comfy-root "PATH" --verify` to compare installed weights with the published hashes. See [first setup and troubleshooting](docs/NEW_FILM.md). Nothing downloads automatically.

## Earlier projects and examples

The original nine recipe cases, images, voices, archived graphs and replay tools remain available. Use [the example quickstart](docs/QUICKSTART.md), [recipes](recipes/README.md) and [editing notes](docs/EDIT_NOTES.md) for existing film.json projects. For new films follow [the production workflow](docs/NEW_FILM.md).

[Code license](LICENSE) · [Media terms](docs/MEDIA.md) · [Credits](docs/CREDITS.md) · [Distribution](docs/DISTRIBUTION.md)
