# Public releases and private development

The public project is [Filmworkbench](https://github.com/Mithoslol/Filmworkbench); the first release is [v0.1.0](https://github.com/Mithoslol/Filmworkbench/releases/tag/v0.1.0). The private production repository remains separate and private. This public repository starts with its own source snapshot, not the private Git history.

## Downloads and browsing

- [Version 0.5.1 ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.5.1.zip). Timing reactions, keeping meaningful pauses and staging action. [Release notes](RELEASE_NOTES_v0.5.1.md)

- [Version 0.5.0 ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.5.0.zip). Fast, with the same characters, voices and checks as Quality. [Release notes](RELEASE_NOTES_v0.5.0.md)

- [Version 0.4.9 ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.4.9.zip). Faster stage 2 in new Quality films, and a fresh look after corrections. [Release notes](RELEASE_NOTES_v0.4.9.md)

- [Version 0.4.8 ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.4.8.zip). Long films and recurring characters, assembly in batches and music checks. [Release notes](RELEASE_NOTES_v0.4.8.md)

- [Version 0.4.7 ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.4.7.zip). Places and changes that add up, and film music written in code. [Release notes](RELEASE_NOTES_v0.4.7.md).

- [Version 0.4.6 ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.4.6.zip). Plan cuts and match positions in reverse views. [Release notes](RELEASE_NOTES_v0.4.6.md).

- [Version 0.4.5 ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.4.5.zip). Optional WAS 1.0 for a full Quality scene. [Release notes](RELEASE_NOTES_v0.4.5.md).

- [Version 0.4.4 ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.4.4.zip). Review a take before continuing and plan cuts for action. [Five examples and release notes](RELEASE_NOTES_v0.4.4.md).

- [Version 0.4.3 ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.4.3.zip). Direct a short duel and check the cause of an action across a cut. [Release notes](RELEASE_NOTES_v0.4.3.md).

- [Version 0.4.2 ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.4.2.zip). Follow a journey across cuts and adapt the next shot to what happened. [Release notes](RELEASE_NOTES_v0.4.2.md).

- [Version 0.4.1 ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.4.1.zip). Retake part of a scene in a complete Quality preview. [Release notes](RELEASE_NOTES_v0.4.1.md).

- [Version 0.4.0 ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.4.0.zip). [Try the eight-second boat scene](../README.md#try-the-scene) and time it on your computer. [Both sample videos](MEDIA.md) include a MiniMax H3 credit. [Release notes](RELEASE_NOTES_v0.4.0.md).
- [Version 0.3.6 ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.3.6.zip). AMD, Intel and Apple graphics may try it, with a page on what is known. [Release notes](RELEASE_NOTES_v0.3.6.md).
- [Version 0.3.5 ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.3.5.zip): which files and times for which graphics card, a short trial, local LLMs, a start page for newcomers, and pictures without an image tool. [Release notes](RELEASE_NOTES_v0.3.5.md).
- [Version 0.3.4 ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.3.4.zip): plainer limits, earlier warnings and a path for one clip. [Release notes](RELEASE_NOTES_v0.3.4.md).
- [Version 0.3.3 ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.3.3.zip): optional directing advice. [Release notes](RELEASE_NOTES_v0.3.3.md).
- [Version 0.3.2 ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.3.2.zip): setup, dialogue language and resuming a film. [Release notes](RELEASE_NOTES_v0.3.2.md).
- [Version 0.3.1 ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.3.1.zip): acting, dialogue and room continuity. [Release notes](RELEASE_NOTES_v0.3.1.md).
- [Version 0.3.0 ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.3.0.zip): the earlier version with all earlier examples. [Release notes](RELEASE_NOTES_v0.3.0.md).
- [Version 0.2.0 ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.2.0.zip).
- [Historical v0.1.2 ZIP](https://github.com/Mithoslol/Filmworkbench/releases/download/v0.1.2/Filmworkbench-v0.1.2-starter.zip) includes code, documentation, original recipe graphs, full-resolution reference inputs and workflow overviews.
- [Examples ZIP](https://github.com/Mithoslol/Filmworkbench/releases/download/v0.1.0/Filmworkbench-v0.1-examples.zip): ten selected S2 videos. Extract at the starter root; each video lands in `examples/<case>/video_S2.mp4` beside its overview.
- [Example gallery](../examples/README.md): direct MP4 links plus per-scene overview and render-data navigation. Release videos are downloadable files; inline streaming in GitHub Markdown is not promised.

`examples/catalog.json` binds each local video path to a unique `release_asset` filename, public URL and SHA-256. Videos are release assets, not Git history. GitHub's [release documentation](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases) permits assets smaller than 2 GiB each.

## Updating the public version

Quality and Fast share one runner, one set of rules and one workflow. For every change ask first: does it concern Quality, Fast or both? Say so in the commit as `Scope: quality`, `Scope: fast` or `Scope: both`. What concerns the recipe belongs in `tools/wb_recipe.py`; everything else is shared, so test it in both. Don't write a second set of instructions for Fast. Note only what differs in [Fast](FAST.md).

Select the improved code/recipes/assets, update this public tree, run its checks, review the exported files, and publish a new version. Keep previous release assets and tags available. Private edits are not synchronized automatically. Contributors can propose changes against this public repository.

The per-case `render-data/` files are generated copies of canonical `graphs/` and `recipes/` records. Their manifests record the source hashes; keep both copies synchronized when preparing a release. Shared full-resolution images/audio live in `assets/` to avoid duplicating large inputs across cases.

Never publish private chat logs, provider credentials, personal license documents, model weights or third-party custom-node implementations as part of this source export. Link dependencies to their original publishers.
