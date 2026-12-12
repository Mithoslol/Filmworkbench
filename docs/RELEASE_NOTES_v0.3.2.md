# Filmworkbench v0.3.2

12 December 2026 · [Download the ZIP](https://github.com/Mithoslol/Filmworkbench/archive/refs/tags/v0.3.2.zip) · [Previous release](https://github.com/Mithoslol/Filmworkbench/releases/tag/v0.3.1)

Open the unpacked folder in your coding agent and describe the film in your language. If you already use v0.3.1, keep your models and ComfyUI installation. The rendering recipes are unchanged.

## Starting a film

- The [setup guide](https://github.com/Mithoslol/Filmworkbench/blob/v0.3.2/docs/SETUP.md) helps your agent check its tools, find existing projects and explain missing models. If rendering is unavailable, you can still plan the story and pictures.
- Dialogue defaults to the language of your idea. You can ask for another language, assign one to each character or request silence. The guide distinguishes dialogue from the English visual directions used for H3.
- The [stage guide](https://github.com/Mithoslol/Filmworkbench/blob/v0.3.2/docs/STAGES.md#planning-numbers) explains how to check scene length before planning a later upgrade to 1080p or 4K.

## Resuming and delivering

- If you append a take after assembling a film, Filmworkbench detects a pending take behind a saved quality preview or pi-H3 fast master. It names the first open take and explains which assembly step to retry.
- [Review and delivery instructions](https://github.com/Mithoslol/Filmworkbench/blob/v0.3.2/docs/NEW_FILM.md) now give each attempt its own review folder and explain how to verify the actual file after trimming pauses. Transcript output also works when a calling program captures it.
- For custom model locations, `setup_models.py --uhd` now accepts the four extra 4K filenames in `--model-map`. Set the paths before the first take. The online check warns if ComfyUI does not list the Deno sampler used by the 4K chain.

## Scope

All 111 CPU tests passed. It adds no new GPU or model requirements. The complete workflow on smaller graphics cards and a fresh installation from scratch remain unverified. The [known 4K issue](https://github.com/Mithoslol/Filmworkbench/blob/v0.3.1/docs/RELEASE_NOTES_v0.3.1.md#known-issue-in-4k) still applies.

## Verifying the archived examples

The 112 JSON files in the example `render-data` folders match their sources in `graphs` and `recipes`. As in v0.3.1, the example manifests record SHA-256 values with Windows line endings (CRLF). If the ZIP uses LF, convert line endings to CRLF in memory before comparing those JSON hashes. This applies only to these archived examples.
