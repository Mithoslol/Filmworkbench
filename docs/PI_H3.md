# pi-H3, the older fast mode

This was `--mode fast` until 0.4.9. It is now `--mode pi-h3`; films you started keep working. For a new film we recommend [Fast](FAST.md): it needs no extra models and keeps the voices. On this page “Fast” always means pi-H3.

The pi-H3 model makes 1344×768 clips with sound in one pass. Its films can't become 1080p or 4K through the [stages](STAGES.md). This page is technical; [Film rules](FILM_RULES.md) apply here too. We also tried quicker ways with pi-H3 1.5 and left them out: [why not faster](TRIED_AND_OPEN.md#why-not-faster-why-not-pi-h3-15).

**What it needs.** The standard route uses an RTX 50 series card (compute capability 12.0). It loads six files (53.2 GB), of which the two VAE files (3.4 GB) also belong to Quality. [RTX 30 and 40](#experimental-rtx-30-and-40) have separate, experimental INT8 routes.

Inside fast mode, the default route is **standard**: pi-H3 1.5 DWD, two steps, last visible frame handed to the next clip, C53 guide and optional light matching. It is complete without any paid extension. Character RefMods are the usual input; no-reference projects still run. Stock4 remains an optional four-step retake of the standard route.

**Recommended public planning limit: at most three consecutive clips in each standard Fast scene/chain**, then an intentional cut with a newly composed and reviewed opening frame. This means three clips per chain, not only three chains in the whole film. For example, a three-minute film may use six short scenes with three ten-second clips each.

This is often described as 3×15 seconds, or roughly 45 seconds. The current frame grid allows at most 345 raw frames per clip; with default standard Fast trimming, 342 visible frames at 24 fps give 14.25 seconds, hence **42.75 seconds for three maximal-length clips**. Explicit use windows can differ. The recommendation counts clips; it does not validate drift-free operation for every duration or story.

**Long seamless chains are still unresolved.** In the measured short test, repeated last-frame handoff visibly softened faces, especially later in the chain. Even three clips need inspection; a new opening/cut should follow the story and preserve the room and character state. The CLI already prints a softening advisory from the fourth link and continues normally. The technical ceiling of ten clips remains; this documentation does not add a hard stop.

## First use and saved choices

First check the [required programs](SETUP.md#1-programs), including OpenCV and PyAV in the Python environment that runs Filmworkbench. Before creating your first project, run setup without choices to see the inventory and available alternatives:

```sh
python tools/workbench.py setup --mode pi-h3 --comfy-root "YOUR_COMFY_ROOT" --online
```

Then explicitly choose, for example:

```sh
python tools/workbench.py setup --mode pi-h3 --image-route subscription --image-ready --fast-route standard --comfy-root "YOUR_COMFY_ROOT" --online
python tools/workbench.py init projects/short --mode pi-h3 --family FAMILY --brief "Your film"
```

Use `--image-route provided` for ready-made images; it needs no image-service confirmation. Choose `local` with `--image-ready` after configuring your local image runner. See [Images](IMAGES.md). `--image-ready` is your own capability confirmation, not a subscription check by the CLI.

Choices and the last inventory are saved in `.workbench-setup.json`, ignored by Git. Run `setup` again to rescan; add route options to change the choice. Missing components and unverified checks remain visible even after saving a choice. The report's `ready` field covers both video and image prerequisites. Download each missing file yourself from the listed source into the listed folder. The inventory never starts ComfyUI, installs nodes or downloads weights. With no live backend it cannot verify node revisions. External model search paths need their own verification. New projects inherit the selection; existing projects keep their recorded route.

Model reports give source URLs, sizes, hashes and target folders. Node reports give upstream sources; install into your own `ComfyUI/custom_nodes` only after deciding to do so. PMD drift prevention is optional licensed software; the public default and free fallback are explicitly `standard`. If your paid installation or local settings file becomes unavailable, selecting standard still works.

## Experimental RTX 30 and 40

**Start with the [short trial](HARDWARE.md#3-the-short-trial) for a first film.** It uses Quality stage 1 and tests the connection between two clips at 960×544 or 864×480. Fast renders at 1344×768 even on a small card. Two steps can save time, but the model may move back and forth between RAM and VRAM. A small card may be faster with Quick HD. The trial does not measure Fast.

Try this experiment if you want pi-H3 1.5 for short scenes and can install a matching Spark-H3 build. We checked both graph variants against the developer's workflows and tested the route selection on the CPU. We have **no Filmworkbench render on either GPU family**. The online checks verify the device, node names and loader options. Only an actual render can test the CUDA kernels and memory fit.

| Your card | Compute capability | Select in setup | Upstream workflow |
|---|---|---|---|
| RTX 30 | 8.6 | `--fast-route int8-sm86` | [SM86](https://github.com/Lakonik/ComfyUI-piFlow/blob/9aa641cd0cdf6df89dea5b6fc89899c5b35f8d7a/workflows/pi-H3-1_5-DWD-Spark-SM86.json) |
| RTX 40 | 8.9 | `--fast-route int8-sm89` | [SM89](https://github.com/Lakonik/ComfyUI-piFlow/blob/9aa641cd0cdf6df89dea5b6fc89899c5b35f8d7a/workflows/pi-H3-1_5-DWD-Spark-SM89.json) |

1. Check the [model licence](HARDWARE.md#6-licences) and `nvidia-smi --query-gpu=compute_cap --format=csv,noheader`. For this experiment all reported cards must match the chosen capability. Start with `doctor` below to see the file list without saving a choice. With ComfyUI running, use `--online` to check the local server. An offline inventory always exits with an error because it cannot verify node versions and model paths. You can still read its file list.
2. Read the [piFlow setup](https://github.com/Lakonik/ComfyUI-piFlow/blob/main/docs/piH3.md) and check the [Spark-H3 packages](https://github.com/zechengtang/Spark-H3/releases/tag/comfyui-v0.2.1) against your OS, CUDA and ComfyUI versions before installing anything. Use the build for your GPU. For character references also install [MiniMaxH3Mod](https://github.com/Luisacaotica/ComfyUI-MiniMaxH3Mod). The setup inventory includes these reference nodes. A project with no references can pass its own check without them.
3. Use the inventory's source URLs and target folders for the five Fast weights (42.3 GB total). The [Quality download](MODELS.md) covers a different set of files. The video model here is stock FL2VA INT8, the text encoder is Qwen3-VL NVFP4/AWQ, and the two VAE files are shared with Quality. The LakonLab DWD adapter gives the final pixels in the last sampling step. HyperFlow, a paid extension and a video helper suite are all unnecessary for these two routes.
4. With your one local ComfyUI running, choose the route explicitly. In the example replace `int8-sm86` with `int8-sm89` for RTX 40, `COMFY` with your ComfyUI base directory and `FAMILY` with `claude`, `codex` or `local`.

```sh
python tools/workbench.py doctor --mode pi-h3 --fast-route int8-sm86 --comfy-root "COMFY" --online
python tools/workbench.py setup --mode pi-h3 --fast-route int8-sm86 --image-route provided --comfy-root "COMFY" --online --verify
python tools/workbench.py init projects/fast_test --mode pi-h3 --family FAMILY --brief "One clip, one person looks up."
```

In `projects/fast_test`, save your opening picture as `opening.png` and write one line about the clip in `plan.md`. In `production.json`, fill in the first shot's `prompt` and set `frames` to **124**.

```sh
python tools/workbench.py approve projects/fast_test --by FAMILY/worker --note "single clip, no plan review"
python tools/workbench.py check projects/fast_test --comfy-root "COMFY" --online
```

Resolve any issues reported by `check`. After checking the opening picture and prompt, render the clip and find its file with `status`.

```sh
python tools/workbench.py next projects/fast_test --comfy-root "COMFY" --by FAMILY/worker --note "start picture and prompt checked"
python tools/workbench.py status projects/fast_test
```

The output job is `fast-0-0`. Verify speech and sound. Try a second clip only after the first works. Include the route, card, RAM, steps and elapsed time in a [hardware report](https://github.com/Mithoslol/Filmworkbench/issues/new?template=hardware-report.md).

Both routes use Spark and the upstream 1.5 schedule (1.0 and 0.5). Two steps are the default. For four steps inspect `doctor --mode pi-h3 --fast-route int8-sm86 --stock4 --online` with your route and add the four-step DWD adapter (2.2 GB). Set `"stock4": true` on a new scene before rendering it. The next clip gets the last visible frame, so check the motion and face after every join. Neither route can continue to Quality stage 2.

The saved choice applies to new Fast projects. Old projects keep their route. Use `setup --mode pi-h3 --fast-route standard` with your image options to return to the RTX 50 route.

## Optional OBVPM PMD route

The tested PMD chain uses **pi-H3 four-step without DWD**, sigma shifts 12/3, pi-Flow range 0–1 with final scale 0.5, Spark, masked pins and OBVPM degradation prevention. It is not the standard DWD route with a post filter. It does not use C53 guide, standard light matching, Stock4 or Geiru Drop.

You must obtain the provider's software and license yourself. Filmworkbench includes only our graph wiring and call code: **no provider implementation, schema, presets or settings payload**. The public timeline project is [OBVPM's upstream entry point](https://github.com/chanon/comfyui-obvpm-timeline); the PMD nodes require the provider's separately licensed edition. Do not assume the public package contains them.

Requirements: installed **Motion Context 0.9.x** with `hold`, `geiru_drop`, `sound_release` and LATENT output 2, plus `H3LoadMCtx`, `H3MCtxApplyPins`, `H3DegradationPrevention`, `H3TrimAndSaveVideoWithMCtx` and `ValuePresets` (all OBVPM). The installed version and live API are checked. No update happens automatically. A controller needs `--comfy-root` to verify the version.

Export your own licensed PMD workflow in **ComfyUI API format**, containing one configured OBVPM ValuePresets node. Keep that file local, outside the public source checkout. It supplies your installed provider's schema and values. The tested settings have `antiburn=false`; other deviations need your own validation. The non-DWD adapter's published source is listed in the inventory under the local filename `pi_h3_1_5_4step_adapter.safetensors` (the upstream download is named `diffusion_pytorch_model.safetensors`; rename your own copy accordingly).

```sh
python tools/workbench.py setup --mode pi-h3 --image-route provided --fast-route obvpm --obvpm-settings "YOUR_LOCAL_API_WORKFLOW.json" --comfy-root "YOUR_COMFY_ROOT" --online
python tools/workbench.py init projects/drift_test --mode pi-h3 --brief "Your film"
```

The route is recorded as `fast_route: "obvpm"` and the local settings path in the new project's `production.json`. Missing prerequisites fail with an explanation; the runner never changes to a different route silently. Changing an existing route/settings requires retrying from the first affected job.

For PMD, raw frames include **39 context frames** on continuations: 124 frames in the first clip and 141 in the second deliver 124 + 102. The deliverable is trimmed from the raw decode at frame 39, with matching 48 kHz audio samples. The provider video is retained for context, not used as the finished segment. Every context MP4 and its latent/conditioning sidecars are hashed for resume. The full new segment must be delivered before extending it: shortening with `use` is rejected for this route. Retry branches copy predecessor state so a rejected later take cannot change the continuation state.

## Evidence and limits

One static scene, one seed, five short links: PMD was rated 7/10, standard 6.5/10; measured GPU cost was 10.6 versus 4.6 seconds per screen second. Masked Hold alone scored 5/10 and Masked Hold plus Geiru Drop 5.5/10; neither replaces the free default. The preferred practical range was about four PMD links or at most three standard links. These are narrow observations, not speed or quality guarantees. Grain/face aging in long PMD chains, low-frequency background sound and seam clicks remain open.

[Technical validation](VALIDATION.md).

## What the PMD time ratio means

The render comparison is about **10.6 versus 4.6 execution seconds per screen second**, rounded from the short drift test. PMD is a different four-step/non-DWD/context pipeline, not a cheap filter added to the two-step standard. Its score 7/10 versus 6.5/10 comes from one static scene, one seed and five short links; it is not a three-minute-film quality result. It still showed grain/face aging and audio concerns.

For 180 screen seconds, simple linear extrapolation gives:

| Model calculation | Free standard | Optional PMD |
|---|---:|---:|
| Video execution time |180×4.6=828 s, 13:48 min|180×10.6=1908 s, 31:48 min|
| Added execution time |—|18 min|

If all other work and retries stayed identical and the added render time could not overlap existing review time, an older 64 min Fast production would become about 82 min, and 91 min would become about 109 min: roughly 20–28% more **total** time. This is a calculation, not a measured PMD film. Different clip lengths, loading, hardware, context overhead and failed takes can change it. Extra review/render overlap can absorb part of the addition; no measured reduction in retries has been established. See [production-time boundaries](PERFORMANCE.md).

The free standard therefore remains the public default. Choose licensed PMD explicitly if its narrower tested benefit matters to you and its prerequisites/cost are acceptable. A private installation choosing PMD is not a change to the public default.
