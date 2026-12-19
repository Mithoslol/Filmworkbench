# A courtyard duel in one clip

Sera blocks a high cut. As the blades separate, she sees the point drop. Now we know why she steps aside when the next thrust comes in low.

That glance gives the close-up a job. It tells us what Sera has worked out before we see her use it. If the scene only needs one blow, let the shot end on its consequence. A single exchange stretched over nine seconds can turn into a very long retreat.

## Stage the exchange

| View | What we need to see | What to check on the return |
|---|---|---|
| Both fighters in profile | The descending blade stops against the raised sword. Sera pushes it away. Both points separate. | Where did their feet stop? How much open ground lies between them and the fountain? |
| Sera’s face | One breath. Her eyes follow the other point down. | She still looks left. The arcade belongs behind her. |
| Back to the same wide view | The dark point is already low. Sera steps off the line and beats the thrust into the wet stone. Her opponent plants his foot and recovers. | Can you follow both weapons through the parry? Does the sound line up with what they touch? |

When reviewing a film or comparing takes, watch the return at normal speed and inspect the frames around contact if the clash is hard to read. A convincing ring can hide a missing blade. A close-up of crossed swords can also move the fight halfway across the courtyard. Keep the point of contact in the wide shot when the audience needs to see how the defence works.

## Use the prompt with your own pictures

This is a directing example for a standalone clip. The test used **Hybrid without combat LoRAs**, 226 frames at 24 fps. Stage 1 used seed `1211002` at 960×544. Stage 2 used seed `1211502`, a 2× latent upscale and two refinement steps. We reviewed the 1080p crop with the original sound. The script below describes the intended action. H3 can still lose a blade or add an attack.

