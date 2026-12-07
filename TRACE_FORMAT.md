# Page Trace Format

Page 在 `.page/runs/<run_id>/` 中保存 `task_state.json` 状态快照、`trace.jsonl` 事件流和运行收尾时生成的 `report.json`。恢复依据保存在 `.page/sessions/<session_id>.json`，包括历史、原生工具续接信息、Action Journal 和 Checkpoint。

## Trace schema

新事件使用 `trace_schema: "page-trace-v2"` 和 `trace_version: 2`。运行时按事件类型写入以下字段。

| 字段 | 含义 |
| --- | --- |
| `event` | 事件类型，例如 `iteration_started`、`model_requested` 或 `tool_executed` |
| `event_id` | Run 内稳定的事件标识 |
| `event_seq` | JSONL 追加顺序，从 1 开始 |
| `run_id` | 当前运行标识 |
| `task_id` | 当前任务标识 |
| `session_id` | 当前会话标识 |
| `created_at` | 事件创建时间 |
| `iteration` | Agent Loop 轮次序号 |
| `iteration_id` | 轮次稳定标识 |
| `model_request_id` | 逻辑模型请求标识 |
| `tool_call_id` | 工具调用生命周期标识 |

旧 Trace 可能只记录 `event` 和 `created_at`。查看器会参考已有字段和事件顺序补齐关联 ID。推导出的轮次标为 `iteration_source: "viewer_inferred"`，工具和模型也在相应的来源字段里区分运行时记录和 Viewer 推导。

## 事件链路

包含工具调用的一轮通常按以下顺序落盘。

```text
iteration_started
  → prompt_built
  → prompt_rendered       详细采集时出现
  → model_requested
  → model_http_*          Provider 支持且开启详细采集时出现
  → model_extracted       详细采集时出现
  → model_parsed
  → tool_requested        模型选择工具时出现
  → tool_stage            详细采集中的校验、审批和执行阶段
  → tool_executed         工具结果、拒绝或跳过反馈
  → checkpoint_created
  → iteration_finished
```

最终回答会在 `model_parsed(kind="final")`、`iteration_finished(outcome="final")` 和 `run_finished` 中形成可互相核对的证据。正常停止和已处理的失败会记录 `run_finished` 及对应的 `stop_reason`。进程中断时，已有事件可能只覆盖运行的一部分。

## 关联规则

- 一个 `iteration_id` 对应一次 Agent Loop 轮次。`iteration_started` 和 `iteration_finished` 标记轮次边界。
- 一个 `model_request_id` 对应一次逻辑模型请求。HTTP 重试保留相同的 `model_request_id`，由 `attempt` 区分具体网络尝试。逻辑调用统计不会把 HTTP 重试重复计为新轮次。
- 同一次工具调用的 `tool_requested`、可选的 `tool_stage` 和 `tool_executed` 共用 `tool_call_id`。有 Provider 调用 ID 时沿用该值。缺少 ID 时按轮次和调用位置生成本地 ID。查看器可按轮次补齐工具事件缺失的模型请求关联。
- 原生调用按回复顺序处理。一次用户请求最多允许 `--max-steps` 个调用进入工具执行器。超额调用仍写入 `tool_executed` 并回填拒绝结果，使用 `tool_status: "rejected"` 和 `tool_error_code: "tool_step_limit"`。结构无效或响应截断的调用使用 `invalid_tool_call`。
- `iteration_finished.outcome` 记录轮次结束原因：`tool`、`final`、`retry`、`stopped`、`model_failed`、`context_failed` 或 `finalization_tool_rejected`。工具执行失败不会被后续通用的 `tool` outcome 覆盖为成功。
- `checkpoint_created`、Action Journal 字段和恢复事件用于解释动作的持久化状态。Trace 记录提供观测证据，恢复决策继续以持久化状态和 Agent Core 安全规则为准。
- 每轮 `prompt_metadata` 中的 `history_tool_call_ids`、`history_tool_results` 和 `history_messages` 用于核对会话历史里的工具反馈。查看当轮实际发送的内容时，以已采集的 HTTP 请求体为准。

