# Film rules

These rules cover every film: all three stages of Quality (first film, 1080p, 4K) and [Fast](FAST.md). Where Fast differs, the rule says so. Decide and check content in stage 1. Stages 2 and 3 preserve it.

| Level | What it means | Applies to |
|---|---|---|
| **Must** | Do it, or note in the plan why this film can't | Dialogue rhythm and pauses, emotional moments (section 3), two views per room and what must add up between shots (section 4), the five checks |
| **Choose** | Pick a form, and give the reason in one sentence in the plan | Scene forms, camera |

No rule stops an autonomous film. After three tries on a clip, simplify it, go on, and report what stayed open.

## 1. Prompt format: the official guide

Before each film's first prompt, read MiniMax's H3 guide once for sections, tags and camera words. A local copy is fine.

- [Skill overview](https://github.com/MiniMax-AI/MiniMax-H3/tree/main/skills/h3-prompt-writing)
- [Basics](https://github.com/MiniMax-AI/MiniMax-H3/blob/main/skills/h3-prompt-writing/references/base-en.txt)
- [With reference pictures](https://github.com/MiniMax-AI/MiniMax-H3/blob/main/skills/h3-prompt-writing/references/ref-en.txt)

Where the guide and Filmworkbench's own instructions differ, follow Filmworkbench.

## 2. Dialogue rhythm (must)

H3 speaks at a fixed pace (about 0.28 seconds per German word). It leaves spare time silent, often with people standing unnaturally still. In one 181-second film, each talking clip had just one speech. Only about 39 seconds were spoken, with gaps around 5 seconds.

1. **Write the exchange first**, then divide it into clips. Keep a question and its answer in the same clip. Let a small action like setting down a cup happen during the exchange unless it changes the answer.
2. **Fit the clip to the talk and the action.** Seconds needed = start + words × 0.28 + 1.2 per change of speaker + 1 at the end. Start is 0.5 in the first clip of a scene and 5 in a continuation (1.5 in Fast). Multiply by 24 and round up to a valid length (124, 141, 158 … 345). So 243 frames hold about three short lines in a first clip, but only one or two (about 10 words) in a continuation. For more, use 260 to 345 frames. Prefer fewer, fuller clips: many short ones cost more renders and checks. But never give every clip the same length out of habit. One shouted line in an 11-second clip leaves eight seconds of standing around.
3. **Line, cut, answer.** For a brisk exchange, cut to the person answering about 0.3 s after the expected end of the line. Write `Right after the cut, ... answers at once`. Aim for 1 to 1.5 seconds between speakers. If the pause matters, drop `answers at once` and allow for it in the estimate above. A listener absorbing difficult news might need another two seconds.
4. **In a continuation clip** (Quality) the first 56 frames (2.3 s) repeat the clip before. Start the first line at second 5; the lines after it follow closely. A join therefore costs about 4 seconds without speech. Put it where the scene can use a reaction or an action, never between a question and its answer. This silence alone is no reason to retry.
5. **Give the pause a purpose.** Let a question lead to a response, even if a look says it all. A quiet hold can let grief settle, build suspense, set a mood or land a joke. Leave time for that effect even when nobody moves. If danger stays the same and suspense stops building, try cutting to the opponent’s reaction or into the next move already under way.
6. **Refit the clip when dropping a line.** Shorten empty time. Keep a deliberate silent answer.
7. **When danger needs an answer, cut to the first decisive movement** as soon as the warning lands. After “She's drifting!” we want to see someone run, not eight seconds of the face that said it. Say how urgent the movement is: `She spins round and sprints`.
8. **Keep talk out of `summary`.** Describe what the scene is about, never that somebody speaks, calls or tells. H3 once read such a sentence aloud.

Rules 2 and 3 together beat the old form in a blind test of one scene's first clip. They remain untested in continuations. In Fast, a continuation repeats only 22 frames, and its first line usually came within a second of the join.

### One voice per person (must, stages 1 to 3)

Without a sample H3 invents the voice again in later clips, often deeper, like an audiobook reader. So give it one:

1. For a returning character with an established voice, use that sample from their first line in this episode and keep it throughout. For a new speaker, extract one clean line from their first accepted talking clip (2 to 5 seconds, normal mood, no other voices).
2. From then on, every clip in which that person speaks gets the sample in `voices`, and the prompt binds it. Keep the voice description in the same words. Silent clips get no sample.
3. When a new speaker joins later, follow the same procedure for that person. Keep the existing samples for everyone else.
4. Two people with similar voices need samples that differ clearly in pitch and pace. Compare them side by side in the first scene they share.

In Fast, [cast all voices first](FAST.md#voices).

| Section of the prompt | Add |
|---|---|
| `subject_definitions` | `<Audio 1> is the voice-timbre reference for <Subject 1>.` |
| `summary` | `[reference generation + audio reference]`; in a continuation `[reference generation + audio reference + temporal continuation]` |
| `retention_analysis` | `<Audio 1>: reference - its vocal timbre guides the dialogue delivery of <Subject 1> without copying the original signal or its words.` |
| The line | `<Subject 1> (S1), in the same voice referenced from <Audio 1>, with her low, warm voice, says ...` |

Evidence: three blind pairs out of three, two films, stage 1. One take spoke an extra sound before its line and one said a word wrong, so read the transcript.

## 3. Acting

- **One small behaviour per line.** Write how the line is said and what the face does, next to the line: `raising his eyes as he begins, says in a low, tight voice: <d>...</d>`. Keep it plain: ordinary lines need nothing more.
- **When in doubt, quieter (must).** H3 plays exactly the mood you write. So give each person one basic mood per scene, such as `hurt, but quiet`, and note it in the plan. It changes only in small steps, and only because of something the viewer sees or hears right then. Someone gets loud at most once in a film, and only if the plan says so. Action and horror may be louder.
  - Evidence: one blind pair, stage 1. The quiet version of a quarrel won against one that rose step by step to a single loud line. In an earlier film the same quarrel jumped from calm to shouting, and the director found it too much.
  - Optional for a scene with a clear high point. Note what leads up to it. In short genre trials, horror and comedy sometimes felt too subdued. The suggestion remains untested across a whole film.
- **Emotional moments (must).** Mark these moments in the plan. For a visible change of feeling in a close-up or medium shot, describe the eyes first, then the head or lips. Use one or two small signs and one quiet breath in `overall_soundscape`. For a deliberately still hold, let the expression carry it without adding movement or breath. If the person speaks, say what goes on inside them (below). Keep wide shots and ordinary talk simple.
  - Listener: `When he has finished, her eyes move first, down to the watch, then her head follows a little, and she swallows once.` Sound: `one quiet breath from <Subject 1> after the line`
  - Speaker: `Her eyes react first, widening on the photograph; only then her lips part with one short, caught breath.` Line: `says almost in a whisper, unsteady with disbelief: <d>...</d>`
  - The small signs and breath won four blind pairs out of four (one film, one person, two moments, stage 1).
  - **Optional for a silent listener in an emotional moment.** Briefly name what they realize to guide one of the small signs above.
  - **The speaker's line says what goes on inside them**, not just how loud or slow they speak:

    | Instead of | Write |
    |---|---|
    | `says slowly to <Subject 1>: <d>...</d>` | `says to <Subject 1>, astonished, as if the memory only now comes back to him: <d>...</d>` |
    | `clearly and audibly says warmly to <Subject 1>: <d>...</d>` | `clearly and audibly says tenderly to <Subject 1>, almost in passing, hiding how moved he is: <d>...</d>` |

    - **One short phrase** between `says` and the line. One feeling, happening now: remembering, hoping, hiding something. No backstory, and no list of feelings.
    - **Keep the line audible.** Keep `clearly and audibly` if the prompt has it. The new lines came out 0.3 to 2.3 dB quieter in the test. If a line is hard to hear or the transcript misses it, drop `quietly` or `whisper` and keep the feeling.
    - **The fixed voice description names the sound of the voice, not a mood.** `calm` works against a frightened line (advice, untested).
    - Evidence: three blind pairs, same seed, only this wording changed. Two clear wins and one near tie, in which the line kept exactly the same timing. One film, stage 1; the new version always played first.
- **Time the reaction.** What changes because of this event? When should the audience notice the response, and when should they understand the outcome? A smile can start on the last word and carry into the close-up. If the answer is in doubt, save the smile until the decision. A cut can reveal the reaction or you can stay with both people. Keep positions and eyelines consistent.
- **Eyeline (advice, untested).** If one person sits and the other stands, say where the partner's eyes are: `<Subject 1> lowers her chin and looks down to the left into the eyes of <Subject 2>, who sits lower than she stands.` If the start picture shows the two talking, it already has this look.
- **Leave listeners free.** Keep their lips closed while someone else speaks. A quiet exchange needs no extra gesture. A deliberate hold can be completely still.
- **Don't overdo it.** Lists of gestures, extra blinking and strong emotion words made people fidgety in the tests. The one short phrase above is enough.

## 4. Scene forms (choose)

| The scene needs | Form that has worked | Example recipe |
|---|---|---|
| Two people talk | Chain of clips. Wide, close, close; wide again when someone has moved. The cuts happen inside the clip. | K1, K2 |
| Someone leaves and comes back | Return from a picture that shows the new state | K3 |
| A new place | Hard cut, new start picture, wide view first | – |
| Outside and inside | Cut at the door or window, with a picture for each side | K4, K6, K9 |
| Someone enters | Empty frame first, then the person | K7 |
| A creature or reveal | Show the place, then let it appear in one action | K8 |
| A walk with several actions | Chain in one place, wide view when the position changes | Market |

The [example recipes](https://github.com/Mithoslol/Filmworkbench/tree/main/recipes) show prompts and pictures. Borrow the form and prompt style only. The commands and settings belong to an older runner. Each recipe worked at least once, with no guarantee.

Inside a continuous scene, never insert a shot that was rendered separately.

### What has already happened?

Action in one place and movement along a route can alternate within a single shot. A tracking shot can follow a runner or reveal a room while everyone stays still. Choose the camera for what the viewer needs to see.

- **Start before the decisive move.** Can it still happen in the opening picture? Leave the performer room to act and the audience a clear view of the result. A raised fist and an open path let us see a dodge. A fist already on the ground skips the danger. See the [worked example](ACTION_STAGING.md).
- **Plan from the first possible arrival.** Check each person's pace against the actual opening picture. A runner may pass the cases and reach the shutter in one take. Leave room for an obstacle, a way around it and its final position. Establish the exit or branch in the appropriate room view.
- **Start each shot at the state reached.** If the approach ends in the wide, open the close-up with “They stand face to face. She catches her breath.” When running continues in close-up, the next wide might begin “They are already past the cases, two strides from the shutter.” Use a landmark that matches the footage. Follow hands, objects, glances and what each person knows just as carefully.
- **Across a join (advice).** Carry an unfinished movement through the join. Give its outcome enough time to read.
- **Follow the new goal.** A locked shutter motivates turning back to the stairs. Keep the known steps in view if continuing the camera move could carry us past them. Check for a second staircase even within an unbroken shot. Carry a fallen object forward until something moves it.
- **Return to the right moment.** In parallel action, follow each strand from its own last view and account for time away. A clear time jump can omit action. Show its consequences in the returning view. Distinguish what the camera revealed to us from what a character saw.
- **Use the accepted take.** Once someone arrives or exits, drop the remaining approach or departure. Replan essential missing action where it still makes sense. A rough running time can shrink. For an explicitly fixed duration, plan meaningful action for the time left. If the take itself repeats an action by mistake, retry from the first fault. Keep the existing rules for pause cuts.

### Two views per room (must, stages 1 to 3)

Design the room once, then add only people and props. H3 invents unseen sides, so doors, windows and lamps may move.

1. **Two empty pictures per room**, before any start picture. **A** is the main view: eye level, from the middle or wherever most of the room is visible. **B** is the reverse, from A plus the room map. Compare them side by side: what is on the right in A is on the left in B, the furniture has the same height, doors and lights are in the same state. If the film never looks back, A is enough. If B still doesn't match after two tries, tell the scene without the reverse. In a room, nothing hangs in the middle: put lamps on walls or tables. H3 placed a hanging lamp wrongly in close-ups, sometimes right behind a head.
2. **Every start picture** is the empty view of its own direction plus people and props. On a return, first bring that view up to date with changes to the room. Preserve the rest with `Insert the people. Nothing in the room moves, grows or disappears.` Say where each person sits or stands, how tall they are against the furniture, and whether doors are open or shut. Posture and mood show what is already true before the first line; whatever is new happens in the clip.
3. **Give H3 both empty views** in every clip of that room, in the state the room is in when the chain starts: list them in the scene's `refs`, after the people. Define the room with them:
   `<Subject 3> is the workshop, one room with two sides. Clock side, behind <Subject 2>: ... Shop front side, behind <Subject 1>: a tall window on the left, a closed door on the right. It is shown in <Picture 5> (clock side) and <Picture 6> (shop front side); both pictures are empty and only the room is taken from them.`
4. **In each shot, describe only the side that is visible:** `seen from behind the counter toward the shop front side as in <Picture 6>: the window on the left behind her, the closed door on the right behind her.` Text alone isn't enough.
5. **Start each chain on its widest shot.** Close-ups come inside the clip. Put one fixed thing of the room beside the person in each close-up, always the same one: `the iron wheel beside her`. Without it people can look pasted in front of a background.
6. **In dialogue two people stand straight opposite each other, and each camera looks over a shoulder.** Both cameras stay on the same side of the line between them, so each person keeps the same side of the frame. Don't place them far apart to the left and right and then look from the front and from the back: they seem to swap places.
7. **Same place, same moment: keep the chain running. New place or a clear jump in time: new start picture.** Where possible, end the last clip of a chain on a wide view that shows people and props. H3 makes the reverse shots inside the clip.
   A chain holds about a minute, or the 1080p decode runs out of memory. ([Fast](FAST.md) decodes a smaller picture; `check` names the limit. The start picture is optional there.) So plan the change of place or time before that. If the action has to go on in a new chain, put the last frame of the clip before beside the new start picture and check where each person stands first, then posture, hands and props. If something doesn't match, make the picture again.
   For a critical distance on a return, the director may use [four matching corners](GROUND.md) to place feet or a prop in the new still. Check the actual result in context. A plausible small difference is fine.

Add a third view only if a side wall matters, the room changes for good, or the place is an irregular one outdoors ([area plan](#places-and-changes-that-must-add-up-must-stages-1-to-3)). The pictures hold the room, not the people's places: those still belong in the prompt. H3 takes at most nine reference pictures.

Evidence: one room, one spot in the film, stage 1. With both empty views the reverse showed the right room with two seeds out of two, without them with none. With only better text, door and window were on the right sides but looked different. The director chose the version with the pictures in a blind pair and called the room in four start pictures made this way `super constant`; one man came out a little slighter. In this test B came from an earlier picture of the room with the people removed. Since then one whole film was made with these rules (three places); its director gave it 8.8 out of 10.

### Places and changes that must add up (must, stages 1 to 3)

Some films depend on where things are. Others only need beautiful places. While planning, look for shots that **depend on another shot**:

- **Place.** Separate shots must agree on a place, a route, a distance or who stands where. Two riders approach the same bridge from different sides.
- **Cause.** Somebody works a thing here and something happens over there: a winch pulls a ferry, a switch stops a train. Show both and what connects them in one picture before you rely on close-ups. Otherwise nobody knows what the turning is for.
- **Change.** A later shot shows, or only makes sense with, something that changed earlier. The fire is out, the door stays open, he lies by the wall.

Write each dependency in one line in the room map or prop table: the two shots, and what must agree. If there is none, write "none". Then choose the simplest means that keeps it. **No dependency, nothing extra to do;** the room and reference rules above still apply to what is filmed. Pictures of a montage need no shared geography, and nobody asks how far apart two houses in Kyoto are, unless the story is about the way between them. A hard cut to another place is enough. When a long shot has to restart for technical reasons, that restart is a dependency too. If the same montage returns to its lighthouse to show that the lamp has gone out, that one thing counts.

The planner decides how much is needed. One film can have a free montage, one area and one changed prop. Don't map a place because it is outdoors, and don't skip it because it is a room.

| Dependency | Usual means |
|---|---|
| Action goes on in the same place and moment | Keep the chain running and check the state in every clip. The context helps, but guarantees nothing. If the chain has to break, use the state from the clip. |
| A room seen from both sides | [Two views per room](#two-views-per-room-must-stages-1-to-3) |
| Open ground or a route through several places, seen from several directions | An area plan |
| A change seen again from a new start picture, also one that grows from scene to scene | The state from the accepted clip |
| One critical distance | [Matching corners](GROUND.md) |

**Area plan.** Settle the landmarks, paths and camera directions the dependent shots need, and nothing else. A few words can be enough; draw a sketch from above when words leave the layout unclear. Then write down for each view what stands left, middle and right, near and far: seen from the other side, left and right swap. That sentence does most of the work. When it helps the views agree, first make one empty overview at an angle from above and derive them from it. Then add people. In check 2 the reviewer compares every view with the plan: what is left, middle and right, how many, how large? In a moving vehicle keep the seats inside apart from the world passing outside, and plan the outside only if the story needs it.

**State from the accepted clip.**

1. Prepare and compare the planned openings as usual.
2. Before a dependent scene starts, compare its opening with the last clear frame of the change in the accepted clip, and with what has happened since. **The clip decides what the thing looks like now.** If the planned opening fits, keep it.
3. If not, make that picture again: from the empty view of its own direction for the place, the character pictures, and the frame as evidence for what has changed. Above all write where it is **from the new side**: oranges spilled in front of the fountain now lie behind it. Say what the frame is for, and that its camera doesn't count.
4. Give H3 references in the state of that scene. A room shown from both sides still needs both empty views, so bring them up to date before the new chain starts. Leave out any other picture that shows the old state. Inside a running chain the references stay as they are; the context and the prompt carry the change.
5. Note the actual state in the correction log. The approved plan stays as it is, and the prompts to come follow the clip. A fault a viewer would notice is retried within the usual limits.

**Changed off screen,** such as a garden years later: no clip shows the change. Take the last accepted look of the thing and change only what the story changed.

If the viewer should see the change happen, plan one clear view of the result. It needn't be the last frame. Use the state of the story's time: a flashback gets the old one back. Light, weather and crowds count when viewers would notice a jump.

## 5. Camera (choose)

A camera that holds still is the safe default. Name the move, its size and speed, and what the picture ends on. Tested in short silent clips, stage 1:

| Reliable | Worked in a smaller test | Unreliable or unclear: check the result | Avoid |
|---|---|---|---|
| Over the shoulder, low angle, high angle, insert of an object, wide shot, push in, pull out | Zoom in, arc shot, roll | Truck (sideways), pan, pedestal, tilt followed by a cut, shift of focus | Point of view through someone's eyes |

**A jump that matters** must show the gap, the takeoff and the landing. A camera from the side does this best. Filmed from the front, the gap can disappear and the jump looks like a long step.

A move into unseen space can make H3 invent the room. A pullback can reveal a route established in the scene. Check it against the earlier view. For a new angle in a known room, supply the matching reference view (section 4). Don't circle around a quiet person (advice, untested).

## 6. The five checks (must)

Assign each check to a fresh reviewer who flags only what viewers would notice. Always try to fix faults in rooms, eyelines, positions or prop states, even where the plan is silent. A note alone won't do. After three tries, continue and report any remaining fault.

Correction limits keep reviews brief.

- **Checks 1 and 2:** one round of corrections.
- **Check 4:** at most one retry per scene, and only if a viewer would lose the story or the place. Otherwise note it for check 5.
- **Check 5:** at most two rounds for the whole film.
- **A retry renders all later clips of the scene again.** Weigh that.
- **In [Fast](FAST.md) one review of the finished scene covers checks 3 and 4.** It has up to three takes, like check 3.

| When | What is checked |
|---|---|
| **1. Plan** | Compare the [scene openings](#scene-openings-in-check-1). Where does the staging repeat as the story advances? Is there still enough route for the action before the earliest arrival? Check dialogue rhythm (section 2) for every talking clip. Are the emotional moments marked, and does each line spoken in one say what goes on inside the speaker (section 3)? Read all the mood words in order, line by line: does any mood jump, or change without a reason the viewer can see? Does each question or piece of news get a fitting response without giving away a later decision or punchline? Can a viewer follow who wants what, and why things change? Which shots [depend on each other](#places-and-changes-that-must-add-up-must-stages-1-to-3), and is the means for each one simple enough? |
| **2. Pictures**, before the first clip of a place | All start pictures of the place side by side, with both empty views, the room map and the reference pictures. Are both views in `refs`? Same people, age and clothes? Same room from each direction, with furniture at the same height? Do people look at each other? Is each prop in the right state? Does every view of a planned area match its description, left, middle and right? Is the decisive move still possible, with a clear path to the next position or exit? |
| **3. Every clip**, by someone who didn't build it | Does each person look at whoever they talk to? Furniture height and positions as in the map? Prop state? One of each person? Does movement across cuts fit the time and landmarks, including time in close-up? Do faces, hands and objects stay right? Are all words there, also the first ones after a join, and does no mouth move without speech? What would a shorter pause lose? In a marked emotional moment, does the reaction read when intended? |
| **4. Every finished scene**, as a whole | Check joins and the transition out for unintended repetitions or jumps in position, light or speed. Does the first wide shot show the place as in its picture? An independent next scene may render during review. Check dependent openings before rendering and verify the cut when the first take is ready. |
| **5. Whole stage 1 film**, first without the plan | The reviewer gets only the pictures and the transcript, and writes down what they understood, felt and stumbled over. Then they judge the pauses (below). Only then do they read the plan and compare their first impressions with the intended effect of each scene. Check returns, changes of goal and the consequences of events across the whole film. Fix only the serious faults: the story is lost, or a fault in the room, eyeline, position or a prop is visible at normal speed. Last, name every unclear sound and any music nobody planned. If you can't listen, record "not heard" with the time. After corrections, a new fresh reviewer watches the new film the same way. |

Check 5 works best that way round: in a test on six films, a reviewer who watched first, with a transcript, found 16 of 28 faults the director had named. An earlier check that started with the plan, without a transcript, found none fully and six in part. The first reviewer also named many faults that didn't matter.

### Scene openings, in check 1

Before making pictures, put the openings in story order in `plan.md`. Use one row per scene. A continuation picks up the action in the same scene.

| Scene | Opening shot | First action in the space | First cut, if any | What the viewer should understand or feel |
|---|---|---|---|---|
| 1 | Wide view down the station stairs | Two sisters race down the steps | The guard raises his whistle | They might miss the train. |
| 2 | Wide view along the platform | One boards, the other stops at the open door | Their hands part as she steps back | One sister has chosen to stay. |

Read the openings together. What does a repeated setup tell us? Keep deliberate echoes. Can viewers see or hear what leads to each turn?

**Follow actions and reactions throughout the film.** Would it be stronger to show an event the characters only describe? If the staging repeats for too long, the reviewer identifies the stretch and considers one concrete alternative. If only the backdrop changes, look for an action or reaction specific to that place. The director decides in the same round. A quiet drama can stay at the table.

- **The setting drives the action.** In *Graufels*, the lighthouse beam stops turning. A ship's horn interrupts the conversation. Hedda sends Jon upstairs.
- **A reaction gives an answer weight.** In *Cinema Is Alive*, a detective almost smiles as he questions a woman. After her reply, we cut back to his silent stare.
- **One move reshapes the space for the next.** In an *anime fight*, a fall leaves a crater. The fighter springs from its rim and sprints away.

**What would the audience lose without this cut?** A change in the balance of a fight, a clear sense of place or time to absorb a reaction can each justify a shot. Keep a quiet hold if it does the job. A new clip in a chain need not mean a cut.

Use the other questions when they would change a choice. What could only this character do here? Whose view do we follow, and when should it change? If the pace feels flat, where would a pause make the next move clearer? For a payoff, what did the audience or character notice earlier that now matters? A look can answer a question. An open ending may need no echo. Put only decisions that affect the film in the existing plan.

### Pauses, in check 5

`tools/wb_pauses.py list` shows every pause of 2 seconds or more in pictures, with the lines before and after. For each pause the reviewer answers the following questions.

1. **Cause.** What sets it off?
2. **Effect.** What changes for the viewer? Is an answer or reaction missing?
3. **Timing.** What would viewers lose if this were shorter? If the pause goes slack, mark where. The effect can last through the whole pause even if nobody moves.
4. **Verdict.** Does it fit, run long (from, to), end too soon or lack a reaction? If in doubt, keep it.

The list flags gaps between words. Watch the passage with its lead-in and sound when available. Only propose an edit for a specific problem the audience can see or hear. Keep the original. If the material already contains the reaction, compare the proposed timing with the original at normal speed. If a missing reaction makes the story unclear, retry within the existing limits.

For an approved pause cut, use `wb_pauses.py trim` at an existing hard cut. Leave continuous shots intact. Transcribe the shorter copy again and check every word, the room tone, motion and eyelines across the join. Keep the original if the change costs more than it gains. Apply the same approved cuts to each later delivery and verify them there. Never trim after adding `finish.score` music.

Evidence, one film: the director found the shortened version of a scene more natural in a blind pair. A reviewer who didn't know that judged 13 pauses, found the one the director had named and let 8 stand. The director hasn't confirmed the other verdicts.

### Questions for checks 3 to 5

A general search misses faults. The worker writes short yes/no questions from the plan, room map and prop states. Aim for about five per clip in check 3 and ten per scene in checks 4 and 5. In check 5 share them only after the first viewing. Cover the following points.

| Ask | Example |
|---|---|
| **Eyeline** | With the face enlarged beside the full frame: does her gaze meet his eyes, or pass above or beside them? Is his head higher or lower than hers? |
| **Furniture** | Does the counter reach the standing woman at the same point of the body in the first wide shot and in this one? |
| **Room** | Same door, window and lamp in the same place as in the first wide shot? Is the door still open or shut as before? |
| **Place** | Compare the last clear view with the next one. Did each person cover the expected ground, stay put during a camera move or have a reason to turn back? |
| **Prop** | Same object in the first close-up and in this one: size, parts, lid open or shut, what is inside? Who holds it? If she lifts a bottle to her lips, does the movement look continuous across the cut? |
| **Reaction** | After his line, do her eyes move down to the watch, as planned? |
| **Meaning** | Can the person really see what they react to? Does the photograph face them? |

Rules for the answers:

- **Yes, no or unclear**, with a time. Name the two clips to compare; most faults only show side by side.
- **Ask what the plan says, not what you suspect.** A hint spoils the check.
- **Unclear isn't a pass.** Look at that moment again, enlarged. If it stays unclear, report it.
- **A no isn't automatically a retry.** Only a fault a viewer would notice counts, within the limits above.

Evidence: on one film, against four faults the director had named, a reviewer with a question list found three. One without it found two and half of a third; the difference was the height of the counter. Both missed a wrong eyeline, probably because the faces in their frames were too small. That list had 220 questions; this short form is untested.

Enlarging the face helps: in a blind test with 4 bad and 7 good frames, small frames caught 1 bad one and gave 1 false alarm; with the face enlarged it was 3 and none, with one unclear.

Frames and a transcript alone cannot tell a reviewer how a voice sounds. Use the original clip with its lead-in and sound for [check 3](NEW_FILM.md#check-continuity) when playback is available. Record any limits on visual or listening checks.
