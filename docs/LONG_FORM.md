# Long films and recurring characters

For films over about four minutes and series of any episode length, these suggestions fit the [five existing checks](FILM_RULES.md#6-the-five-checks-must). They add no approval step. We have [tested a scene repair in an eight-minute preview](VALIDATION.md#v041--scene-retries). A feature film and continuity across a series remain untested.

## One project per film or episode

In `plan.md`, give each act a goal and a turn the audience can see. A few minutes per act is a starting point. Each act can span several scenes. Check the [length limits per scene](STAGES.md#planning-numbers) and allow disk space for takes and latents.

Budget for assembly and sound as well. Assembly in batches needs space for the intermediate picture and uncompressed audio. Keep the `.parts` folders beside assembled files for their source records. The [score](MUSIC.md) currently holds several full-length tracks in memory. Confirm that resources and review time fit before promising a feature-length delivery.

Approve the plan once. Leave `plan.md` unchanged. The project check reads the inputs for all planned scenes. Prepare those files, then adjust upcoming prompts and pictures in `production.json` as the story unfolds. For a change to the remaining clip sequence, keep surviving clip IDs and [record the change with `replan`](NEW_FILM.md#change-the-remaining-action).

## Continue in a new chat

Keep a short handover in `corrections.md`. Update it as takes are accepted or replaced. Record only what matters later, including what the audience and each character actually learned.

> Act 1, `s1-3-4`, frame 89. Anna opens the watch. Use `watch_open_v2.png` in the next scene. The audience sees her name inside. She was meant to read it aloud but stays silent. Ben still thinks the watch is his. In act 2, how will he learn the truth?

With the same agent family and access to the project, run `python tools/workbench.py status projects/watch` using the actual project path. Read the plan and handover. Check the next job, outstanding issues and last accepted take. For a returning storyline, [look back at its own last clear view](NEW_FILM.md#check-continuity).

Before starting the next act, compare the planned opening with the last accepted take. Once the new take exists, watch and listen across the cut. Has anyone learned something too soon? Which questions are deliberately open? Does the next scene repeat the same conflict? Resolve faults that affect later action before building on them. Log local issues as usual. Keep references fixed within a chain and [update them for each new start](FILM_RULES.md#places-and-changes-that-must-add-up-must-stages-1-to-3).

In [check 5](NEW_FILM.md#review-the-stage-1-film), ask the fresh reviewer to retell the film before seeing the plan or handover. Use `preview`, or `master` in the older pi-H3 mode. If it exceeds the viewing limit, provide successive sections in order and keep the reviewer’s own account between sections. Compare it with what viewers need to understand. Report any gaps in coverage.

## Bring a character back

Keep a short `SERIES.md` beside the episode folders. After each finished episode, update the established facts, open threads and filenames for returning characters and places. At the start of the next episode, read it and compare returning faces and voices against the originals.

Copy the current portraits, full-body pictures, room views, prop versions and voice samples with their source records into the next episode’s folder. Keep earlier versions intact. [Bind the existing voice](FILM_RULES.md#one-voice-per-person-must-stages-1-to-3) from the character’s first line and keep it for later dialogue. Cut a fresh sample only for a new speaker. The older pi-H3 mode cannot use voice samples. An imported voice or a picture with its own source history can [widen a retake](NEW_FILM.md#retake-part-of-a-scene) to later scenes.
