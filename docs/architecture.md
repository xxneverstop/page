# Page 源码导览

从 [AgentLoop.run](../page/core/agent_loop.py) 开始读。一次 `Page.ask()` 对应一个运行目录，循环的分支、预算和停止条件都在该方法中。

```text
CLI 或 Python 调用方
  → Page.ask()
    → AgentLoop.run()
      → ContextManager.build()     组装本轮 Prompt
      → ModelClient.complete()    返回文本或结构化回复
      → Page.parse_model_response()
        ├─ retry → 将提示写入会话 → 下一轮
        ├─ tool  → ToolExecutor.execute() → 回填结果 → 下一轮
        └─ final → 保存 Checkpoint 和报告 → 返回回答
```

## 模块职责

| 位置 | 阅读入口与职责 |
| --- | --- |
| [`page/cli.py`](../page/cli.py) | `build_agent` 从参数和环境构建工作区、Provider、SessionStore 和 Page。一次性请求与交互请求共用 `ask`。 |
| [`page/core/runtime.py`](../page/core/runtime.py) | `Page` 装配组件、持有会话，并提供 `ask`、恢复和直接调用工具的入口。 |
| [`page/core/agent_loop.py`](../page/core/agent_loop.py) · [`task_state.py`](../page/core/task_state.py) | 循环协调请求、结果和停止分支。TaskState 保存本次运行的计数、状态和当前检查点引用。 |
| [`page/core/providers/`](../page/core/providers/) | `clients.py` 适配各后端，`tool_calling.py` 定义原生调用、结果及回复，`text_protocol.py` 处理标签内的文本协议。 |
| [`page/core/context/`](../page/core/context/) | `prompt_prefix.py` 负责稳定前缀，`manager.py` 选择、渲染并裁剪各段，`memory.py` 管理会话记忆，`durable_memory.py` 保存和检索跨会话 Markdown 笔记。 |
| [`page/core/tools/`](../page/core/tools/) | `registry.py` 定义工具和参数，`tool_executor.py` 处理执行前校验、审批、执行和结果记账。 |
| [`page/core/durability/`](../page/core/durability/) · [`recovery/`](../page/core/recovery/) | SessionStore 保存会话，ActionJournal 跟踪写入及 Shell 副作用，Checkpoint 描述任务进展并核对恢复条件。 |
| [`page/core/observability/`](../page/core/observability/) · [`viewer/`](../viewer/) | `trace.py` 构建事件关联字段，RunStore 保存运行状态、Trace 和报告。Viewer 读取新旧工件生成检查视图。 |
| [`page/evaluation/`](../page/evaluation/) · [`scripts/`](../scripts/) | BenchmarkEvaluator 准备任务工作区、驱动 Page 并运行独立 Verifier。`artifact_metrics.py` 汇总落盘工件，`recovery_ablation.py` 准备并执行单次恢复消融。脚本提供演示与评测入口。 |

## 一轮模型与工具交互

1. 循环记录用户请求，创建本次运行目录和 TaskState，再复核恢复状态。Runtime 身份不匹配时保留原检查点并结束运行，即使同时发现关键文件过期。
2. 循环先记录本轮尝试，再构建 Prompt 和请求模型。重试与构建 Context 时提前停止的轮次也记为尝试。每个工具调用进入执行器前核对剩余步数。同一批次中超额的调用会收到拒绝结果。工具槽用完后给模型一次总结机会。
3. 原生协议的调用按回复顺序处理，每个结果都保留关联 ID。不能执行的调用也有错误结果。文本协议将反馈写入会话历史，原生协议还把工具结果写入续接状态。
4. 工具批次结束后更新检查点。最终回答和停止分支都记录 `run_finished` 及报告。需要区分工具请求与实际执行时，按 Trace 的 `tool_call_id` 核对。

## Session、Memory 和 Prompt

`Page._build_prompt_and_metadata` 刷新前缀，重新检查恢复状态，并使过期摘要失效。ContextManager 随后读取历史、记忆与恢复信息。Journal 的全量对账在 Page 装配时运行，单条动作在工具执行前对账。

上下文预算按字符计。恢复信息和当前请求是受保护段。超预算时依次裁剪相关记忆、历史、工作记忆和前缀，分段下限可能使最终长度仍超过目标。过期读取依赖工具结果携带的文件版本判断。原生协议续接时，Provider 可能发送工具结果和续接标识，所以实际请求以详细 Trace 里的 HTTP 请求体为准。

## Journal、Checkpoint 和恢复

ToolExecutor 比较风险工具执行前后的工作区快照，据此记录实际副作用。ActionJournal 记录工具动作及目标文件的执行前、预期和实际文件哈希，恢复时据此判断跳过、重试或人工复核。Checkpoint 记录当时的任务进展、关键文件和运行身份。恢复从保存的 Session 开始，分别复核 Checkpoint 和 Journal。

| 工件 | 来源与用途 |
| --- | --- |
| `.page/sessions/<id>.json` | 跨运行保存历史、记忆、原生续接、Checkpoint 和 Journal。 |
| `.page/runs/<id>/task_state.json` | 单次运行的状态快照。 |
| `.page/runs/<id>/trace.jsonl` | 按顺序追加的执行事件，供 Viewer 和命令行 Trace 工具读取。 |
| `.page/runs/<id>/report.json` | 单次运行的汇总。评测成功由独立 Verifier 判定。 |

字段和关联细节见 [Trace 格式](../TRACE_FORMAT.md)。本轮迁移与实测证据见 [代码规整与回归记录](plans/2026-12-06-01-code-organization.md)。
