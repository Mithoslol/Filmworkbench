# The three stages

A film request without further wishes runs like this. The agent works through stage 1, then stage 2, and hands you both files.

| Stage | Result | What happens | Time on the test film |
|---|---|---|---|
| 1 | First film, 960×544, with sound | Plan, pictures, every clip, one review of the whole film | 2:06 h |
| 2 | 1080p master, 1920×1080 | Every clip is refined to 1920×1088. Each scene is turned into video in one go, then cropped. The sound stays from stage 1. | + 1:16 h |
| 3 | 4K, 3840×2160 | Every clip is refined once more, then all pieces are blended together. The sound stays from stage 1. | + 2:16 h |

Times: one film, 3 minutes, 22 clips, RTX 5090. Image making and reviews are included. Setup and reading these docs are not.

## Choose how far to go

| You want | Command |
|---|---|
| Straight to 1080p (normal) | `python tools/workbench.py init projects/watch --family FAMILY --brief "..."` |
| Stop after the first film | add `--stage 1` |
| [Quick HD](#quick-hd) from an accepted stage 1 film | `python tools/workbench.py quick-hd projects/watch` |
| Straight to 4K | add `--stage 3` |
| Continue a finished stage 1 film to 1080p | `python tools/workbench.py stage projects/watch --to 2` |
| Continue a stage 1 or stage 2 film to 4K | `python tools/workbench.py stage projects/watch --to 3` |

`FAMILY` is `claude`, `codex` or `local`, whichever agent works on the film. Without it the runner assumes `codex`.

Before raising the target, run `status` and confirm that the original inputs and latents are intact. Check [clip lengths for your GPU](HARDWARE.md#1080p-on-a-smaller-card), [RAM for each scene](#planning-numbers) and the [setup for the new target](SETUP.md#6-check). If stage 2 is unlikely to fit, discuss Quick HD first. After `stage`, check the project against the running ComfyUI. Resolve issues and review memory warnings before starting work.

```sh
python tools/workbench.py check projects/watch --comfy-root "YOUR_COMFY_ROOT" --online
python tools/workbench.py run projects/watch --comfy-root "YOUR_COMFY_ROOT"
```

`run` does all technical steps in a row. It stops when a person or reviewer has to look, when a new clip is due, or at any error. `status` shows the finished files and the next step:

```sh
python tools/workbench.py status projects/watch
```

Good to know:

- **Each stage needs the one before.** Going from 1 to 3 makes the 1080p master on the way. Raising the target reuses intact, accepted takes if [every scene fits stage 2](#planning-numbers).
- **Keep the project, all inputs and ComfyUI's `output` folder.** Stages 2 and 3 use the clips' internal data (latents) stored there. A finished MP4 alone can't be raised.
- **You can lower the target**, with a reason: `stage projects/watch --to 2 --note "HD is enough"`. Work beyond that stage is set aside: its files stay, but going up again makes it anew.
- **Change the target only with `stage`**, not by editing `production.json`.
- [Fast](FAST.md) and pi-H3 films have no further stages.

## Quick HD

The [eight-second trial](HARDWARE.md#3-the-short-trial) exports this copy automatically when you accept the stage 1 preview. For your own films, ask your agent to **make my film in Quick HD** for a 1080p copy without a second AI render. Use Quality through stage 2 if you want H3 to generate finer detail.

Start a Quality project with `--stage 1` and follow the usual [film checks](FILM_RULES.md#6-the-five-checks-must). Both 960×544 and 864×480 work. On an 8 GB card add `--s1-format 864x480` at creation. For Quick HD, check that `ffmpeg -filters` lists `cas`. If you already have an accepted stage 1 film, you can export it now, even when your project targets a higher stage.

```sh
python tools/workbench.py quick-hd projects/watch
```

The command prints the path to **quick-hd.mp4**. FFmpeg uses the CPU to enlarge the film with Lanczos, crop a narrow border and sharpen the picture with CAS. It copies the stage 1 audio unchanged and checks the 1920×1080 film for frame count, playback and audio duration. You can close ComfyUI for this export. The original film stays in place. Run `status` to find both files.

The source is always the full accepted preview. Apply any [approved pause cuts](NEW_FILM.md#6-deliver) separately to the HD copy. A second `quick-hd` reuses a matching, intact export. If the optional copy or its receipt is damaged, run `quick-hd` again for a new file.

To keep a later upgrade possible, [plan for stage 2](#planning-numbers) from the start and keep your project, inputs and ComfyUI outputs. When you want the refined master, follow the [upgrade checks](#choose-how-far-to-go) above. H3 uses the saved stage 1 work. If you retry an earlier take, review the new stage 1 film and run `quick-hd` again.

## How a film is made

One agent, the *worker*, plans and makes the film. Each check goes to a *fresh reviewer*: a new agent that hasn't worked on the film and only reports what a viewer would notice.

1. **Plan.** The worker writes `plan.md`: story, characters, room maps, props and their states, and every clip with its dialogue.
2. **Plan check.** One fresh reviewer reads it and approves it, with conditions if needed. The worker fixes those, then records the approval.
3. **Pictures.** Empty rooms from both sides, characters, props, then one start picture per scene.
4. **Picture check.** All start pictures of a room are compared side by side before the first clip of that room: people, room, furniture height, eyelines, props.
5. **Clips (stage 1).** Render one clip, let a fresh reviewer look at it, then `accept` or `retry`. After three failed tries, simplify the action. After the first talking clip, the worker cuts a voice sample per speaker for all later clips. When a scene is finished, a fresh reviewer looks at it as a whole. Only an independent next scene may render during this review.
6. **Film check.** One fresh reviewer goes through the whole stage 1 film, first without knowing the plan, then with it. Repairs happen now, because later stages keep the picture content. After a repair, a new fresh reviewer watches the new film.
7. **Stage 2**, then a technical look: does it play, is the picture clean, is the sound in place? The story is not reviewed again.
8. **Stage 3**, if wanted, with the same technical look.

In a fully autonomous film the worker doesn't wait for you. It decides, and tells you at the end what it left open.

The agent can't hear or watch like you. It looks at frames taken from the clip and reads a transcript of the speech. Tell your agent about faults it missed.

What each check looks for is in [Film rules](FILM_RULES.md#6-the-five-checks-must).

## Three rules for pictures

Many faults in the test film started in the pictures. These rules help prevent them.

**1. Room anchor.** Draw a simple map of each room in `plan.md`: what stands where, how high the furniture is, where the light comes from, and where the camera and people are. Make two pictures of the empty room, the main view and the view back (one is enough if the film never looks back). Give both to H3 in `refs`, in the state the room is in when the scene starts. Build **every** start picture from the empty view of the same direction plus the characters' portrait and full-body pictures. Never build a start picture from another start picture, because small errors add up.

**2. One comparison per room.** Before the first clip, put all start pictures of a room next to each other. Check: same walls, doors and furniture? Same heights, such as the counter against the people? Do people who talk to each other look in matching directions? Fix the pictures, not the clips.
   If a later scene depends on an earlier action, [check its opening against the accepted take](GROUND.md) before using it. Review any corrected picture in the same way.

**3. Prop sheet.** List each important object and its states in a table in `plan.md`. Make one picture per state and add the right one to `refs` of the scene, after the people and the room.

```text
| Prop         | State       | Picture               | Scenes |
| Pocket watch | closed      | props/watch_shut.png  | 1, 2   |
| Pocket watch | open, photo | props/watch_open.png  | 3, 4   |
```

```json
{"image": "scene3.png",
 "refs": ["anna_face.png", "anna_body.png", "shop_a_empty.png", "shop_b_empty.png", "props/watch_open.png"],
 "shots": [{"prompt": "...", "frames": 243, "seed": 7}]}
```

## Planning numbers

- A clip (one `shots` entry) has 124 to 345 frames at 24 frames per second, in steps of 17. 243 is a good default; match a talking clip to its dialogue.
- The first clip of a scene shows all its frames. Each following clip repeats 56 frames of the clip before it, so 56 fewer are new.
- Those 56 frames are about 2.3 seconds. Place the first line of a following clip **at second 5**, so no word is cut off. See [dialogue rhythm](FILM_RULES.md#2-dialogue-rhythm-must).
- Six clips of 243 frames per scene are a tested guide. Quality allows 1 to 10 clips, subject to the memory check below.
- About 22 clips in 4 scenes make 3 minutes.
- Change the room between scenes when the story allows it. That hides small differences.

### Will this scene fit 1080p or 4K?

Before approving a quality plan, count each scene separately. Stage 2 decodes a chain of clips together. Stage 3 goes through stage 2. For a stage 1 film you might upgrade, do the same calculation now. The runner doesn't refuse a longer scene for stage 1 alone, but `check` warns that it can't be raised later. The separate pi-H3 fast mode has no upgrade path.

**Visible frames** = sum of `frames` minus 56 for each clip after the first. On the 17-frame grid the largest totals that fit are 1,586 for 960×544 starts (1,920×1,088 decode) and 1,569 for 864×480 starts (1,952×1,088 decode, also used when `s1_format` is absent).

| Clips in one scene | Visible frames | Fits stage 2 at the default size? |
|---|---:|---|
| 6 × 345 | 1,790 | No |
| 8 × 243 | 1,552 | Yes |
| 9 × 243 | 1,739 | No |

The planner allows up to 40 billion bytes per joint decode (`visible frames × decode width × height × 12`). At runtime the runner also checks available system RAM with `psutil.virtual_memory().available` and requires another 6 GB free. At the default size 1,586 frames need about 45.76 GB free. Adding 17 frames gives 1,603 and exceeds the planning limit even with more RAM. If necessary, shorten a beat or start another scene at a natural change of time or place.

Free RAM the 1080p decode of one scene needs at the default size, for clips of 243 frames:

| Clips in one scene | Visible frames | Free RAM needed |
|---:|---:|---:|
| 2 | 430 | 16.8 GB |
| 3 | 617 | 21.5 GB |
| 4 | 804 | 26.2 GB |
| 5 | 991 | 30.8 GB |
| 6 | 1,178 | 35.5 GB |
| largest that fits | 1,586 | 45.8 GB |

`check` compares these numbers, and the largest 4K piece, with the RAM that is free at that moment and prints a line starting with `WARNING:` for each scene that doesn't fit. A warning stops nothing. By the time a scene is decoded, ComfyUI also holds models in RAM. If that leaves too little, the runner asks ComfyUI to let go of them before the decode.

## If something goes wrong

| Problem | What to do |
|---|---|
| A clip shows a fault | `retry projects/watch --job s1-0-2 --note "what was wrong and what changes"`, then edit the prompt or seed. For a complete Quality preview, [check the retry scope and both cuts](NEW_FILM.md#retake-part-of-a-scene). |
| ComfyUI reported a failed render | Read `status` and the job's `history.json`. Resolve the cause first. Then use `retry PROJECT --job JOB --note "what you checked and fixed"` with the actual job and findings. Review stage 1 inputs again before `next`. For a technical job, resume with `run`. |
| CUDA or memory error (also HIP, XPU, MPS), or a clip suddenly takes many times longer | Stop. Inspect the error, restart ComfyUI and [go through this list](HARDWARE.md#4-if-memory-runs-out) before considering a retry. Accepted clips stay valid. |
| The decode of a scene failed twice | Join the single clips with [`decode-fallback`](NEW_FILM.md#one-decode-per-scene). |
| A local check or CPU step failed | Read `status`, fix the problem, then use `next` for that step. |
| The controller timed out while ComfyUI still has the submission | Use `next` to wait for the same job. A new submission is unnecessary. During a [`decode-fallback`](NEW_FILM.md#one-decode-per-scene) repeat that command instead. |
| A 4K clip shows coloured pixel balls or smears, but its 1080p version is clean | Seen once in 70 clips: the 2D latent upscaler broke a few frames. Swapping in the 3D latent upscaler repaired that clip (experimental, not built in). Until then, keep the 1080p version of that clip. |
| Not enough RAM in stage 3 | A normal 4K piece needs about 60 GB of free RAM. Set `"uhd_window": 90` in `production.json` for shorter pieces (about 40 GB, untested). If pieces already exist, `retry` the first `uhddec` job. |
| An unfinished 4K film from v0.2.0 | Retry from its first `uhd` job. The new method can't use the old pieces. |
| ComfyUI was restarted during a job, and `next` keeps waiting | Stop the command and check the queue and history. If the job was lost, resolve the cause and `retry` that job with a note. |
| The controller crashed | Make sure it's no longer running, then move `controller.lock` away. |
