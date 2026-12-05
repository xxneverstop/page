# Page — 可恢复 Coding Agent 与可靠性评测系统

> **版本**：V2.0 · 2026-11-19 · 简历/面试导向的可执行改造方案  
> **基于**：用户提供的《Page_Agent_Harness_简历项目完善方案(1).md》与此前对仓库的源码审阅。  
> **仓库**：[xxneverstop/page](https://github.com/xxneverstop/page)；原文审计基线 `2ba3511065dbd44ec0d8f59e9d864f435db207a4`。开始实施前应重新固定实际 HEAD，并核对相应函数。  
> **提醒**：本文件是**计划和目标简历**，没有执行或证明新增功能；所有基准结论须以真实运行工件为依据。

## 0. 核心决策：做什么、不做什么

**定位**：一个真的能执行代码任务的 Coding Agent，重点研究「工具已经产生副作用，但任务被打断」时如何安全恢复，以及如何客观证明恢复策略是否有效。

**不把项目改成通用 Agent 评测 SaaS**。不做聊天网页、RAG、复杂多 Agent、MCP 市场、Skill 商城、分布式调度、K8s。Skill/Context 消融保留为可选加分项，不是交付前置条件。

**对简历的作用**：Miaosha 展示 Java 高并发/交易可靠性；Page 展示 Agent 特有的非确定性决策、工具副作用、恢复、评测。两者的“可靠性”不能写成一模一样的故事。

```text
真实 Coding 任务（固定代码快照、任务说明）
                  |
                  v
  Page Agent Loop — 模型决定步骤和 Tool Call
                  |
                  v
  Tool Executor —— Action Journal（动作意图/副作用证据）
                  |                 |
                  v                 v
         文件修改 / Shell      Checkpoint / Resume
                  |                 |
                  +--------+--------+
                           v
               受控工作区 / 自动化 Verifier
                           |
                           v
       任务结果 + Trace + 错误类型 + 成本/耗时
                           |
                           v
             Blind vs Guarded 对照报告
```

### 完成定义（达到即可停止扩展）

1. Page 能在**真实模型**下完成至少 **12 个已冻结的小型 Coding 任务**中的一部分；无故障基线每次都有任务状态、文件差异、Verifier 结果和失败记录。目标逐步扩至 12–20 个任务，不把 40 个当硬性要求。
2. 同一文件修改意图在进程中断/恢复后，不被错误重放；不同合法意图不会被错误去重。未知外部副作用**拒绝盲重试**。
3. 有**确定性故障矩阵**和**真实模型对照实验**，分别报告“安全性”和“任务完成率”，保留可复现实验工件。
4. 能用 5 分钟演示正常任务、注入一次故障、检查 Journal、触发恢复、运行 Verifier，并解释一个失败案例。

---

## 1. 当前项目事实与关键缺口

| 子系统 | 当前代码入口 | 判断与本次处理 |
|---|---|---|
| Agent Loop / Provider | `page/agent_loop.py`、`page/runtime.py`、`page/providers/clients.py` | 已有；先验证正常 Coding 能力，避免为测试恢复而忽略 Agent 质量 |
| 工具执行与审批 | `page/tool_executor.py`、`page/tools.py`、`page/security.py` | 已有基本能力；没有可信容器沙箱，不宣称安全隔离 |
| Context / Memory | `page/context_manager.py`、`page/features/memory.py` | 已有；只保证不破坏现状，不单独扩新功能 |
| Checkpoint / Session | `page/checkpoint.py`、`page/session_store.py` | 已有单机恢复；需验证故障窗口语义 |
| Action Journal | `page/action_journal.py` | 已支持文件 Hash 对账；其 `action_id` 基于 session、tool、args，存在合法重复意图误去重风险 |
| Trace / Report | `page/run_store.py`、`page/task_state.py` | 已有 `trace.jsonl`、`report.json` 等，优先复用 |
| 任务评测 | `page/evaluation/evaluator.py`、`benchmarks/coding_tasks.json` | 主要偏固定合成任务，成功条件倾向单一 `expected_artifact`；需支持真实多文件任务 |
| 恢复实验 | `page/evaluation/recovery_experiment.py` | 已有 blind/guarded 三类小实验；不得用小样本成功率代表通用能力 |

**先区分四件事**：Agent 基础能力（能否改对代码）、工具执行安全（能否拒绝危险/不确定动作）、恢复质量（中断后能否正确继续）、实验质量（能否证明确实提升）。不能拿 FakeModel 的正确性测试直接证明真实模型成功率。

## 2. 目标简历（完成后按实际情况选 3 条）

**Page — 可恢复 Coding Agent Harness 与可靠性评测系统**  
**技术**：Python、LLM Tool Calling、Agent Loop、Checkpoint、Action Journal、Pytest、自动化 Verifier

- **Coding Agent 执行框架**：实现 Agent Loop、模型适配、上下文与工具执行模块，支持多轮代码读取、修改、Shell 验证及运行轨迹持久化，完成实际 Coding 任务的闭环执行。
- **可靠执行与恢复**：针对工具执行后崩溃、工作区漂移和重放风险，设计稳定动作意图标识、Checkpoint 与 Action Journal 文件状态对账，区分安全跳过、可重试与需人工核查的操作，并在【N 类故障场景】中验证恢复决策。
- **真实任务评测**：搭建【N 个任务 × R 次重复】的固定 Coding 任务基准与自动化 Verifier，对比 Blind/Guarded Recovery 的任务通过率、非安全重放次数、Token、工具调用次数与耗时，结合 Trace 分析失败原因。

**按证据调整措辞**：如果真实模型对照没有显示提升，写“量化恢复策略的安全性与成本取舍”，不要硬写“成功率提升”。如果第三条实验尚未完成，简历只描述已验证的工程实现。**不预写任何百分比**。

## 3. 范围与时间：M0—M4 是必做，M5 可选

| 里程碑 | 建议开发投入上限 | 本阶段必须交付 | 暂不做 |
|---|---|---|---|
| **M0 基线核验** | 1–2 个开发日 | 锁定代码版本、命令可运行、基础测试通过、功能矩阵 | 重构整个工程 |
| **M1 真实 Coding 能力** | 3–4 个开发日 | 先做 6 个 smoke task，再扩至 12–20 个真实任务；保存 Trace 与 Verifier | 大规模 Benchmark 平台 |
| **M2 恢复语义修复** | 3–4 个开发日 | intent 身份、文件对账、未知 Shell 副作用、安全停止 | 分布式 Exactly Once |
| **M3 评测与故障实验** | 4–6 个开发日 | 成对对照实验、故障矩阵、每 Run 完整工件 | 自动化 LLM 失败归因模型 |
| **M4 面试证据** | 1–2 个开发日 | 复现脚本、完整报告、两个项目故事、README | Dashboard |
| M5（有余力）Skill/Context 消融 | ≤3 个开发日 | 最小 Skill on/off 消融及回归记录 | Skill 自动选择平台 |

> 上表是**开发投入预算**，不等于保证工期；如果 M1 的真实 Coding 能力没有站稳，优先解决它，不急于做 M3/M5。与 Miaosha 并行时把两项目总开发时间控制在 5–6 周左右，其余时间留给算法、八股、项目口述与投递。

## 4. 具体实施：代码入口、改动和验收

### M0 — 冻结可复现的执行基线

**核查**：`README.md`、`pyproject.toml`、`page/runtime.py`、`scripts/interview_demo.py`、`tests/**`。

**建议新增**：

```text
docs/engineering/baseline.md       # 代码 SHA / Python 版本 / 模型 / 启动命令 / 已知限制
docs/interview/feature-matrix.md   # 已实现 / 待实现 / 测试证据
scripts/smoke_page.py              # 最小真实模型 smoke 入口（必要时新建）
```

验收：一条命令启动指定 Provider，能读取、修改一个测试文件并运行预置测试；单元测试可重复运行。任何 Provider Key 保留在环境变量中；Trace 必须脱敏。

### M1 — 真实 Coding 任务首先成为事实

**原有文件**：`page/evaluation/evaluator.py`（`validate_benchmark`、`BenchmarkEvaluator.run_task`、`_run_verifier`）；`scripts/run_provider_experiments.py`；`benchmarks/coding_tasks.json`。

**建议新增**：

```text
benchmarks/real_coding/tasks.json
benchmarks/real_coding/fixtures/task-001/ ... task-020/
benchmarks/real_coding/README.md
scripts/run_real_eval.py                     # 可以先复用现有脚本扩参数
```

固定任务分类：单文件 Bugfix（4–6）、跨文件/配置修复（4–6）、补充测试/约束性重构（4–8）。使用**自己构造或确定允许使用的小型代码库**；每个 fixture 固定 Git SHA/内容 Hash、初始失败测试、明确预期行为。

建议目标 Schema（须先在 `validate_benchmark` 中兼容引入，**不是当前已有 API**）：

```json
{
  "schema_version": 2,
  "id": "bugfix-001",
  "fixture": "fixtures/task-001",
  "prompt": "修复解析边界条件，保持原有 API 不变",
  "step_budget": 12,
  "verifier": ["python", "-m", "pytest", "-q", "tests/test_parser.py"],
  "expected_artifacts": ["src/parser.py"],
  "category": "bugfix"
}
```

代码改动要点：

1. `validate_benchmark()`：扩展 `schema_version=2`、`fixture`、多文件 artifact、白名单 Verifier 与输入校验，旧任务格式仍可运行。
2. `BenchmarkEvaluator.run_task()`：每次复制独立 fixture，完成后运行 Verifier；**模型回复“已经修好”不等于成功**；保存 `git diff`、stop reason、Verifier exit code 和原始执行轨迹。
3. `_run_verifier()`：仅允许事先固定的受控命令，在单独工作区执行。对于非可信代码，进一步使用禁网、限时、非特权容器；本地进程执行只适合**自有可信 fixture**，不得说成隔离沙箱。
4. 为同一任务提供统一的 `model + version + decoding + steps + timeout + workspace snapshot`。若 API 未返回真实 Token 用量，不伪造 Token，标记 `unavailable`。

**M1 验收**：每个任务都有可自动判定的 pass/fail；最少 6 个 smoke task 跑通完整链路，随后达到目标 12–20 个。报告必须保留失败案例，而不是只筛成功例子。

### M2 — Action Journal 的逻辑操作身份与恢复状态

**现有入口**：

- `page/action_journal.py`：`ActionJournal.action_id()`、`begin()`、`finish()`、`reconcile_record()`；
- `page/tool_executor.py`：`ToolExecutor.execute()`；
- `page/agent_loop.py`：模型工具调用发起点；
- `page/checkpoint.py`、`page/runtime.py`：Resume 与注入故障点；
- `tests/test_action_journal.py`、`tests/test_checkpoint.py`：回归。

**核心修复**：同一工具、同一参数不一定代表同一个逻辑动作。引入稳定 `intent_id`，在**每次要执行的新模型工具调用**产生动作身份，并且在执行前持久化；恢复时复用已保存身份，而不是再次随意生成 UUID。

```text
新 Tool Call → 分配 intent_id → 持久化意图 / pre-state
                                 ↓
                               执行 Tool
                                 ↓
                        写入后置条件 / 结果
                                 ↓
故障恢复 → 找到原 intent_id → 检查文件当前状态 → skip / retry / manual
```

**重要实现边界**：模型重新生成的一个“看起来一样”的 Tool Call，不能自动视为上一次意图；Native tool_call_id 不一定在所有 Provider/跨 Run 场景稳定。可以使用持久化的 `(task_id, step_index, call_index)` 作为本地逻辑身份，但必须确保恢复重放引用的是保存的调用，而非重新推理的顺序。

最小恢复规则：

| 情况 | 自动决策 | 解释 |
|---|---|---|
| 文件修改确认已生效、Hash 等于预期 | **skip** | 不再重做副作用 |
| 可确认工具尚未执行、文件状态等于执行前 | **retry** | 仅对受控、可重试的文件操作 |
| 文件被第三方修改、Hash 不匹配 | **manual-review** | 不覆盖外部更改 |
| Shell 执行结果未知 / 网络副作用不确定 | **manual-review** | 不泛化“可恢复”能力 |
| Checkpoint/Journal 损坏、版本不兼容 | **refuse/manual-review** | 不静默续跑 |

**必须新增/加强测试**：同一 intent 崩溃重放、不同 intent 同参数合法执行、文件被外部修改、执行前中断、执行后写 Journal 前中断、Shell 不确定副作用、持久化失败；对 `action_id()` 的历史日志读取须考虑兼容或明确迁移策略。

**M2 验收**：没有“假跳过新意图”、没有“覆盖第三方编辑”、未知副作用不盲目重试。注意这种安全性来自限定工具语义与测试，并不等于跨系统 Exactly Once。

### M3 — 可靠性实验：把“正确性”与“任务成功”分开

**现有入口**：`page/evaluation/recovery_experiment.py` 的 `RECOVERY_EXPERIMENT_TASKS`、`run_recovery_experiment()`；`scripts/interview_demo.py`。

**第一套：确定性故障矩阵（应全部通过）**

```text
before_tool_execution
file_committed_before_journal_finish
workspace_external_edit
journal_write_failure
checkpoint_corrupt
shell_unknown_result
repeated_identical_new_intent
```

对每种场景断言 `recovery_decision`、磁盘真实状态、`unsafe_replay_count`、`false_skip_count`、Trace 与 Journal 是否一致。正确进入人工审核是**安全结果**，不能统计算成任务完成失败或系统故障。

**第二套：真实模型配对对照（报告样本而非包装统计显著性）**

- 在同一已冻结任务及**同一预制中断点**上分别执行 `blind`、`guarded`，两组使用独立工作区快照；固定模型、预算、温度/工具权限；每个任务至少尝试重复 2 次，资源允许再到 3 次。
- 结果分开报告：① 无故障基线通过率；② 故障后任务通过率；③ 不安全重放/覆盖率；④ 人工介入率；⑤ Token、工具调用与耗时。
- Blind 分支**只能在隔离测试工作区**中做，不得在真实仓库或外部工具上试图重放不确定副作用。
- 没有覆盖到的异常（并发写、远程工具操作、崩溃 fsync 边界）必须列为限制。对无统计意义的波动只说明实验观察，不宣称提升。

**建议输出结构**：

```text
artifacts/experiments/<experiment_id>/
  manifest.json            # commit、模型、任务集、预算、故障注入方式
  runs.jsonl               # 每轮 pass、safe、耗时、token、trace 路径
  summary.md               # 配对对照及失败说明
  failures/                # 失败现场、diff、verifier 输出
```

**M3 验收**：任何一条简历指标都能在 `runs.jsonl` 找到分母、任务、配置和 Trace；即使 Guarded 在完成率上没有优势，仍可解释安全性与成本之间的取舍。

### M4 — 项目收尾与面试材料

**需要写清两个故事，而不是四五套技术模块列表**：

**故事 A：工具写入后崩溃。** 问题 → 原始代码的副作用歧义 → 稳定 intent + Journal 对账 → 为什么 Shell 不自动重试 → 故障测试如何证明。  
**故事 B：Agent 评测。** 如何选任务 → 为什么不能信模型自评 → 为什么要固定快照/预算/Verifier → 正常与故障实验的差别 → 实测结果及局限。

新增：`docs/interview/recovery-story.md`、`docs/interview/evaluation-story.md`、`docs/engineering/architecture.md`；README 展示 `正常任务 → 故障注入 → 恢复检查 → Verifier` 的一条可复制演示。

验收：60 秒可以讲清项目，5 分钟可以复现，15 分钟能够定位并解释 `agent_loop / tool_executor / action_journal / evaluator` 关键代码。

### M5 — 仅有余力时做 Skill/Context 消融

最小实现为**显式加载固定版本的一个 Skill 文本**，在已有 Prefix/Context 机制中注入，基于相同任务进行 Skill off/on 对照。优先增加 `page/evaluation/skill_eval.py`、`tests/test_skill_eval.py`，而不是构建 Skill Marketplace。报告成功率变化、成本与负迁移；若任务套件不足以支撑结论，不把 Skill 写入最终项目名称或简历。Context 压缩同理，不混淆字符数与实际 Token。

---

## 5. 面试必懂：每项知识对应一个源码/实验

| 必备知识 | 必须能回答的问题 | 证据 |
|---|---|---|
| Agent Loop / Tool Calling | 模型如何提出多次 Tool Call？失败后如何决定下一步？ | `page/agent_loop.py` + 一条成功 Trace |
| Checkpoint / Journal | 保存对话为什么不能证明外部工具完成？ | M2 进程崩溃实验 |
| 幂等与副作用 | 为什么不能用 `(tool,args)` 直接认定同一个动作？ | intent 测试 |
| 文件/进程语义 | Hash、外部修改、Shell 超时各有什么保证边界？ | fault matrix |
| Agent Eval | 为什么 Verifier 比“模型说完成”可信？ | fixture、diff、Verifier 日志 |
| 实验设计 | 基线、对照、重复次数和成本口径如何定义？ | manifest + runs.jsonl |

## 6. 简历验收与停止开发条件

- [ ] 任务至少覆盖多种真实 Coding 类型，而非只重写一个固定文件。
- [ ] 正常任务、故障任务分别统计；FakeModel、真实模型分别统计。
- [ ] 任何成功率都有任务数量、重复次数、模型和预算；不预设 Guarded 必胜。
- [ ] Journal 不误把新意图去重；未知 Shell 副作用不会自动重试。
- [ ] 至少 5 个有针对性的故障断言和一条完整真实模型恢复演示。
- [ ] 有可重复的启动/评测命令、Trace、代码 diff、Verifier 日志。
- [ ] 自己能从头解释两个核心故事，定位关键文件，不依赖 Codex 代答。

**止损规则**：M0–M2 完成、真实任务评测可运行，已经有求职价值；M3 得到完整、可复现对照报告即可停止功能扩展，集中准备面试。M5 不得挤占算法与基础知识准备时间。

## 7. 仓库阅读索引

- [AgentLoop](https://github.com/xxneverstop/page/blob/master/page/agent_loop.py) · [ToolExecutor](https://github.com/xxneverstop/page/blob/master/page/tool_executor.py) · [ActionJournal](https://github.com/xxneverstop/page/blob/master/page/action_journal.py)
- [Checkpoint](https://github.com/xxneverstop/page/blob/master/page/checkpoint.py) · [Evaluator](https://github.com/xxneverstop/page/blob/master/page/evaluation/evaluator.py) · [Recovery Experiment](https://github.com/xxneverstop/page/blob/master/page/evaluation/recovery_experiment.py)

> **实施方式**：每阶段先生成 `docs/plans/YYYY-MM-DD-序号-主题.md`，审查状态机、数据契约、文件改动、异常和验收，再交给 Codex 小步实现；完成后生成配对 build-log 与实验记录。**AI 写代码不是本人已经理解代码的证据**。
