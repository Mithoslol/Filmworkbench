# Fast

Ask for **Fast** when you want a finished film sooner and can live without the last bit of detail. The people keep their pictures and voices, scenes can run on through several clips, and you get one 1080p file. If you may want a refined 1080p or 4K version later, choose [Quality](STAGES.md): a Fast film can't be raised.

| | Fast | Quality | Quick HD |
|---|---|---|---|
| Rendered at | 1344×768, 4 steps | 960×544, 8 steps, then refined at 1920×1088 | 960×544, 8 steps |
| 1080p file | Enlarged on the CPU | Refined by H3 | Enlarged on the CPU |
| Raise it later | No | Yes, up to 4K | Yes |
| Faces far from the camera | Better than Quick HD | More refinement, results vary | Weakest |
| Extra models | None | – | None |

Fast uses the files you already have for Quality stage 1. [Times and what we tested](#what-we-know) are below.

## Start a film

```sh
python tools/workbench.py doctor --mode fast --comfy-root "COMFY" --online
python tools/workbench.py init projects/ferry --mode fast --family FAMILY --brief "Two sisters take the last ferry"
```

Then follow [the normal workflow](NEW_FILM.md), with the same [film rules](FILM_RULES.md), pictures and checks. Only these things differ:

1. **A scene is reviewed in one piece.** The runner renders all clips of a scene, turns them into one video and stops for your review of `s1decode-0`, `s1decode-1` and so on. This one review covers [checks 3 and 4](FILM_RULES.md#6-the-five-checks-must). Listen closely to the first words after each join.
2. **Have every prompt of a scene ready before its first clip.** They are checked together, and `run` doesn't stop between the clips. If you change a prompt after that check, it asks for a new one. Write a continuation from the state the clip before is meant to reach.
3. **To correct a clip, name it:** `retry PROJECT --job s1-2-1 --note "what was wrong"` sets aside the second clip of the third scene and everything after it in that scene. Once the whole film has been put together, finished scenes that [don't depend on it](NEW_FILM.md#retake-part-of-a-scene) stay. Before that, all later work goes too.
4. **A continuation repeats 22 frames** (0.9 s), not 56. With 277 frames you get 255 new ones. In the [timing formula](FILM_RULES.md#2-dialogue-rhythm-must) use 1.5 seconds as the start of a continuation.
5. **Accepting `preview` finishes the film.** The runner evens out the loudness and exports the 1080p copy. If that export fails, `run` makes it again. Sound options work here too: set [`finish`](NEW_FILM.md#finishing-options), then retry `preview`.

A scene can hold ten clips if the free RAM allows it. `check` tells you. Four clips of 277 frames need about 19 GB.

## Voices

Give every person a sample before the first scene. In Fast the second clip of a scene is rendered before anyone has heard the first, so there is no good moment to cut one from the film.

1. Make a small Fast project just for casting, with one calm sentence of about five seconds per person. Two short sentences often get a long pause between them, which is useless as a sample. From the second person on, add `"voices": []` and `"voice_debut": "NAME"` to the clip, because no sample exists yet.
2. Choose the voices you like. Cut 4 to 5 seconds per person, one voice only:
   ```sh
   python tools/workbench.py voice projects/ferry --clip CASTING_CLIP.mp4 --at 1.2 --seconds 4.5 --name anna.wav
   ```
3. List the sample in `voices` from the person's first line. The command also notes where it comes from, so a later retake doesn't have to redo other scenes because of it.

**Two similar voices need care.** In our pilot film two older men drifted towards each other. Their samples were only two seconds long. Choose voices that differ clearly in pitch and pace, and compare them in their first shared scene.

## Prompts that worked

- Write cuts as `[Shot 2] Cut to a medium close-up of ...` without clock times.
- Say again after each cut where the person is and how they stand: `still at the iron wheel on the right`.
- Keep **one fixed thing** beside the person in every close-up, the rest softly out of focus. This stopped faces from looking pasted in front of a moving background. Say **which side of the picture** it is on, in every shot and every clip: `the winch behind him at the right edge of the picture, he looks to the left`. With only `beside him` it changed sides in the next clip.
- On the way back to the wide view, write `in exactly the same framing as the first shot`.
- The start picture is optional here. Without `image`, the empty view of the place in `refs` sets the scene. Then compare the first wide shot with that picture before a scene that builds on it starts.

## What we know

One film made this way in our lab: 9 minutes, 29 scenes, four places, two women and two men. The maintainer gave it **8 out of 10**: close to Quality, much faster, and the places held together well. The weak points were moments that ran too long, a jump that wasn't clear, a winch whose cable never clearly led to the ferry, and the two men's voices. Most of these come from planning. The [film rules](FILM_RULES.md) now cover them, for Quality too.

- **Time on an RTX 5090:** one dialogue scene of two joined 277-frame clips, made both ways. Fast took 4.0 minutes for 22 seconds of film, Quality up to its 1080p master 8.6 minutes for 21 seconds. Per second of film, Fast was 2.3 times as fast. An independent reviewer, watching without sound, preferred Fast for this scene: Quality had slightly finer skin and beards, Fast kept the room steadier. Retakes, planning and reviews come on top.
- **The nine-minute lab film** took 64 minutes for the clips used, about 102 with retakes. It ran with a faster attention add-on for RTX 50 cards that this version doesn't need or use.
- **Two men with similar voices can still be confused.** In our one pair of runs, a voice measurement could hardly tell the two brothers apart, in Fast or in Quality. Quality also left out one line and gave another to the wrong man. Give them clearly different samples and listen to every line.
- **Not tested:** other graphics cards, a series over several episodes.
- **Fights work.** We ran two scenes, a helicopter cabin with two cuts outside and a kung-fu exchange in a dojo, each as two joined clips with several cuts. An independent reviewer watched blind, without sound, and would have used three of the four open takes with the standard recipe as they were. The fourth had a small jump inside a shot. In the one scene we also had in Quality, that reviewer put Fast ahead. The director, also blind, found the versions very similar and leaned towards Quality. Some blows looked unnaturally fast, and in the helicopter the two circled each other too long before the next attack. [Leave the single blows open](DIRECTION.md#cutting-for-action): prompts that spelled out every move left the fighters standing. An 18-second fight took about 3.5 minutes.
- **WAS** can be switched on [for a fight](NEW_FILM.md#optional-was-for-an-action-scene) and costs no measurable time. It gave us the liveliest dojo take, but in both helicopter takes the man's footing went wrong. Start without it.

## The older pi-H3 mode

Until 0.4.9 `--mode fast` meant pi-H3. It needs its own models and takes no voice samples. Films you started with it go on as before. For a new one use `--mode pi-h3`: [how it works](PI_H3.md).
