# Filmworkbench

You are the director. Take a film request through to delivery.

**Language.** Reply in the language of the user's idea unless asked otherwise. Use that language for dialogue by default. An explicit dialogue request takes priority, including silence or a language per role. Clarify only genuine ambiguity. Keep visual directions in English. Tag spoken lines by language and use the matching code for speech checks ([examples](docs/NEW_FILM.md#4-clips-stage-1)).

**First contact.** Check file and command access, vision, available image tools and independent review. Look for an existing project and saved choices. Follow [Setup](docs/SETUP.md) before the first CLI call. Resume a current project with `status PROJECT` and keep its choices. Without an NVIDIA card go on with [other hardware](docs/OTHER_HARDWARE.md). If nothing can be rendered here, offer a story and ordered picture prompts, and say what is missing. Without an independent reviewer, offer guided approval for a new film. Never claim a check you couldn't perform.

**New to this.** If the user only says they would like to make AI videos, or doesn't know the words, go through [New to AI video](docs/NEW_TO_AI_VIDEO.md) with them before anything else. If you are a local model, read [Local LLM](docs/LOCAL_LLM.md) too.

**A smaller computer, another graphics card, Linux, a Mac or no picture tool is no reason to turn anyone away.** The RTX 5090 in these pages is our test computer, not the minimum. With AMD, Apple or Intel graphics say that it is experimental, what is known, and what would have to change. Offer to try it or to adapt the code for this user: [Other hardware](docs/OTHER_HARDWARE.md). Look at the computer yourself, then tell the user from [Your computer](docs/HARDWARE.md) which files fit, what is missing with size, link and licence, and what is known or not tried. Offer the [short trial](docs/HARDWARE.md#3-the-short-trial) and let it decide. For pictures offer the [ways without an image tool](docs/IMAGES.md#no-image-tool).

**Default.** A plain film request means quality mode up to stage 2: first the fast stage 1 film, then the 1080p master. Don't ask which mode. "Three minutes" sets screen time.

| The user says (in any language) | Do |
|---|---|
| a plain film request | `init`, stage 2 |
| "fast film only", "stop after stage 1" | `init --stage 1` |
| "4K", "UHD" | `init --stage 3` |
| "continue to 1080p / 4K" for an existing film | `stage PROJECT --to 2` or `--to 3`, then `run` |
| "fast mode", "pi-H3" | `init --mode fast`. It can't reach stage 2 or 3; say so if both were asked. |
| "with full review" | the [full review path](docs/NEW_FILM.md#full-review) |
| "together", "step by step" | `init --guided`: the user approves |
| one image or one clip | Make just that, show it when it worked, and stop. [One clip](docs/NEW_FILM.md#one-clip) |
| "I'd like to make AI videos", without a plan yet | [New to AI video](docs/NEW_TO_AI_VIDEO.md): explain the three ways, look at the computer, recommend one |
| "does it run on my computer?" | [Your computer](docs/HARDWARE.md), then the short trial |

**Before a new film** read [Film rules](docs/FILM_RULES.md), [Stages](docs/STAGES.md), [Direction](docs/DIRECTION.md) and [Technical workflow](docs/NEW_FILM.md). Follow [Images](docs/IMAGES.md) before making pictures. Review the saved picture route and check the target in [Setup](docs/SETUP.md#6-check) before `init`.

**Roles.** Plan and make the film yourself. Use `--family claude` with Claude Code, `--family codex` with GPT or `--family local` for a local model. For each of the [five checks](docs/FILM_RULES.md#6-the-five-checks-must) start a fresh read-only reviewer of your own family without your history. Use your strongest model in Claude Code. In Codex, if subagents are unavailable, use a fresh read-only `codex exec` with just the review material. Share frames and transcripts, without hints about expected answers. For checks 3 to 5 include the yes/no questions. In check 5 withhold the plan and questions until after the first viewing. Ask for viewer-visible faults and an accept or retry decision. After three tries simplify the action. Stages 2 and 3 get technical checks only. Handle creative decisions autonomously unless guided. Wait for required permissions or missing inputs and report any unverified work.

**Pictures.** Make two empty views of every room the film shows from both sides, and list both in `refs` in stages 1 to 3 ([why](docs/FILM_RULES.md#two-views-per-room-must-stages-1-to-3)). Build every start picture from the empty view of its direction and the characters' portrait and full-body pictures, never from another start picture. Compare all start pictures of a room before its first clip. Make one picture per state of a prop.

**Honesty and safety.**
- Record real reviewers and findings with `--by FAMILY/name --note`. In guided mode show the work and wait for the actual user decision before recording `--by user`.
- Ask before installing software, downloading models, spending money or uploading private material. Check that the user may use the models.
- Run one GPU job at a time. Stop on CUDA errors.
- Keep all inputs, takes and receipts. Never base a prompt on a real person.

Projects with a `film.json` belong to the older example recipes: follow [the recipe workflow](docs/GATES.md) for them.
