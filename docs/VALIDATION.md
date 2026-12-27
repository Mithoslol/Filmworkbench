# v0.5.1 · Timing a reaction

**Three scenes.** We compared two ways of directing the same action, using the existing directions or tying the reaction more closely to a cue and carrying it into the next shot. Each pair kept the opening, other inputs, dialogue, shot times and seed. We tried two seeds per scene in stage 1. One pair per scene went to 1080p for a blind choice by one viewer.

| Scene | What the viewer chose |
|---|---|
| Escape from a quay | The original direction. An edit from both takes was acceptable, with no ranking against the original. |
| A decision on a station platform | Almost a tie, with a slight preference for the closer cue. In stage 1 the gap before the answer measured 3.91 seconds in both takes of this pair. |
| A pilot's first flight | A tie. |

**A kitchen conversation.** The same viewer found the joy more natural in a new take than in a shorter edit of the old one. Both lasted about eight seconds. Camera, performance and timing changed together.

**Action.** In one animated sequence the viewer rated two approaches equally. One used a row of four panels as a free reference for each main clip in a lab workflow. The other used one fixed opening per main clip plus separate visual references, with later cuts in the text. Both drew on the same board. Four main clips per version, selected takes, a short bridge and editing went into the comparison. These were independent starts. The comparison says little about long chains or an opening without references.

Moving one opening back to before a blow left room for a dodge. Two seeds gave the dodge and a leap onto the fist. One needed a cut to remove a brief reset. The [courier example](ACTION_STAGING.md) adapts this idea to a new scene.

These are small directing trials. They give us no general winner for early reactions, storyboards or shorter cuts. We did not compare the two render modes in these trials.

# v0.5.0 · Fast

**The lab film.** Nine minutes, 29 scenes in four places, German dialogue with four recurring voices, made with the lab version of the recipe. The maintainer gave it 8 out of 10 and named planning slips, slow reactions and one confused voice. An independent reviewer, watching the picture only, also came to 8 out of 10.

