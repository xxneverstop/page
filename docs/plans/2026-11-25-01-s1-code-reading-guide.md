# S1 代码阅读指南：一次 ask 的执行链路与全貌

> 日期：2026-11-26
> 适用：S1（真实 Coding Agent 正常链路与 Tool Calling 验收）。
> 目标：2~3 小时建立准确全貌；读完后能用 Viewer 和 trace 复述一次运行，并从任意一条事件反查到代码。
> 方法：先看全貌，再用 Viewer + 一条真实 trace 对照，最后只读 6 段关键代码。不要通读 `page/core/`。
> 行号会随改动漂移，定位以函数名和代码片段为准。

## 0. 一页全貌

### 0.1 先记住五个事实

1. 一次 `ask()` = 一个 run = 一次 `AgentLoop.run`。本次运行的全部证据落在 `.page/runs/<run_id>/`。
2. 每轮固定四步：组 prompt → 调模型 → 把输出解析成 `tool / final / retry` → 执行工具或收尾。
3. 两条预算互相独立：`tool_steps` 数“真正执行的工具”，默认 6；`attempts` 数“模型调用轮”，包含 retry 和畸形输出，上限是 `max(max_steps * 3, max_steps + 4)`。
4. 工具槽用完后还有一次 finalization 轮：明确告诉模型“只许总结，不许调工具”。这一轮再请求工具会被拒绝并停机。
5. 三种状态不要混：session 是跨 run、可恢复的现场；TaskState 是本次 run 的状态机；trace 是只追加的事件流。session 存在 `.page/sessions/`，run 工件存在 `.page/runs/`。

### 0.2 分层

```text
CLI（cli.main / build_agent）
  │ 装配 workspace、model、session store
  ▼
Page（runtime.py）── 持有 tools、ToolExecutor、ActionJournal、ContextManager、RunStore
  │ ask()
  ▼
AgentLoop.run ── 唯一的控制循环
  ├─ ContextManager.build        组 prompt
  ├─ ModelClient.complete        发请求
  ├─ parse_model_response        解析动作
  └─ ToolExecutor.execute        执行工具（含校验、审批、记账）
       │
       ▼
SessionStore（.page/sessions）  +  RunStore（.page/runs）
```

Viewer 不在运行链路上：它只读 `.page/runs/`，不会改变 Agent 的决策。读代码时用它看“运行时实际记录了什么”。

### 0.3 主调用链（按执行顺序）

| # | 位置 | 做什么 |
| --- | --- | --- |
| 1 | `cli.py:280` `build_agent` | 建 `WorkspaceContext`、加载 `.env`、建 `SessionStore` 和模型客户端；新会话走 `Page(...)`，恢复走 `Page.from_session(...)` |
| 2 | `runtime.py:57` `Page.__init__` | 按依赖顺序装配 memory、tools、ToolExecutor、ActionJournal、prefix、ContextManager；构造期就计算恢复状态并保存 session |
| 3 | `runtime.py:654` `Page.ask` | 延迟导入并调用 `AgentLoop(self).run(user_message)` |
| 4 | `agent_loop.py:17` `AgentLoop.run` | 写 user history、建 `TaskState`、建 run 目录、写 `run_started` |
| 5 | `agent_loop.py:73` | 主循环条件：`attempts < max_attempts` 且（工具槽未满 或 还没收尾过） |
| 6 | `runtime.py:421` `_build_prompt_and_metadata` | 依次：`refresh_prefix` → `evaluate_resume_state` → `reconcile_all` → `ContextManager.build` |
| 7 | `context/manager.py:86` `build` | 分段拼 prompt，处理预算、压缩和受保护段 |
| 8 | `runtime.py:282` `model_request_kwargs` | 只有 native 协议才传 `tools / observations / continuation` |
| 9 | `providers/clients.py:276/465` `complete` | 发 HTTP；对 5xx 和网络错误最多重试 3 次；提取文本、工具调用和 usage |
| 10 | `runtime.py:292` `accept_model_response` | 保存新的 continuation，并清空 observations |
| 11 | `runtime.py:858` `parse_model_response` | 把响应归一化成 `tool / final / retry` |
| 12 | `runtime.py:659` `execute_tool` → `tool_executor.py:47` `execute` | 工具总闸口：白名单→journal→校验→查重→审批→快照→执行→记账 |
| 13 | `agent_loop.py:323-365` | 工具结果写 history、native observation、task_state、trace，并为每一步建 checkpoint |
| 14 | `agent_loop.py:376-405` | final：写回答、清 native 状态、沉淀记忆、建 checkpoint、写 report |
| 15 | `observability/run_store.py` | `task_state.json`、`trace.jsonl`、`report.json` 落盘 |

