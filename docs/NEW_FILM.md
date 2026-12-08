# From a brief to a film

Open the repository in a chat agent with terminal, file and media access. The agent is the director. It interprets your language, plans, obtains authorized images, commissions reviews, calls the runner and returns the file. The runner itself has no LLM or image service. Code examples below are for the agent. Work from the repository root.

## Check this computer

Before the first `init`, run `python tools/workbench.py setup` with the intended `--mode`, `--comfy-root` and optionally `--online`. Read the inventory, choose `--image-route subscription|local|provided` and `--fast-route standard|obvpm`, then repeat setup with those explicit choices. See [first-use choices and optional PMD](FAST.md). Nothing starts or downloads automatically. Images are built from empty locations and character references: [image workflow](IMAGES.md).

Use Python 3.11+, NumPy, psutil, FFmpeg with libx264, AAC and drawtext, and ffprobe. Fast also uses PyAV with libx264 and OpenCV (`av`, `opencv-python`). Install these in the controller environment only with permission. Install any node dependencies in ComfyUI's environment. Start a single local ComfyUI with DynamicVRAM, loopback HTTP at port 8188, offline mode, and access to its own input and output directories. The reference setup is Windows, RTX 5090 32 GB, 128 GB system RAM, ComfyUI 0.45.2. Before submission the runner checks nvidia-smi and the process listening on 127.0.0.1:8188. Use a local backend under your own account. CUDA errors require stopping and inspecting the backend. Don't run competing GPU jobs.

```sh
python tools/workbench.py doctor
python tools/workbench.py doctor --online --comfy-root "YOUR_COMFY_ROOT" --verify
```

Append `--mode fast` for Fast or `--uhd` for Quality plus Deno. Add `--stock4` to Fast when checking the optional retake. Offline output is an inventory. Online checks ask the running backend about nodes, settings and model choices. Verify reads the selected files from disk and compares SHA-256. When using external model folders verify the hashes at their actual locations separately, then check online without --verify. A name alone cannot establish version. Confirm the actual backend and paths before rendering.

Read the [weight list](../tools/rezepte/weights.json) for the exact source revision, filename, byte count and hash. Place each authorized weight under `ComfyUI/models/<folder>/<filename>`. For subfolders set `models` in production.json to a mapping from standard filename to the exact backend-relative name. Run `check PROJECT --online --verify --comfy-root PATH` for that mapping. Missing nodes link to the corresponding upstream projects. Install only what the selected plan uses. Check upstream licenses and the user's own MiniMax H3 access. Never distribute third-party weights or use outputs for training.

