# Filmworkbench: AI short films with MiniMax H3 and ComfyUI

**Open the unpacked folder in Claude Code, OpenAI Codex or your local agent and write your idea in your language.** You can ask for help before installing anything.

> Make a three-minute film: a woman brings her late father's pocket watch to an old watchmaker, and he recognises it.

If your agent doesn't read project instructions automatically, start with `Read AGENTS.md.` The agent checks what you have and asks before installing, downloading, uploading private material or spending money. Even without video models you can work on the story and [picture plan](docs/IMAGES.md).

The agent plans the shots and checks each clip. MiniMax H3 renders video and sound on your graphics card through ComfyUI. By default, the agent and the characters use your language. You can ask for a different dialogue language. We tested German films and short English scenes.

**[Download v0.3.3](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.3.3.zip)** · [What's new](#whats-new-in-v033) · [Current development snapshot](https://github.com/Mithoslol/Filmworkbench/archive/refs/heads/main.zip) · [Example clips](examples/README.md) · [Older version 0.3.2](https://github.com/Mithoslol/Filmworkbench/releases/tag/v0.3.2)

## Three stages

A film is made of short clips. Stage 1 makes all of them, so you get the whole film early. You can stop there, or let it become sharper.

| Stage | What you get | Time for a 3-minute film, from the start |
|---|---|---|
| 1 | **Fast film**: the complete film with sound, 960×544 | about 2 hours |
| 2 | **1080p master**: the same film in full HD, 1920×1080 | about 4 hours |
| 3 | **4K**: the same film in 3840×2160 | about 6 hours |

A normal request runs through stage 2. You can continue a quality film later if you keep its inputs, project and ComfyUI outputs, including latents. For 1080p or 4K, check that [each scene fits stage 2](docs/STAGES.md#planning-numbers) before you film it.

The targets come from one test film (3 minutes, 22 clips, RTX 5090), which took 2:06, 3:22 and 5:38 hours.

## What it solves

- **Long films from short clips.** Clips in a scene continue from one another instead of starting over.
- **Consistent characters and rooms** across shots, with dialogue, shot and reverse shot.
- **Faults caught early.** We counted 67 faults a viewer found in twelve AI films and built five checks around them. [Which faults, which checks](docs/WHY_THESE_CHECKS.md)
- **Sharper later.** The same takes become 1080p and 4K.

None of this is perfect. Acting has become much better, but a line or a face still goes stiff now and then. [What helps](docs/WHY_THESE_CHECKS.md#still-open-robotic-acting)

## What you need

- **Graphics card:** tested only on an NVIDIA RTX 5090 (32 GB) with 128 GB RAM on Windows. See [smaller cards](docs/SETUP.md#smaller-cards) for limits.
- **Disk:** about 55 GB of model files for stages 1 and 2, plus 24 GB for 4K. Allow twice that while downloading.
- **For autonomous production**, an agent with file and terminal access, vision and an independent reviewer. You can also approve work step by step.
- **Pictures** of the characters, rooms and scene openings, typically 10 to 20 for three minutes. Use existing pictures, an authorized image tool or your own local workflow. [How to prepare them](docs/IMAGES.md). The times above assume the agent makes them.
- **The models.** You download them for free from their makers. Check that their licences, above all that of MiniMax H3, allow your use.

## Start

1. [Download the v0.3.3 release](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.3.3.zip) and unpack it.
2. Open the folder in your agent and describe the film. See [starter prompts](docs/STARTER_PROMPTS.md) for your client. Add "work with me step by step" to approve each clip.
3. Follow [Setup](docs/SETUP.md) with your agent for any missing parts. A first installation can take a while, mostly downloads.

## What's new in v0.3.3

**Director's note.** What can the characters do only here? The last ferry sounds its horn. Two friends run for it, then one stops. The [directing guide](docs/DIRECTION.md#let-the-setting-shape-the-scene) offers ways to open or close on a place, make a journey count and let the surroundings shape the acting. Your agent can use these ideas before making pictures. No extra shots or checks are required. [Release notes](docs/RELEASE_NOTES_v0.3.3.md)

## What's new in v0.3.2

The [setup guide](docs/SETUP.md) helps your agent find existing models and explain what's missing. If you add a take after assembling a film, the workbench now flags an outdated preview or fast master and tells you where to resume. The 4K installer also accepts custom model paths. [Release notes](docs/RELEASE_NOTES_v0.3.2.md)

## What's new in v0.3.1

**Believable acting.** This version is about people, not pixels. Stiff acting is our biggest open point, so most of our tests since 0.3.0 went there:

- **Dialogue with rhythm.** People answer when they should and stop waiting for the clip to end. Silences stay only as long as something happens in them.
- **Feelings with a cause.** Each person has one basic mood per scene, which changes in small steps and for a reason you can see. In emotional moments the prompt says what goes on inside the speaker, not just "sad" or "loud".
- **Rooms that hold.** Two empty pictures per room go to H3 with every clip, so the reverse shot shows the same room.
- **Voices that stay the same**, through a short sample per person.

Our last test film got 8.8 out of 10 from its director. The one before it, made with some of these rules, got 7 to 7.5. They are different stories, so this doesn't prove the rules did it. [Release notes](docs/RELEASE_NOTES_v0.3.1.md)

## What's new in v0.3.0

**A faster way to a full-quality film.** In v0.2.0 a film passed many separate reviews. On one test film that took almost 7 hours just to reach the first complete cut. On another film of the same length the new path took about 2, because:

- **Fewer review layers.** One agent plans and makes the film. A fresh reviewer, who hasn't seen the work before, makes five checks: plan, pictures, each clip, each scene and the finished stage 1 film. Stages 2 and 3 only get a technical check. Our test viewer gave the heavily reviewed film 8.5 out of 10 and the new one 8. We think the saved hours are worth it.
- **Better start pictures instead of more reviews.** Many faults in our test film (a prop that changed, a room that drifted, people looking past each other) were already in the start pictures. So there are three new rules: build every start picture from the empty room (now from [two empty views](docs/FILM_RULES.md#two-views-per-room-must-stages-1-to-3), which H3 sees as well), compare all start pictures of a room before rendering, and draw one picture per state of a prop. [How](docs/STAGES.md#three-rules-for-pictures)
- **Three stages you can combine**, with a command to continue later.
- **Larger first picture.** Stage 1 now renders 960×544 instead of 864×480, so stage 2 is an exact doubling.
- **4K without visible steps.** The old 4K path joined short pieces, and you could see a small jump about every three seconds. Now each clip is refined in one piece and all joins are blended.

**Why not the pi-H3 fast mode?** pi-H3 is another video model, used for quick films since v0.2.0. It makes a good-looking film in one to two hours and stays available. But its picture can't become true 1080p or 4K later. The new stage 1 can.

**What stayed:** everything we learned about scenes. Dialogue with reverse shots, returning to a room, changing props, cuts inside a clip, voices that stay the same, genre styles and music are all still there. See [directing](docs/DIRECTION.md).

**What to expect.** A watchable three-minute film with dialogue, made without you, that looks good but not flawless. In our test film a background changed in one scene. Its 22 clips took 32 tries. Read the [full release notes](docs/RELEASE_NOTES_v0.3.0.md) for limits.

## Other ways to make a film

| Say | What happens |
|---|---|
| "stop after stage 1" | Fast film only. To keep 1080p open, [plan for stage 2](docs/STAGES.md#planning-numbers). |
| "in 4K" | Straight through to stage 3. |
| "fast mode" or "pi-H3" | The older [pi-H3 fast mode](docs/FAST.md), 1344×768. It needs its own models. It can't be raised to stage 2 or 3. |
| "with full review" | The [v0.2.0 quality path](docs/NEW_FILM.md#full-review) with more review steps. Slower. |
| "step by step" | You approve the plan and every clip. |
| "one clip" | A single clip, shown directly. |

## More

[Stages](docs/STAGES.md) · [Setup](docs/SETUP.md) · [Starter prompts](docs/STARTER_PROMPTS.md) · [Film rules](docs/FILM_RULES.md) · [Why these checks](docs/WHY_THESE_CHECKS.md) · [Directing](docs/DIRECTION.md) · [Pictures](docs/IMAGES.md) · [Technical workflow](docs/NEW_FILM.md) · [What was tested](docs/VALIDATION.md) · [Times](docs/PERFORMANCE.md)

Older example recipes and their replay tools are still here: [example quickstart](docs/QUICKSTART.md), [recipes](recipes/README.md).

[Code licence](LICENSE) · [Media terms](docs/MEDIA.md) · [Credits](docs/CREDITS.md) · [Releases](docs/DISTRIBUTION.md)
