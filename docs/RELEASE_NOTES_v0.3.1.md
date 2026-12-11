# Filmworkbench v0.3.1

11 December 2026. Version [0.3.0](https://github.com/Mithoslol/Filmworkbench/releases/tag/v0.3.0) stays available.

0.3.0 made films faster and bigger: three stages, up to 4K. 0.3.1 works on what happens in front of the camera. The models and the ComfyUI setup are the same as for 0.3.0, so nothing needs downloading again.

## Better acting

- **When in doubt, quieter.** Each person gets one basic mood per scene. It changes in small steps and for a reason the viewer can see. Action and horror may be louder.
- **Lines with a reason.** In emotional moments the prompt says what goes on inside the speaker. Three blind pairs out of three, one only just.
- **Reactions.** Eyes first, then head or lips, one or two small signs. Four blind pairs out of four (one film, one person).
- **Dialogue rhythm.** Question, cut, answer. A pause lasts as long as something new happens in it, and `tools/wb_pauses.py` finds the empty ones.
- **One voice per person.** Every talking clip after the first needs a short voice sample. Three blind pairs out of three.

The director gave our last whole film 8.8 out of 10 and the acting in six short English scenes 9. The film before, made with some of these rules, got 7 to 7.5. They are different stories, so this doesn't prove the rules did it.

## Rooms and continuity

- **Two empty pictures per room**, one each way, go to H3 in every clip.
- **People in a dialogue stand straight opposite each other**, so nobody seems to swap places after a cut.
- **Start pictures show what is already true** before the first line. What is new happens in the clip.
- **Same place, same moment: keep the chain running.** A new place or a jump in time gets a new start picture.
- **No lamps hanging in the middle of a room.** H3 put them in the wrong place in close-ups.

## Sound

- **No music unless you ask.** The film keeps H3's own sound.
- **Fix:** where two clips join, quiet word endings are no longer taken for room tone and mirrored.

## Checks

Reviewers now look for the visible reaction, mood jumps and empty pauses. The examples in the docs now pass both room pictures to H3.

## Tips from the English scenes

Seen in one or two scenes each, so try them, don't trust them:

- **Spots on the skin?** Make the portrait with clean, even skin. One clip rendered twice with the same seed had far fewer dark spots with the clean portrait.
- **A face far away looks smeared?** Bring the person nearer. A character sheet and 4K helped only a little.
- **A scream sounds shrill?** Give the person words to shout.
- **Horror or comedy feels flat?** Plan one peak and build up to it. Not tried in a whole film yet.

## How long it takes

A three-minute film on an RTX 5090, measured on one film with 0.3.0 (22 clips, pictures, reviews and retries included):

| Stage | This stage | Since the start |
|---|---:|---:|
| 1. Fast film, 960×544 | 2:06 h | 2:06 h |
| 2. 1080p | 1:16 h | 3:22 h |
| 3. 4K | 2:16 h | 5:38 h |

## Known issue in 4K

In one of 70 clips the 4K enlargement broke a few frames: a coloured ball of pixels and smears. Watch the 4K film once, since the 1080p version of that clip was clean. Swapping the 2D latent upscaler for the 3D one repaired that clip. It isn't built in yet.

## Limits

Few films, one director, one graphics card. Some stiffness remains and is probably a limit of the model.