## 1. 用一条 trace + Viewer 对照代码

### 1.1 启动 Viewer

在窗口 B 启动本机只读查看器：

```powershell
Set-Location D:\workspace\page
uv run --locked python viewer/server.py
```

浏览器打开 `http://127.0.0.1:8765/`。默认读取本仓库的 `.page/runs/`；查看其他工作区或归档时传 `--runs-dir 'D:/path/to/runs'`，改端口用 `--port`。左侧选择运行，顶部“实时跟随”保持开启，Page 产生新事件时页面会自动刷新。

Viewer 把 `trace.jsonl`、`task_state.json`、`report.json` 合并成只读的 `page-inspection-v2`。缺字段时显示“未知”，不会替运行时补值；旧日志缺少关联 ID 时标记“Viewer 推导”。Trace 最多读取 12,000 条或 32 MiB，超出会截断并提示。各视图的完整说明见 [viewer/README.md](../../viewer/README.md)。

### 1.2 跑一条受控任务

建议直接在仓库里跑一次受控任务，并开启详细采集：

```powershell
uv run --locked page --approval never --trace-detail --max-steps 2
```

输入这句话，能在一轮里看到“两个工具 + 一次收尾”：

```text
先读取 README.md 前 20 行，再读取 page/cli.py 前 20 行，最后用两句话总结。
```

如果模型提前给出 final，重发一次，或把“先读 A，再读 B，最后总结”写得更明确。

### 1.3 第一遍：用 Viewer 走完整链路（约 10 分钟）

按下面顺序点，不要一开始就钻进原始 JSON：

| 步骤 | 打开 | 看什么 | 对应代码 |
| --- | --- | --- | --- |
| 1 | 左侧运行列表 | 选刚跑的 run，确认状态、模型、耗时 | `task_state.json` / `report.json` |
| 2 | 概览 | 原始请求、最终回答、证据覆盖、关键里程碑、执行摘要；最终回答不等于独立验收 | `run_started` / `run_finished` |
| 3 | 执行 | 按 iteration 展开，确认每轮 outcome 和事件顺序 | `AgentLoop.run` |
| 4 | 上下文 | 选两个快照（默认最后两个），看各 Section 原始/保留/预算，展开本地渲染 Prompt | `ContextManager.build` |
| 5 | 模型 | 每个逻辑请求的 `Context → Provider → HTTP → Adapter → Decision` 管线 | `complete` / `parse_model_response` |
| 6 | 工具 | 按状态过滤，点卡片看参数、阶段、结果、受影响路径 | `ToolExecutor.execute` |
| 7 | 恢复 | 恢复决策、Checkpoint、Action Journal | `evaluate_resume_state` / `reconcile_all` |
| 8 | 原始 Trace | 搜索 `tool_executed` 或某个 call_id，核对全部原始字段 | `emit_trace` |

右侧 Evidence 抽屉是“源码字段对照器”。点事件、模型请求、工具卡片或上下文卡片，会显示关联身份、实际输入、判断、结果和全部原始字段。读代码时把抽屉当第二屏。

### 1.4 事件与 Viewer 位置对照

