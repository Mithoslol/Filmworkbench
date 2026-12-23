# Four action scenes with MiniMax H3

A sea monster goes through a bridge. A meteor hits the ocean. A fight in a helicopter cuts outside twice. Two fighters rise over a viaduct and come down hard. We wanted to know how much direction each scene needed, and when a faster fight stopped making sense.

Each clip below contains the entire 16.5-second take at 1080p and 24 fps with the generated stereo sound. The title and credit add 3.5 seconds. We selected four examples from 24 first takes. For Whiteout we fixed an upscaling artifact after the initial comparison. Each example has a limitation worth watching for.

| Watch | Direction and model | What to look for |
|---|---|---|
| [Breakwater](https://github.com/Mithoslol/Filmworkbench/releases/download/v0.4.4/01_Breakwater.mp4) | Hybrid, precise | Keep an eye on the yellow bridge. It gives the fast cuts a common destination. |
| [Landfall](https://github.com/Mithoslol/Filmworkbench/releases/download/v0.4.4/02_Landfall.mp4) | Hybrid, open | Count how many times the rock reaches the water. Then follow the wave. |
| [Whiteout](https://github.com/Mithoslol/Filmworkbench/releases/download/v0.4.4/03_Whiteout.mp4) | Hybrid with WAS 1.0, open choreography, LBH 2D repair | When we come back inside the cabin, who has the upper hand? |
| [Viaduct](https://github.com/Mithoslol/Filmworkbench/releases/download/v0.4.4/04_Viaduct.mp4) | Hybrid with WAS 1.0, precise | Watch the guard give way, then look at where the fighters land. |

## Breakwater

The first prompt calls for six shots. The second calls for five, continuing the shot already in motion. We counted nine distinct cuts in 16.5 seconds, at frames 33, 67, 106, 140, 174, 254, 282, 322 and 355, starting the count at zero after the title. The yellow span stays in place long enough to make the destination clear. Spray makes the exact contact harder to see. In some other takes the creature’s head reappeared high above the water after the collapse.

The shot that matters here is the view that shows how far the serpent still has to go. In a [short sword duel](FIGHT_EXAMPLE.md), a single glance at a falling sword point can do more than another cut to the same face.

## Landfall

The open version kept one continuous chain of events from the fall to the wave. The boom comes a little early. In the tightly timed Hybrid take, the spray was already high when the cut to an aerial view showed the rock arriving again. That happened *inside* the second clip, more than a second after the join.

For a new take, we would give the next camera an event in progress. Here is a proposed revision, still untested.

> Cut overhead. A broad ring of white foam is already expanding around a towering column of spray. The dark centre widens. The outer rim races toward the lighthouse.

## Whiteout

Both exterior views are scripted. The performers have room to improvise between them. The second flight takes the camera behind the helicopter, alarmingly close to the ice. When we return to the cabin the woman takes control. The fall is clear, though the exact grip is partly hidden.

We originally held this take back. An orange and white pattern flashed beside a boot during the first half-second of the HD picture. The stage 1 preview was clean. We kept both original stage 1 clips and the soundtrack, replaced the 3D latent upscale with LBH 2D, and refined both clips again. The pattern disappeared. Some textures look a little softer. This was a targeted repair on a single sequence, using a local lab setup.

## Viaduct

We specified the launch, the block, the two landings and the mark left in the concrete. The selected take has a strong sense of weight. Watch the kick against the raised forearm. A gap briefly opens before the foot presses in again. In a freer take the fighter returned to the starting position and jumped a second time. Fast movement makes that easy to miss on a sheet of stills.

## How we tested

One RTX 5090. Four original scenes, two directions per scene and three model setups. We used the same reference set and seed pair within each scene. The pair supplies the two successive clips in a chain. It is one run per scene, direction and model combination, so these scenes cannot tell us how often any combination will win.

| Scene | Stage 1 seeds | What was left open in the freer prompt |
|---|---|---|
| Breakwater | 20126201 / 20126202 | Camera positions, blows and cutting rhythm |
| Landfall | 20126301 / 20126302 | Viewpoints and timing on the way to the coast |
| Whiteout | 20126401 / 20126402 | Moves within a planned sequence of interior and exterior shots |
| Viaduct | 20126501 / 20126502 | Moves, number of contacts, camera height and timing within a planned sequence |

The baseline was the MiniMax H3 b25–49 INT8 Hybrid. A second setup added the [WAS Singularity V3 adapter](https://huggingface.co/WAS/Minimax-h3_Singularity_v3_lora) at strength 1.0 in stage 1 only. The third used the full Singularity V3 INT8 checkpoint in both stages. We kept each take’s own history, refined in two steps, and decoded the joined picture once. Each chain contributed 226 frames from the first clip and 170 new frames from the continuation. We used the same follow-up text across model variants even when the action ran ahead of the plan. In production we would revise that text before continuing.

These are experiments. The default remains Hybrid. The original tests used a custom graph. Since v0.4.5, the [regular workflow](NEW_FILM.md#optional-was-for-an-action-scene) can use the same adapter when it is already installed, since v0.5.0 in Fast too. We have no evidence here for switching models halfway through a continuous fight.

## What we would keep

In a separate check, two fresh AI reviewers assessed 13 selected videos, including six sword duels shot with a moving camera. One reviewer saw only stage 1 and the other only HD. They agreed on whether to continue immediately in 12 cases. Only the HD reviewer flagged the mark in Whiteout before its repair. Reviewers and resolutions both differed. This was a small visual check, with no audio scoring.

Decide which change the audience has to see. Let the model choose the moves that can vary. At stage 1 watch the approach, the instant of contact and what remains after the cut. Before asking for another take, decide whether the issue changes the story, the geography or what the next clip can rely on. A clean preview still needs a technical check at full resolution.

For a continuous shot, the [courtyard orbit](ORBIT.md) shows how a second view of a location can guide a camera move.

All four scenes use original designs and fictional characters. Video and sound generated with MiniMax H3.

[Directing action](DIRECTION.md#cutting-for-action) · [Reviewing the take](NEW_FILM.md#check-continuity) · [Media terms](MEDIA.md)
