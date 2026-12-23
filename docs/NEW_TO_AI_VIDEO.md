# New to AI video? How to make AI videos, and which way fits you

You would like to make videos with AI and don't know where to begin. This page explains the choices in plain words. Your agent can read it too and go through it with you.

**Watch [The First Trip](../README.md#try-the-scene).** A boatbuilder has a surprise for the woman whose father owned the boat. In eight seconds you see both faces up close. Can you spot where the two clips meet? Compare the original with its enlarged Quick HD copy before installing anything.

**For the agent:** explain a word the first time you use it. Ask one question at a time and look up the technical data yourself. Recommend one way and say why, even if it isn't this project. Nothing is downloaded, installed or bought without a clear yes.

## How it works

The AI you chat with writes text. Moving pictures need a second kind of AI, a **video model**. It turns a description, often together with a start picture, into one clip of up to about 15 seconds. MiniMax H3, the model used here, makes the voices and the sound as well.

A film is many of these clips that belong together: the same people, the same rooms, one story. That is the hard part, and it is what Filmworkbench is for.

## Three ways

| | In the browser | Your computer, by hand | Your computer, with an agent |
|---|---|---|---|
| What you do | You describe a clip on a website and download it. | You open a ready-made workflow in the free program [ComfyUI](https://www.comfy.org/download) and press Run. | You tell an agent your story. It plans the shots, has ComfyUI make the clips, checks them and joins the film. **This is Filmworkbench.** |
| Computer | Any, also a MacBook or a phone | Best with an NVIDIA graphics card | A PC with an NVIDIA graphics card, best with 8 GB or more. [Others](OTHER_HARDWARE.md) are experimental. |
| Costs | Usually per clip or per month | Electricity | Electricity and the agent: a subscription or a [free local model](LOCAL_LLM.md) |
| Your pictures and texts | Go to the provider | Stay with you | The clips are made at your place. What the agent reads and sees goes to its provider, unless the agent is a local model. |
| Good for | Trying it today | Single clips, learning how it works | A short film with several scenes and dialogue |

For one quick clip you don't need this project. ComfyUI's own [guide to MiniMax H3](https://docs.comfy.org/tutorials/video/minimax/minimax-h3) shows the second way. The same workflows run on Comfy's cloud in the browser.

H3 isn't the only video model you can run at home. Wan and LTX are others, with their own sizes and licences. Filmworkbench works only with H3.

## Which computer do you have?

- **A PC with an NVIDIA card, best with 8 GB or more.** All three ways are open. [Your computer](HARDWARE.md) says which files you need and [how long it takes](HARDWARE.md#times-to-expect). On Windows you find the name of the card in the Task Manager, under Performance.
- **A PC with a Radeon RX 7000 or RX 9000.** Other people run the same video model on these cards. Filmworkbench lets you try it too. That is [experimental](OTHER_HARDWARE.md#amd): setting it up takes more patience, and we couldn't test it ourselves.
- **A MacBook or another Mac with an M chip.** The browser works right away. At home it is possible with 24 GB of memory or more, with [other programs for the same video model](OTHER_HARDWARE.md#mac). Your agent can plan the film with Filmworkbench, and adapt the rest if you like to experiment.
- **Intel Arc, or Linux.** Linux with an NVIDIA card should work like Windows. For Arc there is [one setup to follow](OTHER_HARDWARE.md#intel-arc).
- **A laptop or PC with only the graphics built into its processor.** The browser. Your agent can still write the story, the shot list and the instructions for the pictures.
- **A phone or a tablet.** The browser.

Not sure? Let the agent look.

## What to expect at home

- **The first day is for setting up**: ComfyUI, three add-ons and 55 GB of model files. The agent does it with you. Most of it is waiting for downloads.
- **Clips take time.** Ten seconds took about a minute on our RTX 5090. A small card needs several minutes, up to a quarter of an hour. Some clips need a second try.
- **It isn't flawless.** Two people talking in a room work well. Fights are the hardest.
- **Free to download doesn't mean free to use.** MiniMax H3's public licence leaves out the European Union, the United Kingdom, South Korea and the United States. If you live there, you need your own permission first. [Licences](HARDWARE.md#6-licences)

## The first evening

An agent is a chat AI that may also open files and run commands on your computer, if you allow it. [Claude Code](https://claude.com/product/claude-code), [OpenAI Codex](https://openai.com/codex/) and [local models](LOCAL_LLM.md) can do the job. Open the Filmworkbench folder in your agent and paste this, in your own language if you like:

```text
I'm new to AI video. Read AGENTS.md and docs/NEW_TO_AI_VIDEO.md. Look at my computer, tell me in plain words what I can do with it and what you recommend. Ask me one question at a time. Don't download, install or buy anything before I say yes.
```

Then go in small steps:

1. **Let the agent look at the computer.** This changes nothing. Without an NVIDIA card, let it read [Other hardware](OTHER_HARDWARE.md) and tell you whether a try makes sense. The browser is always there as the easy way.
2. **Try the scene yourself.** If the setup suits you, say “Run the [short trial](HARDWARE.md#3-the-short-trial) and show me the result.” You get the first clip, its continuation, the complete scene and a Quick HD copy. The agent can estimate how long it would take to render three minutes of similar clips. Planning, pictures and review take extra time.
3. **Try your own story.** Start with [one clip](NEW_FILM.md#one-clip) or half a minute with two people, one room and a surprise. Say “Let's do it step by step” if you want to approve the plan and clips yourself.

**Which version should I ask for?** Quality gives you the whole film early, then sharpens it with a second AI pass. This is the usual choice. If that pass would take too long or need too much memory, ask for **Quick HD**. It enlarges the first version to 1080p on your processor. If you want to refine it later, tell your agent before filming so it can plan the scene lengths and keep the necessary files. If you're in a hurry, [Fast](FAST.md) renders the film once in a larger size and is done. It uses the same models but can't be refined later. Ask your agent to [remember a preference](HARDWARE.md#remember-a-choice) if you like.

## Words you will meet

| Word | Meaning |
|---|---|
| Model, weights | The big files that hold what an AI has learned |
| LLM | A chat model. It writes text and can run commands, but makes no video. |
| Local | Runs on your own computer instead of a website |
| Open weights | You may download the model files. They still have a licence. |
| ComfyUI | A free program that runs picture and video models. Its ready-made plans are called workflows. |
| Prompt | What you tell the model |
| Text-to-video, image-to-video | A clip from words alone, or from words and a start picture. With a start picture you decide what people and rooms look like. |
| VRAM | The memory on the graphics card. More of it allows larger and longer clips. |
| Quantized: INT8, NVFP4, GGUF | Packed versions of a model. Smaller, and usually a little less precise |
| Render | Let the computer make the clip |
