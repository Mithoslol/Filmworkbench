# Filmworkbench 0.4.1 · Retake a scene and keep later scenes

A hand moves too soon in the fourth clip of a five-clip scene. You spot it while watching the complete film. In a standard [Quality preview](NEW_FILM.md#4-clips-stage-1), Filmworkbench now retries clips four and five by default and keeps the accepted takes in later scenes when they are independent. Clip five follows the movement in clip four, so both need a new take.

## How to use it

Tell your agent where the problem is and what should change. For example, “At 2:20 she reaches for the door before he finishes speaking. Have her wait for his reply. Check the cut into the next scene.”

1. **Check what depends on the shot.** Look for a voice sample taken from it, a picture copied from it or a later scene that relies on the action. Filmworkbench checks the recorded sources and file hashes. Your agent still needs to check what the pictures show and how the story continues.
2. **Retry before editing.** Start with the first affected clip. For a scene retry, change only the prompt or seed of the replacement shots. Keep their duration, position, reference pictures, voices and dialogue roles. Check which clips the runner sets aside.
3. **Watch the rebuilt preview.** Check both ends of the scene, later references, dialogue, pauses and sound. Verify earlier audio repairs and cuts against the new timing before using them again.

Scene retries apply to a completed stage 1 film before refinement. If a replacement supplies a voice used elsewhere or an input’s origin is uncertain, the runner can switch to a wider retry. Use [`--full-retry`](NEW_FILM.md#retake-part-of-a-scene) when a later scene relies on the action or timing. The [eight-second trial](HARDWARE.md#3-the-short-trial), [Fast](FAST.md) and later rendering stages keep their existing workflows.

## What we tested

In an eight-minute Quality film with 45 clips, we retook the last two clips of scene three and rebuilt the preview. The previous workflow would have set aside 32 clips. We kept all 30 clips in the six later scenes. This test covered a stage 1 preview. We checked the handoff to stage 2 in a dry run.

## Other changes since 0.4.0

- **Planning and review.** Compare [scene openings](FILM_RULES.md#scene-openings-in-check-1) together during planning. After a fresh reviewer watches the film and judges its pauses, compare their first impressions with the intended effect of each scene.
- **Project history.** The runner records [changes to remaining shots](NEW_FILM.md#change-the-remaining-action), protects approved voice and image settings and carries open findings through to [delivery](NEW_FILM.md#6-deliver). Use `status` to see what still needs attention.
- **Frame rate.** Trimmed Fast and PMD clips keep 24 fps with FFmpeg 7.1. Thanks to [chaoszero6](https://github.com/chaoszero6) for the fix.
- **Windows credits.** The credit filter uses the system Arial font when available. This fixes a crash we reproduced with FFmpeg 8.1 while assembling clips.
