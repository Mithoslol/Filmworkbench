# Fast: free default and optional drift prevention

The default is **standard**: pi-H3 1.5 DWD, two steps, last visible frame handed to the next clip, C53 guide and optional light matching. It is complete without any paid extension. Character RefMods are the usual input; no-reference projects still run. Stock4 remains an optional four-step retake of the standard route.

**Recommended public planning limit: at most three consecutive clips in each standard Fast scene/chain**, then an intentional cut with a newly composed and reviewed opening frame. This means three clips per chain, not only three chains in the whole film. For example, a three-minute film may use six short scenes with three ten-second clips each.

This is often described as 3×15 seconds, or roughly 45 seconds. The current frame grid allows at most 345 raw frames per clip; with default standard Fast trimming, 342 visible frames at 24 fps give 14.25 seconds, hence **42.75 seconds for three maximal-length clips**. Explicit use windows can differ. The recommendation counts clips; it does not validate drift-free operation for every duration or story.

**Long seamless chains are still unresolved.** In the measured short test, repeated last-frame handoff visibly softened faces, especially later in the chain. Even three clips need inspection; a new opening/cut should follow the story and preserve the room and character state. The CLI already prints a softening advisory from the fourth link and continues normally. The technical ceiling of ten clips remains; this documentation does not add a hard stop.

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

Model reports give source URLs, sizes, hashes and target folders. Node reports give upstream sources; install into your own `ComfyUI/custom_nodes` only after deciding to do so. PMD drift prevention is optional licensed software; the public default and free fallback are explicitly `standard`. If your paid installation or local settings file becomes unavailable, selecting standard still works.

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

The owner's private Fast backend was updated, with permission, to Motion Context 0.9.1, OBVPM-Core 0.2.20 and Timeline 0.6.0. The first two-clip integration test exposed a runner flaw: provider state was written beside the loaded predecessor, while the runner looked in the new output folder; later ancestors also needed a common load folder. The prepared correction copies all accepted ancestor bundles and saved state into each candidate's own folder before loading its parent, waits for the provider's short file-list cache, and requires both state files after every continuation. It preserves hashes and rejects incomplete older multi-clip records rather than silently continuing them.

After this correction, a three-clip technical proof reused the immutable first clip and newly rendered clips two and three with two character references: 124+102+102=328 visible frames, 1344×768/24 fps, 13.667 seconds. Parent copies, six/nine ancestor files, two drift-state snapshots per continuation, unchanged accepted parents and full media decode passed. Retry isolation and resume error paths are CPU-tested; a rejected-take GPU matrix, complete listening acceptance and a new long-chain quality result are not claimed. Installation owners must authorize their own package updates. The separate Quality installation and its two-pass pipeline remain unchanged. [Technical validation](VALIDATION.md).

## What the PMD time ratio means

The render comparison is about **10.6 versus 4.6 execution seconds per screen second**, rounded from the short drift test. PMD is a different four-step/non-DWD/context pipeline, not a cheap filter added to the two-step standard. Its score 7/10 versus 6.5/10 comes from one static scene, one seed and five short links; it is not a three-minute-film quality result. It still showed grain/face aging and audio concerns.

For 180 screen seconds, simple linear extrapolation gives:

| Model calculation | Free standard | Optional PMD |
|---|---:|---:|
| Video execution time |180×4.6=828 s, 13:48 min|180×10.6=1908 s, 31:48 min|
| Added execution time |—|18 min|

If all other work and retries stayed identical and the added render time could not overlap existing review time, an older 64 min Fast production would become about 82 min, and 91 min would become about 109 min: roughly 20–28% more **total** time. This is a calculation, not a measured PMD film. Different clip lengths, loading, hardware, context overhead and failed takes can change it. Extra review/render overlap can absorb part of the addition; no measured reduction in retries has been established. See [production-time boundaries](PERFORMANCE.md).

The free standard therefore remains the public default. Choose licensed PMD explicitly if its narrower tested benefit matters to you and its prerequisites/cost are acceptable. A private installation choosing PMD is not a change to the public default.
