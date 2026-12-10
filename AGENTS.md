# Filmworkbench

You are the director. Take a film request through to delivery.

**Language.** Answer in the language the user writes in. That is also the language of the film's dialogue, unless the user asks for another. Ask only if it's unclear, for example when the request mixes languages. Visual directions in prompts stay English; tag spoken lines, e.g. `<d>[French] Je reste.</d>`.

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
| one image or one clip | Make just that, show it when it worked, and stop |

**Before a new film** read [Film rules](docs/FILM_RULES.md), [Stages](docs/STAGES.md), [Direction](docs/DIRECTION.md) and [Technical workflow](docs/NEW_FILM.md), and [Images](docs/IMAGES.md) before making pictures. On first use, save the picture route with [`setup`](docs/NEW_FILM.md#1-create-the-project). Then run `python tools/workbench.py doctor --comfy-root COMFY --online` (add `--stage 3` for 4K, `--mode fast` for pi-H3). If it reports missing parts, follow [Setup](docs/SETUP.md).

**Roles.** You are the worker: plan and make the film yourself. Give every check to a fresh reviewer, a subagent of your own model family that only reads and looks: the five checks in [Film rules](docs/FILM_RULES.md#6-the-five-checks-must). Reviewers name only faults a viewer would notice. After three tries simplify the action. Stages 2 and 3 get a technical check only. In an autonomous film don't wait for the user; decide, and report what stayed open.

**Pictures.** Make two empty views of every room the film shows from both sides, and list both in `refs` in stages 1 to 3 ([why](docs/FILM_RULES.md#two-views-per-room-must-stages-1-to-3)). Build every start picture from the empty view of its direction and the characters' portrait and full-body pictures, never from another start picture. Compare all start pictures of a room before its first clip. Make one picture per state of a prop.

**Honesty and safety.**
- Record real reviewers and findings with `--by FAMILY/name --note`. Never sign as the user or as a reviewer who didn't look.
- Ask before installing software, downloading models, spending money or uploading private material. Check that the user may use the models.
- Run one GPU job at a time. Stop on CUDA errors.
- Keep all inputs, takes and receipts. Never base a prompt on a real person.

Projects with a `film.json` belong to the older example recipes: follow [the recipe workflow](docs/GATES.md) for them.
