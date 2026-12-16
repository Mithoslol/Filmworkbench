# Filmworkbench v0.3.6

16 December 2026 · [Download the ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.3.6.zip) · [Previous release](https://github.com/Mithoslol/Filmworkbench/releases/tag/v0.3.5)

You have a Radeon, a Mac, an Intel Arc or Linux? Until now the runner stopped without an NVIDIA card, and agents told people that it can't work. Now it may be tried. **This is experimental: we have none of these devices.** Recipes, film rules and the five checks are unchanged. If you already use v0.3.5 on an NVIDIA card, nothing changes for your films.

## What is new

- **[Other hardware](https://github.com/Mithoslol/Filmworkbench/blob/v0.3.6/docs/OTHER_HARDWARE.md)** is a new page for you and your agent: the chances for each kind of computer, what other people report, and the places in the code to adapt.
- **AMD, Intel and Apple graphics** are let through with a warning if ComfyUI names such a device. The runner can't see other programs on these cards, so close games, a local LLM and other AI programs first.
- **On these devices the fast "comfy kitchen attention" may be missing.** ComfyUI then uses the ordinary attention of PyTorch, which is slower. The runner accepts that there and says so.
- **With an NVIDIA card in the computer** the runner still stops if `nvidia-smi` doesn't answer, also if ComfyUI renders on another card next to it.

## What to expect

- **Linux with an NVIDIA card:** good chances, set up as on Windows.
- **Radeon RX 7000 and RX 9000:** promising. Others run the same video model on such cards.
- **Mac with Apple silicon, Intel Arc, Radeon RX 6000:** needs work. Others run the model there with other files or programs. The page says what an agent would have to change.
- **Ordinary graphics inside a processor:** we know of nobody who did it. Plan the film here and make the clips in the browser or on another computer.

## Scope

All 126 automatic tests pass on Windows and on Ubuntu, 53 in the main folder and 73 in `tools`. On our RTX 5090 we pretended to have a Radeon, and then a card without the fast kernels. Both times it made two connected clips. Without the fast kernels they took 2 to 2½ times as long. The runner also made the short trial from Linux, with ComfyUI on the Windows side. No real AMD, Intel or Apple device was used. [What was checked, and what wasn't](https://github.com/Mithoslol/Filmworkbench/blob/v0.3.6/docs/VALIDATION.md)

Please send a [hardware report](https://github.com/Mithoslol/Filmworkbench/issues/new?template=hardware-report.md) if you try it, also if it fails.

[v0.3.5](https://github.com/Mithoslol/Filmworkbench/releases/tag/v0.3.5) from the same day brought the page for smaller graphics cards, local LLMs and the start page for newcomers.
