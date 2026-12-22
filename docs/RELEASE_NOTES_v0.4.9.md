# Filmworkbench 0.4.9 · Less waiting in stage 2

**One decode per scene.** Stage 2 used to turn every clip into a 1080p video and then decode the whole scene again for the master. New Quality films at the default size skip those single videos. In seven paired runs on an RTX 5090, refining took 23% less time. A [failed decode](NEW_FILM.md#one-decode-per-scene) can still fall back to single clips, which now come from the saved latents.

**Fresh eyes after a correction.** Each clip is checked by someone who didn't build it. After a correction in stage 1, the runner reminds the agent to have a new reviewer watch the new film without the plan. The [last check before stage 2](FILM_RULES.md#6-the-five-checks-must) also names unclear sounds and music nobody planned.

**Safer decodes and copies.** A decode that is still running in ComfyUI no longer counts as failed. If copying a finished clip out of ComfyUI is interrupted, the next command completes it. If a different file is already there, the runner stops.

Films you have already started keep their settings and accepted clips.

[What we tested](VALIDATION.md) includes the seven paired runs and one short scene from preview to master. We haven't yet finished a whole film with the new default.
