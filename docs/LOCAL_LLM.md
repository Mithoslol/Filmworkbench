# With a local LLM instead of Claude Code or Codex

Yes, Filmworkbench also works with a local language model. It is a folder of instructions and Python commands. Any agent that can read files, run commands and look at pictures can use it. No step calls Anthropic or OpenAI.

Our films were made with Claude Code and Codex. A local model makes more mistakes and needs more help from you. Start guided, with stage 1.

## What you need

- **An agent program** that gives your model files, commands and pictures. We used [Pi](https://github.com/earendil-works/pi). It reads `AGENTS.md` by itself. [OpenCode](https://opencode.ai/docs/providers/) does too, and Codex can run on a model in Ollama or LM Studio (`codex --oss`). We haven't tried those two with Filmworkbench.
- **A model that can see pictures and call tools.** The checks look at frames from the clips, so a model without vision can't do them. With llama.cpp, vision needs a second file, the `mmproj`.
- **Context.** The pages to read before a film are about 25,000 tokens. One-minute films took our local model up to 120,000. Set 128,000 if your memory allows it.
- **Pictures.** A local LLM can't draw. [Two ways without an image tool](IMAGES.md#no-image-tool)

## One graphics card for both

This section is for NVIDIA cards. On AMD, Intel and Apple graphics the runner can't see other programs, so unload the LLM before every render there.

The video model and your LLM want the same memory. The model we tried, Qwen3.8-27B with vision, took 20.5 GB with a context of 64,000 tokens and 23 GB with 128,000. Stage 1 needs [about 6 GB of free VRAM](HARDWARE.md#7-what-we-measured), more is faster.

| Your card | With an LLM of this size |
|---|---|
| 32 GB | It can stay loaded while the clips render. |
| 24 GB | It has to leave the card while a clip renders, and comes back afterwards. |
| 16 GB or less | Run it somewhere else: on a second computer, or on the processor. Then there is nothing to set up here. |
| Two cards | It can stay loaded on the second one. We haven't tried this. |

The agent waits while a clip renders, so the two never compute at the same time. Let it run `next` with a long time limit, not in the background. After the first [Setup](SETUP.md), tell the runner the name of the LLM's program as `nvidia-smi` shows it, on Linux for example `llama-server`. Without this it refuses to render while another program computes on the card. With it, only programs of this name may stay. Everything else still stops a render.

**The LLM stays loaded:**

```sh
python tools/workbench.py setup --llm-server llama-server.exe
```

**The LLM leaves the card for each clip.** Some servers unload a model by themselves when it has nothing to do, and load it again with the next question:

| Program | Setting for five seconds |
|---|---|
| [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md#sleeping-on-idle) | Start `llama-server` with `--sleep-idle-seconds 5` |
| [Ollama](https://docs.ollama.com/faq) | Set the environment variable `OLLAMA_KEEP_ALIVE=5s` |
| [LM Studio](https://lmstudio.ai/docs/developer/core/ttl-and-auto-evict) | `lms load MODEL --ttl 5`, with JIT loading switched on |

```sh
python tools/workbench.py setup --llm-server llama-server.exe --llm-sleeps
```

`--llm-sleeps` makes the runner wait until `nvidia-smi` reports at least half of the card as free, and frees the card again after the clip. It skips a card for which `nvidia-smi` gives no number. The waiting matters: on Windows, ComfyUI doesn't see what another program holds on the card. When both were on it for three seconds, a clip took us four minutes instead of 70 seconds.

`--llm-server=` with nothing behind it takes the choice back. Programs that show up as `python`, vLLM for example, can't be named, because that would allow every Python program. Nobody else may use the LLM during a render.

## What to say

```text
Read AGENTS.md and docs/LOCAL_LLM.md. You are a local model, so use --family local. Look at my computer and tell me what works, what is missing and which licences apply. Ask before downloading. Then make the short trial from docs/HARDWARE.md with me.
```

For a film, add:

```text
Use --guided --stage 1. Show me the plan, the pictures and each clip, and wait for my decision. Start a fresh conversation for each check.
```

Look at every clip yourself. A local model sometimes reports things in a picture that aren't there.

## What we tried

The first two tests used the earlier two-clip trial on 16 December 2026, with Qwen3.8-27B (Q4_K_M, 17.4 GB, plus 0.9 GB for vision) in llama.cpp on our RTX 5090 with 32 GB.

**A local model as the agent.** Through Pi it got these pages and the first request above. ComfyUI was already running. In eight minutes and without help it checked the computer, gave the runner its own name, made the [v0.3.5 trial](https://github.com/Mithoslol/Filmworkbench/blob/v0.3.5/docs/HARDWARE.md#3-the-short-trial), looked at pictures from both clips, compared the place where they join, accepted them and put the film together. With 128,000 tokens of context 9 GB were left for the video, and the clips took 77 and 78 seconds. Clips of that size take about a minute when the whole card is free. It said openly that it couldn't check the spoken words without speech recognition. But it also reported 36 checked pictures and had looked at 15.

**A card with 24 GB.** We blocked 8 GB of ours. With a context of 64,000 tokens the LLM left 3 GB free, less than we have ever tried for a clip. With `--sleep-idle-seconds 5` and `--llm-sleeps` the two clips took 72 and 70 seconds. After each clip the LLM needed about 20 seconds to load again and to read a conversation of 39,000 tokens again. A real 24 GB card takes longer for both.

**Whole films, October 2026.** With an older, private version of this workflow two local models directed three films of about one minute each. One viewer rated them without knowing which model had made them. Qwen3.8-Flash-Next, packed to about 3 bits, got 7, 8 and 7 out of 10, Qwen3.8-27B 5, 8 and 5. The most common fault was an action played twice in the same clip.

Not tried: Ollama, LM Studio, a real smaller card with a local LLM, and a whole film with this version.