The separate opening `image` shows both fighters in guard on the near side of the fountain, grey on the left and red on the right, with room for a step between them. The palace doors are closed. For this [one clip](NEW_FILM.md#one-clip) the opponent’s face was hidden and there were no separate weapon pictures. These were the four `refs` in the test.

1. Sera’s portrait
2. Sera in full costume, head to toe
3. The hooded opponent, head to toe
4. The empty courtyard seen from the south

For a full film, follow the [picture guidance](IMAGES.md) for portraits, full figures, locations and props. Match each `<Picture n>` to its position in your own [list of references](NEW_FILM.md#2-plan). The opening image sits outside that list.

The prompt asks for cuts at 3.3 and 5 seconds. The actual cuts in this take came at about 3.58 and 5.08 seconds. For a first draft, keep the cut times and describe the moves in order. Add narrower windows if you need to separate events. In our [two timing comparisons](VALIDATION.md#v043--a-short-duel-and-the-choice-of-model), each approach led once.

```text
subject_definitions:
<Subject 1> is Sera, the fictional captain of the guard, a tall woman in her mid-thirties with a long black braid, wearing dark red leather armour with plain steel shoulder plates, black trousers and black boots, shown in <Picture 1> and <Picture 2>; only her person and outfit are taken from these pictures.
<Subject 2> is the Grey One, a fictional intruder, a very tall thin figure wrapped in a floor-length ash-grey hooded cloak, the face completely hidden in the black shadow of the deep hood, with grey gloves, shown in <Picture 3>; only his figure and outfit are taken from this picture.
<Subject 3> is the inner courtyard of a grey stone castle seen from its south side looking north: wet dark flagstones; the round stone fountain with the bronze heron statue in the middle, the wide palace steps and the tall dark double door behind it, the arcade of pointed arches along the right side and the plain high wall with the small iron-bound door along the left side, shown in <Picture 4>. In this scene the tall dark double door at the top of the palace steps stays shut.
Sera holds exactly one bright steel longsword in both hands. The Grey One holds exactly one long dark iron sword in both hands.
The supplied opening guide image is the first frame of [Shot 1].

summary:
[keyframe completion + reference generation] A descending cut meets a high block. Sera knocks the blade away, draws breath, then parries a second, low attack. Her opponent yields two steps and recovers his guard.

retention_analysis:
<Subject 1> (appears throughout): fully_preserved - face, long black braid, dark red leather armour with steel shoulder plates, black trousers and black boots stay the same; she holds her bright steel longsword in both hands.
<Subject 2> (appears in shots 1 and 3): fully_preserved - the floor-length ash-grey hooded cloak, the face hidden in the black shadow of the hood and the grey gloves stay the same; he holds the long dark iron sword.
<Subject 3> (appears throughout): fully_preserved - the round fountain with the bronze heron in the middle, the wide palace steps and the tall dark double door with both wings shut on the north side, the arcade of pointed arches on the east side, the plain high wall on the west side and the wet dark flagstones stay fixed; cold overcast daylight after rain.
There are exactly two swords. The fight takes place on the open flagstones in front of the fountain. Seen from the south, the Grey One is on the left of the frame and Sera on the right of the frame, the fountain behind them.

detailed_description:
The target video uses a photorealistic live-action cinematic action style, dark fantasy, cold overcast daylight after rain, wet stone reflecting the pale sky, natural skin texture, realistic sword weight, coherent foot placement, anatomically correct human movement, natural cloth motion, a clean digital image and no film grain.
[Shot 1] At real time, medium-wide from the south. The camera stays level on both full bodies, feet and sword tips. The fountain stays well behind them. Melee weapon interaction.
From 00:00.000 to 00:01.900, <Subject 2> surges a long step to the right, swinging his dark sword down. <Subject 1> meets it high with both hands. The two blades cross sharply above her shoulder in the open space between them and halt with a ring.
From 00:01.900 to 00:03.300, <Subject 1> throws the dark blade up and away with her bright blade. His arms recoil. Both take half a step out of reach, their points separate. Her front boot skids in a shallow puddle.
[Shot 2] At 00:03.300, the camera cuts to a steady close-up on <Subject 1> looking at <Subject 2> to the left, the arcade soft behind her. She draws one breath. Her eyes flick down to his lowering sword, then her chin dips, alert.
[Shot 3] At 00:05.000, the camera cuts back to the same medium-wide from the south. Both remain on their respective sides in front of the fountain, one stride out of reach. His dark point is low.
From 00:05.000 to 00:07.200, <Subject 2> springs forward, thrusting low. <Subject 1> steps diagonally off his line and drives her blade down across his with one sharp clash in the open gap between them. The dark point strikes the wet stone, water spraying at their feet.
From 00:07.200 to 00:09.417, the hooded man springs back two short steps to the left, lifting his sword. She pursues one pace toward the centre. He plants his rear foot. Both hold their ground in guard.
In the final frame: the hooded man on the left of the bronze heron, the woman on the right, closer to the centre, two swords raised and clear of one another, both in front of the fountain.

overall_soundscape:
Water trickling from the fountain, splashing boots, one sharp steel clash, a short scrape as the blades part, one sharp breath from the woman, a sudden swish, a second steel clash, a metallic scrape on stone and quick footfalls.

non_diegetic_music:
N/A
```

## Earlier version with a countercut

The director rated the **whole three-clip sequence** 8/10 for its rhythm, close-ups and ending. The opening prompt below came from that sequence. It used the same characters and an older rendering setup with Bunny Weapon Combat and H3 Fight Flow at 0.6 each in stage 1. Stage 2 used neither combat LoRA. The rating covers the finished sequence and cannot tell us how much the LoRAs helped.

The countercut was meant to miss by a hand’s width. In later takes it could look like a wound that neither fighter noticed. The old text also describes an open door that disagreed with the opening picture. The example above replaces the countercut with a visible separation of the blades and keeps the door shut.

<details>
<summary>Read the earlier opening prompt as tested</summary>

```text
subject_definitions:
<Subject 1> is Sera, the fictional captain of the guard, a tall woman in her mid-thirties with a long black braid, wearing dark red leather armour with plain steel shoulder plates, black trousers and black boots, shown in <Picture 1> and <Picture 2>; only her person and outfit are taken from these pictures.
<Subject 2> is the Grey One, a fictional intruder, a very tall thin figure wrapped in a floor-length ash-grey hooded cloak, the face completely hidden in the black shadow of the deep hood, with grey gloves, shown in <Picture 3>; only his figure and outfit are taken from this picture.
<Subject 3> is the inner courtyard of a grey stone castle seen from its south side looking north: wet dark flagstones; the round stone fountain with the bronze heron statue in the middle, the wide palace steps and the tall dark double door behind it, the arcade of pointed arches along the right side and the plain high wall with the small iron-bound door along the left side, shown in <Picture 4>. In this scene one wing of the tall dark double door at the top of the palace steps stands open onto a dark hall.
Sera holds exactly one bright steel longsword in both hands. The Grey One holds exactly one long dark iron sword in both hands.
The supplied opening guide image is the first frame of [Shot 1].

summary:
[keyframe completion + reference generation] In three shots in front of the fountain, the Grey One and Sera fight a sword exchange with exactly two clashes of steel and one missed cut: he cuts and she blocks; she counters and he leans away; both separate; a close-up shows her breathing hard; he thrusts, she sidesteps and beats his blade down; he backs off toward the fountain and both stand in guard.

retention_analysis:
<Subject 1> (appears throughout): fully_preserved - face, long black braid, dark red leather armour with steel shoulder plates, black trousers and black boots stay the same; she holds her bright steel longsword in both hands.
<Subject 2> (appears in shots 1 and 3): fully_preserved - the floor-length ash-grey hooded cloak, the face hidden in the black shadow of the hood and the grey gloves stay the same; he holds the long dark iron sword.
<Subject 3> (appears throughout): fully_preserved - the round fountain with the bronze heron in the middle, the wide palace steps and the tall dark double door with one wing standing open on the north side, the arcade of pointed arches on the east side, the plain high wall on the west side and the wet dark flagstones stay fixed; cold overcast daylight after rain.
There are exactly two swords. The fight takes place on the open flagstones in front of the fountain. Seen from the south, the Grey One is on the left of the frame and Sera on the right of the frame, the fountain behind them.

detailed_description:
The target video uses a photorealistic live-action cinematic action style, dark fantasy, cold overcast daylight after rain, wet stone reflecting the pale sky, natural skin texture, realistic sword weight, coherent foot placement, anatomically correct human movement, natural cloth motion, a clean digital image and no film grain.
[Shot 1] At real-time speed. The shot begins from the supplied opening guide, a medium-wide view at eye level from the south: <Subject 2> on the left and <Subject 1> on the right face each other on the wet flagstones in front of the round fountain with the bronze heron, about three metres apart, both swords raised. The camera tracks slowly sideways with the two fighters at eye level and keeps both whole figures in the frame. Melee weapon interaction. Between the key actions both circle half a step, blades moving in guard, ready for the next attack.
From 00:00.000 to 00:01.800, Key Action 1: <Subject 2> takes one long fast step forward and swings the long dark iron sword diagonally down at the left shoulder of <Subject 1>. <Subject 1> raises the bright longsword and blocks the cut with a hard clash of steel; sparks and water drops spray from the blades, and her boots slide back a short way on the wet stone.
From 00:01.800 to 00:03.300, Key Action 2: <Subject 1> pushes the dark blade aside to the left and answers with one single fast horizontal cut at his chest. <Subject 2> leans his upper body back, and the bright blade passes a hand's width in front of his cloak; the cloak swings with the movement.
[Shot 2] At 00:03.300, the camera cuts to a close-up of <Subject 1> from the chest up, three-quarter view facing left, the grey stone arcade blurred behind her; the camera holds still. Her chest heaves with two short hard breaths, her breath steams in the cold air, a strand of wet black hair sticks to her cheek, her eyes stay fixed on the left side of the frame, and her hands re-tighten on the grip of the bright longsword.
[Shot 3] At 00:05.000, the camera cuts back to the medium-wide view from the south at eye level, the fountain behind them: <Subject 2> on the left and <Subject 1> on the right stand in guard about three metres apart; the camera tracks sideways with the two fighters.
From 00:05.000 to 00:07.200, Key Action 4: <Subject 2> lunges and thrusts the dark sword straight at her body. <Subject 1> sidesteps, the thrust goes past her side, and she strikes down hard on his blade; the dark sword is beaten down and its point scrapes over the flagstones.
From 00:07.200 to 00:09.417, Key Action 5: <Subject 2> pulls his sword back up and retreats two quick steps toward the fountain; <Subject 1> follows one step, her bright sword point aimed at him; both stop in guard, facing each other.
In the final frame: the medium-wide view from the south, the Grey One on the left in front of the fountain, Sera on the right, both in guard, the dark sword and the bright sword raised between them.

overall_soundscape:
Water trickling in the stone fountain, a cold wind across the courtyard; fast boot steps splashing on wet flagstones, one hard clash of steel on steel, the swish of a missed cut, a second hard strike of steel on steel, the dark blade scraping over stone, cloth whipping, hard breathing.

non_diegetic_music:
N/A
```

</details>

For a fight that continues into another clip, [plan one contact per clip](TRIED_AND_OPEN.md#fights-and-other-action). Give the blow room on both sides of the contact and keep it clear of the join. The courtyard example adds no review step or model requirement.
