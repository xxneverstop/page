# Page：可靠 Coding Agent Harness 与 Agent/Skill 评测系统

> **性质**：以当前代码为依据的简历导向工程改造方案，不是“已完成的开发日志”。  
> **代码基线**：[`xxneverstop/page`](https://github.com/xxneverstop/page)，`master`：`2ba3511065dbd44ec0d8f59e9d864f435db207a4`；核对日期：2026-11-17。  
> **目标岗位**：AI 应用工程、Agent 开发、Agent 平台后端、Agent Runtime（应用层）。  
> **优先级**：P0 先达标，P1 做差异化，P2 只在时间充裕时做。所有建议均须以代码实施和实验复现为准。

## 0. 一页结论

**定位**：不是再造一个通用 Coding Agent，而是做一个能够证明“**Agent 任务是否完成、工具副作用是否安全、失败后如何恢复、Skill 是否真的有效**”的运行与评测系统。

```text
任务 / Skill / 固定模型
       │
       ▼
ContextManager → AgentLoop → ModelClient → ToolExecutor
       ▲                                  │
       │                                  ▼
       └── Memory / Checkpoint ← Action Journal / 文件状态对账
                                           │
                                           ▼
                            Trace / Report / Task State
                                           │
                                           ▼
                    Evaluator / Verifier / 故障注入 / 消融
```

**最终只主打三件事**：① 可审计的 Agent 执行；② 工具副作用与故障恢复；③ 可复现的真实 Agent/Skill 评测。Context/Memory 是第三点的实验变量，不作为独立堆功能方向。

## 1. 项目现状：已经有什么

| 已存在能力 | 当前文件 / 实现 | 可讲与不可讲的边界 |
|---|---|---|
| Agent Loop / 多模型适配 | `page/agent_loop.py`、`page/runtime.py`、`page/providers/clients.py` | 已支持文本协议及部分 Provider 原生 Tool Calling；不要沿用旧面经里“完全不支持原生 Tool Calling”的说法 |
| Tool Executor、安全验证 | `page/tool_executor.py`、`page/tools.py`、`page/security.py` | 有工具白名单、审批、路径检查、环境变量限制；**不是**容器级安全沙箱 |
| Context / Memory | `page/context_manager.py`、`page/features/memory.py` | 有分层预算、旧文件结果失效检查；不能据字符压缩直接宣称模型性能提升 |
| Checkpoint / Resume | `page/checkpoint.py`、`page/session_store.py` | 已实现单机场景的会话恢复，不能宣传为多机高可用 |
| Action Journal / 文件对账 | `page/action_journal.py` | 通过执行前后文件 Hash 判断 skip/retry/manual-review；任意 Shell 副作用不可安全自动恢复 |
| Trace / Report | `page/run_store.py`、`page/task_state.py` | 生成 `task_state.json`、`trace.jsonl`、`report.json`，有审计入口 |
| Benchmark / 自动 Verifier | `page/evaluation/evaluator.py`、`page/evaluation/metrics.py`、`benchmarks/coding_tasks.json` | 主要已有固定合成任务与 FakeModel 合同测试，可扩展真实模型评测 |
| 恢复对照实验 | `page/evaluation/recovery_experiment.py`、`scripts/interview_demo.py` | 现有 3 类任务，DeepSeek 12 次配对运行，blind 4/6、guarded 6/6，**只代表该小样本** |

**有价值的既有事实**：仓库有针对中断前、文件写入后、工作区漂移、Shell 等场景的测试，例如 `tests/test_action_journal.py`；这比普通“调用模型 + 工具”示例深入得多。现有 Context 的 16.36% 是**固定实验的 Prompt 字符压缩率**，不是 token 降低 16.36%，也未证明真实任务质量不下降。

## 2. 距离优秀简历项目的差距和风险

| 缺口 | 为什么面试官会追问 | 判定 |
|---|---|---|
| 真实任务规模小、任务较简单 | “你的 Agent 真能修改代码、通过测试吗？还是只有预设回答？” | **P0** |
| 可靠恢复主要是小样本实验 | “成功率 100% 的分母是多少？失效场景覆盖够了吗？” | **P0** |
| Journal 的动作标识过度依赖参数 | `ActionJournal.action_id()` 使用 `session_id + tool_name + args`；同 Session 重复同参数的**不同业务意图**可能混为一个动作，必须定义清楚作用域 | **P0** |
| 对 Shell 的安全与恢复边界容易被夸大 | 文件状态 Hash 不代表外部网络、数据库或 shell 进程副作用可恢复 | **P0：文档/测试，P2：沙箱** |
| 评测成功条件偏向预设 artifact | `BenchmarkEvaluator.run_task()` 目前要求目标文件存在、Verifier 通过、停止原因是 final；真实多文件代码任务需要扩展验收契约 | **P0** |
| Agent/Skill 评测未形成专门可控实验 | “Skill 带来什么提升？怎么排除模型随机性和提示词泄漏？” | **P1** |
| 指标口径 / 面经文档有历史版本差异 | 旧文档可能与新代码的原生 Tool Calling、实验结果不一致 | **P0** |

**不做的事**：不再做聊天 UI、完整 RAG、泛多 Agent、复杂工作流编排；也不应为凑“Agent Infra”标签先开发 HTTP、K8s 或分布式调度。

## 3. 面向简历的最终目标与写法

> **以下是目标稿，不等于当前已全部实现。**【】内数字须由真实实验填写，并附原始工件。没有完成 Skill 评测时删除第四条，不能将计划写成成果。

**项目名称：Page — 可靠 Coding Agent Harness 与 Agent/Skill 评测系统**  
**技术栈**：Python、Agent Loop、LLM Tool Calling、Checkpoint/Resume、Action Journal、Pytest、自动化 Verifier

1. **Agent 运行框架**：自主设计 Agent Loop、模型适配、Tool Executor、Context/Memory 与结构化 Trace，支持代码读取、修改、Shell 工具及会话续跑，实现任务执行、状态保存与结果审计闭环。
2. **可靠执行与故障恢复**：针对“工具已产生副作用但进程中断”的不确定窗口，实现 Checkpoint + Action Journal + 文件 Hash 后置条件对账，将恢复动作区分为跳过、重试及人工介入，并通过【N 类故障注入】验证不重复写入和状态漂移保护。
3. **Agent 可靠性与效果评测**：搭建真实 Coding 任务、自动化 Verifier 和故障注入基准，在固定模型/预算下对比 Blind 与 Guarded 恢复策略；在【N 个任务 × R 次重复】中任务成功率由【A%】提升至【B%】，同时分析 Token、工具步骤、耗时及失败归因。
4. **Skill/Context 消融评测（可选）**：实现可控 Skill 注入与多配置消融，对比同模型下有无 Skill、Context/Memory 方案的成功率、成本和失败类型，识别有效增益和负收益场景。

**建议简历最终保留前三条；第 4 条只有做出可信数据才保留。** 不要把 FakeModel 的 12/12 合同测试写成“真实 Coding Agent 成功率 100%”。

## 4. 具体改造方案（文件和函数级）

### P0-A. 先冻结基线与面试事实

**保留/核对：** `README.md`、`docs/review-pack/阿里AI应用开发面试问题与回答.md`、`docs/review-pack/Recovery主亮点实现与实验报告.md`、`benchmarks/results/**`。

**新增**：

```text
docs/engineering/feature-matrix.md        # 实现/未实现/实验结论/边界四列
docs/engineering/architecture.md          # 数据流、Session/Task/Run、Checkpoint/Journal 关系
docs/interview/story-01-recovery.md       # 一条真实故障链
docs/interview/story-02-evaluation.md     # 一条真实评测链
```

验收：每条简历措辞可定位到**代码符号 + 测试 + 运行结果**。当前原生 Tool Calling 与旧文档表述冲突时，以所锁定 commit 的 `page/providers/tool_calling.py`、`page/runtime.py`、`tests/test_native_tool_calling.py` 为准。

### P0-B. 加固 Action Journal 的恢复语义

**现有切入点：**

- `page/action_journal.py`：`action_id()`、`begin()`、`finish()`、`reconcile_record()`、`reconcile_all()`。
- `page/tool_executor.py`：`ToolExecutor.execute()` 中 `preflight → begin → run → finish`。
- `page/checkpoint.py`：`evaluate_resume_state()`、`create_checkpoint()`。
- `page/runtime.py`：`maybe_inject_fault()`、`resume_mode`。
- `tests/test_action_journal.py`：扩充回归测试。

**关键问题 1：动作身份不等于参数相等。** 当前 `action_id()` 由会话、工具名和参数计算。对于“同一轮中断后的同一动作重试”通常足够，但对于“下一任务主动再次写入相同内容”可能误判为旧动作。

**建议的改法（设计伪代码，非现成接口）**：

```python
# 新增 ActionIntent / action_seq：在模型给出一次工具调用时产生唯一 intent_id；
# 仅对同一 intent_id 的恢复重放复用 action_id，不对新的用户任务复用。

def action_id(intent_id: str, tool_name: str, args: dict) -> str:
    return sha256(canonical_json({
        "intent_id": intent_id,
        "tool": tool_name,
        "args": normalize_args(tool_name, args),
    })).hexdigest()[:24]

# intent_id 应保存在 Session / TaskState，并由恢复链复用；
# 不能在每次 retry 时生成新 UUID，否则失去去重能力。
```

**必须协调修改**：`page/agent_loop.py`（给工具调用分配/传递 intent_id）、`page/tool_executor.py`（传递 intent_id）、`page/action_journal.py`（计算主键并记录）。如需先小步实现，可先以 `(task_id, tool_call_index)` 标识同一调用，但必须测试 Resume 跨 Run 的映射，不能只用新 run_id。

**关键问题 2：文件对账安全边界。** 继续使用 `before_hashes / expected_after_hashes / after_hashes`，但对外部修改要按当前逻辑保守处理：

```text
写入后崩溃 + 当前 Hash==expected_after  → SKIP
执行前崩溃 + 当前 Hash==before         → RETRY
当前 Hash 既不等于 before 也不等于 after → MANUAL_REVIEW
Shell 中断、外部副作用未知             → MANUAL_REVIEW
schema / workspace identity 不匹配     → REFUSE / MANUAL_REVIEW
```

**测试至少新增**（`tests/test_action_journal.py`、`tests/test_checkpoint.py`）：

1. 同一 intent 的断点续跑只执行一次；两个不同 intent 的同参数操作不会被错误去重。
2. `before_tool_execution` / `after_tool_execution_before_commit` / `after_checkpoint_before_final` 各 3 次重复，检查状态机、文件内容、Trace。
3. `patch_file` 目标内容被第三方修改：不覆盖新内容、不伪装为成功。
4. Journal 保存失败、Checkpoint 损坏、重启后恢复：必须停在安全边界，不可静默重试。
5. `run_shell` 在外部副作用未知时不自动恢复；拒绝动作有明确错误码。

**额外边界说明**：单机本地文件的 Hash 对账不是跨进程 Exactly-once。若将来支持并行写入，还需工作区锁、版本条件写入、原子文件替换、文件落盘持久性保证；不要在 P0 阶段夸大。

### P0-C. 让“真实 Coding 任务评测”能够成立

**现有切入点**：

- `page/evaluation/evaluator.py`：`validate_benchmark()`、`BenchmarkEvaluator.run()`、`run_task()`、`summarize_rows()`。
- `page/evaluation/metrics.py`：`run_provider_experiments()` 及汇总逻辑。
- `scripts/run_provider_experiments.py`：已有 `--benchmark-path / --providers / --repetitions / --max-total-runs`。
- `benchmarks/coding_tasks.json`：当前固定合成任务，应**保留为 Harness 回归集**。
- `tests/test_evaluator.py`、`tests/test_metrics.py`：新增验证。

**新增真实任务配置**：`benchmarks/real_coding_tasks.json`；每个任务独立、固定仓库快照、禁止基准互相污染。先选 **20–40 个中小型任务**：Bugfix、带约束的重构、单测修复、跨文件修改、配置错误修复；全部要求确定性的单测或静态校验。

推荐任务 Schema（**目标设计**；当前 `validate_benchmark` 不支持这里的所有扩展字段）：

```json
{
  "id": "bugfix-001",
  "category": "bugfix",
  "fixture_repo": "benchmarks/fixtures/bugfix-001",
  "fixture_commit": "<git-sha-or-content-hash>",
  "prompt": "Fix the bug without changing the public API.",
  "allowed_tools": ["list_files", "read_file", "search", "patch_file", "run_shell"],
  "step_budget": 12,
  "time_budget_s": 180,
  "verifier": "python -m pytest -q tests/test_bugfix.py",
  "expected_artifacts": ["src/example.py"],
  "tags": ["bugfix", "multi-file"]
}
```

实现路径：

1. `validate_benchmark()` 增加真实任务专属字段校验、固定快照 Hash、`expected_artifacts` 和总时间预算，**不破坏**旧 `schema_version:1`；建议新增 `schema_version:2` 或按 `task_type` 分支。
2. `BenchmarkEvaluator.run_task()` 不再仅检查单个 `expected_artifact`；根据任务合同执行 `expected_artifacts` 与 Verifier；把未完成、Verifier 失败、超时分别计数。最终回答声称成功**不算**验收。
3. `_run_verifier()` 目前通过子进程执行命令。真实陌生仓库必须使用**受限的隔离工作目录或容器**运行，限制执行时间、权限、网络和资源。不要用开放式 shell 执行外部不可信代码。
4. 每次运行独立复制 fixture，保存 `runtime_sha / fixture_sha / model / protocol / decoding / step_budget / max_cost / run_id / report / trace / git diff / verifier_exit_code`。
5. 将“评测成功率”定义为 `通过所有强制 Verifier 的任务运行数 / 全部任务运行数`；额外单列模型输出终态、预算超限、工具错误；避免用总 HTTP QPS 式的混淆指标。
6. 对每种配置进行成对任务对照；任务分桶展示，必要时每任务 3 次运行。**没有统计效力时只展示样本观察，不写显著提升。**

**实验矩阵**（先少后多）：

| 比较 | 固定项 | 变化项 | 关键回答 |
|---|---|---|---|
| B0 | 模型、工具、预算、任务 | 无恢复 vs Guarded Recovery | 恢复保护是否改善故障任务结局？ |
| B1 | 模型、工具、任务 | Context reduction 开/关 | 减少 Token 是否损失完成率？ |
| B2 | 模型、任务、预算 | Text vs Native Tool Calling（支持的 Provider） | 解析/调用失败率有何差异？ |
| B3 | 模型、任务、预算 | Skill off/on | Skill 是否真正增益？ |

首次可在 `scripts/run_provider_experiments.py` 里增加任务集开关和按配置分别输出 JSON；不要直接覆盖既有 FakeModel 工件。`run_id` 对应 `.page/runs/<run_id>/` 内审计记录。

**评测结果报告建议**：

```text
artifacts/eval/<experiment_id>/
    manifest.json          # commit / model / settings / task list
    runs.jsonl             # 每次任务一行，pass/fail + cost + trace path
    summary.md             # 成功率 + 分桶 + 均值/分位数 + 失败案例
    failures/              # 失败 Trace、diff、Verifier 日志
```

**必测**：Task verifier 已经失败但模型说“完成”；工具失败后继续答复；相同任务多次重复；改变预算后结果；真实模型服务超时与重试；敏感环境变量脱敏。

### P0-D. 丰富故障注入，但不制造“假的提升”

**现有切入点**：`page/evaluation/recovery_experiment.py` 的 `RECOVERY_EXPERIMENT_TASKS`、`_prepare_interrupted_workspace()`、`_verify()`、`run_recovery_experiment()`；`scripts/interview_demo.py` 的 `--task/--mode/--model`。

目前是 `write_after_commit_crash`、`patch_after_commit_crash`、`stale_file_drift` 三类。扩展建议：

```text
journal_persist_interrupted
checkpoint_corrupt
workspace_external_edit
shell_unknown_side_effect
repeated_identical_new_intent
stale_summary_after_patch
provider_timeout_during_run
```

**两层测试必须分开**：

- **确定性 Fault Matrix / FakeModel**：验证状态机是否遵守不变量；这是正确性测试，不代表 Agent 智能程度。
- **真实模型 Recovery Eval**：同任务成对对照，在真正中断后恢复；用固定 Verifier 判断结果，并记录模型尝试次数、Token、工具步骤与失败案例。

断言重点：`unsafe_auto_replay_count == 0`、`unexpected_overwrite_count == 0`、`recovery_decision` 可解释、必要时 `manual_review`；**正确拒绝未知副作用应视为安全行为，不应被简单算作系统失败**。任务“完成率”与恢复“安全率”要分开报告。

### P1-E. 最小 Skill 评测，而非重做 Skill 框架

**目标**：回答“这份 Skill 是否帮助 Agent 更稳定地做对任务”。不需要实现复杂的 marketplace、动态安装和权限系统。

**建议新增文件**：

```text
page/skills/loader.py                    # 新增：加载本地 skill.md，限制路径/大小
page/skills/selection.py                 # 可选：显式选择 skill，不先做自动推荐
page/evaluation/skill_eval.py            # 新增：任务 × skill 配置配对实验
scripts/run_skill_eval.py                # 新增：CLI 入口
benchmarks/skills/                      # 固定版本的 Skill 文本
benchmarks/skill_tasks.json             # 任务、Verifier、Skill 适配性标签
tests/test_skill_loader.py
tests/test_skill_eval.py
```

**最小接入点**：`page/runtime.py` 的 Page 初始化、`page/context_manager.py` 的 `ContextManager.build()` 或 `page/prompt_prefix.py`；**建议显式**在 Prompt prefix 中插入一个经版本固定的 Skill 文本，不优先实现自动选择。必须给 Skill 内容单独预算与来源标记，避免其挤掉用户当前任务和安全约束。

```python
# 设计示意：在 ContextManager.build 前组装，非现有 API
skill_text = skill_loader.load(name, max_chars=4000)
assert skill_text.source_hash == locked_skill_sha
context.add_section("skill", skill_text.content, lower_priority_than="safety_rules")
```

**对照组**：A 无 Skill；B 有 Skill；C（可选）相同字数的普通通用指导，排除“多给了一段指令”本身的影响。Skill 的任务评测要区分 in-domain 和 out-of-domain，避免只在专门为 Skill 写的任务上得出结论。记录 `pass_rate、token_cost、tool_calls、regression_rate、instruction_conflict_count`。

Skill 不应让模型跳过安全授权或触发未批准外部工具。**没有真实增益也有价值**：能说明如何测量 Skill 何时有用、何时无用，而不是宣称所有 Skill 都能提效。

### P1-F. 可观测与失败归因

**当前已有**：`page/run_store.py`、`page/task_state.py` 及 `Trace`。**建议新增**：`page/evaluation/failure_taxonomy.py`、`scripts/summarize_eval.py`。

失败分类建议采用**可观察证据优先**：`model_decision`（选错动作）、`tool_execution`（工具真实失败）、`context_stale`、`runtime_recovery`、`environment`、`budget_exceeded`、`verifier_failed`、`unknown`。同一个任务可能有多标签，不能因为最终 Verifier 失败就武断归因于模型。

保留失败 Run 的 `trace.jsonl + report.json + git diff + verifier stdout/stderr`，挑选 3 个有代表性的案例做“定位→修复→再验证”复盘。

### P2（条件可选）：Sandbox / 并发与持久化

只有当目标明确指向 Agent Runtime/Infra 时再考虑：受限容器执行 Shell、工作区锁与版本条件写、取消/超时、跨进程 Session Store。如果没有完整隔离与压力验证，不要在简历写“生产级 Sandbox/高可用”。

## 5. 按面试故事链组织工作

### 故事一：工具执行后崩溃（最重要）

**背景**：长任务中模型修改文件，进程在文件写完后、Journal 最终提交前中断。  
**问题**：只保存对话会误以为没执行；盲目重试可能覆盖或重复修改。  
**方案**：Checkpoint 保存任务进度；Journal 保存动作计划和前后状态；恢复时依据文件 Hash 决策 `skip/retry/manual`。  
**取舍**：为什么不用模型自己判断？因为外部副作用需要确定性证据；为什么不保证所有 Shell？因为副作用不可观测。  
**证据**：`tests/test_action_journal.py`、`scripts/interview_demo.py` 的成对实验、Trace。  
**追问**：Hash 碰撞、工作区漂移、落盘失败、两次合法相同写入、并发编辑、跨进程锁怎么办？

### 故事二：Agent / Skill 的效果怎样算有效？

**背景**：很多所谓 Prompt/Skill 优化只展示成功案例。  
**问题**：同一模型随机性大，模型会宣称完成，且上下文增长影响成本。  
**方案**：固定任务+同预算+独立工作区+自动 Verifier，设置基线与消融，保留全部失败 Trace。  
**证据**：真实模型 eval manifest、原始 per-run 记录、复盘报告。  
**追问**：是否过拟合评测集？样本多少？如何控制模型版本和成本？Skill 什么时候会拖后腿？

## 6. 实施顺序与验收门槛

| 阶段 | 交付 | 通过条件 |
|---|---|---|
| P0-1 基线与合同 | `feature-matrix`、测试清单、旧文档纠错 | 当前能力/未实现项与源码一致；快速单测通过 |
| P0-2 Recovery 语义 | intent ID、状态修复、故障矩阵 | 同 intent 不重复执行、合法新 intent 不误去重、未知副作用不自动重试 |
| P0-3 真实 Eval | 20–40 个真实任务、隔离 Verifier、实验工件 | 任意样本能定位模型输出、代码 diff、Verifier、预算、失败原因 |
| P0-4 面试证据 | 成对 Recovery 实验和报告 | 能复跑，所有简历数字有分母、条件、数据来源 |
| P1-1 Skill 评测 | 最小 loader / paired eval | Skill on/off 受控对照；正负结果均披露 |
| P1-2 复盘 | 2 个故事文档，5 分钟 Demo | 连续演示成功，不依赖手工解释缺失证据 |

**原则**：P0 足够就可以投 AI 应用/Agent 岗位；P1 的 Skill 评测是差异化强化，不是求职前置条件。

## 7. 需要补的知识（只学与代码直接相关的）

- Agent：Agent Loop、Tool Calling 协议、Planner/Executor、Context/Memory 边界、Verifier/Eval、Skill 的内容及作用机制。
- 后端/系统：状态机、幂等键语义、WAL/Journal 思想、文件原子替换与 fsync、超时/取消、进程崩溃恢复、可观测性。
- 实验：配对 A/B、消融、统计不确定性、样本分桶、失败归因、benchmark 污染与数据泄漏。

## 8. 防止简历失真的检查表

- [ ] 未将 FakeModel 100% 测试宣传为真实模型成功率。
- [ ] 新增的 Skill 接入与对照实验确实存在，而非仅写了计划。
- [ ] 每个百分比有分母、实验条件和原始工件。
- [ ] `token` 与 `chars` 不混淆；任务成功与安全拒绝不混淆。
- [ ] 不把文件 Hash 对账说成任意外部操作 Exactly-once。
- [ ] 不把本地 CLI 说成生产多租户 Runtime。
- [ ] 项目介绍能在 60 秒说清：问题、机制、测试、限制。

## 9. 源码与参考路径

- [README](https://github.com/xxneverstop/page/blob/master/README.md)
- [AgentLoop](https://github.com/xxneverstop/page/blob/master/page/agent_loop.py)
- [ActionJournal](https://github.com/xxneverstop/page/blob/master/page/action_journal.py)
- [ToolExecutor](https://github.com/xxneverstop/page/blob/master/page/tool_executor.py)
- [Checkpoint](https://github.com/xxneverstop/page/blob/master/page/checkpoint.py)
- [BenchmarkEvaluator](https://github.com/xxneverstop/page/blob/master/page/evaluation/evaluator.py)
- [Recovery experiment](https://github.com/xxneverstop/page/blob/master/page/evaluation/recovery_experiment.py)
- [Tests](https://github.com/xxneverstop/page/tree/master/tests)

**文档结束。** 此文档用于审计计划，不代表上述代码已经修改。
