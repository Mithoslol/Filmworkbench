# Directing a short film

[Film rules](FILM_RULES.md) come first: dialogue rhythm, scene forms, tested camera moves and the five checks. This page adds examples.

## Give each genre a visible test

The starting styles and shot lengths are suggestions. Treat a rough runtime as a guide. Plan to an explicitly fixed runtime without stretching completed actions. Write the genre and the visual style separately. Use the same style description in every image prompt.

Dialogue cuts follow [Film rules](FILM_RULES.md#2-dialogue-rhythm-must), not this table.

| Genre | Starting look and rhythm | What needs to happen | Example premise |
|---|---|---|---|
| Chamber drama | Live action, 5–10 s | Show a desire and resistance within 30 s. Let us see the emotional turn. | A sister arrives to collect a key that her brother wants to keep. |
| Psychological horror | Live action, 5–12 s, occasional longer holds | Escalate through two signs of danger with visible reactions. Pay them off. | A portrait starts anticipating its sitter's movements. |
| Sci-fi mystery | Live action, 4–8 s | Make the technology indispensable. Reveal something that changes the meaning of an earlier clue. | A weather station predicts a visitor's last words. |
| Fantasy action | Seinen anime, 2–5 s | Establish the stakes, geography and balance of power before the confrontation. | An apprentice must keep a bridge open until the last traveller crosses. |
| Comedy | Stylized 3D animation, 3–7 s | Show an expectation, break it, then allow a pause and reaction. | A concierge tries to maintain perfect service in a tilting hotel. |

## Let the setting shape the scene

**What can the characters do only here?** Try these ideas while planning, before you make the first picture. A quiet drama can stay at the table.

- **Open or close on the place.** A lone lit window in the snow can make the next shot by the fire feel warmer. Often one exterior is enough. Could the room fit inside? If we can see in, match the windows, doors and furniture. If the view would give too much away, keep the interior out of sight and set the scene farther inside.
- **Give someone a reason to move.** Even in three minutes, look for one journey worth showing. Why now? The last ferry sounds its horn. Two friends run for it, then one stops. That hesitation may tell us more than cutting straight to the dock.
- **Let the surroundings affect the performance.** The longer the film, the less a change of backdrop does for two people talking. A bird answers a whistle. A jammed latch makes two rivals work together. When a prop returns, keep its appearance and pick up where the last shot left it, including who has it and what changed.

- **Set the mood with one colour and one lamp.** Name the colour that fills the picture and the one light that breaks it: `The whole picture is cold deep blue and very dark. The only warm colour is one small amber lantern on the left post, and its glow lights the left side of his face.` In our test this turned a golden morning into night although the reference pictures showed daylight. Name only things that belong in the shot. We wrote `blue river`, and the river replaced the meadow behind him. For a whole scene in another light, make a place picture in that light.

## Give each cut a purpose

Apply the [plan questions](FILM_RULES.md#scene-openings-in-check-1) as the director. Stay wide through a parry if we need to see who gives ground. Cut closer when a glance reveals a decision. A second close-up earns its place if that decision changes. In a quiet conversation, the hand that stops working at a familiar word can mark the whole turn.

Try the same pause two ways in the plan. A captain looks for a signpost before admitting he is lost. Let the passenger notice the look, then save her reaction for the punchline. In a farewell, a face might stay still for the entire reply. What would we lose by leaving it sooner?

An earlier clue can give someone a way out. Show a guard turning toward a falling tray and let the protagonist see it. Later she can ring a bell to draw the guard away from the door. If she was absent for the discovery, give her another reason to know what to do. Use this when the story calls for a payoff.

## Before you draw

Choose one short story and one delivery version. Identify the change a viewer must understand, how the starting composition makes it possible, and which motions must be visible. Distinguish essential facts from details that may vary. Simplify a difficult interaction while preserving its dramatic purpose. Never base a prompt on a real person's name or a named screen character.

If the story turns on a change of position, frame the moment it happens. For an overtake, try a high side view of both cars. The white car leads. The orange car draws level, then pulls ahead. One shot can show all three positions.

Create a portrait and full-body reference per character, empty room views ([two per room](FILM_RULES.md#two-views-per-room-must-stages-1-to-3) if the film looks both ways), one picture per state of each important prop, and an opening image framed like the first shot. Prefer GPT Images if available and authorized. The local path uses Krea 2 for text and H3-Image for reference edits. Both require separate setup. Use one image family throughout. Check opposite views independently against a floor plan, fixed landmarks, lighting, doors and occlusions. Reuse the latest accepted state when returning to a room.

Keep one place and continuous action in a chain. Show the destination in a wide view before the character reaches it. Show the movement. Match the position across the cut and allow movement during the shot, even in close-up. Supply a matching background for each new camera axis. Go wide, close, then wide at the reached position when geography might otherwise be lost. A new location or clear time jump earns a hard cut. Record the last readable position, movement, wardrobe and who holds each object. Don't turn a close-up into a teleport.

If the larger geography matters to a discovery or return, plan an overview and connect it to the closer view with a recognizable landmark. Reveal the overview when the viewer needs it.

For a short duel in one clip, give the second move a different problem to solve. A guard blocks a high cut. Once the blades separate, cut to her eyes tracking the point down. Return to the same wide view for a low thrust and a sidestep. Keep both feet and weapons visible through the parry. See the [courtyard prompts](FIGHT_EXAMPLE.md). A run or a landing can stay in one view when the audience needs to follow the route.

An exterior can introduce a place. At the end, ask what the same view would mean now. If the change is in a character’s face, stay for the reaction.

## Cutting for action

For a fast, freely choreographed sequence, the director can choose [WAS at strength 1.0](NEW_FILM.md#optional-was-for-an-action-scene) if already installed and verified. Keep Hybrid alone for precise beats and changes of expression. Make the decision before starting a chain.

Decide what the audience must see. If the fighter needs to reach the exit, let the performer choose the combination. If the next scene depends on a stolen key, show the key changing hands. Keep the roles, direction of travel and result clear in both cases.

**A fight can stall because of its prompt.** We ran two fights in Fast, each with two seeds, once with every blow written out and once with only roles, direction and outcome fixed. The exact version stood still for 2.3 to 3.8 of its 18 seconds, the open one for half a second at most. It mostly stopped where the text asked for a stance or a wait: `one stride between them`, `she breathes out`, a next blow timed too late. The open helicopter prompt also ended on a stance that the next clip took up again, and there the fighters circled each other for three to four seconds, in Fast and in Quality. We have not separated these causes. So write out only the blows the story needs and let H3 fill the time between them. A breather can let us feel the danger even if both fighters hold still.

For a short, self-contained action passage you can use more shots than usual in a single clip or in a pair of connected clips. Each angle should reveal something new while a fixed landmark keeps the space readable. Keep the same action and timing limits. In a linked fight prescribe at most one contact the story needs per clip, away from the join. Let the performers improvise around it. After an impact, cut to the consequence already in motion. Check the first clear view for an unintended replay.

For a [worked example with one opening and three shots](ACTION_STAGING.md), follow the missed blow that becomes a way onto a bridge. A short storyboard can help choose the angle before you make the opening.

[Breakwater](ACTION.md#breakwater) uses ten shots in 16.5 seconds across two clips. In the [short duel](FIGHT_EXAMPLE.md), three views were enough. To show how the distance changes, try one continuous [orbit](ORBIT.md) with an empty reverse view made by turning in place. Check the side change against the gate. Use a close-up instead if the audience needs to identify a grip.

## Shots and sound

Plan the exchange before splitting it into clips. Write dialogue in the user's language unless they ask for another. Use English visual directions and tag spoken language, e.g. `<d>[German] Ich bleibe.</d>`. Use the [timing for the chosen mode](FILM_RULES.md#2-dialogue-rhythm-must) in a continuation. Quality repeats 56 frames, [Fast](FAST.md) repeats 22. Put delivery notes outside the tags. Give each line one speaker and let the listener react silently. Keep lines inside clip boundaries. Use purposeful pauses. Specify only what is visible or audible in this take. Write concrete synchronized sounds and `non_diegetic_music: N/A`. Describe each voice in the same words in every clip. In Quality, follow the [voice sample rules](FILM_RULES.md#one-voice-per-person-must-stages-1-to-3) from each speaker’s debut. In Fast, [cast voices first](FAST.md#voices). Omit samples for silent takes.

For Quality, number the free images and voices in loader order as `<Picture 1>`, `<Audio 1>` etc. The opening guide is separate. Keep the room as its own subject. Time the cuts within the clip. Normally use up to three shots for a short clip or four for a long one. The [action option](#cutting-for-action) above applies only to a short passage. Continue from the actual result. Don't force a stop on the last frame. A walking speaker usually manages only one short sentence, near the beginning.

Example opening prompt with one room reference and no dialogue

```text
subject_definitions:
<Subject 1> is the woman in the opening guide.
<Subject 2> is the empty lobby shown in <Picture 1>. Keep the counter and door in place.
summary:
A woman at the desk notices a key sliding towards her.
retention_analysis:
Preserve her face, coat and the lobby layout throughout.
detailed_description:
[Shot 1] The supplied opening guide image is the first frame of [Shot 1].
The brass key slides across the wood. Her eyes follow it.
[Shot 2] At 00:05.000, cut closer on the same axis. The green door remains behind her.
She draws her hand back. Her lips stay closed.
overall_soundscape:
A scrape of metal on wood, rain at the windows. No voices.
non_diegetic_music: N/A
```

Example continuation based on the v0.3.0 test film, shortened, with the line in English. Pictures 1–4 are the portrait and full body of both people, 5 and 6 the [two empty views of the room](FILM_RULES.md#two-views-per-room-must-stages-1-to-3), which that film didn't have yet. Each shot describes only the side it shows. Note the cut, the line after second 5 and the mouth closing afterwards. This older example has only one line; if someone answers, add the answer right after a cut, as below it.

```text
subject_definitions:
<Subject 1> is a woman of about forty-two with dark brown hair tied back, wearing a bottle-green wool coat over a grey knit sweater, shown in <Picture 1> and <Picture 2>; only the person is taken from these pictures.
<Subject 2> is an old watchmaker with white hair, a short beard and thin gold glasses, wearing a leather apron, shown in <Picture 3> and <Picture 4>; only the person is taken from these pictures.
<Subject 3> is the small workshop at dusk, one room with two sides. Clock side, behind <Subject 2>: a back wall of wooden clocks. Shop front side, behind <Subject 1>: a window on the left, a closed glazed shop door on the right. Between them stands a long dark oak counter with a green desk lamp. It is shown in <Picture 5> (clock side) and <Picture 6> (shop front side); both pictures are empty and only the room is taken from them.
summary:
[reference generation + temporal continuation] Continue the supplied AV motion context. Two shots inside <Subject 3>: <Subject 1> stands at the counter, <Subject 2> looks up from his work.
retention_analysis:
<Subject 1>, <Subject 2> and <Subject 3> stay the same throughout.
detailed_description:
Continue the established wide shot from behind the counter toward the shop front side as in <Picture 6>, without restarting the action.
[Shot 2] At 00:03.500, the camera cuts to a static medium close-up of <Subject 1> at the counter, seen toward the shop front side as in <Picture 6>: the window on the left behind her, the closed glazed shop door on the right behind her. She looks at <Subject 2>. At 00:05.000 <Subject 1> (S1), with a low, slightly husky female voice, says: <d>[English] It won't take long. Please.</d> Her lips match the words, then she closes her lips.
In the final frame: medium close-up of <Subject 1> at the counter, the shop door behind her.
overall_soundscape:
Steady ticking of many wall clocks in a small quiet room.
non_diegetic_music: N/A
```

[Fast](FAST.md) uses the same references, voices and rules as Quality. For the older pi-H3 mode, compose the cast and room together in the first image and describe them directly. No separate picture or voice bindings. Prefer a short continuous action. Inspect speech, softening faces, green stripes, texture shimmer and jumps in light. For an unintelligible line consider a fresh four-step chain. Only replace confirmed stray sounds with nearby room tone. A transcript can invent words in silence.

The answer, as another shot (adjust the time to where the line should end, plus 0.3 s):

```text
[Shot 3] At 00:07.500, the camera cuts to a close-up of <Subject 2>, seen toward the clock side as in <Picture 5>: the wall of clocks behind him. Right after the cut, raising his eyes to <Subject 1> as he begins, <Subject 2> (S2), with a dry, warm old male voice, answers at once: <d>[English] Then show me.</d> His lips match the words, then he closes his lips.
```

In every check, name the room faults first: a wall or door that changed, furniture at another height, people who look past each other, a figure that seems pasted in front of the room.

At each join, watch the previous scene and the new take together. Review the whole film for comprehensibility, natural pauses, lip movement, ambience, changed landmarks and props. Technical scores flag places to inspect. Keep the original when a repair doesn't improve the scene.