**The public version.** We cast two voices, made a short film of two scenes, sent one joined clip back and made it again, and let the runner finish the 1080p file. The other clips stayed as they were. All seven lines were complete and spoken by the man in the picture. A voice measurement could hardly tell the two brothers apart, in Fast or in Quality. The lines are short, so the measurement itself is uncertain. The same first scene in Quality lost one line and gave another to the wrong man, so this is not a Fast problem alone. [Times](FAST.md#what-we-know)

**Fights.** Two scenes in Fast, a helicopter cabin and a dojo, each two joined clips of 226 frames at 1344×768, two seed pairs per version: the standard recipe with open prompts, the same with WAS 1.0, and prompts with every blow written out. All 12 chains rendered without an error, in 185 to 210 seconds for 17.9 seconds of film. An independent reviewer ranked ten of them blind and without sound, together with two Quality takes of the helicopter scene and four takes with another speed LoRA. Usable as they were: three of four with open prompts, one of four with WAS, neither of the two dojo takes with every blow written out. Faults: a jump inside a shot in one standard and one WAS take, and a foot outside the cabin with WAS. We measured how long the fighters stood nearly still: 2.3 to 3.8 seconds with written-out blows, 0 to 0.5 with open prompts, in all four pairs. The measure misses slow circling. The director watched three open helicopter takes and two dojo takes blind, with sound, and noticed three to four seconds of circling in all three helicopter takes after the cut back to the woman. Verdict: the three are very similar, the Quality take and the dojo take with WAS are good, and some blows look unnaturally fast.

**Quality unchanged.** For the same projects, the job list, the bindings and the graphs sent to ComfyUI are identical to 0.4.9. We compared stages 1, 2 and 3, the 864×480 size and the older pi-H3 mode.

**Limits.** One pair of runs on one RTX 5090. No other cards and no series with this version. The fights ran through the runner's own render steps, not as a finished film. The iron wheel beside one man changed sides in the joined clip until the prompt named its side of the picture.

# v0.4.9 · One decode per scene in stage 2

**Time.** We ran seven stage 2 jobs from two scenes both ways, once with the extra video of each clip and once saving latents only. Both runs of a pair started from the same saved stage 2 input, and the sampler ran each time. This was on one RTX 5090 with ComfyUI 0.45.2, measured from the first to the last event of each job in ComfyUI's history.

| Clips | With single videos | Latents only | Saved |
|---|---:|---:|---:|
| Three clips on a roof | 293.97 s | 227.59 s | 22.6% |
| Four continuations in a gallery | 856.35 s | 656.60 s | 23.3% |
| Together | 1,150.32 s | 884.20 s | 23.1% |

This covers refining only. Stage 1, reviews, the joint decode and the master were outside this measurement. Run order and loaded models can affect these times.

**Picture.** Refining the same clip twice didn't give exactly the same picture in our repeats. For two of the clips the mean brightness difference from the original was 1.06 and 1.02 of 255 for a normal repeat, and 1.06 and 1.01 with latents only. That doesn't rule out a small change in a face or a detail, so the master is still checked by eye.

**In use.** A three-clip scene went through the development version of the runner from preview to master with real renders. We decoded its three saved latents separately as well, which gave the expected 413 frames. The joint decode never failed for real. Its failures, the resumed fallback and the way back to single videos are covered by simulated tests.

**Limits.** The public version passed 273 CPU tests on Windows. We rendered nothing new for this release and haven't yet finished a whole film with the new default. The reminder to use a fresh reviewer is a note from the runner. It can't tell whether the agent follows it.

# v0.4.8 · Long films and recurring characters

**Planning and resuming.** We scheduled Quality projects of about 15, 30 and 90 minutes with 110, 220 and 660 clips. In a separate 660-clip simulation, a fresh CLI process resumed after 20 accepted test records. Changing a future prompt and dropping a later clip preserved those 20 records and the next job. In a second project, the stage 1 and 2 graphs both used the copied picture and voice references. These checks used placeholders. They cannot tell us whether the same face and voice will hold up on screen.

**Assembly.** On Windows, the old preview command exceeded the process launch limit for the 220- and 660-clip plans on both example paths. The batched commands fit. We then assembled 110, 220 and 660 short test pieces at 160 × 96 pixels. Colours, tone changes and frame timestamps matched the input order. The longest test file had 4,180 frames, about 174 seconds. We also checked a picture-only crop and a pause spanning six review sheets.

**Music.** Tests cover existing WAV protection, score length within one sample, separate AAC padding, malformed word times, quiet music at a loud peak and a lost audio channel. Six existing scores matched their picture lengths exactly.

**Limits.** No new AI footage was generated. The [eight-minute preview](#v041--scene-retries) predates the new guide. A feature-length production, continuity across complete episodes and the narrative handover remain untested.

# v0.4.7 · Changes across a cut, and music in code

**Changes across a cut.** Six small scenes, each in its own place and style: a smithy, a market square, a hangar, a jetty, an anime courtyard and a mountain road. In the first clip something changes, for example the fire goes out or crates tip over. The second clip starts from a new picture seen from the other side. In all six first clips the change happened, but in most of them not quite as planned: the boat drifted less far, the car hit the sign and not the fence.

We made the second start picture in two ways: from the planned text, or from the state in the accepted clip, described from the new side and with its last frame as evidence. One take each, stage 1, one RTX 5090. A separate AI reviewer compared the pairs without knowing which was which and preferred the accepted state in six of six. From the plan alone, oranges and lantern lay on the wrong side and the knocked-over sign stood again. This is one take per case. The opening pictures, video prompts and reference lists differed together, so the comparison doesn't show which part helped most.

The six reverse views broadly matched their area plans, with or without an overview from above. In the hangar without the overview, a wall marking was on the wrong wall.

**Music.** We scored seven finished films of about three minutes: fantasy with a fight, comedy, horror, science fiction, drama, anime and a landscape collage. The director heard the first and approved it. For the other six an AI reviewer compared scores, frames and measured sound. It asked for changes in five of six first versions: too many notes, music doubling a sound the film already had, and echo running on into a silence. After the cuts and one last correction it accepted all six. Nobody had listened to these six when this was written. In five of the six films we checked 81 spoken stretches: all are at least 18 dB above the music by our estimate, which compares the whole film sound with the music. The sixth film has no lines.

# v0.4.6 · Placement across a reverse cut

In a courtyard duel and a quiet living room scene, we compared a detailed description with the same description plus [projected ground positions](GROUND.md). Both image requests had the empty reverse, a frame from the accepted action and character references. Each setup had two independent pairs of generated stills. We ran each still with the same two video seeds through both stages on one RTX 5090. That makes 16 first takes, with eight independent start pictures. The render used a dedicated test graph with the start picture also supplied as a reference. The standard film workflow keeps its existing reference list.

The courtyard depth error averaged over both fighters fell from 31% to 4% of the marked floor depth in one pair and from 31% to 22% in the other. The second pair still put the fighters on the wrong half. In the room the man was closer to his mark across the rug, while the woman remained too far forward. All eight room takes held the initial positions. Reviewers saw no consistent improvement in acting or sword contact. The two video seeds for a picture test movement from that picture, not independent placement.

A separate tabletop comparison found better depth in four pairs of stills. The pot survived to the end of three of four baseline videos and two of four with the hint. Inspect the result during stage 1. This small study supports selective use for a critical distance. The directing questions are advice drawn from reviewing films, with no measured overall improvement.

# v0.4.5 · Scene-level WAS selection

We tested the [optional adapter](NEW_FILM.md#optional-was-for-an-action-scene) with the regular Quality commands. The public and development builds both passed the live loader and project checks. We compared the graph builders against 80 successful jobs from the action test (32 stage 1, 32 stage 2, 16 joint decodes). Both builds matched the stored graphs. This reuses the same evidence.

On an RTX 5090, the development build also ran a fresh two-clip stage 1 test using the Viaduct references and seeds 20127801 and 20127802. The first clip used WAS before DMAD. Its continuation used WAS before Turbo-8 and inherited the actual motion context. At 9.42 seconds the pair kept rising against the moon. Later, the foot made contact again after a cut. The test verifies the handoff. It does not show that the adapter improves hit accuracy. We did not rerun stage 2 on these seeds.

# v0.4.4 · When to accept a take

For [four action scenes](ACTION.md#how-we-tested) we kept all 24 first attempts. Each of the six combinations per scene used the same two successive seeds. These are four selected examples from the comparison. The [orbit](ORBIT.md) comes from a separate test of two setups on three seeds.

**Can the next clip start?** Two independent AI reviewers looked at the six orbit takes and seven selected action sequences. One saw the 960×544 previews, the other the 1080p versions, in different random orders with the model names hidden. They agreed on going straight ahead in six cases and on holding for a closer look or a retake in six more. In 10 of 13 cases they chose the same one of the three options. Only the HD reviewer flagged the coloured grid in the original [Whiteout](ACTION.md#whiteout). The download includes the repair.

This small visual check varied both reviewer and resolution. It did not score sound, measure the accuracy of either reviewer or test whether an early retake improves a whole film. We use stage 1 for the creative decision and still inspect the HD master for technical faults.

# v0.4.3 · A short duel and the choice of model

We ran these comparisons on one RTX 5090 with the development workflow. These are small directing tests. We kept the first takes and compared the stage 2 results at 1080p. A preference can include a take with a continuity error.

**One clip, two locations.** In a courtyard and a training hall, we tried two sets of directions with and without the same pair of combat LoRAs. Three seeds per location gave six groups of four clips, each 226 frames long at 24 fps. In all six groups, blind reviewers preferred a take with two distinct exchanges and a reaction close-up over a single exchange given the same time. Three winners used the LoRAs and three did not. The action, camera and pacing changed together. A shorter single exchange remains a reasonable choice.

**A second pass in the courtyard.** We removed an ambiguous countercut and matched the door to the opening picture. With the cut times held at 3.3 and 5 seconds, Hybrid led once with extra time windows for the moves and once with just the order of the moves. On the timed version, adding both combat LoRAs ranked lower on both seeds. Switching from Hybrid to Singularity V3 won once and lost once. The director preferred the [Hybrid example](FIGHT_EXAMPLE.md) in the selected comparison. That viewing used a take from the second seed.

**Other scenes.** In a separate sword fight and a stage dialogue, reviewers preferred V3 on both seeds per scene. It gave a hesitant fighter a counterattack and brought more life to the conversation. The sword contact was still hard to read. In a three-person scene V3 repeated a line on one seed.

**Acting and likeness.** For four dialogue scenes with turns and close-ups, we compared Hybrid and Singularity V3 on two matched seeds each. We used the same pictures and voice references within each pair and kept each model in both stages. Independent GPT reviewers saw sequences of frames with the model names hidden and heard the audio separately. They preferred V3 for acting in six of eight pairs and Hybrid for portrait likeness in six of eight. One of those Hybrid takes lost its background. We saw no clear change of identity during a turn. A face could stay consistent throughout the take yet resemble the portrait less closely from the start. The director found some V3 reactions exaggerated and approaches too fast.

**Longer motion.** In two 45-second comparisons of the same stylized battle, V3 had more impact. It could also invent attacks. Each 45-second chain used one model throughout. We did not test a switch to V3 just for the fighting in that sequence.

**Hidden state.** In a separate door test, all twelve continuations started from the same Hybrid close-up. The prompt specified the bolt’s state and whether the door should open or hold. Three models, two seeds and two starting states produced twelve correct outcomes. None showed every step of the bolt mechanism convincingly. That is why the [continuity example](NEW_FILM.md#check-continuity) asks what the viewer sees when the bolt first comes back into view.

# v0.4.2 · Action across cuts

We ran the public review command on rendered footage and tested the CLI with simulated renders. The production tests used the development runner on an RTX 5090. In a stage 1 sequence, both people reached a shutter in the first clip. We removed a planned approach, continued from the hand actually touching the shutter and tested the return to a visible staircase. A moving camera revealed an extra staircase on the first attempt. Changing both the camera move and the runners' route description with the same seed and duration kept the original stairs in view. The approved sequence ran for 22.875 seconds. The abrupt change in generated sound at the first join remained audible.

For a separate visual check we cut between two actions. A reviewer who did not know which versions had been altered identified both a repeated approach and a repeated event in the other room, and accepted the version that let both actions advance. These are individual examples. The tool selects frames. It cannot tell whether a person arrived or why they turned around. No new GPU test of Fast, refinement or 4K was part of this change.

# v0.4.1 · Scene retries

A real eight-minute Quality preview with 45 shots was rebuilt after replacing two shots in scene three. All 43 other takes stayed in place. The stage 2 handoff for that film was checked in a dry run.

We also ran the public CLI with six synthetic clips. We measured all 576 frames and the sound in the rebuilt preview. Only the two shots of scene two changed. Quick HD was exported before and after the retry. Separate tests exercised interruption, a rejected replacement, the three-take limit, dependent voices and pictures, reordered shots, reopened findings and a soundtrack tied to the previous preview.

On Windows the 53 package tests and 150 tests in `tools` passed with both FFmpeg 7.1 and 8.1. The checks use `python -m unittest discover` and `python -m unittest discover -s tools`. The two FFmpeg versions were tested on the same machine.

# v0.4.0 · First film and optional finishes

## The eight-second trial

[The First Trip](HARDWARE.md#3-the-short-trial) uses two 124-frame clips with 56 frames of overlap. The example has 192 frames at 24 fps. These timings come from the selected takes on one Windows computer with an RTX 5090 and all models installed.

| Operation | Measured time | What the clock covers |
|---|---:|---|
| Stage 1 at 960×544 | 50.81 + 64.97 s | Opening and continuation |
| Ordinary preview | 0.90 s | Assembly in the timing run |
| Joint picture decode and export | 19.56 s | Both clips decoded together for the selected scene |
| Quick HD at 1920×1080 | 3.435 s | CPU export of that scene |

The timing run took about 2 min 16 s through joint decoding and export, including the ordinary preview. The [trial commands](HARDWARE.md#3-the-short-trial) now schedule the joint decode before preview assembly. Setup, review, other attempts and Quick HD are outside that total. The [render estimate](HARDWARE.md#estimate-a-film) uses only the first row. We measured this version at 960×544 only.

The boatbuilder's first line supplies the voice sample for his reply. She finishes speaking at about 3.58 s. Both are visible again at 3.96 s and he smiles before the join at 5.17 s. The camera cuts in to him at 5.42 s and his reply starts at about 5.83 s. All three lines are audible. The room tone shifts slightly and a door hinge changes position in his close-up. The Quick HD copy has the same 192 frames and all 376 AAC packets match the original audio.

## Package checks

On Windows, 53 tests in the main folder and 111 in `tools` passed using `python -m unittest discover` and `python -m unittest discover -s tools`. The tests cover the two stage 1 sizes, the voice sample, joint picture and original sound, the automatic Quick HD export and recovery after an export failure. The graphics card is not used in those tests.

A separate replay compared both clip graphs, the joint decode graph and the merged latent with the actual 960×544 run. Starting from the saved renderer outputs, the packaged commands reproduced both downloadable files byte for byte. The replay checks assembly and export. A fresh model run can differ.

## The tea scene

This was an earlier trial with different dialogue and longer clips. The following measurements and review describe that run on a Windows computer with an RTX 5090 and all models installed. The two clips share 56 frames. The film lasts 430 frames at 24 fps (17.92 seconds).

| Operation | Measured time | What the clock covers |
|---|---:|---|
| Stage 1 at 864×480 | 87.0 + 78.7 s | Two jobs as timed by the runner |
| Stage 1 film | 1.5 s | Assembly |
| Quick HD at 1920×1080 | 7.0 s | Optional CPU export with the same AAC packets |
| Stage 2 at 1920×1080 | 102.8 + 152.1 + 49.6 s | ComfyUI execution of two refinements and one joint decode |
| Master | 7.3 s | Assembly |

The controller stopped during the first refinement. The server finished it. After checking the queue and the stopped controller, the runner recovered that same submission. The 290.6 s recorded by the runner for this job include the pause. The stage 2 row therefore reports server times only. Installation, approvals and reviews are extra. We also verified that exporting Quick HD leaves the stage 1 takes available for stage 2.

We checked picture and sound in all three files. The room tone drops at 10.1 seconds and the four lines remain intelligible. The master is louder. Quick HD crops a narrow edge to preserve proportions. Stage 2 resolves more detail in the faces and clothing. See the close-up at 15 seconds.

The earlier time report gave 30 minutes for 22 takes at this size and 44 minutes with ten more attempts. The estimate rises to about two hours to reach the first film if planning, pictures and reviews take as long as in [one previous project](PERFORMANCE.md). Larger frames, stage 2 and other computers need their own measurements.

## Experimental Fast

The [INT8 variants](PI_H3.md#experimental-rtx-30-and-40) are opt-in. Actual SM86 and SM89 kernels, drivers and memory use on RTX 30 and 40 hardware remain untested. The regular trial measures Quality stage 1 only.

# v0.3.6: other graphics cards · 16 December 2026

The runner no longer refuses AMD, Intel and Apple graphics. No recipe, film rule or check changes, and an NVIDIA card gets the same graphs as before.

- **Automatic tests (no graphics card):** 53 in the main folder and 73 in `tools`, all passing on Windows and on Ubuntu 24.04. The new one covers which devices are let through, that an NVIDIA card without its driver tools still stops, the attention that ComfyUI replaces, and the list of connections that macOS hides.
- **Renders on the RTX 5090 that pretend to be another computer,** with [times](OTHER_HARDWARE.md#what-we-tested): a Radeon by name and without `nvidia-smi`, a card without the fast kernels in stages 1 and 2, and the runner under Linux.
- **Whisper** wrote down the same lines for the two-clip film with and without the fast kernels, apart from one word in a sentence that was cut short in both.

Not checked: a real AMD, Intel or Apple device, ComfyUI on Linux or macOS, stage 3, and limited memory together with missing kernels.

# v0.3.5: smaller computers, local LLMs and newcomers · 16 December 2026

No recipe, film rule or check changes.

- **Automatic tests (no graphics card):** 53 in the main folder (`python -m unittest discover`) and 72 in `tools` (`python -m unittest discover -s tools`), all passing. Five are new: the smaller text encoder in the runner and in `setup_models.py`, the commands of the short trial, the decode that asks ComfyUI to let go of its models when RAM is short, and the local LLM that may share the card. The messages for a full graphics card and full RAM are covered too. The new code was altered in 28 single steps, and a test failed every time.
- **Limited memory.** On 15 and 16 December 2026 the public runner and its standard files ran on the RTX 5090 while other programs held part of the memory. When ComfyUI started, 5.6, 10.1, 14.1 or 22.1 GiB of VRAM were free (a card with 8, 12, 16 or 24 GB), and about 10.5 or 24 GiB of RAM (a computer with 16 or 32 GB). [The times, also of the runs that got stuck](HARDWARE.md#7-what-we-measured), and [1080p](HARDWARE.md#1080p-on-a-smaller-card). The runs with 243 frames in stage 2 and the 345-frame run on 8 GB used the small text encoder, the others the standard one.
- **Joins.** In the two-clip chains the picture changes at the join by the same small amount with and without the limits (4.15 and 4.16 of 255, averaged over all pixels). No step is visible in the frames around it.
- **The v0.3.5 trial** was run as documented for that version, at 8 GB of VRAM and 16 GB of RAM. Both clips and the joined film came out. Whisper wrote down all four spoken lines word for word.
- **Pictures** at the same limit: an empty room with Krea 2 in 27 seconds, a scene opening from five references with H3-Image in 49 seconds.
- **1080p decode.** After refining two clips of 158 frames with 14.1 GiB of VRAM and 24 GiB of RAM free at the start, the old runner refused the joint decode, which needs 12.6 GB of free RAM. With the change the same run went through to the finished 1080p film without a restart. After a restart and `next` the decode also worked for two clips of 124 frames (a 12 GB card) and of 243 frames (24 GB).
- **A local LLM on the same card.** Qwen3.8-27B (Q4_K_M with vision, 64,000 tokens of context) stayed loaded in llama.cpp on the RTX 5090 while the short trial ran. The runner first refused to render and named the program, as it should. After `setup --llm-server` both clips and the joined film came out, 81 and 74 seconds per clip. The LLM answered within two seconds after each clip.
- **Taking turns on 24 GB.** With 8 GB of our card blocked, llama.cpp unloaded the same model after five idle seconds. Without waiting, a clip that started two seconds after the LLM's last word took 247 seconds: for three seconds both were on the card, and from then on the render ran at a fraction of its speed. With `--llm-sleeps` the two clips took 72 and 70 seconds, and the LLM came back after each one. A repeat with the final version of this release took 72 and 71 seconds.
- **A local LLM as the agent.** The same model with 128,000 tokens of context got the first request from [Local LLM](LOCAL_LLM.md#what-to-say) through Pi, the folder of the running ComfyUI and the note that nobody would answer. It did the whole short trial alone in eight minutes: setup, both clips (77 and 78 seconds), a look at pictures from them, the join, the joined film and a report. The report claimed 36 checked pictures; it had opened 15. An earlier attempt was stopped because ffmpeg found no fonts in our isolated test environment.
- **A stopped command.** `next` was ended by force 15 seconds into a render. The next call named the lock file. With that file moved away, `next` waited for the same clip and fetched it, without a second job.
- **Fresh agents.** Agents that had never seen the project read these pages and answered six users: a laptop with 8 GB, an RTX 3060 with 12 GB, a MacBook Air, two people who had never made an AI video (a MacBook Air and an RTX 4060), and someone with an RTX 3090 and nothing but a local LLM. With the pages of v0.3.4, Opus 5.5 advised the laptop owner against installing anything for now. With these pages, Opus 5.5 and GPT-6.3 Astra say it is worth trying, name the seven files with their sizes, ask which country the user is in, offer ways to get pictures without a subscription and start with the short trial. They told the newcomer with the MacBook to start in the browser and offered to write the story and the prompts, and they told the RTX 3090 owner that a 27B model and the video model don't fit on the card together. They only answered; they installed and rendered nothing.
- **Second opinions:** Codex (GPT-6.3 Astra) and a second Claude agent (Opus 5.5) read the changed code and pages before the release. What they found was checked and corrected.
- **Links:** no broken link or anchor between the pages that wasn't already there in v0.3.4. All new outside addresses answer.

Not checked: a real smaller card, a whole film with limited memory, a whole film made by a local LLM with this version, Ollama, LM Studio, OpenCode and Codex with a local model, two graphics cards, a rented card, h3.c, stage 3 with limited memory, AMD, Intel, Linux and macOS. Only the amount of memory was limited, and ComfyUI still saw the full RAM of our computer on paper. No run ended in a CUDA error, so the new message is proven by tests only. The small text encoder was not downloaded with the new option, and FLUX.2 klein 4B was not tried.

# v0.3.4: earlier warnings and a rounder first start · 13 December 2026

No recipe, rule or film check changes.

- **Automatic tests (no graphics card):** 52 in the main folder (`python -m unittest discover`) and 68 in `tools` (`python -m unittest discover -s tools`), all passing. Nine are new: a missing NumPy, the nine-picture limit, the credit on the stage 1 film, FFmpeg's ability to draw it, the 4K warning, the GPU guard messages, the memory warnings of `check`, the transcript check of the pause tool, and the commands for one clip. Each new check was undone or altered once, in 53 single steps, and its test then failed every time.
- **Credit on a stage 1 film:** the runner assembled a stage 1 film from two synthetic clips with real FFmpeg: 192 frames at 960×544 with sound, and the credit on exactly the last 48 frames. The runner's FFmpeg probe passes on the same computer.
- **Model sources:** size and SHA-256 of all 17 model files compared with what the publishers' servers report. All match. The 7 files in `docs/model_sources.json` are among the 17 in `tools/rezepte/weights.json`.

Not checked: any render, a fresh installation, another graphics card or operating system, the new warnings against a running ComfyUI, and how the film at the top of the README displays on GitHub.

# v0.3.0: three stages and the new 4K path · 9 December 2026

What was checked before this release:

- **Automatic tests (no graphics card):** 51 in the main folder and 51 in `tools`, all passing. They cover stopping at stage 1 and continuing, going straight to 4K, raising and lowering the target, retries, failed steps, old v0.2.0 projects and the 4K frame arithmetic. They use stand-ins for ComfyUI.
- **Same jobs as the test film:** the public version builds the same ComfyUI job as the test film for all 70 jobs compared (every clip of stages 1 and 2, every scene, every 4K refinement), apart from file names.
- **Stage 1 → 2 → 3 on an RTX 5090:** the first two clips of the test film (18 seconds) went through all three stages with the public commands. Stage 1 reused the test film's clips. Stage 2 took about 6 minutes and came out almost the same as before (correlation 0.9995 or better). Stage 3 took 12 minutes and gave 430 frames at 3840×2160 with no visible step at the joins.
- **Same 4K refinement as the lab:** one clip refined with the public version is identical to the lab's, bit for bit.
- **4K assembly:** one 41-second scene, put together again from the lab's pieces, matches the lab's film apart from compression (42 dB).

Not checked: a complete film with the public version, a fresh installation, other graphics cards, `uhd_window` 90, other languages than German, and a film made by a local model.

# Fast planning recommendation and optional PMD · 8 December 2026

The public default remains free pi-H3 DWD. Recommend at most three consecutive clips per scene/chain, then a motivated cut and new reviewed opening. This is roughly 3×15s; at the current maximum raw length with default trimming the total is 42.75s. Long seamless chains remain unresolved, and the short drift test does not validate every duration or story. This is a planning recommendation; runtime warning/limits and review gates are unchanged. [Details and PMD time calculation](PI_H3.md).

For this test, a separate Fast backend was used with Motion Context 0.9.1, OBVPM-Core 0.2.20 and Timeline 0.6.0. The initial two-clip test exposed a state/ancestor-folder defect in the optional PMD runner and is not evidence of correct state isolation. The prepared PMD-only fix branches all accepted ancestor bundles and saved state before loading, waits for the provider file list and verifies both drift-state files.

The corrected proof reused its immutable first clip and newly rendered G2/G3 with two identity references: 124+102+102=328 visible frames, 1344×768, 24 fps, 13.667 seconds. Both continuations passed parent-copy hashes, full decode, six/nine ancestor files in the actual load folder, two state snapshots and unchanged accepted-parent hashes. Observed G2/G3 process walls were 68.05/83.52 seconds, including loading and CPU work. They are not a matched Standard comparison. **21 Fast/setup and seven portable-workbench CPU tests passed against the prepared public sources**, including rejected-branch isolation, missing/changed ancestors, resume and delayed file-list visibility. No new GPU rejected-take matrix, full listening acceptance or long-chain quality result is claimed. No provider source, schema or presets are distributed. [Route limits and time calculation](PI_H3.md).

# Quality S2 and production-time transparency · 8 December 2026

The public Quality graphs already use LBH upscale and ComfyUI's `LTXVConcatAVLatent`; they do not require the paid historical `H3StageLatent` node. This clarification changes documentation only. [Setup](NEW_FILM.md#quality-s2-without-a-paid-extension).

The [performance reference](PERFORMANCE.md) separates historical private Quality/Fast timings from public-runner validation. The historical Quality median is about 5 h 47 min after the old pause adjustment, starting at registration. A separate GPT 6.1 Sol High pilot delivered 175.375 s of content in 4 h 39 min 22 s, or 4 h 49 min 31 s through final bookkeeping; the maintainer rated it 8/10 with a criticism of static body/hand acting. One pilot and three blind review-control points do not establish general quality equivalence or validate every removed pass. No whole-film median for the current public runner, general parallel scheduler or pi-H3-plus-S2 route is established by these observations. Existing technical GPU evidence below remains separate.

# Fast update · 8 December 2026

The prepared source adds identity RefMods, explicit setup choices, a non-blocking chain-length advisory and an optional PMD graph. The public default remains the free pi-H3 DWD path. This source update is separate from the archived v0.2.0 release ZIP.

- **Earlier Fast update: 71 public CPU tests passed:** 14 Fast/setup regressions, seven portable-workbench tests, 50 archived-recipe tests. Independent reviewers checked the graph wiring, documentation, inventory and PMD integration.
- **Two short GPU proofs through the prepared public runner:** with two character RefMods and without references, each124 raw →121 delivered frames,1344×768,24fps, stereo48kHz audio. Full decode and file hashes passed. Only seven allowed free node packs were loaded; no OBVPM modules. Contact sheets were inspected; this is a technical check, not complete motion/listening acceptance.
- Observed wall time41.40s with references and15.34s without. The first includes cold loading and the second uses a warm cache; **this is not a valid speed comparison**.
- Existing no-reference Fast/Stock4 graphs and Quality/UHD graph construction match the earlier version. Quality is not given PMD drift prevention.
- PMD's own graph matches the laboratory parameters, with local provider payload injection. The corrected G2/G3 technical proof and current CPU checks are described above. Rejected-take/restart handling remains CPU-validated rather than a new GPU retry matrix. No provider source, schema or presets are distributed. See [Fast routes and limitations](PI_H3.md).

These checks used the existing RTX5090 backend. Fresh installation, other hardware, reliable automatic ghost detection, pronunciation and general long-chain quality remain open.

# v0.2.0 production checks · 5 December 2026

Tests used an existing Windows RTX 5090 workstation and local ComfyUI 0.45.2 installations. The same graph builder, schedule and finishing functions run in the public project. No external node code or weights were copied. These short technical tests used existing images and prompts. They do not measure the whole agent workflow or validate a fresh backend installation.

| Path | Observed result |
|---|---|
| Quality | Two new 124-frame S1 clips, assembled preview, both S2 clips, joint AV latent decode and 192-frame 1080p master with S1 sound |
| Fast | Two linked two-step renders plus a separate stock four-step render, 363 visible frames, native audio, light matching, selective shimmer filter and 1344×768 master |
| Deno | 68 visible frames from an accepted S2 shot, 90 including context. Six tiles. 235.35 seconds in ComfyUI. 3840×2160 after crop. Copied master audio stream verified unchanged. An older 2D loader failed. The inventory now rejects that schema. |

The Fast guide matched an earlier generated guide pixel for pixel. The S2 window for Deno matched the earlier input file by hash. Full-film 4K, sustained motion, seams across multiple windows and tighter VRAM budgets remain unverified. No comparative quality or timing guarantee is implied. GPU tests exercised shared production functions. The approval state machine was tested separately on CPU. Guide checks, device checks and planning limits were strengthened after the tests.

From the root run `python tools/test_workbench.py` and `python -m unittest discover`. The first tests scheduling, bindings, UHD coverage, inventory, state and retry. The second covers earlier examples. The portable runner records reviewer attestations. It cannot supply an independent reviewer or guarantee equivalent film quality across different agents. Verify dialogue against the final audio, even after a clean technical report.

## Earlier releases

# Validation status

## v0.1.2: timing, planning and ambience

The existing ComfyUI 0.45.2 installation passed model and node checks for all 44 distinct public recipe graphs. CPU tests cover the cut-mark compiler, ambience bridge timing, exact assembly frames, recipe continuation and review gates. The S1 cut-timing measurement comes from two small development sets. Fresh GPU installation and an end-to-end public v0.1.2 render remain untested.

## v0.1.1: executable recipes and the three gates

All eight recipes plus MARKET completed their S1 chains from an extracted release package: **23 S1 stages**. K1, K2, K3 and K4 also completed full S2 chains and frame-exact film assembly; the first K6 S2 stage completed too (**11 S2 stages**). At the user's request, remaining S2 repetitions were omitted after these successful shared-path tests. They remain executable in the package, but are not claimed as freshly GPU-tested here.

| Case | S1 stages passed | S2 stages passed | Checked assembly | S1 / S2 wall seconds |
| --- | --- | --- | --- | --- |
| K1 | 2/2 | 2/2 | S2, 685 frames | 178.4 / 437.5 |
| K2 | 2/2 | 2/2 | S2, 685 frames | 184.9 / 609.3 |
| K3 | 3/3 | 3/3 | S2, 712 frames | 154.7 / 358.6 |
| K4 | 3/3 | 3/3 | S2, 729 frames | 163.4 / 365.2 |
| K6 | 3/3 | 1/3 | S1, 729 frames | 148.2 / 138.4 |
| K7 | 2/2 | 0/2 | S1, 685 frames | 177.9 / 0.0 |
| K8 | 2/2 | 0/2 | S1, 685 frames | 175.2 / 0.0 |
| K9 | 2/2 | 0/2 | S1, 685 frames | 181.1 / 0.0 |
| MARKET | 4/4 | 0/4 | S1, 1144 frames | 403.7 / 0.0 |

All 34 submitted render graphs exactly match the final packaged compiler. Each rendered video passed a complete video/audio decode. Each recipe's assembled S1 or S2 output passed its expected frame count and full decode; K4 includes the external dialogue prelap. The S1-only assemblies are technical preview checks, not new S2 examples. The gallery retains its previously selected S2 example videos.

All **43 CPU tests** passed from a fresh ZIP extraction in a directory containing spaces and an umlaut. They cover all 46 planned stage executions/dependencies, changed references and prompts, approval gates, timeouts/recovery state, retries and budgets, exact assembly frames/audio, and autonomous assessment integrity. `doctor.py --all --online` checked all 44 distinct case graphs after public-node adaptation: no missing node/model names or incompatible checked settings on the existing backend. Historical source graphs remain unchanged. [Recipe evidence](recipe_validation_v011.json) · [Packaged CPU evidence](package_cpu_validation_v011.json).

### Autonomous agent workflow check

The active agent inspected the newly rendered K1 test takes, recorded observations and end states, accepted four stages using the package's autonomous assessment commands, and assembled a **685-frame / 28.54-second S2 film** with S1 audio. This reused the technical test renders; it was **not** a fresh autonomous planning-to-render run. The shared render path was tested separately above.

The review used every 1 fps sample, exact seam/end frames and an existing local CPU Whisper/frame-analysis tool. That supplementary speech tool is not bundled. The intended dialogue is present in the transcript, with a possible added word. Cut timing differs from the prompts and the continuation ends slowly. Sampled frames and transcripts do not establish complete perceptual motion, voice quality or lip sync; these limitations are recorded rather than treated as a perfect result. [Agent review evidence](autonomous_validation_v011.json).

Gate 1's original first-clip S1/S2 runner has the separate baseline test below; image generation requires the user's configured image provider. Gate 2's dependencies, approval controls and complete recipe execution were tested. Gate 3's assessment/acceptance and assembly path was exercised by the active agent as described above; it is not a bundled independent director model. See [the three gates](GATES.md).

### What this does not establish

The existing Windows backend, RTX 5090 (32 GB VRAM) and 128 GB system RAM were used. This is not a clean foreign-machine GPU installation, lower-memory test, deterministic reproduction guarantee or controlled speed benchmark. Wall times include loading/polling and some CPU work ran concurrently. Model downloads, source revisions and hashes are documented separately; no model weights or upstream node code are bundled. A local or cloud agent still needs tools that can operate files/commands and inspect the media required by the task.

## Historical v0.1.0 baseline

- 20 CPU tests passed: real reference hashes, path confinement, missing nodes, renamed model paths, unsupported settings, busy queue, failed-render handling, model download/hash failures, overwrite refusal and public-node starter requirements.
- All 44 API graphs parse, their internal node links resolve and their image/audio loader inputs have packaged assets.
- Every recorded latent loader has a producer in the included graph inventory. This does not constitute a new GPU replay of those dependencies.
- All 35 input assets match their export SHA-256 values. The 31 public PNG inputs have no personal text metadata; embedded prompt metadata was removed from the Fantasy start-image copy without changing its pixels.
- Live read-only check of all 44 graphs against the existing workstation backend: no missing nodes, model filenames or checked required/enumerated settings. This archival schema check does not itself render or validate all chains.
- The eight S2 example videos were checked against their assembly hashes and decoded frame counts. Marketplace's English S2 export matches its validation hash. These are selected existing renders, not new replication results.
- Six speaking scene examples now have 23 English subtitle cues burned in; their decoded frame counts and audio packet payloads/timestamps match the original edits. Every cue and closing credit was visually inspected on QA stills. The two cases without German dialogue retain their original videos. Fantasy and marketplace also include English subtitles. A complete new listening review was not performed.
- Public text/JSON scanned for personal workstation identifiers, user directory paths and common credential patterns: no findings. This is a targeted check, not a claim that arbitrary data can safely be published.

## Remaining release limits

The source URLs, immutable revisions, target directories and hashes for all seven video-stack checkpoints are now documented. The six starter files total 52.6 GB. The helper verifies installed/downloaded bytes and preserves differing existing files. All seven local checkpoints were fully hashed and match; DMAD was verified in an external model directory.

A real fresh-machine **backend installation** is still untested: NVIDIA driver, CUDA/PyTorch wheels, ComfyUI dependency installation and lower-memory hardware may expose problems. Bulk internet download was not possible from the build environment (outbound Python networking was blocked); public source pages and published hashes were checked, and downloader failure paths were tested. Existing local files are not proof of a fresh download.

These baseline checks apply to v0.1.0, which only automated the first dialogue clip and did not include autonomous direction. v0.1.1 adds full recipes and bounded agent-directed operation as documented above. Image-generation installation remains separate.

## Complete starter run from the release package

The source ZIP was freshly extracted into a new directory containing a space and an umlaut. Its runner was launched from outside that directory with a new Python virtual environment, no pip and no inherited site-packages. The package uses its own five input images and unique new output prefixes. It successfully generated S1, loaded that newly saved latent for S2, and assembled the output with S1 audio.

- S1: **72.53 seconds**; S2: **184.03 seconds** wall time including polling.
- Output: **345 decoded frames, 14.375 seconds, 1952×1088, 24 fps**, H.264 video and stereo AAC audio.
- Full video/audio decode passed. Final video packet payloads/timestamps equal S2; final audio packet payloads/timestamps equal S1.
- Six visual spot-check frames inspected; this is a technical reproduction test, not a complete listening review or new creative acceptance.
- Hardware: RTX 5090, 32 GB VRAM, 128 GB system RAM. The existing backend was used; this is not a cold-start benchmark. Model hashing ran concurrently for part of the test.

The starter now depends on public ComfyUI, H3 Motion Context and LBH latent-upscale nodes only. Its S2 node 22 uses `LTXVConcatAVLatent` instead of the local timeline helper. [Machine-readable evidence](starter_validation.json) records runtime file hashes, tested ZIP hash, timings and output hash. Later documentation/gallery packaging changes do not alter those tested runner/graph files.

## Example gallery

All eight scene cases plus marketplace have newly rendered input/workflow overviews; Fantasy keeps its existing making-of. All nine new images were visually inspected, with automated image-loading and overflow checks. Each example opens with its video and overview, then links down to archived graph/settings copies and full-resolution references. Copy hashes and local Markdown/image links are checked during packaging. Videos retain their previously validated bytes; only their package paths changed.
