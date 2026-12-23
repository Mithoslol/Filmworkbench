# Filmworkbench 中文上手指南

[English](README.md) · 简体中文

用一句话描述故事，让智能体规划分镜、准备参考图、检查镜头并剪辑成片。视频和声音由 MiniMax H3 通过本地 ComfyUI 生成。智能体和出图工具可以按你的配置使用云端服务。

除了 Claude Code 和 Codex，也可以用[本地大模型](docs/LOCAL_LLM.md)。第一次接触 AI 视频，可以先看[新手入门](docs/NEW_TO_AI_VIDEO.md)。

其余文档只有英文版。不用担心，智能体会自己读，并用你的语言回答。

[下载最新版](https://github.com/Mithoslol/Filmworkbench/releases/latest) · [环境配置](docs/SETUP.md) · [硬件说明](docs/HARDWARE.md) · [示例库](examples/README.md)

## 先看 8 秒的英文对话

[第一阶段原片 960×544](https://github.com/Mithoslol/Filmworkbench/releases/download/v0.4.0/Trial_8s_Step1.mp4) · [Quick HD 放大版 1080p](https://github.com/Mithoslol/Filmworkbench/releases/download/v0.4.0/Trial_8s_QuickHD.mp4)

造船师带来了她父亲那艘船的消息。注意他微笑的瞬间。第二段从第 5.17 秒开始，接着画面切到他的特写。两段画面一起解码，保留原始对白。

[小测试](docs/HARDWARE.md#3-the-short-trial)已备好五张图片和提示词。智能体会根据硬件选择分辨率，先给出第一段视频的链接，最后交付完整场景和 Quick HD 版。我们在 RTX 5090 上生成第一段用了 51 秒，完成整场戏共用 2 分 16 秒。Quick HD 在 CPU 上放大并锐化，另需 3.4 秒。

全新安装需要 ComfyUI 和约 55 GB 的模型文件，[下载期间](docs/SETUP.md#4-models)请预留约 110 GB，另加输出空间。先让智能体检查配置和许可，下载和安装前征得你的同意。完成测试后，它会根据两段视频的实际耗时，估算生成三分钟第一阶段视频所需的渲染时间。

默认推荐 Quality，先生成整部短片，再用模型精修到 1080p。显存或时间有限时可以选择 Quick HD，用 CPU 将第一阶段的成片放大并锐化。如果以后还想做第二阶段，开拍前就要安排好片段长度，保留项目、输入和中间数据。[Fast 模式](docs/FAST.md) 使用同样的模型，直接以 768p 渲染一次再放大到 1080p，速度更快，但无法接着做第二阶段。需要时可以让智能体[记住新片的首选方式](docs/HARDWARE.md#remember-a-choice)。

## 再看一个 28 秒的正反打

[下载 K2 样片（MP4，28.54 秒，带英文字幕）](https://github.com/Mithoslol/Filmworkbench/releases/download/v0.1.0/Filmworkbench_K2_S2.mp4) · [对照参考图和工作流](examples/K2/README.md)

两个人在同一个房间里说话。镜头切到对面，再切回原来的全景。看第二遍时，可以先盯着背景里的固定物，再看两个人在画面里的左右位置。

1. 先准备同一个房间的两张空景图，分别从两个方向拍。检查门窗和家具的位置能否对上。
2. 拍反打时，明确写出谁在画面左边、谁在右边，以及各自看向哪里。给人物和房间分别提供参考图。
3. 切回全景前，检查上一镜结束时人物和道具的位置。如果有人已经拿走了桌上的书，回到全景时桌上就不该再有那本书。

这是用旧版本做的，是挑出来的成功样例，不代表成功率。反打里的人物有时仍像贴在背景上。[K2 的实际参数和局限](recipes/K2.md)里的工作流适合参考镜头写法和提示词。它不能直接重跑，因为后面的镜头依赖前一段的中间数据，示例包里没有这些大文件。做新片请用下面的流程。

## 先试着规划一段自己的对话

解压后，用 Claude Code、Codex 或能读写项目文件的本地智能体打开目录。可以先把下面这段发给它，只看分镜方案，不需要显卡，也不用下载模型。

> 请先读 AGENTS.md。帮我设计一段 20 秒的双人对话。雨刚停，在一家旧书店里，店主把最后一本书递给客人。客人翻开扉页，发现上面有自己的名字。先给我分镜、两个方向的空景图需求和每一镜结束时书的位置。暂时不要下载模型、生成图片或渲染视频。

方案满意后，直接让它开始制作。它会按[三个阶段](docs/STAGES.md)完成：先出带声音的快速版，再精修到 1080p，需要时再到 4K。想自己把关，就说“逐镜确认”。

没有出图工具也能开始，[这里有两种办法](docs/IMAGES.md#no-image-tool)。

## 你的电脑能不能跑

我们用的是 Windows、RTX 5090（32 GB 显存）和 128 GB 内存。这是我们的测试机，不是最低配置。我们把可用显存和内存限制到 8 GB 显卡、16 GB 内存的水平，同样的模型文件仍然做出了两段相连的对白镜头。真正的 8 GB 显卡会更慢（[预计时间](docs/HARDWARE.md#times-to-expect)），据我们所知，目前还没有人用它做完一整部短片。1080p 精修对显存要求更高，8 GB 显卡建议先做完快速版，再把成片放大到 1080p。

没有 NVIDIA 显卡也不必马上放弃。AMD Radeon（RX 7000、RX 9000）、苹果 M 系列芯片、Intel Arc 和 Linux 目前属于实验性支持，我们没有这些设备，无法实测。[其他硬件](docs/OTHER_HARDWARE.md)（英文）列出了已知情况和需要改动的地方，可以让智能体先读，再决定要不要试。

可以这样问智能体：

> 请读 docs/HARDWARE.md，看看我的电脑适合用哪些模型文件，还缺什么，各有多大。下载前先问我。然后带我跑一次里面的小测试。

前两个阶段的模型约 55 GB，4K 另需约 24 GB，下载时请预留约两倍空间。模型来自 Hugging Face。如果访问不便，可以让智能体改用你信任的镜像，例如设置环境变量 `HF_ENDPOINT`。下载脚本会核对每个文件的大小和 SHA-256。我们还没有通过镜像完整下载过全部模型。

## 中文对白

[MiniMax 的模型说明](https://huggingface.co/MiniMaxAI/MiniMax-H3)把中文列为 H3 稳定支持的对白语言。我们自己只测过德语短片和英语短场景，所以建议先用一句中文对白检查发音、音色和口型，再安排整部短片。

为了让同一个人在各个镜头里声音一致，智能体会在第一个说话镜头通过后，为每个角色截取 2 到 5 秒干净的单人台词，作为之后镜头的[音色参考](docs/FILM_RULES.md#one-voice-per-person-must-stages-1-to-3)。

## 许可

本项目的代码采用 MIT 许可，模型各有自己的许可。[MiniMax H3 社区许可](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/LICENSE)在欧盟、英国、韩国和美国不授予使用权，也不覆盖生成结果。如果你在这些地区，下载前要先向 MiniMax 单独申请授权。其他地区也请先读条款。[详细说明](docs/HARDWARE.md#6-licences)
