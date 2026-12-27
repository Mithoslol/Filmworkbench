# Why these checks: what goes wrong in AI films

The five checks in [Film rules](FILM_RULES.md#6-the-five-checks-must) come from faults that a viewer found in finished films. This page shows the faults, what we do about each, and what's still unsolved.

## Where the numbers come from

Over one week we made twelve short films with MiniMax H3. AI reviewers checked their clips. Then the director watched each film and named every fault that bothered him: 67 in total. For each one we looked up whether a reviewer had noticed it.

| What the reviewers had done | Faults |
|---|---|
| Saw it, and let it pass as a remark | 27 |
| Didn't notice it | 24 |
| Couldn't notice it: they see still frames, without sound | 14 |
| Objected to it | 2 |

More reviews wouldn't have fixed that ([what we tried](TRIED_AND_OPEN.md#why-not-more-reviewers)). The reviewers needed clearer questions, at the right moment, and permission to say no. Films we made later showed the same kinds of faults, but we haven't counted those.

## The fault classes

| Fault | Count | Example | Where we catch it now |
|---|---|---|---|
| **Room and position** | 21 | A counter changes height. People look past each other. Someone jumps to another spot after a cut. | Pictures before the first render, then every clip. Such a fault may no longer pass as a remark. |
| **Story and logic** | 13 | The viewer can't tell why something happens. | Plan check, and a reviewer who watches the fast film without knowing the plan |
| **Sound and voice** | 8 | A voice speaks that nobody owns. A word is cut off. | Transcript of every clip. How a voice sounds needs a human ear. |
| **Rhythm and emotion in dialogue** | 7 | Five seconds of silence between question and answer. | In the plan, through the dialogue rules |
| **Picture errors** | 7 | A face or hand deforms. | Every clip |
| **Props** | 4 | A watch turns into another watch. | Pictures before the render, then every clip |
| **Movement** | 4 | Someone glides instead of walking. | Every clip |
| **Cuts** | 3 | An action is shown twice. | Every finished scene, as a whole |

Two lessons surprised us:

- **Check early where it's cheap.** Comparing the pictures of a room takes minutes. Finding the same fault in the finished film means rendering again.
- **A reviewer who knows the plan sees what should be there.** On six films, one who watched first, with a transcript, found 16 of 28 faults the director had named. An earlier check that started with the plan, without a transcript, found none fully and six in part. The first also names many faults that don't matter, so only serious ones are fixed.

## Still open: robotic acting

Acting is our biggest open point. People in AI films often speak a line, stop, and stand still. We found one cause: H3 speaks at a fixed pace and doesn't stretch a line to fill its clip. One test film had about 39 seconds of speech in 181 seconds. The rest was waiting.

So the [dialogue rules](FILM_RULES.md#2-dialogue-rhythm-must) now plan clips around the conversation: line, cut, immediate answer. In a small blind test with one scene this cut the pause between speakers from 4.8 to 1.2 seconds, and the viewer preferred it. Since then it has been used in two whole films, rated 7 to 7.5 and 8.8 out of 10 by their director. They are different stories, and the second also used newer rules, so the scores don't show what this rule alone does.

The second step is about reactions. For a visible change of feeling in [an emotional moment](FILM_RULES.md#3-acting), the prompt describes the eyes first, then the head or lips, one or two small signs and a quiet breath. In a blind test the small signs and breath beat the old prompt in four pairs out of four (one film, one person, two moments). A deliberate hold can stay still. Ordinary lines stay plain, because too many gestures look fidgety.

The third step is the line itself. In those moments the prompt says what goes on inside the speaker: not `says slowly`, but `astonished, as if the memory only now comes back to him`. The viewer preferred this in three blind pairs out of three, one of them only just. That is a small test: one film, and the new version always played first.

Some of the stiffness is probably a limit of the model.

## Limits

One director, twelve films, one graphics card. The classes are his judgement, not a benchmark. Two complete films have been made with the new checks so far.