- **Quality** uses Hybrid b25–49 INT8, DMAD, Turbo for continuations, the H3 VAEs, Qwen3-VL INT8 and LBH 3D conv_v1. See [node revisions](DEPENDENCIES.md) and the optional [seven-weight setup tool](MODELS.md).
- **Fast** uses pi-H3 1.5 two-step DWD, HyperFlow NVFP4 FL2VA, stock FL2VA for the time curve, NVFP4 Qwen3-VL, Spark-H3, piFlow and VideoHelperSuite with NVENC. Use a compatible [Spark-H3 build](https://github.com/zechengtang/Spark-H3/releases/tag/comfyui-v0.2.0) for SM120. A CPU, other GPU architecture or missing kernel cannot run this recipe. Stock4 substitutes stock FL2VA, the four-step adapter and Sol attention. Both adapters go in loras. Tested source revisions include [HyperFlow](https://github.com/Video-Rebirth/ComfyUI-HyperFlow-Flash/tree/356649c32dca9a1dd46608d530ccb5e025fb338d), [adapter bridge](https://github.com/BennyDaBall930/comfyui_hyperflow_int8_nodes/tree/0303b1c2c6447a422fe399bca0d4257367726806) and [piFlow](https://github.com/Lakonik/ComfyUI-piFlow/tree/4355cc47944e3dbfb175d5f4be3f5af0cfdc08f1).
- **Deno** additionally needs DenoMix v3, pruned DMD, the rank-16 2K refiner, LBH 2D, [LBH with 2D support](https://github.com/LBH-123-AI/Comfyui_Minimax_h3_latent_Upscaler/tree/f34cadb19f10fee7e36091b690cac39b4eb40573), [Deno sampler](https://github.com/Deno2026/comfyui-deno-custom-nodes/tree/0baa7ab7949020bc92cb664cf42f89d19850ce9a) and [H3-Optimizations](https://github.com/Zironic/H3-Optimizations). The trial used about 31 GiB VRAM. Verify both LBH nodes are registered. The old example installer covers neither Fast nor Deno.

## Quality S2 without a paid extension

The current public Quality route is already the no-paid-extension choice. In both S2 graphs, `MinimaxH3LatentUpscaler3D` from the public LBH package upscales the accepted S1 video latent; ComfyUI's built-in `LTXVConcatAVLatent` joins it with the original S1 audio latent before two-step refinement. The result is decoded and delivered at 1080p. This is generative S2 refinement, not only a pixel resize. No OBVPM subscription, provider settings file or S2 route switch is needed.

Older private workflows used OBVPM's `H3StageLatent`, which was unavailable in the public timeline version inspected for release. That historical dependency is already replaced in `tools/rezepte/production.json` (`s21` and `s22`). Use the current public runner and its inventory rather than installing a paid pack to satisfy an old private graph. The older `film.py` example runner also adapts the documented mask-free joins; it does not convert arbitrary provider workflows. [Dependency details](DEPENDENCIES.md#why-the-starter-no-longer-needs-the-timeline-pack).

You still need the authorized model weights, public node packages, suitable hardware and your own agent/image setup described above. No weights or third-party licenses are supplied. Optional licensed PMD is a separate **Fast** route, not a prerequisite for Quality S2.

## Plan once

```sh
python tools/workbench.py init projects/portrait --family codex --brief "A three-minute horror film about a portrait"
```

Use `--family claude` for Claude Code. Use `--mode fast`, `--uhd` or `--guided` as requested. Keep the family for every role, retry and resume. Use a planner, a worker and one fresh independent reviewer per creative decision. In Claude Code use Fable for genre planning and Opus for review when available. Codex uses GPT. A local agent with tools can use `--family local`. If it lacks independent media review, disclose the limit and use guided review with the user's agreement. The CLI records signed-off names and notes. It cannot verify reviewer identity or launch agents.

1. Read [Direction](DIRECTION.md). Test each essential action for feasibility. Preserve the premise when simplifying. In plan.md write the story, genre, style, floor plan, cast and props, shot list and visible end states. Review against the brief and revise at most twice.
2. Edit the scaffold in production.json. Add scenes and shots in order. Use paths relative to the project. Keep a separate corrections.md after plan approval. This scene fragment illustrates Quality. Replace the prompt placeholders with actual directions.

   ```json
   {"image":"opening.png","refs":["woman.png","room.png"],"shots":[
     {"prompt":"Opening directions","frames":243,"seed":100,"voices":["woman.wav"]},
     {"prompt":"Continuation directions","frames":175,"seed":101}
   ]}
   ```
3. One scene is a chain; a shot here is one generated clip and can contain camera cuts. The technical ceiling is ten shots per scene. For free standard Fast, **recommend at most three consecutive clips**, followed by an intentional cut and newly composed/reviewed opening. This is roughly 3×15s, or 42.75s at the current maximum raw length with default trimming. Long seamless chains remain unresolved and three clips are not guaranteed drift-free. This is a planning recommendation, not a new CLI block. [Fast evidence and optional PMD cost](FAST.md). Use 124, 141, 158 … 345 raw frames at 24 fps. Quality continuations discard 56 context frames. Fast normally uses character references (`scene.refs`) as identity RefMods0.7; `refs: []` still works. Voice references remain Quality-only. Standard Fast uses the actual last visible frame as the next guide and removes the duplicate first frame. From the fourth link it advises a hard cut/new opening without stopping. Optional [PMD](FAST.md) uses latent context instead and has different length accounting. The default visible length in standard Fast is raw minus three, e.g. 243 gives exactly ten seconds. Override with `use` per standard Fast shot; PMD must keep the entire new segment before extending it. Check total duration. Joint decode is limited to 40 GB of picture data per scene (1,569 visible frames, about 65 s). Allow another 6 GB of free RAM. Fast light matching needs at least 35 visible frames per shot in limited-range BT.709.

   For about 180 s in Quality, try four scenes of four clips each. Four starts of 345 frames, five continuations of 311 and seven of 294 give 4,321 visible frames. In Fast, 18 clips at the default ten-second length give 4,320; for example, use six scenes of three clips with fresh reviewed openings and story-motivated cuts. Choose the actual scenes to fit the story.
4. Approve the narrative, then create and review images and voices. Follow [Images](IMAGES.md): empty location, character references, then a composed opening image for each scene. Record the independent input and output reviews of each generated image in the project journal. The plan.md file stays unchanged. Update pending shot prompts from the predecessor's real end state.

```sh
python tools/workbench.py approve projects/portrait --by codex/reviewer1 --note "Actual story and room findings"
python tools/workbench.py check projects/portrait --online --comfy-root "YOUR_COMFY_ROOT"
python tools/workbench.py status projects/portrait
```

## Render, review, finish

```sh
python tools/workbench.py next projects/portrait --comfy-root "YOUR_COMFY_ROOT" --by codex/reviewer2 --note "Actual findings on input images, prompt and previous take"
python tools/workbench.py accept projects/portrait --job s1-0-0 --by codex/reviewer3 --note "Actual findings on action, sound and continuity"
```

Use the job key printed by status. Indices start at zero. Write genuine notes. In guided mode wait for the user's decision and record `--by user`. Repeat status, next and accept. On a problem use `retry PROJECT --job KEY --note "reason and fix"` before editing inputs. This archives decisions from that job onward and preserves every file. Change the seed for chance defects. Simplify the third attempt. Replan from the last good take when necessary. Log at most two replans per clip and four per film. Budget decisions and content checks belong to the director.

Quality renders all S1 clips first. Inspect each take, listen to dialogue and pauses, and use transcription and contact sheets where available. Watch the entire preview and both sides of every cut. Accept the preview before S2. Allow two preview repair rounds. S2 reuses accepted latents. Each multi-clip chain then decodes together. If joint decode fails, inspect the cause and remedy it, then retry once. If it fails twice on the same inputs, confirm the queue is clear. Use `decode-fallback PROJECT --by FAMILY/reviewer --note "cause and correction attempted"` to assemble the accepted S2 clips. Accept only after watching every seam and confirming it is unobtrusive. Log the exception at delivery. Technical checks cover decoding, size, count, frame rate and expected audio. Inspect visible artifacts at delivery. The 1080p master uses S1 sound, a constant gain and guarded ambience bridges within chains. For Fast, set `stock4: true` on a scene to retake the chain. Set `match_light: false` for intentional lighting changes. Set e.g. `flicker: [0]` only for confirmed Stock4 shimmer.

The optional top-level finish object accepts `gain_db`, `bridges` and `score` (an authorized, pre-levelled local audio file). Use a quiet continuous score when ambience alone doesn't carry an autonomous film. ACE-Step is an optional external source. Listen for clipping, mask no dialogue and keep the MiniMax H3 credit. Allow one final repair round. Preserve the good master and disclose residual issues.

Deno adds a tiled generative pass to original S2 latents after 1080p approval. It produces a second 3840×2160 export and copies the approved master audio. Examine fine detail, teeth, motion, window boundaries and shot joins. Short sections were tested. Whole-film stability and wall time remain open. Fast has no S2 latent.

Check every delivery and review copy against expected lines and silent intervals with Whisper or Parakeet. With openai-whisper installed and a trusted local checkpoint, run `python tools/wb_speech.py VIDEO --weights LOCAL.pt --language en --report NEW_REPORT.json`. Use the spoken language. Listen to suspect timestamps in motion. Keep recognition and human listening findings separate. If a mouth is still visibly speaking, replace the line with a short synchronized one using an authorized character sample and its transcript, or retake. An independently checked replacement mix can be supplied as `finish.repaired_audio` (stereo PCM WAV, 48 kHz, exactly 2,000 samples per visible video frame, relative path). The default soundtrack remains available. Inspect the final mix again. If a check is unavailable disclose it.

Historical production times and the limits of the review evidence are documented in [Performance](PERFORMANCE.md). Combining a take review with the next-input review, overlapping independent CPU/cloud work with another chain's render, and avoiding duplicate S2 content checks are optimization candidates. This documentation change does not implement a scheduler or change the approval requirements above. The isolated faster Quality pilot is not the public runner's default. Keep one GPU producer and do not use a pending or rejected take as an approved parent.

Give the user the accepted path from status, limitations and elapsed time. progress.json measures from init to final acceptance. Also record brief receipt time if setup or planning preceded init. Keep the directory and ComfyUI output latents in place. Each run has its own graph, submission, history and file hashes. After a timeout inspect the queue/history and use next on the same job. After a crash confirm the recorded controller PID exited before archiving controller.lock. If the receipt is missing or CPU files are partial, confirm no request is running, then retry in a fresh run directory.