| 事件 | 写入位置 | Viewer 里在哪看 | 重点看什么 |
| --- | --- | --- | --- |
| `run_started` | `agent_loop.py:30` | 概览 → 用户任务；原始 Trace | run_id、task_id、用户请求 |
| `recovery_reconciled` | `agent_loop.py:39` | 恢复 → 恢复决策 | 本轮结论 `continue / refuse` |
| `iteration_started` | `agent_loop.py:82` | 执行 → 轮次卡片 | attempt 与 tool_steps 的当前值 |
| `prompt_built` | `agent_loop.py:140` | 上下文 → Context 组成；原始 Trace | 分段长度、预算、resume_status |
| `prompt_rendered` | `agent_loop.py:150`（仅详细） | 上下文 → 展开“本地渲染 Prompt”；Evidence | 完整 prompt 和各分段正文 |
| `checkpoint_created` | `agent_loop.py:162/173/191/243/355/383/417` | 恢复 → 恢复相关事件 | trigger 决定为什么建检查点 |
| `model_requested` | `agent_loop.py:202` | 模型 → 逻辑请求卡片 | 这是第几次模型请求 |
| `model_http_request` / `model_http_response` | `providers/clients.py:26` `_trace_http`（仅详细） | 模型 → 点卡片 → Evidence 的“HTTP 发送” | 实际发出去的 body 和原始响应 |
| `model_extracted` | `agent_loop.py:262`（仅详细） | 模型 → Evidence 的“Adapter 提取” | 适配器提取后的文本和 tool_calls |
| `model_parsed` | `agent_loop.py:280` | 模型卡片标题与 Decision；Evidence | `kind` 与工具名，决定下一步走哪条分支 |
| `tool_requested` | `agent_loop.py:307` | 工具 → 卡片“仅请求”；Evidence | 模型“想”调什么，不代表已经执行 |
| `tool_stage` | `tool_executor.py:135/178/185/208`（仅详细） | 工具 → Evidence 的“安全与执行阶段” | 校验、审批、执行阶段 |
| `tool_executed` | `agent_loop.py:341` | 工具 → 卡片状态；Evidence | 结果、`tool_status`、`affected_paths` |
| `iteration_finished` | `agent_loop.py:53` | 执行 → 轮次卡片 outcome | tool / retry / final / stopped |
| `run_finished` | `agent_loop.py:250/394/426` | 概览 → 停止原因/最终回答；评测 → 运行指标 | status、stop_reason、最终回答 |

基础 trace 只保留摘要；`--trace-detail` 才会写入正文。Viewer 的基础模式同样只能展示已采集的字段，旧日志不会补出没有采集的正文。两者都不采集 HTTP 请求头。

## 2. 六段必读代码

### Stop 1｜入口与装配（约 20 分钟）

打开：[cli.py](../../page/cli.py) 的 `main:428`、`build_agent:280`；[runtime.py](../../page/core/runtime.py) 的 `Page.__init__:57`、`Page.ask:654`。

- `build_agent` 把命令行参数翻译成对象：workspace、`.env`、SessionStore、模型客户端。`--resume` 走 `from_session`，否则新建。
- `Page.__init__` 的装配顺序不是随意的：`RunStore:106` → session 默认结构 `:107` → `LayeredMemory:115` → `tools/executor:120` → `ActionJournal:122` → `prefix:123` → `ContextManager:125` → `evaluate_resume_state:126` → `reconcile_all:127` → `session_store.save:128`。
- **构造期已经产生副作用**：过期文件摘要可能被清理、`recovery_decision` 已经算出、session 已经落盘。第一次请求看到的状态，在 `ask()` 之前就定了。
- `ask()` 只有一行，是刻意的解耦：装配和运行分成两段，避免循环依赖。

**Viewer 对照**：概览页的“用户任务 / 停止原因 / 执行摘要”来自构造后的 session 与 run 工件，不展示构造过程。要看构造期的结论，打开恢复页的“恢复决策”，以及第一轮上下文快照里的 `recovery_decision`；用 `--resume` 启动时先确认 `resume_status`。

自检：构造 `Page` 时，哪些判定或写入会直接影响第一次 prompt？

### Stop 2｜控制循环（约 50 分钟）

打开：[agent_loop.py](../../page/core/agent_loop.py) 的 `AgentLoop.run:17`，分四段读：

1. `21-43`：写 user history、建 `TaskState`、开 run 目录、写起始事件。
2. `45-86`：两条预算、循环条件、finalization 判定。
3. `87-291`：组 prompt、按恢复状态建 checkpoint、调模型、解析输出。
4. `293-437`：`tool` / `retry` / `final` 三条分支，以及循环外的停机处理。

| 代码 | 决策 | 影响 |
| --- | --- | --- |
| `:73` | `tool_steps < max_steps or not finalization_attempted` | 工具槽用完后仍允许一次收尾请求 |
| `:75` | `finalizing = tool_steps >= max_steps` | 收尾轮只给一次 |
| `:90-102` | 收尾提示追加进 prompt | 模型被要求只总结、不调工具 |
| `:162/:173` | 恢复异常时建 checkpoint | 写入当前 runtime identity |
| `:191` | 上下文发生压缩时建 checkpoint | 保留“当时为什么压缩”的证据 |
| `:223` | `model_client.complete(...)` | 唯一的模型出口，异常在这里转成 `model_error` |
| `:279` | `parse_model_response` | 决定本轮走 tool / retry / final |
| `:294-296` | 收尾轮请求工具 → 拒绝并 `break` | 最终落到 step limit 停机 |
| `:298` | `tool_steps += 1` | 只统计真正进入执行的工具 |
| `:303` | `call_id` 兜底 | text 协议无服务端 id；native 必须用 Provider 返回的 id |
| `:319` | `agent.execute_tool(...)` | 进入工具闸口 |
| `:355` | 每个工具后 `create_checkpoint` | checkpoint 会写当前 runtime identity |
| `:368-374` | retry 只写 assistant 历史 | 消耗 attempt，不消耗工具槽 |
| `:376-405` | final 正常收尾 | 清 native 状态，写 report |
| `:407-412` | 循环退出后选 stop_reason | `retry_limit_reached` 或 `step_limit_reached` |

