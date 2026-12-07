# Page Roadmap v2 — Coding Agent Harness & Evaluation Lab

> 更新日期：2026-12-03
> 代码基线：[`926ea0e`](https://github.com/xxneverstop/page/commit/926ea0e)（`master`）  
> 参考实现：[Pi](https://github.com/earendil-works/pi) `v1.7.0`（[`fb0fe82`](https://github.com/earendil-works/pi/commit/fb0fe823539f6d04850f6e34748c01f01f212e1f)，2026-11-27 发布），取舍见[参考 Pi 的范围](#参考-pi-的范围)；其他对照项目的清单和引用版本见[参考项目规范](../references.md)  
> 本文件是开发和验收依据。原版路线图已归档。执行前核对实际 HEAD、工作区改动和测试结果，按阶段记录已完成的证据。

## 项目定位与首轮目标

Page 是一个本地 Python Coding Agent Harness。它面向真实代码任务，研究如何把正确的信息交给模型、让模型根据工具反馈迭代修复，以及如何用实验验证这些设计的收益和边界。

| 核心方向 | 研究问题 | 要留下的证据 |
| --- | --- | --- |
| **Context & Skill Engineering** | 有限上下文里怎样保留重要约束、过滤旧代码，并按需注入任务知识？ | 发送给模型的请求、上下文取舍记录、Context 和 Skill 对照 |
| **Reliable Agent Runtime** | 模型如何根据工具和测试结果继续修复？中断后怎样沿用已有结果？ | 多轮改码 Trace、原生工具调用配对、独立进程恢复和文件状态证据 |
| **Agent Evaluation & Optimization** | 哪种 Harness 策略对任务质量、成本和恢复安全有实际影响？ | 固定任务、独立 Verifier、配对数据、失败复盘与复测 |

```text
任务 → Agent Loop → Context / Skill → Provider
           ↑                             │
           │                             ↓
           └──── 工具结果 / 测试反馈 ← Tool Executor
                                          │
                              Journal / Checkpoint → 恢复原任务

Evaluator → 固定任务与环境 → Page → 独立 Verifier
                                  └→ Trace / diff / 指标
```

S0A 和 S0B 已完成，见 [S0A 离线基线](../../benchmarks/results/s0a-baseline-2026-11-24/README.md)和[S0A–S0B 实施计划](../plans/2026-11-24-01-roadmap-s0a-s0b.md)：环境可按锁重建，快速回归 168 通过、全量 196 通过（各 1 项 Windows 符号链接权限跳过），`page/` 已迁入 Core 分层。此后提交了 Trace v2 和重写的执行查看器。逐批验证记录保存在本地的 `docs/build-logs/`，不随仓库分发。

当前已有 Agent Loop、模型适配、工具权限、ContextManager、部分原生 Tool Calling、Action Journal、Checkpoint、文件恢复对照和只读查看器。读代码建立全貌时用 [S1 代码阅读指南](../plans/2026-11-25-01-s1-code-reading-guide.md)，不必通读 `page/core/`。

| 方向 | 已有 | 缺口 |
| --- | --- | --- |
| 工具执行 | 白名单、参数校验、审批、工作区前后快照、重复调用检查 | 原生路径一轮只消费一个工具调用，多个调用会让整轮进入 `retry` |
| 上下文 | 分段预算、按固定顺序压缩、按文件版本过滤过期读取结果 | 预算按字符而非 Token；压缩是截断而不是摘要；Provider 报上下文超长时直接停机 |
| 记忆 | 工作记忆、文件摘要、笔记、跨会话 Markdown；检索为 tag 命中和关键词重叠 | 没有摘要式沉淀，长任务里旧工具结果只能截成一行 |
| 恢复 | 每步 Checkpoint、运行时身份校验、动作日志的前后哈希对账 | 动作身份按“会话 + 工具名 + 参数”计算，同参数的新调用会被当成旧动作；没有重启次数上限 |

S1 要修的四个已知问题里，两个的根因已经在代码里定位：恢复拒绝被自动解除来自 `create_checkpoint` 写入当前运行时身份（[checkpoint.py](../../page/core/recovery/checkpoint.py) 的 `evaluate_resume_state`），重复读取返回旧内容来自缓存读取复用旧正文却记录当前文件版本（[tool_executor.py](../../page/core/tools/tool_executor.py) 的重复调用分支）。历史 FakeModel 和 DeepSeek 恢复结果保留原口径，首轮真实任务另做实验。

两个亮点方向都做，在文档里各自标为**亮点方向一：可靠执行与恢复**（S4）和**亮点方向二：上下文 / Skill 工程**（S2、S3）。S1 是两者的共同前提，必须先完成；之后 S2、S3 和 S4 按原定顺序穿插推进，不因为偏好某一个而推迟另一个。简历上两条线各占一条，各自要有可复跑的证据。[当前 ContextManager](../../page/core/context/manager.py) · [既有实验归档](../../benchmarks/results/recovery-demo-archive/DATA_PROVENANCE.md)

| 阶段 | 首轮交付 | 状态 |
| --- | --- | --- |
| S0A 环境与基线 | 可重建环境、离线回归、2–3 题受控探索 | 已完成（在线探索延期到正式实验前） |
| S0B 结构迁移 | 保留已选目录分层和公开入口，分批迁移并验证旧行为 | 已完成 |
| S1 Agent Loop 与工具 | 有界的读代码、改代码、测失败、再修复闭环 | 进行中 |
| S2 Context Engineering | 可核验的模型输入、预算、压缩和文件版本失效 | 未开始 |
| S3 最小 Skill | 显式按需加载和可比较的注入记录 | 未开始 |
| S4 可靠执行与恢复 | 一套本地持久化规则、原调用恢复与进程中断验收 | 未开始，与 S2/S3 穿插 |
| S5 评测与优化 | 6–10 题、代表性配对、失败归因和复测 | 未开始 |
| S6 交付 | M2 证据、演示与简历材料 | 未开始 |
| Viewer 观测 | 贯穿 S1–S6 的持续观测与调试，S7 按需扩展和展示优化 | 已有 Trace v2 与执行查看器 |

S0A 和 S0B 已完成。当前推进 S1；迁移后优先完成 S1，随后实施 S2/S3。评测基础从 S1 开始准备，S4 的单动作恢复可与 S2/S3 穿插，完整恢复在上下文和协议规则明确后验收。正式样本在报告所引用的机制和评测条件通过后运行。

### 问题的价值分级

用 `my-value-context` 判断问题要查多深。修法已经由项目约定明确时，按约定修复并验证。

比如进程崩溃后不确定工具是否已经执行，先查动作日志和已保存的执行结果。查清发生了什么后，如果还要决定恢复时怎么对账、何时能重试，再参考 Pi 的做法，比较方案各自的条件和代价。

### Viewer 贯穿验收

| 阶段 | Page Agent Execution Inspector 的观察重点 |
| --- | --- |
| S1 | Agent Loop 轮次、模型判定、工具调用与结果配对、失败反馈和下一轮请求 |
| S2 | Context 分段预算、压缩与 Freshness、实际 Provider 输入和相邻快照 Diff |
| S3 | Skill 的加载、选择、注入、来源、Hash 和预算字段 |
| S4 | Action Journal、Checkpoint、恢复决策、重试或跳过原因及重放证据 |
| S5 | 独立验收、实验指标、策略对比、成本和失败归因 |
| S6 | 真实运行复盘、演示链路和可分享的脱敏证据 |
| S7 | 按需补充数据源、筛选能力、性能和展示细节 |

Viewer 读取真实运行工件并保持只读。缺少实现或采集字段时显示 `unknown`，不把合成事件当作运行能力证据。每个阶段的验收记录应能从 Task、Run、Iteration 和关联事件回到原始 Trace。

对照 [Codex 的 Rollout Trace](https://github.com/openai/codex/blob/rust-v0.173.0/codex-rs/rollout-trace/README.md) `rust-v0.173.0`：它把设计选择写成「先记录，后解释」——运行时只按顺序写原始事件，解释成图形结构的事交给离线的 reducer。Page 的 `trace.jsonl` 和 Viewer 是同一个分工，沿用。它的「只允许录制它的那个二进制回放」这条不借鉴：Page 的 Trace 格式有公开字段说明，由 [Page Trace Format](../../TRACE_FORMAT.md) 约束兼容性。

## S0A — 环境、基线与真实任务探索

| 资源 | 首轮安排 |
| --- | --- |
| Page / 模型 | Windows 本机运行 Python CLI，任务串行。离线用 FakeModel，在线先固定一个云模型和工具协议。Ollama 为可选本地服务。Page 无须常驻服务或云服务器。 |
| 配置与状态 | 已有本机 `.env` 继续使用，初次按 [`.env.example`](../../.env.example) 配置。配置检查只输出是否就绪。沿用工作区的 `.page/sessions/` 与 `.page/runs/`。 |
| 工件 | 独立评测工作区和开发工件放 `artifacts/` 或可写临时盘，脱敏的正式证据归入 `benchmarks/results/`。 |
| Python 与工具 | 从先前验证过的 Python 3.13 版本线选定具体版本，写入 `.python-version`，记录 uv 版本，复用 `pyproject.toml` 的 dev 依赖组。 |
| 临时目录 | 用仓库外可写的短路径，分别核验 pytest 的 `--basetemp` 和标准库 `TemporaryDirectory`。需要时只给验证进程设置 `TMPDIR`、`TEMP`、`TMP`，pytest 清理用专门的子目录。 |

首次在项目根执行 `uv lock`，取消 `uv.lock` 的忽略规则并跟踪锁文件。新环境用下列命令安装和验收。先记录 Ruff 现状，再定 CI 检查范围。[uv 锁与同步说明](https://docs.astral.sh/uv/concepts/projects/sync/)

```powershell
uv sync --locked --group dev
uv run --locked python -m page --help
uv run --locked python -m pytest -q -m "not slow"
uv run --locked python -m pytest -q
uv run --locked python -m ruff check page scripts tests
uv run --locked python scripts/interview_demo.py --all
```

- **基线。** 保存实际版本、工作区差异和未跟踪文件清单。记录快速和完整离线回归的失败及跳过原因。区分已知问题、环境问题和新增回归，建立短版功能证据表。Windows 临时目录问题的处理办法见[本机开发运行指南](../develop/本机开发运行指南-Windows.md)。
- **探索。** 用 2–3 个自有小任务取得首轮诊断。固定快照、独立验收、逐题启动、限制工具，Shell 保持人工审批。事前记录模型、请求数、时间与费用限额，自动预算落地前用 Provider 额度和人工停止控制。记录输入、diff、Trace、验收与失败原因，探索单列。无在线配置时可先做离线迁移，正式实验前补齐。
- **条件项。** 本机基线就绪后可并行接入 CI，按锁执行离线测试与 CLI 检查，保留失败报告。CI 使用离线配置，模型密钥留在单独启动的在线实验中。Docker 用于 S5 要求隔离的任务，须验证实际引擎、任务 Shell 和 Verifier。确需分发时再构建 wheel/sdist，记录版本、校验及干净环境安装和回滚结果。

**通过标准**是新环境能按锁重建，离线检查和演示有可复跑记录，读者能找到基线、已知问题及探索结果。CI、容器和发布各自记录实际状态。

## S0B — 项目结构与兼容迁移

保留内层 `page` 包、`page` 命令和 `python -m page`。沿用原先选定的 Core、Providers、Tools、Durability、Recovery、Observability 分层，Context 归入子包，Skill 随 S3 落地。

分批迁移验证完成后，旧模块转发已移除。调用方可从 `page` 导入公开接口，内部实现位于 `page.core`。独立教学实现和学习草稿已归档。

2026-12-06 完成一轮代码规整。当前源码从 [Page 源码导览](../architecture.md) 开始读，结构迁移与兼容性证据见 [代码规整与回归记录](../plans/2026-12-06-01-code-organization.md)。以下 S0B 目录记录该阶段的迁移目标。

```text
page/                          # 仓库根
├── page/                      # Python 包
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py
│   ├── config.py
│   ├── core/
│   │   ├── runtime.py
│   │   ├── agent_loop.py
│   │   ├── task_state.py
│   │   ├── workspace.py
│   │   ├── providers/
│   │   ├── context/
│   │   │   ├── manager.py     # 迁移现有 ContextManager
│   │   │   └── memory.py      # 迁移现有 Memory
│   │   ├── skills/            # S3 再建立
│   │   │   └── loader.py
│   │   ├── tools/             # 注册、执行与安全
│   │   ├── durability/        # Action Journal、SessionStore
│   │   ├── recovery/          # Checkpoint、恢复协调
│   │   └── observability/     # RunStore、Trace
│   └── evaluation/            # 沿用现有 evaluator、实验与报告
├── skills/                    # 已验证的本地 Skill 实例
├── contracts/                 # 有独立消费者时定义共享格式
├── viewer/                    # 持续观测与调试，贯穿 S1–S6
├── benchmarks/
│   ├── tasks/
│   ├── fixtures/
│   └── results/               # 历史原件留在原地
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── fault_injection/
│   ├── regression/
│   └── fixtures/              # 原合同测试使用的 fixture
├── scripts/
└── docs/
```

- 第一批迁现有运行入口、Provider 和 Context，随后迁工具、持久化、恢复与观测。Runtime 负责装配，核心包及运行组件直接依赖所需模块。工具和恢复共享工作区与持久化能力，复用已有 `ToolContext`。查看器只读工件。
- 文件对应关系、公开导入和测试 mock 路径记录在 S0B Plan。Context 的预算、压缩和 Freshness 在功能阶段根据实际体量再决定是否拆文件。
- 测试按目标目录分批归位，同步文件深度、fixture、`conftest` 和 `slow` 标记，留用例映射。任务 JSON 先留在原路径，S5 明确 `repo_root` 和 fixture 路径基准后才迁，保留旧入口。S0B 单独收尾并记录回归结果，以便定位后续功能改动。
- **验收。** 安装、两个 CLI 入口、公开导入、内外部目录的脚本、历史会话和已知故障回归保持可用。用 `pytest --collect-only` 对照迁移前后的用例。同一离线任务的工具结果、安全决策和 Verifier 与基线等价，历史实验文件 Hash 一致。

## S1 — Agent Loop、工具编排与正常链路（P0）

> 参考 Pi：[Agent Core 的工具执行](https://github.com/earendil-works/pi/blob/v1.7.0/packages/agent/README.md#with-tool-calls)和 [`prepareRequest` / `finishTurn`](https://github.com/earendil-works/pi/blob/v1.7.0/packages/agent/README.md#request-preparation-and-turn-finalization)。  
> 对照 [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent/blob/v2.4.6/src/minisweagent/agents/default.py) `v2.4.6`：循环能多简单，停机条件怎么设。

**问题。** 模型能否依据本轮的工具和测试结果推进任务，并在无进展或预算耗尽时停下？

- 优先复现并修正连续合法写入被判漂移、成功 Shell 后误停、重复读取返回旧内容及恢复拒绝被自动解除。任一故障若跨阶段实现，先交付解除正常改码阻塞的最小修复和回归。
- 用现有 Loop 跑通「读代码 → 修改 → 运行开发测试 → 根据失败继续修复」。工具反馈提供退出状态、错误原因和有界的相关输出。开发测试供模型迭代，最终完成情况由评测侧的独立 Verifier 判定。
- 在一个已支持的原生协议上把同轮多个工具调用按顺序执行，保留调用与结果对应关系。先验确定性协议与只读顺序，涉及副作用的多调用恢复在 S4 验通后再纳入正式实验。执行前校验整轮调用结构，逐次核对权限、参数与预算。中途失败按协议返回结果或明确停止，不能继续发送缺失结果的续接请求。
- **整轮先校验，再执行。** 借鉴 Pi：一轮里的每个调用先过结构检查（工具名、`call_id`、参数类型），任何一个不合格就整轮不执行并返回 `retry`。这样不会出现“第 1 个调用已改了文件，第 2 个调用才发现畸形”的半执行状态。
- **结果按模型给出的顺序回填。** Page 只做顺序执行，所以这条自然成立；写进规则是为了将来若引入并行执行，也不会破坏原生协议的配对。Pi 在并行模式下同样按助手消息里的原始顺序保存工具结果。
- 复用已有步数控制和重复调用检查，区分有实质进展的同参读取与无效循环。任务、模型、工具和验收超时及累计预算与 S5 共用规则。
- **停机条件各自计数。** 对照 mini-swe-agent：它分别限制步数、费用、总时长和连续格式错误次数，任何一项触发都停下，并在结果里写明是哪一项。Page 已有工具步数和模型轮数两条，沿用；费用和时长在 S5 补齐，不在这一阶段新增。
- **审批放在循环里还是外壳上。** mini-swe-agent 的核心 `DefaultAgent` 不做工具校验和审批，审批只在交互模式的 `InteractiveAgent` 里，按命令正则白名单决定是否询问。Page 把白名单、参数校验和审批放在工具执行器里，批量评测和交互走同一条路径。这一点保留。
- **工具反馈要带上有用的那一段。** Pi 的 `bash` 超限时保留输出的尾部，并把完整输出另存为文件。Page 的 [`clip`](../../page/core/workspace.py) 目前保留开头、丢掉末尾，测试报错通常在末尾。验收真实任务时如果模型因为看不到报错而修不对，按[待确认的对照点](../references.md#待确认的对照点)处理。
- **验收。** 固定样本能从测试失败进入第二次修复并通过独立验收，原生结果按顺序准确配对。越界工具、预算耗尽和未知副作用按预期停止，已有单调用保持兼容。

## S2 — Context Engineering（P0，重点，亮点方向二）

> 参考 Pi：[Compaction Reference](https://github.com/earendil-works/pi/blob/v1.7.0/packages/coding-agent/docs/compaction.md)，重点读「How It Works」「Cut Point Rules」「Summary Format」三节；实现见 [`compaction.ts`](https://github.com/earendil-works/pi/blob/v1.7.0/packages/coding-agent/src/core/compaction/compaction.ts)。  
> 对照 [OpenHands SDK](https://github.com/OpenHands/software-agent-sdk/blob/v1.66.0/openhands-sdk/openhands/sdk/context/condenser/README.md) `v1.66.0`：压缩能从哪里切，切不了怎么办。  
> 对照 [Aider](https://github.com/Aider-AI/aider/blob/v0.86.0/aider/website/docs/repomap.md) `v0.86.0`：进上下文之前怎么选内容。

**问题。** 在有限预算下，怎样让模型看到当前有效的代码、约束和进度，并能证明这些信息进入实际请求？

1. **上下文投影。** 复用现有 ContextManager 和 Memory，用保存的任务、历史与工具记录构建模型实际输入。保护系统规则、当前需求、关键约束、未完成工作和必要的工具调用配对。压缩只作用于发送内容，恢复所需原始记录保有独立的持久化边界。
2. **预算与压缩。** 在选定模型上先做一套可解释的输入预算，包含工具定义、实际消息和 S3 的 Skill，预留输出空间。大段日志优先保留退出状态、关键错误和可定位的截断引用。较旧历史用一份可追踪的进展摘要压缩，保留近期原生调用与结果。记录保护、截断及压缩决定。若使用估算 Token，和 Provider 返回的实际用量分别记录。
3. **摘要式压缩替代截断。** 现有实现超预算时按固定顺序截断各分段，旧工具结果被截成一行，模型拿不到“为什么这样做”。改为由模型生成结构化摘要，固定包含：目标、约束与偏好、进度（已完成 / 进行中 / 受阻）、关键决策及理由、下一步、关键上下文。摘要由模型生成就有失败的可能：摘要请求失败时保留未压缩的历史并记录失败，不写入空摘要。
4. **摘要追加，不替换。** 压缩结果是追加一条摘要记录，并记下“从哪条消息起保留原文”；原始历史原地保留，恢复和审计照常读取。触发时机借鉴 Pi：`上下文用量 > 窗口 − 预留`，检查点在工具结果追加之后、下一次模型请求之前，以及新用户请求之前。
5. **保留边界滚入下一次摘要。** 再次压缩时，摘要范围从上一次的保留边界算起，而不是从上一条摘要记录算起。否则两次压缩之间被保留的那批消息永远不会进入摘要，只会越积越多。
6. **文件版本感知。** 读取内容和来源版本取自同一快照。只有能够核验原来源且文件版本一致时复用。为摘要记录可定位的文件/版本来源，修改、删除或版本不明时失效，重新获取依据。第一版只处理明确的文件依赖。
7. **Provider 续接。** 本地 Prompt 过滤、压缩或注入 Skill 后，核对实际 Provider 请求及它引用的先前状态。原生续接可能走工具结果或历史消息路径。状态可信时保留配对，需刷新时从可验证的本地记录重建合规请求，无法安全重建时给出明确停止原因。
8. **溢出恢复（可选，S5 的 E1 需要时做）。** 现有实现遇到 Provider 报上下文超长没有专门处理。借鉴 Pi：Provider 报超长时压缩一次再重试一次，仍失败才停机。截断点不能落在工具结果上，工具结果必须和它的调用在一起。
9. **切点由不变量决定，不按位置硬切。** 对照 OpenHands SDK：它把「哪里不能切」写成几条可计算的属性，每条属性给出允许切的位置，全部属性的交集才是真正的切点。S1 做完同轮多调用后，第 8 条要补上第二条：**同一轮模型给出的多个工具调用，要删就一起删**，不能只删其中一个。第一版只实现这两条，不引入它的属性框架。
10. **分清软触发和硬触发。** 对照 OpenHands SDK：超过预算是软触发，这一步找不到合规切点就保留原样，等下一步再试；Provider 报上下文超长是硬触发，必须切。现有实现在受保护段超预算时抛 `ProtectedContextOverflow` 停机，属于硬触发，保留。有一处有意不照抄：它的硬触发切不了时，会把系统提示词以外的全部事件交给模型压成一份摘要，失败就把每条事件截短两成再试。Page 在这里选择停机并写明原因，因为第 3 条已经规定摘要失败时不写入不可靠的摘要，硬塞一份可能丢掉关键约束的摘要不如明确停下。

**验收。** 选一个原生协议捕获实际请求。在有噪声或长日志的任务里，核对预算、必要约束和近期调用仍有效。模拟停机期间文件被修改，核对续接请求使用新读取结果，或明确停止。S4 联合验证真实进程重启。保留同一快照下现有策略与优化策略的对照入口，S5 比较效果。[当前续接实现](../../page/core/providers/clients.py)

## S3 — 最小 Skill Engineering（P0，重点，亮点方向二）

> 参考 Pi：[Skills](https://github.com/earendil-works/pi/blob/v1.7.0/packages/coding-agent/docs/skills.md)，实现见 [`skills.ts`](https://github.com/earendil-works/pi/blob/v1.7.0/packages/coding-agent/src/core/skills.ts)。它实现 [Agent Skills 规范](https://agentskills.io/specification)，`SKILL.md` 的 frontmatter 字段可直接沿用。  
> 对照 [OpenHands SDK](https://github.com/OpenHands/software-agent-sdk/blob/v1.66.0/openhands-sdk/openhands/sdk/context/README.md) `v1.66.0`：Skill 靠什么触发。

**问题。** 在固定任务和预算下，任务相关的指导能否减少无效探索或提升验收通过表现？

- 先做一份可验证的本地 `SKILL.md`，例如 Bugfix 工作流程。第二份按任务覆盖需要增加。以名称、描述和路径定位资源，显式选中后才读取正文，未选中的内容不进入请求。自动选择留给后续有证据的需求。
- 固定来源、版本与内容 Hash，记录实际注入与裁剪情况。Skill 单列预算并计入 S2 总输入预算。路径和大小有界，工具权限和审批由 Harness 决定。首版只加载受控文本和需要的本地参考内容。
- **渐进披露是这一阶段的核心证据。** Pi 的做法是启动时只把每个 Skill 的名称、描述和路径放进系统提示词，正文等模型按需读取。Page 首版用显式选择，但验收标准相同：未被选中的 Skill 正文不进入任何一次实际请求。区别于“把说明书整段塞进 system prompt”的就是这一条。
- **三种触发方式的对照。** OpenHands SDK 同时支持三种：`trigger` 为空的 Skill 把全文放进系统提示词、始终生效；带 `KeywordTrigger` 的按用户消息里的关键词命中后注入；AgentSkills 格式的只列出名称和描述，等模型按需调用。第三种和 Pi 的做法是同一个思路，Page 首版的显式选择验收标准与它相同。前两种不做：始终生效等于把正文常驻进每次请求，关键词触发选错了没有记录可查。
- **验收。** 同一配置可重复开启或关闭 Skill，实际请求与记录一致，来源和预算可追溯。**未选中的 Skill 正文不出现在任何一次捕获的 Provider 请求体里。** 准备适用及不适用的任务给 S5 做配对，保留可能变差的结果。

## S4 — 可靠执行与任务恢复（P0，精简，亮点方向一）

> 参考 Pi：[Durable README](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/README.md)，重点读「Persist and Resume」「Failures and Recovery」「Tools」「Hooks」。注意该包在 Pi 内仍标注为实验性，API 会变，Page 只借鉴规则，不跟随它的接口。  
> 对照 [Codex](https://github.com/openai/codex/blob/rust-v0.173.0/codex-rs/protocol/src/protocol.rs) `rust-v0.173.0`：审批和沙箱分别负责什么。

**问题。** 工具已经改了文件，进程却在提交结果或推进对话时退出，Agent 怎样继续原任务？

- **每次调用一个新身份。** 现有 `action_id` 由“会话 + 工具名 + 参数”计算，同一会话里同参数的两次写入会被当成同一个动作，第二次要么被跳过要么被判为漂移。改为给逻辑调用稳定身份：模型每给出一次工具调用就产生一个调用身份，仅对同一身份的恢复重放复用 `action_id`。同参的新调用仍是新动作，重启沿用原任务和原调用，实际重试才增加尝试次数。
- 执行前保存原工具调用、最终参数和恢复证据，执行后保存结果。恢复继续累计预算和重试次数，达到上限时停止。
- **重启上限，防止崩溃循环。** 现有设计里，如果某个故障点让进程每次都在同一处退出，`--resume` 就会无限重启。借鉴 Pi：给每个任务记一个重启计数，进程在动作或模型请求期间中断时加一，任务提交了新状态就从零重新计；达到上限时停止并给出明确的停止原因，不再恢复。Pi 的默认值是 5。模型请求期间进程死掉，这次请求算一次失败尝试，不当作“没发生过”。
- **已提交的结果才是完成证据。** 动作意图先落盘，再执行；结果确认写入后才向模型和用户报告成功。进程死在执行中间时，只有明确声明可以重放的才重跑。
- 使用三种重放规则，并和工具一一对应：

  | 规则 | 适用工具 | 恢复时的判定 |
  | --- | --- | --- |
  | 安全重试 | 只读工具（`list_files`、`read_file`、`search`） | 可以直接重跑，没有副作用 |
  | 先对账 | `write_file`、`patch_file` | 后置条件已成立则跳过；仍在前置状态才可重试；其余停下复核 |
  | 禁止自动重放 | `run_shell` | 副作用不可观测，一律停下复核；已确认成功的 Shell 允许继续 |

  `delegate` 是只读委派（子 Agent 以只读、免审批运行，只返回结论文本），没有文件副作用，但它会真实消耗模型请求。恢复时可以重跑，消耗计入重启计数，重跑前先核对剩余预算。

  按历史与当前策略中适用的最保守要求检查工具权限、审批和文件前后状态。合法后续写入不要求保留旧动作的文件 Hash——现有实现对账用的是“动作完成那一刻”的哈希，之后同一文件被合法改过，旧动作就会匹配失败并被判人工复核，这一点要一并修正。
- 已提交的 Result 是动作完成证据，历史、Memory 或 Checkpoint 写失败时只补缺失记录。开始记录落盘失败就停在副作用之前，结果未确认写入时不报告成功。身份或记录不兼容时明确拒绝，普通循环、自动 Checkpoint 和重启均不能自行解除拒绝。
- 从持久化证据补齐模型历史及原工具结果。恢复后的下一次 Provider 请求须将结果交给原调用，保留 S2/S3 的文件版本、约束和 Skill 规则。续接不可用时从可核验记录重建，无法确认时停止。
- **Shell 的结果语义保持现有设计。** Pi 的 `bash` 只把输出的尾部给模型，非零退出码算错误结果但输出照样返回。Page 的 `run_shell` 已经区分“非零且有文件改动”（`partial_success`）和“非零无改动”（`error`），比 Pi 更细，恢复判定要用上这个区分，不改。
- 首版限定单机、单 Agent、单工作区和进程退出。优先验证现有会话 JSON 的提交边界，S4 开始时定下一种权威存储。具体字段、状态转换和选型写入开发 Plan。如果文件方案难以满足本地提交规则，再考虑 SQLite。Pi 的 JSONL 后端自己也说明“全历史放在内存，长时间运行的 Agent 请用 SQLite”，单机单会话的 Page 暂时不需要。外部副作用仍按工具对账。
- **审批挡不住什么，要写进恢复判定。** 对照 Codex：它把沙箱策略（不限制、只读、工作区可写、外部沙箱）和审批策略（按需询问、从不、细粒度等）定义成两个互相独立的枚举，沙箱由操作系统层强制执行。Page 没有沙箱，审批只决定“要不要问用户”，不限制命令能碰到什么。因此 `run_shell` 一律不自动重放这条规则不改：没有沙箱时，重放一条 Shell 的后果无法约束。

**验收。** 确定性故障矩阵覆盖执行前保存失败、写后未提交、结果已提交但观察或 Checkpoint 落后、未知 Shell、外部编辑和损坏状态，另加“同一故障点连续触发直到达到重启上限”。用独立进程覆盖关键窗口，并测试恢复中再次退出。核对文件、调用次数、剩余预算和实际 Provider 请求，证明结果只补一次、修改不会误做第二次、崩溃循环会终止。保留故障前后 Trace、Journal 和独立验收。

## S5 — Agent Evaluation & Optimization（P0，重点）

> 参考 Pi：[evals](https://github.com/earendil-works/pi/blob/v1.7.0/packages/evals/README.md)，配对实验的口径见下方「首轮实验」。  
> 对照 [SWE-agent](https://github.com/SWE-agent/SWE-agent/blob/v1.1.0/sweagent/agent/history_processors.py) `v1.1.0` 和 [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent/blob/v2.4.6/docs/usage/output_files.md) `v2.4.6`：批量评测留什么工件，裁剪怎样兼顾缓存。

**问题。** 上下文、Skill 和恢复策略，分别怎样影响完成质量、成本与安全？

### 任务、预算和证据

- 冻结 6–10 个小型真实任务，覆盖 Bugfix、跨文件、测试修复及受约束重构。从固定快照复制工作区，记录来源与许可、依赖、允许工具、预算和评分条件。适用时检查缺陷版失败、参考修复通过。重构还要验证目标约束。旧 FakeModel 集继续验证 Harness 合同。
- 在现有 Evaluator 上移除 fixture 名称硬编码，明确 `repo_root`，支持多文件判定，再迁任务定义。参考修复放在 Agent 无权读取的位置，最终评分测试和配置由评测侧保护。受控自有任务限定工具和命令并保留 Shell 审批。陌生代码、不可信测试或开放 Shell 使用经验证的隔离，任务 Shell 与 Verifier 都接入。核验只读挂载、网络和凭据边界、镜像版本、时限及进程、磁盘、日志上限。隔离边界怎么划，参考 Pi 的 [Run Pi safely](https://github.com/earendil-works/pi/blob/v1.7.0/packages/coding-agent/docs/security.md) 和[隔离运行](https://github.com/earendil-works/pi/blob/v1.7.0/packages/coding-agent/docs/containerization.md)：它的结论是审批和查看记录都不构成安全边界，只有操作系统或虚拟化边界才算。
- 批次开始前固定模型、协议、采样配置、快照、策略和 Skill 版本、故障点、费用与停止规则。每个任务、模型请求、Shell 和 Verifier 都须有时限。每次实际请求及内部重试都计数并查额度，记录失败调用、累计 Token 与估算费用，未知用量单列。超限停止并记录清理结果。
- 用 `manifest.json` 固定条件，启动即登记 `runs.jsonl`，完成、失败、取消、超时和拒绝逐次保存。每次保留 Trace、结果、diff 与验收记录。中断后可凭原工件汇总，未结算运行单列，重跑使用新标识。可分享的正式归档只保留脱敏证据。
- 默认 Trace 记录能关联 Task/Run、Iteration、逻辑模型请求、工具调用、动作和恢复结果的必要字段，兼容现有 `event` 与 `created_at`。当前公共字段和关联规则见 [Page Trace Format](../../TRACE_FORMAT.md)，查看器通过 `page-inspection-v2` 统一复盘。详细 Prompt、请求正文与工具输出仅显式开启，限制体积并脱敏。状态恢复依据持久化记录。

### 首轮实验

| 实验 | 做法 | 观察什么 |
| --- | --- | --- |
| **E0 基础改码** | 固定配置跑全部 6–10 题，从无故障状态启动 | 独立验收通过、失败条件与成本 |
| **E1 上下文** | 选有上下文压力的任务，对比同一运行时的基础策略与一套优化策略 | 实际输入 Token、关键约束保留、重复探索和通过情况 |
| **E2 Skill** | 选适用及不适用的代表任务，对同一份 Skill 做显式开/关配对 | 是否改进通过情况、工具效率，额外消耗或退化 |
| **E3 恢复** | 选固定「任务 + 故障位置」组合，对比 Blind/Guarded，保留无故障参照 | 故障后完成率、错误重放、意外覆盖与人工介入 |
| **E4 外部基线（可选）** | 在兼容任务上与外部 Agent 对比 | 整体表现及差异边界 |

E1–E3 可复用同一批任务中事先选定的代表子集。先做小批配对，再按费用决定重复次数，样本数在实验 Plan 中确定。固定模型、快照、权限和预算，每组只变化被测策略。E3 写清 Blind 关闭哪些恢复检查，权限与隔离保持一致，故障未命中的运行单列。有必要区分专业指导与增加指令量时，E2 可另加等长通用指导。E4 披露运行方式差异，归因依据同一运行时的配对。

配对实验的口径可以对照 Pi 的 [evals](https://github.com/earendil-works/pi/blob/v1.7.0/packages/evals/README.md)，它做的正是“无文档 / 有文档”两个隔离容器的对照：

- 一次配对只有两边各恰好产出一个分数时才计入结论；缺失、重复、跳过或出错的一边让这一对不计入，并且整组有被阻塞的配对时不公布总提升。
- 遥测数据缺失就记为不可用，不当作 0。
- 报告要标出无提升、负提升、对照组或实验组已饱和、以及观察到的结果不稳定。
- **一次重复不能说明稳定性**，重复次数必须显式给出。

这几条和本节验收里“小样本披露原始分子、分母和限制”是同一个意思，E1–E3 的报告沿用。

另外两处对照 mini-swe-agent 和 SWE-agent，都不改变本节的验收口径：

- **工件把配置和结果放在一起。** mini-swe-agent 的 `.traj.json` 在 `info` 里同时保存累计模型调用量、累计费用、Agent / 模型 / 环境各自的类型名和完整配置、退出状态，后面才是完整消息。Page 的 `report.json` 已有 `provider`、`model`、`tool_protocol`、停止原因、工具步数和模型轮数，但用量只有最后一轮的，也没有 `max_steps` 和功能开关。E0 起补上累计用量和实际生效的配置，让一个样本能自解释。
- **裁剪节奏要照顾缓存。** SWE-agent 裁掉旧的工具输出时，不是每步都重新裁一遍，而是每隔 `polling` 步才调整一次保留数量，注释里写明的原因是「每改一次历史，缓存就要全部重建」。S2 的压缩触发点同样是这个取舍，E1 对比两种策略时要把缓存命中一并记下来。

### 验收

- [ ] E0 每题均尝试，E1–E3 各有配对结果。计划、已启动、未启动、异常、拒绝和故障命中数量可对账。正确拒绝单独计安全结果，未完成仍计入任务完成率分母。
- [ ] 质量用独立验收和任务约束衡量，效率看实际或单列估算的输入/输出 Token、请求数、无效工具操作、耗时和费用，可靠性看故障后完成与危险重放。小样本披露原始分子、分母和限制。
- [ ] 按证据区分模型判断、工具、上下文丢失或过期、Skill 不适用、预算、环境和恢复故障，证据不足写 `unknown`。选有代表性的案例做一次「失败证据 → 最小修正 → 回归 → 同条件复测」，保留无收益和负收益。
- [ ] 在正式运行前用离线试验确认验收保护、预算和中断结算生效。能从一个样本找到任务、有效模型输入记录、动作、diff、独立验收与代价。

## S6 — 里程碑与面试交付（P0）

| 里程碑 | 完成条件 |
| --- | --- |
| **M1 可展示版** | 结构兼容通过，正常改码稳定。完成一道经独立验收的真实模型任务，加一条用独立进程可复现的核心动作恢复演示，能指出副作用为何只执行一次。恢复若用 FakeModel，按确定性测试记录。 |
| **M2 完整版** | 环境可重建，实际使用的隔离能力通过。上下文、Skill 和恢复关键验收通过，6–10 题的 E0 及代表性 E1–E3 数据可复跑。至少留一条真实模型参与的独立进程恢复案例，并记录失败复盘与复测。 |

M1 可在 S4 的最小恢复链验收后先交付，和正式样本分开登记。M2 达标即可收尾，实验无明显提升时如实记录。扩题至 12–20 题和 E4 按证据需要决定。

- 60 秒讲明 Page 研究的问题和实际验证结果。5 分钟展示一次模型根据测试反馈改代码，再展示一条「恢复后模型看到什么」或「过期内容如何处理」的证据链。
- README 保留使用入口和能力边界，架构说明和开发记录沿用 `docs/`，面试材料沿用 `docs/review-pack/`。每个实际功能与数字链接到源码、测试及可复跑工件。详细字段、状态机、预算与实验矩阵放当期开发 Plan。
- 简历按三条线写已验证的工作：Context 与 Skill 如何改变模型输入，工具反馈与持久化如何支撑继续执行，实验如何衡量收益、成本和限制。

## S7 — 按需展示优化与后续扩展

S1–S6 已使用 Page Agent Execution Inspector 作为持续观测和调试入口。S7 只在真实使用中出现需求时增加运行目录、评测工件、更多筛选、长 Trace 性能和展示细节。终端方式继续由 [scripts/watch_trace.py](../../scripts/watch_trace.py) 提供快速跟随。

自动选择 Skill、更多 Provider 的串行多调用、并行工具和更复杂的压缩策略，等评测有明确需求再安排。首轮限定单 Agent 和本地执行，既有权限检查与外部隔离各自验收。Pi 的以下能力明确不进入交付范围，理由见[不借鉴的部分](#不借鉴的部分)：会话树与分支摘要、扩展与主题系统、流式输出和运行中插入消息、Code Mode、MCP、TUI 和 RPC。通用任务调度、分布式恢复、MCP 平台、插件系统、向量数据库和第二套运行时同样不在范围内。文件对账的保证限定在已测场景，不外推到任意 Shell、外部 API 或断电。

## 参考 Pi 的范围

Pi 是一个 TypeScript 实现的极简 Agent Harness（MIT 许可），分为 `ai`（多模型适配）、`agent`（带工具调用的运行时）、`coding-agent`（CLI）、`durable`（持久化运行时）等包。它和 Page 的思路一致：把模型调用、工具执行、上下文和会话存储拆成可理解的最小部件。Page 只借鉴它的**规则和取舍**，用 Python 按自己的结构实现，不复制代码，也不跟随它的接口。

### 固定版本

所有引用固定在 `v1.7.0`（`fb0fe823539f6d04850f6e34748c01f01f212e1f`，2026-11-27 发布）。这是撰写时的最新正式版；`main` 在它之后已有近千个提交，`durable` 包在 Pi 内仍标注为实验性，所以不跟随开发分支。升级参考版本时，核对本文各处 `v1.7.0` 链接仍然可达，并复查「差距对照」是否仍然成立。

### 差距对照

截至代码基线，Page 和 Pi 在五个维度上的实际差异：

| 维度 | Pi 的做法 | Page 的做法 | 对应阶段 |
| --- | --- | --- | --- |
| 同轮多调用 | 默认并行执行，结果按模型给出的顺序回填；单个工具可声明必须串行 | 多于一个调用整轮进入 `retry` | S1 |
| 动作身份 | 每次调用有稳定身份；提交带请求 ID 去重；有重启上限防崩溃循环 | 会话 + 工具名 + 参数的哈希 | S4 |
| 上下文压缩 | 按 Token 阈值触发，模型生成结构化摘要，原始记录全部保留 | 按字符截断分段，旧工具结果截成一行 | S2 |
| Skill | 启动时只放名称和描述，正文按需读取 | 未实现 | S3 |
| 工具钩子 | 执行前可拦截，执行后可改写结果 | 无，审批逻辑写在工具执行器里 | 暂不做 |

### 借鉴什么

按投入产出排序，前四条是重点：

1. **同轮多调用的顺序与配对规则**（S1）。整轮先校验再执行，结果按模型给出的顺序回填。这一条同时是原生协议评测的前提。
2. **每次调用一个新身份，加重启上限**（S4）。这是简历上最值钱的一条，Page 现有的哈希对账机制比 Pi 更细，只差正确的动作身份和崩溃循环的出口。
3. **摘要式压缩**（S2）。摘要追加而非替换，保留边界滚入下一次摘要。Page 已有 Checkpoint 和文件版本失效机制，接入成本不高。
4. **Skill 的渐进披露**（S3）。首版用显式选择即可，验收标准和 Pi 相同。
5. **评测的配对口径**（S5）。一对必须两边都有分数才计入，缺失不当 0，一次重复不算稳定。

### 不借鉴的部分

- **会话树和分支摘要**：Pi 的特色，但 Page 是单会话线性恢复，做它要改存储层，对两个亮点方向都没有帮助。
- **扩展系统、主题、包分发、`wraps`**：平台化能力，Page 是学习型项目，不做插件机制。
- **流式输出、steering（运行中插入消息）、follow-up 队列**：需要把同步循环改成事件流，收益主要在交互体验。
- **SQLite / JSONL 存储后端抽象**：Page 的会话 JSON 加原子替换对单机够用。
- **Code Mode、MCP、子 Agent 归属与任务图、TUI、RPC、遥测**：和当前目标无关。
- **内置权限系统的缺失**：Pi 明确不提供文件、进程、网络权限限制，靠容器隔离。Page 的审批和路径校验要保留，但不能像 Pi 那样宣称它构成安全边界。

### Pi 的协作习惯

Pi 根目录的 [AGENTS.md](https://github.com/earendil-works/pi/blob/v1.7.0/AGENTS.md) 是它自己的开发规则，其中几条已纳入本项目的 [AGENTS.md](../../AGENTS.md) 和 [CLAUDE.md](../../CLAUDE.md)：改之前先看同类实现、先回答再动手、收到反馈先表态、不做没人要求的向后兼容、不比较序列化后的值。

### 阅读线索

各阶段开头有指向具体小节的链接。按包的总入口：

- [`ai`](https://github.com/earendil-works/pi/tree/v1.7.0/packages/ai)：多模型适配，对应 Page 的 `core/providers/`。
- [`agent`](https://github.com/earendil-works/pi/blob/v1.7.0/packages/agent/README.md)：Agent 运行时与事件流，对应 `core/agent_loop.py`。
- [`coding-agent` 文档](https://github.com/earendil-works/pi/tree/v1.7.0/packages/coding-agent/docs)：先读 [How Pi Works](https://github.com/earendil-works/pi/blob/v1.7.0/packages/coding-agent/docs/how-pi-works.md)（50 行建立全貌），再按需读 [Compaction](https://github.com/earendil-works/pi/blob/v1.7.0/packages/coding-agent/docs/compaction.md)、[Skills](https://github.com/earendil-works/pi/blob/v1.7.0/packages/coding-agent/docs/skills.md)、[Sessions](https://github.com/earendil-works/pi/blob/v1.7.0/packages/coding-agent/docs/sessions.md)。
- [`durable`](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/README.md)：持久化运行时，对应 `core/durability/` 和 `core/recovery/`。篇幅很长，只读「Persist and Resume」「Failures and Recovery」「Tools」「Hooks」四节。
- [`evals`](https://github.com/earendil-works/pi/blob/v1.7.0/packages/evals/README.md)：配对评测的做法，对应 `page/evaluation/`。

各阶段优先以 Page 的现有代码、实际请求、测试和实验工件确定行为；Pi 的文档用于在动手前弄清规则，不作为 Page 行为的证据。

### 其他参考项目的范围

Pi 之外的项目只在具体问题上做对照，清单、引用版本和 Page 与它们的已知差异统一记在[参考项目规范](../references.md)，这里不重复。各阶段开头标了对应的对照项目。以下能力来自这些项目，同样明确不进入交付范围：

- **操作系统级沙箱**（Codex）：依赖 bubblewrap、seccomp 等平台能力，Page 是单机 Windows 学习项目，靠容器做 S5 的评测隔离即可。
- **仓库地图的 tree-sitter 加 PageRank 实现**（Aider）：引入多份第三方依赖，和零运行时依赖冲突。只借「给模型一张带签名的仓库地图、按预算裁剪」这个想法，是否需要由 S2 的实验决定。
- **多 Agent、插件系统、Agent Server 和 REST / WebSocket 接口**（OpenHands SDK、Codex）：和单 Agent、本地执行的首轮范围无关。
- **多套模型后端封装和 YAML 工具配置系统**（SWE-agent）：Page 的 Provider 自己维护，工具显式注册，不做可插拔的工具包。
