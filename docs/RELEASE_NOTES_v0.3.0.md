# Filmworkbench v0.3.0

9 December 2026. Version [0.2.0](https://github.com/martinsommer3-oss/Filmworkbench/releases/tag/v0.2.0) stays available.

## Update, 9 December 2026: working on better acting

Acting is our biggest open point: people in AI films often look stiff. The current `main` branch contains the first steps to improve it.

- **Emotional moments.** When someone in a close-up or medium shot is moved or reacts, the prompt now says how: eyes first, then head or lips, one or two small signs and a quiet breath. Ordinary talk stays plain. In a small blind test this won four pairs out of four (one film, one person, two moments).
- **Lines with a reason** (10 December). In those moments the prompt also says what goes on inside the speaker, not just how loud or slow they speak. Three blind pairs out of three, one only just (one film).
- **Questions for reviewers** (10 December). Reviewers answer yes, no or unclear to short questions about room, props and eyelines, and look at faces enlarged.
- **Pauses with a reason** (10 December). A pause lasts as long as something new happens in it. `tools/wb_pauses.py` finds the pauses, a reviewer judges them, and the empty ones get shorter at existing cuts. Tried on one film. [How](FILM_RULES.md#pauses-in-check-5)
- **Rooms that stay the same** (10 December). Two empty pictures per room, one each way, go to H3 as references in every clip. In a small test (one room, one spot in the film) the reverse shot then showed the right room with two seeds out of two, without them with none. [How](FILM_RULES.md#two-views-per-room-must-stages-1-to-3)
- **Dialogue rhythm.** Clips are planned around the conversation, so people answer sooner and wait less.
- **Five checks**, based on 67 faults a viewer found in twelve films: [why these checks](WHY_THESE_CHECKS.md).

All of it is in the [film rules](FILM_RULES.md). We haven't tried it on a whole film yet, and some stiffness is probably a limit of the model.

To get it, download the [current version](https://github.com/martinsommer3-oss/Filmworkbench/archive/refs/heads/main.zip). The v0.3.0 ZIP doesn't contain it.

Ask for a film, and you now get it in three stages: first a fast film, then 1080p, then 4K if you want.

| Stage | Result | Measured, from the start | Target for 3 minutes |
|---|---|---|---|
| 1 | Fast film with sound, 960×544 | 2 h 06 | about 2 h |
| 2 | 1080p master | 3 h 22 | about 4 h |
| 3 | 4K | 5 h 38 | about 6 h |

Measured on one test film: 3 minutes, 22 clips, RTX 5090. Our test viewer gave it 8 out of 10.

## New

- **The three stages are the normal path.** A plain request goes to stage 2. Stop after stage 1, continue later or go on to 4K: [Stages](STAGES.md).
- **New commands:** `stage` changes the target of a film, `run` does all technical steps in a row, and `init --stage 1|2|3` sets the target at the start. `status` lists finished stages.
- **Stage 1 at 960×544** instead of 864×480. Stage 2 is then an exact doubling to 1920×1088. Old projects keep their size.
- **4K rebuilt.** Each clip is refined in one piece with noise shared across the scene. Pieces and clips are blended. In our measurements the jumps at the joins are gone. It needs one small add-on from this project: [Setup](SETUP.md).
- **Three rules for pictures:** room anchor, one comparison per room, prop sheet.
- **Your language:** the agent answers in the language you write in, and the characters speak it.
- **Starter prompts** for Claude Code, Codex and local models, and a step-by-step [setup](SETUP.md).

## Why there are fewer reviews

The earlier quality path had many separate checks. On another test film it took 6 h 56 to reach the first complete film, which scored 8.5. Two quick films made with pi-H3 and few checks took one to two hours and scored 8 and 8.5. So the extra checks cost hours and brought little.

We kept the checks that find most faults: the plan once, every clip, and the whole film once with sound. We moved the effort to the start pictures, because that's where the test film's faults came from.

## Why not pi-H3 for everything

pi-H3 is fast and looks good. But it makes its picture in one pass, with no data that stages 2 and 3 could refine. The new stage 1 is made by the same model that makes the 1080p master, so the film you approve is the film you get, only sharper. pi-H3 stays available as fast mode.

## What stayed

All scene knowledge is still part of the normal path: dialogue and reverse shots, close-ups that keep the room, returning to a room, changing props, cuts inside a clip, continuous chains of clips, steady voices, five genre styles, background sound and music.

## What you can expect

- A watchable film of about three minutes with dialogue, made without you.
- Clips sometimes need a second try. The test film rendered 32 takes for 22 clips.
- Small faults stay. In the test film a background changed in one scene and an old photo changed its colour. Two lines of dialogue were dropped and one was shortened because the model didn't speak them well.

## Limits

- One test film, one story with two people and one room, one viewer. Times and quality can differ for yours.
- Finished clips are checked by an agent that looks at single frames and reads a transcript. It misses things a viewer would see or hear.
- Tested on one computer: RTX 5090 with 32 GB, 128 GB RAM, Windows, ComfyUI 0.45.2. Not tested on smaller cards or a fresh installation.
- The test film was spoken in German. Other languages haven't been tested.
- The test film's 4K was made with our lab version of the new method. We checked the public version on the first two clips (18 seconds), where its 4K refinement matches the lab's exactly, but not on a whole film. [What was tested](VALIDATION.md)
- 4K needs about 60 GB of free RAM.
- 4K adds detail to the 1080p film; it doesn't repair faults.
- A whole film with a local chat model is untested.

## Updating from v0.2.0

- Films in progress continue as before, at their old size. Use `stage` if you want to go further.
- A 4K step in progress has to start over: `retry` from the first `uhd` job.
- Guided films no longer ask about each refined clip of stage 2, only about the finished 1080p film.
- `"uhd": true` in old projects still means 4K.
- For 4K, copy the new add-on and check that LBH's upscaler is at the version in [Setup](SETUP.md).