注意：CLI 帮助把 `--max-steps` 写成“Maximum tool/model iterations”，但代码把它当**工具预算**用；模型轮数另有 `max_attempts`。以代码为准。

**Viewer 对照**：执行页的一轮一张卡片就是 `AgentLoop.run` 的一次循环。展开后事件顺序应为 `iteration_started → prompt_built → model_requested → model_parsed → tool_requested/tool_executed → iteration_finished`；最新一轮默认展开。卡片标题和状态直接显示 outcome，可与 `stop_reason`、`tool_steps` 对上。模型页按“逻辑请求”聚合，HTTP 重试不会单独算一轮。

自检：

1. `max_steps=6` 时，为什么仍可能出现第 7 次模型请求？
2. 一次成功的 `run_shell` 后，下一轮一定是 finalization 吗？取决于什么？
3. 模型一次返回两个原生工具调用，这一轮发生什么？

### Stop 3｜工具闸口（约 40 分钟）

打开：[tool_executor.py](../../page/core/tools/tool_executor.py) 的 `ToolExecutor.execute:47`，以及 [runtime.py](../../page/core/runtime.py) 的 `repeated_tool_call:685`。

执行顺序就是安全边界，按行号读：

| 顺序 | 代码 | 作用 |
| --- | --- | --- |
| 1 | `:51` | allowlist：不在白名单直接拒绝 |
| 2 | `:62` | 未知工具拒绝 |
| 3 | `:76-77` | 只有 `write_file / patch_file / run_shell` 进 journal，且 `preflight` 刻意放在参数校验之前 |
| 4 | `:78-95` | preflight 判 `skip`：动作已应用，跳过执行 |
| 5 | `:96-113` | preflight 判 `manual-review`：拒绝，要求人工复核 |
| 6 | `:116-132` | 参数校验；失败时附示例 |
| 7 | `:137-173` | 重复调用检查；重复 `read_file` 返回 history 旧正文 |
| 8 | `:175-200` | risky 工具审批；拒绝则不执行 |
| 9 | `:202-204` | 工作区快照 + journal `begin` |
| 10 | `:209-226` | 执行、再快照、diff、解析 shell 退出码、journal `finish` |
| 11 | `:227-250` | 更新 memory、补 metadata、写过程笔记 |
| 12 | `:251-279` | 异常路径同样快照，按工作区是否变化标 `partial_success` 或 `error` |

两个容易读错的点：

- 重复 `read_file` 返回的正文来自 **history 的旧内容**，但 `source_hash` 是 **现在** 算的（`:151`）。文件期间被改过时，正文和 hash 描述的不是同一版本。
- `Page.run_tool:664` 只是兼容包装；控制循环实际调用的是 `Page.execute_tool:659` → `ToolExecutor.execute`，不要顺着 `run_tool` 读。

**Viewer 对照**：工具页的状态过滤与 `execute` 的返回分支一一对应：`ok / error / rejected / skipped / partial_success / unknown`。`skipped` 包含恢复跳过和 `cached_read`，`rejected` 包含白名单、manual-review、参数校验、重复调用和审批拒绝。点卡片后，Evidence 依次展示调用身份、执行状态、模型原始参数、安全/执行阶段、结果、受影响路径和 Diff 摘要。

自检：

1. 什么条件下会返回 `cached verified read`？
2. 为什么 `preflight` 要放在参数校验之前？
3. `run_shell` 退出码非零但工作区有变化时，`tool_status` 是什么？

### Stop 4｜Prompt 与上下文（约 35 分钟）

打开：[manager.py](../../page/core/context/manager.py) 的 `build:86`、`_render_history_section:327`、`_compressed_history_entries:391`、`_history_read_is_stale:441`；以及 [runtime.py](../../page/core/runtime.py) 的 `_build_prompt_and_metadata:421`。

每轮组 prompt 前固定做四步：

