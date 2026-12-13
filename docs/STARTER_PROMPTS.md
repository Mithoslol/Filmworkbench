# Starter prompts

Open the folder in your agent. If it reads project instructions automatically, just give it your idea. Otherwise paste this and replace the bracketed text in your language.

```text
Read AGENTS.md. Check what is available here and help me set up anything missing. Ask before installing, downloading, uploading private material or spending money. Make this film using my language for replies and dialogue unless I specify otherwise.

[Your idea]
```

The default is 1080p. Add "Stop after stage 1" or "Go on to 4K" to change it. Without an image tool or existing pictures, the agent should give you prompts, filenames and required references for the [pictures](IMAGES.md).

## Claude Code

Use the strongest Claude model you have (`--family claude`) with a fresh reviewer of the same model per check. A plain installation needs supplied pictures unless you configure an image tool or adapter.

## OpenAI Codex

Use `--family codex` with fresh GPT reviewers. If subagents are unavailable, use a fresh read-only `codex exec` for each check. Confirm image access and quota first.

## A local model

**Suggested first run, guided stage 1 only.** This setup is untested for a whole film. Add the following to the prompt.

```text
Use --family local --guided --stage 1. Show me the plan, pictures and each clip. Wait for my decisions. Use a fresh reviewer conversation when available and flag missing checks.
```

Allow at least 64,000 tokens of context, vision, file access and commands over several hours. Run the chat model on another computer or unload it during every render. The runner checks other compute processes across all GPUs. The tested video setup uses a dedicated 32 GB card.

## Continue a film

```text
Read AGENTS.md. Check the status of projects/NAME and continue that film to stage 2.
```

Replace `NAME` with the project name. Use "stage 3" for 4K. Keep the inputs and intermediate files and check [scene length](STAGES.md#planning-numbers).
