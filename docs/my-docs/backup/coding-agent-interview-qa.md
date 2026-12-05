# Coding Agent 项目面试问答讲稿

> 保存于 2026-07-10
> 项目：Page — A small local coding agent for multiple LLM providers (~3160 行 Python，零外部依赖)

---

## 面试问题速览

1. [介绍一下 Coding Agent 这个项目](#q1-介绍一下-coding-agent-这个项目)
2. [做这个 Coding Agent 项目的目的是什么？](#q2-做这个-coding-agent-项目的目的是什么)
3. [用什么框架实现的？](#q3-用什么框架实现的)
4. [架构设计、工具和运行工件，有没有做子 Agent 和主 Agent 的拆分？](#q4-架构设计工具和运行工件有没有做子-agent-和主-agent-的拆分)
5. [有没有在真实的 benchmark 上评估过？](#q5-有没有在真实的-benchmark-上评估过)

---

## Q1: 介绍一下 Coding Agent 这个项目

### 30 秒电梯版

Page 是一个**本地 Coding Agent 执行框架**。我日常用 Claude Code 和 Cursor 写代码，用多了之后就在想——它们内部到底怎么跑的？于是我从零写了一个最小可用的 Agent harness，~3000 行 Python、零外部依赖。它做的事情跟你用 Claude Code 时发生的事是一样的：把你的自然语言请求翻译成一系列文件操作和 shell 命令，在 while 循环里不断调模型、执行工具、记录结果，直到任务完成。区别是——我这个每一行都是透明的。

### 详细展开版

我日常重度使用几款 Coding Agent——**Claude Code 接 DeepSeek-v4-pro** 做日常开发和复杂重构，**OpenAI Codex** 做代码生成和理解，还有国产的 **Trae（字节跳动）** 做交互式编码辅助。三款工具各有优劣，用得越多，越好奇一个问题：**当你对 Claude Code 说"帮我把这个模块的错误处理统一改成 Result 类型"的时候，它内部到底发生了什么？**

你看到的只是它在终端里一行一行地输出它正在读哪个文件、改了哪里、跑什么命令，但你看不到它的控制循环是怎么设计的、上下文是怎么管理的、工具调用是怎么做安全校验的。这些才是 Agent 框架真正的骨架。

所以我就自己写了一个——Page。你可以把它理解成一个**"透明版 Claude Code 的引擎层"**。它做了这么几件跟 Claude Code 类似的事：

**第一，自动感知工作区。** Claude Code 一启动就知道你在哪个仓库、什么分支、最近改了啥。Page 也一样——`WorkspaceContext` 在启动时采集 `git branch`、`git status`、`git log` 和项目文档，塞到 System Prompt 里。这个设计我直接借鉴了 Claude Code——因为它是正确做法：模型不应该浪费 token 去探索"我在哪"，应该一开始就知道。

**第二，受控的工具调用。** Claude Code 有 Bash、Edit、Write、Read、Glob、Grep 等工具。Page 有 7 个：list_files、read_file、search、run_shell、write_file、patch_file、delegate。数量少很多，但覆盖了核心操作。一个跟我使用经验直接相关的设计选择是 `patch_file`——我注意到 Claude Code 的 Edit 工具是精准替换一个文本块，而不是重写整个文件，这避免了模型在重写大文件时删掉不该删的内容。Page 的 `patch_file` 就是借鉴了这个思路，而且做得更严格——要求 old_text 必须精确出现恰好一次，防止意外替换。

**第三，安全边界。** Claude Code 在执行危险操作前会让你 approve。Page 把这个做成了六层显式校验链：白名单→参数校验（含路径沙箱防 `../` 逃逸）→防重复→审批（三级策略 ask/auto/never）→执行前后快照对比。说实话，Claude Code 的安全模型在交互上更成熟——它有更细粒度的权限记忆、有 `/permissions` 管理界面。但我这六层是**透明可审计的**，每一层为什么拒绝、拒绝时的完整上下文都记录在 trace 里。

**第四，全程可审计。** 每次 run 生成三个工件——task_state.json（结论）、trace.jsonl（完整事件流）、report.json（人读的摘要）。Claude Code 也有类似的机制（它的 `.claude` 目录下有对话历史和调试日志），但格式没有公开。Page 的三个工件格式完全是开放的 JSON/JSONL，你可以用 `cat` 和 `jq` 直接分析。

**第五，多模型适配。** Claude Code 虽然好用，但它原生只支持 Anthropic 自家的 Claude 模型。我日常用的方案是 Claude Code 接 DeepSeek-v4-pro（通过在配置里把 API endpoint 指向 DeepSeek 兼容接口），这样兼顾 Claude Code 的交互体验和 DeepSeek 的成本优势。Page 把这个思路做成了更通用的多 Provider 适配——通过 Adapter 模式支持四个 Provider，一行命令切换 `--provider`。Codex 和 Trae 也有各自的模型限制——Codex 绑定 OpenAI、Trae 有自家的模型策略。Page 的 Provider 层让我可以**在同一个任务、同一个框架下做苹果对苹果的模型对比**，这是任何单一商业产品都做不到的。

### 追问防御

**"你说参考了 Claude Code，那你觉得 Claude Code 有什么做得比你好、你做不来的？"**

> 太多了。第一，Claude Code 的工具集比我丰富得多——它有 Notepad（持久笔记）、有 Task（子 Agent 可以并行执行）、有 WebSearch 和 WebFetch。第二，它的流式输出做得很好，你能实时看到模型在"想"什么，Page 是同步阻塞的，等模型全部输出完才解析。第三，Claude Code 的 prompt cache 机制更成熟——它能把稳定前缀缓存起来，跨轮复用，大幅降低延迟和费用。Page 只在 OpenAI 兼容的 Client 上做了 prompt cache 的浅层支持。但说回来，一个 3000 行的个人项目和数十人团队的产品比工程成熟度不现实——我要展示的是**我理解了这些机制的原理，并且能亲手实现核心部分**。

**"和 Codex / Trae / Cursor 这些工具有什么区别？"**

> 我正好都在用，可以讲讲实际体感的差异。**Codex（OpenAI）**擅长代码生成和理解——它的模型对代码语义的把握很准，但交互方式偏传统，就是"你问它答"，自主规划和多步执行能力不如终端 Agent。**Trae（字节跳动）**是国产工具里我比较认可的一款——它的 IDE 集成做得很好，中文场景理解自然比海外工具强，但在复杂任务编排和长上下文管理上跟 Claude Code 还有差距。

> **Claude Code**在这三款里是"自主性最强"的——你对它说一句话，它自己规划、自己读文件、自己改代码、自己跑测试验证，你只需要在关键节点 approve。我特别喜欢它的工具设计——Bash、Edit、Write、Read、Grep 这些工具的语义非常清晰，每个工具什么时候该用、什么时候不该用，在 System Prompt 里都有精确的指引。

> **Page 的定位跟这三者都不同——它不是产品，是引擎。** Claude Code、Codex、Trae 是你可以直接用的车，Page 是让你能造车的底盘和发动机蓝图。你用这三款工具的时候，如果有"它为什么这么做"的疑问——这就是 Page 项目试图回答的问题。

**"你能把 Page 映射到工业级 Agent 的六层架构上吗？"**

> 完全可以。我研究过 Claude Code 和一些开源 Agent 框架的架构，一个工业级 Agent 系统通常分六到七层。Page 虽然只有 3000 行，但每一层都有对应的实现：

```
工业级六层                Page 的对应实现
═══════════════════════════════════════════════════
1. 模型层                providers/clients.py — 4 种 Provider 适配
2. 提示层                prompt_prefix.py — System Prompt + 工具签名 + 示例
3. 策略层                agent_loop.py — ReAct 循环，感知→决策→行动→记录
4. 执行层 (Harness)       runtime.py + tool_executor.py — 六层校验链 + 步数限制
5. 工具与环境层            tools.py — 7 个工具 + 路径沙箱 + shell 白名单
6. 记忆与状态层            features/memory.py + checkpoint.py — 四组件记忆 + 恢复
7. 交互层                cli.py — REPL 交互 + one-shot 模式
```

> 学术界把 Agent 抽象为三要素——Policy（策略）+ Environment（环境）+ Tools（工具）。Page 的 Policy = LLM + prompt + reasoning loop；Environment = 文件系统 + Git 仓库；Tools = 7 个注册工具。这两种拆法本质是一样的，只是粒度不同。我能把 Page 同时映射到这两种框架上，说明我对 Agent 架构的理解不是死记硬背，而是能灵活切换视角。

---

## Q1 附：我对 AI Agent 的认知演进

如果面试官顺着这个话题往下聊"你怎么看 Agent 这个方向"，这是我整理过的思考：

**我的核心认知：Agent 本质 = LLM + 状态机 + 工具系统。** LLM 提供单次推理能力，Agent 负责自主编排完整任务流程，Harness 作为外层脚手架统一管控执行边界。

我研究 Claude Code 和 Fable 5 的 System Prompt 时，提炼了一个最关键的设计原则：**System Prompt 管"模型脑子里的判断逻辑"，Harness 管"模型控制不住的执行边界"。** 这是两套互补的约束体系：

- System Prompt 做的事：什么时候调用哪个工具、输出格式规范、推理前置校验（上下文已有信息不能重复追问）、业务行为准则。这些是"引导"——模型可以选择遵守，也可以不遵守。
- Harness 做的事：硬限制最大循环轮次、强制校验工具输出格式、资源限流（token 上限、bash 超时）、权限管控（修改操作人工确认）、兜底终止（模型无视规则乱输出时直接截断）。这些是"强制"——模型绕不过去。

**为什么需要两套约束？** 因为模型的强项是推理，但用户提供的信息往往不充足——广大用户倾向于问简单直接的问题，而不是写一份完整的提示词。System Prompt 引导模型在信息不足时正确行动（比如调用提问工具而非瞎猜），Harness 在模型仍然犯错时兜底。两者缺一不可：光有 Prompt 没有 Harness → 模型可能死循环；光有 Harness 没有 Prompt → 模型不知道为什么被拦截，用户体验极差。

---

## Q2: 做这个 Coding Agent 项目的目的是什么？

### 30 秒电梯版

坦率讲，**不是为了做一个产品，是为了理解一个产品是怎么做的。** 我用 Claude Code 一年多了，从最早的 beta 版用到现在。它越来越好用，但我对它内部运行机制的好奇心也越来越强。我选择亲手实现一个最小的 Agent harness，因为这是理解"Agent 框架到底怎么跑起来"最快的方式——没有之一。

### 详细展开版

我想从三个真实动机来讲：

**第一，使用中的"黑盒焦虑"。** 我用 Claude Code 处理过很多任务——从简单的"重构这个函数"到"在 20 个文件里把一种错误处理模式替换成另一种"。大多数时候它表现很好，但偶尔会做一些让我困惑的事：为什么在这个文件上它读了 5 次？为什么明明上下文里有相关信息它却忽略了？为什么它选择用 write_file 重写整个文件而不是精准编辑？这些问题如果不看源码、不自己实现一遍，你永远只能猜测。

举个例子：有一次我发现 Claude Code 在做一个简单的文本替换时，先 read_file 了 3 次同一个文件，然后才执行 Edit。我当时就想——它为什么需要读 3 次？是第一次读到的内容在后续轮次的上下文裁剪中被丢了？还是它忘了自己读过？后来我在 Page 里实现分层记忆系统时才真正理解这个问题——如果只靠 history 存原文，旧轮次被裁剪后模型确实会"失忆"；需要一套独立的、结构化的 Memory 系统来缓存文件摘要，不受 history 裁剪影响。

**第二，想验证一些自己的想法。** 用别人的产品只能接受别人的设计决策。自己写框架可以验证"如果让我来设计，我会怎么做"。比如 Claude Code 的子 Agent 可以并行执行——这很强，但也引入了并发控制、结果合并、共享状态等复杂性。我的选择是刻意不做并行：delegate 是串行、同步、只读、单层的。这不是因为我不会做并行，而是因为我想验证**"在最简单的子 Agent 模型下，能做多少事"**。结果发现：只读子 Agent + 主 Agent 执行修改，这个模式在大多数代码理解和调查任务中已经够用了。真正的并发需求主要在"同时搜索多个独立信息源"的场景——那个可以做，但收益/复杂度比需要评估。

**第三，搭建一个实验平台。** 我对"不同模型在同一个 Agent 框架下的表现差异"很好奇。我日常 Claude Code 接的是 DeepSeek-v4-pro——它的推理能力很强、成本可控，但指令遵循偶尔会跳脱，比如有时会忽略 System Prompt 里的输出格式要求直接输出自然语言。Codex 用的是 OpenAI 自家模型，代码理解能力一流但价格贵。Trae 的模型策略不透明，你也不知道它后端跑了什么。Page 的多 Provider 适配让我可以在**同一个任务、同一个框架、同一个配置**下切换模型，做苹果对苹果的对比——DeepSeek-v4-pro vs GPT-5 vs Claude Opus vs 本地 Ollama，结果一目了然。这种横向对比用任何单一商业产品都做不了。

总结：**这个项目的核心产出不是代码本身，而是我在过程中建立的对 Agent 框架的系统性理解。** 我现在能跟你说清楚一个 Agent harness 的每一层做什么、为什么这么做、有哪些 trade-off、和 Claude Code 的做法有什么异同。

### 追问防御

**"那你怎么保证你的理解是对的？Claude Code 的内部实现可能跟你猜的完全不一样。"**

> 确实可能不一样。但我验证自己理解的方式不是"猜 Claude Code 怎么做的"，而是"设计一个合理的方案，实现它，看它能不能工作"。如果在同样的输入下，Page 的行为和 Claude Code 的行为在逻辑上一致（先读文件 → 理解内容 → 精准编辑 → 验证结果），那就说明我的设计思路是对的，不管 Claude Code 内部是不是用了同一套代码。真正重要的是**设计思维**——为什么工具要分 risky/non-risky？为什么 prompt 要分段预算？为什么需要 checkpoint？——这些"为什么"是通用的。

**"你会把这个项目用到实际工作中吗？"**

> 对简单任务——会。比如"帮我在这个文件里找到所有用旧 API 的地方然后替换成新 API"，Page 完全能胜任。对复杂任务——我会用 Claude Code，但**带着完全不同的理解去用**。当我看到 Claude Code 的行为时，我能从框架设计的角度理解它为什么这么做。当它出问题时，我能更快地诊断是上下文管理的锅、还是工具调用的锅、还是模型本身的锅——因为我自己实现过每一层。

**"你做这个项目过程中，对 Agent 设计的理解有什么关键突破？"**

> 最大的突破是想清楚了 **Harness 到底在补什么**。我把它提炼成五件事——Harness 围绕模型/Agent 补充五个维度的能力：

1. **它该怎么工作** — System Prompt + 工具描述 + few-shot 示例，定义行为规范
2. **它现在做到哪了** — TaskState 状态机 + trace 事件流 + checkpoint 快照，全程可追踪
3. **什么算完成** — 模型返回 `<final>` 正常终止 + 步数/重试上限兜底终止，双重保障
4. **它不能乱做到哪里去** — 工具白名单 + 路径沙箱 + 审批策略 + 资源限流，硬性边界
5. **一次会话怎么开始、结束、交接** — Session 持久化 + `--resume` 恢复 + Memory 跨轮保持

> 这五件事在 Claude Code 里都有对应——虽然它的实现更复杂。比如 Claude Code 的 `/permissions` 对应我的审批策略，它的对话历史持久化对应我的 session.json，它的 `.claude` 目录对应我的 `.page` 目录。能自己做一遍之后再看别人的产品，你能看到的不只是"它有什么功能"，而是"它在每一层做了什么设计取舍"。

**"你怎么看待 Agent 设计中的枚举负面行为 + 分层治理方法论？"**

> 这是我做 Page 时形成的一套设计方法，后来在分析 Claude Code 和 Fable 5 的 System Prompt 时发现它们用的也是同一套思路。具体来说：

> 第一步，**枚举模型的天然负面行为**：过度输出、重复提问、工具混用、格式错乱、无限循环、忽略上下文已有信息。这些不是你 prompt 写得不够好，而是 LLM 的统计本质决定了它们会以一定概率出现。

> 第二步，**分层治理**。轻度行为偏差（选错工具、提问方式不对）→ 在 System Prompt 里加判定规则和分支阻断语句——这是"软约束"。硬性执行风险（死循环、超大文件读写、高危覆盖、畸形 JSON）→ 交给 Harness 做强制拦截——这是"硬约束"。Fable 5 的 System Prompt 里有一个特别好的例子：它在工具描述里写"如果你需要问用户问题，不要写成 prose bullet，而是调用 ask_user_input_v0 工具"——这就是把"提问"从 NLP 输出行为升级为 API 调用行为，用软约束解决了模型爱唠叨的问题。

> 这套方法论不是某个论文里的，是我自己做项目 + 分析产品 + 读 System Prompt 的源码分析后自己总结的。面试官如果问"你怎么保证 Agent 的行为质量"，我可以从枚举负面行为讲到分层治理，再讲到具体在代码里哪个模块实现了哪一层——这是实打实的工程经验，不是背八股文。

---

## Q3: 用什么框架实现的？

### 30 秒电梯版

**没有用任何框架。** 纯 Python 标准库，`dependencies = []`，零外部依赖。HTTP 用 `urllib.request`，CLI 用 `argparse`，shell 用 `subprocess`。这就是我前面说的"技术 taste"——当你真正要理解一个东西怎么工作的时候，每个外部依赖都是一层你需要绕过的抽象。LangChain、AutoGPT 这些我调研过但刻意不用，因为它们的抽象层让你看不到核心循环。

### 详细展开版

这个问题我分三块讲：用了什么、为什么不用框架、以及这个选择背后的技术 taste。

**用了什么：**

全标准库。HTTP 通信用 `urllib.request` 发请求，手动解析 JSON 和处理 SSE 流。CLI 用 `argparse`。进程管理用 `subprocess.run()` 跑 shell 命令和 Git 命令。持久化用纯 JSON 文件——session 存 json，trace 存 jsonl（每行一个 JSON 对象，追加写入），工件用原子写（先写临时文件再 `replace`）。唯一的外部 dev 依赖是 pytest。

**为什么不用框架——三段真实经历：**

1. **LangChain 的教训。** 我早期尝试用 LangChain 搭 Agent 原型。写了 200 行代码，调通了，但我发现完全说不清这个 Agent 的控制循环到底是怎么跑的——LangChain 的 AgentExecutor 内部封装了太多层，你想知道 prompt 是怎么拼的、工具是怎么被调用的，你得追着源码翻七八个文件。后来我决定不用它，自己写——当你自己写了 while 循环，你才真正理解 ReAct 的停机条件应该怎么设、工具调用失败后应该怎么处理。

2. **Claude Code 的启发。** Claude Code 本身也不是基于 LangChain 或任何 Agent 框架构建的——它是 Anthropic 自己用 TypeScript 写的。这给了我信心：**一个好的 Agent 框架不需要依赖另一个框架**，它的核心就是一个控制循环 + 工具调度 + prompt 管理。这三个任何合格的后端工程师都能写。

3. **AutoGPT 的反面教材。** AutoGPT 很早就有 Multi-Agent 和插件市场，听起来很强。但实际用的体验很差——它经常在没有足够信息的情况下做出不可逆的操作，而且你很难理解它为什么做了某个决策。这让我意识到**Agent 框架的核心竞争力不是功能多，而是安全、可控、可理解**。所以 Page 的设计原则是"每一步都在平台控制之下"——工具白名单、步数上限、审批策略、checkpoint——宁可功能少，也要行为可预期。

**技术 taste——什么时候该零依赖：**

零依赖不是教条。如果我在做一个生产级的 Web 应用，我会毫不犹豫地用 FastAPI + Pydantic + SQLAlchemy，因为那些轮子太大太重，不值得重写。但 Agent harness 的核心逻辑不到 3000 行——控制循环 200 行，工具执行 160 行，上下文管理 500 行——这种体量下，依赖的重量大于它省下的工作量。而且**一个操作你文件系统和 shell 的工具，你不想因为某个依赖库的 0.1.1 版本有个安全漏洞就让整个系统变得不可控**。

### 追问防御

**"LangChain 真的那么差吗？"**

> 不是差，是定位不同。LangChain 适合快速原型——你用它的 ChatOpenAI + AgentExecutor + Tool 抽象，100 行就能跑起来一个能调用工具的 Agent。但当你需要深入理解 Agent 的行为、做精细的调试和优化时，它的抽象层就开始成为障碍了。**我的建议是：用 LangChain 快速验证想法，但如果要深入学习 Agent 原理，一定要自己裸写一遍。** 裸写一遍之后，你再用 LangChain 就能理解它内部的 AgentExecutor 为什么那么设计、有哪些地方可以优化。

**"那为什么不用 httpx 替代 urllib？连 Claude 的 SDK 都不用？"**

> httpx 确实更好用——连接池、超时控制、自动重试。但我刻意不用——不是因为我反对 httpx，而是因为我想让这个项目的学习成本降到最低：你不需要 `pip install` 任何东西，clone 下来就能跑。对于教学级项目来说，**"零安装成本"比"代码更优雅"重要得多**。至于 Anthropic 的官方 SDK——我写了 Anthropic 兼容的 Client，但因为 Page 主要用 DeepSeek 做日常实验（便宜），Anthropic Client 目前是最简单的实现。如果以后要深度用 Claude 的 prompt cache API，接入 SDK 也是合理的。

**"你了解 LangChain、LangGraph、LlamaIndex 这些框架吗？和你的 Page 比呢？"**

> 我调研过，而且很清楚各自的定位。如果要做一个本地代码知识库 Agent，这三者可以这样组合：LlamaIndex 负责读取项目全部代码文件、构建向量索引、做代码片段精准检索（它内置了很多高级检索策略——父子分层检索、自动合并片段、子问题拆解）；LangChain 负责统一封装模型和工具；LangGraph 负责搭建循环状态机——实现"用户需求 → 检索代码（调 LlamaIndex）→ 修改文件 → 运行测试 → 校验结果 → 再次修改"的闭环。

> 但 Page 刻意不依赖它们中任何一个。原因不是我反对框架——LangGraph 的状态机设计其实非常优雅——而是**用框架和"理解框架内部怎么跑的"是两件不同的事**。如果你用 LangGraph 搭了一个 Agent，面试官问你"控制循环的 while 条件怎么设的""工具调用失败后的重试策略是什么"，你只能回答"LangGraph 内部处理的"。如果你自己写了 AgentLoop，你能把这 200 行代码的每一个分支讲清楚。

> **我的技术 taste：学习时裸写，生产时用框架。** 裸写一遍之后，你再用 LangGraph，你能理解它的 StateGraph 为什么那样设计、哪些地方它在替你处理你以为不存在的边界条件。这个理解深度，纯靠"用"是建立不起来的。

**"你对 Context（上下文）和 Memory（记忆）的区别怎么看？这是做 Agent 最容易踩的坑。"**

> 这个区分是我在做 Page 的 ContextManager 和 LayeredMemory 时真正体会到的，后来我在自己的学习笔记里做了系统总结：

> **记忆是长期仓库，上下文是单次临时素材包。** 记忆存在本地文件/数据库里，模型不会自动读取；上下文是每次调用 LLM 时塞进 API `messages` 数组里的东西，模型当下能直接看见、立刻拿来思考。记忆不会直接参与推理——必须由 Harness 主动筛选、压缩、组装成上下文，模型才能使用。

> 开发里最容易踩的三个坑，Page 都做了针对性的设计：① 混淆二者——直接把全部历史记忆塞进上下文，瞬间打满 token 上限。Page 的解法是五段式 prompt + 分段预算控制，记忆只在 memory 段和 relevant_memory 段中按需出现。② 无记忆机制——重启 Agent 后完全忘记之前需求。Page 的解法是 session.json 持久化 + `--resume`。③ 无上下文压缩——记忆里的内容不做摘要直接灌入上下文，模型被冗余信息干扰。Page 的解法是 history 段的智能压缩（旧 read_file 去重+摘要化、旧 tool 输出截断）。

> 如果你让我用一句话区分：**记忆是"仓库里有什么"，上下文是"这一次给模型看什么"。两者的桥梁是 Harness 的 ContextManager——它决定从仓库里挑哪些东西、怎么压缩、怎么排序。**

---

## Q4: 架构设计、工具和运行工件，有没有做子 Agent 和主 Agent 的拆分？

### 30 秒电梯版

有做，但是刻意做得**最小化**。架构上分了四层：CLI 入口→Agent 编排→Context 组装→横切能力（Tool/Memory/Provider/安全/持久化）。工具设计直接借鉴了 Claude Code 的思路——7 个工具、risky/non-risky 分类、审批策略。运行工件是我自己设计的开放格式审计体系。子 Agent 做了——叫 delegate——但限死了只读、步数受限、最多一层嵌套。设计哲学是"委派是为了调查，不是为了放权"。

### 详细展开版

分三块讲：

#### 一、架构分层——和 Claude Code 的对比

Claude Code 的架构（从公开信息和行为推测）大概也是分层但更复杂——它有 CLI 层、Session 管理层、Agent 执行引擎、工具注册与权限系统、MCP 服务器集成层、上下文管理与 prompt cache 系统。Page 的四层是把这些核心能力做了**最小化但完整的映射**：

```
我的四层                    对应 Claude Code 中大概是
─────────────────────────────────────────────────
CLI 入口层                  CLI + 配置管理
Agent 编排层                 Agent 执行引擎 (ReAct loop)
Context 组装层               上下文管理 + Prompt cache
Tool / Memory / Provider 层  工具注册 + MCP + 记忆 + 模型适配
```

核心设计理念是**组合优于继承**——`Page` 类不继承任何东西，而是把 ModelClient、Workspace、ToolExecutor、ContextManager、Memory、Checkpoint 这些独立子系统装配在一起。这跟 Claude Code 的做法推测是一致的——Agent 是一个"执行环境"而不是一个"智能体基类"，模型才是决策者，框架负责安全边界和基础设施。

#### 二、工具体系——哪些是借鉴 Claude Code、哪些是自己设计的

**7 个工具、两类分级（借鉴 Claude Code 的 risky/non-risky 分类）：**

| 工具 | 类型 | 借鉴来源 | 我的改动 |
|---|---|---|---|
| `list_files` | 只读 | Claude Code 的 Glob/LS | 简化，不支持 glob pattern |
| `read_file` | 只读 | Claude Code 的 Read | 增加了行号输出和行范围 |
| `search` | 只读 | Claude Code 的 Grep | 优先用 ripgrep，fallback 纯 Python |
| `run_shell` | risky | Claude Code 的 Bash | timeout 限制 + 环境变量白名单过滤 |
| `write_file` | risky | Claude Code 的 Write | — |
| `patch_file` | risky | Claude Code 的 Edit | 更严格：old_text 必须精确出现恰好一次 |
| `delegate` | 只读 | Claude Code 的 Task | 只读 + 步数限制 + 深度限制 |

`patch_file` 的"精确一次"约束是我有意比 Claude Code 做得更严格的地方。Claude Code 的 Edit 工具允许你指定 `old_string`，如果出现多次它会报错让你更精确。Page 直接把这个约束做进了参数校验——出现 0 次或 >1 次都直接拒绝。理由是：**模糊的操作应该尽早失败，而不是让模型去猜**。

**六层安全校验链：**

这个设计是 Claude Code 安全模型的"显式化"。Claude Code 在执行危险操作前有审批机制，但它内部的校验顺序和边界条件是黑盒。我把这个流程拆成透明的六层：

1. 白名单 → 2. 存在性 → 3. 参数（含路径沙箱）→ 4. 防重复 → 5. 审批 → 6. 执行前后快照对比

每一层被拒绝时，trace 里都有完整的拒绝原因和上下文。这意味着**你可以事后精确审计"为什么那次操作被拦截了"**——这在 Claude Code 里只有 `/permissions` 的简要信息。

**3 类运行工件——自己设计的开放格式：**

这个不是借鉴 Claude Code，因为 Claude Code 的内部工件格式没有公开。我是从"三种消费者"的需求出发设计的：

| 工件 | 消费者 | 核心问题 |
|---|---|---|
| `task_state.json` | 评测系统 | "这次 run 成功了吗？" |
| `trace.jsonl` | 调试者 | "每一步发生了什么？" |
| `report.json` | 人 | "整体情况怎么样？" |

选择了 JSON/JSONL 而不是二进制或数据库——因为**透明性是最重要的**。你可以用 `cat trace.jsonl | jq '.event'` 直接看事件类型，不需要任何解析工具。

#### 三、子 Agent（delegate）——和 Claude Code Task 的对比

Claude Code 的 Task 机制很强：可以并行执行多个子 Agent，每个可以有自己的工具集，甚至可以写文件和执行命令。Page 的 delegate 故意做到**最简**：

```python
# 子 Agent 的五重限制
child = Page(
    read_only=True,          # 只读——不能写文件、不能跑 shell
    max_steps=3,             # 最多 3 步（主 Agent 默认 6 步）
    depth=self.depth + 1,    # 深度 +1
    max_depth=1,             # 最多嵌套一层
    approval_policy="never", # 不弹审批——直接拒绝 risky 操作
)
```

**为什么不做 Claude Code 那样的并行子 Agent？**

不是不会做——技术上就是 `concurrent.futures` 的事。而是我想清楚了一个问题后才决定"不做"：并行子 Agent 的收益主要在什么场景？**当你需要同时从多个独立信息源获取信息时**——比如"同时读 3 个配置文件然后汇总"。这个场景用串行子 Agent 也能解决，只是慢一点。而并行的代价呢？并发控制、结果合并、共享 session state 的线程安全、用户审批的并发 UI——这些复杂度对于一个 ~3000 行的教学框架来说太大了。

**我的技术 taste：在最小化实现中先验证核心价值，再做工程优化。** delegate 证明了"子 Agent 架构在这个框架里是可工作的"，就够了。并行化是下一层的事。

### 追问防御

**"delegate 这么受限，实际能解决什么问题？"**

> 一个典型场景：父 Agent 收到"重构这个模块的错误处理"的指令。它自己不太确定这个模块有哪些文件、每个文件的错误处理模式是什么。于是它把 delegate 派出去——"帮我看一下 src/ 目录下所有涉及错误处理的文件，汇总它们的处理模式"。Delegate 用最多 3 步（list_files → read_file 几个关键文件 → 返回摘要），然后把结论汇报给父 Agent。父 Agent 拿着这个"调查报告"来决定怎么重构。这个模式在生产级的 Coding Agent 里非常常见。

**"你研究过 Claude Code / Fable 5 的工具设计吗？有什么发现？"**

> 研究过。我专门分析了 Fable 5 的 System Prompt，它的工具设计哲学可以用一句话概括：**工具 = schema + 说明书。** Schema 描述参数，是"形"——工具长什么样。说明书描述如何用、何时别用、怎么不误用，是"心法"。

> 几个让我印象很深的设计细节：

> 第一，**参数顺序本身就是约束**。Fable 5 要求模型输出工具 JSON 时字段严格按 `description → path → file_text` 的顺序排列。这不只是为了解析方便——更深层的原因是"顺序给模型思考排了个序"。先想 description（为什么写这个文件），再 path（写哪里），最后 file_text（写什么）。而且把最长的 file_text 放最后能规避超长文本破坏 JSON 解析的风险。

> 第二，**教模型什么时候闭嘴**。Fable 5 在 `ask_user_input_v0` 工具的描述里写："If you do need to ask and you're about to write clarifying questions as prose bullets, STOP — those go in this tool instead." 本质是把"提问"从 NLP 输出行为升级为 API 调用行为——模型想"说出来"的问题必须走工具。这比在 System Prompt 里写一百遍"不要啰嗦"都有效，因为它给了模型一个具体的行为替代方案。

> 第三，**模型的知识有保质期**。Fable 5 的 System Prompt 明确告诉模型："partial recognition from training does not mean current knowledge. An unfamiliar capitalized word is almost certainly a name that postdates training." 这比泛泛地说"你不确定就搜索"要精确得多——它给了模型一个具体的判断标准。我做 Page 的时候在 prompt 设计上也借鉴了这个思路：告诉模型"你看到的 Git 状态是实时的，但你对代码库的理解可能已经过时了，不确定就 read_file"。

**"你对 MCP（Model Context Protocol）和 Function Calling 的区别怎么看？"**

> 这是一个很好的问题。我用一句话区分：**Function Calling 是"我自己会什么"，MCP 是"我能找到谁会"，MCP Registry 是"世界上有哪些人能帮我"。**

> 本质上，MCP 就是把 Function Calling 的"执行端"从 Agent 进程内搬到了外部进程/服务上，中间加了一层标准协议来做连接和发现。原来你写在代码里的 tool spec（description、inputSchema），在 MCP 里仍然存在，只是由 Server 而不是 Agent 代码来提供了。

> Page 目前用的是 Function Calling 模式——7 个工具硬编码在 `tools.py` 里，spec 和 runner 都在同一进程。这是最简单的实现，适合教学级项目。MCP 的优势在于：一份 MCP Server 写好了，Claude Code、Codex、Trae、你自己写的 Agent 全部通用，不需要为每个平台重写工具。而且 MCP 原生支持 SSE 远程服务，可以对接云端数据库和 API。

> Anthropic 最近把 MCP Registry 作为基础设施来运营——这让我想到 npm registry 或 PyPI 对各自生态的意义。对开发者而言，选型 MCP Server 不再靠口碑，而是靠可查询、可审计的元数据。**如果 Page 要做生产化，我会优先接入 MCP 协议来替代硬编码的工具注册。** 这是"自己做"到"生态复用"的自然演进。

**"你对路径沙箱安全有什么理解？"**

> 我在 Page 里实现了两层防护，后来专门研究了符号链接逃逸这个更深层的安全问题。大多数 Agent 框架只防 `../` 目录穿越——这个很简单，检查路径字符串是否包含 `../` 就行。但符号链接逃逸是更隐蔽的绕过：攻击者在项目目录里创建一个软链接，外表看起来是 `D:/project/app-config.json`（路径完全在沙箱内），但真实指向 `C:/Users/xxx/.ssh/id_rsa`。基础的字符串校验完全防不住，因为它不包含任何可疑字符。

> 防御方式：每次操作文件前，先 `resolve()` 拿到真实底层路径，再校验真实路径是否还在项目根目录内。Page 的 `Page.path()` 方法（`runtime.py:771`）就做了这个——先用 `Path.resolve()` 解析符号链接，再用 `os.path.commonpath` 校验真实路径是否在 workspace root 内。这十二行代码是整个安全模型的关键防线。

**"你用 ReAct 模式做控制循环，但你了解 ReAct 的局限吗？"**

> 了解，而且我在学习笔记里专门分析过。ReAct 有三个主要问题：第一，token 浪费——每轮都要把完整的观察结果塞回 prompt，几轮下来上下文就膨胀了。Page 的 ContextManager 分层预算和智能压缩就是为了缓解这个问题。第二，应用层代码复杂——需要解析和拼接模型输出。Page 的 `parse()` 函数要同时支持 JSON 格式和 XML 格式的工具调用解析。第三，也是最本质的——**ReAct 是为弱推理能力模型设计的**，它通过显式的 Thought→Action→Observation 循环来补偿推理能力不足。但现在的强模型（Claude Opus、DeepSeek-V3）内部已经能做多步推理，不需要显式地"想一步、做一步"。

> Claude Code 据我观察可能没有用传统的显式 Thought 步骤——它的每一次工具调用之间没有"我现在想…"这类中间文本。设计的哲学是：**信任模型的推理能力，保持应用框架尽可能简单。** Page 目前还是标准 ReAct，但如果要演进，我会考虑一个"隐式推理"模式——模型在单次 `complete()` 调用中可以直接输出多个工具调用，由 Harness 串行或并行执行，而不是每轮只能做一个动作然后等待下一轮。

**"你了解 Claude Code 的定制体系吗？CLAUDE.md、Rules、Skills、Hooks、Subagents 这些？"**

> 了解，我专门梳理过这五者的区别和定位：

- **CLAUDE.md**：项目永久家规。放在项目根目录，每次对话自动加载进上下文，全程强制遵守。只能写静态规则，不能执行命令。Page 目前的对应物是 System Prompt 中的 rules 段落——但还不够灵活，如果要做生产化，我会支持项目级 `.page/rules.md` 的自动加载。
- **Rules**：单次对话的临时约束。关掉对话就没了。Page 目前没有对应机制——这是一个明显的功能缺口。如果我继续做，会加一个 `--rules` 参数来注入临时约束。
- **Skills**：手动或自动触发的可复用操作流程（`/xxx` 指令）。Page 目前没有——所有工具都是原子操作，不能编排成多步流程。但 benchmark 任务定义（`coding_tasks.json`）可以被看作是一种"预编排的 skill"。
- **Hooks**：自动触发的监听脚本——AI 做某个操作前/后自动执行一段逻辑。比如"每次 write_file 后自动格式化"。Page 的 `ToolExecutor` 有执行前后快照对比，但只为安全审计，没有做用户自定义的回调——这是一个很好的扩展方向。
- **Subagents**：AI 分身，单独扛复杂大任务。Page 的 delegate 就是这个，但能力远不如 Claude Code 的版本。

> 分析这五个机制时我理解到一件事：Claude Code 之所以强大，**不是因为它有一个特别聪明的控制循环，而是因为它在 Agent 周围构建了一整套可编程的定制体系**。这就像 Emacs——核心只是一个 Lisp 解释器，但它的 hook 系统和 package 生态让它能变成任何东西。Page 目前只有核心循环，还没有这套定制体系——但如果要往产品方向演进，这就是路线图。

---

## Q5: 有没有在真实的 benchmark 上评估过？

### 30 秒电梯版

没有跑 SWE-bench——那需要真实的高能力模型和大量 API 费用，对于个人项目来说成本偏高。但我设计了一套**框架级别的确定性 benchmark**：12 个固定回归任务 + FakeModelClient（预设模型输出），验证的是框架本身的行为正确性——工具安全、上下文压缩、记忆系统——而不是模型的 Coding 能力。如果你问"能不能接 SWE-bench"，答案是技术上零障碍，只需要换模型和数据集。

### 详细展开版

这个问题我拆成三部分：为什么没跑 SWE-bench、我跑了什么、以及我对 AI 评测的理解。

**为什么没跑 SWE-bench：**

SWE-bench Verified 是现在 Coding Agent 领域最权威的 benchmark——它包含 500 个真实的 GitHub issue，要求模型理解大型代码库、定位 bug、生成 patch、通过项目自带的测试。Claude Opus 4 在 SWE-bench Verified 上的得分是 72.7%（截至 2025 年中）。跑一轮 SWE-bench 需要：每道题至少几十轮模型调用、一个能力足够的模型（用便宜的模型根本做不出来）、大量 API 费用（用 Claude Opus 跑一轮可能要上千美元）。

作为个人项目，这个成本对我来说不合理。而且我的目标不是证明"某个模型多强"——那是 Anthropic 和 OpenAI 之间的事——我的目标是验证"框架本身的控制循环、安全边界、上下文管理是否正确工作"。

**但我跑了一套更精准的东西——框架级回归测试：**

12 个固定任务，分 5 类：

| 类别 | 测什么 | 为什么要测 |
|---|---|---|
| 文档编辑（3 个） | read_file + patch_file 的基本协作 | 最基本的工具链是否正确 |
| 文本编辑（2 个） | patch_file 的精确替换能力 | "精确一次"约束是否正确执行 |
| 工具边界（4 个） | 非法参数恢复、路径逃逸拒绝、步数上限、重试上限 | 安全边界和故障恢复 |
| 记忆依赖（2 个） | follow-up 阶段的重复读文件次数 | 分层记忆是否真的消除了冗余操作 |
| 上下文压缩（1 个） | 长上下文场景下 prompt 不超预算 | 预算控制是否正确 |

每个任务用 `FakeModelClient` 预设模型的每一步输出——这意味着**每次运行是完全确定性的**，你跑 100 次结果都一样。这对框架验证来说是巨大优势：如果某个改动导致测试失败，你立刻知道是框架的哪个行为变了，而不是模型随机性的噪音。

**量化结果（这是真跑出来的数据）：**

- 12 个任务 100% 通过
- 上下文压缩：平均 prompt 从 7082 → 5664 字符，压缩率 16.19%，最高 33.28%
- 记忆系统：follow-up 阶段重复读文件次数从 60 降到 0
- 安全校验：路径逃逸 100% 被拦截

**我对 AI 评测的理解——框架 vs 模型是两件不同的事：**

现在 AI 领域的 benchmark 几乎全部聚焦在"模型能力"上——SWE-bench、HumanEval、MBPP、GSM8K——它们测的是模型这个"大脑"有多聪明。但很少有人关注"这个大脑所在的身体"——Agent 框架——有多可靠。

打个比方：
- **SWE-bench** 测的是驾驶员（模型）的驾驶技术——能不能在城市道路（真实代码库）上安全到达目的地（修好 bug）
- **Page 的 benchmark** 测的是车辆（框架）本身的可靠性——刹车灵不灵（安全校验）、油箱会不会漏（上下文预算）、行车记录仪是否正常（trace/report）

一辆车首先要刹车可靠，然后才能谈驾驶技术测试。我觉得 Agent 框架也应该首先通过**框架级回归测试**，然后才去跑 SWE-bench。现在行业里几乎没人关注框架级的 benchmark——这也是为什么我选择在这个方向投入精力。

**如果能接入 SWE-bench，怎么做？**

技术上是零障碍的。SWE-bench 的核心输入是：一个 GitHub issue 描述 + 一个 Docker 镜像（包含代码库和测试）。Page 需要做的改动是：
1. benchmark loader 从 `coding_tasks.json` 换成 SWE-bench 的数据集
2. `FakeModelClient` 换成真实的强模型（Claude Opus 或 DeepSeek-V3）
3. verifier 从简单的 shell 命令换成 SWE-bench 的测试框架

框架本身的 `ask()` 接口不需要任何改动——这正好印证了 Provider 模式和工具抽象的设计是正确的。

### 追问防御

**"面试官可能会追问：那你跟有没有做过和 Claude Code 的横向对比？"**

> 没有在同一个 benchmark 上对比过。这是一个工程资源问题，不是技术能力问题。但我可以提供一个思路：用 Page 的多 Provider 适配能力，可以在同一个任务上、用同一个模型（比如 Claude Opus）、切换两个框架（Page vs Claude Code），对比完成率、步数效率、token 消耗。这个实验设计本身就能说明我对评测方法论的理解。不过坦率地说——一个 3000 行的个人框架和一个专业团队的产品比这些指标，结果大概率是 Claude Code 更好，因为它在工程细节和 prompt 优化上有更多积累。但**能设计出这个对比实验、能解释清楚各个指标的差异来自框架的哪一层**，已经说明了我对 Agent 系统的理解深度。

**"FakeModelClient 能测出真实问题吗？"**

> 能测出框架的问题，不能测出模型的问题。这两类 bug 要分开：框架的 bug 是"给定正确的模型输出，框架做了错误的处理"——比如 parse 阶段的格式解析错误、工具校验时错误的拒绝、上下文压缩时裁掉了不该裁的内容。这类 bug 用确定性测试最有效——因为你可以精确构造触发条件并验证修复。模型的 bug 是"模型输出了错误的内容"——这类需要用真实模型和真实任务来测。Page 目前的 focus 是框架正确性，因为框架是基础，基础不牢的话模型再强也没用。

**"整个项目的设计方法论是什么？你怎么保证做出来的东西是合理的？"**

> 我的设计方法论可以总结为四步，这不是某个论文里的，是我自己做项目 + 分析 Claude Code 产品 + 读 System Prompt 源码后自己提炼的：

> 第一步，**枚举模型的天然负面行为**。LLM 的统计本质决定了一些行为会以一定概率出现：过度输出、重复提问、工具混用、格式错乱、无限循环、忽略上下文已有信息。我列了一个清单，每一项在 Page 里都有对应的防御。

> 第二步，**分层治理**。轻度行为偏差（选错工具、提问方式不对）→ 在 System Prompt 和工具描述里加判定规则和分支阻断——"软约束"。硬性执行风险（死循环、超大文件读写、高危覆盖文件、畸形 JSON）→ 交给 Harness 做强制拦截——"硬约束"。Page 的 `prompt_prefix.py` 负责软约束，`tool_executor.py` 的六层校验链负责硬约束——这两个文件加起来不到 300 行，但覆盖了从"引导"到"强制"的完整约束频谱。

> 第三步，**适配普通用户输入习惯**。默认用户需求简短、信息不全——这是现实。Harness 不能假设用户会给完美的 prompt，而应该内置信息采集工具和模糊需求的澄清逻辑。Page 的 WorkspaceContext 自动采集 Git 状态就是为了这个——用户说"修 bug"，模型至少知道在哪个仓库、最近改了什么、有哪些测试。

> 第四步，**统一交互范式**。每种操作只留一条合法出口。比如搜集信息只用一个工具，修改文件只用 patch_file（而不让模型同时有 write_file 和 patch_file 后自己选）。目的是消除模型多种输出形态带来的兼容成本——模型不需要纠结"我该用 write 还是 patch"，只有一个正确答案。

> 这套方法论的好处是：它不依赖特定模型或特定框架，是用来**评估任何一个 Agent 系统设计质量**的通用框架。面试官如果问我"你怎么评价一个 Agent 产品的设计好坏"，我可以用这四步去分析——不管是 Claude Code、Codex、Trae 还是开源方案。

---

## 附录：项目关键数据速查

| 指标 | 数值 |
|---|---|
| 代码行数 | ~3160 行 Python |
| 外部依赖 | **0**（仅 dev 依赖 pytest） |
| 核心模块数 | 12 个 .py 文件 |
| 支持 Provider | 4 种（OpenAI 兼容 / Anthropic 兼容 / Ollama / Fake） |
| 工具数量 | 7 个（6 个基础 + 1 个 delegate） |
| 运行工件 | 3 类（task_state.json / trace.jsonl / report.json） |
| 安全校验层 | 6 层（白名单→存在性→参数→防重复→审批→快照对比） |
| Checkpoint 触发点 | 4 种（工具执行后 / 上下文压缩 / 新鲜度变化 / 运行时身份不匹配） |
| 上下文分段 | 5 段（prefix / memory / relevant / history / request） |
| 记忆组件 | 4 个（短期工作集 / 文件摘要 / 情节笔记 / 持久记忆） |
| Benchmark 任务 | 12 个固定回归任务 |
| 测试覆盖 | 17 个测试文件 |

---

## 深度剖析：五段式 Prompt × 四组件记忆 × 三类运行工件 的关系

> 面试官可能会追问："你说了这么多——上下文管理、记忆系统、运行工件——它们之间到底是怎么配合的？数据是怎么流转的？"
>
> 这一节把三者的关系彻底讲清楚。

### 先给一个一句话结论

**记忆是"仓库"（持久存储），Prompt 是"橱窗"（每轮展示给模型看），运行工件是"账本"（事后审计）。** 三者形成一条数据流水线：记忆 → Prompt → 模型决策 → 工具执行 → 运行工件记录，然后工具执行的结果又反过来更新记忆，形成闭环。

---

### 一、先搞清楚各自长什么样

#### 五段式 Prompt（ContextManager，每轮动态组装）

发给模型的完整 prompt 由 5 段拼接而成，每段有独立的字符预算：

```
┌────────────────────────────────────────────── 12000 字符总预算 ──┐
│ prefix (3600)                                                      │
│ System Prompt + 工具签名 + 正确示例 + Workspace 快照 + Checkpoint   │
├────────────────────────────────────────────────────────────────────┤
│ memory (1600)                                                       │
│ 任务摘要 + 最近文件列表 + 文件摘要 + 笔记数量 + 持久记忆 topic 列表  │
├────────────────────────────────────────────────────────────────────┤
│ relevant_memory (1200)                                              │
│ 按关键词从记忆库检索出的相关笔记正文（最多 3 条）                      │
├────────────────────────────────────────────────────────────────────┤
│ history (5200)                                                      │
│ 压缩后的对话历史（旧轮次摘要化，优先保留最近消息）                      │
├────────────────────────────────────────────────────────────────────┤
│ current_request (永不裁剪)                                           │
│ 当前用户请求                                                        │
└────────────────────────────────────────────────────────────────────┘
```

关键点：**prefix 和 memory 是"稳定但不完全静止"的**——prefix 在工作区变化时重建，memory 在每轮工具执行后更新。history 是"不断增长的"。request 是每轮固定的。

#### 四组件记忆（LayeredMemory，跨轮持久化）

```
state (dict, 每次 ask() 结束时写入 session.json)
├── ① working (短期工作集)
│   ├── task_summary: str          ← 当前任务一句话摘要
│   └── recent_files: [str]        ← 最近读/写的文件（最多 8 个，FIFO）
│
├── ② file_summaries (文件摘要，state 顶层 key)
│   └── {path: {summary, created_at, freshness(sha256)}}
│
├── ③ episodic_notes (情节笔记)
│   └── [{text, tags, source, created_at, note_index, kind}]
│       (最多 12 条，FIFO)
│
└── ④ durable memory (持久记忆，独立磁盘存储)
    └── .page/memory/
        ├── MEMORY.md              (索引文件)
        └── topics/
            ├── project-conventions.md
            ├── key-decisions.md
            ├── dependency-facts.md
            └── user-preferences.md
```

关键点：①②③ 随 session.json 持久化（跨 run 保留），④ 写磁盘（跨 session 永久保留）。Memory 和 History 是**两条独立的存储路径**——History 存"完整事件流"，Memory 存"结构化认知摘要"。

#### 三类运行工件（RunStore，每次 ask() 落盘）

```
.page/runs/<run_id>/
├── task_state.json    ← 原子写入：任务结论（状态 + 步数 + 最终答案）
├── trace.jsonl        ← 逐行追加：完整事件时间线（每一步的 event + timestamp）
└── report.json        ← 原子写入：给人看的摘要（task_state + prompt_metadata + durable 变更）
```

关键点：三个文件服务三种不同的读者——系统（task_state）、调试者（trace）、人（report）。写入方式各取最优：原子写防崩溃，追加写支持流式。

---

### 二、核心关系：记忆是"仓库"，Prompt 是"橱窗"

这是理解三者关系最关键的一步。**记忆组件里的数据不是直接全部塞进 Prompt 的，而是经过"选择性渲染"——只把当前轮次最需要的部分展示给模型。**

具体映射关系：

```
记忆组件（存储）                      Prompt 段（展示）            展示策略
═══════════════════════════════════════════════════════════════════════════
① working.task_summary       →  memory 段: "- task: ..."       直接展示全文
① working.recent_files       →  memory 段: "- recent_files: .."直接展示列表
② file_summaries             →  memory 段: "- file_summaries:" freshness 校验通过的才展示
                                                              只展示最近 6 个文件
③ episodic_notes (数量)      →  memory 段: "- episodic_notes:4"只展示数量，不展示正文
③ episodic_notes (正文)      →  relevant_memory 段             按关键词检索，最多 3 条
④ durable_topics (名称列表)  →  memory 段: "- durable_topics:" 只展示 topic 名称
④ durable memory (笔记正文)  →  relevant_memory 段             按关键词检索，和 ③ 混合排序
```

用一个生活类比来理解：

> **记忆是一个大仓库**，里面分类存放着各种东西——正在进行的任务卡片（①）、读过的文件便签（②）、过程中发现的笔记（③）、项目长期的约定文档（④）。
>
> **Prompt 是每次开会时铺在桌上的"仪表盘"**——你不可能把整个仓库搬上桌，只能挑当前最相关的东西放上去。仪表盘上永远有：任务名称、最近碰过的文件列表、文件便签的摘要。笔记正文平时只显示"你有 4 条笔记"，只有在当前话题相关时才会从仓库里翻出来摊在桌上。
>
> **运行工件是会议纪要**——task_state 是"会议结论"（定了什么），trace 是"完整录音"（谁说了什么、什么顺序），report 是"会议摘要"（关键决策 + 指标）。

---

### 三、数据流转：一轮 Agent 循环中，三者如何互动

下面跟踪 Agent 执行**一轮循环**的完整数据流，你会看到数据如何在三者之间流转：

```
【第 N 轮循环开始】

Step 1: 组装 Prompt（记忆 → Prompt）
─────────────────────────────────────────
ContextManager.build(user_message)
  │
  ├─ 读取 agent.prefix（System Prompt + 工具签名 + Workspace + Checkpoint）
  │   → 进入 Prompt 的 "prefix" 段
  │
  ├─ 调用 agent.memory_text()
  │   └─ render_memory_text(memory.state)
  │       读取 ① task_summary + recent_files
  │       读取 ② file_summaries（逐条校验 sha256 freshness → 过期的跳过）
  │       读取 ③ episodic_notes 数量
  │       读取 ④ durable_topics 名称列表
  │   → 进入 Prompt 的 "memory" 段（仪表盘视图）
  │
  ├─ 调用 agent.memory.retrieval_candidates(user_message)
  │   └─ 用当前用户输入做关键词，同时搜索 ③ episodic_notes + ④ durable_store
  │       排序：tag精确命中 > 关键词重叠 > 时间新旧
  │       取前 3 条
  │   → 进入 Prompt 的 "relevant_memory" 段（按需召回）
  │
  ├─ 读取 agent.session["history"]
  │   └─ 旧消息智能压缩（read_file去重→摘要化、旧tool→前3行、对话→截60字符）
  │       从最新到最旧逐条装入，装不下就丢
  │   → 进入 Prompt 的 "history" 段
  │
  └─ user_message
      → 进入 Prompt 的 "current_request" 段（永不裁剪）

  如果总长度 > 12000 → 按优先级压缩各段配额
    先压 relevant_memory → history → memory → prefix

  → 产生 prompt_metadata（记录了每段原始长度、裁剪后长度、是否触发预算压缩）


Step 2: 模型调用与记录（Prompt → 运行工件）
─────────────────────────────────────────
agent.model_client.complete(prompt)
  → 发送 prompt 给模型

agent.emit_trace("model_requested", {...})
  → 写入 trace.jsonl: {"event": "model_requested", "prompt_cache_key": "...", ...}
  （此时 prompt_metadata 还没有进入 trace，后面会在 report 中汇总）


Step 3: 解析模型输出
─────────────────────────────────────────
agent.parse(raw) → ("tool", {name, args}) 或 ("final", text)

agent.emit_trace("model_parsed", {kind: "tool", ...})
  → 写入 trace.jsonl


Step 4: 工具执行 → 同时更新记忆和运行工件
─────────────────────────────────────────
if kind == "tool":
    tool_result = agent.execute_tool(name, args)  # 六层校验 → 执行

    # ── 路径 A：写入 History ──
    agent.record({role: "tool", name, args, content, created_at})
      → 追加到 session["history"]

    # ── 路径 B：更新 Memory ──
    agent.update_memory_after_tool(name, args, content)
      → 如果是 read_file: agent.memory.remember_file(path)
                         agent.memory.set_file_summary(path, summary)
      → 如果是 write_file/patch_file: 同上 + 使旧摘要失效
      → 所有工具: 可能追加 episodic_notes（如果有重要发现）

    # ── 路径 C：写入运行工件 ──
    agent.emit_trace("tool_executed", {name, args, result_summary, ...})
      → 写入 trace.jsonl

    agent.run_store.write_task_state(task_state)
      → 原子写入 task_state.json（更新 tool_steps、attempts）

    agent.create_checkpoint(task_state, user_message, trigger="tool_executed")
      → 保存 checkpoint 到 session["checkpoints"]
      → agent.emit_trace("checkpoint_created", ...) → 写入 trace.jsonl


Step 5: 完成或继续循环
─────────────────────────────────────────
if kind == "final":
    task_state.finish_success(final)
    agent.run_store.write_task_state(task_state)  → task_state.json（最终版）
    agent.run_store.write_report(task_state, report) → report.json
    agent.emit_trace("run_finished", ...) → trace.jsonl
    return final

else:
    continue  # 回到 Step 1，下一轮 Prompt 将包含更新后的 Memory 和 History
```

---

### 四、三个关键设计洞察

#### 洞察 1：Memory 和 History 是两条独立路径，这是"压缩不丢关键信息"的基础

这是整个设计中最精妙的地方。History 存的是"完整事件流"——每一轮用户说了什么、模型输出了什么、工具执行结果是什么。Memory 存的是"结构化认知"——当前任务是什么、读过哪些文件、文件里有什么关键信息、过程中发现了什么。

**两条路径独立更新，互不依赖：**

```
工具执行结果
  ├─→ History: 完整原文塞进去（可能 2000 字符）
  └─→ Memory:  只提取结构化摘要（可能 80 字符）
```

当 ContextManager 压缩 prompt 时，History 里的旧消息可能被截断或丢弃，但 Memory 里的结构化摘要**不受影响**。这就是为什么"重复读文件从 60 次降到 0 次"——模型从 memory 段的 file_summaries 里就能看到文件内容摘要，不需要重新 read_file。

一句话总结：**History 被裁了，Memory 还在。**

#### 洞察 2：三个运行工件中，Memory 内容到底有没有？——精确回答

这是最容易混淆的问题。直接给结论：**三个工件里有 Memory 的"检索结果"和"统计数据"（影子），但都没有 Memory 的"完整状态"（真身）。** 完整状态只存一处——`session.json`。

下面逐文件拆解，标注源码出处：

**① task_state.json —— 完全没有 Memory 内容**

`task_state.to_dict()`（`task_state.py:97-110`）只有 10 个字段：

| 字段 | 含义 | 跟 Memory 有关？ |
|---|---|---|
| `run_id` | 运行 ID | ❌ |
| `task_id` | 任务 ID | ❌ |
| `user_request` | 用户原始请求 | ❌ 这是用户说的话，不是 memory 的 task_summary |
| `status` | completed / stopped / failed | ❌ |
| `tool_steps` | 用了多少步工具 | ❌ |
| `attempts` | 模型被调了多少轮 | ❌ |
| `last_tool` | 最后一个工具名 | ❌ |
| `stop_reason` | 为什么停了 | ❌ |
| `final_answer` | 最终回答文本 | ❌ |
| `checkpoint_id` | 关联的 checkpoint | ❌ |
| `resume_status` | 是否从旧 session 恢复 | ❌ |

**结论：task_state.json 是纯"结论文件"——它只回答"这次 run 最后怎么样了"，不包含任何记忆状态。**

---

**② trace.jsonl —— 有 Memory 的"影子"，但不是完整状态**

trace 是事件流，Memory 相关的内容散落在两类事件中：

**事件 A：`prompt_built`**（每轮循环触发一次，`agent_loop.py:49`）

这个事件携带完整的 `prompt_metadata`，其中跟 Memory 相关的是：

```python
# context_manager.py:_metadata() 返回的 prompt_metadata

# ── 有 Memory 内容的部分 ──
"relevant_memory": {
    "selected_notes": ["config.py 中 SECRET_KEY 需要脱敏", ...],  # ← 检索出的笔记正文！
    "selected_sources": ["", "project-conventions"],              # ← 来源（episodic 还是 durable）
    "selected_kinds": ["episodic", "durable"],                    # ← 类型
    "selected_count": 2,
    "selected_durable_count": 1,                                  # ← 几条来自持久记忆
    "rendered_notes": ["config.py 中 SECRET_KEY 需...", ...],    # ← 实际渲染的（可能被截断）
    "rendered_count": 2,
    "raw_chars": 120, "rendered_chars": 98,
},
# ── 只有 Memory 统计数字的部分 ──
"memory_chars": 340,              # ← memory 段的字符数（不是内容！）
"stale_summary_invalidations": 1, # ← 几个文件摘要因 freshness 变化而失效
"stale_paths": ["src/config.py"], # ← 哪些文件摘要失效了

# ── memory 段的字符统计（不是内容）──
"sections": {
    "memory": {"raw_chars": 340, "budget_chars": 1600, "rendered_chars": 340},
    ...
}
```

关键区分：
- ✅ **有**的：relevant_memory 段检索出的笔记**正文**（`selected_notes`）、笔记来源和类型
- ✅ **有**的：memory 段的**字符数**（`memory_chars`）、文件摘要失效事件
- ❌ **没有**的：memory 段的**完整文本**（task_summary 原文、recent_files 完整列表、file_summaries 完整内容、episodic_notes 完整列表）
- ❌ **没有**的：Memory 四个组件的完整状态（`state["working"]`、`state["file_summaries"]`、`state["episodic_notes"]`）

**事件 B：`tool_executed`**（每次工具执行后触发，`agent_loop.py:155`）

工具执行事件会记录工具名和参数摘要，这**间接**反映了 Memory 的更新——比如 `read_file("config.py")` 执行后，Memory 会更新 `recent_files` 和 `file_summaries`。但 trace 里记录的是"工具被调用了"这个事实，不是"Memory 被更新了"这个结果。

**结论：trace.jsonl 记录了"这轮检索出了哪些相关笔记"（relevant_memory 正文）和"memory 段有多少字符"，但没有记录完整的 Memory 状态。Memory 四个组件的完整数据不在 trace 里。**

---

**③ report.json —— 有 Memory 的"检索结果"和"持久化变更"，但仍不是完整状态**

`build_report()`（`runtime.py:550-569`）：

```python
"task_state": task_state.to_dict(),        # ← 同 task_state.json，无 Memory
"prompt_metadata": self.last_prompt_metadata,  # ← 最后一轮的完整 prompt_metadata
                                                #   包含 relevant_memory 检索结果
                                                #   包含 memory_chars / stale_paths
"durable_promotions": [...],    # ← 哪些笔记被提升为持久记忆（有笔记正文！）
"durable_rejections": [...],    # ← 哪些被拒绝
"durable_superseded": [...],    # ← 哪些被替换
"redacted_env": [...],          # ← 敏感环境变量，跟 Memory 无关
```

相比 trace.jsonl 多了什么？
- ✅ `durable_promotions`——这次 run 中提升为持久记忆的笔记正文（Memory 组件④ 的"变更日志"）
- ✅ `durable_rejections` / `durable_superseded`

但同样：
- ❌ **没有** Memory 组件①②③ 的完整状态
- ❌ **没有** `task_summary` 原文、（完整的）`recent_files` 列表、`file_summaries` 完整内容、（完整的）`episodic_notes` 列表

**结论：report.json 比 trace 多了"持久记忆变更"，但仍然不是完整 Memory 状态。**

---

**④ Memory 完整状态到底在哪？——只在 `session.json`**

```python
# session.json 结构
{
    "id": "20260710-143022-a1b2c3",
    "workspace_root": "/home/user/project",
    "history": [...],           # 完整对话事件流
    "memory": {                 # ← 这就是 Memory 四个组件的完整状态！
        "working": {
            "task_summary": "修复 utils.add 的减法 bug",
            "recent_files": ["src/utils.py", "config.py", "tests/test_utils.py"]
        },
        "file_summaries": {
            "config.py": {"summary": "DEBUG=True | SECRET_KEY=***", "freshness": "sha256..."},
            "src/utils.py": {"summary": "def add(a,b): return a-b", "freshness": "sha256..."}
        },
        "episodic_notes": [
            {"text": "utils.py 第2行 return a-b 应为 return a+b", "tags": ["bug"], ...}
        ],
        "durable_topics": ["project-conventions", "dependency-facts"]
    },
    "checkpoints": {...}
}
```

**设计意图：**

| 文件 | 存什么 | 生命周期 | 为什么 |
|---|---|---|---|
| `session.json` | Memory **完整状态** + History 完整事件流 + Checkpoints | 跨 run，持续更新 | Agent 的"大脑"——下一轮 Prompt 从这里读取记忆 |
| `task_state.json` | 单次 run 的**结论** | 单次 run，写完不动 | 系统判断"这次成功了吗" |
| `trace.jsonl` | 单次 run 的**过程**（含 relevant_memory 检索结果） | 单次 run，追加写入 | 调试者回放"每一步发生了什么" |
| `report.json` | 单次 run 的**摘要**（含 prompt_metadata + durable 变更） | 单次 run，写完不动 | 人快速了解"这次 run 整体怎么样" |

**一句话总结：run artifacts 记录的是"这次 run 中 Memory 被怎么用了"（检索结果 + 统计数据 + 持久化变更），不是"Memory 里有什么"（完整状态）。完整状态是跨 run 的，属于 session 而非单次 run。**

---

#### 洞察 3：Prompt 本身不落盘，但它的"影子"足够完整重建

Prompt 的完整文本不会保存到任何工件中。但你事后完全可以重建每一轮 prompt——因为散落在各处的"影子"拼起来就是全貌：

| 你需要重建什么 | 数据在哪 |
|---|---|
| prefix 段（规则 + 工具签名 + workspace） | `prompt_prefix.py` 的构建逻辑是确定性的 + workspace 状态可重新采集 |
| memory 段（仪表盘文本） | `session.json` → `memory` 字段 → 调用 `render_memory_text()` 即可还原 |
| relevant_memory 段（笔记正文） | `trace.jsonl` → `prompt_built` 事件 → `prompt_metadata.relevant_memory.selected_notes` |
| history 段（压缩后的对话历史） | `session.json` → `history` 字段 → 重新跑一遍 ContextManager 的压缩逻辑 |
| request 段（当前用户请求） | `trace.jsonl` → `prompt_built` 事件 → `prompt_metadata.current_request.text` |
| 各段的裁剪情况 | `trace.jsonl` → `prompt_built` → `prompt_metadata.sections` + `budget_reductions` |

这就像一个**会计系统**：你不需要保留每一张原始发票（prompt 原文），但账簿里的所有信息（history + memory + metadata）足够让你任何时候重新算出"那天的账是怎么做的"。

---

### 五、用一张图总结三者关系

```
                        ┌─────────────────────────┐
                        │    Memory（记忆仓库）      │
                        │  ① 短期工作集              │
                        │  ② 文件摘要 + freshness    │
                        │  ③ 情节笔记 (≤12条)        │
                        │  ④ 持久记忆 (磁盘)          │
                        │                          │
                        │  存储位置: session.json    │
                        │          + .page/memory/  │
                        └──────┬──────────┬────────┘
                               │          │
              选择性渲染        │          │  关键词检索
              (render_memory)  │          │  (retrieval_candidates)
                               ▼          ▼
                        ┌─────────────────────────┐
                        │   Prompt（模型橱窗）       │
                        │  memory 段 ← 仪表盘       │
                        │  relevant_memory 段 ← 召回│
                        │  prefix 段 ← 规则+快照    │
                        │  history 段 ← 压缩历史    │
                        │  request 段 ← 当前任务    │
                        │                          │
                        │  存储位置: 不落盘          │
                        │  (每次组装，用完即弃)       │
                        └──────┬──────────────────┘
                               │
                               │ 发送给模型
                               ▼
                        ┌─────────────────────────┐
                        │   模型决策 + 工具执行      │
                        │   parse → execute_tool   │
                        └──┬──────────┬───────────┘
                           │          │
              更新 Memory  │          │  记录事件
              (路径 A)     │          │  (路径 B)
                           ▼          ▼
                  ┌────────────┐  ┌─────────────────────────┐
                  │ session.json│  │  运行工件（审计账本）      │
                  │ history     │  │                          │
                  │ memory      │  │  task_state.json ← 结论  │
                  │ checkpoints │  │  trace.jsonl    ← 过程  │
                  └────────────┘  │  report.json    ← 摘要  │
                                  │                          │
                                  │  存储位置: .page/runs/    │
                                  └──────────────────────────┘
```

**数据流向一句话总结：**

> Memory（仓库）→ 选择性渲染 → Prompt（橱窗）→ 模型决策 → 工具执行 → 同时更新 Memory（形成闭环）和写入运行工件（审计留痕）。Prompt 本身不持久化，但它的 metadata 散落在 trace 和 report 中，加上 session.json 里的 history 和 memory，任何时候都能完整重建。

---

### 六、面试现场怎么讲这一段

如果面试官问"这三者是什么关系"，你可以这样回答（约 2 分钟）：

> "这三者的关系可以用一句话概括：**记忆是仓库、Prompt 是橱窗、运行工件是账本。**
>
> 具体来说——记忆系统有四个组件，存在 session.json 里，跨轮持久化：短期工作集记住'我在做什么、碰过哪些文件'，文件摘要缓存文件内容（带 sha256 校验防止过时），情节笔记记录'过程中发现了什么'，持久记忆写磁盘跨 session 保留。
>
> 但这四个组件的数据不是全部塞给模型的—— ContextManager 在每一轮组装 Prompt 时做了选择性渲染。memory 段像一个仪表盘，展示任务名、最近文件、笔记数量，但不展开笔记正文。relevant_memory 段按关键词从记忆库检索相关的笔记正文，最多 3 条。这解决了'仓库太大、橱窗太小'的矛盾。
>
> Prompt 发给模型、模型做决策、工具执行——这个过程中的每一步都写入运行工件。task_state.json 存结论（状态、步数、最终答案），trace.jsonl 存完整事件流（每一步的时间戳和上下文），report.json 存给人看的摘要（聚合了 task_state + prompt 元数据 + 持久记忆变更）。
>
> 最精妙的设计是 **Memory 和 History 是两条独立的存储路径**。History 存完整事件原文，会在上下文压缩时被裁剪；Memory 存结构化摘要，不受裁剪影响。这就是为什么 follow-up 阶段重复读文件从 60 次降到 0 次——模型从 memory 段的文件摘要里就能看到文件内容，不需要重新 read_file。History 被裁了，Memory 还在。
>
> 三者形成闭环：Memory → Prompt → 模型决策 → 工具执行 → 更新 Memory 且写入工件 → 下一轮 Prompt 包含更新后的 Memory。"

---

### 七、追问防御

**"Prompt 本身为什么不存？"**

> 两个原因。第一，太长了——每轮 prompt 可能有几千字符，存下来磁盘开销大，而且大部分内容（prefix、memory 仪表盘）每轮高度重复。第二，不需要——所有重建 prompt 需要的信息都已经存在了：prefix 的构建规则是确定性的，memory state 在 session.json 里，history 在 session.json 里，prompt_metadata 在 trace 和 report 里。任何时候都能通过回放完整重建。

**"Memory 和 History 独立更新，会不会不一致？"**

> 这是设计权衡——独立性是核心特性（防止 history 裁剪导致失忆），不一致的风险靠 freshness 校验来缓解。具体来说，文件摘要存储时记录了文件的 sha256，渲染时重新计算对比，不匹配就跳过不展示。这样即使外部程序改了文件，模型也不会基于过时的摘要做决策，它会发现"这个文件的摘要不见了"然后重新 read_file。

**"为什么不用一个统一的存储（比如向量数据库）替代 Memory + History 双轨？"**

> 对于 ~3000 行的教学级框架来说，向量数据库太重了。而且双轨设计本身就是一种务实的分层：History 是 append-only 事件流（简单可靠），Memory 是随机读写结构化数据（精确控制）。两者的读写模式完全不同，合在一起反而会让接口变得复杂。你可以把 Memory 理解为 History 的"索引层"——它从完整事件流中提取结构化信息，让模型不用每次都从头读历史。

---

## 全景对照表：每一个部分什么时候生成、包含什么、存在哪、为什么

> 面试官可能会追问："你能把每一块都讲清楚吗——什么时候生成、包含什么内容、是临时的还是持久的、存在哪里、作用是什么、为什么这么设计？"
>
> 这张表覆盖了上下文系统、记忆系统、运行工件和底层存储文件共计 **13 个组成部分**，逐个拆解。

### 一、总览对照表

| # | 部分 | 什么时候生成 | 包含什么内容 | 临时/持久 | 存在哪里 | 作用 | 为什么这么设计 |
|---|---|---|---|---|---|---|---|
| | **上下文系统（Prompt 的五段）** | | | | | | |
| 1 | **prefix 段** | `Page.__init__()` 时首次构建；之后每轮开始时 `refresh_prefix()` 检查工作区是否变化，变化则重建 | System Prompt（身份+行为规则）+ 7 个工具的签名 + 正确调用示例 + Workspace 快照（cwd / branch / git status / recent commits / 项目文档）+ Checkpoint 恢复文本（如有） | **临时缓存，条件重建**。不在磁盘落盘，只保存在 `self.prefix`（内存字符串）和 `self.prefix_state`（含 hash 和 fingerprint） | 仅内存中（`Page` 对象的 `prefix` 和 `prefix_state` 属性） | 让模型知道"我是谁、我能用什么工具、我在哪个仓库"。是 prompt 中最稳定的部分 | prefix 的内容多数不变（身份、规则、工具签名），只有 workspace 快照可能变化。按 workspace fingerprint 缓存，避免每轮重建浪费算力；workspace 变化时才刷新。另外 `prefix_state.hash` 还作为 prompt cache key 发给 LLM——稳定前缀 = 缓存命中率高 |
| 2 | **memory 段**（prompt 中的仪表盘） | 每轮 `ContextManager.build()` 调用 `agent.memory_text()` → `render_memory_text()` | task_summary（当前任务）+ recent_files（最近 8 个文件）+ file_summaries（前 6 个，freshness 校验通过才展示）+ episodic_notes 数量 + durable_topics 名称列表 | **每轮重建，内容来自持久状态**。文本本身不落盘，但底层数据来自 `session.json` | 文本不落盘；底层数据在 `session.json` → `memory` 字段 | 给模型一个"仪表盘"视图：我在做什么、碰过哪些文件、文件里有什么、有多少笔记 | 笔记正文不展开（只显示数量），因为展开会浪费 token。正文按需走 relevant_memory 段召回。文件摘要带 sha256 校验——外部改过的文件摘要自动隐藏，防止模型基于过时信息做决策 |
| 3 | **relevant_memory 段**（按需召回） | 每轮 `ContextManager.build()` 调用 `agent.memory.retrieval_candidates(user_message)` | 最多 3 条笔记的**完整正文**，按关键词匹配从 episodic_notes + durable memory 检索。排序：tag 精确命中 > 关键词重叠 > 时间新旧 | **每轮重建，查询相关**。文本本身不落盘，但检索结果进入 trace 和 report | 文本不落盘；检索结果 → `prompt_metadata.relevant_memory.selected_notes` → trace.jsonl + report.json | 让模型在"需要的时候"看到相关的历史发现，不需要的时候不被无关笔记干扰 | 这是整个记忆系统最关键的取舍：笔记正文默认不展示，只展示数量；正文按需检索。如果不加区分地把所有笔记都塞进 prompt，12 条笔记轻松上千字符，且大部分跟当前问题无关。关键词检索（不用 embedding）是刻意的——零依赖，且 12 条笔记规模下足够用 |
| 4 | **history 段**（压缩后的对话历史） | 每轮 `ContextManager.build()` 调用 `_render_history_section()` | 压缩后的对话事件流：旧 read_file → 文件摘要一行 + 去重；旧 tool → 前 3 行输出；旧对话 → 截到 60 字符；最近 6 条尽量保留原文。从最新到最旧逐条装入，装不下就丢 | **每轮重建**。文本不落盘，底层数据来自 `session.json` → `history` | 文本不落盘；底层数据在 `session.json` → `history` 字段；压缩统计（去重数、摘要数）→ `prompt_metadata.history` → trace.jsonl + report.json | 让模型看到对话上下文，但不会因为历史太长撑爆 token 预算 | 纯滑动窗口会一刀切掉"旧但重要"的信息；纯保留全部会让 token 无限增长。三段式智能压缩（分类→去重→倒序装入）在保留关键信息和控制长度之间取得平衡。最近消息有保护——即使超预算也尽量截短保留 |
| 5 | **current_request 段** | 每轮 `ContextManager.build()` 直接使用 `user_message` 参数 | 当前用户请求原文 + `"Current user request:\n"` 前缀 | **每轮重建，永不裁剪** | 文本不落盘；原文 → `prompt_metadata.current_request.text` → trace.jsonl + report.json | 把当前任务呈现给模型 | 这是本轮最重要的输入，无论 prompt 怎么超预算，这一段**永远不会被压缩或截断**。在 `reduction_order` 中根本没有 `current_request`——它不是可牺牲的 |
| | **记忆系统（四个组件）** | | | | | | |
| 6 | **① 短期工作集**（task_summary + recent_files） | `task_summary`：每次 `ask()` 开始时设置（`memory.set_task_summary(user_message)`，`agent_loop.py:17`）。`recent_files`：每次 read/write/patch 工具执行后更新（`update_memory_after_tool()` → `memory.remember_file()`，`runtime.py:414`） | task_summary（≤300 字符）+ recent_files（最多 8 个，去重，FIFO 淘汰） | **持久**（跨 run） | `session.json` → `memory.working` | 让模型知道"当前在做什么、已经碰过哪些文件" | task_summary 和 recent_files 是最基本的"情境感知"信息。和 History 不同：History 存完整事件原文，working 只存最精华的摘要。容量限制（8 个文件）防止无限增长。去重保证不会出现 `["a.py","a.py","a.py"]` |
| 7 | **② 文件摘要**（file_summaries） | 每次 `read_file` 工具执行后（`update_memory_after_tool()` → `memory.set_file_summary()`，`runtime.py:416-417`）。write/patch 后旧的摘要会被标记失效（`runtime.py:420`） | `{path: {summary: "前3行|拼接", created_at: 时间戳, freshness: sha256}}`。渲染时只展示前 6 个且 freshness 校验通过的 | **持久**（跨 run），但会因 freshness 变化而自动失效 | `session.json` → `memory.file_summaries` | 缓存文件内容，让模型不需要反复 read_file 同一个文件 | 摘要不是语义理解，只是"前 3 行用 `\|` 拼接"——够让模型记起文件内容但不足以替代完整阅读。sha256 freshness 是核心设计：文件被外部修改后摘要自动隐藏，防止模型基于过时信息做决策。这正是"follow-up 阶段重复读文件从 60 次降到 0 次"的关键 |
| 8 | **③ 情节笔记**（episodic_notes） | read_file 后自动追加一条（摘要作为笔记，`runtime.py:418`）；工具执行出错/半成功/被拒时追加过程笔记（`record_process_note_for_tool()`，`runtime.py:425-437`）；也可手动 `memory.append_note()` | `[{text, tags, source, created_at, note_index, kind}]`。最多 12 条，FIFO 淘汰，text 去重 | **持久**（跨 run） | `session.json` → `memory.episodic_notes` | 记录"任务过程中发现了什么" | 和 task_summary 的区别：task 是"目标"（what am I doing），episodic 是"发现"（what did I find）。笔记正文默认不展示在 prompt 中（只显示数量），按需通过 relevant_memory 段的关键词检索召回。12 条限制 + FIFO 淘汰防止无限膨胀 |
| 9 | **④ 持久记忆**（durable memory） | 每次 `ask()` 结束时，如果用户请求中包含"记住/remember"关键词，`promote_durable_memory()` 从模型的 final 输出中提取并写入（`runtime.py:493-500`） | 4 个 topic 下的 markdown 笔记文件：project-conventions / key-decisions / dependency-facts / user-preferences | **跨 session 永久持久**（写磁盘） | `.page/memory/MEMORY.md`（索引）+ `topics/*.md`（笔记正文） | 长期保留的"项目知识"，跨 session 不丢失 | 和 episodic 的关键区别：episodic 随 session 过期（session 文件删了就没了），durable 写磁盘永久保留。触发条件是用户主动要求"记住"——不会自动判断。同一 topic 下相同 subject 的笔记会自动替换（去重），避免"记住要脱敏""别忘了脱敏""脱敏很重要"三条本质相同的笔记反复堆积 |
| | **运行工件（三个文件）** | | | | | | |
| 10 | **task_state.json** | `ask()` 开始时创建（`TaskState.create()`），之后每轮 `attempts++` / `tool_steps++` / 最终 finish 时原子写入（`run_store.write_task_state()`） | run_id, task_id, user_request, status（running→completed/stopped）, tool_steps, attempts, last_tool, stop_reason, final_answer, checkpoint_id, resume_status（共 11 个字段） | **持久**（单次 run 级别） | `.page/runs/<run_id>/task_state.json`（原子写入：先写临时文件再 replace） | 给**系统**看的结论——"这次 run 成功了吗、为什么结束" | evaluator 和 metrics 脚本需要一个精确、可解析的状态快照来判断任务是否通过。原子写入防止崩溃时留下半截 JSON。只存结论不存过程——过程在 trace 里 |
| 11 | **trace.jsonl** | 每次 `emit_trace()` 被调用时逐行追加（`run_store.append_trace()`）。触发时机：run_started → 每轮的 prompt_built → model_requested → model_parsed → tool_executed → checkpoint_created → run_finished | 每行一个 JSON 事件，包含 event 类型 + 时间戳 + 事件特定 payload。`prompt_built` 事件的 payload 包含**完整 prompt_metadata**（含 relevant_memory 检索出的笔记正文） | **持久**（单次 run 级别） | `.page/runs/<run_id>/trace.jsonl`（追加写入，天然防崩溃） | 给**调试者**看的完整事件时间线——"每一步发生了什么" | JSONL 追加写入比"最后一次性写整个数组"更可靠——进程中途崩溃，已写入的事件不会丢失。事件流可以按时间线回放、用 `jq` 过滤、用脚本分析。prompt_metadata 进入 trace 是刻意的——调试时最需要知道"这轮 prompt 是怎么拼的" |
| 12 | **report.json** | `ask()` 结束时，在 `run_finished` 事件之后原子写入（`run_store.write_report()`，`agent_loop.py:207`） | ① task_state.to_dict()（完整状态快照）② prompt_metadata（最后一轮的，含 relevant_memory 检索结果 + memory_chars + stale_paths）③ durable_promotions / rejections / superseded（持久记忆变更日志）④ redacted_env（检测到的敏感环境变量） | **持久**（单次 run 级别） | `.page/runs/<run_id>/report.json`（原子写入） | 给**人**看的摘要——"这次 run 整体怎么样" | 三种消费者需要不同信息粒度。report = 系统需要的全部指标（task_state）+ 调试者需要的上下文元数据（prompt_metadata）+ 人关心的记忆变更（durable 增删）。一个文件覆盖三种读者 |
| | **底层存储文件** | | | | | | |
| 13 | **session.json** | `Page.__init__()` 时创建初始 session 或加载已有 session；每次 `record()`（追加 history 事件）时保存（`runtime.py:274`）；每次 `ask()` 结束时保存（memory state 同步，`runtime.py:496`） | id + workspace_root + **history**（完整对话事件流，每条 {role, content/name/args, created_at}）+ **memory**（四个组件的完整状态）+ checkpoints（恢复快照）+ runtime_identity（cwd/model/tool_signature 等） | **跨 run 持久**（整个会话生命周期） | `.page/sessions/<session_id>.json` | Agent 的"大脑"——下一次 `ask()` 启动时，从这里恢复 history + memory + checkpoint，继续之前的对话 | 这是整个持久化体系的根基。它的设计回答了一个核心问题：**什么属于"Agent 的状态"，什么属于"单次运行的审计"？** session 存前者（跨 run），run artifacts 存后者（单次 run）。两者分开后，恢复现场和复盘证据不会混在一起 |

---

### 二、按时间线走一遍：一次 `ask()` 中所有部分的生成顺序

把上面的表串成时间线，更直观地看到各部分的生成时机和依赖关系：

```
┌─ ask() 开始 ──────────────────────────────────────────────────────────┐
│                                                                        │
│  T0: Page.__init__() 或已有 session                                    │
│  ├─ session.json 被加载（如果是新 session 则创建空结构）                  │
│  ├─ prefix 首次构建（build_prefix → self.prefix）                       │
│  └─ Memory 四个组件从 session["memory"] 反序列化                        │
│                                                                        │
│  T1: AgentLoop.run(user_message)                                      │
│  ├─ task_summary 写入（组件①）: memory.set_task_summary(user_message)   │
│  ├─ TaskState.create() → task_state 对象创建                           │
│  ├─ run_store.start_run() → 创建 .page/runs/<run_id>/ 目录             │
│  ├─ task_state.json 首次写入（status=RUNNING）                          │
│  └─ emit_trace("run_started") → trace.jsonl 第一行                     │
│                                                                        │
├─ 每轮循环 ─────────────────────────────────────────────────────────────┤
│                                                                        │
│  T2: refresh_prefix()                                                 │
│  ├─ 检测 workspace fingerprint 是否变化                                 │
│  └─ 如果变化 → 重建 prefix（重新采集 git status + 重新构建 System Prompt）│
│                                                                        │
│  T3: ContextManager.build(user_message)                               │
│  ├─ memory 段：调用 render_memory_text() 读取组件①②③④ 渲染仪表盘       │
│  ├─ relevant_memory 段：调用 retrieval_candidates(user_message) 检索③④ │
│  ├─ history 段：读取 session["history"]，智能压缩后渲染                  │
│  ├─ request 段：直接使用 user_message                                  │
│  ├─ 如果总长度超预算 → 按优先级压缩各段配额                               │
│  └─ 输出 (prompt, prompt_metadata)                                    │
│                                                                        │
│  T4: emit_trace("prompt_built")                                       │
│  └─ prompt_metadata（含 relevant_memory 笔记正文）→ trace.jsonl         │
│                                                                        │
│  T5: model_client.complete(prompt) → raw output                       │
│  T6: Page.parse(raw) → ("tool", payload) 或 ("final", text)           │
│  ├─ emit_trace("model_requested") → trace.jsonl                       │
│  └─ emit_trace("model_parsed") → trace.jsonl                          │
│                                                                        │
│  [如果 kind == "tool"]:                                                │
│  T7: ToolExecutor.execute(name, args) — 六层校验 → 执行                 │
│  ├─ emit_trace("tool_executed") → trace.jsonl                         │
│  │                                                                     │
│  ├─ agent.record() → 追加到 session["history"]                         │
│  │   └─ 触发 session_store.save() → session.json 写入                  │
│  │                                                                     │
│  ├─ update_memory_after_tool():                                        │
│  │   ├─ 如果是 read_file: 更新组件① recent_files                       │
│  │   │                   更新组件② file_summaries（带 sha256）          │
│  │   │                   追加组件③ episodic_notes（自动笔记）           │
│  │   └─ 如果是 write/patch: 更新组件① + 使组件②旧摘要失效              │
│  │                                                                     │
│  ├─ task_state 更新（tool_steps++）                                    │
│  ├─ run_store.write_task_state() → task_state.json 写入                │
│  ├─ create_checkpoint() → session["checkpoints"] 更新                  │
│  └─ emit_trace("checkpoint_created") → trace.jsonl                    │
│  └─ continue 下一轮                                                    │
│                                                                        │
│  [如果 kind == "final"]:                                               │
│  T8: 结束阶段                                                          │
│  ├─ task_state.finish_success(final) → status=COMPLETED                │
│  ├─ promote_durable_memory(): 如果用户要求"记住" → 写入组件④            │
│  │   └─ self.session["memory"] = self.memory.to_dict()                │
│  ├─ run_store.write_task_state() → task_state.json 最终版              │
│  ├─ run_store.write_report() → report.json（含 task_state +             │
│  │   prompt_metadata + durable 变更）                                   │
│  ├─ emit_trace("run_finished") → trace.jsonl 最后一行                  │
│  └─ return final                                                      │
└────────────────────────────────────────────────────────────────────────┘
```

关键时间点总结：

| 时间点 | 生成了什么 | 存储位置 |
|---|---|---|
| `Page.__init__()` | prefix、memory 对象、session 结构 | 内存 + session.json |
| `ask()` 开始 | task_summary、task_state（RUNNING）、trace 首行 | session.json + task_state.json + trace.jsonl |
| 每轮循环 | 五段 prompt、prompt_metadata | 不落盘（metadata 进 trace） |
| 每次工具执行后 | history 事件、memory 更新、task_state 更新、checkpoint | session.json + task_state.json + trace.jsonl |
| `ask()` 结束 | 最终 task_state、report、durable memory | task_state.json + report.json + trace.jsonl + .page/memory/ |

---

### 三、分"生命周期"重新分组

换个维度，按**数据存活时间**重新分组，可以看到三层持久化体系的设计意图：

```
第一层：每轮临时（用完即弃）
═══════════════════════════════════════
  prompt 五段文本（prefix 除外，它是缓存的）
  prompt_metadata（但会进入 trace 和 report）
  
  设计意图：这些是"给模型看的"，不是"需要保存的"。
  保存它们 = 浪费磁盘，因为可以从持久数据中重建。


第二层：跨轮持久（同一个 session 内有效）
═══════════════════════════════════════
  session.json:
    ├─ history（完整事件流）
    ├─ memory（①②③ 三个组件：working + file_summaries + episodic_notes）
    └─ checkpoints（恢复快照）
  
  设计意图：这是 Agent 的"工作记忆"——下一次 ask() 需要
  知道"之前聊了什么""读过哪些文件""发现了什么问题"。
  随 session 生命周期，session 删了就没了。


第三层：跨 session 永久（写磁盘，除非手动删除）
═══════════════════════════════════════
  .page/memory/:
    └─ ④ durable memory（MEMORY.md + topics/*.md）
  
  设计意图：有些知识应该活过单个 session——项目约定、
  关键决策、用户偏好。这些不应该因为"重启了 agent"就丢失。


审计层：单次 run 专属（不随 session 变化）
═══════════════════════════════════════
  .page/runs/<run_id>/:
    ├─ task_state.json（结论）
    ├─ trace.jsonl（过程）
    └─ report.json（摘要）
  
  设计意图：这是"发生了什么的记录"——不管 session 后来
  怎么演变，这次 run 的审计证据是 immutable 的。
  和 session.json 的关键区别：session 是"活的状态"（持续更新），
  run artifacts 是"死的记录"（写完就不动了）。
```

---

### 四、面试现场话术（2 分钟版）

> "我按三个维度来讲清楚每一块：**什么时候生成、存在哪、为什么这么设计。**
>
> **第一，每次模型调用的 prompt 由五段组成，全部是每轮临时组装的，文本本身不落盘。** prefix 有缓存优化——只在工作区变化时重建，平时复用，它的 hash 还作为 prompt cache key 发给 LLM。memory 段是记忆系统的'仪表盘'——每轮从 session.json 读取四个组件渲染，但笔记正文只显示数量不展开。relevant_memory 段按关键词检索展开笔记正文，最多 3 条。history 段是对话历史的压缩版——旧消息智能压缩后从新到旧装入。request 段永不裁剪。每轮 prompt 的元数据（各段长度、检索结果、压缩记录）全部进入 trace 和 report。
>
> **第二，记忆系统四个组件，全部持久化，但生命周期不同。** ①②③（短期工作集、文件摘要、情节笔记）存在 session.json 里，跨 run 保持，session 删了就没了。其中文件摘要带 sha256 freshness——外部改了文件就自动隐藏。④（持久记忆）写磁盘 `.page/memory/`，跨 session 永久保留，需要用户主动说'记住'才触发写入。
>
> **第三，三个运行工件是单次 run 的审计证据，写完就不动了。** task_state.json 是给系统看的结论（通过/失败），原子写入防崩溃。trace.jsonl 是给调试者看的过程（每一步的事件流），追加写入不怕中途挂。report.json 是给人看的摘要（task_state + prompt 元数据 + 持久记忆变更）。
>
> **最后，session.json 是整个持久化体系的根基。** 它同时包含 history（完整事件流）、memory（四个组件完整状态）、checkpoints（恢复快照）。session 存的是 Agent 的'活的状态'（跨 run 持续更新），run artifacts 存的是'死的记录'（单次 run 写完不动）——两者分开后，恢复现场和复盘证据不会混在一起。"

---

### 五、追问防御

**"session.json 和三个工件为什么不合并？"**

> 因为生命周期不同。session 是持续更新的——你每说一句话、每执行一个工具，history 和 memory 都在变。如果你把 task_state/trace/report 也塞进 session.json，那 session 文件会越来越大，而且每次恢复 session 时还要解析跟当前 run 无关的历史审计数据。分开之后，session 保持轻量（只存"现在的状态"），run artifacts 各管各的（只存"那次 run 的记录"），职责清晰。

**"为什么 prompt_metadata 要同时进 trace 和 report？两边不是重复了吗？"**

> 是重复，但是为了不同的使用场景。调试时你只会打开 trace.jsonl——你希望在一行里就看到"这轮 prompt 的 relevant_memory 搜出了什么、memory 段多长、有没有触发预算压缩"，而不是再去翻另一个文件。而 report.json 是给人看的摘要——你希望打开一个文件就看到所有关键指标，不需要去 trace 里翻几十行。冗余是刻意的——为了不同消费者的便利。

**"prefix 的缓存机制会不会导致模型看到过时的 workspace 信息？"**

> 不会。`refresh_prefix()` 在每轮开始时都会检查 workspace fingerprint（一个综合了 git 状态和文件结构的哈希），只要仓库有任何变化（文件增删、git 状态改变），fingerprint 就对不上，prefix 就会重建。`force` 参数还提供了手动强制刷新的能力。唯一的边界情况是外部程序在 Agent 两轮循环之间改了仓库——但这个也会被下一轮的 fingerprint 检测捕获。

---

## 概念辨析：什么是 Session？什么是 Run？

> 面试中很可能会被追问这两个基础概念。它们贯穿了整个项目的持久化设计，但很容易混淆。

### 一句话区分

**Session = 一次"对话"。Run = 一次"干活"。** 一个 Session 里可以包含多次 Run。

---

### 用实例理解

假设你在终端里这样使用 Page：

```bash
$ page "帮我看看这个项目的 README"       ← Run 1 开始
  Agent 读文件、搜索、分析...
  [返回分析结果]                         ← Run 1 结束

$ page "把 README 里过时的安装说明改掉"   ← Run 2 开始（同一个 Session！）
  Agent 读文件、patch、验证...
  [返回修改结果]                         ← Run 2 结束

$ page --resume latest "现在写个单元测试" ← Run 3 开始（恢复了之前的 Session）
  Agent 基于之前的上下文继续工作...
  [返回结果]                             ← Run 3 结束
```

Run 1、Run 2、Run 3 共享同一个 Session。Agent 在 Run 2 中"记得"Run 1 里读过 README 的内容（因为 Memory 里的 file_summaries 还在），不需要重新读。

---

### 源码中的定义

| | Session | Run |
|---|---|---|
| **源码位置** | `session_store.py` + `Page.session` 属性 | `run_store.py` + `TaskState` |
| **创建时机** | `Page.__init__()` 时创建新 session 或 `--resume` 加载已有 session | 每次 `agent.ask()` 调用时创建新 run |
| **标识符** | `session_id`，格式 `20260710-143022-a1b2c3` | `run_id`，格式 `run_20260710-143022-f3e5d7` |
| **数量关系** | 1 个 session | N 个 run（每调用一次 `ask()` 就多一个） |
| **存储位置** | `.page/sessions/<session_id>.json` | `.page/runs/<run_id>/` 目录（含 3 个文件） |
| **包含内容** | history（完整事件流）+ memory（四组件）+ checkpoints（恢复快照） | task_state.json + trace.jsonl + report.json |
| **是否持续更新** | ✅ 是。每次 `record()` 和 `ask()` 结束时都保存 | ❌ 否。写完就不动了（immutable audit） |
| **可以恢复吗** | ✅ 是设计目的。`--resume <id>` 或 `--resume latest` | ❌ 否。只能读取，不能"继续"一个 run |
| **CLI 操作** | `/session` 查看路径、`/sessions` 列出所有、`/reset` 清空 | 无直接 CLI 操作，通过 `.page/runs/` 目录访问 |

---

### 二者的数据归属关系

```
workspace/                          ← 一个 Git 仓库
└── .page/
    ├── sessions/                    ← 这个仓库的所有"对话记录"
    │   ├── 20260710-143022-a1b2.json  ← Session A：一次完整的 Code Review 对话
    │   └── 20260710-160000-c3d4.json  ← Session B：一次功能开发的对话
    │
    ├── runs/                        ← 这个仓库的所有"任务执行记录"
    │   ├── run_20260710-143025-x1/  ← Session A 中第 1 次 ask() 的记录
    │   │   ├── task_state.json
    │   │   ├── trace.jsonl
    │   │   └── report.json
    │   ├── run_20260710-143512-x2/  ← Session A 中第 2 次 ask() 的记录
    │   │   └── ...
    │   ├── run_20260710-160003-y1/  ← Session B 中第 1 次 ask() 的记录
    │   │   └── ...
    │   └── ...
    │
    └── memory/                      ← 持久记忆（跨 Session 共享）
        ├── MEMORY.md
        └── topics/
```

注意：**run 目录是平铺的，没有按 session 分文件夹。** run 和 session 的关联通过概念约定而非文件系统层级——同一个 session 的多次 ask() 产生的 run 共享同一个 `session["history"]` 和 `session["memory"]`，但 run 文件本身不记录它属于哪个 session。如果需要追溯"这个 run 是哪个 session 里的"，通过时间戳和 session 文件的关联来推断。

---

### 为什么分成 Session 和 Run 两层？

这个设计回答了三个问题：

**问题 1："怎么让 Agent 记住之前的对话？"**
→ Session。history + memory + checkpoint 跨 run 保持。

**问题 2："怎么知道某次任务到底发生了什么？"**
→ Run artifacts。每次 ask() 独立落盘，不影响 session 状态。

**问题 3："长期记忆怎么跨 session 保留？"**
→ Durable memory。写磁盘 `.page/memory/`，不依赖 session 生命周期。

三层生命周期形成清晰的职责边界：

```
durable memory  ── 跨 session ── "项目约定永远记住"
session         ── 跨 run     ── "这次对话的上下文"
run artifacts   ── 单次 run   ── "这一次任务的审计证据"
```

---

### 常见混淆点澄清

**"run_id 和 task_id 是什么关系？"**

一次 `ask()` 产生一个 run_id **和**一个 task_id。在 Page 的实现中，它们是一一对应的，但语义不同：
- `run_id` = 这次**执行**的标识（"第几次跑"）
- `task_id` = 这次**任务**的标识（"第几个问题"）

源码中 `task_id` 和 `run_id` 是分别生成的（`runtime.py:543-548`），但在当前版本中每个 run 只包含一个 task。保留两个 ID 是为未来可能的"一个 run 包含多个 task"留扩展空间。

**"session_id 和 run_id 为什么格式不一样？"**

- session_id: `20260710-143022-a1b2c3`（无前缀）
- run_id: `run_20260710-143022-f3e5d7`（有 `run_` 前缀）

因为 session_id 会出现在 CLI 输出中（`--resume` 参数），不加前缀更简洁。run_id 主要出现在文件系统路径中，加前缀一眼就能识别它是 run 目录。

**"一个 run 结束后，session 还在吗？"**

在。session 的保存时机是：
1. 每次 `record()` 追加 history 事件时（`runtime.py:274`）
2. `agent.ask()` 结束后 memory state 同步时（`runtime.py:496`）

run 结束了，history 和 memory 已经写入了 session.json。下次 `--resume` 就能接着用。
