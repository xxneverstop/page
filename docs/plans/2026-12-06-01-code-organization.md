# Page 代码规整与回归记录

## R0 审计与基线

2026-12-06 从干净的 `master`（`d3f000a`，跟踪 `origin/master`）创建 `codex/r0-code-organization-audit`。使用代码知识图谱追踪 `Page.ask`、`AgentLoop.run`、`ContextManager.build` 等入口。索引未覆盖工具目录和集成测试，以源码和测试补齐。

| 阅读路径 | 现状与待处理点 |
| --- | --- |
| `Page.ask` → `AgentLoop.run` → `_build_prompt_and_metadata` → `complete` → `parse_model_response` → `execute_tool` | 单一控制循环集中在 `agent_loop.py`，运行准备、模型适配调用、逐工具反馈和各种收尾都挤在 `run`。多个分支重复写收尾工件。 |
| `Page._build_prompt_and_metadata` → `ContextManager.build` → 历史、记忆、恢复提示与预算 | `Page` 同时装配、调用 Provider、解析协议、解释工具和写报告。上下文已有清晰的分段预算入口，历史渲染和文件版本过滤可按职责集中。 |
| `ToolExecutor.execute` → `ActionJournal` → `SessionStore` → `create_checkpoint` → `evaluate_resume_state` | 工具闸口负责校验、审批及副作用顺序。Journal 对账与 Checkpoint 新鲜度判断已有模块边界，值得优先说明关键保存点。 |
| `RunStore` → Viewer，`BenchmarkEvaluator` → Verifier → Metrics / Reports | Viewer 独立读工件。评测模块按实验用途组织，但 `metrics.py` 汇集了多条独立实验路径。 |

测试使用 README 的短路径临时目录办法。Python 3.13.14 的完整离线基线为 269 通过、2 跳过，快速基线为 241 通过、2 跳过、28 排除。`python -m page --help` 成功。FakeModel 恢复演示输出 6 个盲恢复/防护恢复样本，Verifier 各 3/3。原始运行保存在 `D:/tmp/page-check/demo/recovery.json`。默认 Windows 临时目录的一次完整测试有 3 个 `SessionStore.save` 的 `WinError 5`，具体文件锁来源未确认。直接运行 `uv run pytest` 还有 `viewer` 和 `scripts` 的导入收集错误，README 使用 `uv run --locked --offline python -m pytest`。首轮 Ruff 检查报告 122 项，采用现有环境配置的结果仅供参考。

## 批次与迁移计划

1. **R1 控制循环。** `runtime.py` 保持 `Page` 装配和公开入口，把文本协议解析和可独立构建的观测载荷归入对应领域。`agent_loop.py` 保留 Context、Provider、响应分支、工具反馈和退出的主顺序，把准备、每批工具处理及重复收尾提成同模块内的命名步骤。`TaskState` 保留统一状态及序列化。定向验证 API、文本和原生调用、请求失败、Trace 和恢复。
2. **R2 核心能力。** 保持 `tools/`、`providers/`、`context/`、`durability/`、`recovery/`、`observability/` 目录。只在职责能独立说明时拆文件。工具操作顺序、Provider 请求与结果结构、预算/排序、原子写入、恢复动作和观测字段都纳入回归。
3. **R3 辅助入口。** 对 CLI、评测、Viewer 和脚本逐项审阅。优先改善评测实验与报告的阅读入口。Viewer 沿用只读检查模型和现有界面。定向验证 CLI、脚本路径、基准运行、指标报告和历史 Trace。
4. **R4–R5 阅读与验收。** 按主循环、上下文和恢复三条路径重读更新后的代码，更新架构及项目规范。复跑完整离线测试、CLI、演示和兼容性检查，比较结果并登记未验证项。

