# Technical workflow

Run all commands from the repository folder. See [Stages](STAGES.md) for the process, [Setup](SETUP.md) for installation and [Direction](DIRECTION.md) for storytelling. The supplied [eight-second trial](HARDWARE.md#3-the-short-trial) has its own setup and review sequence.

`tools/workbench.py` orders jobs, sends them to ComfyUI, checks files and records decisions. It contains no language model and does no planning.

## Commands

| Command | Purpose |
|---|---|
| `setup` | Show what is installed and save your choices |
| `doctor` | Check the video dependencies for a mode or stage |
| `init PROJECT --brief "..."` | Create the project folder |
| `check PROJECT` | Check the plan, print the film's length and warn if a scene needs more RAM than is free |
| `approve PROJECT` | Record the plan review |
| `status PROJECT` | Show finished files and the next job |
| `next PROJECT` | Do the next job, e.g. render one clip |
| `run PROJECT` | Do all technical jobs until somebody has to look |
| `continuity PROJECT --job KEY --out FILE.jpg` | [Compare positions and actions across cuts](#check-continuity) in stage 1 |
| `accept` / `retry PROJECT --job KEY` | Record the decision about a result |
| `replan PROJECT --note "..."` | Explain an edit to the sequence of remaining clips |
| `issue PROJECT --job KEY --by FAMILY/name --note "..."` | Add a finding about an accepted result, e.g. after watching a whole scene |
| `stage PROJECT --to N` | Change how far the film goes |
| `voice PROJECT --clip CLIP.mp4 --at S --seconds S --name anna.wav` | Cut a [voice sample](#voice-samples-and-clip-review) and note its source |
| `quick-hd PROJECT` | Export a [1080p CPU copy](STAGES.md#quick-hd) of an accepted stage 1 preview |

`next` and `run` need `--comfy-root` unless `setup` has saved it. Review decisions need `--by` and `--note`. `--by` is `FAMILY/name`, e.g. `claude/reviewer-3`, or `user` in a guided film. The director records a `retry` or `replan` with `--note`.

## 1. Create the project

Follow [Setup](SETUP.md) before the first CLI call. Confirm the [picture route and online video checks](SETUP.md#6-check) for the target. For an existing project, read `production.json` and run `status PROJECT`. Don't initialize it again.

Set `FAMILY` to the worker's family (`claude`, `codex` by default, or `local`). It stays fixed for the film. Replace the Claude reviewer names below with the actual family and reviewer. In guided mode use `--by user` only after a real user decision.

```sh
python tools/workbench.py init projects/watch --family FAMILY --brief "A three-minute film about a pocket watch"
```

Add `--stage 1`, `--stage 3` or `--guided` as needed. Stage 1 renders at 960×544. `--s1-format 864x480` selects the smaller size of v0.2.0. Its stage 2 is upscaled a little more and cropped. For Quick HD use `--stage 1` and add `--s1-format 864x480` on an 8 GB GPU. Check [dialogue timing and clip length](HARDWARE.md#1080p-on-a-smaller-card) before planning an upgrade.

## 2. Plan

For longer films and series, use the [handover and episode guide](LONG_FORM.md) alongside the usual checks. A short episode can still have recurring characters.

Before choosing shots, consider [what the characters can do only in this place](DIRECTION.md#let-the-setting-shape-the-scene). Use the ideas that serve the story.

Write the story, style, room maps, characters, prop table and each clip's intended end state and dialogue in `plan.md`. Note which shots [depend on each other](FILM_RULES.md#places-and-changes-that-must-add-up-must-stages-1-to-3) because of a place or a change, or write "none". Can the action fit the clip? How soon could each person arrive, counting movement during close-ups? Leave room and time for obstacles. Treat an approximate runtime as a guide. Keep the story clear even if the film ends up shorter.

Decide what the next clip depends on and what the performer can improvise. A fighter may win the aisle with any plausible combination. If she needs the other person's key later, show when it changes hands. For a [brief action sequence](DIRECTION.md#cutting-for-action), give each new angle a reason. A cut overhead can reveal how far the wave has travelled since the impact.

List the [scene openings](FILM_RULES.md#scene-openings-in-check-1) in one table. In check 1, compare how each scene's first shot, action and cut serve its intended effect. When should the audience see the response and when should they understand the result? Across the film, flag any stretch where the staging repeats for too long and consider an alternative. The director decides in that round.

The director decides which [directing questions](DIRECTION.md#give-each-cut-a-purpose) matter. Include the landmarks for any critical return in the existing room map. These choices need no new approval or project fields.

Then fill in `production.json`. A *scene* chains clips in one place. A *shot* is one generated clip and may contain cuts.

```json
{"image": "opening.png", "refs": ["anna_portrait.png", "anna_body.png", "shop_a_empty.png", "shop_b_empty.png", "watch_open.png"], "shots": [
  {"prompt": "Opening directions", "frames": 243, "seed": 100},
  {"prompt": "Continuation directions", "frames": 243, "seed": 101}
]}
```

- `image` is the start picture. `refs` are single pictures: portrait and full body of each person, then the empty views of the room, then props in their current state. `<Picture 1>` in a prompt is the first entry of `refs`. Use paths inside the project folder, and no collages. H3 takes at most nine `refs` per scene, and the runner refuses more.
- At 24 fps, set `frames` to 124, 141, 158 … 345 (steps of 17). Each continuation repeats 56 frames, leaving `frames` − 56 new frames (22 in [Fast](FAST.md)).
- `"voices": ["anna.wav"]` lists up to three voice samples per clip. The first is `<Audio 1>` in the prompt. Every talking clip after the first one needs them ([one voice per person](FILM_RULES.md#one-voice-per-person-must-stages-1-to-3)). If all speakers in a later clip are new, set `"voices": []` and name them in the same shot, e.g. `"voice_debut": "station guard"`. Add a sample path only after the file exists ([step 4](#4-clips-stage-1)). Keep the Quality default `"voice_samples": true`. Any exception must be agreed in the plan before approval.
- Before approval, check [visible frames per scene](STAGES.md#planning-numbers) for 1080p or 4K, even if you start with stage 1 and plan to upgrade later. Six clips of 243 frames are a tested guide. Six of 345 exceed the stage 2 limit.

Have a fresh reviewer read the plan. [Check 1](FILM_RULES.md#6-the-five-checks-must) allows one correction round. Record the actual decision after review.

```sh
python tools/workbench.py approve projects/watch --by claude/plan-reviewer --note "what they found"
```

Approval fixes `plan.md`, the brief, review mode, family, production and image routes, stage 1 format and voice policy. Read `production.json` again after approval. Keep the assigned `clip_id` on each shot. Adjust pending prompts, seeds and pictures freely. Record corrections in `corrections.md`.

### Optional WAS for an action scene

The director may use an installed [WAS Singularity V3 adapter](https://huggingface.co/WAS/Minimax-h3_Singularity_v3_lora). Respect user preferences. In autonomous mode decide per scene without asking. When in doubt, use Hybrid alone. Never download weights for this decision.

1. Run `python tools/workbench.py doctor --mode quality --comfy-root "COMFY" --online` before planning (`--mode fast` for Fast). Only use WAS when `optional_was.ready` is true. The optional file must be present in `models/loras` and visible to ComfyUI. An offline check can verify the bytes but cannot confirm the loader.
2. Choose for the whole scene. A rapid free combination or stylised burst can benefit. Prefer plain Hybrid for dialogue, close likeness, precise contact or a fixed number of strikes. Record the reason in the plan or corrections. In `production.json`, add `"s1_adapter": "was-1.0"` beside `image` and `shots` in just the chosen scene. Omit the field for Hybrid. It works in [Fast](FAST.md) and in 960×544 Quality, not in the short trial or pi-H3.
3. Run the usual `check --online` with the project and ComfyUI root. `was_scenes` lists zero-based scene numbers. After approval, `status` shows the choice. Review the first take before continuing. Watch for extra hits, changed faces, missing weapons and repeated movement. Count a comparison towards the existing three-take budget.
4. Never switch mid-chain. To change the adapter after approval, check for existing takes. If any exist, run `retry PROJECT --job s1-C-0 --full-retry --note "reason"` before building on them (replace C with the scene index). This sets aside the scene and dependent work, including later scenes. Then edit the scene and record a [replan](#change-the-remaining-action). If WAS becomes unavailable, restore the verified file for an existing chain or restart that scene on Hybrid. Leave it off for an unstarted scene and record the change if needed.

The supported file is `minimax_h3_singularity_v3_lora_r16_bf16.safetensors` (155,133,616 bytes, SHA-256 `cfbf31d37ae93398388054679e5412fb12c55c2192e6bc5e603c6489849d86f8`). The graph applies it to the b25–49 INT8 Hybrid at strength 1.0 before the speed LoRA: DMAD on the first clip, and on a continuation Turbo-8 in Quality or DMAD in Fast. Stage 2, the joint decode and any 4K finish keep the standard recipes. The adapter is separate from the full Singularity V3 checkpoint. [Examples and limitations](ACTION.md).

### Change the remaining action

If the approved take already shows the arrival, start the next prompt at the destination. Move any essential unfinished action somewhere it still makes sense. A prompt change alone needs no `replan`.

When combining, dropping, adding or moving clips, edit the remaining shots in `production.json`. Keep the surviving IDs, omit the ID on a new shot and remove empty scenes. If the filmed action itself is wrong, [retry](#retake-part-of-a-scene) before editing. The director updates the plan of work in the same session, without a new approval round or a wait for the user in autonomous mode.

```sh
python tools/workbench.py replan projects/watch --note "The first clip already shows the exit. Drop the second clip to avoid repeating it."
python tools/workbench.py status projects/watch
```

The runner detects a changed sequence and asks for this note before proceeding. Describe why and where the original action now happens, or why it was cut. The initial plan and each change remain in `progress.json`. Older projects without IDs compare clip counts per scene and keep their original voice policy. The supplied hardware trial keeps its fixed template.

## 3. Pictures

Follow [Images](IMAGES.md) and the [three rules](STAGES.md#three-rules-for-pictures). Note in `corrections.md` who checked which picture. User-made pictures should be 16:9 and at least 1920 pixels wide.

Check that the route and any later turn are possible in the empty view. In the actual opening, is there still room for the [decisive move](ACTION_STAGING.md)? On a return, compare the start picture with the last clear view of that place and account for changes since then.

With pictures and prompts ready, run `check` to validate the project and see its length.

```sh
python tools/workbench.py check projects/watch --comfy-root "COMFY" --online
```

## 4. Clips, stage 1

In [Fast](FAST.md) you check all prompts of a scene before its first clip, review the scene in one piece and have the voice samples ready beforehand. Its clips have no video of their own. So wherever this page reviews, accepts, marks a frame or compares takes with `s1-0-0`, use `s1decode-0` in Fast and count the frames of the whole scene. Use `s1-0-0` there only for its inputs and for `retry`.

Before starting a separate scene that depends on a previous shot, compare the planned opening with the accepted view of that storyline. If distance matters, consider [the optional placement hint](GROUND.md) before `next`. After a correction, repeat the picture and project checks for the updated input and note the source and frame in `corrections.md`. Recheck if the source take changes.

In Quality, read `status PROJECT` before each continuation. Compare the previous review note and any marked view with the actual ending. Start from the state reached and prompt only what continues or happens next. Allow for elapsed time when returning to parallel action. If a new start picture shows something an accepted clip has changed, [the clip decides how it looks](FILM_RULES.md#places-and-changes-that-must-add-up-must-stages-1-to-3).

```sh
python tools/workbench.py next projects/watch --comfy-root "COMFY" --by claude/worker --note "start picture, prompt and end of the last clip checked"
```

### Check continuity

For movement or a change of state, compare the last clear view, both sides of the cut and the next clear view. Check against fixed landmarks. Did the person move, the camera, or both? Include cuts within the first clip.

Suppose a guard pulls a bolt clear, then we cut to her face. When we see the door again, the bolt should already be clear. If she only touched it, the handle can move while the door holds. Check the first clear view and what causes the door to move. A bolt that slides back by itself can give the right ending for the wrong reason.

For check 3, this optional command uses [OpenCV](SETUP.md#1-programs) to sample the take and its predecessor if any.

```sh
python tools/workbench.py continuity projects/watch --job s1-0-0 --out projects/watch/view-1.jpg
```

Use the actual job key and a fresh output name each time. Share the JPG with the reviewer. Keep the accompanying JSON with file paths and possible matches for the director. Similar images can be intentional. If OpenCV is missing or the sheet misses the decisive moment, inspect the original clips or extract frames around the cut with FFmpeg.

- Count visible frames from 0 in each clip, excluding repeated context. Add `--mark 93 159` to see both sides of two cuts whose new shots start at those frames.
- The sheet includes the last marked view in the preceding clip's scene if available. On a later job, use `--anchor s1-0-0:89` to compare with frame 89 of that earlier accepted take, for instance when returning to its storyline.

In check 3, have a fresh reviewer watch the stage 1 take at normal speed with the preceding action. First describe what happened. Then compare it with the intended effect. For fast action, follow the approach, the response and the result across each cut. Recheck a doubtful moment with the lead-in and original sound when available. Sound alone cannot confirm a hit. For dialogue, check who speaks, when their mouth moves and how the listener reacts. Record what you could not verify. A text-only agent needs a reviewer who can see the clip. Keep a plausible variation if the action is readable, the next clip can use it and the film rules hold. If a viewer would lose the action or a room or prop changes unexpectedly, identify the first wrong moment and the correction before retrying.

Build on the accepted take. Allow up to three takes per clip, including the first (advice until the first complete preview; after that `retry` enforces it). Then simplify, continue from the last usable state and report any remaining issue.

After review, [retry a faulty take](#retake-part-of-a-scene) or accept with the actual reviewer's findings. Record who reached what and what remains in `--note`. Optionally mark this take’s last clear view with `--wide` for later comparisons. Omit it if none exists.

```sh
python tools/workbench.py accept projects/watch --job s1-0-0 --by claude/reviewer-1 --wide 89 --note "Anna is at the counter, open watch in her left hand. She can now read the inscription."
```

Before the next render, [adjust the remaining action](#change-the-remaining-action) if needed. Review the finished scene and its transitions in check 4. Another independent scene can render during that review. Resolve any dependency before starting the scene that needs it.

For **every remaining issue**, including a check you could not perform, append `--issue "00:04 the watch lid jumps at the cut"` to `accept` or `approve`. Repeat the flag for separate issues. A general `--note` alone does not create a finding. If check 4 reveals a new problem in an accepted clip, use `issue` with its job, reviewer and observation. The film can continue with open items. To close one after checking a fix, use `accept` on the reviewed result with `--resolve 1` (repeat per number from `status`) and explain the evidence in `--note`. Replacing the result that confirmed the fix reopens it.

### Retake part of a scene

Start at the first affected clip. Give the reason and the intended change.

```sh
python tools/workbench.py retry projects/watch --job s1-0-0 --note "Anna reaches the counter twice. Start the close-up with her already there."
```

`s1-0-0` means stage 1, first scene, first clip. Retry before editing. Files stay in `runs/`. For a **complete preview before refinement**, in Quality and Fast, `retry` normally sets aside this clip, all later clips in the same scene and the preview. It keeps approved clips in independent scenes. The trial, unfinished first pass, pi-H3 and later stages keep their usual scheduling.

1. Check what later scenes rely on. A planned hard cut can still depend on the position of a prop, a spoken promise or a matching exit. If that changes, use `--full-retry` at the first affected take. Also use it for new pictures, a new speaker, different timing or a planned [change of order](#change-the-remaining-action).
2. Read the result. For **Scene retry**, edit only the replacement prompts or seeds. Continue from the actual end of the last accepted clip. Keep the same duration, speaker roles, references and scene layout. For **Normal retry**, the runner has set aside later work as well. A changed input can move the start earlier. A voice whose donor is unknown or replaced, or an image with its own source chain, can trigger this wider retry. Refresh affected samples, pictures and their source records first.
3. The three-take limit applies to every clip the retry would set aside. With `--full-retry` this includes later scenes. If the limit blocks a retry, saved progress stays intact. Report the unresolved issue. Review each replacement and the whole scene. Recheck both cuts, later references, pauses, sound and reopened findings before accepting the rebuilt preview. To widen a repair, repeat the original retry command with `--full-retry`, even before a new take exists.
4. Redo a separate sound edit against the new preview. Detach the old `finish.repaired_audio` before retrying. To use a new mix, set `finish.repaired_audio_preview_sha` to the new `records.preview.file_sha` from `progress.json` with that mix. Otherwise use the preview audio. Export Quick HD again if needed.

Use `--scene-only` to require the complete preview and original layout as preconditions. Dependencies still trigger the wider retry. `master`, `final4k` and 4K steps invalidate only work that uses them.

### Voice samples and clip review

Use the established sample for a returning character from their first line. Cut a sample only for a new speaker, from their first accepted talking clip using times from the transcript below. Keep earlier samples and use a new filename for any replacement.

```sh
python tools/workbench.py voice projects/watch --clip CLIP.mp4 --at 2.5 --seconds 3.2 --name anna.wav
```

The command records which clip the sample comes from. With that note, correcting another scene doesn't have to widen into a full retry.

Replace `DIALOGUE_CODE` in clip and film commands with the spoken language code. For example, a German request defaults to German replies and `de` for speech. If that request specifies French dialogue, still reply in German but tag each spoken line `<d>[French] …</d>` and use `fr`. Keep visual directions in English. Never invent lines for a silent film. For mixed dialogue preserve each speaker's language and flag the limits of a single code for the whole film. Without [Whisper](SETUP.md#6-check), disclose missing transcript checks and arrange a listening review.

Extract two frames per second and transcribe the actual clip. Use a fresh folder per job and attempt. Replace `s1-0-0-try1` throughout with `s1-0-1-try1` for the next clip or `s1-0-1-try2` for its retry. If the folder exists, stop and choose an unused name.

```sh
python -c "from pathlib import Path; Path('projects/watch/review/s1-0-0-try1').mkdir(parents=True)"
ffmpeg -n -i CLIP.mp4 -vf "fps=2,scale=960:-1" projects/watch/review/s1-0-0-try1/frame_%03d.png
python tools/wb_speech.py CLIP.mp4 --weights WHISPER.pt --language DIALOGUE_CODE --report projects/watch/review/s1-0-0-try1/clip-transcript.json
```

Give the reviewer the original clip with sound, the preceding action where relevant, the frames, transcript, room map, prop table, marked emotional moments and [check 3](FILM_RULES.md#6-the-five-checks-must) with its questions. Include the relevant earlier frames for a comparison. If direct playback is unavailable, inspect closely spaced frames around key moments, arrange a listening check where needed and record what the review covered.

### Review the stage 1 film

After the last clip, `run` builds `preview`. A fresh reviewer records first impressions from the pictures and transcript alone and judges the pauses. Only then share the plan, questions, replans and open findings from `status`. Compare those impressions with each scene’s intended effect and check both sides of every cut ([check 5](FILM_RULES.md#6-the-five-checks-must)). Repair now, at most two rounds. Accepting `preview` ends stage 1.

Prepare the film transcript for check 5. Use a fresh folder per version (`preview-try1`, `master-try1`, `final4k-try1`, etc.). Leave the `pauses` subfolder for `list` to create. Reports and cut files must also have unused paths.

```sh
python -c "from pathlib import Path; Path('projects/watch/review/preview-try1').mkdir(parents=True)"
python tools/wb_speech.py FILM.mp4 --weights WHISPER.pt --language DIALOGUE_CODE --report projects/watch/review/preview-try1/film-transcript.json
```

Use a separate transcript per stage. Even an aligned replacement soundtrack can change words. `list` and `trim` stop if the transcript's `file_sha` differs from the hash of `FILM.mp4`. Transcribe the correct file first.

Review [what each pause contributes](FILM_RULES.md#pauses-in-check-5). The list selects passages to watch. A still image alone is no reason to shorten one.

```sh
python tools/wb_pauses.py list FILM.mp4 --report projects/watch/review/preview-try1/film-transcript.json --out projects/watch/review/preview-try1/pauses
```

For a long pause, review every image in its `pages` list in `pauses.json`. The `sheet` field points to the first image.

Trim only an approved pause at an existing hard cut. Replace the example interval with the agreed times in seconds. Skip trimming with `finish.score` to avoid a music jump.

```sh
python tools/wb_pauses.py trim FILM.mp4 --report projects/watch/review/preview-try1/film-transcript.json --remove 63.0-67.8 --out projects/watch/review/preview-try1/shorter.mp4
```

Keep the original. Record the `--remove` list in `corrections.md` and apply it to each later stage's uncut source. Compare the actual `removed_frames` intervals (start inclusive, end exclusive) and remaining `frames` in each `shorter.mp4.trim.json`. The tool can move an endpoint to a nearby cut. Resolve any differences before delivery. Transcribe each shortened file into a fresh report, compare the words, and check picture and sound across both sides of each new join.

## 5. Stages 2 and 3

For Quick HD, run `python tools/workbench.py quick-hd projects/watch` after accepting `preview`, then proceed to delivery. To raise a target later, follow the [upgrade checks](STAGES.md#choose-how-far-to-go). On resume, inspect `status` and [resolve any reported failure](STAGES.md#if-something-goes-wrong) first.

```sh
python tools/workbench.py run projects/watch --comfy-root "COMFY"
```

Check playback, picture and sound before recording a real acceptance.

```sh
python tools/workbench.py accept projects/watch --job master --by claude/worker --note "plays, clean, sound in place"
```

`run` refines all clips, decodes each scene in one go and builds `master`. With target stage 3 it continues to `final4k` after the master is accepted. Look at a few frames and all joins.

### One decode per scene

In new Quality films at 960×544, `init` writes `"defer_s2_decode": true` into `production.json`. In a scene with several clips, each `s2` job then saves and checks latents only, and `status` shows no video for it. The picture first exists after the scene's `decode` job. A scene with one clip still gets its video directly. A project without the field keeps the earlier behaviour.

If you need a separate 1080p video of every clip, set the field to `false` before the first `s2` job. Once stage 2 has started, wait until no job is running. Then `retry` the earliest `s2` job of a multi-clip scene that has been started anywhere in the film, finished or not, and set the field to `false`. All `s2` jobs from there on run again. Also set it to `false` if you change a new project to `864x480` by hand.

During the technical check, include the first 15 frames of each scene and the moments of contact. If a coloured pattern appears, compare that spot with stage 1. Keep a clean stage 1 take, its latents and its sound while investigating refinement. See the [Whiteout repair](ACTION.md#whiteout).

If decoding a scene fails, find the cause, fix it and `retry` that `decode` job, then use `run`. Repeating `next` doesn't count as the second try. If it fails again, join the single clips instead:

```sh
python tools/workbench.py decode-fallback projects/watch --comfy-root "COMFY" --by claude/worker --note "cause"
```

With `"defer_s2_decode": true` this decodes each clip from its saved latents without refining again, so ComfyUI must be running. After a timeout or a closed terminal, give the same command again and it continues. If a clip failed, or ComfyUI lost it, the runner stops and says so. Resolve the cause, then add `--retry-clip` and say in `--note` what you checked. In a project without the field the command joins the videos that already exist. Watch and listen to each join before you accept the `decode` job.

## 6. Deliver

Read `status` and include `delivered.open_issues` and `delivered.replans` from `progress.json` in the handover. Check the original time marks against the delivered edit. An item marked for recheck comes from a replaced attempt. Identify any remaining uncertainty.

Check the actual ending of **every file you hand over** for the “MiniMax H3” credit. The runner adds it to the last 48 frames of `preview`, `master` and `final4k`. A `preview` built by an older version has none. Resolve missing credits before sharing. Keep internal originals intact.

- **Unchanged file.** Use the accepted path from `status` and its existing `file_sha` in `progress.json`.
- **Quick HD.** Use the `quick_hd` entry in `progress.json` for the path and hash. The export copies the full preview with its original sound. If the approved delivery has shorter pauses, apply the recorded cuts to this copy too and check the shortened file as below.
- **Shortened file.** For each stage, record the exact delivery path and current SHA-256, source job, source path and SHA-256, and the path to `.trim.json` in `corrections.md` or the handover report. Match its `film_sha` to the source. Verify the shortened file against `output` in `shorter.mp4.provenance/receipt.json`. The runner's `delivered.sha` still identifies the accepted runner output. If a further edit changes the file, check and record the actual final version.

An autonomous film also gets a second file with [music written in code](MUSIC.md), unless the user doesn't want music. Make it from the exact delivered file with its credit, and leave that file unchanged.

Give the user the verified delivery paths, elapsed time and any remaining issues or checks you could not perform.

## Finishing options

Add `finish` at the top level of `production.json`:

| Field | Meaning |
|---|---|
| `score` | Mixes a prepared music file into the master itself. Usually leave it empty and make [a second file with music](MUSIC.md). |
| `gain_db` | Fixed loudness change |
| `bridges` | `false` turns off the smoothing of background sound between clips (not in Fast) |
| `repaired_audio` | A replaced soundtrack: stereo WAV, 48 kHz, exactly 2,000 samples per frame |

In Fast these belong to `preview`. After setting them, use `retry PROJECT --job preview --note "new sound"`. With `repaired_audio`, first set `repaired_audio_preview_sha` to the `file_sha` of the preview you made the mix from.

`models` maps standard model file names to your own file names. `uhd_window` sets the length of the 4K pieces: 158 (pieces up to 209 frames, about 60 GB of free RAM) or 90 (up to 141 frames, about 40 GB, untested).

## One clip

For one clip, `init` creates a one-scene, one-shot plan, the cheapest first try on new hardware.

```sh
python tools/workbench.py init projects/clip --family FAMILY --stage 1 --brief "One clip: she opens the pocket watch"
```

Put the start picture into the project folder as `opening.png`. Write the prompt into `production.json` and one line about the clip into `plan.md`. Add `refs` if you have them. Then:

```sh
python tools/workbench.py approve projects/clip --by FAMILY/worker --note "single clip, no plan review"
python tools/workbench.py check projects/clip --comfy-root "COMFY" --online
python tools/workbench.py next projects/clip --comfy-root "COMFY" --by FAMILY/worker --note "start picture and prompt checked"
python tools/workbench.py status projects/clip
```

`status` names the clip file after `s1-0-0`. Show it and stop. The five checks are for films; review a single clip only if the user asks. This raw clip has no credit yet, so it is for looking at, not for passing on. To finish it, `accept` the clip and use `run`, which builds the film with the credit. For 1080p, `accept` that film too (`--job preview`), then use `stage projects/clip --to 2` and `run` again.

## Full review

The quality path of v0.2.0, slower: say "with full review". The commands are the same; the agent adds these steps.

- A separate planner, on the strongest model you have, writes the plan. A separate worker makes the film.
- A fresh reviewer also checks each start picture and prompt before its clip is rendered, not only the result.
- The finished 1080p film is reviewed again as a whole.
- At most two new plans per clip and four per film.

## Fast and pi-H3

[Fast](FAST.md), `init --mode fast`, is stage 1 with four steps at 1344×768. Everything on this page applies, except that a scene is reviewed in one piece and there is no stage 2 or 3.

The older [pi-H3 mode](PI_H3.md), `init --mode pi-h3`, needs other models and add-ons and takes no voice samples. At most three clips per scene are recommended. `"use"` sets the visible length of a clip. `"stock4": true` retakes a scene with the four-step model, `"match_light": false` keeps an intended light change, and `"flicker": [0]` filters confirmed shimmer.

## Quality S2 without a paid extension

Stage 2 uses public add-ons only: LBH's latent upscaler and ComfyUI's own `LTXVConcatAVLatent`. Older private workflows used OBVPM's licensed `H3StageLatent`; you don't need it. Licensed PMD is an option of the pi-H3 mode only.

## Files and recovery

Each job folder under `runs/` holds the graph, submission and file hashes. `progress.json` records all decisions. If the runner detects changed inputs to a finished job, use `retry`. After a timeout, check ComfyUI's queue and use `next` on the same job, or repeat `decode-fallback` if that was running. After a crash, move `controller.lock` aside only once its process has ended.
