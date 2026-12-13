# Filmworkbench v0.3.4

13 December 2026 · [Download the ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.3.4.zip) · [Previous release](https://github.com/Mithoslol/Filmworkbench/releases/tag/v0.3.3)

This release changes no recipe, rule or check of the film itself. It is for the first hours of someone who finds the project: plainer limits, earlier warnings and a short path for a single clip. If you already use v0.3.3, keep your models and ComfyUI setup.

## Before you start

- **Licence territory.** The [MiniMax H3 Community License](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/LICENSE) grants its rights only outside the European Union, the United Kingdom, the Republic of Korea and the United States. People there are invited to ask MiniMax for a licence. The README and the setup guide now say so.
- **Memory.** [Smaller cards](https://github.com/Mithoslol/Filmworkbench/blob/v0.3.4/docs/SETUP.md#smaller-cards) now separates what is tested, what follows from the code, what others have reported and what nobody knows. A smaller card has to load the same files, and nobody has tried one. A [table](https://github.com/Mithoslol/Filmworkbench/blob/v0.3.4/docs/STAGES.md#will-this-scene-fit-1080p-or-4k) shows how much free RAM the 1080p decode of a scene needs.
- **Fast mode** needs an RTX 50-series card. The pages now say so before you download its models.
- **One clip.** A [few commands](https://github.com/Mithoslol/Filmworkbench/blob/v0.3.4/docs/NEW_FILM.md#one-clip) make a single clip, the cheapest first try on new hardware.
- **Tell us how it went.** There is a [hardware report](https://github.com/Mithoslol/Filmworkbench/issues/new?template=hardware-report.md) form now. Filmworkbench has been tested on one computer only.

## Earlier and clearer messages

- `check` warns before the first render if a scene needs more free RAM for its 1080p decode than you have, and the same for the largest 4K piece. Until now the film stopped there hours later. A stage 1 plan gets a note if a scene is too long to be raised later.
- A missing NumPy is named together with the install command. Before, the first command ended in a Python traceback.
- If ComfyUI doesn't list the 4K sampler, `setup` and `doctor` print a line starting with `WARNING:`, `ready` stays false, and the runner repeats the warning before each job that uses the sampler.
- The runner says what blocks a render: ComfyUI isn't running on `127.0.0.1:8188`, `nvidia-smi` doesn't answer, or another program computes on the graphics card, with its process.
- `doctor`, `check` and every new render stop if FFmpeg can't draw the credit. Before, the film failed only when it was put together.
- The runner refuses to start a clip whose scene lists more than nine reference pictures, which is the limit of H3. `check` says so in advance. A film begun with an older version keeps its finished clips.
- The pause tool stops if the transcript was made from another file.

## One change you can see

The stage 1 film now ends with the "MiniMax H3" credit on its last two seconds, like the 1080p master and the 4K film. A stage 1 film built by an older version stays as it is.

## Scope

All 120 CPU tests pass: 52 in the main folder and 68 in `tools`. Size and SHA-256 of all 17 model files were compared with their publishers again. No film was rendered for this release, and nothing in it was tried on a smaller card, a fresh installation, Linux or macOS. The [earlier validation and known limits](https://github.com/Mithoslol/Filmworkbench/blob/v0.3.3/docs/RELEASE_NOTES_v0.3.3.md) still apply.