Pi v1.7.0 将模型准备、工具执行和轮次收尾分开。mini-swe-agent 将步骤及退出判断保留在一条循环中。Page 保留同步顺序和已有工具结果及恢复证据，避免引入流式事件接口。Pi 将工具结果与调用成组保留并支持摘要，Aider 按预算挑选仓库信息，Page 继续沿用已测的字符预算与新鲜度策略，相关功能推进由 Roadmap 管理。详见 [参考项目规范](../references.md) 与 [Roadmap v2](../roadmap/roadmap-v2.md#参考-pi-的范围)。

## 已完成的迁移

| 批次 | 调整 | 验证 |
| --- | --- | --- |
| R1 | `AgentLoop.run` 保留每轮控制顺序，运行初始化、工具批次回填和公共收尾迁至同文件的辅助方法。`Page` 按职责组织。文本解析迁至 `providers/text_protocol.py`，Trace 关联字段迁至 `observability/trace.py`。 | 循环定向 38 通过，Runtime 定向 129 通过、1 跳过，完整离线 269 通过、2 跳过。 |
| R2 | `ContextManager._fit_sections` 集中处理预算。`DurableMemoryStore` 从 `context/memory.py` 迁至 `context/durable_memory.py`，原路径仍可导入。工具执行器按校验与获准执行组织，复用缓存读取时从同一记录取正文与版本。Provider 共用 SSE 事件提取，保留各自的请求、重试和响应处理。补充恢复、会话和 RunStore 的职责及保存点说明。 | Context、工具和恢复定向 108 通过、1 跳过，Provider 和观测定向 67 通过，完整离线 269 通过、2 跳过。四组 Context 与四组重复读取结果和元数据逐项相同。 |
| R3 | CLI 的 `main` 集中处理启动及模式选择。历史工件统计移入 `evaluation/artifact_metrics.py`，Checkpoint 恢复消融的场景和单次执行移入 `evaluation/recovery_ablation.py`。聚合函数继续从 `evaluation.metrics` 导入。Viewer 的 `trace_model.py` 补充新旧 Trace 解释规则。 | 定向 92 通过、1 跳过。评测的三类消融、步数预算、工件统计和报告完成前后对照。 |
| R4 | 交叉审阅循环、Context 和恢复三条路径。更新源码导览、项目规范、文档索引与 Roadmap 的规整记录。 | 逐项核对运行图、持久化职责、逐轮刷新与全量对账的时机。 |
| R5 | 复跑锁定环境的完整离线回归和端到端检查。 | 269 通过、2 跳过。跳过项均依赖 Windows 符号链接权限。 |

以 Git `d3f000a` 为前版本，用相同的临时工作区和预设回复分别运行六种场景：文本协议重试和反馈、原生多调用含单项拒绝、原生截断、收尾拒绝工具、Provider 拒绝请求、受保护 Context 超限。固定运行标识后，除时间字段外，比较的回答、模型 Prompt、Session、TaskState、Trace、报告和 Viewer 检查结果一致。本机对照脚本和输出位于 `D:/tmp/page-check/`。

## 验收证据

- **CLI 与公开 API。** `page --help` 和 `python -m page --help` 可运行。CLI、Viewer 和六个脚本的帮助输出对照一致。离线构建 wheel，并从 wheel 导入 Page、历史统计入口和 DurableMemoryStore，完成一次 `Page.ask`。
- **恢复。** 复跑 `scripts/interview_demo.py --all --model fake`，盲恢复和防护恢复的 Verifier 各通过 3/3，防护恢复跳过的重复动作仍为 2。结果写到 `D:/tmp/page-check/final-demo/recovery.json`。
- **Viewer 和历史工件。** 使用真实 DeepSeek 运行的 Trace 和缺少关联 ID 的旧格式样例，经本地 HTTP 端点读取 `page-inspection-v2`。命令行 `watch_trace --once` 可回看旧格式样例。相对 Git 基线的 61 个归档、测试及相关格式和锁定文件的 SHA-256 全部一致。
- **评测。** 每组一次重复比较 12 个 Context 配置、12 个 Memory 任务和 10 个 Recovery 场景。指标和样本结果一致，动态采集时间与两个临时工作区指纹分别归一化。两个任务各以 3、6、9 步预算运行，汇总 JSON 一致。从相同工件渲染的 Markdown 及 `collect_resume_metrics.py` 输出一致。工件位于 `D:/tmp/page-check/r3/base/results` 与 `D:/tmp/page-check/r3/candidate/results`。
- **真实 Provider。** 配置的 DeepSeek `deepseek-v4-pro` 通过原生协议读取临时工作区的固定文本文件。Python API 和最终 CLI 各独立运行一次，均在第二轮准确返回该行，录得一次成功工具步骤。最终 CLI 工件位于 `D:/tmp/page-check/real-cli-final/.page/runs/run_20261206-114514-0b9ded/`。OpenAI 和 Anthropic 缺少凭据，本地 Ollama 无可达服务，这三条只有离线适配器回归证据。
- **静态检查。** 同一 Ruff 可执行文件用 `--isolated --statistics` 对比 Git 基线与当前代码，诊断从 131 项降到 120 项。主要剩余类别为导入排序、嵌套 `with` 和宽泛异常捕获。

完整离线回归使用下列命令。准备临时目录时采用 [README 的 Windows 短路径设置](../../README.md#会话恢复与验证)，为每次运行指定独立目录。

```powershell
uv run --locked --offline python -m pytest -q -rs
```

主要回归入口见 [原生多调用](../../tests/integration/test_multi_tool_calls.py)、[Context](../../tests/unit/test_context_manager.py)、[ActionJournal](../../tests/fault_injection/test_action_journal.py)、[Checkpoint](../../tests/fault_injection/test_checkpoint.py)、[公开 API](../../tests/regression/test_public_api_contract.py)、[Viewer](../../tests/unit/test_trace_web.py) 和 [BenchmarkEvaluator](../../tests/regression/test_evaluator.py)。

## 2026-12-06 首轮验收发现的问题

| 复现条件 | 实际影响 |
| --- | --- |
| Windows 默认临时目录下连续保存会话 | 首次全量回归的三项评测触发 `Path.replace` 的 `WinError 5`。独立短路径的完整回归通过，具体文件锁来源仍待确认。 |
| `uv run pytest -q` 直接调用 pytest 入口 | 收集阶段无法导入仓库顶层的 `viewer`、`scripts`。README 使用 `uv run --locked --offline python -m pytest`。 |
| `max_steps=1`，原生回复同轮包含两个有效工具调用 | 两个调用均会进入工具闸口，`tool_steps=2`。步数检查发生在轮次边界。 |
| 将 Context 总预算设为 50，受保护段能放入预算 | 各段达到下限后停止压缩，复现场景的 Prompt 仍为 1089 字符。 |
| 从读过文件的会话恢复，同时修改该文件和 `max_steps` | 两版都把恢复状态定为 `partial-stale`，并记录 `max_steps` 不一致。循环仍向 FakeModel 发出请求。复现脚本为 `D:/tmp/page-check/probe-combined-resume.py`。 |
| `run_large_scale_experiments.py --experiment-mode synthetic` 且已有 Provider 凭据 | 入口先运行 Provider 实验，仍可能联网。验收覆盖该脚本的帮助和路径合同，实际离线实验使用独立入口。 |

## 2026-12-07 完整复验

提交 `fdc2580` 修复了三项功能问题，并修正了测试入口导入和跨平台 Shell 引号规则。提交只包含本次缺陷修复及回归用例。

| 缺陷 | 复验结果 |
| --- | --- |
| 同轮多工具调用超过 `max_steps` | 执行前逐次判断预算。超额调用以原 ID 返回拒绝结果并记录 Trace。回归确认预算外文件未创建，原生收尾请求仍保持调用和结果配对。 |
| 文件过期掩盖运行身份不一致 | 两种情况同时存在时先拒绝恢复，并保留两种诊断。故障注入后连续重启两次都没有发出模型请求。恢复原配置后，可按 `partial-stale` 继续。 |
| Memory 消融在准备后切换开关 | 从会话初始化起固定分组配置，命中率只统计正确且无需重读的样本。FakeModel 开关两组均答对 12/12，分别重读 0 次和 12 次。 |
| `pytest` 入口无法导入仓库顶层模块 | 直接运行 `uv run --locked --offline pytest` 可收集并执行完整测试。 |
| POSIX 脱敏测试使用 Windows 命令行引号 | 按平台构建测试命令，Windows 和 Ubuntu 都通过实际 Shell 输出脱敏的断言。 |

- Windows / Python 3.13.14 完整回归 **273 通过、2 跳过**。Ubuntu 22.04（WSL）/ Python 3.10.12 完整回归 **275 通过**，包含 Windows 跳过的两项符号链接测试。用仅含修复提交的快照在 Ubuntu 上复跑，也是 **275 通过**。
- Windows Python 3.12、3.13 和 Ubuntu Python 3.10 均从本次重新构建的 wheel 导入并完成一次工具调用和最终回复。
- DeepSeek 原生和文本工具协议各跑一条只读任务，均读取并准确返回样本。CLI 单次与交互、本地 Ollama HTTP 桩、Viewer 的新旧 Trace 读取均通过。OpenAI、Anthropic 和真实 Ollama 的覆盖仍为离线适配器测试。
- 固定 Harness 基准达到 13/13。FakeModel 恢复演示中盲恢复和防护恢复分别通过 3/3。重新生成的评测文件在 `D:/tmp/page-check/verify-eval/after-fix/`，未覆盖历史归档。JUnit 记录在 `D:/tmp/page-check/verify-2026-12-07/final/`。

