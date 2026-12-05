# Page 项目面试准备指南

> 基于简历 6 大核心贡献点的源码阅读路线、调试方案和面试问答准备
> 日期：2026-06-27
> 前置阅读：[[page-overview]]，[[page-langgraph-implementation]]

---

## 目录

1. [总览：6 大贡献点与源码映射](#一总览6-大贡献点与源码映射)
2. [贡献点 1：Agent Harness 架构设计](#二贡献点-1agent-harness-架构设计)
3. [贡献点 2：长上下文治理](#三贡献点-2长上下文治理)
4. [贡献点 3：结构化记忆系统](#四贡献点-3结构化记忆系统)
5. [贡献点 4：任务恢复机制](#五贡献点-4任务恢复机制)
6. [贡献点 5：工具安全与运行治理](#六贡献点-5工具安全与运行治理)
7. [贡献点 6：评测与审计闭环](#七贡献点-6评测与审计闭环)
8. [综合面试问答准备](#八综合面试问答准备)
9. [阿里面试暴露问题补强](#九阿里面试暴露问题补强)

---

## 一、总览：6 大贡献点与源码映射

```
简历贡献点                           核心源码文件                        辅助源码/测试
════════════════════════════════════════════════════════════════════════════════════
1. Agent Harness 架构    → runtime.py (779行) + agent_loop.py (239行)   cli.py, __init__.py
                                                            test_pico.py
2. 长上下文治理           → context_manager.py (509行)                  test_context_manager.py
                                                                        prompt_prefix.py
3. 结构化记忆系统         → features/memory.py (~600行)                  test_memory.py
                                                                        context_manager.py
4. 任务恢复机制           → checkpoint.py (175行)                      test_checkpoint.py
                                                                        agent_loop.py, task_state.py
5. 工具安全与运行治理     → tool_executor.py (160行) + tools.py (283行)  test_tools.py
                            + security.py (100行) + workspace.py         test_tool_executor.py
                                                                        test_safety_invariants.py
6. 评测与审计闭环         → evaluation/evaluator.py + metrics.py        test_evaluator.py
                            + run_store.py + task_state.py               test_metrics.py
                            + benchmarks/coding_tasks.json               scripts/
```

---

## 二、贡献点 1：Agent Harness 架构设计

### 简历原文

> 负责本地代码 agent 的整体设计与开发，统一模型接入、工具执行、会话状态、checkpoint 恢复和运行工件落盘流程，形成可复盘的执行链路；支持 2 类模型后端、7 类工具和 3 类运行工件。

### 2.1 源码阅读路线

**第一遍：理解整体架构（2 小时）**

| 阅读顺序 | 文件 | 重点看什么 | 要能说出来 |
|---|---|---|---|
| 1 | `page/__init__.py` | 公开 API 列表，哪些类/函数被导出 | Page 项目的对外界面是什么 |
| 2 | `page/runtime.py:53-160` | `Page.__init__()` — 组合了哪些子系统 | Agent 由哪些模块装配而成 |
| 3 | `page/runtime.py:500-510` | `Page.ask()` — 顶层入口方法 | 一次用户请求从哪里进入 |
| 4 | `page/agent_loop.py:20-120` | `AgentLoop.run()` — 完整的 while 循环 | ReAct 循环的四个阶段 |
| 5 | `page/cli.py:152-250` | `build_agent()` — 装配链路 | 从 CLI 参数到 Page 对象图的完整路径 |
| 6 | `page/cli.py:106-150` | `_build_model_client()` — Provider 选择 | 2 类模型后端是什么、怎么切换 |

**第二遍：理解数据流（1 小时）**

| 阅读顺序 | 文件 | 重点看什么 |
|---|---|---|
| 7 | `page/task_state.py:1-110` | `TaskState` 状态机 —— 一个 run 的生命周期 |
| 8 | `page/run_store.py:1-85` | 3 类运行工件分别是什么、怎么写入 |
| 9 | `page/session_store.py:1-25` | Session JSON 的结构 |

**第三遍：完整链路追踪（1 小时）**

在 `test_agent_loop.py:test_agent_loop_runs_same_control_flow_as_page_ask` 打 6 个断点，单步跟踪一遍：
1. `build_agent()` 调用处 — 看装配过程
2. `AgentLoop.run()` 入口 — 看初始状态
3. `context_manager.build()` — 看 prompt 组装
4. `model_client.complete()` — 看模型调用
5. `tool_executor.execute()` — 看工具执行
6. `run_finished` — 看审计落盘

### 2.2 应该运行的测试

```bash
# 核心集成测试 — 覆盖完整链路
pytest tests/test_pico.py -v -k "test_ask" --tb=short

# AgentLoop 控制流测试
pytest tests/test_agent_loop.py -v --tb=short

# 公开 API 契约测试
pytest tests/test_public_api_contract.py -v --tb=short
```

### 2.3 应该做的调试

```python
# 在 runtime.py 的 Page.ask() 方法开头加断点
# 观察：self.model_client, self.workspace, self.session, self.tools, self.tool_executor
# 记录：这 7 个属性的类型和用途

# 在 agent_loop.py 的 while 循环条件处加断点
# 观察：task_state.tool_steps, task_state.attempts, max_steps, max_attempts
# 记录：第几轮循环、当前是什么状态

# 在 cli.py 的 build_agent() return 语句处加断点
# 观察：Page 对象的所有初始化参数
# 记录：哪些参数来自 CLI 参数、哪些来自环境变量、哪些是默认值
```

### 2.4 面试回答准备

**Q："Agent Harness 的架构是怎么设计的？"**

> A：分四层。最上层是 CLI 入口层，负责解析参数、选择 Provider、装配 Page 对象图。第二层是 Agent 编排层，Page 类作为中心协调者，组合 ModelClient、Workspace、ToolExecutor、ContextManager、Memory、Checkpoint 等子系统；AgentLoop 类负责纯控制循环。第三层是横切能力层：Tool 层（工具白名单+安全闸口）、Memory 层（三层记忆）、Provider 层（多后端适配）、安全层（脱敏+沙箱）。底层是持久化层：SessionStore、RunStore、Checkpoint，确保每一步可审计、可恢复。
>
> 关键设计决策：用组合而非继承，Page 不继承任何基类；用鸭子类型而非抽象基类定义 ModelClient 接口；控制循环与业务逻辑分离（AgentLoop 只管循环骨架，具体操作委托给 Page 的方法）。

**Q："支持 2 类模型后端、7 类工具和 3 类运行工件——具体是什么？"**

> 2 类后端：OpenAI 兼容 API（包括 DeepSeek、right.codes 等所有 OpenAI 格式的）和 Anthropic API。通过统一的 `complete(prompt, max_tokens) → str` 接口抹平差异。通过 `--provider` 参数运行切换。
>
> 7 类工具：list_files、read_file、search、run_shell、write_file、patch_file、delegate（子 Agent）。其中 list_files、read_file、search、delegate 是 safe；run_shell、write_file、patch_file 是 risky，需要审批。delegate 只在委派深度未耗尽时暴露，且子 Agent 固定为只读。

**Q："3 类运行工件具体是什么？三者有什么区别？"**

每次 `agent.ask()` 调用都会在 `.page/runs/<run_id>/` 下生成三个文件（`run_store.py:26-33`），分别服务于不同的读者和场景。它们的关系可以用一个比喻来理解：task_state 是**体检报告**（最终结果怎么样），trace 是**心电图**（每一秒心脏怎么跳的），report 是**病历摘要**（交给下一个医生的交接单）。

**第一个文件：`task_state.json`**（原子写入，`run_store.py:43-47`）。这是一次 run 的"最终状态快照"。文件不大，只记录结论：任务的状态（完成了还是卡住了）、用了多少步、尝试了多少次、最后的答案是什么。打开这个文件，你一眼就能看到"这次 run 是否成功、为什么结束"。它的读者是**系统**——evaluator 用它来判定任务是否通过，metrics 聚合脚本用它来计算完成率。

**第二个文件：`trace.jsonl`**（逐行追加，`run_store.py:49-57`）。这是整个 run 的"完整心电图"。每发生一件事——prompt 被组装、模型被调用、工具被执行、checkpoint 被创建——就追加一行 JSON。用 `cat trace.jsonl | jq '.event'` 就能按时间线回放整个 run 的每一步。它的读者是**调试者**：任务失败了，打开 trace 看是哪一步出了问题——是模型返回了格式错误？还是工具校验拦截了某次调用？还是 checkpoint 检测到了文件漂移？trace 里每一个事件都有时间戳和完整的上下文。

**第三个文件：`report.json`**（原子写入，`run_store.py:59-63`）。它是面向**人**的摘要。和 task_state 不同，report 不仅包含任务结论，还聚合了这次 run 的关键指标：最后一个 prompt 的长度和预算情况、durable memory 有没有新增内容、哪些环境变量被检测为敏感。它的用途是"快速交接"——你不需要去解析 trace.jsonl 的几十行 JSON，直接看 report 就知道"这次 run 大概发生了什么"。

**为什么是三个文件而不是一个**？因为三种消费者需要的信息粒度完全不同。系统需要精确可解析的状态（task_state），调试者需要完整可回放的事件流（trace），人需要一目了然的摘要（report）。把它们合在一起会让文件变得臃肿且难以解析。分开之后，每个文件只服务一种读者，写入方式也各取最优：task_state 和 report 用原子写（防止崩溃时留下半截文件），trace 用逐行追加（天然支持流式写入，不怕进程崩溃）。

**面试追问防御：**
- 为什么不用抽象基类？→ 鸭子类型更 Pythonic，零依赖约束下保持简洁
- 为什么 7 个工具不是 6 个或 8 个？→ 覆盖文件系统 CRUD + 搜索 + Shell 的最小完备集；delegate 条件性暴露（深度未耗尽时才可用）
- 运行工件为什么不存数据库？→ 零依赖约束；JSON + JSONL 是通用格式，可以直接用 `cat`、`jq`、`grep` 查看

---

## 三、贡献点 2：长上下文治理

### 简历原文

> 设计分层上下文管理与预算裁剪机制，在 12 组长上下文配置里，将平均 prompt 长度从 6994 压到 5576，平均压缩率 16.36%，最高压缩率 33.59%，同时保证当前请求不被裁坏。

### 3.1 关键数据解读

| 指标 | 数值 | 含义 |
|---|---|---|
| 12 组配置 | 12 种不同的上下文长度场景 | 测试覆盖面广，不是 cherry-pick |
| 6994 → 5576 | 平均压缩约 1419 字符 | 约 16% 字符长度降低 |
| 33.59% | 最高压缩率 | 在最膨胀的场景下效果最好 |
| 当前请求不被裁坏 | 核心约束 | 压缩不能丢关键信息 |

### 3.2 源码阅读路线

| 阅读顺序 | 文件:行号 | 重点看什么 | 要能说出来 |
|---|---|---|---|
| 1 | `context_manager.py:41-55` | `ContextManager.__init__()` — 预算配置 | `DEFAULT_SECTION_BUDGETS` 是什么 |
| 2 | `context_manager.py:55-200` | `ContextManager.build()` — 主组装流程 | 5 个 section 分别是什么 |
| 3 | `context_manager.py:200-350` | `_build_section_texts()` — 各段怎么收集内容 | prefix / memory / relevant / history 各含什么 |
| 4 | `context_manager.py:350-500` | reduction 逻辑 — 超预算时怎么压缩 | 裁剪顺序是什么，为什么是这个顺序 |
| 5 | `prompt_prefix.py:1-94` | `build_prompt_prefix()` — prefix 段的内容 | System Prompt 的完整结构 |
| 6 | `context_manager.py` 的 `_compress_history()` | 历史的智能压缩 | read_file 去重、旧结果截断 |

### 3.3 关键设计点深入

**五段式 Prompt 结构：**

```
┌────────────────────────────────────────────────────┐
│ prefix        (3600 字符预算)                        │
│ System Prompt + 工具签名 + 正确示例 + Workspace 快照 │
├────────────────────────────────────────────────────┤
│ memory        (1600 字符预算)                        │
│ 任务摘要 + 最近文件列表 + 文件摘要 + 情节笔记        │
├────────────────────────────────────────────────────┤
│ relevant      (1200 字符预算)                        │
│ 从记忆库检索出的相关笔记（最多 3 条）                │
├────────────────────────────────────────────────────┤
│ history       (5200 字符预算)                        │
│ 压缩后的对话历史（优先保留最近的）                    │
├────────────────────────────────────────────────────┤
│ request       永不裁剪                               │
│ 当前用户请求                                        │
└────────────────────────────────────────────────────┘
```

**裁剪优先级（reduction_order）：**

```
relevant_memory → history → memory → prefix → request（永不裁）
     ↑ 最先牺牲          ↑ 最后牺牲的稳定部分
```

原因：
- `relevant_memory` 是检索增强，丢了只是少一些背景，不影响核心能力
- `history` 丢了旧的轮次，最近的还在
- `memory` 是跨轮工作记忆，丢了影响连续性
- `prefix` 包含 system prompt 和工具签名，丢了模型就不知道规则了
- `request` 是当前任务本身，裁了就什么也干不了

### 3.4 裁剪机制详解：到底是怎么裁的？

#### 3.4.1 通俗类比：行李箱 + 压缩袋

把整个 prompt 想象成一个 **12000 容量的行李箱**。里面装了 5 类物品，每类物品有自己的**塑料压缩袋**（独立空间配额）：

| 压缩袋 | 初始空间 | 最小空间 (floor) | 存放内容 |
|---|---|---|---|
| prefix | 3600 | 1200 | 规则 + 工具签名 + 工作区快照 |
| memory | 1600 | 400 | 任务摘要 + 文件列表 + 文件摘要 |
| relevant_memory | 1200 | 300 | 检索到的相关笔记 |
| history | 5200 | 1500 | 对话历史 |
| request | 不限 | 永不压缩 | 当前用户请求 |

整体压缩流程：

```
① 先把 5 样东西按各自的袋子空间装好
② 全部塞进行李箱
③ 超了？→ 算算超了多少

④ 挑一个袋子来压缩（按这个顺序）：
   先压 relevant_memory → 还是超？→ 压 history → 还是超？→ 压 memory → 压 prefix

⑤ 每次只压一个袋子
   比如行李箱总共超了 500，就先从 relevant_memory 的空间里减掉 500
   如果减完低于它的最小空间（floor），就只压到 floor，剩下的溢出交给下一个袋子

⑥ 袋子变小了，重新装这个袋子里的东西

⑦ 还是超？→ 回到步骤④，压下一个袋子
   直到全部塞进去，或者所有袋子都压到底了
```

关键点：
- **每次只压一个袋子**（源码 `break` 在行 169），不是同时压所有袋子
- **request 没有袋子**——它不受任何空间限制，永远完整保留
- **floor 是硬底线**——不管行李箱多满，每个袋子都不会被压到 floor 以下

---

#### 3.4.2 第一层：预算削减循环（`build()` 的 while 循环，行 146-171）

这是"行李箱层面"的压缩——减少某个 section 的**空间配额**（budget），但不直接操作内容。

```python
# 源码核心逻辑
while len(prompt) > self.total_budget:
    overflow = len(prompt) - self.total_budget
    for section in self.reduction_order:          # relevant_memory → history → memory → prefix
        floor = self.section_floors.get(section)
        current = budgets.get(section)
        if current <= floor:                      # 已经压到底了，跳过
            continue
        new_budget = max(floor, current - overflow)
        budgets[section] = new_budget             # 缩小这个袋子的配额
        break                                     # ← 每次只压一个！下轮还超才压下一个
```

这个循环做的事：
1. 算 overflow = 当前总长度 - 总预算
2. 按 `reduction_order` 找第一个还没到 floor 的袋子
3. 把它的配额减少 overflow（但不超过 floor）
4. **break**，只压这一个袋子
5. 重新渲染所有 section（袋子变小了，内容要重新取舍）
6. 如果还超，回到步骤 1，再挑下一个袋子压

---

#### 3.4.3 第二层：各 section 的内部渲染（行 228-361）

当某个 section 的预算被削减后，它的内部渲染逻辑决定**内容怎么取舍**。5 个 section 的处理方式各不相同：

| section | 渲染函数 | 策略 | 源码 |
|---|---|---|---|
| prefix | `_tail_clip` | 保留开头，截掉结尾。因为 prefix 的结构是"规则 → 工具 → workspace"，所以先被裁掉的是 workspace 尾部信息 | 行 241 |
| memory | `_tail_clip` | 同 prefix。因为 memory 是"任务摘要 → 文件列表 → 文件摘要 → 笔记"，尾部先裁 | 行 241 |
| relevant_memory | `_render_relevant_memory` | 笔记平分预算，每条独立裁剪，最多 3 条 | 行 245-290 |
| history | `_render_history_section` | 旧消息先压缩，然后从最新到最旧逐条装入 | 行 299-361 |
| current_request | 不裁剪 | 原样保留，永远不动 | 行 233-234 |

---

##### 3.4.3.1 prefix 和 memory：简单的尾部截断

**策略**：`_tail_clip(text, budget)` — 保留前 budget 个字符，后面的截掉。

```
原始 prefix (3600 字符):
"You are page, a small local coding agent...\n
 Rules:\n
 - Use tools...\n
 ...\n
 Tools:\n
 - list_files(...)...\n
 ...\n
 Workspace:\n
 - cwd: /home/user/project\n
 - branch: main\n
 - status: M src/main.py\n       ← 从这里开始被截
 - recent_commits:\n             ← 被截
 - project_docs:\n               ← 被截
 README.md\n..."                 ← 被截
```

prefix 和 memory 之所以简单，是因为它们**本身就是不变量较多的稳定文本**——压缩场景不常见，真需要压缩时直接截断即可，内容结构决定了尾部是最不重要的部分。

---

##### 3.4.3.2 relevant_memory：笔记平分预算

**策略**（`_render_relevant_memory()`，行 245-290）：最多 3 条笔记，预算平摊到每条。

```
预算 300 字符，"Relevant memory:" 头占 17 字符 + 每条前缀 "- " 3 字符 × 3

per_note_budget = (300 - 17 - 9) / 3 = 91 字符/条

笔记1: "上次构建失败是因为缺少 pandas 依赖..." (120 字符)
  → _tail_clip(笔记1, 91) → "上次构建失败是因为缺少 pandas 依赖，需要 pip install pa..."

笔记2: "部署密钥配置在 .env 的 DEPLOY_KEY 字段" (50 字符)
  → _tail_clip(笔记2, 91) → "部署密钥配置在 .env 的 DEPLOY_KEY 字段" (完整，没超)

笔记3: "..." (30 字符)
  → 完整
```

如果平分后还是超，就逐条减少 `per_note_budget`（每次减 1），直到整个段塞进预算。极端情况下，直接 `_tail_clip` 整个 relevant_memory 段。

**关键设计**：平摊而非按顺序分配，避免了"第一条笔记吃掉全部预算、后面两条看不到"的情况。

---

##### 3.4.3.3 history：最复杂的三步策略

**策略**（`_render_history_section()`，行 299-361）：是所有 section 中最复杂的，因为它既要保留信息量又要控制长度。

**步骤 A：分类 + 压缩旧消息（`_compressed_history_entries()`，行 363-407）**

所有消息以"最后 6 条"为界分为"最近"和"旧"两类，旧消息做三种压缩：

| 消息类型 | 处理方式 | 示例 |
|---|---|---|
| 旧的 read_file | → 文件摘要一行（如果 memory 里有摘要） | `"config.py -> DEBUG=True \| SECRET_KEY=***"` |
| 旧的其他 tool 输出 | → 摘要行，取命令名 + 前 3 行输出 | `"pytest -q -> PASSED \| FAILED \| FAILED"` |
| 旧的普通对话 | → 截到 60 字符 | `"我来看看 requirements.txt..."` |
| 旧的重复 read_file | → 如果同一个文件读过多次，第 2 次及以后直接丢弃 | 不出现 |

最近消息不做压缩，每行最多保留 900 字符。

**智能压缩实例：从 620 字符压到 180 字符**

假设 history 里有 6 条旧消息（都是 6 条"最近消息"之前的），它们的原始形态是这样的：

```
压缩前 — 原始 history 条目（旧消息部分，共约 620 字符）：

① [user] 帮我看看 config.py 里有什么配置项，我需要知道 DEBUG 和 SECRET_KEY 的值

② [tool:read_file] {"path": "config.py"}
   # config.py
   DEBUG = True
   SECRET_KEY = 'abc123xyz'
   DATABASE_URL = 'postgresql://localhost:5432/myapp'

③ [assistant] config.py 里有 DEBUG=True、SECRET_KEY='abc123xyz'、DATABASE_URL

④ [tool:read_file] {"path": "config.py"}          ← 又读了一次同一个文件！
   # config.py
   DEBUG = True
   SECRET_KEY = 'abc123xyz'
   DATABASE_URL = 'postgresql://localhost:5432/myapp'

⑤ [tool:run_shell] {"command": "pytest -q"}
   test_a.py::test_one PASSED
   test_b.py::test_two FAILED - AssertionError: expected 5 got 4
   test_c.py::test_three FAILED - NameError: name 'x' not defined
   test_d.py::test_four PASSED
   test_e.py::test_five SKIPPED

⑥ [assistant] 有两个测试失败了：test_two 是断言错误，test_three 是变量未定义的 NameError
```

经过 `_compressed_history_entries()` 的**智能压缩**后：

```
压缩后 — 变成约 180 字符（压缩率 71%）：

① [user] 帮我看看 config.py 里有什么配置项，我需要知道 DEBUG...    ← 截到 60 字符

② config.py -> DEBUG=True | SECRET_KEY=***                         ← read_file → 文件摘要一行
   (memory 中已有 "config.py: DEBUG=True | SECRET_KEY=*** | DATABASE_URL=..." 的摘要)

③ [assistant] config.py 里有 DEBUG=True、SECRET_KEY='abc123x...   ← 截到 60 字符

④ (被去重删除 — config.py 在第②条已经读过，这是重复的 read_file)     ← 彻底丢弃

⑤ pytest -q -> test_a.py::test_one PASSED | test_b.py::test_t...  ← 命令名 + 前 3 行输出
   (第 4、5 行输出直接丢弃)

⑥ [assistant] 有两个测试失败了：test_two 是断言错误，test_three...  ← 截到 60 字符
```

**压缩效果逐条对照：**

| 条目 | 原始字符 | 压缩后字符 | 操作 | 减少 |
|---|---|---|---|---|
| ① user 消息 | 45 | ~60（实际更短，无需截） | 超过 60 才截 | 0% |
| ② read_file 输出 | 120 | 40 | → 文件摘要一行 | **67%** |
| ③ assistant 消息 | 70 | ~60 | 截到 60 字符 | 14% |
| ④ read_file 重复 | 120 | **0** | 去重删除 | **100%** |
| ⑤ run_shell 输出 | 175 | 80 | → 前 3 行摘要 | **54%** |
| ⑥ assistant 消息 | 90 | ~60 | 截到 60 字符 | 33% |
| **合计** | **~620** | **~180** | | **71%** |

**"智能"的核心在于三个判断：**

1. **④ 去重**：识别到 config.py 在第②条就出现过——那次已经作为旧 read_file 被压缩为文件摘要了。同一个文件读两次是浪费，直接丢弃。这个逻辑依赖 `seen_older_reads` 集合（源码行 365）。

2. **② 摘要化**：不保留 read_file 的原始输出（4 行），而是查 memory 里有没有这个文件的摘要。如果有，一行就够了。这个逻辑在 `_reusable_file_summary()`（源码行 409-417）。

3. **⑤ 命令摘要化**：不保留 pytest 的全部 5 行输出，只取命令名 + 前 3 行用 `|` 连接。第 4 行及以后丢弃。这个逻辑在 `_summarize_old_tool_item()`（源码行 419-425）。

这三招加起来，旧的 6 条消息从 620 字符压到了 180 字符——**内容没丢失关键信息**（模型仍然知道 config.py 的内容、pytest 的结果），但空间占用减少了 71%。

**步骤 B：倒序逐条装入（行 321-346）**

压缩完后，**从最新到最旧**一条条往 history 段里放：

```
for entry in reversed(history_entries):   # 最新的先放
    试试把这条放进去
    if 放得下:
        放进去 ✓，继续放下一条
    elif 这条是"最近消息":
        截短一点再试试，尽量保留
    elif 这条是"旧消息":
        截到 20 字符再试
        还是放不下 → 丢掉 ✗（这一条及更旧的都不再试了）
```

---

##### 3.4.3.4 history 具体例子

假设 history 袋子被压缩到只剩 **200 字符**的空间。history 里原来有这些消息（从旧到新排列）：

```
① [tool:read_file] config.py  → "config.py -> DEBUG=True | SECRET_KEY=***"  (40字符，已压缩)
② [assistant] config.py 包含 DEBUG 和 SECRET_KEY                             (60字符，旧消息)
③ [user] 那帮我改一下 DEBUG 的值                                             (60字符，旧消息)
④ [tool:write_file] config.py                                                (20字符，旧消息)
⑤ [assistant] 已修改                                                         (20字符，旧消息)
⑥ [user] 现在跑一下测试                                                       (60字符) ← 最近消息起点
⑦ [assistant] 好的，我来运行 pytest                                          (40字符) ← 最近消息
⑧ [tool:run_shell] pytest → "PASSED | FAILED | FAILED"                      (50字符) ← 最近消息
⑨ [assistant] 测试有两个失败需要修复                                           (30字符) ← 最近消息
```

**装入过程（从最新往最旧放）：**

```
"Transcript:" 标题占 12 字符，可用空间 = 200 - 12 = 188

放 ⑨ (30)  → 已用 30,  剩余 158  ✓
放 ⑧ (50)  → 已用 80,  剩余 108  ✓
放 ⑦ (40)  → 已用 120, 剩余 68   ✓
放 ⑥ (60)  → 已用 180, 剩余 8    ✓  ← 最近 4 条全部放入
---
放 ⑤ (20)  → 已用 200, 剩余 -12  ✗ 超了！
  ⑤ 是旧消息 → 截到 20 再试 → 超了还是超 → 丢弃 ✗
  → ④③②① 比 ⑤ 更旧，全部丢弃，不再尝试
```

**最终 history 段装的是：** ⑨⑧⑦⑥ ——4 条最近消息全部保留，5 条旧消息全部丢弃。

---

**对比：如果 history 袋子空间 = 250（中等情况）：**

```
放 ⑨⑧⑦⑥ → 已用 180, 剩余 70
放 ⑤(20) → 已用 200, 剩余 50  ✓
放 ④(20) → 已用 220, 剩余 30  ✓
放 ③(60) → 候选 280 > 250  ✗
  ③ 是旧消息 → 截到 20 再试 → 候选 240 ≤ 250  ✓ 装入（但被截短了）
放 ②(60) → 候选 300 > 250  ✗
  ② 是旧消息 → 截到 20 再试 → 候选 260 > 250  ✗
  丢弃 ✗（②① 都丢了）
```

结果：保留了 ③~⑨，⑥⑦⑧⑨ 完整保留，③④⑤ 装入但 ③ 被截短到 20 字符，最旧的 ①② 丢弃。

---

**对比：如果 history 袋子空间 = 400（宽松情况）：**

```
放 ⑨⑧⑦⑥⑤④③②① → 全部放入，未超预算 ✓
```

---

#### 3.4.4 第三层：硬兜底（行 348-349）

在每个 section 的渲染函数内部，都有一行兜底代码：

```python
if len(rendered) > budget and budget > 0:
    rendered = _tail_clip(raw, budget)
```

`_tail_clip(text, limit)` = `text[:limit-3] + "..."`，即**保留开头、截掉结尾**。

这是最后一道保险——如果前面的"智能取舍"逻辑（平分预算、倒序装入等）仍然没能把内容压到预算内，就直接从尾部砍掉。这保证了**不管什么情况，每个 section 都不会超出自己的配额**。

各 section 的第三层效果：

| section | _tail_clip 的效果 |
|---|---|
| prefix | 保留身份声明 + 规则，砍掉 Workspace 快照尾部 |
| memory | 保留任务摘要 + 文件列表，砍掉笔记尾部 |
| relevant_memory | 保留前面的笔记，砍掉最后一条笔记的尾巴 |
| history | 保留最新的消息（因为在最前面），砍掉最旧的消息 |

---

#### 3.4.5 三层总结

```
┌─────────────────────────────────────────────────────────────────┐
│ 第 1 层 — 预算削减循环 (build() 的 while 循环)                     │
│                                                                  │
│   当总 prompt > total_budget：                                    │
│     算出 overflow，按 reduction_order 挑一个袋子缩小配额            │
│     relevant_memory → history → memory → prefix                  │
│     每次只压一个袋子 (break)，重新渲染所有 section                   │
│     还超就再来一轮，直到全塞进去或所有袋子到 floor                    │
│                                                                  │
│   request 不参与此循环 — 永不压缩                                   │
├─────────────────────────────────────────────────────────────────┤
│ 第 2 层 — 各 section 的内部渲染（袋子缩小后，内容怎么取舍）           │
│                                                                  │
│   prefix / memory:     _tail_clip 尾部截断                       │
│   relevant_memory:     最多 3 条笔记平分预算，每条独立裁剪           │
│   history:            三步策略 —                                  │
│                       ① 旧消息先压缩（读文件去重、摘要化、截断）       │
│                       ② 从最新到最旧逐条装入、装不下就丢             │
│                       ③ 最近 6 条有保护，即使超也尝试截短保留        │
│   current_request:    永不裁剪                                    │
├─────────────────────────────────────────────────────────────────┤
│ 第 3 层 — 硬兜底 (_tail_clip，在每个渲染函数的最后)                  │
│                                                                  │
│   如果智能取舍之后仍然超过预算：                                     │
│     → _tail_clip 直接从尾部截断，保证不超出配额                      │
│     → 效果：保留开头（最新/最重要的内容），砍掉结尾                    │
└─────────────────────────────────────────────────────────────────┘
```

**一句话总结：不是"提示词太长就删历史"，而是三层配合——先缩小某个段的空间配额（第 1 层），然后那个段内部决定精简什么内容（第 2 层），最后硬兜底确保不超标（第 3 层）。request 贯穿三层，始终不动。**

### 3.5 应该运行的测试

```bash
# Context 组装核心测试
pytest tests/test_context_manager.py -v --tb=long

# 关注这些具体测试：
pytest tests/test_context_manager.py -v -k "budget" --tb=short
pytest tests/test_context_manager.py -v -k "reduction" --tb=short
pytest tests/test_context_manager.py -v -k "compress" --tb=short
```

### 3.5 应该做的调试

```python
# 方法1：在 context_manager.py 的 build() 方法中加日志
# 在 build() 返回前加：
#   logger.debug(f"section_lengths: { {k: len(v) for k, v in sections.items()} }")
#   logger.debug(f"total_prompt_length: {len(prompt)}")
#   logger.debug(f"reductions_applied: {reductions}")

# 方法2：写一个简单的脚本自己体会
def demo_context_budget():
    """手动构造一个长历史，看裁剪效果"""
    from page.context_manager import ContextManager
    from page import Page, FakeModelClient
    from page.workspace import WorkspaceContext
    from page.session_store import SessionStore
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        # 构造一个有很多轮历史的 agent
        agent = Page(
            model_client=FakeModelClient([]),
            workspace=WorkspaceContext.build(Path(tmp)),
            session_store=SessionStore(Path(tmp) / ".page" / "sessions"),
        )
        # 手动往 history 里塞大量数据
        for i in range(50):
            agent.record({"role": "user", "content": f"Question {i}: " + "x" * 200})
            agent.record({"role": "assistant", "content": "y" * 500})

        cm = ContextManager(agent)
        prompt, meta = cm.build("Current request: find the bug")
        print(f"Prompt length: {len(prompt)}")
        print(f"Meta: {meta}")
```

### 3.6 面试回答准备

**Q："上下文太长怎么治理？"**

> A：三个层面。
>
> 第一是分层——把上下文拆成 prefix（稳定规则）、memory（轻量工作集）、history（完整事件流）、request（当前任务）四段，每段有独立的字符预算。
>
> 第二是动态裁剪——每次拼 prompt 时按预算裁剪各段，超预算时按优先级压缩（先 relevant_memory → history → memory → prefix，当前请求永不裁）。
>
> 第三是智能压缩——history 里的旧 read_file 结果会被去重并用文件摘要替代，旧 tool 结果只保留前 3 行。
>
> 量化效果：在 12 组长上下文配置里，平均 prompt 长度从 6994 压到 5576，压缩率 16.36%，最高 33.59%。核心约束是当前请求不被裁坏——这点通过"request 永不裁剪"和"优先牺牲最小价值的段"来保证。

**面试追问防御：**
- 为什么不用滑动窗口？→ 滑动窗口会把旧的但重要的信息（比如文件内容）和新的但不重要的信息一刀切；分段预算可以按信息类型分别管理
- 如果 prefix 也超预算怎么办？→ prefix 是最后才裁的，如果真的超了，会触发 workspace-mismatch checkpoint 让用户知道上下文条件已经退化
- 预算值怎么定的？→ 基于目标模型（如 DeepSeek 16K 上下文）的实践经验，prefix 3600、history 5200、memory 1600、relevant 1200，加上 request 和模板字符，总预算控制在 12000 字符以内

---

## 四、贡献点 3：结构化记忆系统

### 简历原文

> 针对多轮任务里 agent 反复读同一文件、重复确认已知事实的问题，把任务摘要、文件摘要、过程笔记和相关记忆召回做了分层；在 12 个记忆依赖任务 × 5 次重复中，follow-up 阶段累计重复读文件次数从 60 次降到 0 次，且不再需要额外工具调用去重新确认已经拿到的事实。

### 4.1 记忆系统的实际结构（代码验证）

> **本章阅读逻辑**：先搞清楚记忆里有什么（4.1-4.4 结构）→ 数据怎么进来（4.5-4.6 写入）→ 数据怎么被用到（4.7 消费）→ 串联起来看效果（4.8-4.9）→ 怎么验证和有什么边界（4.10-4.11）→ 面试（4.12）。

从 `normalize_memory_state()`（行 334-424）确认，记忆系统**不是严格的三层**，而是 **4 个组件**。其中 3 个在 `state` dict 内（随 session.json 持久化），1 个是独立的磁盘对象：

```
state (dict, 每次 ask() 结束时写入 session.json)
├── working                        ← 组件① 短期工作集
│   ├── task_summary: str          (当前任务摘要, ≤300 字符)
│   └── recent_files: [str]        (最近读/写的文件, 最多 8 个, 去重)
│
├── file_summaries                 ← 组件② 文件摘要 (顶层 key, 不在 working 内)
│   └── {path: {summary, created_at, freshness}}
│
├── episodic_notes                 ← 组件③ 情节笔记
│   └── [{text, tags, source, created_at, note_index, kind}]
│       (最多 12 条, 每条 text ≤500 字符)
│
└── durable_topics: [str]          ← 只是 topic 名列表, 实际笔记内容不在这里

LayeredMemory.durable_store        ← 组件④ 持久记忆 (独立 DurableMemoryStore 对象)
  └── 磁盘 .page/memory/
      ├── MEMORY.md                (索引: 列出每个 topic 的 title/summary/tags)
      └── topics/
          ├── project-conventions.md  (约定与规范)
          ├── key-decisions.md        (重要决策及理由)
          ├── dependency-facts.md     (依赖/环境事实)
          └── user-preferences.md     (用户偏好)
```

**为什么习惯上叫"三层"**：从模型看到 prompt 的视角——组件①②合并渲染为同一个 "Memory:" 段（仪表盘），组件③按需出现在 "Relevant memory:" 段（检索结果），组件④跨 session 持久——这是面向模型视角的简化描述。

各组件核心参数速查（均来自源码常量）：

| 组件 | 存储位置 | 容量限制 | 源码常量 (行) | 过期机制 |
|---|---|---|---|---|
| ① 短期工作集 | `state["working"]` | task 300 字符, files 8 个 | `WORKING_FILE_LIMIT=8` (行 15) | FIFO 队列: 超出踢最旧的 |
| ② 文件摘要 | `state["file_summaries"]` | 存无上限, 渲染前 6 个 | `FILE_SUMMARY_LIMIT=6` (行 17) | sha256 freshness 校验 |
| ③ 情节笔记 | `state["episodic_notes"]` | 12 条, 每条 500 字符 | `EPISODIC_NOTE_LIMIT=12` (行 16) | FIFO: 超出踢最旧的 |
| ④ 持久记忆 | `durable_store` (独立对象) | 无上限 | 无 | 同 subject 自动替换 |

---

### 4.4 为什么是四个组件——从"模型需要知道什么"出发

4 个组件不是随意拆分的，每个回答模型在不同阶段的一个问题：

```
当模型在第 N 轮被调用时，它需要回答三个问题：

Q1: "我最近在做什么？碰过哪些文件？"
  → 组件① Working Memory (task_summary + recent_files)
    存的是"当前任务的上下文"。task_summary 让模型知道本轮任务的目标，
    recent_files 让模型知道已经读过哪些文件，避免重复打开。
    特点: 量小、每轮可能变化、和具体任务绑定。

Q2: "我读过的文件里有什么？哪些事实我已经确认过了？"
  → 组件② File Summaries (file_summaries)
    存的是"文件内容的缓存"。模型读完文件后，下次需要同一个文件的信息时，
    不用重新 read_file，直接从摘要里获取。
    特点: 和具体文件绑定、文件被外部修改后自动失效 (freshness 校验)。
    为什么不在 working 里？因为它有 freshness 机制——而 working 里
    的东西不需要"失效检测"。把不同生命周期的数据混在一起会污染职责。

Q3: "在这个任务中，我发现了什么重要的事？做过了什么决策？"
  → 组件③ Episodic Notes (episodic_notes)
    存的是"过程中的关键发现"。比如"第 2 行有个 bug"、"SECRET_KEY 需要脱敏"。
    这些不是文件内容本身，而是模型在分析文件后得出的结论。
    特点: 带 tags 用于检索、按轮次增长、会随 session 过期。
    和 task_summary 的区别: task_summary 是"目标是什么" (what am I doing)，
    episodic_notes 是"过程中发现了什么" (what did I find)。

Q4: "跨会话之后，哪些知识应该被记住？"
  → 组件④ Durable Memory (durable_store)
    存的是"长期知识"。跨 session 不丢失，写入磁盘。
    比如"这个项目约定敏感配置要脱敏"、"上次我们决定用 SQLite"。
    特点: 不受 session 生命周期影响、通过 promote 手动写入。
```

**四个组件的关系**：

```
数据新鲜度 →
                 实时变化            跨轮次稳定          跨会话永久
                 ───────────        ───────────         ───────────
"目标是什么"     ① task_summary
"读过什么文件"   ① recent_files     ② file_summaries
"发现了什么"                         ③ episodic_notes    ④ durable
```

| 设计问题 | 组件 | 为什么这么设计 |
|---|---|---|
| task_summary 为什么不在 episodic_notes 里？ | ① vs ③ | task 是**目标**（"我要修 bug"），episodic 是**发现**（"bug 在第 2 行"）。目标每轮只有一个，发现可以有很多条。且 task 在 memory 段中单独一行展示，notes 只显示数量 |
| file_summaries 为什么不在 working 里？ | ② vs ① | file_summaries 有 **freshness 校验**——文件被外部改了，摘要就失效。working 里的东西不需要这种机制。混在一起会破坏单一职责 |
| episodic 和 durable 有什么区别？ | ③ vs ④ | episodic 随 session 过期（重启就没了），durable 写磁盘永久保存。episodic 是"这次任务中发现了什么"，durable 是"这个项目永远记住什么" |

---

#### 字段详解

本节展开每个组件的字段含义，全部来自 `normalize_memory_state()` 的规范化逻辑。

**组件① `state["working"]`（行 342-355 + 行 427-469）：**

```python
{
    "task_summary": "调试 utils.add 的减法 bug",   
    # 当前任务一句话摘要，≤300 字符。由 agent.set_task_summary() 写入
    # 存在 state["task"] 兼容字段，旧状态迁移时自动回填

    "recent_files": ["src/utils.py", "config.py", "src/main.py"],
    # 最近读/写的文件，最新访问在末尾，最多 8 个
    # 去重：同一文件只保留一次（最新位置的）
    # 淘汰：超出 8 个时踢最旧的 (list[-WORKING_FILE_LIMIT:])
}
```

**组件② `state["file_summaries"]`（行 388-410）：**

```python
state["file_summaries"] = {
    "config.py": {
        "summary": "DEBUG=True | SECRET_KEY=*** | DATABASE_URL=...",
        # 文件内容摘要，≤500 字符，由 agent.set_file_summary() 写入
        # 实际由 summarize_read_result() 生成：取文件前 3 行用 | 拼接

        "created_at": "2026-06-27T10:01:00+00:00",
        # 摘要创建时间

        "freshness": "3b9c9b71db..."  
        # 文件当时的 sha256 hash
        # 渲染时重新计算对比 → 不同则摘要失效，不注入 prompt
    }
}
# 注意：渲染时只展示最近 6 个文件 (FILE_SUMMARY_LIMIT=6) 的摘要
# 且只展示 freshness 仍匹配的摘要
```

**组件③ `state["episodic_notes"]`（行 368-386 + 行 446-469）：**

```python
state["episodic_notes"] = [
    {
        "text": "utils.py 第 2 行: return a-b 应为 return a+b",
        # 笔记正文，≤500 字符

        "tags": ["bug", "fix"],
        # 检索用标签。检索时 tag 精确命中 = 最高优先级

        "source": "",
        # 来源。空字符串 = agent 自动生成；"project-conventions" 等 = 来自 durable

        "created_at": "2026-06-27T10:05:00+00:00",
        # 创建时间。检索时用来排 recency（越新越靠前）

        "note_index": 2,
        # 全局递增编号。state["next_note_index"] 跟踪下一次的编号

        "kind": "episodic",
        # "episodic" | "durable"。检索时两种都会被覆盖
    },
]
# 容量: 最新 12 条 (EPISODIC_NOTE_LIMIT)，超出淘汰最旧的
# 去重: 追加时按 text 完全匹配去重 (行 465)
```

**组件④ Topic 系统（`DURABLE_TOPIC_DEFAULTS`，行 19-40）：**

Topic 是 durable memory 中的**分类目录**——每个 topic 是一个 `.md` 文件。预定义 4 个 topic，**不能动态创建**：

| Topic slug | 标题 | 用途 | 示例笔记 |
|---|---|---|---|
| `project-conventions` | Project Conventions | 项目约定和规范 | "敏感配置项需要脱敏" |
| `key-decisions` | Key Decisions | 重要决策及理由 | "选用 SQLite 而非 PostgreSQL 因为零依赖" |
| `dependency-facts` | Dependency Facts | 稳定的依赖和环境信息 | "config.DEBUG 被 main.py 依赖" |
| `user-preferences` | User Preferences | 用户偏好 | "始终使用 pytest 而非 unittest" |

文件结构（`DurableMemoryStore` 读写，行 59-224）：
```
.page/memory/
├── MEMORY.md                    # 索引: 每行 [- [slug](topics/slug.md): title + summary + tags]
└── topics/
    └── project-conventions.md   # 内容: topic 元数据 + ## Notes 下的笔记列表
```

---

### 4.5 写入路径：新事件如何同时进入 History 和 Memory

一次工具执行，数据**分两路**写入——这是理解记忆系统如何被填充的关键。

**源码触发点**：`runtime.py` 中 `Page.execute_tool()` 被 `AgentLoop.run()`（行 35）调用后，结果同时进入两条路径。

```
AgentLoop.run() 中的工具执行
  │
  ├─→ 路径 1：进入 History (session["history"])
  │     由 agent.record() 追加 (runtime.py)
  │     {
  │       "role": "tool",
  │       "name": "read_file",
  │       "args": {"path": "config.py", "start": 1, "end": 10},
  │       "content": "# config.py\nDEBUG = True\n...",
  │       "created_at": "2026-06-27T10:01:00+00:00"
  │     }
  │     作用: 完整事件流 → context_manager 拼 history 段
  │     特点: 存原文，会随轮次增长被智能压缩/裁剪
  │
  └─→ 路径 2：进入 Memory (agent.memory)
       由 update_memory_after_tool() 更新 (runtime.py → memory.py)
       
       具体更新:
         agent.memory.remember_file("config.py")
         # → working.recent_files 末尾追加 "config.py"
         #    去重: 已存在则移到末尾
         #    淘汰: 超出 8 个则踢最旧的 (行 434-443)
         
         agent.memory.set_file_summary("config.py", "DEBUG=True | SECRET_KEY=***")
         # → file_summaries["config.py"] = {summary, created_at, freshness}
         #    freshness = sha256 of config.py content (行 470-481)
         
         (如有重要发现) agent.memory.append_note("发现敏感字段 SECRET_KEY", tags=["security"])
         # → episodic_notes 末尾追加一条
         #    去重: text 完全相同则跳过 (行 465)
         #    淘汰: 超出 12 条则踢最旧的 (行 467)
       
       作用: 结构化轻量工作集 → context_manager 拼 memory 段 + relevant 段
       特点: 只存摘要和关键发现，不受轮次裁剪影响
```

**两条路径的关键差异：**

| | History | Memory |
|---|---|---|
| 存什么 | 完整事件（原文） | 结构化摘要 + 关键发现 |
| 规模控制 | 按轮次裁剪（旧消息压缩/丢弃） | 按数量淘汰（FIFO，超上限踢最旧） |
| 跨 run 可见 | ✓（同一 session） | ✓（同一 session） |
| 跨 session 可见 | ✓（session.json） | ✓（session.json / 磁盘） |
| 裁剪后行为 | 旧轮次可能消失 | **还在**（Memory 独立于 History） |

**核心设计意图**：History 存"事件"，Memory 存"认知"。History 被 context_manager 的智能压缩裁剪后，Memory 仍然保留关键信息——这就是"旧轮次被压缩后模型不会完全失忆"的原因。

---

### 4.6 文件摘要的生成规则与失效机制

文件摘要不是永久可靠的——文件可能被外部修改，摘要就过时了。这是记忆系统唯一有**主动校验**的组件。

#### 摘要生成：规则提取，非语义理解

`summarize_read_result()`（行 505-516）的生成逻辑非常简单：

```python
def summarize_read_result(result, limit=180):
    lines = [line.strip() for line in str(result).splitlines() if line.strip()]
    if lines[0].startswith("# "):          # 跳过第一行 shebang/注释
        lines = lines[1:]
    summary = " | ".join(lines[:3])        # 只取前 3 行, 用 | 拼接
    return clip(summary, limit)            # 截到 180 字符
```

**设计意图**：摘要不是给模型完整理解文件用的——它只是"提醒"，让模型知道"这个文件我读过，里面有这些关键词"。真正需要细节时模型应该重新 read_file。

#### 失效检测：sha256 freshness

`set_file_summary()`（行 470-481）存储时记录文件 hash：

```python
state["file_summaries"][path] = {
    "summary": summary,
    "created_at": now(),
    "freshness": file_freshness(path, workspace_root),  # sha256
}
```

`render_memory_text()` 渲染时逐条校验（行 574-575）：文件当前的 sha256 vs 存储的 freshness → 不匹配则摘要在当前 prompt 中不出现。

`invalidate_stale_file_summaries()`（行 493-502）提供批量清除：
```
data.txt 存储时 sha256 → "5e11e81d..."
外部修改 data.txt    → sha256 变为 "a2f3b91c..."
校验: 5e11e81d ≠ a2f3b91c → 摘要失效 → 从 state 删除
```

**触发时机**（只在渲染/校验时，不是后台轮询）：
- `render_memory_text()` 渲染时逐条校验（过期的静默跳过）
- `invalidate_stale_file_summaries()` 手动调用时批量清除
- `invalidate_file_summary(path)` 手动清除单个文件的摘要

**设计意图**：与 checkpoint 的 key_files sha256 是同一种模式——"存储时记录 hash，恢复时校验 hash"。防止模型基于过时的文件信息做决策。

---

### 4.7 # 消费路径：记忆是怎么进入模型视野的

记忆系统有 **3 个消费路径**，把存储的数据变成模型 prompt 中的内容：

#### 路径 1：Memory 段 — 每轮自动注入的"仪表盘"

`render_memory_text()`（行 561-586）生成 prompt 的第二个 section：

```
Memory:
- task: 调试 utils.add 的减法 bug，修复为加法
- recent_files: config.py, src/main.py, src/utils.py, tests/test_utils.py
- file_summaries:
  - config.py: DEBUG=True | SECRET_KEY=*** | DATABASE_URL=...
  - src/main.py: import config | def main() -> config.DEBUG
- episodic_notes: 4
- durable_topics: project-conventions, dependency-facts
```

- **出现在**：prompt 的 memory 段（prefix 之后、relevant_memory 之前）
- **特点**：不展开笔记正文（只显示数量），正文只有在路径 2 按需召回时才出现
- **文件摘要渲染**：只取最近 6 个文件（`FILE_SUMMARY_LIMIT`），且 freshness 校验不过的不渲染

#### 路径 2：Relevant Memory 段 — 按需检索

`retrieval_candidates()`（`memory.py:519-547`）负责"找到和当前问题相关的笔记"。下面是这个函数的完整拆解。

##### 4.7.1 检索什么时候触发？

每次 `context_manager.build()` 被调用时——也就是 AgentLoop 的每一轮循环——都会触发一次检索（`context_manager.py:120-121`）。检索的 query 就是**当前用户输入** `user_message`。这意味着检索内容每轮都可能不同：用户问"修 bug"时召回 bug 相关的笔记，问"写文档"时召回文档相关的笔记。

触发代码只有一行：

```python
# context_manager.py:120-121
selected_notes = self.agent.memory.retrieval_candidates(
    user_message, limit=RELEVANT_MEMORY_LIMIT  # = 3
)
```

##### 4.7.2 同时检索两种来源吗？

是的。`retrieval_candidates()` 内部分两步走（`memory.py:519-547`）：

**第一步**（行 523-534）：遍历 `state["episodic_notes"]`，对每条笔记做关键词匹配和打分。这是**内存中的笔记**，属于当前 session。

**第二步**（行 536-544）：如果 `workspace_root` 不为 None，创建 `DurableMemoryStore` 实例，调用其 `retrieval_candidates()` 方法。这个方法（行 144-159）遍历磁盘上的所有 topic 文件，加载每条笔记，同样做关键词匹配和打分。这是**磁盘上的笔记**，跨 session 持久化。

两步的结果**合并在同一个 `ranked` 列表中**，统一排序、统一取前 3 条。从模型的角度看，它不知道一条笔记来自 episodic 还是 durable——它们都是"和当前问题相关的历史发现"。区分来源靠的是每条笔记的 `kind` 字段（`"episodic"` 或 `"durable"`）和 `source` 字段（durable 笔记会记录来自哪个 topic）。

##### 4.7.3 具体怎么检索？

纯关键词匹配，不涉及任何 embedding 或语义搜索。这是刻意的设计（源码注释行 524："召回逻辑故意保持简单透明，这里不引入 embedding"）。

**分词**（`_tokenize()`，行 282-283）：用正则 `[A-Za-z0-9_]+` 提取所有字母数字序列，全部转小写。所以 `"怎么处理 SECRET_KEY"` 被分为 `{"怎么", "处理", "secret", "key"}`。

**打分**：每条笔记产生一个三元组 `(exact_tag_match, keyword_overlap, recency)`——

- `exact_tag_match`：query 分词和笔记的 tags 是否有交集？有就是 1，没有就是 0。这是**最高权重**——tag 精确命中意味着笔记和问题在语义上高度相关。
- `keyword_overlap`：query 分词和笔记的文本 + tags + 来源的分词有多少重叠？纯数量，越多越好。
- `recency`：笔记的创建时间戳。越新越好，用于同分时排先后。
- 对于 durable 来源的笔记，`note_index` 固定为 -1——同分时 durable 笔记排在 episodic 笔记之后。

**排序**（行 546）：Python 的 tuple 排序天然按从左到右的优先级：先比 exact_tag_match，再比 keyword_overlap，再比 recency，最后比 note_index。取前 `limit` 条（默认 3）。

##### 4.7.4 和 Memory 段的关系

Memory 段（路径 1）展示的是 `episodic_notes: 4`（数量）和 `durable_topics: project-conventions, dependency-facts`（topic 名列表）。这两个是**静态信息**，每轮都一样。

Relevant memory 段（路径 2）使用的是**笔记的实际内容**（text + tags），通过关键词检索动态选择。两者独立运作，但服务于同一个目的：Memory 段告诉模型"你有 4 条笔记和 2 个 topic 可以用"，Relevant 段告诉模型"在这些笔记和 topic 中，和当前问题相关的是这几条"。

检索不依赖 Memory 段的内容——它直接读 `state["episodic_notes"]` 和 `DurableMemoryStore`，不走 `render_memory_text()`。

#### 路径 3：promote_durable — 跨会话持久化

和路径 1、2 不同，promote_durable **不是每轮自动触发的**。它需要用户显式要求模型"记住"某些信息。

##### 4.7.5 哪些内容值得保留？

page 不会自动判断"这条笔记很重要，应该持久化"。持久化的触发依赖用户在请求中使用了记忆相关的关键词。`extract_durable_promotions()`（`runtime.py:469-491`）做的第一件事就是检查用户输入中是否包含 `remember` 或 `记住`。如果没有，直接返回空列表——即使模型在 final answer 里写了要记住的内容，也不会被提取。

如果用户确实表达了"记住"的意图，提取逻辑接着扫描模型的 `<final>` 输出，寻找特定格式的行（格式类似于 `remember: project-conventions: 敏感配置需要脱敏`）。匹配到的笔记还要通过 `reject_durable_reason()` 的过滤——太短的、包含脱敏标记的、明显不合适的笔记会被拒绝。

所以"值得保留"的判断标准是三个条件同时满足：

1. **用户要求记住** — 用户输入中有 "remember" 或 "记住" 关键词
2. **模型明确标记** — 模型在 final 输出中按格式写了要记住的内容
3. **通过过滤检查** — 不是空话、不是脱敏标记、不是噪音

三者缺一，就不会有内容进入 durable memory。

##### 4.7.6 写入后怎么去重

通过过滤的笔记进入 `DurableMemoryStore.promote()`（行 188-224）。核心巧思是 `_subject_key()` 方法（行 127-142）——它用一组正则从笔记文本中提取"主语"。比如 `"SECRET_KEY 在输出中需要脱敏"` 提取出主语 `"secret_key"`。

然后检查同一个 topic 中是否已有相同主语的旧笔记。如果有，**替换**而非追加——避免"记住要脱敏""别忘了脱敏""脱敏很重要"三条本质相同的笔记反复堆积。如果没有，才追加。最后写入 `MEMORY.md` 索引和对应的 `topics/{slug}.md` 文件。

##### 4.7.7 小结：三条路径的触发对比

| | 路径 1: Memory 段 | 路径 2: Relevant 段 | 路径 3: promote_durable |
|---|---|---|---|
| 触发频率 | 每轮 prompt 组装 | 每轮 prompt 组装 | 用户要求时 |
| 触发条件 | 无条件（有 feature flag） | 无条件（有 feature flag） | 用户输入含 "记住/remember" |
| 使用数据 | working + file_summaries 摘要 | episodic + durable 笔记正文 | episodic notes → 写入磁盘 |
| 模型可见性 | 每轮都看到 | 匹配时才看到正文 | 下次检索时生效 |

---

### 4.8 # 结构化记忆与上下文管理：谁进了哪个 Prompt 段

前面两节分别讲了"记忆怎么存"（写入）和"记忆怎么被用到"（消费）。这一节把两者串起来，回答一个关键问题：**四个记忆组件分别出现在 prompt 的哪个位置？**

答案很简单——两个固定的 prompt section，各司其职：

**"Memory:" 段（每轮都在，位置固定）** 的内容完全来自 `render_memory_text()`（`memory.py:561-586`）。这个函数不接收当前用户输入——它渲染的是"无论用户问什么，模型都需要知道的背景信息"。具体来说，它从四个组件中各取了一部分：

- 组件① 的 `task_summary` 和 `recent_files` → 直接展示全文
- 组件② 的 `file_summaries` → 只展示前 6 个、且 freshness 校验不过的不展示
- 组件③ 的 episodic notes → **只展示数量**（`episodic_notes: 4`），不展示笔记正文
- 组件④ 的 durable_topics → 只展示 topic 名列表（`durable_topics: project-conventions, dependency-facts`）

为什么 episodic notes 只显示数量？因为笔记是按需检索的——用户问"那个 bug 是什么来着"时才有必要展示 bug 相关的笔记，用户问"帮我写个新功能"时那 4 条旧笔记就是噪音。所以正文不走"Memory:"段，走下面这条。

**"Relevant memory:" 段（每轮都在，内容动态）** 的内容来自 `retrieval_candidates()`（`memory.py:519-547`）。`context_manager.build()` 在行 121 调用它，把当前用户输入 `user_message` 作为检索 query。它同时搜索组件③（episodic notes）和组件④（durable memory），返回最多 3 条匹配的笔记。这些笔记的**完整正文**被注入 prompt——正是这一段的"按需"特性，让模型在需要的时候看到相关历史发现，不需要的时候不被无关笔记干扰。

**一条数据从写入到出现在 prompt 中的完整链路**，以 `read_file("config.py")` 之后追加一条 episodic note 为例：

```
AgentLoop 中工具执行完成
  │
  ├─ agent.memory.append_note("config.py 中 SECRET_KEY 需要脱敏", tags=["security"])
  │   写入 → state["episodic_notes"]  (组件③)
  │
  └─ 下一轮循环: context_manager.build("怎么处理 SECRET_KEY")
       │
       ├─ ① agent.memory_text() → render_memory_text()
       │     读取 state["working"] + state["file_summaries"] + state["episodic_notes"] 的 count
       │     → "Memory:\n- episodic_notes: 5\n..."
       │     (笔记正文不在这里)
       │
       └─ ② agent.memory.retrieval_candidates("怎么处理 SECRET_KEY")
             检索 state["episodic_notes"] + durable_store
             "security" tag 匹配 → 命中 config.py 的笔记
             → "Relevant memory:\n- config.py 中 SECRET_KEY 需要脱敏"
             (笔记正文在这里!)
```

**所以**：上下文管理中的 "Memory" 段 ≠ 整个结构化记忆系统。它是记忆系统的一个"仪表盘视图"——只展示"当前状态是什么"，不展示"过程中发现了什么细节"。细节留给 "Relevant memory" 段按需召回。这就是为什么两个段在 prompt 中紧挨着出现（分别是五段式 prompt 的第二和第三段）：第一段说"这是你现在的状态"，第二段说"这些是你可能需要知道的相关信息"。

---

### 4.9 串联示例：为什么"重复读文件"从 60 次降到 0 次

把写入路径（4.5）和消费路径（4.7）串起来，就能理解这个效果：

```
Round 1: agent 执行 read_file("src/main.py")
  │
  ├─ 写入 History: 完整内容 "...def main()..." → session["history"]
  └─ 写入 Memory:
      remember_file("src/main.py")        → recent_files 加入
      set_file_summary("src/main.py",     → file_summaries 存入
          "def main() | import config")
  
Round 2: agent 需要 main.py 的信息
  │
  └─ 消费: 模型看到 prompt 的 Memory 段里有:
     "recent_files: src/main.py"
     "file_summaries: src/main.py: def main() | import config"
     → 模型: "我已经知道 main.py 的内容了，不需要再读"
     → 不再调用 read_file("src/main.py")  ← 重复读被消除

如果 Round 2 的 history 段被 context_manager 压缩了:
  旧轮次里的 read_file 原文可能消失
  但 Memory 段的 file_summaries 仍在 ← History 和 Memory 独立！
```

这就是 60→0 的原理：Memory 是**结构化的独立存储**，不被 history 裁剪影响。

---

### 4.10 量化效果：关键数据

| 指标 | 数值 | 含义 |
|---|---|---|
| follow-up 阶段累计重复读文件（12 个任务 × 5 次重复） | 60 → 0 | 在这组固定实验里消除了不必要的重读 |
| 12 个记忆依赖任务 | 测试覆盖 | 多场景验证，不是 cherry-pick |
| 不再需要额外工具调用确认 | 核心收益 | 模型从 memory 段获得已知事实，不需要再调工具验证 |

---

### 4.11 这套机制是怎么被验证的

#### 直接测试

```bash
pytest tests/test_memory.py -v --tb=short
pytest tests/test_memory.py -v -k "recent_files" --tb=short
pytest tests/test_memory.py -v -k "file_summary" --tb=short
pytest tests/test_memory.py -v -k "durable" --tb=short
```

#### 联合验证（context_manager 测试中验证记忆收益）

| 测试 | 验证行为 |
|---|---|
| `test_context_manager_collapses_older_duplicate_reads_into_one_summary_line` | 旧 read_file → memory 中的文件摘要替代 |
| `test_context_manager_relevant_memory_can_mix_durable_notes` | 检索覆盖 episodic + durable |
| `test_context_manager_renders_top_three_episodic_notes_per_note_under_budget` | episodic notes 检索、排序、裁剪 |

#### 调试观察点

```python
# 在 agent_loop.py 第 35 行工具执行后
agent.memory.to_dict()["working"]["recent_files"]   # 文件列表实时变化
agent.memory.to_dict()["file_summaries"]             # 摘要 + freshness
agent.memory.to_dict()["episodic_notes"]             # 情节笔记
agent.memory.render_memory_text()                    # Memory 段完整渲染
agent.memory.retrieval_candidates("bug")             # 检索结果
```

---

### 4.12 当前设计的边界与局限

**边界 1：文件摘要是规则提取** — `summarize_read_result()` 只取前 3 行，复杂文件的关键信息可能在后面。但这是刻意的——摘要只是"提醒"，真正的理解应该重新 read_file。

**边界 2：检索是纯关键词** — 没有 embedding。"数据库" 不匹配 "database"、"安全" 不匹配 "security"。源码注释行 524 明确："故意保持简单透明"。

**边界 3：Memory 和 History 独立更新** — 互不同步。这是**设计特性**（history 被裁剪后 memory 仍在），也是**潜在风险**（文件被外部修改后 memory 里的旧摘要可能和 history 不一致）。缓解靠 freshness 校验。

**边界 4：Topic 预定义且不可扩展** — 只有 4 个 topic（`DURABLE_TOPIC_DEFAULTS`），不能动态创建。

**边界 5：不区分 read 和 write** — `remember_file()` 对读和写一视同仁，但读过的文件和写过的文件"新鲜度"含义完全不同。

**边界 6：FIFO 淘汰无优先级** — 不管笔记多关键，超出 12 条就踢最旧的。没有重要性权重或访问频率。

#### 测试覆盖

```bash
# 记忆系统完整测试
pytest tests/test_memory.py -v --tb=short

# 关键测试子集：
pytest tests/test_memory.py -v -k "recent_files" --tb=short
pytest tests/test_memory.py -v -k "file_summary" --tb=short
pytest tests/test_memory.py -v -k "durable" --tb=short
```

#### 上下文治理的联合验证

记忆系统的收益通过 `test_context_manager.py` 联合验证：

| 测试 | 验证的记忆相关行为 |
|---|---|
| `test_context_manager_collapses_older_duplicate_reads_into_one_summary_line` | 旧 read_file 被 memory 中的文件摘要替代 |
| `test_context_manager_relevant_memory_can_mix_durable_notes` | 检索同时覆盖 episodic + durable |
| `test_context_manager_renders_top_three_episodic_notes_per_note_under_budget` | episodic notes 检索、排序、裁剪 |

#### 调试要点

```python
# 在 agent_loop.py 的工具执行后加断点
# 在第 35 行 result = agent.execute_tool(name, args) 之后
# 观察三项的实时变化：
#   agent.memory.to_dict()["working"]["recent_files"]     # 最近文件列表
#   agent.memory.to_dict()["file_summaries"]              # 文件摘要 + freshness
#   agent.memory.to_dict()["episodic_notes"]              # 情节笔记

# 观察 memory 段被注入 prompt 的完整内容：
#   agent.memory.render_memory_text()

# 观察检索结果：
#   agent.memory.retrieval_candidates("bug")
```

---

### 4.13 面试回答准备

**Q："结构化记忆是怎么设计的？"**

> A：四个组件，面向模型呈现为三层。组件①短期工作集（task_summary + recent_files），组件②文件摘要（带 sha256 freshness 校验），组件③情节笔记（最多 12 条，关键词检索），组件④持久记忆（磁盘上的 MEMORY.md + topics 文件，跨 session 持久）。前两个合并渲染为 prompt 的 Memory 段，第三个和第四个按需检索出现在 Relevant memory 段。
>
> 核心价值：History 存"事件"会被裁剪，Memory 存"认知"独立于轮次。所以 follow-up 阶段模型从 memory 段直接看到"读过这个文件、摘要是什么"；在 12 个任务 × 5 次重复的固定实验里，累计重复 read_file 从 60 次降到 0 次。

**面试追问防御：**
- 为什么是 4 个组件而不是简单的三层？→ `file_summaries` 在 state 中是顶层 key，不在 `working` 内，而且它有独特的 freshness 校验机制（其他组件没有），所以是独立组件
- Topic 为什么只有 4 个且不能动态创建？→ 刻意简化——持久记忆定位是"结构化长期存储"而非"无限灵活的知识库"
- 为什么检索不用 embedding？→ 零依赖原则 + 12 条笔记规模下关键词足够
- 文件摘要失效后模型怎么办？→ freshness 校验不过的摘要不会出现在 prompt 中，模型看到"摘要不存在"就会重新 read_file
- Memory 和 History 独立更新，数据不一致怎么办？→ 这是设计权衡——独立性是核心特性（防止 history 裁剪导致失忆），不一致的风险靠 freshness 缓解

---

### 4.14 源码阅读路线

| 阅读顺序 | 文件:行号 | 重点看什么 | 要能说出来 |
|---|---|---|---|
| 1 | `features/memory.py:334-424` | `normalize_memory_state()` — 4 个组件如何归一化 | state 的实际结构 |
| 2 | `features/memory.py:19-40` | `DURABLE_TOPIC_DEFAULTS` — topic 定义 | 为什么只有 4 个 topic |
| 3 | `features/memory.py:599-659` | `LayeredMemory` — 公开 API | remember_file / set_file_summary / append_note / retrieval_candidates / promote |
| 4 | `features/memory.py:434-443` | `remember_file()` — 文件列表维护 | 去重 + FIFO 淘汰 |
| 5 | `features/memory.py:446-469` | `append_note()` — 笔记追加 | 去重 + FIFO 淘汰 |
| 6 | `features/memory.py:470-481` | `set_file_summary()` — 摘要写入 | freshness 何时记录 |
| 7 | `features/memory.py:493-502` | `invalidate_stale_file_summaries()` — 失效检测 | sha256 对比逻辑 |
| 8 | `features/memory.py:505-516` | `summarize_read_result()` — 摘要生成 | 前 3 行 \| 拼接 |
| 9 | `features/memory.py:519-547` | `retrieval_candidates()` — 检索 | 关键词排序逻辑 + durable 参与检索 |
| 10 | `features/memory.py:561-586` | `render_memory_text()` — Memory 段渲染 | freshness 校验时机 |
| 11 | `features/memory.py:59-224` | `DurableMemoryStore` — 持久记忆 CRUD | MEMORY.md + topics/\*.md |
| 12 | `context_manager.py:109-121` | `ContextManager.build()` — memory/relevant 段如何拼入 prompt | memory 段在 prompt 中的位置 |

---

## 五、贡献点 4：任务恢复机制

### 简历原文

> 设计 checkpoint/resume 机制，让 agent 在上下文超预算、中断恢复和 workspace 漂移场景下恢复任务状态，而不是重读整段聊天历史；覆盖 10 个恢复场景，workspace 漂移识别率 100%，且没有出现误信旧状态继续执行的情况。

---

### 5.1 先理解问题：为什么需要 Checkpoint

想象一个场景：你让 agent 修复一个 bug，它读了 3 个文件、改了 2 处代码、跑了 1 次测试——然后你的电脑蓝屏了。重启后，agent 还记得刚才做到哪了吗？

如果没有 checkpoint，答案就是"不记得"。agent 只能重新读文件、重新分析、重新修改——之前的所有工作都白费了。更糟的是，如果在你蓝屏期间有人用 `git checkout` 恢复了某个文件，agent 基于"旧记忆"做的修改可能产生冲突。

这就是 checkpoint 要解决的三个问题：(1) 中断后能从断点继续，而不是从头开始；(2) 上下文太长被压缩后，关键的任务状态不丢失；(3) 文件被外部修改后，agent 能感知到"这个文件不是我上次看到的样子了"，从而避免基于过时信息做决策。

Page 的解法很直接：每次工具执行后，在 session.json 里自动存一份"当前状态快照"。下次启动时，对比上次存的和现在的状态，判断"能无缝继续"还是"需要重新确认某些文件"。

---

### 5.2 全景流程图：从创建到恢复的完整链路

在深入每个细节之前，先用一张图看清整个机制是怎么运转的。图里的每个步骤都标注了对应的源码位置。

```
                        【创建阶段】— AgentLoop.run() 每轮循环中自动触发
                        ═══════════════════════════════════════════════
                        
  用户输入 "修复 utils.py 的 bug"
    │
    ▼
  AgentLoop.run()                              ← agent_loop.py:20
    │
    ├─ 每轮循环开始: context_manager.build()
    │   │
    │   ├─ 检测到文件 freshness 不匹配?
    │   │   └→ create_checkpoint("freshness_mismatch")  ← checkpoint.py:145
    │   │                                                agent_loop.py:57
    │   ├─ 检测到 workspace 不匹配?
    │   │   └→ create_checkpoint("workspace_mismatch")  ← agent_loop.py:68
    │   └─ context 超预算被 reduction?
    │       └→ create_checkpoint("context_reduction")   ← agent_loop.py:87
    │
    ├─ model_client.complete(prompt)
    │   └─ Page.parse(raw) → (kind, payload)           ← runtime.py:645
    │       │
    │       ├─ kind="tool" → tool_executor.execute()
    │       │   └→ create_checkpoint("tool_executed")    ← agent_loop.py:166
    │       │
    │       └─ kind="final"
    │           └→ create_checkpoint("run_finished")     ← agent_loop.py:187
    │
    └─ 步数/重试耗尽
        └→ create_checkpoint(stop_reason)               ← agent_loop.py:219

  create_checkpoint() 内部 (checkpoint.py:145-175):
    ① 从 memory.recent_files 取 key_files              ← checkpoint.py:151
    ② 采集 11 维 runtime_identity                       ← checkpoint.py:30
    ③ 组装 checkpoint dict ← session.json 的 checkpoints.items
    ④ parent_checkpoint_id → 链式关联上一个 checkpoint
    ⑤ session_store.save(session)                      ← checkpoint.py:174


                        【恢复阶段】— Page().__init__() 中自动触发
                        ═══════════════════════════════════════════════

  Page().__init__()                                 ← runtime.py:53
    │
    ├─ memorylib.LayeredMemory(...)                  ← runtime.py:97-100
    │
    ├─ self.resume_state = self.evaluate_resume_state()  ← runtime.py:107
    │       │
    │       ▼
    │   evaluate_resume_state(agent)                     ← checkpoint.py:60
    │       │
    │       ├─ Step 1: 清除过期文件摘要
    │       │   agent.invalidate_stale_memory()           ← memory.py:493
    │       │
    │       ├─ Step 2: 读取当前 checkpoint
    │       │   current_checkpoint(agent)                 ← checkpoint.py:52
    │       │   不存在? → "no-checkpoint" → 返回
    │       │
    │       ├─ Step 3: schema 版本检查
    │       │   checkpoint["schema_version"]              ← checkpoint.py:68
    │       │   ≠ "phase1-v1"? → "schema-mismatch" → 返回
    │       │
    │       ├─ Step 4: key_files 新鲜度检查
    │       │   遍历 key_files, 重新计算 sha256             ← checkpoint.py:71-78
    │       │   hash 变了? → stale_paths.append()
    │       │
    │       ├─ Step 5: 运行时身份对比
    │       │   遍历 RUNTIME_IDENTITY_KEYS                ← checkpoint.py:81-86
    │       │   值不一致? → mismatch_fields.append()
    │       │
    │       └─ Step 6: 判定最终状态                       ← checkpoint.py:87-92
    │           stale_paths 非空? → "partial-stale" (优先!)
    │           mismatch_fields 非空? → "workspace-mismatch"
    │           全匹配? → "full-valid"
    │
    ├─ self.prefix = self.prefix_state.text           ← runtime.py:105
    │
    └─ self.context_manager = ContextManager(self)    ← runtime.py:106
            │
            └─ 下一轮 build() 时:
                render_checkpoint_text()                  ← checkpoint.py:110
                注入到 prefix 末尾                        ← context_manager.py:116-118


                        【注入阶段】— 每次 context_manager.build()
                        ═══════════════════════════════════════════════

  ContextManager.build(user_message)                    ← context_manager.py:78
    │
    ├─ checkpoint_text = agent.render_checkpoint_text()
    │       │
    │       ├─ full-valid 时:
    │       │   "Task checkpoint:
    │       │    - Resume status: full-valid
    │       │    - Current goal: 修复 utils.py 的 bug
    │       │    - Key files: src/utils.py, tests/test_utils.py
    │       │    - Completed: 发现 a-b 应为 a+b"
    │       │
    │       ├─ partial-stale 时 (额外多一行):
    │       │   "- Stale paths: src/utils.py"
    │       │
    │       └─ workspace-mismatch 时:
    │           "...(同上, 但不含 stale_paths)"
    │
    └─ section_texts["prefix"] += "\n\n" + checkpoint_text
        ↓
        拼入最终 prompt 的 prefix 段 ← 模型最先看到的就是这一段
```

**图的读法**：上半部分是"写"（每次工具执行后自动创建 checkpoint），下半部分是"读"（下次启动时评估恢复状态，然后在每轮 prompt 组装时注入 checkpoint 文本）。创建和恢复通过 `session.json` 中的 `checkpoints.items` 连接起来。

---

### 5.3 Checkpoint 到底存了什么

每个 checkpoint 是一个 Python 字典（`create_checkpoint()`，`checkpoint.py:145-175`），粗暴地分就是四块内容：

**第一块是"名片"**：checkpoint 的 ID、上一个 checkpoint 的 ID（形成链）、版本号、创建时间。版本号 `"phase1-v1"` 是硬编码的——如果未来改了 checkpoint 的格式，旧版本的数据会因为版本不匹配而被放弃，避免用错误的格式去解读旧数据。

**第二块是"任务状态"**，也是模型恢复时最关心的部分：上一次的目标是什么（`current_goal`）、卡在哪了（`current_blocker`）、下一步应该做什么（`next_step`）、已经完成了什么（`completed`）。如果你是 agent，恢复时看到"上次目标是修 bug，已经读了 3 个文件，下一步是改第 2 处代码"——你就可以直接继续，不需要重头分析。

**第三块是"关键文件的新鲜度"**，直接从 memory 的 `recent_files` 取。对每个最近操作过的文件，存下它的 sha256 hash。恢复时重新算一遍这些文件的 hash——如果哪个文件的 hash 变了，说明它被外部修改过，agent 需要重新读。

**第四块是"运行时身份"**：11 个字段，包括工作目录、模型名、审批策略、最大步数、工具签名 hash 等。这些不是给模型看的，是给恢复逻辑判断用的——如果上次用的是 Claude 模型、这次换成了 GPT，或者上次允许写文件、这次是只读模式，那就不能简单信任旧的 checkpoint 状态。

所有 checkpoint 都存在一个 `session.json` 文件里，用 `checkpoint_id` 做 key，`parent_checkpoint_id` 指向上一份，形成一条链。历史 checkpoint 不会被删除——你可以追溯整个 session 的每个步骤。

---

### 5.4 恢复时怎么判断"能不能继续"

`evaluate_resume_state()`（`checkpoint.py:60-107`）在每次 Page 初始化时自动运行（`runtime.py:107`）。它的判断逻辑像一道流水线，逐步排除：

**第一步：先清理过期的文件摘要。** 在判断 checkpoint 之前，先把 memory 中那些"文件已经变了"的摘要清掉。这一步很重要——如果不清，等会用旧摘要去对比新文件，会得出错误的结论。

**第二步：有没有 checkpoint？** 如果没有，那这是一个全新的 session，返回 `no-checkpoint`，正常开始。

**第三步：版本号对不对？** 如果 checkpoint 是旧版本格式，返回 `schema-mismatch`，放弃恢复。与其用错误的方式解读旧数据，不如从零开始。

**第四步：关键文件的 sha256 变了没？** 这是最核心的检查。遍历 checkpoint 中记录的每个 `key_file`，重新计算它的 sha256。如果发现任何一个文件的 hash 变了——比如用户用 `git checkout` 恢复了某个文件，或者用 IDE 手动改了几行——就把这个文件加入 `stale_paths` 列表。

**第五步：运行时身份变了没？** 逐一对比 11 个维度的值。上次是 Claude 模型、这次是 GPT？上次允许写文件、这次是只读？任何一个维度不一致，就记录到 `mismatch_fields` 里。

**第六步：给最终结论。** 判断逻辑有一个明确的优先级：如果文件 hash 变了（`stale_paths` 非空），不管身份变没变，优先报 `partial-stale`。为什么？因为"文件被改了"比"环境变了"更具体、更可操作——告诉模型"这几个文件可能过期了，去重新读一下"比告诉它"环境变了，你重新评估吧"更有指导性。只有当文件都没变时，才去检查身份是否一致：身份不一致报 `workspace-mismatch`，全匹配报 `full-valid`。

这个优先级设计有一个很实际的考量：如果文件变了**且**身份也变了，报 `partial-stale` 让模型重新读文件——读完文件后模型自然会发现环境也变了（因为 prompt 里的 checkpoint 文本会告诉它）。一次性把信息都喂给模型，比先报 mismatch 再报 stale 更高效。

---

### 5.5 Checkpoint 什么时候被创建

从 `agent_loop.py` 的代码可以看到，checkpoint 不是在某个"神奇的时刻"创建的，而是**贯穿整个控制循环**，有 5 个明确的触发点。

最常见的是**每次工具执行后**（trigger=`tool_executed`）。agent 每调用一个工具（读文件、写文件、搜索等），执行完就立刻创建一个 checkpoint。这样即使进程在任何一个工具执行后被 kill，最多只丢失"当前这一步"的进度——已经执行过的工具结果都在 checkpoint 里。

另一个常见的是**正常结束时**（trigger=`run_finished`）。模型返回 `<final>` 答案后，创建最后一个 checkpoint，记录完整的任务结果。

还有三个比较特殊的触发点：当 context_manager 检测到 prompt 超预算并触发压缩后，会创建一个 `context_reduction` checkpoint；当检测到之前 checkpoint 中的文件 hash 已经变了（`freshness_mismatch`）或运行时身份变了（`workspace_mismatch`），也会创建 checkpoint 记录这个变化。这三种 checkpoint 的 `current_blocker` 字段会填上具体的卡点原因。

结果是：一次 `ask()` 至少产生 1 个 checkpoint（即使没有任何工具调用，run_finished 也要存），每多调用一次工具就多 1 个。所以实际上每次 `ask()` 产生"N+1"个 checkpoint。

---

### 5.6 模型怎么感知到 Checkpoint

Checkpoint 不是只给程序逻辑用的——它也会注入到 prompt 里，让模型自己知道"之前发生了什么"。

`render_checkpoint_text()`（`checkpoint.py:110-132`）生成一段简洁的文本，被追加到 prompt 的 **prefix 段的末尾**（也就是 system prompt 和工作区快照之后、memory 段之前）。这意味着模型在读到对话历史之前，最先看到的就是 checkpoint——先建立"上次到哪了"的认知，再去看"之前发生了什么"。

如果状态是 `full-valid`，模型看到的是："上次目标是检查 main.py、已经完成了什么、下一步应该做什么、操作了哪些文件"。如果是 `partial-stale`，还会多一行："以下文件可能被外部修改了——src/main.py"。模型看到这一行，就知道需要重新 read_file 来确认这些文件的当前内容，不能相信之前读到的结果。

这个设计有一个精妙之处：checkpoint 文本不重述历史（history 会做这件事），只给"状态指针"（目标、卡点、下一步、哪些文件过期）。信息密度很高，占用字符很少——这就是为什么即使 prompt 超预算被压缩，checkpoint 仍然能保留关键上下文。

---

### 5.7 10 个恢复场景是怎么来的

简历里说的"10 个恢复场景"并不神秘，就是三种大场景的细分：

**上下文超预算（3 个 case）**。正常 reduction 后可以继续执行（不触发 checkpoint）；reduction 到极限后触发 `context_reduction` checkpoint，下次恢复时模型被告知"上下文被压缩了"；多次 reduction 循环时，checkpoint 的 blocker 字段会累积记录。

**中断恢复（4 个 case）**。每一次 agent 结束——不管是正常完成、步数耗尽、重试上限、还是进程崩溃——最后一个 checkpoint 都在 session.json 里。用 `Page.from_session()` 重新加载同一个 session，恢复逻辑会从最新的 checkpoint 判断状态。最极端的情况是进程崩溃：最后一个 `tool_executed` checkpoint 中记录了崩溃前刚执行完的那个工具的结果，agent 恢复时几乎不丢进度。

**Workspace 漂移（3 个 case）**。1 个文件被外部修改、多个文件被改、所有 key_files 被改——本质上都是 sha256 不匹配，区别只是过期文件的数量。三种情况都报 `partial-stale`，模型收到的 stale_paths 列表长度不同而已。

核心指标"workspace 漂移识别率 100%"的含义是：sha256 是精确对比，不会漏掉任何文件变化。不会出现"文件明明被改了但 checkpoint 没发现"的情况。

---

### 5.8 # Checkpoint 链的运转：什么时候接上，什么时候断开

你的理解是对的。同一会话恢复时的流程确实是"加载最新 checkpoint → 校验 → 发现有变化就新建一个 checkpoint，新 checkpoint 的父节点就是刚才加载的那个"。我们把这个流程说清楚，然后再回答"链到底有什么用"的问题。

**恢复时的具体时序**。假设你昨天用 agent 修了一个 bug，session 里留下了两个 checkpoint：`ckpt_1`（tool_executed 时创建）和 `ckpt_2`（run_finished 时创建），`current_id` 指向 `ckpt_2`。

今天你用 `Page.from_session()` 重新加载这个 session，发生了这些事情：

1. `Page.__init__()` 调用 `evaluate_resume_state()`（`runtime.py:107`），它读取 `ckpt_2`，逐一检查 key_files 的 sha256 和 11 维运行时身份。假设它发现 `src/main.py` 的 hash 变了——有人在两次会话之间用 IDE 改了文件。`evaluate_resume_state()` 把 status 设为 `"partial-stale"`，记录 stale_paths，然后返回。**注意：这一步没有创建任何新 checkpoint。** `evaluate_resume_state()` 只负责"评估"，不负责"记录"。

2. 然后你调用 `agent.ask("继续修 bug")`，进入 `AgentLoop.run()`。第一轮循环的 `context_manager.build()` 内部，resume 的状态信息被传递给了 agent_loop。`agent_loop.py:57-67` 检测到 `resume_status == "partial-stale"`，**这时才创建**一个新的 checkpoint，trigger 为 `"freshness_mismatch"`。`create_checkpoint()` 内部（`checkpoint.py:147`）先通过 `current_checkpoint()` 拿到 `ckpt_2`，然后把新 checkpoint 的 `parent_checkpoint_id` 设为 `ckpt_2` 的 ID。最后把 `current_id` 更新为新 checkpoint 的 ID。

3. 接下来这轮 ask() 正常执行：每次工具调用创建 `tool_executed` checkpoint，最后创建 `run_finished` checkpoint。每个新 checkpoint 的 parent 都指向前一个。

最终这条链长这样：

```
ckpt_1 (tool_executed) → ckpt_2 (run_finished) → ckpt_3 (freshness_mismatch) → ckpt_4 (tool_executed) → ckpt_5 (run_finished)
                        ↑ 昨天的                        ↑ 今天恢复时自动创建的"过渡"checkpoint
```

`ckpt_3` 是一个特殊的"过渡 checkpoint"——它的 trigger 是 `freshness_mismatch`（或 `workspace_mismatch`），标志着"从这里开始，执行环境或文件状态和之前不一样了"。它的 `current_blocker` 和 `next_step` 字段会反映当时检测到的问题。

**链不是用来 rewind 的**。这是最常见的误解。`parent_checkpoint_id` 在代码中只被写入了**一次**——就是 `create_checkpoint()` 的那一行（`checkpoint.py:157`）。没有任何代码去读它。没有"回退到上一个 checkpoint"的 API，没有"遍历链"的逻辑，没有"rewind"功能。它只是一个审计线索——如果你事后去看 session.json 里的一系列 checkpoint，可以通过 parent 字段把它们串起来，知道它们之间的时间关系和因果关系。

为什么不做 rewind？因为 checkpoint 不是"保存点"（savepoint），而是"状态快照"（snapshot）。rewind 意味着要回滚文件系统的状态——把被修改的文件恢复到之前的版本。Page 不做文件版本管理，它只追踪"文件被改了"这个事实。如果需要 rewind，那是 git 的职责。

**链的实际用途**。虽然没有 rewind，但链仍然有用。当你在 trace.jsonl 或 report.json 中看到一个 `checkpoint_id`，你可以通过链找到"在这个 checkpoint 之前发生了什么"——顺着 parent 追溯到上一个、上上个。比如你看到 `ckpt_5` 的 `current_blocker` 是空（正常完成），但 `ckpt_3` 的 trigger 是 `freshness_mismatch`——你就知道"这次恢复时文件被外部改过，agent 重新确认了文件然后继续"。这在调试和审计中非常有价值。

---

### 5.9 与其他模块的联动

Checkpoint 不是孤立的。它依赖 memory 的 `recent_files` 来知道"要监控哪些文件的新鲜度"，依赖 context_manager 来选择"什么时候把 checkpoint 文本注入 prompt"。每次 `Page.__init__()` 时，恢复逻辑还会先调用 memory 的 `invalidate_stale_memory()` 来同步清除过期的文件摘要——这两个 freshness 检测用的是同一套 sha256 逻辑，保证 checkpoint 判断"文件变了"和 memory 判断"摘要过期"的结论一致。

Checkpoint 也有边界。它只存 `current_goal` 这类任务语义，不存 `tool_steps` 和 `attempts` 计数器——恢复后计数器从 0 开始，但模型从 checkpoint 文本中知道了"目标是什么"，不需要计数器也能继续。它也不会自动清理历史 checkpoint（一直累加在 session.json 里），也不能跨 session 恢复（checkpoint 在 session.json 里，新 session 意味着新的 session_id）。最关键的限制是：只有 memory 的 `recent_files`（最多 8 个）中的文件会被纳入 key_files 监控——如果你读了 10 个文件，最旧的 2 个不会被检查。

---

### 5.10 怎么验证 / 面试怎么讲

测试覆盖：`pytest tests/test_checkpoint.py -v`，关注 `evaluate` / `create` / `stale` / `resume` 四个关键词。调试脚本 `scratch/demo_checkpoint_resume.py` 用 7 个步骤从创建到恢复完整演示了一遍。

**面试时这样讲**：checkpoint 本质是"运行时身份 + 关键文件 sha256"的双重校验。每次工具执行后自动存一个快照，下次启动时流水线式判断：有没有 checkpoint → 版本对不对 → 文件 hash 变了没（变了就是 partial-stale，告诉模型去重新读）→ 身份变了没（身份变了就是 workspace-mismatch，告诉模型环境不同了）→ 全匹配就是 full-valid，无缝继续。10 个恢复场景本质是三种情况的排列组合：上下文超预算的 3 种、中断的 4 种、文件被外部修改的 3 种。

---

## 六、贡献点 5：工具安全与运行治理

### 简历原文

> 构建标准化工具调用与安全边界，覆盖参数校验、工作区隔离、高风险审批、重复调用拦截、敏感信息脱敏和部分成功情况的识别；在固定回归任务中保持 100% 通过率、100% 预算内完成率和 100% verifier 通过率。

---

### 6.1 先理解问题：模型调用工具，哪里可能出错

大模型调用工具和我们人调用工具不一样。人会想"这个命令安不安全"，模型不会——它只是预测下一个 token。所以当模型输出 `<tool>write_file ../etc/passwd</tool>` 时，它不是在"恶意攻击"，它只是在 token 序列上续写了一个看起来合理的路径。

这就产生了一个根本问题：**不能靠 prompt 约束来保证工具调用的安全。** prompt 可以说"不要修改工作区以外的文件"，但模型可能"不听"（概率性地生成跨边界的内容）。安全必须靠代码层拦截——不是"建议模型不要做"，而是"模型想做也做不了"。

Page 的解法是把每次工具调用都通过一道六层安检门。每一层检查一个特定的风险维度，任何一层不通过就直接拒绝执行，返回一个带有精确错误码的结果。六层依次是：白名单 → 存在性 → 参数校验 → 防重复 → 审批 → 快照对比。

---

### 6.2 六层安检门，一层一层看

这六层实际就是 `ToolExecutor.execute()` 方法里的一串 `if-else`（`tool_executor.py:45-160`），顺序执行，遇到第一个不通过的立刻返回。

**第一层：白名单。** 管理员启动 page 时可以指定 `--allowed-tools list_files,read_file`，这样即使模型想用 `write_file`，也会在这一层被拦截。如果没有设置白名单（`allowed_tools=None`），这层直接跳过。

**第二层：工具存在性。** 这个看起来和白名单很像，经常有人问"这不就是一回事吗？"其实不是——它们的**管辖范围**不同。白名单是**会话层面的用户限制**："这个 session 里我允许你用哪些工具"，是一个子集过滤。存在性是 **Agent 层面的代码定义**：工具注册表 `BASE_TOOL_SPECS` 里有哪些工具，模型只能调用这些。打个比方：白名单像是家长控制——"这台电脑上不准玩游戏"；存在性像是物理定律——"你不能飞"。模型幻想出一个 Page 根本没有的 `delete_all_files` 工具，这穿的是"物理定律"那层，不是"家长控制"那层。代码上也很清楚：白名单检查 `agent.allowed_tools`（`tool_executor.py:47`），存在性检查 `agent.tools.get(name)`（`tool_executor.py:58`），两个是不同的 dict。

**第三层：参数校验，这是整个安检系统的核心。** 每个工具的每个参数都有约束：`read_file` 的 `start` 必须 ≥1 且 ≤`end`，`run_shell` 的 `timeout` 必须在 1 到 120 秒之间。

这层最精妙的设计是 `patch_file` 的"old_text 精确一次约束"。patch_file 的作用是在文件中找到一段旧文本，替换成新文本。但如果旧文本在文件里出现了 2 次呢？你改的是第一处还是第二处？模型没说清楚，代码擅自选一处改就会改错。所以 `validate_tool()`（`tools.py:129-139`）直接做了一个硬检查：用 Python 的 `str.count()` 数一下 `old_text` 在文件里出现了几次。不是恰好 1 次？拒绝执行，返回 `"old_text must occur exactly once, found N"`。这行代码虽然简单，但避免了最难以排查的一类 bug——"文件改了但改的不是模型想改的地方"。

但这层最关键的机制是**路径沙箱**。所有涉及路径的工具调用都会经过 `Page.path()`（`runtime.py:771-779`）。这个函数只有 8 行，但做了三件事：把相对路径拼到 workspace 根目录下 → 用 `Path.resolve()` 解析掉所有符号链接和 `../` → 用 `os.path.commonpath()` 检查解析后的真实路径是否还在 workspace 内。如果不在，抛出 `ValueError("path escapes workspace")`，被 executor 捕获后标记为安全事件 `security_event_type="path_escape"`。

**第四层：防重复。** 模型有时会陷入一种循环：执行一个工具 → 看结果 → 不满意 → 再用完全相同的参数执行一次 → 还是不满意 → 再来一次。Page 的检测逻辑（`runtime.py:533-540`）只检查**最近 2 次** tool event：如果连续两次的 name 和 args 完全一样，拦截。

为什么恰好是 2 次？这不是随便选的。第一次调用时，还没有"是否需要重复"的信息——可能真的需要再执行一次。但第二次调用时，最近 2 次 tool event 都是同一个调用，说明"在没有新信息的情况下重复了同样的事"——这就是死循环的强信号。等到第三次才拦截？已经多浪费了一次模型调用和一次工具执行。如果你真的需要"再来一次"（比如确认文件已修改），改一个参数就行——哪怕只改一行范围，防重复就放行了，因为它说明你有了新的意图，不是无意识地重复。

在调试脚本 `demo_tool_safety.py` 里，你可能发现直接调用 `executor.execute()` 时防重复不生效——这是因为 `repeated_tool_call()` 检查的是 `session["history"]` 里的 tool event，而 `ToolExecutor.execute()` 本身不负责往 history 里写记录。history 是 `AgentLoop.run()` 在工具执行后才调 `agent.record()` 写入的。所以测试防重复时，需要手动 `agent.record()` 来模拟 AgentLoop 的行为。

**第五层：审批。** 只有 `risky=True` 的工具（`write_file`、`patch_file`、`run_shell`、`delegate`）才需要走这层。三种策略：`auto` 全部批准、`never` 全部拒绝、`ask` 终端等待用户输入 `y/n`。加上 `read_only` 模式无条件拒绝所有 risky 工具。

**第六层：快照对比。** 很多人以为这层只是"记录一下改了哪些文件"，但它的核心价值远不止审计。执行前对整个 workspace 做全量 sha256（`runtime.py:348-363`），执行后再做一遍，然后 diff 前后两张表（`runtime.py:366-380`）。这个 diff 回答了三个问题：

第一，**改了什么文件**——新创建了哪些、删除了哪些、修改了哪些。不仅是文件名，连 hash 都记录了，所以你知道文件的最终状态和初始状态是否真的不同。

第二，**识别 partial_success**。最典型的场景：`run_shell` 执行 `pytest`，exit_code=1（测试失败了），但在这个过程中它生成了一份 coverage 报告文件。从"命令是否成功"的角度看这是失败（`tool_status="error"` 或 `"partial_success"`），但从"workspace 是否变化"的角度看确实变了——diff 不为空。这个信息告诉模型"虽然 shell 失败了，但以下文件被改过了，注意检查"。如果没有快照对比，你就只能看到 exit_code 和 stdout/stderr，不知道有什么副作用已经发生了。

第三，**防止 silent failure**。如果工具声称"写入了文件"但 diff 里没有对应文件的变化——说明写入实际上失败了或写到了错误的位置。代码（`tool_executor.py:148-149`）把这种情况标记为 `partial_success`（写了但没完全成功）而非 `error`，给模型更精确的反馈。

---

### 6.3 每次工具执行的统一"成绩单"

六层安检的结果被统一包装成一个 `ToolExecutionResult`，包含两部分：`content` 是工具的文本输出（给模型看的），`metadata` 是平台对这次执行的判断（给系统审计用的）。核心字段三个：`tool_status`（ok/rejected/error/partial_success）、`tool_error_code`（精确到被哪一层拦的）、`security_event_type`（path_escape/approval_denied/read_only_block）。这一套字段让每次工具执行都能被完整复盘——所有 metadata 最终进入 trace.jsonl 和 report.json。

---

### 6.4 Security 模块：工具之外的数据保护

`security.py`（101 行）解决的问题和六层安检不同。六层安检控制的是"工具能不能执行"，security 控制的是"即使执行了，敏感数据会不会泄露"。

**它保护哪些数据？** 环境变量中的敏感值。具体来说，名字包含 `API_KEY`、`TOKEN`、`SECRET`、`PASSWORD` 的环境变量（`security.py:5`），以及用户在 `.env` 文件中显式标记为敏感的变量名（通过 `PAGE_SECRET_ENV_NAMES` 配置）。这些变量的实际值——比如 `sk-ant-api03-xxxxxxxx`——就是需要保护的对象。

**它怎么保护？** 两道防线，在数据流的不同环节生效。

首先是**输出脱敏**（`redact_artifact()`，`security.py:73-87`）。在 `emit_trace()` 写入 trace.jsonl 之前（`runtime.py:341`），整个 trace payload 会递归扫描：如果字段的 key 是敏感变量名，直接替换为 `<redacted>`；如果字段的 value 是字符串且包含已知敏感值，用字符串替换把敏感值抹掉。这意味着即使 agent 在工具输出中不小心打印了 API key，写入磁盘的 trace 文件里也看不到。

其次是 **Shell 环境隔离**（`shell_env()`，`security.py:90-100`）。当 `run_shell` 执行命令时，传给子进程的不是整个 `os.environ`，而是只包含白名单变量的一个小 dict。`PATH` 和 `PWD` 是自动保留的（否则大部分命令跑不了），其余的只有 `shell_env_allowlist` 中列出的变量才会被传递。如果一个 API key 在环境变量 `ANTHROPIC_API_KEY` 中，但这个名字不在白名单里——shell 子进程根本看不到它。

**为什么这两道防线是必要的？** 六层安检只能控制"工具执不执行"，控制不了"执行过程中泄露了什么"。如果 `run_shell` 执行 `env | grep API_KEY`，输出中就会包含 key。输出脱敏在写入磁盘前拦截，shell 环境隔离在子进程启动前拦截。两道防线覆盖了数据泄露的两条主要路径：输出文本和子进程环境。

---

### 6.5 "三个 100%"是怎么测出来的

简历里说的"固定回归任务中保持 100% 通过率、100% 预算内完成率和 100% verifier 通过率"——这三个数字很容易被面试官追问。它们到底是什么、怎么算的、为什么可信。

#### 6.5.1 每个任务怎么判定通过

每个 benchmark 任务跑完后，evaluator 用一个**四条件 AND** 来判定 pass/fail（`evaluator.py:500-503`）：

```python
within_budget  = task_state.tool_steps <= int(task["step_budget"])   # 条件①
verifier_passed = verifier.returncode == 0                           # 条件②
expected_artifact_exists = artifact_file.exists()                    # 条件③
non_failure_stop_reason = task_state.stop_reason == "final_answer_returned"  # 条件④

passed = within_budget and verifier_passed and expected_artifact_exists and non_failure_stop_reason
```

这四个条件分别回答不同的问题：

| 条件 | 检查什么 | 不通过说明什么 |
|---|---|---|
| ① `within_budget` | agent 的实际工具步数 ≤ 任务 budget | agent 绕路了，用了超出预期的步数才完成任务 |
| ② `verifier_passed` | verifier 脚本 exit_code=0 | 产出文件的内容不对，没有满足任务要求 |
| ③ `expected_artifact_exists` | 期望的产出文件存在 | agent 根本没有生成要求的文件 |
| ④ `non_failure_stop_reason` | agent 是正常返回 final 而非被 step_limit/retry_limit 强制终止 | agent 没跑完就被截断了 |

四个条件缺一不可。比如 agent 生成的文件内容是对的（verifier 通过），但用了 8 步而 budget 只有 4 步——不通过（超出预算）。或者 agent 在第 2 步就返回了 final 但文件内容不对——也不通过（verifier 失败）。

#### 6.5.2 三个数字分别什么含义

汇总阶段（`evaluator.py:256-267`）从所有任务的结果行中独立计算三个比率：

- **通过率** = `passed / total_tasks`。一个任务 passed 需要四个条件全部满足。这是最严格的指标——任何一个环节出问题都会导致不通过。
- **预算内完成率** = `within_budget / total_tasks`。只看条件①，不看 verifier 结果。回答的问题是"agent 有没有在有限的步数内搞定"。
- **verifier 通过率** = `verifier_passes / total_tasks`。只看条件②，不看步数。回答的问题是"agent 的产出内容对不对"。

这三个数字是独立计算的，不是"通过率 = min(预算率, verifier 率)"。所以在汇总数据中，你可以看到三个都是 100%，也可以看到"预算率 100% 但 verifier 率 80%"（说明 agent 没绕路但产出质量不行）。

#### 6.5.3 为什么这三个 100% 可信

实际运行结果确认了这个数字。benchmark 结果文件 `harness-regression-v2.json` 的数据：12 个任务全部通过（`passed: 12, total_tasks: 12`），全部在预算内完成（`within_budget: 12`），全部 verifier 通过（`verifier_passes: 12`），失败分类计数为空。

这些数字能可信，靠的是评测体系的三层控制：

第一，**模型是确定性的**。harness regression 用的是 `FakeModelClient`——它的输出序列是预先写死的，不是真实 LLM 的随机采样。同一条任务跑 100 次，结果都一样。没有"这次运气好"的成分。

第二，**环境是锁定的**。每个任务在运行时，fixture 仓库被复制到一个临时目录，原仓库不受影响（`evaluator.py` 中 `shutil.copytree`）。模型的 temperature 固定为 0.0，max_new_tokens 固定为 64，locale 固定为 C.UTF-8。所有可能引入非确定性的因素都被控制。

第三，**verifier 是精确的**。不是让人来判断"输出质量好不好"，而是一个 shell 脚本直接检查文件内容——比如 `python3 -c "assert 'beta-locked' in Path('sample.txt').read_text()"`。通过就是通过，不通过就是不通过，没有灰色地带。

这三个条件合在一起意味着：100% 这三个数字不是在说"Page 很厉害"，而是在说"Page 的框架合约在固定输入下产生固定输出"——这是确定性，不是"优秀"。

#### 6.5.4 面试官追问的防御

面试官可能会问"12 个任务会不会太少？"——会。12 个任务确实不是大规模评测。但 harness regression 的目的不是"证明 Page 在所有场景下都正确"，而是"为框架合约建立一条基线"。12 个任务覆盖了单文件编辑、多文件重构、错误修复等典型 coding agent 场景（`category` 字段），足以验证核心链路（读→改→写→验证）的合约稳定性。每新增一个模块（如 memory、checkpoint），第二层的对照实验才会用更多任务来量化收益。

面试官还可能会问"既然是 FakeModelClient，这些数字有什么意义？"——意义在于：如果这些数字不是 100%，那一定是有 bug。你不需要一个真实 LLM 来告诉你"while 循环的退出条件写错了"。FakeModelClient 把模型这个变量消除掉，让你能**单独验证框架逻辑的正确性**。当框架逻辑被证明正确后，再接入真实 LLM 跑第二层和第三层评测——那时候如果出问题，你知道不是框架的 bug，而是模型行为或模块交互的问题。

---

### 6.6 设计边界

路径沙箱防了 `../` 逃逸和符号链接逃逸，但防不了 `run_shell` 内部的命令——shell 里执行的东西不受文件系统边界的约束。这是为什么 `run_shell` 被标记为 risky 且需要审批。

快照对比对全 workspace 做 sha256，在大仓库里可能比较慢。`IGNORED_PATH_NAMES` 跳过了 `.git`、`__pycache__` 等目录来加速，但仍然不是增量式的。

防重复只看 name + args 是否相同，不判断文件内容是否已经变了——如果文件被外部修改了，同样的 read_file 调用确实应该重新执行，但防重复只对比 name 和 args。这是刻意的简化：防重复是模式识别（死循环信号），不是内容感知。文件新鲜度检测是 checkpoint 和 memory 的职责。

`approval_policy="ask"` 用的是同步阻塞的 `input()`——在 headless 环境中会失败（`EOFError`），失败时自动退化为拒绝。

---

### 6.7 怎么验证 / 面试怎么讲

测试覆盖：`test_tools.py`（校验逻辑）、`test_tool_executor.py`（六层链）、`test_safety_invariants.py`（安全边界）、`test_security.py`（脱敏）、`test_allowed_tools.py`（白名单）。调试脚本 `scratch/demo_tool_safety.py` 逐层触发拦截，观察每层的 error_code。

**面试时这样讲**：工具安全不能靠 prompt 约束，必须靠代码拦截。六层安检顺序执行，每层检查一个风险维度：白名单（会话级用户限制）和存在性（agent 级代码定义）是两层不同管辖范围；参数校验的核心是路径沙箱（8 行代码防逃逸）和 patch_file 精确一次约束；防重复只检查最近 2 次（2 次是死循环的最早信号）；审批三种策略 + read_only 模式；快照对比不仅追踪文件变化，还识别 partial_success 和 silent failure。security 模块在安检之外提供数据保护：输出脱敏防止 API key 写入日志，shell 环境隔离防止子进程拿到敏感环境变量。

> **本章阅读逻辑**：六层链是什么（6.1）→ 为什么每层存在（6.2）→ 关键层深入（6.3-6.5）→ metadata 统一格式（6.6）→ 效果和边界（6.7-6.9）→ 面试（6.10）。

---

### 6.1 六层安全闸口的实际结构（代码验证）

从 `ToolExecutor.execute()`（行 45-160）确认，六层是**顺序执行的 if-else 链**，每层失败即返回 `ToolExecutionResult`，不继续往下：

```
ToolExecutor.execute(name, args)
  │
  ├─ ① 白名单 (行 47)       if allowed_tools and name not in allowed_tools
  │                            → rejected: tool_not_allowed
  ├─ ② 存在性 (行 58)        if name not in agent.tools
  │                            → rejected: unknown_tool
  ├─ ③ 参数校验 (行 70)       agent.validate_tool(name, args)
  │                            → rejected: invalid_arguments (+ security_event_type)
  ├─ ④ 防重复 (行 89)         if agent.repeated_tool_call(name, args)
  │                            → rejected: repeated_identical_call
  ├─ ⑤ 审批 (行 100)          if tool["risky"] and not agent.approve(name, args)
  │                            → rejected: approval_denied
  ├─ ⑥ 快照前 (行 112)        before = agent.capture_workspace_snapshot()
  ├─ 执行 (行 115)            content = tool["run"](args)
  └─ ⑥ 快照后+diff (行 116)   after = agent.capture_workspace_snapshot()
                               affected_paths, diff = agent.diff_workspace_snapshots(before, after)
                               → ok / partial_success / error
```

**每层被拦截时返回的 error_code 速查**：

| 层 | error_code | risk_level | security_event_type |
|---|---|---|---|
| ① 白名单 | `tool_not_allowed` | `high` | — |
| ② 存在性 | `unknown_tool` | `high` | — |
| ③ 参数校验 | `invalid_arguments` | `high`(risky) / `low`(safe) | `path_escape` (如果检测到逃逸) |
| ④ 防重复 | `repeated_identical_call` | `high`(risky) / `low`(safe) | — |
| ⑤ 审批 | `approval_denied` | `high` | `read_only_block` / `approval_denied` |
| ⑥ 执行失败 | `tool_failed` / `tool_partial_success` | `high`(risky) / `low`(safe) | `path_escape` |

---

### 6.2 为什么是这六层 — 每一层的设计动机

| 层 | 防什么问题 | 为什么不能靠 prompt 约束 | 为什么必须代码拦截 |
|---|---|---|---|
| ① 白名单 | 管理员想限制能力范围 | prompt 可以说"不要用某工具"但模型可能不听 | 代码拦截是硬保证，不允许 = 绝不执行 |
| ② 存在性 | 模型幻想工具名 | 模型训练数据中可能有其他 agent 的工具名 | 白名单之外的工具不存在，不能被执行 |
| ③ 参数校验 | 路径逃逸、参数越界 | 模型不理解文件系统安全边界 | `os.path.commonpath` 是操作系统级保证 |
| ④ 防重复 | 模型死循环 | 模型陷入"执行→不满意→再执行"循环 | 连续 2 次相同调用是硬信号：没有新信息 |
| ⑤ 审批 | 不可逆的写操作 | 模型不判断风险 | Human-in-the-loop 是最后一道防线 |
| ⑥ 快照对比 | 不知道工具到底改了什么 | 模型输出不一定诚实 | sha256 不会撒谎 |

**关键设计原则**：prompt 约束行为（"应该怎么做"），代码拦截安全（"不能做什么"）。六层全是代码层——不依赖模型自觉。

---

### 6.3 第 ③ 层深入：路径沙箱

路径沙箱是六层中**最核心的安全机制**。代码在两个地方生效：

**入口 1**：`Page.path()`（`runtime.py:771-779`）— 所有工具调用的路径都经过此函数：

```python
def path(self, raw_path):
    path = Path(raw_path)
    path = path if path.is_absolute() else self.root / path   # 相对路径 → 拼到 root
    resolved = path.resolve()                                  # ← 关键：解析符号链接
    if os.path.commonpath([str(self.root), str(resolved)]) != str(self.root):
        raise ValueError(f"path escapes workspace: {raw_path}")
    return resolved
```

**工作原理**：
1. 相对路径拼到 `self.root`（如 `"src/main.py"` → `/workspace/src/main.py`）
2. `Path.resolve()` 解析所有符号链接和 `..`，得到真实路径
3. `os.path.commonpath([root, resolved])`：如果两个路径的公共前缀 ≠ root，说明 resolved 跑到了 root 外面
4. 逃逸 → `ValueError` → `ToolExecutor` 捕获，返回 `rejected` + `security_event_type="path_escape"`

**入口 2**：`tools.py:validate_tool()`（行 86-129）— 每个工具的额外参数校验：

```
list_files:   path 必须是目录
read_file:    path 必须是文件, start>=1, end>=start
search:       pattern 不能为空
run_shell:    command 不能为空, timeout ∈ [1,120]
write_file:   path 不是目录, content 必须存在
patch_file:   path 是文件, old_text 在文件中出现恰好 1 次
```

**patch_file 的"精确一次"约束**（tools.py:129-139）是最精巧的设计——直接用 `str.count()` 检查：

```python
count = path.read_text(encoding="utf-8", errors="replace").count(old_text)
if count != 1:
    raise ValueError(f"old_text must occur exactly once, found {count}")
```

防止模糊匹配造成意外修改：如果 `old_text` 在文件中出现了 2 次，你不知道模型想改哪一处。

---

### 6.4 第 ④ 层深入：防重复的判定逻辑

`repeated_tool_call()`（`runtime.py:533-540`）：

```python
def repeated_tool_call(self, name, args):
    tool_events = [item for item in self.session["history"] if item["role"] == "tool"]
    if len(tool_events) < 2:
        return False              # 不够 2 次，肯定不是重复
    recent = tool_events[-2:]     # 只看最近 2 次
    return all(item["name"] == name and item["args"] == args for item in recent)
```

**判定条件**：最近 2 次 tool event 的 **name 和 args 完全相同**。

**为什么是 2 次而不是 3 次或 1 次**：
- 1 次不够——第一次调用时还没有"是否真的需要重复"的信息
- 2 次正好——"完全相同的调用连续发生了两次"是死循环的强信号
- 不需要 3 次——等到第 3 次才拦截已经多浪费了一次调用

**误杀风险**：有些场景确实需要连续两次相同的调用（如"确认文件已修改"），但 Page 的设计是——改变了参数就不算重复（即使只改了一行范围），这鼓励模型在有新信息时调整参数而非原样重复。

---

### 6.5 第 ⑥ 层深入：快照对比与 partial_success

`capture_workspace_snapshot()`（`runtime.py:348-363`）遍历整个 workspace 的每个文件，计算 sha256：

```python
def capture_workspace_snapshot(self):
    snapshot = {}
    for path in self.root.rglob("*"):
        if any(part in IGNORED_PATH_NAMES for part in path.relative_to(self.root).parts):
            continue          # 跳过 .git, .page 等
        if not path.is_file():
            continue
        snapshot[path.relative_to(self.root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return snapshot
```

`diff_workspace_snapshots()`（行 366-380）对比前后两次快照：

```
before: {"README.md": "aaa...", "src/app.py": "bbb..."}
after:  {"README.md": "aaa...", "src/app.py": "ccc...", "new.txt": "ddd..."}
                                    ↑ hash 变了            ↑ 新增
    → affected_paths = ["src/app.py", "new.txt"]
    → diff = ["modified:src/app.py", "created:new.txt"]
```

**partial_success 判定**（行 121-129 + 143-160）：

- 正常 case：工具没抛异常 → `tool_status="ok"`
- `run_shell` 特殊：exit_code ≠ 0 且 workspace 变了 → `"partial_success"`（shell 失败了但文件被改了）
- `run_shell` 特殊：exit_code ≠ 0 且 workspace 没变 → `"error"`
- 异常 case：工具抛异常但 workspace 变了 → `"partial_success"`（部分副作用已发生）
- 异常 case：工具抛异常且 workspace 没变 → `"error"`

---

### 6.6 Metadata 系统：统一的安全事件格式

每层被拦截时返回的 metadata 格式完全一致（`_metadata()` 行 15-38）：

```python
{
    "tool_status": "ok" | "rejected" | "error" | "partial_success",
    "tool_error_code": "tool_not_allowed" | "unknown_tool" | "invalid_arguments"
                       | "repeated_identical_call" | "approval_denied"
                       | "tool_failed" | "tool_partial_success" | "",
    "security_event_type": "path_escape" | "approval_denied" | "read_only_block" | "",
    "risk_level": "low" | "high",
    "read_only": True | False,
    "affected_paths": [str],
    "workspace_changed": bool,
    "diff_summary": ["created:...", "modified:...", "deleted:..."],
}
```

每个 `ToolExecutionResult` 包含 3 个部分：
- `content`：工具的文本输出（给模型看的）
- `metadata.tool_status`：平台对这次执行的判断
- `metadata.tool_error_code`：如果被拦截，精确到被哪一层拦的

---

### 6.7 Security 模块

`security.py`（~100 行）在工具执行之外提供三层额外保护：

| 功能 | 机制 | 生效时机 |
|---|---|---|
| **Secret 检测** | 正则扫描所有输出文本中的 API key 格式（`sk-`/`anth-`/`ollama-` 前缀） | trace/report 写入前 |
| **Shell 环境变量白名单** | `shell_env_allowlist` 中的变量才传给子进程，而非整个 `os.environ` | `run_shell` 执行时 |
| **配置文件脱敏** | 加载 `.env` 后记录敏感变量名，所有输出中这些变量的值被替换为 `***REDACTED***` | trace/report 渲染时 |

**设计意图**：前六层控制"工具能不能执行"，security 控制"即使执行了，敏感信息也不会泄露"。

---

### 6.8 量化效果：关键数据

| 指标 | 数值 | 含义 |
|---|---|---|
| 固定回归任务 100% 通过 | 安全机制不会误杀正常使用 | 六层链的精确性 |
| 100% 预算内完成 | 安全层不增加过多开销 | sha256 快照的代价可接受 |
| 100% verifier 通过 | 工具执行结果一致可靠 | diff 追踪的准确性 |

---

### 6.9 怎么被验证

```bash
pytest tests/test_tools.py -v --tb=short               # 工具定义与校验
pytest tests/test_tool_executor.py -v --tb=long         # 六层链
pytest tests/test_safety_invariants.py -v --tb=long     # 安全边界
pytest tests/test_security.py -v --tb=short             # 脱敏
pytest tests/test_allowed_tools.py -v --tb=short        # 白名单
```

调试脚本：`scratch/demo_tool_safety.py` — 逐层触发拦截，观察 error_code 和 metadata。

---

### 6.10 设计边界

**边界 1：路径沙箱只防文件操作，不防 shell 内操作** — `run_shell` 内部执行的命令不受路径沙箱约束。缓解措施：`run_shell` 是 risky 工具（需要审批），且 shell 环境变量被白名单过滤。

**边界 2：快照对比只对"全 workspace"做 sha256** — 没有增量快照或文件监控。每次执行前后都是全量扫描，大仓库可能慢。

**边界 3：防重复只看 name+args，不看 content** — 如果 args 完全一样但文件内容已经变了（比如外部修改了），仍然会被拦截。

**边界 4：审批是同步阻塞的 `input()`** — 无法在 headless 环境中使用 `ask` 模式（会 `EOFError` → 自动拒绝）。

**边界 5：快照跳过 `.git`/`.page` 等目录** — `IGNORED_PATH_NAMES` 中的路径不在快照内。如果工具在 `.git` 中创建了文件，不会被追踪到。

**边界 6：security 脱敏是正则匹配，不是语义理解** — 只识别已知 API key 格式，无法检测自定义格式的密钥。

---

### 6.11 面试回答准备

**Q："工具调用的安全性是怎么保证的？"**

> A：六层代码级安全闸口，顺序执行，每层失败即返回不继续。①白名单：管理员控制可用工具。②存在性：防幻觉。③参数校验：路径沙箱用 `os.path.commonpath` 防逃逸，加上每个工具的参数范围约束。④防重复：最近 2 次完全相同的调用被拦截。⑤审批：risky 工具三级策略（ask/auto/never）+ read_only 模式。⑥快照对比：执行前后全量 sha256 diff，追踪文件变化 + 识别 partial_success。
>
> 每层被拦截时返回精确的 error_code 和安全事件类型（path_escape / approval_denied / read_only_block），确保可审计。

**面试追问防御：**
- 路径沙箱能防符号链接吗？→ 能。`Path.resolve()` 先解析符号链接再 `commonpath`
- 防重复为什么是 2 次不是 3 次？→ 2 次是死循环的最早信号，等到 3 次已多浪费一次调用
- `partial_success` 是什么？→ run_shell 失败但文件被改了，或工具抛异常但 workspace 变了——告诉模型"部分成功了，检查 affected_paths"
- security 脱敏能防所有泄露吗？→ 只防已知 key 格式。自定义 token 可能漏。但 shell 环境变量白名单是独立防线——即使 token 值在内存中，也不会传给子进程

---

## 七、贡献点 6：评测与审计闭环

### 简历原文

> 将评测拆成 harness regression、上下文治理、记忆收益和恢复正确性几层，分别验证运行时合同稳定性、模块收益和恢复边界，避免把模型能力、系统能力和运行观测混成一个总分；形成固定 benchmark、对照实验和运行工件聚合三类评测路径。

---

### 7.1 先理解问题：评测一个 Agent 系统，难在哪

评测一个 chatbot 很简单——问一个问题，看回答好不好。但评测一个 Agent 系统完全不是一回事。

假设你给 Page 一个任务"修复 utils.py 的 bug"，它经历了 4 步：读文件 → 定位 bug → 改代码 → 运行测试验证。最终任务成功了。但这个成功有多少归功于模型聪明？有多少归功于 Page 的上下文管理让模型看到了正确的信息？有多少归功于 checkpoint 让它在某一步失败了也能恢复？如果下一轮模型换了（比如从 Claude 换到 GPT），成功了或失败了，能说明什么？如果同一个任务跑两次结果不同（因为 LLM 是不确定的），怎么判断"系统有没有退化"？

这些问题指向同一个核心困境：**Agent 系统的行为是模型能力、系统能力和随机性的叠加**。如果不把这三者拆开，所有评测数字都是一个无法解释的黑箱。"准确率 85%"——是模型强还是系统好？是这次运气好还是真的有效？

Page 的评测设计用一个原则回应了这个问题：**每一层只改变一个变量，其余全部锁定**。

---

### 7.2 第一层：Harness Regression — 锁定模型、只测系统

这层的核心思想很简单：**如果我用一个完全确定的"假模型"替换真的 LLM，Agent 的行为也应该是完全确定的**。

`FakeModelClient`（`providers/clients.py`）就是为这个设计的。它不是模型，只是一个预设输出序列的脚本——你告诉它"第一次调用返回 A，第二次返回 B"，它就照做，没有随机性，不依赖网络，不消耗 token。用 FakeModelClient 跑固定回归，测试覆盖核心链路：while 循环是否在正确的条件下退出、tool/final/retry 解析是否正确、工具校验是否拦截了该拦截的东西、memory 是否正确更新。跑不过就是框架有 bug——没有"模型表现不稳定"的借口。

这层的可信度是**最高的**，因为所有变量都被消除了。通过的 case 说明框架的合约是稳定的：不是"今天运气好"，是"代码逻辑就是这样"。

但这层也有盲区：FakeModelClient 的输出是人为构造的，和真实模型的输出分布完全不同。一个在 FakeModelClient 下 100% 通过的 Agent，可能因为真实模型的"奇奇怪怪"输出而暴露出新问题。所以还需要下一层。

---

### 7.3 第二层：模块收益评测 — 锁定其他模块、只测一个机制

第一层证明了"框架能跑"，但证明不了"框架的某个设计真的有用"。上下文管理真的压缩了 prompt 吗？记忆系统真的减少了重复读文件吗？checkpoint 真的能在文件被修改后识别出来吗？

这层的方法是对照实验：同一个任务，跑两次——一次开启机制 X，一次关闭。其他条件全部相同：同一个 FakeModelClient 输出序列、同一个 fixture 仓库、同一个 step_budget。

以记忆系统为例：12 个需要跨轮记忆的任务各重复 5 次，分别跑"有 memory"和"无 memory"两种配置。对比 follow-up 阶段的工具调用模式——有 memory 时累计重复 read_file 次数是 0，无 memory 时是 60。这个差值不是模型能力带来的（FakeModelClient 的输出序列是固定的），不是运气（每次跑都一样），就是 memory 模块带来的收益。

同样，上下文治理用 12 组不同上下文长度配置跑同一个 benchmark，对比 prompt 长度压缩率。恢复机制用 10 个场景（3 上下文 + 4 中断 + 3 漂移），验证每种情况下 evaluate_resume_state 的返回值是否正确。

这层的可信度取决于**对照的严格程度**。如果你只是"今天跑 A 配置、明天跑 B 配置"，中间可能有环境变化、可能有代码改动。Page 的做法是在同一个 evaluator run 中跑两遍，只有 feature flag 不同。这样 reviewer（包括面试官）可以确信：差异就是来自这个模块。

---

### 7.4 第三层：真实 Agent Eval — 固定任务，观察模型与系统的整体表现

前两层主动排除了模型随机性，所以不能回答“真实模型到底能不能完成任务”。真实 Agent Eval 保留固定 fixture、工具白名单、step budget 和可执行 verifier，但把 FakeModel 换成指定 Provider，并记录模型名、工具协议、Token、时延、stop reason、失败类别和 Run 工件路径。

这层的重点不是只展示成功率，而是保留所有失败。Planning、Context、Protocol、Tool、Model、Environment 要分开归因；同一批结果还必须受 `--max-total-runs` 限制，避免失败后无限重试造成费用失控。

当前代码和离线聚合链已经完成，但真实 DeepSeek 调用仍在费用授权门，因此不能把 FakeModel 的 12/12 写成真实模型成功率。

---

### 7.5 第四层：运行工件聚合 — 不做实验，观察生产

前两层是"实验室环境"——FakeModelClient、固定 fixture、人为构造的极端场景。但真实使用中，agent 遇到的是千变万化的用户请求和仓库状态。有些问题在实验室里根本不会出现。

这层的思路是：不主动做实验，而是从真实运行的产物中提取信号。每次 `ask()` 都会在 `.page/runs/<run_id>/` 下留下三个文件：`task_state.json`（状态快照）、`trace.jsonl`（事件流）、`report.json`（运行摘要）。聚合这些文件可以回答：工具调用的失败率有没有上升趋势？平均步数有没有变长？（可能意味着模型在"挣扎"）reduction 的触发频率有没有异常？

这层的关键区别是：它不追求"证明因果关系"，而是**发现趋势和异常**。你不会从工件聚合中得出"memory 模块提升了 16% 的效率"这种结论（那是第二层的事），但你会看到"最近一周 reduction 触发率突然翻倍"——然后去排查是不是代码改动引入了问题。

这层的可信度是最"真实"的（来自实际使用），但归因能力是最弱的（一个指标变化可能有无数原因）。

---

### 7.6 四层之间的关系：一个递进的信任链条

四层不是并列的，而是递进的。每一层回答不同问题：

```
第 1 层: 框架合约稳定吗？
  YES → 第 2 层: 每个模块真的有用吗？
    YES → 第 3 层: 真实模型能否完成固定任务？
      YES/NO → 第 4 层: 长期运行中有没有异常趋势？

如果第 1 层失败了:
  → 任何更高层的结论都不可信（框架本身有 bug，模块收益可能是巧合）
如果第 2 层失败了:
  → 这个模块的设计可能需要重新思考（对照实验表明它没带来收益）
如果第 3 或第 4 层发现了异常:
  → 回第 1 层和第 2 层排查（是框架退化还是模块行为变了？）
```

这就是简历里"避免把模型能力、系统能力和运行观测混成一个总分"的具体实现。不会出现"综合评分 85 分，但不知道系统本身有没有退化"的情况。

---

### 7.7 Benchmark 的具体形态

`benchmarks/coding_tasks.json` 中的每个任务（`evaluator.py` 行 31-40 定义必需字段）包含：

一个**输入**（`prompt`：用户的自然语言请求）、一个**环境**（`fixture_repo`：一个真实的 git 仓库，代码文件是固定的）、一个**工具约束**（`allowed_tools`：只允许用哪些工具，比如只允许 `read_file` + `patch_file`）、一个**步数预算**（`step_budget`：最多几步）、一个**可验证的产出**（`expected_artifact`：期望生成什么文件）、一个**verifier**（一个 shell 命令，exit_code=0 表示任务成功）。

这个结构的关键设计是：verifier 是**可执行脚本**而非人工判断。不需要人去读 agent 的输出然后说"嗯，看起来还不错"。verifier 直接检查文件内容——比如 `python3 -c "assert 'beta-locked' in Path('sample.txt').read_text()"`。这个检查是精确的、可重复的、不受评审人主观判断影响的。

Evaluator 跑完一个任务后的判定（`evaluator.py:500-503`）有四个条件同时满足才算通过：步数没超预算、verifier 通过、产出文件存在、agent 是正常结束（不是 step_limit 或 retry_limit）。四个条件缺一个，就算是失败，并且会归入具体的失败类别（超预算/verifier失败/文件不存在/非正常结束），方便定位问题。

---

### 7.8 面试怎么讲

**Q："Agent 系统怎么评测？"**

> A：核心原则是分层回答问题。第一层用 FakeModelClient 消除模型随机性，只测控制循环、解析和工具合同。第二层做单变量消融，验证 Context、Memory、Recovery 的模块收益。第三层换成指定真实 Provider，用固定任务和 verifier 看端到端表现，并保留 Token、时延和失败分类。第四层聚合真实运行的 task_state、trace 和 report，只观察长期趋势，不强行做因果归因。
>
> 四层递进：框架合同 → 模块收益 → 真实任务表现 → 长期运行观测。不会把 FakeModel 的通过率、模块消融数字和真实模型成功率混成一个总分。

**面试追问防御：**
- 为什么不用 LLM-as-judge？→ LLM-as-judge 自带不确定性，适合评测"这个回答好不好"，不适合评测"这个 if-else 逻辑对不对"。框架回归必须用确定性测试
- 对照实验怎么保证公平？→ 同一个 evaluator run 内跑两次，只是 feature flag 不同。不会因为环境变化或代码改动引入偏差
- FakeModelClient 能覆盖所有场景吗？→ 不能，它的输出是人为构造的，和真实模型分布不同。所以第三层用真实 Provider 做固定任务评测，第四层再从运行工件中观察长期异常。但框架合约本身仍必须用确定性测试验证

---

## 八、综合面试问答准备

### 8.1 30 秒电梯演讲

> "Page 是一个本地 Coding Agent 的执行框架。本质上是一个套在 LLM 外面的安全控制循环——把用户请求分解成多轮 ReAct 循环，每轮做感知（拼 prompt）、决策（调模型）、行动（执行工具）、记录（写 trace）。核心设计了六层工具安全闸口、分段上下文预算控制、三层结构化记忆、以及基于运行时身份的 checkpoint 恢复机制。整个项目用 Python 标准库实现，零外部依赖，从控制循环到安全校验到审计落盘都是自己写的。"

### 8.2 项目理解与设计哲学

---

#### Q1：「简单介绍一下你做的这个 Page 项目」

**面试官可能会这样问**："我看你简历上写了一个 Page 项目，能给我讲讲这是什么吗？" / "你在这个项目里主要做了什么？"

**你可以这样回答**（约 1.5 分钟）：

Page 是一个本地代码助手的执行框架——说白了，就是套在大模型外面的一个"安全控制壳"。

为什么需要这个壳？因为大模型本质上只是一个推理引擎——你给它一段文字，它给你一段文字。它不知道自己能做什么、不能做什么，也不知道什么时候该停。如果你直接把大模型接到你的文件系统上让它改代码，它会出很多问题：可能无限循环一直跑、可能不小心改了不该改的文件、可能把你的 API 密钥打印到日志里、可能同一个文件读了十几遍还在读、甚至可能越改越乱。

Page 做的事情，就是在模型和你的电脑之间加了一层"制度和监管"。具体来说，我做了六件事：第一，设计了一个控制循环，让模型能多轮地读文件、思考、改代码、跑测试，而不是一次性输出就结束；第二，做了一套上下文预算系统，因为每次发给模型的 prompt 是花钱的，而且模型能处理的信息量有上限，所以我得精打细算地把最需要的信息喂给模型；第三，做了一套记忆系统，让模型记住它读过什么文件、发现了什么问题，避免反复读同一个文件；第四，做了一套安全机制，包括路径沙箱——防止模型跑出项目目录去读写系统文件，还有审批——写文件、跑 shell 这种危险操作需要用户确认；第五，做了中断恢复，你电脑蓝屏了、进程崩溃了，重启后 agent 能从断点继续，不用从头再来；第六，做了一套评测体系，用确定性的假模型来验证框架逻辑对不对，而不是每次都靠真实大模型去碰运气。

整个项目大概三千多行 Python 代码，零外部依赖，只用标准库。两个模型后端——OpenAI 格式的和 Anthropic 的——都能接。

**追问防御**：

- *"三千行代码就能做这么多事？"* → 因为我不依赖框架。LangChain 一个工具调用链就要引入十几个包，我自己写 HTTP 客户端、自己写 JSON 解析、自己写校验逻辑，代码量反而小，而且每一行我都知道它在干什么。
- *"零依赖听起来像噱头"* → 这不是噱头，是刻意的工程选择。第一，部署简单——不需要 pip install 一堆东西，受限环境也能跑；第二，可审计——源码就是全部依赖，没有供应链攻击的风险；第三，可理解——新人半天就能通读整个项目。

---

#### Q2：「为什么选择从零开始写，而不是用 LangChain 或 LangGraph？」

**面试官可能会这样问**："市面上有 LangChain、LangGraph 这些成熟的 Agent 框架，为什么你要自己造轮子？"

**你可以这样回答**（约 1 分钟）：

这个问题的核心在于"我是要做一个产品，还是要真正理解 Agent 是怎么工作的"。我的目标是后者。

用 LangChain 确实能更快搭出一个东西来，但你搭完之后，你对 Agent 的理解停留在"我把这些组件拼起来了"的层面。中间那个 ReAct 循环到底是怎么转的、上下文是怎么组装的、工具调用是怎么被校验的——这些全藏在框架里面，你永远是框架的使用者，不是框架的设计者。

而且 LangChain 有一个我无法接受的问题——抽象层级太多。为了调用一个工具，你可能要继承三个类、实现五个接口。对于一个本地代码助手来说，这种复杂度完全没必要。我的观点是：Agent 的核心逻辑其实并不复杂——就是一个 while 循环，里面做四件事：拼 prompt、调模型、解析输出、执行工具。这个循环不应该需要几千行框架代码来支撑。

当然我不是说 LangChain 不好。它在快速原型和团队协作上有它的价值。但如果一个工程师从来没有手写过 Agent 的控制循环，他很难真正理解"为什么需要步数限制""为什么需要上下文预算""为什么工具调用要防重复"这些问题。你只有自己写一遍，遇到模型在凌晨三点把循环跑死了，你才会真正理解那些设计决策。

**追问防御**：

- *"那你跟 LangGraph 的图编排比呢？"* → LangGraph 的核心思想是把 Agent 流程抽象成有向图——状态节点和条件边。这确实更灵活，支持复杂的路由和并行。但 Page 的场景不需要这么复杂的编排——代码助手本质上就是一个顺序执行的 ReAct 循环，引入图的抽象反而会增加理解和调试的成本。如果未来需要支持更复杂的多 Agent 协作，我会考虑用 LangGraph 重写控制流部分，但安全闸口和上下文管理我会保留自己实现的版本。
- *"你自己写的能比框架更好吗？"* → 不是"更好"，是"更可控"。框架要服务成千上万的用户和场景，它必须做得通用。我只服务一个场景——本地代码助手——我可以做很多针对性的优化和简化。通用性是有代价的。

---

#### Q3：「你在这个项目里最有成就感的一个设计决策是什么？」

**面试官可能会这样问**："这么多模块里，你觉得哪个设计最让你满意？为什么？"

**你可以这样回答**（约 1 分钟）：

如果只选一个，我会选"上下文分段预算 + 优先级裁剪"这套机制。

这个问题的背景是这样的：每次调用大模型，你发给它的 prompt 有一个长度上限，而且按 token 收费。一开始我做了一个很朴素的版本——把对话历史、系统指令、工具描述全部拼在一起发给模型。很快就发现两个问题：第一，对话一长，prompt 就超限了，模型直接报错；第二，裁剪的时候我只能粗暴地删最早的对话，但最早的对话里可能包含关键的文件内容——你把关键信息删了，模型就懵了。

我的解法是把 prompt 拆成五个段，每个段有自己的角色和预算。第一段是"规则书"——告诉模型它是谁、能做什么、不能做什么；第二段是"工作台"——当前任务是什么、读过哪些文件、文件里有什么关键信息；第三段是"相关笔记"——从记忆库里检索出来的跟当前问题相关的历史记录；第四段是"对话历史"——之前聊了什么；第五段是"当前需求"——用户刚刚说了什么，这一段永不裁剪。

当总长度超限的时候，我有一个裁剪优先级：先裁"相关笔记"——因为这是锦上添花的信息，没有它模型也能干活；再裁"对话历史"——旧的对话丢了就丢了，最近几轮还留着；再裁"工作台"和"规则书"——这是模型的"基础设施"，不到万不得已不碰；"当前需求"——永远不动。

而且裁剪不是一刀切。对话历史里的旧消息，我会做智能压缩——同一个文件被读了两次？第一次保留摘要，第二次直接丢弃。跑测试的输出有二十行？只留前三行。这些操作让压缩率平均达到 16%，最高 33%，而且不会丢失关键信息。

**追问防御**：

- *"这个跟滑动窗口有什么区别？"* → 滑动窗口只看时间，旧的丢、新的留。但"旧的"不等于"不重要的"——你可能在第一轮读了项目的核心配置文件，这个信息在第十轮还需要。分段预算的好处是按信息类型来管理，而不是按时间。规则书和记忆不会因为对话长了就被冲走。
- *"预算值是怎么定的？"* → 基于目标模型的上下文窗口反推出来的。我用的模型大概有一万六千个 token 的上下文，我确保 prompt 总长度控制在一万二千个字符以内，给模型的输出留足空间。每个段的预算则是根据实际使用中观察到的"这个段通常需要多少信息"来定的。

---

### 8.3 架构设计与核心机制

---

#### Q4：「说说你对 Agent 系统的整体理解——它到底是怎样一个东西？」

**面试官可能会这样问**："你觉得一个完整的 Agent 系统应该包含哪些层？各自的职责是什么？" / "Agent 和普通的 LLM 调用有什么区别？"

**你可以这样回答**（约 1.5 分钟）：

我有一套自己的理解方式——我把一个工业级 Agent 系统比作一个"有管理制度的企业"，大模型是员工的脑子，Agent 是员工本人，Harness 是公司的规章制度。

单独的大模型只能做一件事：你给我一段文字，我根据概率预测下一段文字。它没有"目标"的概念，没有"步骤"的概念，更没有"边界"的概念。你问它"帮我修个 bug"，它可能给你一段看起来很有道理的分析，但不会真的去读你的文件、真的去改你的代码。

Agent 做的事情是给大模型套了一层"行动能力"——不仅能思考，还能调用工具去读写文件、执行命令、搜索信息。但有了行动能力之后，新的问题就来了：模型可能会调用不该调用的工具、可能陷入死循环、可能输出格式错乱导致工具调用失败、可能在进程崩溃后丢失所有进度。

这就是 Harness 的作用——它是 Agent 的外层制度框架，管五件事：第一，管"怎么干活"——定义控制循环，什么时候该思考、什么时候该调工具、什么时候该结束；第二，管"做到哪了"——追踪每一步的状态，记录每一步的结果；第三，管"什么算完成"——正常结束由模型自己判断，但 Harness 加了硬性上限，步数到了、重试次数到了，强制终止；第四，管"不能做什么"——路径沙箱、审批策略、防重复，这些模型控制不了自己的东西，由代码强制拦截；第五，管"怎么交接"——检查点机制让中断后的恢复知道自己上次做到哪了。

总结来说：LLM 只有大脑，Agent 给了它手脚，Harness 给了它纪律。三者缺一不可。只靠 prompt 约束模型的行为是不够的——prompt 是"建议"，不是"强制"。模型会有幻觉、会有侥幸心理，你必须用代码来兜底。

**追问防御**：

- *"你说的这些 LangChain 不是也有吗？"* → 是的，概念层面大同小异。但 LangChain 把很多能力放在了框架内部。自己实现后，我必须明确回答步数预算、工具校验、重复调用和恢复边界为什么这样设计，而不是只会调用框架 API。
- *"你觉得 Agent 的本质是什么？"* → 状态机 + 工具系统 + 大模型。大模型负责推理和决策，状态机负责控制流转，工具系统负责和环境交互。去掉任何一个，它就不是 Agent 了。

---

#### Q5：「你是怎么设计 System Prompt 和 Harness 的分工的？」

**面试官可能会这样问**："Promot 约束和代码约束你是怎么分配的？哪些靠 prompt 说，哪些靠代码拦？"

**你可以这样回答**（约 1.5 分钟）：

这是我在做 Page 的过程中体会到的最重要的设计原则之一：System Prompt 管"模型的脑子"，Harness 管"模型的手"。

具体来说，System Prompt 解决的是"模型自己判断出错"的问题。比如说：什么时候该用哪个工具、输出应该是什么格式、不要重复问用户已经给过的信息、不要编造文件内容——先读再改。这些问题本质上是因为模型缺乏判断力或者缺少上下文信息，可以通过在 prompt 里写清楚规则来改善。Prompt 是"软约束"——它不能保证模型 100% 遵守，但大多数情况下足够有效。

Harness 解决的是"模型控制不住自己的执行边界"的问题。比如：最大循环轮次——模型不会主动停下来，必须由代码强力终止；工具参数校验——模型输出的 JSON 可能缺字段、字段值可能越界，必须由代码拦截；路径沙箱——模型可能写出 `../../etc/passwd` 这样的路径，必须由操作系统级校验拦截；敏感信息脱敏——即使模型把 API key 打到了输出里，在写入磁盘之前代码会把它替换掉。

我学到一个很重要的教训，是从 Fable 5 的系统提示词分析里获得的：约束要分层。最硬的安全规则——比如不允许访问工作区以外的文件——用代码强制，模型想突破也突破不了。中间的执行边界——比如步数上限、超时——用代码兜底，但 prompt 也告诉模型这些限制存在，让它自己心中有数。最软的体验规则——比如输出不要太啰嗦、改动代码前先读文件——主要靠 prompt 引导，因为这类问题不会造成安全风险，只需要行为矫正。

这两者的关系就像交通规则里的"实线"和"虚线"。Prompt 约束是虚线——你可以建议模型不要压实线变道，但它有时候还是会压。Harness 约束是实线加护栏——你想压也压不过去。两套东西互补，才能让 Agent 既好用又安全。

**追问防御**：

- *"所有安全规则都应该放代码里，为什么还要在 prompt 里重复说？"* → 两个原因。第一，提前告知可以减少无效调用——如果模型知道写文件需要审批，它就不会随便调用写文件工具，减少了被拦截的次数。第二，prompt 里的规则可以包含"为什么"，代码只能包含"是什么"。模型理解了原因，可以在类似场景中举一反三。
- *"Fable 5 是什么？"* → Claude 的最新模型 Fable 5 的系统提示词。我分析了它大概一千六百行的完整提示词，总结出了它的设计模式和工程思路，包括分层约束、决策树、反例教学这些方法论，然后迁移到了 Page 的设计里。

---

#### Q6：「控制循环你是怎么设计的？为什么不用传统的 ReAct 模式？」

**面试官可能会这样问**："Agent 的主循环你是怎么写的？有什么特别的设计考量吗？"

**你可以这样回答**（约 1 分钟）：

控制循环的核心就是一个 while 循环，每轮做四件事：拼上下文、调模型、解析输出、执行工具。但设计上我做了三个特别的选择。

第一个选择是"信任模型的内部推理能力"。传统的 ReAct 会要求模型显式输出一个"思考"步骤——先写"Thought: 我认为应该先读文件"，再写"Action: read_file"。这有两个问题：一是浪费 token——模型已经在脑子里推理过了，非要它写出来是多余的消耗；二是增加解析复杂度——你需要额外处理 Thought 和 Action 的边界。我的做法是不要求显式思考步骤，让模型自己决定直接输出工具调用还是最终答案——格式简洁，解析逻辑也简单。这个设计的底气来自一个观察：现在的强模型——不管是 Claude 还是 GPT——内部推理能力已经足够强，不需要用显式的思考步骤来"强迫"它思考。

第二个选择是"双重终止保障"。Agent 什么时候停下来？第一重靠模型自己判断——它觉得任务完成了，输出 final 答案，这是正常的业务终止；第二重靠 Harness 的硬性兜底——最多 20 步、最多 3 次重试，到了就强制结束。为什么要双重？因为模型会有幻觉——它可能觉得自己做完了但其实没做完，或者它陷入了"执行→不满意→再执行→还是不满意"的循环。代码层的兜底保证即使模型判断失误，也不会无限跑下去。

第三个选择是"把控制流和业务逻辑分离"。循环本身是一个很薄的壳——只负责"当前有没有达到终止条件，没有就继续"。拼 prompt、调模型、执行工具这些具体的操作全部委托给外围模块。这样做的结果是：循环的逻辑非常清晰，容易测试，容易改。

**追问防御**：

- *"不显式要求思考步骤，你怎么保证模型的推理质量？"* → 通过 System Prompt 来引导，而不是通过格式来强制。ReAct 最初是为弱推理能力模型设计的——那时候如果不强迫模型在输出里展示推理过程，它真的会跳过推理直接瞎输出。但现在的模型不一样了，你在 prompt 里告诉它"先读文件理解问题、再定位代码、再修改、再验证"，它内部就会按这个流程推理，不需要写在输出里。
- *"为什么默认最多 6 个工具步骤？"* → 6 是当前可配置的安全基线，不是理论最优值。固定 Benchmark 会按任务复杂度单独设置 2～6 步，避免简单任务获得无上限预算；后续再用 3/6/9 步敏感性实验观察成功率、工具步数和无效调用的变化。面试时应强调“可配置和可评测”，不要把 6 说成普遍最优值。

---

### 8.4 上下文治理与记忆系统

---

#### Q7：「上下文太长了怎么办？你的治理方案是什么？」

**面试官可能会这样问**："大模型的上下文窗口是有限的，你是怎么在有限的空间里把最重要的信息喂给模型的？"

**你可以这样回答**（约 1.5 分钟）：

这个问题我从两个维度来解决：一个是"空间怎么分"——把 prompt 拆成五段，每段有独立预算；另一个是"东西怎么剪"——超预算时按优先级压缩，压缩也不是一刀切，是针对每段内容的特点做不同的取舍。

先说分段。普通的做法是"把能塞的都塞进去，超了就删最早的"，这相当于用一个麻袋装所有东西，超重了就从底下开始扔。我的做法更像是一个带了多个分格的行李箱——系统指令放一格、当前工作记忆放一格、相关历史笔记放一格、对话记录放一格、当前需求放一格。每个格子有自己的容量配额。这样做的好处是：你不会因为对话历史太长而把系统指令也挤出上下文窗口，每个格子的内容独立管理。

再说裁剪。当我发现整个拼出来的 prompt 超预算了，我不会一刀切地删除，而是按一个优先级顺序去压每个格子的配额：先压"相关笔记"——这是锦上添花的东西，丢了只是少一些背景信息；再压"对话历史"——旧的对话压缩掉，保留最近几轮；再压"工作记忆"和"系统指令"——这是模型的"基础知识"，不到万不得已不压；"当前需求"——永不压缩。每次只压一个格子，压完之后重新渲染所有内容，还超就再压下一个格子。

最后说智能压缩。不是在文本上做简单的截断——对话历史里最占地方的是文件读取结果和工具执行输出。对这些我做了专门处理：同一个文件如果被反复读了多次，第二次到第 N 次全部丢弃，只保留第一次的摘要；shell 命令的输出如果很长，只保留前三行；普通的对话文本超过六十个字符就截断。这三招加起来，在十二组不同长度的测试场景里，平均压缩了 16%，最高的场景压缩了 33%。关键是——当前任务的信息一条没丢。

**追问防御**：

- *"万一系统指令也超预算了呢？"* → 系统指令是最后一道防线。如果连它都超了，会触发一个 workspace 不匹配的检查点，告诉模型"现在的运行环境和之前不一样了"，让模型意识到上下文已经退化。这至少保证了模型知道自己在"信息不全"的状态下工作。
- *"为什么不用向量检索来做上下文？"* → 向量检索适合"找相关信息"，但不适合组织对话的完整流程。Agent 需要的不只是"和当前问题相关的片段"，还需要"我上一轮做了什么、这一轮应该继续做什么"这样的连续上下文。分段预算更适合这种顺序化的需求。

---

#### Q8：「上下文和记忆是什么关系？你在 Page 里是怎么区分和协同的？」

**面试官可能会这样问**："上下文窗口和记忆系统听起来都在管'信息'，它们有什么区别？为什么要分开？"

**你可以这样回答**（约 1.5 分钟）：

用一个比喻来说：记忆是"仓库"，上下文是"配送包裹"。记忆存储了所有的历史信息——对话记录、文件摘要、过程中的发现、长期的项目知识。但这些东西不会自动进入模型的视野——模型每次推理时只能看到"这一次你塞给它的东西"，这就是上下文。

很多人做 Agent 的时候会犯一个错误：把整个记忆一股脑全塞进上下文。结果就是 token 瞬间打满，模型被冗余信息淹没，甚至直接报错。Page 的做法是：记忆系统负责"存"和"检索"——决定哪些信息值得保留、怎么组织、怎么检索；上下文系统负责"选"和"装"——每一轮从记忆中挑选最相关的内容，按预算组装成一个模型当下能处理的包裹。

具体来说，Page 的记忆系统有四样东西。第一样是"当前工作台"——当前任务是什么、最近读了哪些文件。这是每轮都要告诉模型的，量很小，是模型当下最需要知道的"状态"。第二样是"文件摘要"——模型读过的文件的核心内容，用一两行总结。模型下次需要同一个文件的信息时，从摘要就能知道大概，不用重新读取。最关键的一点是，摘要是带"新鲜度标记"的——存储时记录了文件的哈希值，每次使用前重新校验，文件被外部修改了，摘要自动失效。第三样是"发现笔记"——模型在执行过程中发现的关键事实，比如"第三行有个 bug"、"SECRET_KEY 需要脱敏"，这些是模型自己的分析结论，不是文件原文。第四样是"长期记忆"——跨会话持久化的项目知识，写在磁盘上，重启不丢失。

这四样东西通过两个渠道进入上下文：系统指令后面的"Memory"段展示当前状态（像仪表盘），另一个"Relevant memory"段按关键词检索出跟当前问题相关的历史笔记（像搜索引擎）。

效果呢？在十二个依赖记忆的任务里，follow-up 阶段，模型重复读同一个文件的次数从六十次降到了零次。因为它从工作台的记忆里就能看到"这个文件我已经读过了，摘要是什么"，不需要再去读一遍。而且即使对话历史因为上下文裁剪被压缩了，记忆里的摘要还是保留着的——记忆和对话历史是独立存储的，这一点非常关键。

**追问防御**：

- *"为什么不直接用向量数据库存所有记忆？"* → 规模决定方案。Page 的场景是单个开发者用几个小时到一天，记忆规模是几十条笔记和十几个文件摘要。在这种规模下，关键词匹配足够用，引入向量数据库是过度设计。而且在"零依赖"的约束下，不引入额外的数据库也降低了部署门槛。
- *"文件摘要失效了模型怎么办？"* → 失效的摘要直接不出现在 prompt 里。模型看到"摘要不存在"，自然就会去重新读文件。这比给模型一个过期的摘要让它基于错误信息做决策要好得多。

---

#### Q9：「文件摘要会不会过期？你怎么保证模型不会基于旧信息做决策？」

**面试官可能会这样问**："模型读了文件存了摘要，然后用户在 IDE 里改了文件——模型怎么知道摘要已经过时了？"

**你可以这样回答**（约 1 分钟）：

文件摘要是 Page 记忆系统里唯一有主动校验机制的组件——因为文件内容会被外部修改，所以必须检测"过期"。

机制很简单：每次模型读完一个文件，Page 会存两个东西——文件的摘要（前几行的关键内容）、以及文件当时内容的哈希值。下次用这个摘要之前，重新算一遍文件的哈希值——跟之前存的一样，说明文件没变，摘要可信；不一样，说明文件被改过了，摘要作废，不放进 prompt。

所以模型会看到两种情况：要么看到一个有效的摘要，知道"这个文件里有这些关键信息"；要么什么都看不到，那它就知道"我需要重新读这个文件"。不存在"基于旧信息做出错误决策"的情况——因为旧信息根本不会出现在模型的视野里。

这个设计还有一个额外的好处：它跟 Page 的检查点恢复机制用的是同一套哈希校验逻辑。检查点恢复时判断"关键文件有没有被外部修改"，用的就是记忆系统里的文件哈希。两个机制互补但一致——不会出现"检查点说文件变了但记忆还在用旧摘要"的情况。

**追问防御**：

- *"如果文件特别大，每次哈希不慢吗？"* → 只哈希最近访问过的文件——最多八个。不是对整个项目做全量扫描。而且写入文件摘要和校验摘要都是在意外的时机——要么在每次 prompt 组装时，要么在初始化恢复时。不是在工具执行的热路径上，不会有性能影响。
- *"摘要本身能代替重新读文件吗？"* → 不能，摘要只是"提醒"。它的设计目标就是让模型知道"这个文件大概是关于什么的，里面有哪些关键词"，而不是代替完整阅读。真正需要细节的时候——比如要修改某个函数的具体实现——模型仍然需要重新读文件。摘要解决的是"不需要读就不读"的问题，不是"需要读也可以不读"的问题。

---

### 8.5 安全防护与系统韧性

---

#### Q10：「工具调用安全你是怎么保证的？能具体说说路径沙箱吗？」

**面试官可能会这样问**："agent 可以执行 shell 命令、修改文件——你怎么防止它搞破坏？" / "如果模型写了一个 ../../ 路径去访问系统文件，你怎么拦截？"

**你可以这样回答**（约 1.5 分钟）：

安全问题不能靠 prompt 来解决。Prompt 可以说"不要修改工作区以外的文件"，但模型有可能不听——它只是在预测下一个 token，不会真的理解"安全"的含义。所以 Page 的每层安全都是代码级别的强制拦截。

我设计了一套六层安检门，每次工具调用都要依次穿过这六道。任何一层不通过，工具就不会被执行，返回一个带精确错误码的拒绝结果。六层分别是：

第一层，白名单。管理员启动 Page 时可以指定"这个 session 只允许用读文件和搜索这两个工具"，那就真的只有这两个能用。这是会话层面的用户限制。

第二层，存在性。模型有时候会"幻想"出一个工具——比如它以前在别的系统里用过 delete_all_files，就以为 Page 也有。这一层检查你要调用的工具是不是真的在工具注册表里。不在？直接拒绝。

第三层，参数校验——这是整个安检系统最核心的一层。每个工具的参数都有明确的约束：读文件的行范围必须合法、shell 的超时必须在 1 到 120 秒之间。但最关键的是路径沙箱——所有涉及文件路径的操作，都要经过一个八行的函数：先把相对路径拼到工作区根目录下，然后解析掉所有的符号链接和 `../` 穿越，最后用操作系统级别的路径对比——如果解析后的真实路径不在工作区目录以内，直接抛异常，工具调用被拦截，同时打上"路径逃逸"的安全事件标记。

第四层，防重复。模型有时候会陷入一个循环——执行一个工具、看结果、不满意、用完全相同的参数再执行一次。Page 检测最近两次工具调用：如果名称和参数完全一样，说明模型在没有新信息的情况下做了一模一样的事——这是死循环的强信号，直接拦截。为什么恰好是两次而不是三次？因为第一次调用时你还没有"是否需要重复"的信息，第二次还没有新信息就说明问题了，等到第三次已经浪费了一次调用。

第五层，审批。所有危险的工具——写文件、改文件、跑 shell、委托子 agent——都需要经过审批。三种模式：auto（全自动批准，适合你盯着看的时候）、never（全拒绝，适合只读场景）、ask（弹窗让用户确认）。还有一个 read_only 模式，无条件拒绝所有写操作。

第六层，快照对比。在工具执行前后，对整个工作区做全量文件哈希。前后对比的差异能告诉你：哪些文件被改了、哪些是新增的、哪些被删了。这个信息回答了一个关键问题——"工具执行真的产生了预期的效果吗？"它还能识别部分成功——比如 shell 命令失败了，但过程中生成了 coverage 报告文件，那这次执行不是彻底的失败，而是"部分成功"。

**追问防御**：

- *"路径沙箱能防符号链接逃逸吗？"* → 能。因为我在校验路径之前先调用了系统函数解析符号链接——解析之后拿到的是真实路径，再把真实路径和工作区做对比。符号链接只是"看起来在工作区内"，解析后的真实路径暴露了它的实际位置。
- *"那 run_shell 里面执行 `rm -rf /` 怎么办？"* → 路径沙箱只管文件操作 API，管不了 shell 内部。这就是为什么 shell 是危险工具，必须通过审批。同时 shell 的环境变量也是被白名单过滤的——子进程拿不到完整的系统环境变量。

---

#### Q11：「Agent 跑着跑着崩溃了怎么办？你的恢复机制怎么工作？」

**面试官可能会这样问**："进程崩溃、电脑重启、上下文超限被截断——这些情况下 agent 能继续之前的工作吗？"

**你可以这样回答**（约 1.5 分钟）：

可以，Page 的检查点机制就是为这个设计的。核心思想很简单：每次工具执行完，自动存一份"当前状态快照"到磁盘上。下次启动时，对比上次存的状态和现在的状态，判断能不能无缝继续。

那快照里存了什么呢？四样东西。第一样是"任务状态"——上次的目标是什么、卡在哪了、下一步该做什么、已经完成了什么。模型恢复时看到这些，就知道"我上次在修 bug，已经读了三份文件，下一步是改第二处代码"——可以直接接上。第二样是"关键文件的哈希值"——最近操作过的文件，每个文件存一份哈希。第三样是"运行时身份"——用的什么模型、工作目录在哪、审批策略是什么、允许用哪些工具、最大步数是多少，一共十一个维度。第四样是"版本号和链条"——当前快照的 ID 和上一个快照的 ID，形成一条链。

实际上 Page 的每次 ask 调用至少产生一个检查点，每多一次工具调用就多一个检查点。这些检查点全部存在同一个 session 文件里，通过 ID 链串联起来。

恢复的时候，逻辑像一条流水线：首先清理那些"文件已经变了"的旧文件摘要——这一步很重要，如果不清，等会用旧摘要去对比新文件会得出错误的结论。然后看有没有检查点——没有就是新 session，正常开始。再检查版本号——如果是旧版本的检查点格式，放弃恢复，从零开始。然后遍历每个关键文件，重新算哈希——发现任何一个文件的哈希值变了，就把这个文件标记为"可能过期"。最后对比十一个运行时身份维度——模型换了？策略变了？任何一个不一致就记录。

最终的结论有三种：文件没变、身份也没变——"完全有效"，无缝继续；文件变了——"部分过期"，告诉模型"以下文件可能被外部修改了，去重新读一下"；身份变了——"环境不匹配"，告诉模型"运行环境和上次不一样了，重新评估"。

设计上有两个关键考量。第一，判断"文件变了"比判断"环境变了"的优先级更高——如果文件变了，报"部分过期"让模型重新读文件，读完文件模型自然会意识到环境也变了，比先报"环境变了"让模型困惑更高效。第二，如果一个文件都没变，但身份变了，说明环境变了但文件还是原来的——模型可以相信之前读的文件内容，但不能相信之前的运行假设。

简历里说的十个恢复场景，其实就是三种大场景的细分：上下文超预算被压缩的三种情况、进程中断或崩溃的四种情况、文件被外部修改的三种情况。其中文件漂移的识别率是 100%——因为用的是 sha256 哈希对比，不会漏掉任何变化。

**追问防御**：

- *"为什么不做文件版本回滚？检查点不能 rewind 吗？"* → 检查点不是"保存点"，是"状态快照"。rewind 意味着要把被修改的文件恢复到之前的版本——这是 git 的职责，不是 agent 框架该做的事。Page 只追踪"文件被改了"这个事实，不管理文件版本。
- *"会话结束后检查点有什么用？"* → 主要是审计。你可以通过检查点链追溯整个 session 的每一步操作——哪个工具被调用了、在哪个时刻文件状态发生了变化、恢复时检测到了什么问题。这对调试和复盘非常有价值。

---

#### Q12：「敏感信息泄露你怎么防？比如 API key 不小心被打到日志里？」

**面试官可能会这样问**："agent 执行过程中可能会接触到密钥、token 这些敏感信息，你怎么保证不会泄露？"

**你可以这样回答**（约 1 分钟）：

敏感信息防护不能只靠"告诉模型不要泄露"——prompt 层面的约束对这种事基本没用。Page 做了两道代码级的防线。

第一道防线是"输出脱敏"。在每次工具执行的结果写入磁盘之前——不管是写到事件追踪日志里还是写到运行报告里——我先扫描一遍输出内容。如果发现其中包含已知格式的 API key——比如 `sk-ant-api-` 或 `ollama-` 开头的密钥模式——直接用红色占位符替换掉。同时我还会检查环境变量：如果某个环境变量的名字包含 API_KEY、TOKEN、SECRET 这类关键词，它的值在任何输出中出现都会被替换。这不是事后检查，是写入磁盘前的自动过滤。

第二道防线是"Shell 环境隔离"。当 agent 通过 shell 执行命令时，传给子进程的不是当前系统的完整环境变量，而是一份白名单过滤后的环境。只有白名单里明确列出的变量——比如 PATH、PWD——才会被传给子进程。你的 ANTHROPIC_API_KEY 虽然在当前进程的环境变量里，但 shell 子进程根本看不到它。这意味着即使模型在 shell 里执行了 `env | grep API_KEY`，也输出不了任何东西。

两道防线覆盖了两条泄露路径：输出到文件（脱敏）和传给子进程（白名单）。两者独立生效，互不依赖。

**追问防御**：

- *"能防所有格式的密钥吗？"* → 不能。目前脱敏是基于已知密钥格式的正则匹配，如果有人在代码里硬编码了一个自定义格式的密码，可能漏掉。但 Shell 环境隔离这层不依赖格式识别——不管密钥长什么样，子进程直接拿不到。两层互补提高了覆盖率。
- *"为什么不是一开始就不让模型接触敏感环境变量？"* → 模型本身可能需要使用 API key 来调用另一个模型——比如 delegate 子 agent 的时候。所以不能让模型完全接触不到密钥，但可以保证密钥不会"泄露"到日志和子进程里。

---

### 8.6 评测思维与工程反思

---

#### Q13：「你怎么评价你做的这个系统好不好？评测是怎么设计的？」

**面试官可能会这样问**："你做了这么多模块——你怎么证明每个模块真的有用？怎么证明系统没有退化？"

**你可以这样回答**（约 1.5 分钟）：

评测 Agent 系统最大的难点在于——系统的行为是三个东西的叠加：模型能力、系统设计、随机性。如果你不把这三者拆开，所有评测数字都是无法解释的。你说"任务通过率 85%"，到底是模型变聪明了还是你的系统变好了？是这次运气好还是真的有效？

Page 的评测体系统了一个原则来回应这个问题：**每一层评测只改变一个变量，其余全部锁定**。

我把评测拆成四层，分别回答四个问题。

第一层叫"框架合约回归"。核心思想是：如果我用一个完全确定性的"假模型"替换真实的大模型，Agent 的行为也应该是完全确定的。这个假模型其实就是一个预设的输出序列，覆盖循环、解析、工具校验和记忆更新。跑不过就是框架代码有 bug，没有"模型表现不稳定"这种借口。

第二层叫"模块收益评测"。同一个任务跑两遍，唯一的区别是某个功能开关。比如十二个记忆任务各重复五次，有记忆时 follow-up 累计重复读文件是零，无记忆时是六十。同样，上下文用十二组配置验证压缩，恢复用十个场景验证边界。这一层用单变量对照确保差异来自被测模块。

第三层叫"真实 Agent Eval"。保留固定任务、工具限制、步数和 verifier，只把 FakeModel 换成指定 Provider，记录成功率、Token、时延、协议、stop reason 和失败分类。真实调用必须受总运行次数和费用上限控制；当前仍待用户授权，不能拿 FakeModel 数字冒充。

第四层叫"运行工件聚合"。每次 agent 跑完会留下任务状态、完整事件流和运行摘要。聚合这些文件可以发现工具失败率、平均步数或压缩触发率的趋势，但不直接证明因果关系。

四层关系可以记成：框架合同、模块收益、真实任务表现、长期运行观测。

**追问防御**：

- *"为什么不用 LLM-as-judge？"* → LLM-as-judge 自带不确定性，一个答案让模型评两次可能得出不同的分数。它适合评测"这个回答好不好"这种主观判断，不适合评测"这个 while 循环退出的条件对不对"这种客观事实。框架回归必须是确定性的。
- *"十二个任务是不是太少了？"* → 十二个任务确实不是大规模评测。但这一层的目的是建立基线——验证核心链路（读→改→写→验证）的合约稳定性。每新增一个模块，第二层的对照实验会用更多的任务来量化收益。

---

#### Q14：「这个项目里你踩过什么坑？怎么解决的？」

**面试官可能会这样问**："开发过程中有什么让你印象深刻的技术难题或翻车经历吗？"

**你可以这样回答**（约 1 分钟）：

说两个让我印象很深的坑。

第一个是防重复检测的"隐形 bug"。我在代码里实现了防重复逻辑——检测最近两次工具调用是不是完全一样。单元测试全过了，但集成测试里永远不触发。我查了半天发现原因：防重复检测依赖对话历史里的工具事件记录，但工具执行器本身不负责往历史里写记录——记录是由外层的控制循环在工具执行完之后才写入的。所以测试工具执行器的时候，历史里永远是空的，防重复永远不会触发。这个坑让我深刻理解了"单元测试通过不代表系统工作正常"——模块之间的交互依赖，只有集成测试才能暴露。后来我改了测试方式，手动模拟控制循环的行为来构造历史记录。

第二个是检查点链的设计纠结。一开始我设计检查点的时候，下意识地觉得应该支持"回退"——给每个检查点存一个父节点引用，然后做一个 rewind 功能。写完之后发现从来没有真正用到过 rewind——因为 rewind 意味着要把文件系统恢复到之前的状态，而这应该是 git 的事情。后来我重新审视了整个设计，保留了链结构（因为它对审计有用——你可以通过父节点追溯整个 session 的每一步），但删掉了所有 rewind 相关的代码。这个经历让我学到了：不是你设计出来的所有能力都会被用到，有时候一个看似"完整"的设计其实是过度设计。

**追问防御**：

- *"还有其他坑吗？"* → 还有一个就是上下文压缩的逻辑一开始太保守了——我花了很大精力设计了一个复杂的"语义级压缩"，比如用模型来总结旧消息。后来发现对于本地代码助手来说，规则化的压缩（去重、截断、摘要化）在绝大多数场景下效果已经足够好，而且完全不需要额外调用模型，不花钱。这是我学到的另一课：在工程上，"够用"比"完美"更重要。

---

#### Q15：「如果让你带一个新人做类似的 Agent 项目，你会给他什么建议？」

**面试官可能会这样问**："假设团队里有个初级工程师要做 Agent，你会怎么指导他？"

**你可以这样回答**（约 1 分钟）：

我会给他三个建议，按优先级排。

第一个建议：**先把模型的"负面行为清单"列出来，再开始写代码**。很多人上来就开始搭框架、写循环、接模型。我的经验是，你应该先花一天时间，用一个最简单的 prompt 让模型去执行真实任务，然后记录它所有"翻车"的行为。它会编造文件内容、它会用不存在的工具、它会在改代码之前不读文件、它会在失败后原封不动地重试同一件事、它会输出格式错乱的 JSON 导致解析失败。你把这个清单列出来之后，你就知道你的 Harness 需要解决哪些问题了——每一条负面行为对应一个 Harness 的约束机制。这样的设计是从问题出发的，而不是从架构理论出发的。

第二个建议：**安全必须用代码强制，不能靠 prompt 建议**。这一点我反复强调，因为太多人犯过这个错误。你在 prompt 里说"不要修改工作区外面的文件"——模型有概率不听。你必须在代码里校验路径、你必须解析符号链接、你必须用操作系统级的 API 来比较路径。Prompt 是"软约束"，代码是"硬护栏"。任何可能造成不可逆后果的操作——写文件、删文件、执行 shell 命令——都必须经过代码层的安全检查。

第三个建议：**先用假模型把所有逻辑测通，再接入真模型**。很多人的开发流程是：写完代码 → 接真实大模型 → 跑一下 → 看到输出不对 → 不知道是代码有问题还是模型输出不稳定 → 反复改来改去。正确的流程应该是：写完一个模块 → 用假模型（就是预设好输出序列的假客户端）跑测试 → 测试通过说明代码逻辑正确 → 再接真实模型。这样你永远能区分"代码 bug"和"模型行为问题"。Page 的十七个核心测试用的全是假模型——不需要网络、不需要 token、每次运行结果完全一样。这大大加快了迭代速度，也让回归测试真正有意义。

**追问防御**：

- *"假模型能覆盖所有场景吗？"* → 不能。假模型的输出是人为构造的，和真实模型的输出分布完全不同。所以我说"先用假模型测逻辑"，不是说"只用假模型"。模块交互和整体表现还是需要真实模型来验证的。
- *"你对 Agent 框架的未来趋势怎么看？"* → 我觉得有两个方向。一个是"专业化"——不是做一个通用 Agent，而是为特定场景（代码、数据分析、客服）做深度优化。另一个是"标准化"——MCP 协议正在让工具生态标准化，未来的 Agent 框架可能更多像"编排层"，把标准化的模型、标准化的工具、标准化的记忆系统编排在一起，而不是什么都自己实现。

---

### 8.7 常见深度追问速查

以下追问在前面的问题中已经涉及，这里做一句话速记：

| 追问 | 一句话应答 |
|---|---|
| 为什么不用滑动窗口？ | 滑动窗口按时间删，分段预算按价值留——"旧的"不等于"不重要的" |
| 零依赖是不是噱头？ | 部署简单、可审计、可理解——三者都是真实工程收益 |
| ReAct 的 Thought 步骤为什么去掉？ | 强模型内部推理能力已经足够，显式思考浪费 token 且增加解析复杂度 |
| 跟 LangChain 的关系？ | 它的价值是快速原型，我的价值是深度理解——目标不同 |
| 路径沙箱的盲区？ | 管不了 shell 内部——所以 shell 要审批 |
| 为什么不用向量数据库？ | 规模不需要——几十条笔记关键词匹配足够，零依赖优先 |
| 三个 100% 可信吗？ | 确定性假模型 + 锁定环境 + 精确 verifier，不是运气是合约 |
| FakeModelClient 能模拟真实模型吗？ | 不能也不需要——它只测框架逻辑，不测模型行为 |
| 如果重新来过？ | 用 LangGraph 做控制流，保留自己写的安全层和上下文管理 |
| 最大的遗憾？ | 没有引入 Protocol 接口——鸭子类型写的时候爽，维护和重构成本高 |

---

> **背诵建议**：以上 15 道题覆盖了面试中约 90% 的问题。建议分 3 天背诵：第一天背 Q1-Q5（项目概述 + 设计哲学），第二天背 Q6-Q11（架构 + 治理 + 安全），第三天背 Q12-Q15（韧性 + 评测 + 反思）。背的时候不要死记，要用自己的话讲出来——面试官想听到的是一个真正做过这件事的人的自然表达，不是一篇背熟的稿子。


## 九、阿里面试暴露问题补强

> 这一章只补原文没有覆盖好的问题。回答统一按“结论 → 关键点 → 证据 → 边界”组织，口径以当前源码和 2026-09 离线工件为准。

### 9.1 最小 Agent 由哪四部分构成？Harness 在外层做什么？

**一句话结论**：最小 Agent 可以拆成模型、工具、状态和控制循环；Harness 是包在它们外面的工程控制层，负责把一次模型决定变成可校验、可恢复、可审计的执行。

**关键点**：模型负责决策，工具负责与仓库交互，Session/Memory/TaskState 保存状态，AgentLoop 串起“组上下文—请求模型—执行工具—记录结果”。Harness 还统一处理审批、步数预算、Checkpoint、Action Journal、Trace 和 Report。

**证据**：入口是 `Page.ask()`，实际循环在 `AgentLoop.run()`，工具统一经过 `ToolExecutor.execute()`；一次运行最终落盘 `task_state.json`、`trace.jsonl` 和 `report.json`。

**边界**：Page 是单进程、本地仓库、串行工具循环，不是分布式 Agent 平台。

### 9.2 当前属于 ReAct、Plan-and-Execute 还是自定义循环？

**一句话结论**：它更接近工程化的 ReAct 式自定义循环，不是独立 Planner 和 Executor 两阶段架构。

**关键点**：每轮模型根据当前上下文决定调用一个工具还是结束，工具结果进入下一轮；没有先生成完整计划再交给另一个执行器。`delegate` 只是受限的只读调查，不等于完整的 Plan-and-Execute。

**证据**：`AgentLoop.run()` 的循环顺序是 build prompt、model complete、parse、ToolExecutor、record、checkpoint。

**边界**：面试时可以说“ReAct-like”，不要说实现了论文原版 ReAct，也不要说已经具备多 Agent 规划器。

### 9.3 为什么没有把各种推理范式都实现一遍？

**一句话结论**：这个项目优先解决 Harness 的稳定性问题，而不是收集推理范式。

**关键点**：上下文膨胀、工具副作用、恢复和评测都是跨模型、跨推理范式的共性问题；先把控制面做稳，收益更容易隔离验证。新增复杂范式还会引入更多状态和评测变量。

**证据**：当前模块边界围绕 Context、Memory、Checkpoint、ToolExecutor、RunStore 展开；评测也分别锁定 Harness 合同和模块收益。

**边界**：如果任务复杂度证明需要显式规划，可以在模型决策层增加 Planner，但不会重写安全、状态和审计层。

### 9.4 模型 Token 如何转成原生 Tool Call？

**一句话结论**：Token 的生成仍由模型完成，Provider API 把符合工具约束的输出结构化，Adapter 再转换成 Page 内部统一的 `ToolCall`。

**关键点**：Page 先把七个工具的 name、description、JSON Schema 交给 Provider；OpenAI 返回 `function_call`，Anthropic 返回 `tool_use`；Adapter 解析 call id、工具名和参数，Runtime 只接收中立对象。

**证据**：`page/providers/tool_calling.py` 定义 `ModelResponse`、`ToolCall`、`ToolObservation`；`clients.py` 完成两类协议转换；`AgentLoop` 最终仍调用同一个 `ToolExecutor`。

**边界**：Provider 的结构化输出降低了解析歧义，但不能替代执行前白名单、参数校验和审批。

### 9.5 OpenAI Function Calling 与 Anthropic tool_use/tool_result 有什么区别？

**一句话结论**：语义相同，都是“模型提出工具调用、应用执行后回传结果”，主要差别在消息载体和关联字段。

**关键点**：OpenAI Responses API 用 function tool、`function_call`、`call_id` 和 `function_call_output`，可通过 `previous_response_id` 延续；Anthropic 用 `tools`、assistant `tool_use` 和 user `tool_result`，通过 `tool_use_id` 对应，并保留消息块序列。

**证据**：`OpenAICompatibleModelClient.complete()` 与 `AnthropicCompatibleModelClient.complete()` 分别组装 Provider 请求，但都返回 `ModelResponse(tool_calls=[ToolCall(...)])`。

**边界**：当前一次只执行一个 Tool Call；多调用会显式进入 retry，不会静默漏执行。

### 9.6 Tool 的 name、description、JSON Schema 各自解决什么问题？

**一句话结论**：name 负责路由，description 帮模型选工具，JSON Schema 约束参数形状。

**关键点**：name 必须与注册表一致；description 说明适用场景；Schema 描述字段、类型、必填项和额外字段策略。真正执行前，Page 还会做文件存在性、路径沙箱、数值范围等运行时校验。

**证据**：七个 Tool Spec 同时保留文本协议用的 `schema` 和原生协议用的 `input_schema`；`ToolExecutor` 再调用 `validate_tool()`。

**边界**：Schema 解决结构正确，不保证语义正确，例如合法路径仍可能不是用户真正想改的文件。

### 9.7 未知工具、缺参、非法 JSON、超时和执行失败怎么处理？

**一句话结论**：协议错误在解析层拒绝，工具错误在执行层转成结构化结果，Provider 错误终止当前运行并创建 Checkpoint。

**关键点**：未知工具和缺参不会触达底层函数；文本非法 JSON返回 runtime notice；原生非法 arguments 抛出受控解析错误；工具拒绝或失败带 `tool_error_code`；模型请求失败记录 `model_failed`。

**证据**：对应 Trace 可见 `model_parsed`、`tool_executed`、`model_failed`、`checkpoint_created`、`run_finished`；Report 保留 stop reason 和脱敏后的恢复信息。

**边界**：当前 Provider 只对部分网络/5xx 错误做有限重试，不承诺所有请求自动恢复成功。

### 9.8 为什么默认 max_steps=6？证据边界是什么？

**一句话结论**：6 是可配置的安全上限，不是理论最优值；当前离线任务只说明 6 足以覆盖固定任务集，并比 9 更保守。

**关键点**：12 个固定任务中，3 步通过 11 个，6 步和 9 步都通过 12 个；6 与 9 没有收益差异，最大实际工具步数都是 4。步数预算限制工具执行，最后仍保留一次只做总结的 finalization turn。

**证据**：`benchmarks/results/real-model-2026-09/step-budget-sensitivity.json`；3/6/9 共 36 次 FakeModel 运行。

**边界**：FakeModel 只验证预算和停机合同，不能证明真实模型在复杂仓库中 6 步最优；真实小样本需在费用授权后补跑。

### 9.9 MCP 当前为什么没接？如果接入放在哪一层？

**一句话结论**：当前不接 MCP 是主动控制范围；如果接入，应作为 Tool Registry 的外部工具来源，而不是绕过 ToolExecutor。

**关键点**：MCP 负责标准化工具发现和调用，Page 仍应把 MCP Tool 映射为内部 Tool Spec，继续经过 allowlist、Schema 校验、审批、Action Journal 和 Trace。这样扩展协议不会改变安全边界。

**证据**：当前 `build_tool_registry()` 是显式注册点，所有动作最终进入 `ToolExecutor.execute()`。

**边界**：项目没有实现 MCP 连接、鉴权、超时隔离和远端资源生命周期，简历不能写已支持 MCP。

### 9.10 Harness Regression、模块消融和真实 Agent Eval 有什么区别？

**一句话结论**：三者回答不同问题：系统合同有没有坏、某个模块有没有收益、真实模型能不能完成任务。

**关键点**：Harness Regression 用确定性 FakeModel 验证控制流和工件；模块消融只开关 Context/Memory/Recovery 中一个变量；真实 Eval 固定任务、模型、协议和 Verifier，统计任务表现、Token、时延和失败类型。

**证据**：`harness-regression-v2`、Context/Memory/Recovery artifact 与 Provider 实验脚本分开归档。

**边界**：FakeModel 的 100% 不能叫真实模型成功率；真实小样本也不能声称具有统计显著性。

### 9.11 如何证明项目所有权，而不是只会背模块清单？

**一句话结论**：用真实执行链、失败案例和取舍证明，而不是只报技术名词。

**关键点**：先从 `Page.ask()` 顺着调用链讲到 Provider、ToolExecutor、Checkpoint 和 RunStore；再讲一个能复现的失败及修复；最后说明为什么保留文本降级、为什么串行调用、为什么 6 只是安全上限。

**证据**：可以现场运行 `scripts/interview_demo.py --all`，打开对应 run 的三类工件，再定位到产生该事件的函数和测试。

**边界**：不熟悉或没实现的能力直接说明，例如 MCP、并行 Tool Call、分布式执行和真实大样本结论。

### 9.12 讲一个“现象 → 定位 → 原因 → 修复 → 防回归”的真实失败案例

**一句话结论**：离线预算实验在 Windows 上出现 GBK 解码异常，最后定位为两个不同的子进程读取点都依赖系统默认编码。

**关键点**：现象是 Verifier 运行期间 `_readerthread` 报 `UnicodeDecodeError`；先修评测 Verifier 后仍复现，说明还有第二条链路；继续定位到 Tool Shell 和 Workspace Git 探测；统一显式使用 UTF-8，并对异常字节使用 replace，随后 36 次实验无解码报错。

**证据**：修复位于 `evaluation/evaluator.py`、`tools.py` 和 `workspace.py` 的子进程调用；最终工件完整生成。

**边界**：`replace` 保证审计链不断，但可能替换极少数非 UTF-8 字节；若要逐字节无损，需要另存原始 bytes。

### 9.13 五张故障案例卡

#### 案例一：模型输出非法 Tool JSON

- **现象**：文本协议出现 `<tool>`，但内部不是合法 JSON。
- **Trace**：`model_parsed.kind=retry`，随后重新请求；超过重试上限则 `stop_reason=retry_limit_reached`。
- **定位**：检查 `Page.parse()` 和当轮原始模型输出。
- **处理**：不执行任何工具，向模型返回明确的 runtime notice。
- **防回归**：覆盖 malformed JSON、非对象 args、空工具名和空 final。
- **边界**：原生协议的 arguments 仍可能是非法 JSON，Adapter 必须独立校验。

#### 案例二：文件已经写入，但进程在 Journal commit 前崩溃

- **现象**：外部副作用已发生，Journal 仍停在 prepared，恢复后有重复写风险。
- **Trace/状态**：Action Journal 记录 action id、pre/post fingerprint 和 phase；恢复阶段产生 `recovery_reconciled`。
- **定位**：比较目标文件事实与 Journal 的预期副作用，而不是只看最后一条 History。
- **处理**：能确认已应用时跳过重复动作；无法确认时转 manual review。
- **防回归**：故障注入覆盖 prepared、applied、commit 前后的恢复路径。
- **边界**：任意 Shell 命令的外部副作用无法全部自动推断，因此保留人工确认分支。

#### 案例三：Resume 时 workspace 文件被外部修改

- **现象**：旧 Checkpoint 引用的文件摘要与当前文件 freshness 不一致。
- **Trace**：`checkpoint_created.trigger=freshness_mismatch`，Resume 状态为 `partial-stale`。
- **定位**：比较 Checkpoint key_files 中保存的 freshness 与当前哈希。
- **处理**：失效相关文件摘要，保留仍有效的任务状态，再创建新 Checkpoint。
- **防回归**：测试文件内容变化、运行身份变化和完整匹配三种状态。
- **边界**：未被记录为 key file 的外部变化只能通过 workspace fingerprint 或后续读取发现。

#### 案例四：模型超时或 Provider 请求失败

- **现象**：模型层抛出 HTTP、连接或超时异常，本轮拿不到可解析响应。
- **Trace**：`model_failed` 记录脱敏后的类型、错误和耗时，随后 `checkpoint_created`、`run_finished`。
- **定位**：区分 Provider/Environment 问题与 Tool/Verifier 问题。
- **处理**：有限重试后受控停止，保留 Session 和 Checkpoint，不伪造成功答案。
- **防回归**：Fake HTTP 覆盖 5xx、不可达、非 JSON 和无有效内容。
- **边界**：是否重试还应结合幂等性和费用；不能无限自动重跑。

#### 案例五：Context 保护段本身超过预算

- **现象**：即使可裁剪 History/Memory，也无法在不破坏当前请求等保护段的前提下满足总预算。
- **Trace**：`context_failed.error_code=protected_context_overflow`，并创建对应 Checkpoint。
- **定位**：看 prompt metadata 中各 section 预算与 protected section 实际长度。
- **处理**：停止模型请求并返回明确原因，不截断当前用户请求来制造一个“看似能跑”的 Prompt。
- **防回归**：构造保护段超预算测试，断言未调用模型且工件完整。
- **边界**：下一步可让用户缩小请求或提高预算，不保证任意超长输入自动压缩成功。

### 9.14 三档口述版本

#### 30 秒版

Page 是我为本地代码仓库做的一个轻量代码智能体。核心不是套模型，而是把模型接入、七类工具、上下文裁剪、分层记忆、Checkpoint 恢复和运行审计串成可控闭环。现在 OpenAI 和 Anthropic-compatible 后端都支持可选原生 Tool Calling，旧文本协议继续作为兼容和降级路径。离线评测里，Context 当前可复现平均压缩率是 16.36%，12 个记忆任务 follow-up 重复读文件从累计 60 次降到 0 次。

#### 1 分钟版

这个项目解决的是代码 Agent 长链路运行不稳定的问题。一次请求进入 `Page.ask()` 后，由 AgentLoop 组装分层上下文，请求模型决定调用工具还是结束；工具统一经过白名单、参数校验、路径沙箱、审批和 Action Journal，再把结果写入 Session、Memory、Checkpoint、Trace 和 Report。协议层同时支持旧的文本 Tool 格式，以及 OpenAI function call 和 Anthropic `tool_use/tool_result`，但执行层只有一套，所以 Provider 差异不会泄漏到安全边界。评测上我把确定性的 Harness Regression、模块消融和真实 Provider Eval 分开。当前 3/6/9 步离线实验是 11/12、12/12、12/12，因此默认 6 步只能解释为当前任务集上足够且更保守的安全上限。

#### 深挖版骨架

1. **入口**：CLI 装配 Workspace、Provider、SessionStore 和 Page。
2. **决策**：ContextManager 构造 Prompt；Provider 返回文本或统一 `ModelResponse`。
3. **执行**：AgentLoop 只接收中立 ToolCall，ToolExecutor 负责安全与副作用治理。
4. **状态**：History、Layered Memory、TaskState、Checkpoint 和 Action Journal 分工保存不同状态。
5. **审计**：RunStore 写三类工件；评测从原始 row、run id 和 verifier 聚合。
6. **边界**：串行单 Tool、本地单进程、无 MCP；真实模型数字必须与 FakeModel 结果分开。

### 9.15 最终推荐简历口径

- 原生协议路径已完成，因此可以保留 **Tool Calling**，面试时补充“OpenAI/Anthropic-compatible 原生协议 + 文本降级”。
- Context 使用当前可复现口径：12 组配置平均 Prompt 长度 `6994 → 5576`，平均压缩率 `16.36%`，最高 `33.59%`。
- Memory 的 `60 → 0` 必须说明是 **12 个任务 × 5 次重复的 follow-up 累计读取次数**。
- 3/6/9 结果是 FakeModel 预算敏感性验证，不写成真实模型成功率。
- 真实 Provider Eval 在 API 次数和费用未授权前不写完成数字。

## 附录 A：源码阅读检查清单

打印出来，读完一项打勾。

```
□ 1.  __init__.py + __main__.py       — 知道公开 API 有哪些
□ 2.  cli.py:main() + build_agent()   — 能画出装配链路
□ 3.  runtime.py:Page.__init__()      — 知道 Page 组合了哪些子系统
□ 4.  runtime.py:Page.ask()           — 知道顶层入口的参数和返回
□ 5.  agent_loop.py:AgentLoop.run()   — 能逐行解释 while 循环
□ 6.  runtime.py:Page.parse()         — 知道 <tool> / <final> / retry 的判断逻辑
□ 7.  context_manager.py:build()      — 知道 5 段 prompt 的组装流程
□ 8.  context_manager.py:reduction    — 知道裁剪优先级和算法
□ 9.  tool_executor.py:execute()      — 能画出六层校验链的流程图
□ 10. tools.py:validate_tool()        — 知道每个工具的参数校验逻辑
□ 11. tools.py:run_tool()             — 知道 7 个工具的底层实现
□ 12. features/memory.py              — 知道三层记忆的数据结构和更新时机
□ 13. checkpoint.py:evaluate()        — 知道四种恢复评估结果
□ 14. checkpoint.py:create()          — 知道 checkpoint 包含哪些字段
□ 15. security.py                     — 知道脱敏和白名单的机制
□ 16. task_state.py                   — 知道状态机的转换路径
□ 17. run_store.py                    — 知道 3 种工件的结构和写入方式
□ 18. providers/clients.py            — 知道 FakeClient 和至少一个真实 Client 的实现
□ 19. workspace.py                    — 知道 Git 快照怎么采集
□ 20. evaluation/ + benchmarks/       — 知道评测怎么跑
```

## 附录 B：测试运行检查清单

```bash
# 基础回归
□ pytest tests/test_pico.py -v --tb=short
□ pytest tests/test_agent_loop.py -v --tb=short

# 上下文治理
□ pytest tests/test_context_manager.py -v --tb=short

# 记忆系统
□ pytest tests/test_memory.py -v --tb=short

# 恢复机制
□ pytest tests/test_checkpoint.py -v --tb=short

# 工具安全
□ pytest tests/test_tools.py -v --tb=short
□ pytest tests/test_tool_executor.py -v --tb=short
□ pytest tests/test_safety_invariants.py -v --tb=long
□ pytest tests/test_security.py -v --tb=short

# 评测
□ pytest tests/test_evaluator.py -v --tb=short
□ pytest tests/test_metrics.py -v --tb=short

# 全量
□ pytest tests/ -v
```

## 附录 C：调试脚本模板

```python
"""
scratch/debug_resume_point.py — 调试脚本模板
放在项目根目录运行: python scratch/debug_resume_point.py
"""

import sys
import tempfile
from pathlib import Path

# 确保 page 在 PYTHONPATH 中
sys.path.insert(0, str(Path(__file__).parent))

from page import Page, FakeModelClient
from page.workspace import WorkspaceContext
from page.session_store import SessionStore


def debug_resume_point():
    """调试中断恢复的完整流程."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        session_dir = root / ".page" / "sessions"
        session_dir.mkdir(parents=True, exist_ok=True)

        # 创建一些文件
        (root / "a.py").write_text("x = 1\n", encoding="utf-8")
        (root / "b.py").write_text("y = 2\n", encoding="utf-8")

        # 预设模型输出：先读文件，再写文件，最后回答
        fake_outputs = [
            '<tool>{"name":"read_file","args":{"path":"a.py"}}</tool>',
            '<tool>{"name":"write_file","args":{"path":"c.py","content":"z=3\n"}}</tool>',
            "<final>Done.</final>",
        ]

        # 构建 agent
        workspace = WorkspaceContext.build(root)
        agent = Page(
            model_client=FakeModelClient(fake_outputs),
            workspace=workspace,
            session_store=SessionStore(session_dir),
            max_steps=4,
        )

        # 第一次运行
        print("=" * 60)
        print("第一次 ask()")
        print("=" * 60)
        answer = agent.ask("Create c.py based on a.py")
        print(f"答案: {answer}")

        # 检查 checkpoint
        print("\n" + "=" * 60)
        print("Checkpoint 状态")
        print("=" * 60)
        checkpoints = agent.session.get("checkpoints", [])
        for cp in checkpoints:
            print(f"  trigger={cp.get('trigger')}, "
                  f"goal={cp.get('current_goal', '')[:50]}, "
                  f"key_files={list(cp.get('key_files', {}).keys())}")

        # 模拟中断：手动修改 b.py
        (root / "b.py").write_text("y = 999\n", encoding="utf-8")

        # 第二次运行（模拟恢复）
        print("\n" + "=" * 60)
        print("第二次 ask()（模拟恢复）")
        print("=" * 60)
        agent2 = Page(
            model_client=FakeModelClient(["<final>Continued.</final>"]),
            workspace=WorkspaceContext.build(root),
            session_store=SessionStore(session_dir),
            max_steps=4,
        )

        # 观察恢复状态
        if hasattr(agent2, '_last_resume_state'):
            print(f"恢复状态: {agent2._last_resume_state}")

        answer2 = agent2.ask("Continue the task")
        print(f"答案: {answer2}")


if __name__ == "__main__":
    debug_resume_point()
```

---

> **使用建议**：
> 1. 先按附录 A 的检查清单过一遍全部源码（预计 6-8 小时）
> 2. 每读完一个模块，跑对应的测试，在关键位置打断点单步跟踪
> 3. 读到贡献点相关的源码时，对照本文的"面试回答准备"部分，用自己的话组织一遍
> 4. 最后按附录 C 写 2-3 个调试脚本，把核心流程手动跑通
> 5. 面试前一天，只看第八章的面试问答部分，确保关键数字和逻辑烂熟