1. `refresh_prefix()`：工作区指纹变化时才重建稳定前缀。
2. `evaluate_resume_state()`：清理过期摘要，重算恢复状态。
3. `action_journal.reconcile_all()`：逐条对账，聚合出 `continue / refuse`。
4. `ContextManager.build()`：真正拼文本。

分段与预算：

| 分段 | 预算 | 处理 |
| --- | --- | --- |
| `prefix` | 3600 | 身份、规则、工具签名、工作区事实；稳定但可压缩 |
| `recovery_context` | 受保护 | checkpoint 与 recovery 文本，不裁剪 |
| `memory` | 1600 | 工作记忆 |
| `relevant_memory` | 1200 | 最多 3 条相关笔记，最先被压缩 |
| `history` | 5200 | 最近 6 条保原文；更早的折叠、复用摘要 |
| `current_request` | 受保护 | 本轮用户请求，不裁剪 |

总预算默认 12000。超预算时按 `relevant_memory → history → memory → prefix` 压缩，每段有下限；受保护段本身超预算会抛 `ProtectedContextOverflow`，循环在 `agent_loop.py:112-139` 直接停机并写 checkpoint。

history 的两个细节：

- 最近 6 条保留较完整内容，更早的 `read_file` 只保留一份，并优先复用文件摘要。
- 过期过滤依赖 `read_file` 结果里的 `metadata.source_hash`；缺失时一律视为有效（`:447-449`），所以缓存读取和旧会话历史可能绕过过滤。

**Viewer 对照**：上下文页每轮只保留一个合并快照（`prompt_built` + `prompt_rendered`）。选任意两个快照，左侧看 Section 的原始/保留/预算，右侧看 Context Diff；结构化差异来自运行时 metadata，Prompt 文本 Diff 由 Viewer 计算，不能当作 Harness 决策证据。Evidence 里的 `history_tool_call_ids` 可确认上一轮工具反馈是否真的进入本轮 Context。

自检：

1. 旧读取内容还能通过哪些路径进入 prompt？
2. 为什么缓存读取的 `source_hash` 可能让下一轮过滤失效？

### Stop 5｜模型协议与解析（约 35 分钟）

打开：[runtime.py](../../page/core/runtime.py) 的 `model_request_kwargs:282`、`accept_model_response:292`、`record_native_tool_observation:301`、`parse:807`、`parse_model_response:858`；[clients.py](../../page/core/providers/clients.py) 的 `complete:276/465`；[tool_calling.py](../../page/core/providers/tool_calling.py)。

- **text 协议**：发送完整 prompt 字符串；回复用 `<tool>{JSON}</tool>`、XML 风格 `<tool ...>` 或 `<final>...</final>` 表达。解析规则在 `parse:807-856`。
- **native 协议**：额外传 `tools / observations / continuation`。
  - OpenAI 路径：有 observations 时，`input` 只发 `function_call_output`，并带 `previous_response_id` 续接（`clients.py:313-334`）。
  - Anthropic 路径：从 continuation 的 messages 继续，把 observations 包成 `tool_result` 追加（`clients.py:483-505`）。
- `accept_model_response:292-299` 会重设 continuation 并清空 observations；`record_native_tool_observation:301-315` 当前是**替换列表**，因为一轮只有一个工具调用。
- native 解析：0 个调用且有文本 → 走文本解析；1 个 → `tool`；多于 1 个 → `retry`；缺 name 或 call_id → `retry`。

**Viewer 对照**：模型页的一张卡片对应一次逻辑请求，卡片上的 `Context → Provider → HTTP → Adapter → Decision` 管线分别对应 `prompt_rendered / model_requested / model_http_* / model_extracted / model_parsed`。点卡片后先看“本地渲染 Prompt”，再看“HTTP 发送”的实际请求体；native 续接时两者可能不同，以 HTTP 请求体为准。

自检：

1. 一轮 N 个原生调用，结果按什么顺序传给 Provider？
2. 第 k 个调用失败时，另外 N-1 个结果是否仍要返回？
3. 谁保证每个 call_id 有且只有一个结果？

### Stop 6｜持久化与恢复（约 25 分钟，先建立边界即可）

打开：[observability/run_store.py](../../page/core/observability/run_store.py)；[recovery/checkpoint.py](../../page/core/recovery/checkpoint.py) 的 `evaluate_resume_state:62`、`create_checkpoint:150`；[durability/action_journal.py](../../page/core/durability/action_journal.py) 的 `action_id:80`、`preflight:122`、`begin:141`、`finish:174`、`reconcile_record:190`、`reconcile_all:243`。

