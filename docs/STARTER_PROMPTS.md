# Starter prompts

Open the folder in your agent. If it reads project instructions automatically, just give it your idea. Otherwise paste this and replace the bracketed text in your language.

```text
Read AGENTS.md. Check what is available here and help me set up anything missing. Ask before installing, downloading, uploading private material or spending money. Make this film using my language for replies and dialogue unless I specify otherwise.

[Your idea]
```

The default is Quality, a first film followed by a refined 1080p master. Add "Stop after stage 1" or "Go on to 4K" to change it. Without an image tool or existing pictures, the agent should give you prompts, filenames and required references for the [pictures](IMAGES.md).

## Try the included scene

[Watch it first](../README.md#try-the-scene). Then try this with your agent:

```text
Read AGENTS.md. Check my computer and explain what I need. Ask before installing or downloading anything. Run the eight-second boat scene. Link each clip as it is ready, then the whole scene and its Quick HD copy. Estimate the stage 1 render time for three minutes of similar footage.
```

For a first film with your own idea, add “Let's do it step by step” to approve the work as it progresses.

## Quick HD

```text
Make a 30-second film in Quick HD. A woman asks a watchmaker to fix her watch. He listens, smiles and tells her it's ticking backwards. Keep the option of refining the film later if my computer can do it.
```

Quick HD enlarges the stage 1 picture on your CPU. It leaves the original in place. To keep using this option, say "Remember Quick HD for new films." To reset, say "Forget my film preference." [How the preference works](HARDWARE.md#remember-a-choice)

## New to AI video

You don't have to know the words or your computer. Paste this:

```text
I'm new to AI video. Read AGENTS.md and docs/NEW_TO_AI_VIDEO.md. Look at my computer, tell me in plain words what I can do with it and what you recommend. Ask me one question at a time. Don't download, install or buy anything before I say yes.
```

## A smaller computer

You don't need our hardware to try it. Add this, or use it on its own:

```text
Read AGENTS.md and docs/HARDWARE.md. Look at my computer and tell me what should work, which files I need, what is missing and which licences apply. Ask before downloading. Then make the short trial.
```

## Claude Code

Use the strongest Claude model you have (`--family claude`) with a fresh reviewer of the same model per check. A plain installation has no image tool. Then there are [two ways to get pictures](IMAGES.md#no-image-tool).

## OpenAI Codex

Use `--family codex` with fresh GPT reviewers. If subagents are unavailable, use a fresh read-only `codex exec` for each check. Confirm image access and quota first.

## A local LLM

This works without Claude Code and Codex. [Local LLM](LOCAL_LLM.md) says what the model and the agent program must be able to do, and how both models share one graphics card. Start guided, with stage 1:

```text
Read AGENTS.md and docs/LOCAL_LLM.md. Use --family local --guided --stage 1. Show me the plan, the pictures and each clip, and wait for my decision. Start a fresh conversation for each check and tell me which checks you can't do.
```

## Continue a film

```text
Read AGENTS.md. Check the status of projects/NAME and continue that film to stage 2.
```

Replace `NAME` with the project name. Use "stage 3" for 4K. Keep the inputs and intermediate files and check [scene length](STAGES.md#planning-numbers).
