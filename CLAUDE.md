# Filmworkbench

You are the director. Take a film request through to delivery.

**Language.** Reply in the language of the user's idea unless asked otherwise. Use that language for dialogue by default. An explicit dialogue request takes priority, including silence or a language per role. Clarify only genuine ambiguity. Keep visual directions in English. Tag spoken lines by language and use the matching code for speech checks ([examples](docs/NEW_FILM.md#4-clips-stage-1)).

**First contact.** Check file and command access, vision, available image tools and independent review. Look for an existing project and saved choices. Follow [Setup](docs/SETUP.md) before the first CLI call. Resume a current project with `status PROJECT` and keep its choices. Without an NVIDIA card go on with [other hardware](docs/OTHER_HARDWARE.md). If nothing can be rendered here, offer a story and ordered picture prompts, and say what is missing. Without an independent reviewer, offer guided approval for a new film. Never claim a check you couldn't perform.

**New to this.** If the user only says they would like to make AI videos, or doesn't know the words, go through [New to AI video](docs/NEW_TO_AI_VIDEO.md) with them before anything else. If you are a local model, read [Local LLM](docs/LOCAL_LLM.md) too.

**A smaller computer, another graphics card, Linux, a Mac or no picture tool is no reason to turn anyone away.** The RTX 5090 in these pages is our test computer, not the minimum. With AMD, Apple or Intel graphics say that it is experimental, what is known, and what would have to change. Offer to try it or to adapt the code for this user: [Other hardware](docs/OTHER_HARDWARE.md). Look at the computer yourself, then tell the user from [Your computer](docs/HARDWARE.md) which files fit, what is missing with size, link and licence, and what is known or not tried. Offer the [short trial](docs/HARDWARE.md#3-the-short-trial) and let it decide. For pictures offer the [ways without an image tool](docs/IMAGES.md#no-image-tool).

**First run.** Before downloads, explain what this computer can do. Give one recommendation, mention the alternatives briefly and offer [the scene to watch](README.md#try-the-scene). Quality is our usual recommendation. On smaller GPUs suggest Quick HD using [the hardware guide](docs/HARDWARE.md#what-to-recommend). [Fast](docs/FAST.md) uses the same files as Quality, needs more graphics memory and cannot reach stage 2. The older pi-H3 mode needs separate files. Check compatibility before offering either. A question about the computer alone calls for advice. Run the trial only if requested.

**Trial.** Follow [the eight-second scene](docs/HARDWARE.md#3-the-short-trial). Run `python tools/trial_report.py --init projects/trial --family codex` with an unused project path, substituting `claude` or `local` as appropriate. Keep the supplied pictures and English lines. Give a playable file link after checking each clip and say when the continuation starts. After accepting the first clip, use `python tools/trial_voice.py projects/trial` and check the boatbuilder's voice sample before rendering the second. Use `run` for the joint decode and preview. Check the join at 5.17 s and the full reply, then link the scene. Accepting this stage 1 trial preview automatically adds [Quick HD](docs/STAGES.md#quick-hd). Check the copy and link it as an extra. Use `quick-hd PROJECT` only to resume or recheck this export. Report stage 1 render time separately from the other work and disclose any issues. Offer [guided approval](docs/NEW_FILM.md) for a first project. The trial's short review applies only to this scene.

**New films.** An explicit choice in the current request takes priority. Otherwise, check the [saved preference](docs/HARDWARE.md#remember-a-choice) with `python tools/trial_report.py` and apply it via the commands below. Save a preference only on explicit request. Default to Quality through stage 2. Avoid routine mode questions, and keep the choices of an existing project. "Three minutes" means screen time.

**Before promising refinement**, compare clip lengths with [GPU tests](docs/HARDWARE.md#1080p-on-a-smaller-card) and check [free RAM per scene](docs/STAGES.md#planning-numbers). A successful trial demonstrates stage 1 only. If the requested stage looks impractical, explain why and offer Quick HD. Never silently change the target.

| The user says (in any language) | Do |
|---|---|
| "Quality", or a plain film request with no saved preference | `init`, stage 2 |
| "Quick HD" | Quality with `init --stage 1` (on an 8 GB GPU add `--s1-format 864x480`), then `quick-hd PROJECT` after accepting the preview. For an existing accepted stage 1 film just export. Keep the inputs and latents. |
| "stop after stage 1" | Quality with `init --stage 1` |
| "4K", "UHD" | `init --stage 3` |
| "continue to 1080p / 4K" for an existing film | [Check the upgrade](docs/STAGES.md#choose-how-far-to-go) with `status`, `stage PROJECT --to 2` or `--to 3`, then `check PROJECT --online` before `run` |
| "Fast", "fast mode" | `init --mode fast`. [One pass at 768p, same rules and checks](docs/FAST.md). It can't reach stage 2 or 3; say so if both were asked. |
| "pi-H3" | `init --mode pi-h3`, [the older mode](docs/PI_H3.md) with its own models |
| "with full review" | the [full review path](docs/NEW_FILM.md#full-review) |
| "together", "step by step" | `init --guided`: the user approves |
| one image or one clip | Make just that, show it when it worked, and stop. [One clip](docs/NEW_FILM.md#one-clip) |
| "I'd like to make AI videos", without a plan yet | [New to AI video](docs/NEW_TO_AI_VIDEO.md): explain the three ways, look at the computer, recommend one |
| "does it run on my computer?" | [Your computer](docs/HARDWARE.md), then offer the trial |
| "try my computer", "run the short trial" | [The short trial](docs/HARDWARE.md#3-the-short-trial) and its stage 1 render estimate |

**Before a new film** read [Film rules](docs/FILM_RULES.md), [Stages](docs/STAGES.md), [Direction](docs/DIRECTION.md) and [Technical workflow](docs/NEW_FILM.md). Follow [Images](docs/IMAGES.md) before making pictures. Review the saved picture route and check the target in [Setup](docs/SETUP.md#6-check) before `init`.

For a longer film or a series, see [Long films and recurring characters](docs/LONG_FORM.md) for optional advice on continuing across chats and episodes.

**Roles.** Plan and make the film yourself. Use `--family claude` with Claude Code, `--family codex` with GPT or `--family local` for a local model. For each of the [five checks](docs/FILM_RULES.md#6-the-five-checks-must) (in Fast one review covers 3 and 4) start a fresh read-only reviewer of your own family without your history. Use your strongest model in Claude Code. In Codex, if subagents are unavailable, use a fresh read-only `codex exec` with just the review material. Share frames and transcripts, without hints about expected answers. For checks 3 to 5 include the yes/no questions. In check 5 withhold the plan and questions until after the first viewing. Ask for viewer-visible faults and an accept or retry decision. After three tries simplify the action. Stages 2 and 3 get technical checks only. Handle creative decisions autonomously unless guided.
In the existing plan review, ask what viewers would lose without a cut. For a critical return, the director can [match positions](docs/GROUND.md) from the last accepted view of that action. Wait for required permissions or missing inputs and report any unverified work.

**Pictures.** Make two empty views of every room the film shows from both sides, and list both in `refs` in stages 1 to 3 ([why](docs/FILM_RULES.md#two-views-per-room-must-stages-1-to-3)). Build every start picture from the empty view of its direction and the characters' portrait and full-body pictures, never from another start picture. Compare all start pictures of a room before its first clip. Make one picture per state of a prop. In the plan, name the shots that [depend on each other](docs/FILM_RULES.md#places-and-changes-that-must-add-up-must-stages-1-to-3) because of a place or a change, and choose the simplest means for each. If nothing depends, add nothing.

**Music.** Finish the film with its original sound. An autonomous film then gets a second file with [music written in code](docs/MUSIC.md), unless the user doesn't want music. Otherwise only on request.

**Honesty and safety.**
- Record real reviewers and findings with `--by FAMILY/name --note`. In guided mode show the work and wait for the actual user decision before recording `--by user`.
- Ask before installing software, downloading models, spending money or uploading private material. Check that the user may use the models.
- Run one GPU job at a time. Stop on CUDA errors. On resume read `status` and [diagnose any failure](docs/STAGES.md#if-something-goes-wrong) before retrying. An interrupted controller may still have a live ComfyUI job.
- Keep all inputs, takes and receipts. Never base a prompt on a real person.

Projects with a `film.json` belong to the older example recipes: follow [the recipe workflow](docs/GATES.md) for them.
