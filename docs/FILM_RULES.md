# Film rules

These rules apply to every film, in all three stages (fast film, 1080p, 4K) and in the older fast mode. Stages 2 and 3 keep the content of stage 1, so everything here is decided and checked in stage 1.

| Level | What it means | Applies to |
|---|---|---|
| **Must** | Do it, or note in the plan why this film can't | Dialogue rhythm, emotional moments (section 3), the five checks |
| **Choose** | Pick a form, and give the reason in one sentence in the plan | Scene forms, camera |

No rule stops an autonomous film. After three tries on a clip, simplify it, go on, and report what stayed open.

## 1. Prompt format: the official guide

Before the first prompt of a film, read MiniMax's own guide once (a local copy is fine). It defines the sections, tags and camera words for H3.

- [Skill overview](https://github.com/MiniMax-AI/MiniMax-H3/tree/main/skills/h3-prompt-writing)
- [Basics](https://github.com/MiniMax-AI/MiniMax-H3/blob/main/skills/h3-prompt-writing/references/base-en.txt)
- [With reference pictures](https://github.com/MiniMax-AI/MiniMax-H3/blob/main/skills/h3-prompt-writing/references/ref-en.txt)

Where the guide and Filmworkbench's own instructions differ, follow Filmworkbench.

## 2. Dialogue rhythm (must)

H3 speaks at a fixed pace, in German about 0.28 seconds per word. It doesn't stretch a line to fill the clip. The rest is silence in which people stand still, and that looks robotic. In one test film no talking clip had more than one speech: roughly 39 seconds of speech in 181 seconds of film, with gaps of around 5 seconds.

1. **Write the exchange first**, then divide it into clips. Keep a question and its answer in the same clip.
2. **Fit the clip to the talk.** Seconds needed = start + words × 0.28 + 1.2 per change of speaker + 1 at the end. Start is 0.5 in the first clip of a scene and 5 in a continuation. Multiply by 24 and round up to a valid length (124, 141, 158 … 345). So 243 frames hold about three short lines in a first clip, but only one or two (about 10 words) in a continuation. For more, use 260 to 345 frames. Prefer fewer, fuller clips: many short ones cost more renders and checks.
3. **Line, cut, answer.** Put the cut where the line should end, plus 0.3 s. Cut to a close-up of the person who answers, and write `Right after the cut, ... answers at once`. Aim for 1 to 1.5 seconds between speakers.
4. **In a continuation clip** the first 56 frames (2.3 s) repeat the clip before. Start the first line at second 5; the lines after it follow closely. A join therefore costs about 4 seconds without speech. Put it where the scene can use a reaction or an action, never between a question and its answer. This silence alone is no reason to retry.
5. **Stay on the listener** for two to three seconds after a line that hits (advice, hardly tested). A pause needs a reason that can be seen: a look, a decision, a hand movement that belongs to the talk.

Rules 2 and 3 together won a blind test against the old form, but with one scene in the first clip of a chain. In continuation clips they are untested. Fast mode cuts its clips differently, so there rule 4 doesn't apply.

## 3. Acting

- **One small behaviour per line.** Write how the line is said and what the face does, next to the line: `raising his eyes as he begins, says in a low, tight voice: <d>...</d>`. Keep it plain: ordinary lines need nothing more.
- **Emotional moments (must).** When someone is moved, or reacts to what they hear or see, in a close-up or medium shot, write the reaction as it unfolds: the eyes first, then the head or lips. Use one or two small signs, never more. Add one quiet breath to `overall_soundscape` and, if the person speaks, the tone of the line. Nowhere else: not in wide shots, not in ordinary talk. The plan marks these moments.
  - Listener: `When he has finished, her eyes move first, down to the watch, then her head follows a little, and she swallows once.` Sound: `one quiet breath from <Subject 1> after the line`
  - Speaker: `Her eyes react first, widening on the photograph; only then her lips part with one short, caught breath.` Line: `says almost in a whisper, unsteady with disbelief: <d>...</d>`
  - This won four blind pairs out of four (one film, one person, two moments, stage 1).
- **Cause, cut, reaction.** Show the cause, then cut to a close-up of the reaction. The person keeps the same place and looks in the same direction.
- **Give listeners something to do**, calmly: lips closed, breathing, eyes on the speaker. Give hands a task or a place.
- **Don't overdo it.** Lists of gestures, extra blinking and strong emotion words made people fidgety in the tests.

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

The [example recipes](https://github.com/martinsommer3-oss/Filmworkbench/tree/main/recipes) contain the prompts and pictures. They were made with an older runner: copy the form and the prompt style, not the commands or settings. Each has worked at least once; none is a guarantee.

Inside a continuous scene, never insert a shot that was rendered separately.

## 5. Camera (choose)

A camera that holds still is the safe default. Name the move, its size and speed, and what the picture ends on. Tested in short silent clips, stage 1:

| Reliable | Worked in a smaller test | Unreliable or unclear: check the result | Avoid |
|---|---|---|---|
| Over the shoulder, low angle, high angle, insert of an object, wide shot, push in, pull out | Zoom in, arc shot, roll | Truck (sideways), pan, pedestal, tilt followed by a cut, shift of focus | Point of view through someone's eyes |

A move that shows something outside the start picture makes H3 invent the room. In a known room, cut to a prepared picture instead. Don't circle around a quiet person (advice, untested).

## 6. The five checks (must)

Each goes to a fresh reviewer who names only what a viewer would notice. A fault in the room, eyeline, position or a prop's state is always a fault to fix, never just a remark, even if the plan leaves it open. If it still shows after three tries, go on and report it.

The checks have limits, so that they don't eat the time:

- **Checks 1 and 2:** one round of corrections.
- **Check 4:** at most one retry per scene, and only if a viewer would lose the story or the place. Otherwise note it for check 5.
- **Check 5:** at most two rounds for the whole film.
- **A retry renders all later clips of the scene again.** Weigh that.

| When | What is checked |
|---|---|
| **1. Plan** | Dialogue rhythm (section 2) for every talking clip. Can a viewer follow who wants what, and why things change? |
| **2. Pictures**, before the first clip of a place | All start pictures of the place side by side, with the room map and the reference pictures. Same people, age and clothes? Same room from each direction, with furniture at the same height? Do people look at each other? Is each prop in the right state? |
| **3. Every clip** | Does each person look at whoever they talk to? Furniture height and positions as in the map? Prop state? One of each person? Does a silence over 3 seconds have a visible reason? |
| **4. Every finished scene**, as a whole | Cuts and joins: actions shown twice, jumps in position, light or speed. Do this while the next scene renders. |
| **5. Whole stage 1 film**, first without the plan | The reviewer gets only the pictures and the transcript, and writes down what the story is and where they stumbled. Only then do they read the plan and compare. Fix only the serious faults: the story is lost, or a fault in the room, eyeline, position or a prop is visible at normal speed. |

Check 5 works best that way round: in a test on six films, a reviewer who watched first, with a transcript, found 16 of 28 faults the director had named. An earlier check that started with the plan, without a transcript, found none fully and six in part. The first reviewer also named many faults that didn't matter.

Reviewers see frames and read a transcript. They can't judge how a voice sounds.
