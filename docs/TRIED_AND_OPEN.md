# What we tried, and where we're stuck

Make it faster, add more reviewers, train it on fights: we tried these too. This page says what happened, so that you or your agent don't have to start from zero. It's background and changes nothing about how a film is made. For that, see [Stages](STAGES.md) and [Film rules](FILM_RULES.md).

| Question | Short answer |
|---|---|
| [Why not faster? Why not pi-H3 1.5?](#why-not-faster-why-not-pi-h3-15) | Two quicker ways tried. One broke too easily, the other isn't checked enough yet. |
| [Why not more reviewers?](#why-not-more-reviewers) | We had more. The faults that bothered the viewer got through anyway. |
| [Why do fights look wrong?](#fights-and-other-action) | The video model's weakest point. A precise prompt helps most, then retakes. |
| [Why does the acting go stiff now and then?](WHY_THESE_CHECKS.md#still-open-robotic-acting) | Much better than it was. Probably in part a limit of the model. |

## Why not faster? Why not pi-H3 1.5?

**Since 0.5.0 there is a faster way that held up over a nine-minute film: [Fast](FAST.md).** It uses the Quality model with four steps at 768p. What follows is what we tried before.

On 15 December 2026 we made the same three-minute film in two quicker ways. These were lab workflows. The [Quick HD export](STAGES.md#quick-hd) added in 0.4.0 enlarges an accepted stage 1 film on the CPU. Regular films keep all five checks. The [eight-second trial](HARDWARE.md#3-the-short-trial) decodes both clips together before preview assembly. The Quick HD export needs only the accepted preview. The timings below apply only to the experiments.

| | Ultra-fast experiment | Quick HD experiment |
|---|---|---|
| **How** | pi-H3 1.5 with two steps, without DWD, 1344×768 | The stage 1 render (eight steps, 960×544), each scene decoded in one piece and enlarged to 1080p. No stage 2. |
| **First pass of all eight scenes** | 13 min | 33 min |
| **Start to finished film, with retakes** | 26 min | 45 min |
| **Verdict** | Left out | Open. It looks better, but isn't checked enough. |

Both times are from one film on the RTX 5090. Two finished portraits were reused, there were no room or start pictures, and the review was shortened. Quick HD also reused the finished script. That is why these times can't be set against the roughly two hours of a [stage 1 film](PERFORMANCE.md), which include the pictures, the five checks and 10 retries.

### Ultra-fast with pi-H3 1.5: left out

It is very quick, and quiet scenes can look good. But it breaks too easily:

- **Voices.** Scraps of speech nobody wrote, swallowed syllables, and one line that lost its "not" and said the opposite. Four retakes in eight scenes.
- **People.** The same person appeared twice in one picture. Faces also kept less of the portrait than in stage 1.
- **Action.** A runner passed through a railing. Two skaters lost each other's hands at a cut.
- **No way up.** A pi-H3 film can't go on to stage 2 or 3.

The package does have a pi-H3 route, the older [pi-H3 mode](PI_H3.md). It uses pi-H3 1.5 with DWD and joins clips in another way. It isn't the default either, and its limits are on that page.

### Quick HD experiment with a shorter review

The maintainer liked it better than pi-H3: slightly in dialogue, clearly in a sprint and on the ice. Still open:

- It has only had the shortened review, not the [five checks](FILM_RULES.md#6-the-five-checks-must).
- Twice a whole sentence disappeared. It was spoken in the 56 frames that are cut off where two clips join.
- At one join the runner jumped back. Scraps of speech nobody wrote turned up here too.
- A sword fight and a jump with a roll failed in both ways.

For a regular film ask for [Quick HD](STAGES.md#quick-hd). Keep the original inputs and latents if you want to refine the same takes later.

### A smaller video model?

We tried the same Hybrid video model in the smaller NVFP4 format. It was hardly faster, and in three of three comparisons the picture was clearly worse, with streaks and melting shapes. The smaller *text encoder* is a different matter: see [Your computer](HARDWARE.md#2-pick-the-files).

## Why not more reviewers?

We had more. In twelve films from late November, reviewing took about as long as rendering or longer: 0.9 to 4.8 hours per film, against 0.6 to 2.6 hours on the graphics card. The reviewers did find real faults. But of the 67 faults the director then named in the finished films, they had objected to two. [That count](WHY_THESE_CHECKS.md#where-the-numbers-come-from) led to today's five checks: fewer, with clearer questions.

**Today's reviewers are good, but not faultless.** On 15 December we took twelve close calls from four films. In each, one take had been rejected and another had gone into the film. The director watched both without knowing which was which.

| What the director preferred | Pairs |
|---|---|
| The take in the film | 8 |
| The rejected take | 3 |
| Neither | 1 |

In eight of the twelve, both takes would have done. In two only one would, and both times it was the one in the film. We chose close calls on purpose, so this is not an error rate.

**The limit is how AI models watch a film.** Ours see still frames and read a transcript. Motion, timing and the sound of a voice slip past them. Showing a model the video itself didn't help: in a small test in November, Gemini 3.1 Pro, at one frame per second, found no more of the director's faults than a reviewer with still frames, and it reported faults in all five clips that had none. Both missed most of them.

So we keep the reviews light and put the care into the plan and the pictures, where a fault costs minutes. Another layer of reviewers is not where we expect the next step. A model that really understands moving pictures could change that.

## Fights and other action

This is where H3 itself is weakest. It can work: a sprint and a stick fight, two clips each, got 8 to 9 out of 10. But you can't count on it, least of all when nobody is there to choose the takes. In twelve test clips of chained fights, the weapon stayed the same in one; mostly it vanished for a moment around the hit. Of 16 hits, 2 could clearly be made out. The outcome usually did arrive: a fall, a lost sword.

What we tried in November, with two fight scenes and mostly in blind pairs:

- **Action LoRAs.** More speed and more blows, and the director preferred them in three of three pairs. But a crowbar held in one hand vanished with them in two of two clips, and stayed without them. For fights over several clips we dropped them.
- **[Singularity V2](https://huggingface.co/WarmBloodAban/Minimax-h3_Singularity)**, a community version of H3 tuned for more action. Livelier, but it adds blows nobody asked for. Against our usual model with action LoRAs it won two pairs and lost two. For running and jumping our usual model won three of three.
- **The prompt.** This helped most, in three of three pairs. Say who does what, with which hand or weapon, and how it ends: it hits, it's parried, he steps back. "They fight fiercely" gives the same blow again and again.

Our [four action scenes](ACTION.md) and [courtyard orbit](ORBIT.md) show how we chose between a cut and a camera move. Try Hybrid first. If a rapid combination looks stiff and the number of blows can vary, the WAS Singularity V3 adapter at 1.0 is worth comparing on a separate take. Check for extra strikes, lost weapons and changes of face. The experiment used a custom graph. The [standard Quality runner](NEW_FILM.md#optional-was-for-a-quality-scene) now supports that stage 1 choice for a whole scene. No mid-chain switch.

**For fights across several clips**, plan one contact per clip that the story needs, seen from the side, with the run-up and outcome written out. The blows around it can stay open ([why](DIRECTION.md#cutting-for-action)). Use close-ups between exchanges. A hit right after a join failed four times out of four. Allow time for retakes.

**For a single short duel**, we liked a high block, a glance down and a low parry. The [full prompts](FIGHT_EXAMPLE.md) show both the revised exchange and an earlier one with a countercut. The revised version worked on Hybrid without combat LoRAs. The [comparisons](VALIDATION.md#v043--a-short-duel-and-the-choice-of-model) leave the shot count and exact timing open.

**[Singularity V3](https://huggingface.co/DataifyResearch/Minimax-h3_Singularity_V3/tree/84f681f33ae00fe194b508392da926555b502e95)** gave some performances more fluidity and a longer battle more impact. We tested the community INT8 model in both stages. Reactions could become exaggerated, people rushed towards each other and weapons still drifted. In close-ups and turns we often preferred Hybrid for resemblance to the original portrait. Hybrid remains our default.

### Optional repair for a smeared turn

During a fast midair roll in one anime fight, the fighter’s head blurred into her sleeve. We compared two HD renders from the same stage 1 take. In a custom workflow, we applied [De-Smear V2](https://huggingface.co/BobMcoy/MinimaxH3_Temporal_Upscaler4x) at 4× temporal resolution to 17 frames within one shot. We ran two local DMAD steps before the usual stage 2 upscale and refinement. Both versions played at 24 fps.

At one-sixth speed, the head and sleeve were easier to tell apart for two frames. At normal speed the difference was barely noticeable. The repair also changed an arm pose. If a key movement is hard to follow, it may be worth comparing both versions at the intended playback speed. This was a single experiment outside the standard runner.

## How much is behind this

Since late September 2026 we have rendered about 4,000 different clips, finished about 40 films of two minutes or more, most of them around three, and written down about 2,700 judgements and remarks on them. That covers a lot of dead ends. These are one director’s projects on one computer. Some comparisons also used independent AI reviewers with the model names hidden.

Got further with one of these? Tell us in an [issue](https://github.com/Mithoslol/Filmworkbench/issues), with the model files, the settings and a clip.
