# Leave room for the dodge

An example for a short action passage in [Film rules](FILM_RULES.md). The audience should see how a courier uses a machine's missed blow to get onto a bridge. The same staging works as a drawing brief or a plan for a live-action look. The English prompt below is a new illustration of the method. It has no supplied images or measured success rate.

## Work back from the result

**The result.** The courier runs up the very arm that nearly hit her. A close-up of a foot on steel alone would leave us guessing which arm she landed on.

**The opening.** A wide side view from the river. The machine is bolted to a bridge on the left. Its single raised fist hangs above the courier. Leave clear stone to her right. Keep the whole forearm in view, with a red stripe along it to identify it after the cut. Reject an opening that already shows the impact.

**The turn.** Hold the wide view through the dodge. Cut close only when the fist has landed, then go wide enough to see the new path. Keep the same screen direction and bridge pier. Her reversal from right to left happens on screen.

## One start, three shots

This **Quality** example starts a scene with one opening picture as `image`. This example uses four separate pictures in `refs`, in order. Supply a portrait and a full figure of the courier, the machine in its raised state, then an empty side view of the bridge and quay. The guide is separate. The cut times belong in the prompt. None of the four references starts a later shot.

Try 226 frames at 24 fps (about 9.4 seconds) for this silent action with sound effects. Write the motion that matters and let the performer choose the footwork.

```text
subject_definitions:
<Subject 1> is an adult courier in a yellow jacket and black boots, shown in <Picture 1> and <Picture 2>.
<Subject 2> is the single bronze guard arm in <Picture 3>. Its broad flat fist has a red stripe extending up the forearm to the shoulder pivot on the bridge.
<Subject 3> is the riverside quay in <Picture 4>. From the river, the bridge pier is on the left and the clear stone apron extends to the right.
The supplied opening guide image is the first frame of [Shot 1].

summary:
[keyframe completion + reference generation] A courier dodges a mechanical fist and uses the grounded arm as a ramp to the bridge.

retention_analysis:
<Subject 1>: fully_preserved - yellow jacket, black boots and face.
<Subject 2>: fully_preserved - one arm with a red stripe, pivot fixed on the left.
<Subject 3>: fully_preserved - grey quay, bridge pier on the left, open ground on the right, blue evening light.

detailed_description:
[Shot 1] Wide fixed side view from the river in blue evening light. The bridge pier stands on the left. As the raised fist of <Subject 2> drops, <Subject 1> springs clear to screen right. The fist slams down once onto the stone she just left. The arm now slopes up to the bridge on the left. She pivots back toward the grounded fist.
[Shot 2] At 00:03.750, cut closer from the same side. The bridge pier stays soft on the left in blue evening light. Dust rises from the planted fist of <Subject 2>. <Subject 1> leaps in from the right and her black boot lands squarely across the red stripe. The fist stays planted.
[Shot 3] At 00:05.500, cut back to the wide river view in exactly the same framing as the first shot. The bridge pier is on the left in blue evening light. Already on the fist of <Subject 2>, <Subject 1> runs up the sloping forearm toward screen left and steps onto the bridge beside the pivot. The fist remains on the quay below.

overall_soundscape:
Gears whine, one heavy stone impact as the fist lands, a boot rings on bronze, fast metallic footfalls turn to hollow wooden steps on the bridge. No speech.

non_diegetic_music: N/A
```

For **[Fast](FAST.md)** keep the numbered shots and use plain cuts without clock times, such as `[Shot 2] Cut closer from the same side.` The opening picture is optional. If you omit it, remove the guide sentence and the `keyframe completion` tag, and describe the raised fist, the courier beneath it and the clear ground to her right in the first shot. Check the first wide shot against the empty view.

## When a storyboard helps

If the only uncertainty is the view of the boot, sketch that angle. For several difficult changes, try a short row of panels and read it left to right. Check the direction, the stripe and the cause of each move before rendering. Use the row for planning. For the standard runner, select a single opening and individual references. Add a matching view only if an essential angle needs it, keeping the required room views and the nine-picture limit. A grid in the opening risks putting the grid itself on screen.

For a continuation, carry the movement across the join using the normal chain. Keep the critical contact clear of the overlap. In Quality, follow the accepted clip. In Fast, plan the connected clips together and check the whole scene. Never replay the approach just to introduce a new clip.

## Decide at normal speed

- **Can we see the miss?** If the impact hides the dodge, go back to the opening or the staging. A louder thud cannot show who got clear.
- **Does the boot land twice?** If the wide shot repeats the landing, start it farther up the arm in the prompt. A separate edit using existing takes is worth comparing only if it fixes a visible problem at a matching cut. Keep it separate from the accepted chain. A new accepted take goes through the usual retry and continuity checks.
- **Does a hold help?** The pause between impact and the first footfall might be the instant we realize she has a way out. Watch with sound before shortening it. Keep the original if the gain is unclear. The [pause tool](FILM_RULES.md#pauses-in-check-5) only shortens an approved gap at an existing hard cut.

The same choice comes up at a kitchen table. For good news, let a smile begin on the last word and carry it into the reply. If the scene turns on whether the listener will forgive someone, that same smile could give away the answer. Let the silence stand until we can read the decision.
