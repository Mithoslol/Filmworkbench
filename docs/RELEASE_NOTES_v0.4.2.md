# Filmworkbench 0.4.2 · Keep the action moving across cuts

A woman reaches her mother in a wide shot. The close-up begins with her catching her breath. If she takes the same last steps again, a technically clean cut still breaks the scene.

## What changes

- **Plan the earliest arrival.** Action in one place can turn into a journey and back within the same shot. Check how much ground each character can cover, including in close-up. Allow room for hazards and establish the way out.
- **Carry the actual result forward.** For stage 1 and Fast takes, `status` and `run` show the preceding review. The reviewer can mark a useful view with `accept --wide`. The optional [continuity sheet](NEW_FILM.md#check-continuity) shows the previous ending, the current action and pairs around possible cuts. Review the original if the samples are ambiguous.
- **Change the remaining plan.** If the character already arrived, [drop the redundant approach](NEW_FILM.md#change-the-remaining-action). If the filmed action itself repeats or a new stairway appears, [retake the affected part](NEW_FILM.md#retake-part-of-a-scene). Check what later scenes depend on.
- **Watch the whole story.** A deliberate reversal, a return after time away or a camera move revealing something new can all be right. Look for an explanation in the story and track consequences in each strand.

These are refinements to the [five checks](FILM_RULES.md#6-the-five-checks-must). Existing projects can continue without frame marks. The sheet uses OpenCV locally. The agent can still review the original footage without it. No automatic cuts, new generation models or additional rendering stages are required.

## Evidence and limits

A stage 1 test caught a second staircase even though the entire shot was continuous. The corrected view retained one stairway. A separate blind check distinguished the advancing version of two intercut actions from two versions with deliberate repetitions. [What we tested](VALIDATION.md) includes the remaining sound issue. The tool cannot infer distance, identity or intent from similar frames.