## 采集级别与脱敏

基础采集保留状态、统计和关联字段。`tool_executed` 包含参数和结果预览。启用 `python -m page --trace-detail` 后，Trace 还包含本地 Prompt、`tool_requested` 参数、模型提取内容、工具阶段及运行时保留的工具结果。支持 HTTP 追踪的 Provider 还会写入 HTTP 请求体和响应体。

`prompt_rendered` 记录的是**本地渲染文本**，并带有 `prompt_source: "local_render"`。原生工具协议可能只把工具结果发给服务端，因此 Provider 实际入参以 `model_http_request.body` 为准，二者不能互相替代。

Runtime 在写入 Trace 和 Report 前按字段及已配置、已识别的凭据值脱敏。HTTP Trace 采集正文，省略请求头。详细工件可能包含任务输入、源码和工具结果。

## 统计口径

- 逻辑模型调用按 `model_request_id` 去重。HTTP 重试仍属于同一次逻辑调用。
- HTTP 尝试以实际发送为单位：`model_http_request` 开启一次尝试，`model_http_response` 和 `model_http_error` 是同一尝试的结果。只有响应而缺少请求的旧日志会按一次已确认尝试计入，并标记数据来源。
- `stats.tool_executed` 统计具有反馈事件 `tool_executed` 的调用，其中包含拒绝和跳过。实际执行情况见 `tools[].execution`，`partial_success` 计入失败统计。
- Token 只统计带数字字段的实际 usage。`status` 为 `complete`（所有逻辑调用都有完整 usage）、`partial`（只有部分调用有 usage，或只有 Report 的最后一次请求记录）或 `unknown`。`scope` 为 `run` 或 `last_request`。缺少实际 usage 的缓存元数据不计为已知 Token。
- Agent 的最终回答（`iteration_finished(outcome="final")` 或 `report.final_answer`）不等于独立 Verifier 通过。普通 CLI 运行没有 Verifier 后续阶段，Viewer 显示为未知。

## Inspection model

Viewer 的 `GET /api/runs/<run_id>/inspection` 将多个工件归一为 `page-inspection-v2`。

- `run` 保存状态、身份、时间、模型和停止原因，并标注 `status_source` 与 `duration_source`。
- `stats` 保存轮次、逻辑模型调用、HTTP 发送、工具状态分布、Checkpoint、上下文和用量统计。
- `iterations` 保存每轮的事件 ID、模型请求 ID、工具调用 ID、状态和最后判定。轮次状态与单个工具执行结果分开表示。
- `contexts` 每轮只保留一个合并快照（`prompt_built` 元数据 + `prompt_rendered` 正文）。相邻轮次的 `diff` 由服务端计算；任意两个快照的对比由 Viewer 在浏览器内计算。
- `models` 保存逻辑模型请求及其 HTTP 尝试生命周期。请求、响应和错误通过 `event_id` 关联，正文只保留在 `raw` 中一次。
- `tools` 保存工具生命周期、执行语义（`executed` / `rejected` / `skipped` / `requested`）、安全状态和工作区变化，正文通过事件 ID 引用。
- `recovery` 保存恢复事件、Journal 和 Checkpoint 引用。
- `evaluation` 只映射已有报告中的 Verifier、Evaluation 和 Metrics 字段。
- `raw` 保存有界的归一化事件集合，并标出 `truncated` 和 `skipped`。

`diff.source` 区分 `metadata`（运行时记录的结构化差异）、`text`（Viewer 根据两份 Prompt 计算的文本差异）以及组合。`text_truncated` 表示文本差异超过 240 行被截断。结构化差异和文本差异都不是 Harness 决策记录；Harness 决策以 `model_parsed`、`recovery_reconciled` 等原始事件为准。

Inspection 快照最多读取 12,000 条记录和 32 MiB。损坏或超大记录会被跳过并计入 `skipped`，后续有效事件仍可读取；单条记录超过丢弃上限时 `truncated` 为真。服务端按三个工件的 mtime/size 缓存已构建结果，工件未变化时不重复解析。

该接口只读。Viewer 不写回 Task、Session、Journal 或 Checkpoint。