- 一次 run 写三个文件：`task_state.json`（当前状态）、`trace.jsonl`（事件流）、`report.json`（最终摘要）。
- 动作身份 `action_id` = session + 工具名 + 归一化参数。同参调用被视为同一动作，这与 S4“新调用是新动作”的语义存在冲突。
- `preflight`：guarded 模式下全局 `refuse` → manual-review；无记录 → execute；有记录则按 `reconcile_record` 的结论 skip / retry / manual-review。
- 恢复状态每轮重算：`no-checkpoint / full-valid / partial-stale / workspace-mismatch / schema-mismatch`。
- `create_checkpoint` 会写入**当前** runtime identity。因此上一轮的 workspace-mismatch，可能在下一轮因为新 checkpoint 而自愈。
- `reconcile_all` 把任一 manual-review 或身份/模式不匹配升级为全局 `refuse`。

**Viewer 对照**：恢复页左侧是本次 `recovery_decision`（决定、恢复状态、原因、已对账/可重试/跳过/人工复核），右侧是 `checkpoint_id` 和 Action Journal JSON，下方是 Recovery / Checkpoint 事件。工具卡片里的 `action_id / action_phase / recovery_action` 是单动作视角，恢复页是全局视角；排查“为什么这个工具被拒绝”时两边对照看。

自检：

1. `refuse` 存在哪个字段？谁写、谁覆盖？
2. 合法后续写入怎样把已完成动作变成 manual-review？

## 3. S1 要盯住的四个行为

这四个现象最容易在正常链路验收时被误判，先把它们和代码位置对上：

| 现象 | 先看代码 | trace / report 里看什么 | Viewer 里怎么核对 |
| --- | --- | --- | --- |
| 连续合法写入被判漂移 | `reconcile_record:190-241`、`action_id:80` | `action_phase`、`recovery_decision`、`action_id` | 工具页筛 `rejected` / `skipped`，点卡片看 `action_phase`、`recovery_action`；恢复页看 `manual_review_actions` |
| 成功 Shell 后误停 | `agent_loop.py:73-102/294-296/407-412` | `tool_steps`、`finalization_requested`、`stop_reason` | 执行页看最后一轮是否有 finalization 事件及 outcome；概览看 `stop_reason`；模型页确认是否 retry |
| 重复读取返回旧内容 | `tool_executor.py:138-164`、`manager.py:441-452` | `deduplicated_read`、`source_hash`、`stale_tool_results_rejected` | 工具页筛 `skipped`，卡片应显示 `cached_read`；Evidence 看 `source_hash`；`stale_tool_results_rejected` 在原始 Trace 的 `prompt_built.prompt_metadata.history` 里 |
| 恢复拒绝被自动解除 | `checkpoint.py:62-112/150-183` | `runtime_identity_mismatch_fields`、`recovery_decision`、`checkpoint_created.trigger` | 恢复页对比各轮 `recovery_decision` 与 `checkpoint_created.trigger`；上下文页对比前后快照的 `recovery_decision` |

## 4. 读完自检

能不看代码回答下面这些，就算建立了 S1 的全貌：

1. 按顺序说出一次 `ask()` 从 CLI 到 `report.json` 的 10 个关键函数。
2. 为什么 `max_steps=6` 时仍可能出现第 7 次模型请求？
3. 工具结果怎样进入下一轮 prompt？native 模式下 observations 起什么作用？
4. 为什么构造 `Page` 就可能改变恢复判定？
5. 哪三个工具会进 action journal？`preflight` 为什么在参数校验之前？
6. 旧 `read_file` 结果在什么条件下会被过滤掉？
7. 每次工具执行后都会建 checkpoint 吗？checkpoint 写了哪些身份字段？
8. 一次原生响应带两个工具调用，当前版本会发生什么？
9. Viewer 里“本地渲染 Prompt”和“HTTP 请求体”为什么可能不同？Context Diff 的哪些部分属于 Harness 记录？

## 5. 明确不用读

S1 主线不需要通读以下内容，遇到问题再定点查：

- `viewer/` 的实现细节（用界面即可；只有要改展示时才读 `trace_model.py` / `app.js`）；
- `page/evaluation/` 与 `scripts/` 的实验编排；
- Provider 的 SSE、usage、缓存细节（知道 `complete` 的输入输出即可）；
- `memory.py` 的检索打分、`security.py` 的脱敏实现；
- 测试 fixture 的完整内容（先跑 `tests/integration/test_run_store.py::test_detailed_trace_shows_model_and_tool_round_trip` 看一条完整链路）。
