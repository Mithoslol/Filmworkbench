# Fast: free default and optional drift prevention

The default is **standard**: pi-H3 1.5 DWD, two steps, last visible frame handed to the next clip, C53 guide and optional light matching. It is complete without any paid extension. Character RefMods are the usual input; no-reference projects still run. Stock4 remains an optional four-step retake of the standard route.

From the fourth link in a Fast scene, the CLI prints a softening warning and recommends a hard cut with a fresh opening image. It continues normally. Shorter chains are a planning recommendation, not an automatic rejection. The present general maximum of ten clips per scene remains.

## First use and saved choices

Before creating your first project, run setup without choices to see the inventory and available alternatives:

```sh
python tools/workbench.py setup --mode fast --comfy-root "YOUR_COMFY_ROOT" --online
```

Then explicitly choose, for example:

```sh
python tools/workbench.py setup --mode fast --image-route subscription --image-ready --fast-route standard --comfy-root "YOUR_COMFY_ROOT" --online
python tools/workbench.py init projects/short --mode fast --brief "Your film"
```

Use `--image-route provided` for ready-made images; it needs no image-service confirmation. Choose `local` with `--image-ready` after configuring your local image runner. See [Images](IMAGES.md). `--image-ready` is your own capability confirmation, not a subscription check by the CLI.

Choices and the last inventory are saved in `.workbench-setup.json`, ignored by Git. Run `setup` again to rescan; add route options to change the choice. Missing components and unverified checks remain visible even after saving a choice. The report's `ready` field covers both video and image prerequisites. The inventory never starts ComfyUI, installs nodes or downloads weights. With no live backend it cannot verify node revisions. External model search paths need their own verification. New projects inherit the selection; existing projects keep their recorded route.

Model reports give source URLs, sizes, hashes and target folders. Node reports give upstream sources; install into your own `ComfyUI/custom_nodes` only after deciding to do so. The preferred drift-prevention route is optional licensed software; the free fallback is explicitly `standard`. If your paid installation or local settings file becomes unavailable, selecting standard still works.

## Optional OBVPM PMD route

The tested PMD chain uses **pi-H3 four-step without DWD**, sigma shifts 12/3, pi-Flow range 0–1 with final scale 0.5, Spark, masked pins and OBVPM degradation prevention. It is not the standard DWD route with a post filter. It does not use C53 guide, standard light matching, Stock4 or Geiru Drop.

You must obtain the provider's software and license yourself. Filmworkbench includes only our graph wiring and call code: **no provider implementation, schema, presets or settings payload**. The public timeline project is [OBVPM's upstream entry point](https://github.com/chanon/comfyui-obvpm-timeline); the PMD nodes require the provider's separately licensed edition. Do not assume the public package contains them.

Requirements: installed **Motion Context 0.9.x** with `hold`, `geiru_drop`, `sound_release` and LATENT output 2, plus `H3LoadMCtx`, `H3MCtxApplyPins`, `H3DegradationPrevention`, `H3TrimAndSaveVideoWithMCtx` and `ValuePresets` (all OBVPM). The installed version and live API are checked. No update happens automatically. A controller needs `--comfy-root` to verify the version.

Export your own licensed PMD workflow in **ComfyUI API format**, containing one configured OBVPM ValuePresets node. Keep that file local, outside the public source checkout. It supplies your installed provider's schema and values. The tested settings have `antiburn=false`; other deviations need your own validation. The non-DWD adapter's published source is listed in the inventory under the local filename `pi_h3_1_5_4step_adapter.safetensors` (the upstream download is named `diffusion_pytorch_model.safetensors`; rename your own copy accordingly).

```sh
python tools/workbench.py setup --mode fast --image-route provided --fast-route obvpm --obvpm-settings "YOUR_LOCAL_API_WORKFLOW.json" --comfy-root "YOUR_COMFY_ROOT" --online
python tools/workbench.py init projects/drift_test --mode fast --brief "Your film"
```

The route is recorded as `fast_route: "obvpm"` and the local settings path in the new project's `production.json`. Missing prerequisites fail with an explanation; the runner never changes to a different route silently. Changing an existing route/settings requires retrying from the first affected job.

For PMD, raw frames include **39 context frames** on continuations: 124 frames in the first clip and 141 in the second deliver 124 + 102. The deliverable is trimmed from the raw decode at frame 39, with matching 48 kHz audio samples. The provider video is retained for context, not used as the finished segment. Every context MP4 and its latent/conditioning sidecars are hashed for resume. The full new segment must be delivered before extending it: shortening with `use` is rejected for this route. Retry branches copy predecessor state so a rejected later take cannot change the continuation state.

## Evidence and limits

One static scene, one seed, five short links: PMD was rated 7/10, standard 6.5/10; measured GPU cost was 10.6 versus 4.6 seconds per screen second. Masked Hold alone scored 5/10 and Masked Hold plus Geiru Drop 5.5/10; neither replaces the free default. The preferred practical range was about four PMD links or at most three standard links. These are narrow observations, not speed or quality guarantees. Grain/face aging in long PMD chains, low-frequency background sound and seam clicks remain open.

The new portable PMD runner is CPU-validated against the laboratory graph. Its retry/state isolation is new integration work; it has **not yet been replayed on the production GPU**. Motion Context updates need the installation owner's approval. Quality keeps its established two-pass pipeline without this drift-prevention path.
