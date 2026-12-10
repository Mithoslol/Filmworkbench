# Starter prompts

Open the Filmworkbench folder in your agent, paste one of these prompts and replace the last line with your idea. Write that line in your language: the agent answers in it, and the characters speak it.

All three do the same thing. One agent, the worker, plans and makes the film. A fresh reviewer, a second agent without the worker's history, makes five checks: plan, pictures, every clip, every finished scene, and the whole stage 1 film.

Add a sentence for something other than 1080p:

- "Stop after stage 1." (fast film, about 2 hours for 3 minutes)
- "Go on to stage 3." (4K, about 6 hours)

## Claude Code

Use Claude Opus for the session.

```text
Make a film with Filmworkbench. Read AGENTS.md, docs/STAGES.md, docs/DIRECTION.md, docs/FILM_RULES.md, docs/NEW_FILM.md and docs/IMAGES.md first.

You are the worker. Plan and make the film yourself, up to stage 2 (1080p), and keep going without waiting for me. Use --family claude.
For every check start a fresh subagent with model opus that only reads and looks. Never reuse a reviewer, and don't tell it what you expect. It names only faults a viewer would notice, then says accept or retry.
Reviewers make the five checks in docs/FILM_RULES.md: plan, pictures, every clip, every finished scene, and the whole stage 1 film, first without the plan. From check 3 on, also give them the yes/no questions from section 6. Stages 2 and 3 get a technical check only.
Show reviewers pictures: extract frames from the clip, about two per second.
If you have no image tool, write the image prompts for me, tell me the file names, and wait for the pictures. That's the only thing you wait for. Ask before any download or anything that costs money.
Answer me in the language of my idea below. The characters speak it too.

My idea: 
```

## OpenAI Codex

```text
Make a film with Filmworkbench. Read AGENTS.md, docs/STAGES.md, docs/DIRECTION.md, docs/FILM_RULES.md, docs/NEW_FILM.md and docs/IMAGES.md first.

You are the worker. Plan and make the film yourself, up to stage 2 (1080p), and keep going without waiting for me. Use --family codex.
For every check start a fresh GPT subagent that only reads and looks. If you can't start subagents, run a new `codex exec` with the files to check. Never reuse a reviewer, and don't tell it what you expect. It names only faults a viewer would notice, then says accept or retry.
Reviewers make the five checks in docs/FILM_RULES.md: plan, pictures, every clip, every finished scene, and the whole stage 1 film, first without the plan. From check 3 on, also give them the yes/no questions from section 6. Stages 2 and 3 get a technical check only.
Show reviewers pictures: extract frames from the clip, about two per second.
Make the pictures with your built-in image tool. If you have none, write the image prompts for me and wait. Ask before any download or anything that costs money.
Answer me in the language of my idea below. The characters speak it too.

My idea: 
```

## A local model

This works on paper, but we haven't made a whole film this way. Your model needs:

- **Vision.** It has to look at pictures. A text-only model can't check clips.
- **Tools.** Its program must let it read and write files and run commands, over hours.
- **A long memory.** The instructions and your growing film plan need a context of at least 64,000 tokens.
- **Its own hardware.** Filmworkbench needs the whole 32 GB graphics card. Run the chat model on another computer or card, or unload it during every render.

Smaller models tend to miss faults in pictures. We recommend step-by-step mode, so that you see each clip:

```text
Make a film with Filmworkbench. Read AGENTS.md, docs/STAGES.md, docs/DIRECTION.md, docs/FILM_RULES.md, docs/NEW_FILM.md and docs/IMAGES.md first.

You are the worker. Plan and make the film up to stage 1 and work with me step by step. Use --family local --guided --stage 1.
For every check start a new conversation that only sees the files to check, if your program can do that. Make the five checks in docs/FILM_RULES.md; the reviewer names the faults a viewer would notice. Then show me the plan, pictures or clip and wait for my decision.
Never start a render while you occupy the graphics card. Write the image prompts for me and wait for the pictures, unless you have an image tool.
Answer me in the language of my idea below. The characters speak it too.

My idea: 
```

## Continue a film

```text
Continue the film in projects/NAME with Filmworkbench and take it to stage 2. Read docs/STAGES.md first.
```

Use "stage 3" for 4K.
