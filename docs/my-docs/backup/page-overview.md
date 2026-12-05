# Page 项目源码深度分析

> 作者视角：资深 AI Agent 工程师 / 后端架构师 / 源码阅读导师
> 分析日期：2026-06-25
> 项目：page — A small local coding agent harness
> 代码规模：~3160 行 Python，零外部依赖

---

## 项目一句话总结

**Page 是一个零外部依赖、工具白名单制、带上下文预算控制和会话恢复的本地 Coding Agent Harness（Agent 执行框架）。**

---

## 目录

1. [项目整体定位](#一项目整体定位)
2. [项目目录结构地图](#二项目目录结构地图)
3. [核心架构分析](#三核心架构分析)
4. [AgentHarness / Agent 执行流程重点分析](#四agentharnessagent-执行流程重点分析)
5. [关键抽象和设计思想](#五关键抽象和设计思想)
6. [源码阅读路线](#六源码阅读路线)
7. [用一个具体例子串起来](#七用一个具体例子串起来)
8. [项目优点、缺点和可改进点](#八项目优点缺点和可改进点)
9. [我应该重点学习什么](#九我应该重点学习什么)
10. [最终总结](#十最终总结)

---

## 一、项目整体定位

### 1.1 这个项目是做什么的？

**Page 是一个轻量级本地 Coding Agent Harness**（Agent 执行框架）。它像一个"跑在终端里的 AI 程序员"：先读取当前 Git 仓库的状态（分支、最近提交、项目文档），再在一个受限的工具集合内读文件、改文件、跑命令，并把每一步的可审计证据（task_state、trace、report）落盘到 `.page/runs/` 目录。

核心流程可以浓缩为一句话：**"在你本地仓库里工作的命令行 AI 助手，不是聊天窗口。"**

### 1.2 它解决了什么问题？

| 问题 | Page 的解法 |
|---|---|
| LLM 不知道当前仓库状态 | 用 `WorkspaceContext` 采集 Git 信息并注入 prompt |
| LLM 输出不可控、不安全 | 强制 `<tool>` / `<final>` 双格式解析，工具白名单制 |
| 多次调用之间状态丢失 | Session（`session.json`）+ Checkpoint 体系 |
| 工具执行缺乏审计 | 每次 run 输出 `task_state.json` + `trace.jsonl` + `report.json` |
| 上下文膨胀导致 token 浪费 | `ContextManager` 的分段预算控制 + 历史压缩 |
| 敏感信息（API Key）泄露 | Security 模块的系统级脱敏 + 环境变量白名单 |
| 多 Provider 切换困难 | 统一 `complete()` 接口的 Adapter 层，抹平不同 API 差异 |
| 长时间任务中断后无法恢复 | Checkpoint 新鲜度检测 + `--resume` 机制 |

### 1.3 属于哪一类项目？

**Agent Harness（Agent 执行框架 / Agent Runtime）**，同时包含以下子类别特征：

- ✅ **Agent Harness**：`Page` 类本身是"套在模型外面的控制循环"，提供执行环境而非智能体本身
- ✅ **Tool Calling Framework**：`tools.py` 定义工具注册、校验、执行，`tool_executor.py` 提供安全闸口
- ✅ **Context / Memory 管理**：`context_manager.py` 负责 prompt 组装与预算控制，`features/memory.py` 提供三层记忆
- ✅ **CLI 本地 Agent**：支持 one-shot 和交互式 REPL 两种模式
- ⚠️ **Multi-Agent**：仅支持受限的 `delegate` 子 Agent（只读、步数限制、深度限制）
- ❌ **Workflow / Pipeline Engine**：当前版本没有工作流引擎
- ❌ **Web UI / API Server**：纯命令行工具

### 1.4 和普通 Chatbot / 普通 API 项目的本质区别

| 维度 | 普通 Chatbot / API 项目 | Page |
|---|---|---|
| **交互模式** | 一问一答，无状态 | 多轮 ReAct 循环，有状态 |
| **工具执行** | 无，或简单函数调用 | 结构化工具白名单 + 参数校验 + 审批 + 快照对比 |
| **上下文管理** | 纯历史消息列表 | Workspace + Memory + History + Checkpoint 四层上下文 |
| **状态管理** | 无 | TaskState 状态机 + Session 持久化 |
| **安全边界** | 无 | 路径沙箱（防 "../" 逃逸）+ 环境变量脱敏 + 三级审批策略 |
| **可审计性** | 无 | trace.jsonl（事件流）+ task_state.json（状态快照）+ report.json（运行摘要）|
| **故障恢复** | 不支持 | Checkpoint 体系，支持 `--resume` 和 `--resume latest` |
| **外部依赖** | 通常依赖多个框架 | **零外部依赖**，仅用 Python 标准库 |

### 1.5 最核心的抽象

1. **`Page` 类**（`runtime.py:53`）— Agent 运行时本体，组合了所有子系统的协调对象
2. **`AgentLoop` 类**（`agent_loop.py:12`）— 纯控制循环："感知 → 决策 → 行动 → 记录"
3. **`ToolExecutor` 类**（`tool_executor.py:37`）— 工具执行的统一安全闸口，六层校验链
4. **`ContextManager` 类**（`context_manager.py:41`）— Prompt 组装与分段预算控制
5. **`ModelClient` 接口**（`providers/clients.py`）— 统一 `complete()` 方法，鸭子类型抹平 Provider 差异

---

## 二、项目目录结构地图

### 2.1 完整目录树

```
page/                              # 项目根目录
│
├── 📄 pyproject.toml              # 项目配置（零外部依赖！dependencies = []）
├── 📄 README.md                   # 项目说明、安装、使用、Provider 配置
├── 📄 .env.example                # 环境变量模板
├── 📄 .gitignore                  # Git 忽略规则
├── 📄 uv.lock                     # uv 依赖锁文件
│
├── 🔴 page/                       # 【核心源码包】
│   ├── 📄 __init__.py             #   公开 API：导出 Page、各种 Client、build_agent 等
│   ├── 📄 __main__.py             #   python -m page 入口（5 行）
│   │
│   ├── 🔴 cli.py                  #   CLI 层：argparse → 装配 ModelClient + Workspace + Page
│   ├── 📄 config.py               #   .env 文件解析 + 环境变量读取（自实现，零依赖）
│   │
│   ├── 🔴 runtime.py              #   【最核心】Page 类（779 行）：Agent 运行时本体
│   ├── 🔴 agent_loop.py           #   AgentLoop 类（239 行）：ReAct 主控制循环
│   ├── 🔴 context_manager.py      #   ContextManager（509 行）：prompt 组装 + 预算控制
│   │
│   ├── 🔴 tools.py                #   工具定义/注册/校验/执行（283 行）
│   ├── 🔴 tool_executor.py        #   ToolExecutor（160 行）：工具执行安全网关
│   ├── 📄 tool_context.py         #   ToolContext（21 行）：传给工具函数的窄上下文
│   │
│   ├── 📄 prompt_prefix.py        #   System Prompt 前缀构建 + 工具签名
│   ├── 📄 workspace.py            #   WorkspaceContext：Git 仓库状态快照
│   │
│   ├── 📄 checkpoint.py           #   Checkpoint 创建、恢复状态评估
│   ├── 📄 task_state.py           #   TaskState：单次 ask() 的状态机
│   ├── 📄 run_store.py            #   RunStore：运行工件（task_state/trace/report）落盘
│   ├── 📄 session_store.py        #   SessionStore：session JSON 持久化
│   ├── 📄 security.py             #   敏感信息脱敏 + shell 环境变量白名单过滤
│   │
│   ├── 🟡 features/               #   【可选运行时能力】
│   │   ├── __init__.py
│   │   └── memory.py              #   LayeredMemory：短期/情节/持久三层记忆
│   │
│   ├── 🟡 providers/              #   【模型后端适配层】
│   │   ├── __init__.py
│   │   └── clients.py             #   FakeClient / OllamaClient / OpenAIClient / AnthropicClient
│   │
│   └── 🟡 evaluation/             #   【Benchmark 评测】
│       ├── __init__.py
│       ├── evaluator.py           #   评测运行器
│       └── metrics.py             #   指标计算
│
├── 🟡 tests/                      # 测试（17 个文件，覆盖良好）
│   ├── test_page.py               #   核心集成测试（65KB，最全面）
│   ├── test_agent_loop.py         #   AgentLoop 控制循环测试
│   ├── test_context_manager.py    #   Context 组装测试
│   ├── test_tools.py              #   工具定义测试
│   ├── test_tool_executor.py      #   工具执行器测试
│   ├── test_safety_invariants.py  #   安全不变量边界测试
│   ├── test_memory.py             #   分层记忆测试
│   ├── test_checkpoint.py         #   Checkpoint 测试
│   ├── test_security.py           #   安全脱敏测试
│   ├── test_task_state.py         #   状态机测试
│   ├── test_run_store.py          #   运行存储测试
│   ├── test_session_store.py      #   会话存储测试
│   ├── test_allowed_tools.py      #   工具白名单测试
│   ├── test_prompt_prefix.py      #   Prompt 前缀测试
│   ├── test_public_api_contract.py #  公开 API 契约测试
│   ├── test_evaluator.py          #   评测器测试
│   └── test_metrics.py            #   指标计算测试
│
├── 🟢 examples/                   # 示例
│   └── mini-page/                 #   【教学版简化实现】~200 行 vs 原版 ~3000 行
│       ├── mini_page/
│       │   ├── runtime.py         #     简化版 Page（40 行）
│       │   ├── agent_loop.py      #     简化版 AgentLoop（55 行）
│       │   ├── context_manager.py #     简化版 ContextManager（30 行）
│       │   ├── tools.py           #     简化版工具（140 行）
│       │   ├── tool_executor.py   #     简化版执行器
│       │   ├── providers.py       #     简化版 Provider
│       │   ├── workspace.py       #     简化版工作区
│       │   ├── state.py           #     简化版状态
│       │   └── cli.py             #     简化版 CLI
│       └── tests/
│
├── 🟡 benchmarks/                 # Benchmark 任务定义
│   └── coding_tasks.json          #   评测任务集
│
├── 🟡 scripts/                    # 批跑 & 评测脚本
│   ├── run_provider_experiments.py
│   ├── run_large_scale_experiments.py
│   └── collect_resume_metrics.py
│
└── 📄 docs/                       # 文档
    ├── architecture/
    │   └── agent-harness-v1-overview.md  # 架构概述
    └── review-pack/
        └── README.md                     # 评审材料
```

图例：🔴 核心必读 | 🟢 重要 | 🟡 扩展/辅助/测试 | 📄 文档配置

### 2.2 关键文件职责详解

| 文件 | 行数 | 核心职责 | 在启动/执行流程中的角色 | 重点阅读 |
|---|---|---|---|---|
| `cli.py` | 358 | 解析 CLI 参数 → 选择 Provider → 装配 Workspace + ModelClient + Page | 启动入口，连接"用户意图"与"运行时对象图" | ✅ |
| `runtime.py` | 779 | `Page` 类：组合所有子系统，提供 `ask()`、`parse()`、`run_tool()` 等顶层方法 | Agent 运行时的中心协调者，项目最大最核心的文件 | ✅✅✅ |
| `agent_loop.py` | 239 | `AgentLoop.run()`：ReAct 主循环（感知→决策→行动→记录） | 一次 `ask()` 调用的实际执行引擎 | ✅✅ |
| `context_manager.py` | 509 | `ContextManager.build()`：按预算把 prefix + memory + history + request 拼成最终 prompt | 每轮模型调用前的最后组装工序 | ✅✅ |
| `tools.py` | 283 | 工具定义（schema + runner）、注册（`build_tool_registry`）、校验（`validate_tool`） | Agent "能做什么"的白名单 | ✅✅ |
| `tool_executor.py` | 160 | `ToolExecutor.execute()`：工具调用的安全闸口，六层校验链 | 连接"模型意图"与"真实世界副作用" | ✅✅ |
| `prompt_prefix.py` | 94 | `build_prompt_prefix()`：构建 System Prompt + 工具签名 + 工作区快照 | 模型看到的"工作手册" | ✅ |
| `workspace.py` | 134 | `WorkspaceContext.build()`：采集 Git 状态 + 预加载项目文档 | 给模型的"仓库第一印象" | 可选 |
| `checkpoint.py` | 175 | Checkpoint 创建 + 恢复状态评估（新鲜度检测 + 运行时身份校验） | Session 恢复的关键判断逻辑 | 可选 |
| `features/memory.py` | ~600 | `LayeredMemory`：三层记忆（短期工作集 + 情节笔记 + 持久记忆） | 跨轮上下文保持，避免历史膨胀 | 可选 |
| `providers/clients.py` | 447 | 四个 Client 类，统一 `complete(prompt, max_tokens) → str` 接口 | 抹平 OpenAI/Anthropic/Ollama API 差异 | 可选 |
| `security.py` | 100 | 敏感信息检测 + 环境变量脱敏 + shell 环境白名单过滤 | 安全边界的基础设施 | 可选 |
| `task_state.py` | 110 | `TaskState` dataclass + 状态机方法（`finish_success`、`stop_step_limit` 等） | 回答"这次 run 进行到哪了、为什么停了" | 可选 |
| `run_store.py` | 85 | 运行工件（task_state.json / trace.jsonl / report.json）的原子写入 | 审计与复盘的数据源 | 可选 |
| `session_store.py` | 25 | Session JSON 的读写 | 跨 run 状态持久化 | 可选 |
| `config.py` | 65 | `.env` 文件解析（自实现）+ 环境变量读取优先级 | 启动时加载配置 | 可选 |
| `tool_context.py` | 21 | `ToolContext` dataclass：传给工具函数的窄上下文 | 工具不直接依赖 Agent，只依赖此上下文 | 可选 |

---

## 三、核心架构分析

### 3.1 项目分层架构

```
┌─────────────────────────────────────────────────────────┐
│  CLI / 入口层                                           │
│  cli.py: main() → build_arg_parser() → build_agent()    │
│  职责：参数解析、Provider 选择、装配 Page 对象图          │
├─────────────────────────────────────────────────────────┤
│  Agent 编排层（Runtime）                                  │
│  runtime.py: Page 类 + agent_loop.py: AgentLoop 类        │
│  职责：控制循环、模型输出解析、工具调度、状态协调          │
├─────────────────────────────────────────────────────────┤
│  Context 组装层                                          │
│  context_manager.py: ContextManager                       │
│  职责：Prefix + Memory + History + Request → 受控 prompt  │
├──────────────┬──────────────┬───────────────────────────┤
│  Tool 层      │  Memory 层    │  Provider 层              │
│  tools.py     │  features/    │  providers/clients.py     │
│  tool_executor│  memory.py    │                           │
│  工具白名单    │  三层记忆      │  Adapter 模式抹平差异      │
│  安全闸口      │  跨轮上下文    │                           │
├──────────────┴──────────────┼───────────────────────────┤
│  安全层 (security.py)        │  持久化层                   │
│  敏感信息脱敏                 │  session_store + run_store  │
│  环境变量白名单               │  + checkpoint              │
├──────────────────────────────┼───────────────────────────┤
│  工作区层 (workspace.py)      │  状态层 (task_state.py)     │
│  Git 快照 + 项目文档          │  TaskState 状态机           │
│  路径沙箱                     │                            │
└──────────────────────────────┴───────────────────────────┘
```

### 3.2 各层职责

| 层 | 职责 | 核心文件 |
|---|---|---|
| **CLI 层** | 解析用户命令行输入，翻译成运行时对象图 | `cli.py` |
| **编排层** | 控制循环（while loop）、模型输出解析、工具调度、状态协调 | `runtime.py` + `agent_loop.py` |
| **Context 层** | 分段预算控制、prompt 拼接、历史压缩 | `context_manager.py` |
| **Tool 层** | 工具白名单定义、参数校验、安全执行、工作区快照对比 | `tools.py` + `tool_executor.py` |
| **Memory 层** | 三层记忆（短期工作集 / 情节笔记 / 持久记忆）、相关性检索 | `features/memory.py` |
| **Provider 层** | 适配不同 LLM API，暴露统一 `complete()` 接口 | `providers/clients.py` |
| **安全层** | Secret 识别、trace/report 脱敏、Shell 环境变量过滤 | `security.py` |
| **持久化层** | Session JSON、Run 工件（task_state + trace + report）原子写 | `session_store.py` + `run_store.py` |
| **工作区层** | Git 状态采集、项目文档预加载、路径沙箱锚定 | `workspace.py` |
| **状态层** | `TaskState` 状态机跟踪单次 run 的生命周期 | `task_state.py` |

### 3.3 各层之间的调用关系

```
用户输入 "fix the failing test"
  │
  ▼
cli.main()
  ├─ build_arg_parser().parse_args()
  └─ build_agent(args)
      │
      ├─ WorkspaceContext.build(cwd)          # 工作区层：采集 Git 状态
      ├─ load_project_env(repo_root)          # 加载 .env
      ├─ _build_model_client(args)            # Provider 层：选 Client
      ├─ SessionStore(...)                    # 持久化层：会话目录
      │
      └─ Page(model_client, workspace, ...)   # 编排层：装配
          ├─ build_tools()                    # Tool 层：构建工具注册表
          ├─ build_prefix()                   # Context 层：构建 System Prompt
          ├─ LayeredMemory(...)               # Memory 层：初始化记忆
          ├─ ContextManager(self)             # Context 层：初始化 prompt 组装器
          ├─ ToolExecutor(self)               # Tool 层：初始化工具执行器
          │
          └─ ask(user_input)
              └─ AgentLoop(self).run(msg)     # 编排层：进入控制循环
                  │
                  ┌─ while 循环 ─────────────────────────────┐
                  │                                          │
                  │ 1. ContextManager.build(msg)  → prompt   │  Context 层
                  │ 2. model_client.complete(prompt) → raw   │  Provider 层
                  │ 3. Page.parse(raw) → (kind, payload)     │  编排层
                  │ 4. if tool:                              │
                  │      ToolExecutor.execute(name, args)    │  Tool 层
                  │      ├─ validate_tool()                  │
                  │      ├─ security checks                  │  安全层
                  │      ├─ tool["run"](args)                │
                  │      └─ update_memory_after_tool()       │  Memory 层
                  │ 5. record() + emit_trace()               │  持久化层
                  │ 6. create_checkpoint()                   │  持久化层
                  │ 7. 回到 1 或 return final                │
                  └──────────────────────────────────────────┘
```

### 3.4 请求完整链路（从入口到执行完成）

```
用户键入 "fix the failing test"
  ↓
【CLI 层】
cli.main() → build_arg_parser().parse_args()
  ↓
build_agent(args)
  ├─ WorkspaceContext.build(cwd)          → workspace（Git状态+文档快照）
  ├─ load_project_env(repo_root)          → 加载 .env 到 os.environ
  ├─ _configured_secret_names(args)       → 收集需要脱敏的环境变量名
  ├─ SessionStore(repo_root/.page/sessions) → 会话存储目录
  ├─ _build_model_client(args)            → AnthropicClient/OllamaClient/...
  └─ Page(model_client, workspace, session_store, ...)
      ├─ build_tools()                    → {name: {schema, risky, description, run}}
      ├─ build_prefix()                   → System Prompt 文本 + hash
      ├─ ToolExecutor(self)               → 工具执行网关
      ├─ ContextManager(self)             → prompt 组装器
      ├─ LayeredMemory(...)               → 三层记忆
      └─ evaluate_resume_state()          → 检查是否有旧 checkpoint

【编排层】
agent.ask("fix the failing test")
  └─ AgentLoop(self).run("fix the failing test")
      │
      ├─ [第 N 轮]
      │   ├─ context_manager.build(user_message)
      │   │   ├─ refresh_prefix()              # 检查工作区是否变化
      │   │   ├─ 收集 section_texts:
      │   │   │   ├─ prefix（System Prompt + Workspace + Checkpoint）
      │   │   │   ├─ memory（任务摘要 + 最近文件 + 文件摘要）
      │   │   │   ├─ relevant_memory（检索到的相关笔记）
      │   │   │   └─ history（压缩后的对话历史）
      │   │   ├─ 按 budgets 裁剪各段
      │   │   ├─ 超预算则按 reduction_order 压缩
      │   │   │   （先 relevant_memory → history → memory → prefix）
      │   │   └─ 拼接：prefix + memory + relevant_memory + history + current_request
      │   │
      │   ├─ model_client.complete(prompt, max_new_tokens)
      │   │   └─ → raw model output（可能是 <tool> 或 <final>）
      │   │
      │   ├─ Page.parse(raw)
      │   │   ├─ 匹配 <tool>{"name":"...","args":{...}}</tool> → ("tool", payload)
      │   │   ├─ 匹配 <tool name="..." ...>...</tool>         → ("tool", payload)
      │   │   ├─ 匹配 <final>...</final>                       → ("final", text)
      │   │   └─ 都不匹配或格式错误                              → ("retry", notice)
      │   │
      │   ├─ if kind == "tool":
      │   │   └─ tool_executor.execute(name, args)
      │   │       ├─ 1️⃣ 白名单检查（allowed_tools）
      │   │       ├─ 2️⃣ 工具存在性检查
      │   │       ├─ 3️⃣ 参数校验（validate_tool → 路径沙箱、参数范围）
      │   │       ├─ 4️⃣ 防重复检查（repeated_tool_call）
      │   │       ├─ 5️⃣ 审批检查（approve → risky 工具需要用户确认）
      │   │       ├─ 6️⃣ 执行前快照（capture_workspace_snapshot）
      │   │       ├─ 7️⃣ 真正执行（tool["run"](args)）
      │   │       ├─ 8️⃣ 执行后快照 + diff 对比
      │   │       ├─ 9️⃣ 更新工作记忆（update_memory_after_tool）
      │   │       └─ 🔟 记录过程笔记（record_process_note_for_tool）
      │   │
      │   ├─ record to session["history"]
      │   ├─ emit_trace() → trace.jsonl
      │   ├─ create_checkpoint()
      │   └─ continue（回到循环开始）或 return final answer
      │
      └─ write_report() → .page/runs/<run_id>/report.json
```

### 3.5 设计模式识别（结合源码）

| 设计模式 | 在项目中的体现 | 具体源码位置 | 为什么用 |
|---|---|---|---|
| **Strategy（策略）** | 不同 Provider Client 实现统一 `complete()` 接口 | `providers/clients.py:17-447` | 运行时可根据 `--provider` 切换后端，无需改代码 |
| **Template Method（模板方法）** | `AgentLoop.run()` 定义固定控制循环骨架 | `agent_loop.py:20-120` | 循环结构固定（感知→决策→行动→记录），各步骤可替换 |
| **Command（命令）** | 每个工具封装为 `{schema, risky, description, run}` 对象 | `tools.py:14-39` | 将"动作"参数化，统一调度，便于新增/禁用 |
| **Facade（外观）** | `Page` 类组合所有子系统，对外只暴露 `ask()` | `runtime.py:53-504` | 简化调用方代码，一行 `agent.ask(msg)` 完成所有事 |
| **Adapter（适配器）** | `OpenAICompatibleModelClient` 等把不同 API 适配为统一接口 | `providers/clients.py` | 隔离外部 API 差异，内部代码只依赖 `complete()` |
| **Chain of Responsibility（责任链）** | `ToolExecutor.execute()` 的六步校验链 | `tool_executor.py:40-100` | 每步检查独立、可组合，失败即返回，不继续执行 |
| **Observer（观察者）** | `emit_trace()` 以事件驱动方式记录时间线 | `runtime.py:340-346` | 解耦执行逻辑与审计逻辑 |
| **Plugin Architecture（插件架构）** | `build_tool_registry()` 显式注册，`allowed_tools` 控制白名单 | `tools.py:49-60` | 工具可插拔，通过配置控制可用集合 |
| **Composite（组合）** | `Page` 通过组合（而非继承）集成 ModelClient、Workspace、Memory、ToolExecutor 等 | `runtime.py:54-106` | 组合优于继承，各子系统独立演进 |

---

## 四、AgentHarness / Agent 执行流程重点分析

这是本项目最重要的部分。

### 4.1 Agent 是如何定义的？

Agent 的本质是 `Page` 类（`runtime.py:53`）。它**不是一个"智能体基类"，而是一个组合了所有运行时能力的协调对象**：

```python
class Page:
    # --- 外部依赖（注入） ---
    model_client       # Provider Client：负责与 LLM 通信
    workspace          # WorkspaceContext：仓库快照
    session_store      # SessionStore：会话持久化
    run_store          # RunStore：运行工件落盘

    # --- 运行时配置 ---
    approval_policy    # "ask" | "auto" | "never"
    max_steps          # 最大工具调用步数（默认 6）
    max_new_tokens     # 每次模型调用最大输出 token（默认 512）
    depth / max_depth  # delegate 子 Agent 嵌套深度（默认 1）
    read_only          # 是否只读模式
    feature_flags      # 功能开关（memory / relevant_memory / context_reduction / prompt_cache）

    # --- 内部子系统（组合） ---
    session            # 会话状态：history + memory + checkpoints + runtime_identity
    tools              # 工具注册表：{name: {schema, risky, description, run}}
    tool_executor      # ToolExecutor：工具执行安全网关
    memory             # LayeredMemory：三层分层记忆
    prefix / prefix_state  # 稳定 System Prompt + 元数据（hash / fingerprint）
    context_manager    # ContextManager：prompt 组装器
    current_task_state # 当前 run 的 TaskState
```

设计哲学：**Composition over Inheritance（组合优于继承）**。Page 提供的是"执行环境"，模型才是"决策者"。

### 4.2-4.3 Agent 的输入与输出

- **输入**：`agent.ask(user_message: str)` — 用户的自然语言请求（如 `"fix the failing test"`）
- **输出**：`str` — 模型的最终文本回答（`<final>` 标签内的内容，或兜底文本）

### 4.4 Agent 如何调用 LLM？

通过 `model_client.complete(prompt, max_new_tokens)`，所有 Provider 实现统一接口：

```python
# 接口契约（鸭子类型，无抽象基类）
class AnyModelClient:
    model: str                           # 模型名
    supports_prompt_cache: bool          # 是否支持 prompt cache
    last_completion_metadata: dict       # 最近一次调用的元数据（usage/cache）

    def complete(self, prompt: str, max_new_tokens: int,
                 prompt_cache_key=None, prompt_cache_retention=None) -> str:
        """输入完整 prompt，返回模型文本输出。"""
```

四个具体实现：

| Client | 适配的 API | `supports_prompt_cache` |
|---|---|---|
| `FakeModelClient` | 预设输出列表（测试用） | False |
| `OllamaModelClient` | Ollama `/api/generate` | False |
| `OpenAICompatibleModelClient` | OpenAI `/responses`（含 SSE） | True（仅 openai.com / right.codes） |
| `AnthropicCompatibleModelClient` | Anthropic `/messages` | False |

### 4.5 Agent 如何调用工具？— 六层安全闸口

这是 Page 设计的精华。工具调用链路（`tool_executor.py:40-140`）：

```
Page.parse(raw) 返回 ("tool", {"name": "write_file", "args": {...}})
  │
  ▼
ToolExecutor.execute(name, args)
  │
  ├─ 🔒 第 1 层：白名单检查
  │   └─ if name not in allowed_tools → rejected: tool_not_allowed
  │
  ├─ 🔒 第 2 层：工具存在性检查
  │   └─ if name not in agent.tools → rejected: unknown_tool
  │
  ├─ 🔒 第 3 层：参数校验（validate_tool）
  │   ├─ 路径沙箱：检查 path 是否在 workspace root 内（防止 "../" 逃逸）
  │   ├─ 符号链接解析后的二次检查
  │   ├─ 参数类型/范围校验（如 timeout 1-120s）
  │   ├─ patch_file 特殊约束：old_text 必须精确出现恰好一次
  │   └─ delegate 深度限制
  │
  ├─ 🔒 第 4 层：防重复检查（repeated_tool_call）
  │   └─ 如果最近两次 tool event 的 name + args 完全相同 → 拒绝
  │       （防止 agent 在没有新信息时无限循环）
  │
  ├─ 🔒 第 5 层：审批检查（approve）
  │   └─ 仅 risky 工具需要：
  │       "ask" → 用户交互确认
  │       "auto" → 自动批准
  │       "never" → 自动拒绝
  │       read_only 模式 → 无条件拒绝所有 risky 工具
  │
  ├─ 📸 第 6 层前：执行前快照
  │   └─ capture_workspace_snapshot() → {path: sha256}
  │
  ├─ ⚡ 真正执行
  │   └─ tool["run"](args) → 有 try/except 包裹
  │
  ├─ 📸 第 6 层后：执行后快照 + diff
  │   ├─ capture_workspace_snapshot()
  │   ├─ diff_workspace_snapshots(before, after) → 变化文件列表
  │   └─ 判断 tool_status: ok | partial_success | error
  │
  ├─ 🧠 记忆更新
  │   └─ update_memory_after_tool() → 更新最近文件列表 + 文件摘要
  │
  └─ 📝 过程笔记
      └─ record_process_note_for_tool() → 错误/半成功时记录备注
```

### 4.6 工具是如何注册、发现和执行的？

**工具不是动态发现的，而是显式注册的**（设计意图：安全可控）。

```python
# tools.py

# 1. 工具定义（白名单）
BASE_TOOL_SPECS = {
    "list_files": {"schema": {"path": "str='.'"}, "risky": False, "description": "..."},
    "read_file":  {"schema": {"path": "str", ...},  "risky": False, "description": "..."},
    "search":     {"schema": {...},                  "risky": False, "description": "..."},
    "run_shell":  {"schema": {...},                  "risky": True,  "description": "..."},
    "write_file": {"schema": {...},                  "risky": True,  "description": "..."},
    "patch_file": {"schema": {...},                  "risky": True,  "description": "..."},
}

# 2. 工具注册
def build_tool_registry(context):
    tools = {
        name: {**spec, "run": partial(_TOOL_RUNNERS[name], context)}
        for name, spec in BASE_TOOL_SPECS.items()
    }
    # delegate 是条件性暴露的：只在深度未耗尽时加入
    if context.depth < context.max_depth:
        tools["delegate"] = {**DELEGATE_TOOL_SPEC, "run": partial(tool_delegate, context)}
    return tools

# 3. Page 初始化时可选过滤
def _apply_tool_allowlist(self, tools):
    if self.allowed_tools is None:
        return tools  # 全部可用
    return {name: tool for name, tool in tools.items() if name in self.allowed_tools}
```

### 4.7 Prompt / System Prompt / Context 是在哪里构建的？

**三层构建**：

```
1️⃣ prompt_prefix.py: build_prompt_prefix()
   → 构建"稳定前缀"（只在工作区变化时重建）
   内容：
   - Agent 身份："You are page, a small local coding agent..."
   - 行为规则：用工具、返回格式、不要编造、不要重复调用
   - 工具签名列表：含 schema、是否 risky、描述
   - 正确示例：<tool> 和 <final> 的示例
   - Workspace 快照：cwd、branch、git status、recent commits、项目文档

2️⃣ checkpoint.py: render_checkpoint_text()
   → 如果有上一个 checkpoint，追加：
   - Resume status
   - Current goal / blocker / next step
   - Key files（含新鲜度）

3️⃣ context_manager.py: ContextManager.build()
   → 每轮动态组装：
   - prefix（稳定前缀 + checkpoint 文本）
   - memory（任务摘要 + 最近文件 + 文件摘要）
   - relevant_memory（从记忆库检索出的相关笔记，最多 3 条）
   - history（压缩后的对话历史，优先保留最近的）
   - Current user request（永不裁剪）
```

### 4.8 多轮对话或任务上下文是如何保存和传递的？

Page 使用**三层上下文持久化**，各司其职：

| 层级 | 存储位置 | 内容 | 持久化方式 | 裁剪策略 |
|---|---|---|---|---|
| **Session History** | `session["history"]` → `session.json` | 完整事件流（role + content + created_at） | 每次 `record()` 后 `session_store.save()` | 在 prompt 组装时按预算裁剪 |
| **Working Memory** | `self.memory` → `session["memory"]` | 轻量工作集：任务摘要 + 最近文件列表 + 文件摘要 + 情节笔记 | 随 session 持久化 | 固定上限（文件 8 个、笔记 12 条） |
| **Checkpoint** | `session["checkpoints"]` → `session.json` | 可恢复快照：当前目标、卡点、下一步、关键文件新鲜度、运行时身份 | 每次工具执行后自动创建 | 按 checkpoint_id 链式关联 |

此外还有独立的 **Durable Memory**（`features/memory.py:DurableMemoryStore`）持久化到 `.page/memory/MEMORY.md` + `topics/*.md`。

### 4.9 能力矩阵

| 能力 | 是否支持 | 实现方式 | 源码位置 |
|---|---|---|---|
| **ReAct（Reasoning + Acting）** | ✅ 原生支持 | `AgentLoop.run()` 的 while 循环本身就是 Reason→Act→Observe | `agent_loop.py:20-120` |
| **Tool Calling** | ✅ | `<tool>` XML/JSON 双格式解析，不依赖 Function Calling API | `runtime.py:645-694` |
| **Function Calling（OpenAI 原生）** | ❌ | 故意不用，保持 Provider 无关 | — |
| **Plan-and-Execute** | ❌ 未显式支持 | 但 Checkpoint 体系的"current_goal → next_step"可间接支持 | — |
| **Reflection（反思/自纠错）** | ⚠️ 部分支持 | `retry_notice()` 会引导模型修正格式错误；`repeated_tool_call()` 防止死循环 | `runtime.py:697-706` |
| **Multi-Agent** | ⚠️ 受限支持 | 仅 `delegate` 子 Agent（只读、步数限制、深度限制 1 层） | `runtime.py:588-608` |
| **Human-in-the-loop** | ✅ | `approval_policy = "ask"` 模式，risky 工具需用户确认 | `runtime.py:631-642` |
| **Workflow / Pipeline** | ❌ | 当前版本没有 | — |
| **Session 恢复** | ✅ | `--resume <id>` 或 `--resume latest` + checkpoint 新鲜度检测 | `checkpoint.py:35-90` |
| **Memory / RAG** | ✅ | 三层记忆 + 相关性检索 | `features/memory.py` |
| **Prompt Cache** | ⚠️ 部分支持 | 仅 `OpenAICompatibleModelClient`（对 right.codes）启用 | `providers/clients.py` |

### 4.10 状态机 / 事件流

**TaskState 状态机**（`task_state.py`）：

```
                    ┌──────────────────────────────────┐
                    │           RUNNING                 │
                    │  (tool_steps < max_steps          │
                    │   AND attempts < max_attempts)    │
                    └────┬─────────┬──────────┬────────┘
                         │         │          │
              模型返回     │    达步数上限  │ 达重试上限
              <final>     │         │          │
                         ▼         ▼          ▼
                    ┌────────┐ ┌────────┐ ┌────────┐
                    │COMPLETED│ │STOPPED │ │STOPPED │
                    │(final_  │ │(step_  │ │(retry_ │
                    │ answer) │ │ limit) │ │ limit) │
                    └────────┘ └────────┘ └────────┘
```

**事件流**（写入 `trace.jsonl`）：

```
run_started
  → prompt_built（可能触发 checkpoint_created: freshness_mismatch / workspace_mismatch / context_reduction）
  → model_requested
  → model_parsed
  → [if tool] tool_executed → checkpoint_created: tool_executed
  → [回到 prompt_built] ...（循环 N 次）
  → checkpoint_created: run_finished
  → run_finished
```

**没有任务队列**：单线程同步执行，一次 `ask()` 串行完成。

### 4.11 一次完整 Agent Run 的生命周期

```
📅 创建阶段
  task_state = TaskState.create(run_id, task_id, user_request)
  run_store.start_run(task_state)  → 创建 .page/runs/<run_id>/
  session["history"].append({"role": "user", ...})

🔄 循环阶段（while tool_steps < max_steps AND attempts < max_attempts）
  每轮：
  ├─ 📖 感知：ContextManager.build(user_message) → 受控 prompt
  ├─ 🧠 决策：model_client.complete(prompt, max_new_tokens) → raw output
  ├─ 🔍 解析：Page.parse(raw) → (tool | final | retry)
  ├─ ⚡ 行动（if tool）：ToolExecutor.execute(name, args)
  │   → 六层校验 → 执行 → 快照对比 → 记忆更新
  ├─ 📝 记录：
  │   ├─ session["history"].append(...)
  │   ├─ run_store.write_task_state(task_state)
  │   ├─ emit_trace() → trace.jsonl
  │   └─ create_checkpoint()
  └─ 🔁 继续循环 或 🏁 返回 final answer

🏁 结束阶段
  task_state.finish_success(final) 或 stop_step_limit/stop_retry_limit
  run_store.write_report(task_state, report) → report.json
  session_store.save(session) → session.json
```

---

## 五、关键抽象和设计思想

### 5.1 Agent 抽象

**Page 不是传统 OOP 的"智能体基类"**。它采用**组合模式（Composition over Inheritance）**：将 Model Client、Workspace、Memory、ToolExecutor、ContextManager 等独立子系统**装配**进一个协调对象。

这更接近 **Agent Harness（Agent 执行框架）** 而非 **Agent（智能体）** 的设计哲学：Page 提供的是"执行环境"，模型才是"决策者"。框架负责安全边界、上下文管理、工具调度、审计记录，模型负责推理和决策。

### 5.2 Tool 抽象

```python
# 一个 Tool 就是一个字典（不是类！）
{
    "schema":      {"path": "str", "start": "int=1", "end": "int=200"},  # 参数定义（给模型看）
    "risky":       False,            # 是否需要审批
    "description": "Read a UTF-8 file by line range.",  # 功能描述（给模型看）
    "run":         partial(tool_read_file, context),     # 实际执行函数
}
# 另外还有一个独立的 validate_tool() 做参数校验（runtime 调用，不暴露给模型）
```

设计要点：
- **显式注册**：不是动态发现，安全可控、有边界
- **`risky` 标记**：控制审批策略，Shell/Write/Patch 需要审批
- **独立校验函数**：每个工具有独立的 `validate_tool` 分支
- **窄上下文**：`run` 函数接收 `ToolContext`（root + path_resolver + shell_env），不直接依赖 Agent

### 5.3 核心概念对照表

| Page 概念 | 对应源码 | 含义 | 传统后端类比 |
|---|---|---|---|
| **Task** | `task_state.py:TaskState` | 单次 `ask()` 的运行状态快照 | HTTP Request 的 Lifecycle |
| **Run** | `run_store.py:RunStore` | 单次 `ask()` 的审计工件目录 | 一次 API 调用的 Log 目录 |
| **Session** | `session_store.py:SessionStore` | 跨 run 的持久化会话（history + memory + checkpoints） | 用户登录 Session |
| **Context** | `context_manager.py:ContextManager` | 当前轮发给模型的完整 prompt | HTTP Request Body |
| **Memory** | `features/memory.py:LayeredMemory` | 跨轮的轻量工作记忆（三层） | Redis 缓存层 |
| **Checkpoint** | `checkpoint.py` | 可恢复的状态快照（目标、卡点、文件新鲜度） | 数据库 Savepoint |
| **Prefix** | `prompt_prefix.py:PromptPrefix` | 稳定不变的 System Prompt + Workspace 基线 | API 的 Base URL + Headers |
| **Tool Registry** | `tools.py:build_tool_registry()` | 可用工具的白名单集合 | Controller / Route 注册表 |
| **Provider Client** | `providers/clients.py` | LLM 后端的适配器 | Repository / Gateway |

### 5.4 Executor / Runner / Runtime 的职责划分

Page 把"执行"拆成三层，职责清晰：

| 层 | 类 | 文件 | 职责 |
|---|---|---|---|
| **Runtime 层** | `Page` | `runtime.py` | 协调者（Facade）：组合所有子系统，管理生命周期，定义 `ask()`/`parse()`/`run_tool()` 等方法 |
| **Runner 层** | `AgentLoop` | `agent_loop.py` | 纯粹的控制循环（while loop）：不持有业务逻辑，只做"感知→决策→行动→记录"的编排 |
| **Executor 层** | `ToolExecutor` | `tool_executor.py` | 工具执行的安全闸口：六层校验链 + 执行 + 快照对比 |

### 5.5 LLM Provider 抽象

```python
# 不是抽象基类，而是鸭子类型（Duck Typing）
# 所有 Client 必须实现：

class AnyModelClient:
    model: str                           # 模型名
    supports_prompt_cache: bool          # 是否支持 prompt cache（默认 False）
    last_completion_metadata: dict       # 最近一次调用的元数据

    def complete(self, prompt: str, max_new_tokens: int, **kwargs) -> str:
        """输入完整 prompt，返回模型文本输出。所有 HTTP 细节在此抹平。"""
```

设计亮点：
- **零依赖**：用标准库 `urllib.request` 而非 `httpx`/`requests`
- **FakeModelClient**：用于测试，预设输出序列
- **`supports_prompt_cache` 标记**：让 ContextManager 知道是否可以传缓存 key
- **SSE 兼容**：OpenAI Client 同时支持普通 JSON 和 SSE（Server-Sent Events）两种响应

### 5.6 配置是硬编码、配置文件驱动，还是插件化？

三层配置优先级（`cli.py` 注释明确写出）：

```text
显式 CLI 参数 > .env 里的 PAGE_* 变量 > 旧环境变量（如 OPENAI_API_KEY）> 代码默认值
```

特点：
- `.env` 解析是**自实现的**（`config.py:65`），没有依赖 `python-dotenv`
- Provider 选择也是这个优先级：`--provider` > `PAGE_PROVIDER` > 默认 `deepseek`
- 功能开关通过 `feature_flags` dict 控制（memory / relevant_memory / context_reduction / prompt_cache）

### 5.7 扩展点与改动指南

| 扩展需求 | 需要改哪些地方 | 改动难度 |
|---|---|---|
| **新增一个 Tool** | ① `tools.py` 的 `BASE_TOOL_SPECS` 加定义、② `_TOOL_RUNNERS` 加 runner、③ `validate_tool()` 加校验分支 | 🟢 低 |
| **新增一个 Agent 策略** | ① `runtime.py` 的 `Page.__init__()` 加参数、② 新建类似 `agent_loop.py` 的循环类 | 🟡 中 |
| **新增 LLM Provider** | ① `providers/clients.py` 加新 Client 类、② `cli.py` 的 `_build_model_client()` 加分支 | 🟢 低 |
| **修改 Memory 策略** | ① `features/memory.py` 修改 `LayeredMemory` 类 | 🟡 中 |
| **修改 Prompt 格式** | ① `prompt_prefix.py` 修改 `build_prompt_prefix()` | 🟢 低 |
| **修改上下文预算策略** | ① `context_manager.py` 改 `DEFAULT_SECTION_BUDGETS` / `reduction_order` | 🟢 低 |
| **新增 Checkpoint 触发条件** | ① `agent_loop.py` 加触发点、② `checkpoint.py` 的 `evaluate_resume_state()` 加检测 | 🟡 中 |

---

## 六、源码阅读路线

### 6.1 推荐阅读顺序（四遍法）

#### 第一遍：主流程（建立全局理解，约 2 小时）

| 步骤 | 文件 | 重点看什么 | 看完应理解 | 可跳过 |
|---|---|---|---|---|
| 1 | `README.md` | 项目定位、安装、使用方式、Provider 配置 | Page 是什么、怎么用 | — |
| 2 | `__init__.py` + `__main__.py` | 入口点、公开 API 列表 | 怎么启动的、导出了什么 | — |
| 3 | `cli.py:main()` + `build_agent()` | 从参数到 `agent.ask()` 的顶层链路 | 启动→装配→执行的完整流程 | Provider 的 if-else 分支细节 |
| 4 | `runtime.py:Page.__init__()` | Page 初始化了哪些子系统 | Agent 由哪些模块组成 | 参数默认值 |
| 5 | `runtime.py:Page.ask()` + `agent_loop.py:AgentLoop.run()` | 控制循环的骨架 | ReAct 循环的 while 结构 | trace/checkpoint 细节 |
| 6 | `runtime.py:Page.parse()` | 模型输出如何被解析 | 结构化输出的解析机制 | XML attrs 解析细节 |
| 7 | `context_manager.py:ContextManager.build()` | prompt 组装主流程 | 四段式 prompt 是怎么拼出来的 | 压缩细节 |

#### 第二遍：深入 Agent 执行机制（约 2-3 小时）

| 步骤 | 文件 | 重点看什么 | 看完应理解 |
|---|---|---|---|
| 8 | `tool_executor.py:ToolExecutor.execute()` | 六层校验链的完整流程 | 安全闸口如何工作 |
| 9 | `tools.py:validate_tool()` | 每个工具的参数校验逻辑 | 路径沙箱、参数约束、patch_file 的"精确一次"约束 |
| 10 | `tools.py:build_tool_registry()` | 工具注册 + delegate 条件暴露 | 工具如何被组织成注册表 |
| 11 | `context_manager.py` 的 reduction 逻辑 | 超预算时的压缩顺序与策略 | 为什么先牺牲 relevant_memory |
| 12 | `prompt_prefix.py:build_prompt_prefix()` | System Prompt 的完整内容结构 | 模型"看到"什么 |
| 13 | `checkpoint.py:evaluate_resume_state()` | 恢复状态评估：新鲜度检测 + 运行时身份校验 | Session 恢复如何判断"还新鲜" |

#### 第三遍：Tool / Memory / Provider 等扩展点（约 2 小时）

| 步骤 | 文件 | 重点看什么 |
|---|---|---|
| 14 | `tools.py` 的 `BASE_TOOL_SPECS` 和 `_TOOL_RUNNERS` | 如何新增一个工具（模板） |
| 15 | `features/memory.py:LayeredMemory` | 三层记忆的数据结构和操作 |
| 16 | `features/memory.py:DurableMemoryStore` | 持久记忆的文件读写与检索 |
| 17 | `providers/clients.py` 的四个 Client 类 | 各 Provider 的 `complete()` 实现差异 |
| 18 | `workspace.py:WorkspaceContext.build()` | Git 命令调用的技巧 |
| 19 | `security.py` | 脱敏机制和环境变量过滤逻辑 |

#### 第四遍：测试、示例和边界（约 1-2 小时）

| 步骤 | 文件 | 重点看什么 |
|---|---|---|
| 20 | `examples/mini-page/mini_page/` | 简化版教学实现 — 对比原版理解每个模块的"最小必要" |
| 21 | `tests/test_page.py`（前 200 行） | 核心功能的集成测试用例 |
| 22 | `tests/test_safety_invariants.py` | 安全不变量的边界测试 |
| 23 | `tests/test_context_manager.py` | Context 预算和压缩的单元测试 |
| 24 | `benchmarks/coding_tasks.json` | Benchmark 的任务定义 |

### 6.2 mini-page 的妙用

`examples/mini-page/` 是把 ~3160 行的 Page 精简到 ~200 行的教学版。建议**先看完 mini-page 的所有文件**（约 15 分钟），再回头看完整版，理解每个模块为什么需要"变大"：

| 模块 | mini-page 行数 | 完整版行数 | 多出来的内容 |
|---|---|---|---|
| runtime.py | 48 | 779 | Checkpoint、LayeredMemory、durable memory、secret redaction、delegate、promote |
| agent_loop.py | 55 | 239 | prompt_cache、completion_metadata、checkpoint 触发、workspace_mismatch 检测 |
| context_manager.py | 30 | 509 | 分段预算控制、多轮压缩、relevant_memory 检索、历史去重压缩 |
| tools.py | 140 | 283 | delegate 子 Agent、更多校验逻辑 |

---

## 七、用一个具体例子串起来

### 7.1 选例

我们选择 `tests/test_agent_loop.py:test_agent_loop_runs_same_control_flow_as_page_ask` —— 这是最典型的 one-shot Agent Run 示例：

```python
def test_agent_loop_runs_same_control_flow_as_page_ask(tmp_path):
    (tmp_path / "hello.txt").write_text("alpha\n", encoding="utf-8")
    agent = build_agent(
        tmp_path,
        [   # FakeModelClient 的预设输出序列
            '<tool>{"name":"read_file","args":{"path":"hello.txt","start":1,"end":1}}</tool>',
            "<final>Done.</final>",
        ],
    )
    answer = AgentLoop(agent).run("Inspect hello.txt")
    assert answer == "Done."
```

### 7.2 完整调用链（逐步骤解释）

```
用户意图：检查 hello.txt 的内容

🔹 步骤 0：装配 Agent
─────────────────────────────────────────────────────
build_agent(tmp_path, fake_outputs)
  ├─ WorkspaceContext.build(tmp_path)
  │   ├─ git rev-parse --show-toplevel        → repo_root
  │   ├─ git branch --show-current            → branch
  │   ├─ git status --short                   → status
  │   ├─ git log --oneline -5                 → recent_commits
  │   └─ 读取 README.md（如果有）→ project_docs
  │   → 返回 WorkspaceContext（包含 repo 的 Git 状态快照）
  │
  ├─ FakeModelClient([
  │     '<tool>{"name":"read_file",...}</tool>',
  │     '<final>Done.</final>',
  │   ])
  │   → 预设两轮模型输出
  │
  └─ Page(model_client, workspace, session_store, ...)
      ├─ build_tools()
      │   → {list_files, read_file, search, run_shell, write_file, patch_file}
      │   → depth=0, max_depth=1 → delegate 也可用
      │
      ├─ build_prefix()
      │   → "You are page, a small local coding agent..."
      │   → 工具签名 + 示例 + 工作区状态
      │
      ├─ ContextManager(self)
      │   → total_budget=12000, section_budgets(prefix:3600, memory:1600, ...)
      │
      └─ LayeredMemory(...)
          → 空记忆状态

🔹 步骤 1：ask() → AgentLoop.run("Inspect hello.txt")
─────────────────────────────────────────────────────
  ├─ memory.set_task_summary("Inspect hello.txt")
  ├─ record({"role": "user", "content": "Inspect hello.txt", ...})
  ├─ TaskState.create(run_id, task_id, "Inspect hello.txt")
  │   → status=RUNNING, tool_steps=0, attempts=0
  ├─ run_store.start_run(task_state)
  │   → 创建 .page/runs/<run_id>/ 目录
  └─ emit_trace("run_started", ...)

🔹 步骤 2：第 1 轮循环
─────────────────────────────────────────────────────
  ├─ attempts=1, tool_steps=0 < max_steps=6 ✓
  │
  ├─ context_manager.build("Inspect hello.txt")
  │   ├─ refresh_prefix() → workspace 未变化，prefix 复用
  │   ├─ 收集 sections:
  │   │   prefix:    "You are page..." + workspace 状态
  │   │   memory:    "task: Inspect hello.txt\n- empty"
  │   │   relevant:  "- none"
  │   │   history:   "[user] Inspect hello.txt"
  │   │   request:   "Current user request:\nInspect hello.txt"
  │   ├─ 组装：prefix + memory + relevant + history + request
  │   └─ → prompt（约 3000 字符，未超预算）
  │
  ├─ fake_client.complete(prompt, 512)
  │   └─ → '<tool>{"name":"read_file","args":{"path":"hello.txt","start":1,"end":1}}</tool>'
  │
  ├─ Page.parse(raw)
  │   ├─ 检测到 <tool> 标签
  │   ├─ 提取 JSON body: {"name":"read_file","args":{...}}
  │   ├─ name 非空 ✓, args 是 dict ✓
  │   └─ → ("tool", {"name":"read_file","args":{...}})
  │
  ├─ tool_executor.execute("read_file", {...})
  │   ├─ 1️⃣ 白名单检查：read_file 在工具列表中 ✓
  │   ├─ 2️⃣ 工具存在：agent.tools["read_file"] 存在 ✓
  │   ├─ 3️⃣ 参数校验：hello.txt 在 workspace 内 ✓
  │   ├─ 4️⃣ 防重复：history 中 tool 事件 < 2 个 ✓
  │   ├─ 5️⃣ 审批：非 risky 工具 → 跳过
  │   ├─ 6️⃣ 执行前快照：{hello.txt: sha256(...)}
  │   ├─ 7️⃣ 执行：tool_read_file()
  │   │   → 读取 hello.txt → "   1: alpha"
  │   ├─ 8️⃣ 执行后快照 + diff：无变化（读操作）
  │   ├─ 9️⃣ 记忆更新：记录 hello.txt 到 recent_files + 文件摘要
  │   └─ 🔟 → ToolExecutionResult(content="...", metadata={tool_status:"ok", ...})
  │
  ├─ record({"role": "tool", "name": "read_file", ...})
  ├─ emit_trace("tool_executed", ...)
  ├─ create_checkpoint(trigger="tool_executed")
  └─ tool_steps=1, continue 循环

🔹 步骤 3：第 2 轮循环
─────────────────────────────────────────────────────
  ├─ attempts=2, tool_steps=1 < max_steps=6 ✓
  │
  ├─ context_manager.build("Inspect hello.txt")
  │   → 这次 prompt 里包含了第 1 轮的工具结果：
  │     history: "[user] Inspect hello.txt\n[tool:read_file] ...\n   1: alpha"
  │
  ├─ fake_client.complete(prompt, 512)
  │   └─ → '<final>Done.</final>'
  │
  ├─ Page.parse(raw)
  │   ├─ 没有 <tool> 标签
  │   ├─ 检测到 <final> 标签
  │   ├─ 提取内容："Done." → 非空 ✓
  │   └─ → ("final", "Done.")
  │
  ├─ kind == "final" → 退出循环
  ├─ record({"role": "assistant", "content": "Done.", ...})
  ├─ task_state.finish_success("Done.")
  │   → status=COMPLETED, stop_reason=final_answer_returned
  ├─ create_checkpoint(trigger="run_finished")
  ├─ emit_trace("run_finished", ...)
  ├─ run_store.write_report(...)
  │   → .page/runs/<run_id>/report.json
  └─ return "Done."
```

### 7.3 每一步的设计目的

| 步骤 | 设计目的 |
|---|---|
| `WorkspaceContext.build()` | 让模型知道"我在哪个仓库、什么分支、最近改了什么"，不需要模型自己去探索 |
| `FakeModelClient` 预设输出 | 让测试不依赖真实 API，且可以精确控制模型行为 |
| `ContextManager.build()` 组装 prompt | 确保上下文可控大小，不被历史撑爆 |
| `Page.parse()` 结构化解析 | 把自由文本变成平台可执行的动作，比 Function Calling 更通用 |
| `ToolExecutor.execute()` 六层校验 | 安全边界：不让模型做它不该做的事 |
| `emit_trace()` 逐事件落盘 | 出问题时可以回放每一步发生了什么 |
| `create_checkpoint()` 每轮保存 | 中断后可以从最近的 checkpoint 恢复 |
| `write_report()` 最终摘要 | 提供一目了然的运行结果 |

### 7.4 这个例子体现的核心思想

1. **受控循环**：不是让模型自由行动，而是每一步都在平台控制下（max_steps、attempts 限制）
2. **分层上下文**：prefix（稳定）+ memory（轻量）+ history（压缩）= 不超预算
3. **安全闸口**：工具执行不是"模型直接调函数"，而是经过六层校验
4. **可审计**：每一步都有 trace，每次 run 都有 task_state + report
5. **可恢复**：每轮都创建 checkpoint，即使中断也能从断点继续
6. **测试友好**：`FakeModelClient` 让 Agent 行为完全可预测

---

## 八、项目优点、缺点和可改进点

### 8.1 逐维度评价

| 维度 | 评分 | 详细说明 |
|---|---|---|
| **架构清晰度** | ⭐⭐⭐⭐ (4/5) | 分层明确（CLI→编排→Context→Tool/Memory/Provider），文件职责单一，import 依赖单向 |
| **抽象合理性** | ⭐⭐⭐⭐ (4/5) | 组合优于继承，鸭子类型而非抽象基类，实用主义优先。但 `ModelClient` 缺接口定义 |
| **模块边界** | ⭐⭐⭐⭐ (4/5) | `ToolContext`（21 行）把工具与 Agent 解耦是很好的设计。但 `runtime.py`（779 行）偏大 |
| **扩展性** | ⭐⭐⭐⭐ (4/5) | 新增 Tool/Provider 只需加一个函数或类。但 Agent 策略不可插拔 |
| **可测试性** | ⭐⭐⭐⭐⭐ (5/5) | `FakeModelClient` + 参数化 Page 构造，测试覆盖好（17 个测试文件），是最大亮点 |
| **可维护性** | ⭐⭐⭐⭐ (4/5) | 每个文件 100-500 行（除 runtime.py 779 行），注释密度高、中英文双语。但缺类型标注 |
| **新手友好度** | ⭐⭐⭐ (3/5) | 有 `mini-page` 教学版（亮点！），但缺少系统架构文档，需要直接读源码 |
| **工程化亮点** | ⭐⭐⭐⭐ (4/5) | 零外部依赖、原子写入、JSONL trace、三层记忆、prompt 预算控制 |

### 8.2 工程化亮点详述

1. **零外部依赖**：`pyproject.toml` 中 `dependencies = []`，只用 Python 标准库（`urllib.request` 而非 `httpx`/`requests`）
2. **原子写入**：`RunStore._write_json_atomic()` 先写临时文件再 `replace()`，防止中途崩溃留下半截 JSON
3. **JSONL Trace**：追加模式写入 `trace.jsonl`，不怕进程崩溃，天然支持流式写入
4. **ReAct 循环内注释**：`agent_loop.py` 用注释明确标注"感知→决策→行动→记录"，可读性极好
5. **mini-page**：把 3000+ 行的项目压缩到 ~200 行，是极好的教学对比材料
6. **FakeModelClient**：让 Agent 集成测试完全无外部依赖
7. **Prompt 缓存设计**：通过 `prefix_state.hash` 作为缓存 key，只缓存稳定前缀而非整个 prompt
8. **执行前后快照对比**：`capture_workspace_snapshot()` + `diff_workspace_snapshots()` 精确追踪文件变化

### 8.3 明显缺点

1. **没有 `ModelClient` 抽象基类/Protocol**：鸭子类型导致 IDE 无法自动补全，类型检查工具（mypy）无法验证
2. **单线程同步执行**：一次只能处理一个 `ask()`，不支持并发
3. **ReAct 是唯一策略**：没有 Plan-and-Execute、Tree-of-Thought、Reflection 等其他范式，无法替换
4. **delegate 子 Agent 过于受限**：只读 + 步数限制 + 深度限制 1 层，无法做真正的多 Agent 协作
5. **没有流式输出（Streaming）**：`complete()` 返回完整文本后才开始解析，用户体验不够实时
6. **错误处理粗糙**：大多数错误直接抛 `RuntimeError`，没有分级错误类型或重试策略
7. **硬编码的 Provider 默认值**：`DEFAULT_OPENAI_BASE_URL` 指向 right.codes 而非 `api.openai.com`
8. **runtime.py 过大（779 行）**：Page 类承担了太多职责（解析、记忆管理、脱敏、delegate、durable 记忆），可以继续拆分
9. **没有类型标注**：参数和返回值几乎都没有 type hints
10. **Shell 执行是同步阻塞的**：`subprocess.run()` 会阻塞整个 Agent 循环

### 8.4 可优化建议

| 优化方向 | 具体建议 | 优先级 |
|---|---|---|
| **引入 Protocol 接口** | 定义 `class ModelClient(Protocol): def complete(...) -> str: ...` | 中 |
| **流式输出** | 让 `complete()` 返回 Iterator[str]，`AgentLoop` 支持增量解析 | 高 |
| **Agent 策略可插拔** | 抽象出 `AgentStrategy`（ReAct / PlanExecute / Reflection），通过参数选择 | 中 |
| **工具并行执行** | 模型一次返回多个 tool 时并行跑（注意顺序依赖） | 低 |
| **拆分 runtime.py** | 把 `parse()`/`parse_xml_tool()` 移到 `parser.py`，把 durable 记忆逻辑独立 | 中 |
| **错误类型化** | 定义 `PageError` 基类 + 子类（`ToolError`、`ModelError`、`SecurityError`） | 中 |
| **流式 Shell 输出** | 支持 `subprocess.Popen` + 实时回传 stdout | 低 |
| **支持 OpenAI 原生 Function Calling** | 作为可选解析模式，但保持 XML 作为默认（Provider 无关） | 低 |

---

## 九、我应该重点学习什么

### 9.1 最值得学习的技术点（按优先级排序）

| 排名 | 技术点 | 对应源码 | 为什么值得学 | 适用场景 |
|---|---|---|---|---|
| 1 | **ReAct 控制循环设计** | `agent_loop.py` | Agent 框架的经典模式，面试必问 | 任何 Agent 系统 |
| 2 | **工具安全闸口模式** | `tool_executor.py:execute()` | 六层校验链是实用安全设计的典范 | 任何需要执行外部命令/代码的系统 |
| 3 | **上下文分段预算控制** | `context_manager.py:build()` | 真实场景中 token 成本控制的核心技术 | 任何 LLM 应用 |
| 4 | **分层记忆设计** | `features/memory.py` | 三层记忆（短期/情节/持久）比简单的 history 更高级 | 需要跨轮上下文的 Agent |
| 5 | **Provider Adapter 模式** | `providers/clients.py` | 抹平不同 LLM API 差异的经典做法 | 需要支持多 LLM 的应用 |
| 6 | **Checkpoint/Resume 机制** | `checkpoint.py` | 长时间任务的容错恢复设计 | 需要可靠性的 Agent 系统 |
| 7 | **零外部依赖的工程实践** | 整体 | 只用标准库构建完整 Agent 框架 | 对部署环境有约束的场景 |
| 8 | **测试驱动设计** | `FakeModelClient` + tests/ | Agent 测试不依赖真实 API | 所有 Agent 项目 |
| 9 | **原子写入** | `run_store.py` | 先写临时文件再 replace，保证数据完整性 | 任何需要持久化的系统 |
| 10 | **路径沙箱** | `Page.path()` | `os.path.commonpath` 防路径逃逸 | 任何需要文件操作安全的系统 |

### 9.2 可以迁移到你项目的设计

1. **`ToolExecutor` 的多层校验链** → 任何需要安全执行外部命令的系统
2. **`ContextManager` 的分段预算压缩** → 任何需要管理 LLM 上下文的应用
3. **`FakeModelClient` 测试模式** → 让 Agent 集成测试不依赖真实 API
4. **原子写入 + JSONL trace** → 任何需要审计日志的系统
5. **`ToolContext` 窄上下文模式** → 工具函数不直接依赖 Agent，便于测试和复用

### 9.3 适合简历表达的项目亮点

> **项目：本地 Coding Agent 框架（Page 源码分析）**
>
> - 深入分析了一个完整的 Agent Harness 框架源码（~3160 行 Python，**零外部依赖**），涵盖控制循环、工具安全、上下文管理、分层记忆、会话恢复、多 Provider 适配等核心 Agent 设计
> - 掌握了 **ReAct 循环**的工程实现：感知（context_manager）→ 决策（model_client）→ 行动（tool_executor）→ 记录（trace/report）
> - 理解了**工具安全闸口的六层校验链**设计：白名单 → 存在性 → 参数校验（含路径沙箱）→ 防重复 → 审批 → 执行前后快照对比
> - 掌握了 **LLM Provider Adapter 模式**：用统一 `complete()` 接口抹平 OpenAI/Anthropic/Ollama API 差异
> - 理解了**上下文预算控制**：分段预算 + 有序压缩，确保 prompt 不超出 token 限制
> - 能独立设计类似的 Agent 执行框架，理解 Agent Harness vs Agent 的本质区别

### 9.4 面试可能被问的问题与回答方向

**Q1："Agent 的控制循环怎么设计？"**

> A：核心是 `while tool_steps < max_steps` 的 ReAct 循环。每轮做四件事：① 组装 prompt（prefix + memory + history + request）；② 调模型；③ 解析模型输出（tool / final / retry）；④ 如果是 tool 就执行并记录，回到循环；如果是 final 就返回。关键设计包括：最大步数限制、最大尝试次数（防止连续 retry）、每步都写 trace 和 checkpoint。

**Q2："怎么保证 Agent 工具调用的安全？"**

> A：六层校验链。① 白名单检查——只能调用显式注册的工具；② 存在性检查——工具必须在注册表中；③ 参数校验——路径沙箱（`os.path.commonpath` 防止 `../` 逃逸）、参数范围（如 timeout 1-120s）、patch_file 的"精确一次"约束；④ 防重复检查——连续两次相同调用会被拦截；⑤ 审批——risky 工具需要用户确认（三级策略：ask/auto/never）；⑥ 执行前后快照对比——精确追踪文件变化。

**Q3："上下文太长怎么处理？"**

> A：三段式策略。① 分层上下文：prefix（稳定规则）、memory（轻量工作集）、history（完整事件流）分开管理；② 分段预算控制：每段有独立预算（如 history 5200 字符），超预算时按优先级压缩（先 relevant_memory → history → memory → prefix，最新用户请求永不裁剪）；③ 历史智能压缩：旧轮次的 read_file 去重并用文件摘要替代、旧 tool 结果只保留前 3 行。

**Q4："怎么支持多个 LLM Provider？"**

> A：Adapter 模式。所有 Client 实现统一的 `complete(prompt, max_tokens) → str` 接口（鸭子类型，无抽象基类）。CLI 层根据 `--provider` 参数选择具体实现。Provider 内部的 HTTP 协议、JSON 结构、SSE 解析等差异全在 Client 内部消化。加上 `supports_prompt_cache` 标记让 ContextManager 知道是否可以启用缓存。

**Q5："Session 恢复怎么做？"**

> A：Checkpoint 体系。每次工具执行后自动创建 checkpoint，保存运行时身份（cwd、model、tool_signature、workspace_fingerprint 等）和关键文件新鲜度。恢复时逐项校验：文件是否被外部修改（新鲜度变化）→ partial-stale；运行时配置是否一致（模型变了、工具签名变了）→ workspace-mismatch；全通过 → full-valid。用户可以通过 `--resume latest` 恢复最近会话。

### 9.5 如何用自己的话讲这个项目（30 秒电梯演讲版）

> "Page 是一个本地 Coding Agent 的执行框架。它本质上是一个**套在 LLM 外面的安全控制循环**。你把一个用户请求给它，它就会在 while 循环里不断地：拼 prompt → 调模型 → 解析输出 → 如果是工具调用就执行工具 → 把结果写回历史 → 继续下一轮，直到模型返回 final answer 或者达到步数上限。"

> "它的设计亮点在于三个'安全闸口'：第一，**工具不是模型想调就能调的**，要经过白名单、参数校验、路径沙箱、审批四层检查；第二，**每次发给模型的 prompt 都有预算控制**，不会无限膨胀；第三，**每一步都有 trace 和 checkpoint**，挂了可以恢复，事后可以审计。"

### 9.6 二次开发的最佳切入点（从简单到复杂）

| 难度 | 切入点 | 具体做法 |
|---|---|---|
| 🟢 入门 | 新增一个工具 | 在 `tools.py` 加 spec + runner + validate 分支 |
| 🟢 入门 | 接入新的 LLM Provider | 在 `providers/clients.py` 加一个新 Client 类 |
| 🟡 进阶 | 改进 Context 压缩策略 | 修改 `context_manager.py` 的 reduction 逻辑或预算分配 |
| 🟡 进阶 | 实现流式输出 | 改 `complete()` 为 generator，改 `AgentLoop` 支持增量解析 |
| 🔴 挑战 | 新增 Agent 策略（Plan-Execute） | 新增 strategy 类，让 `ask()` 支持策略参数 |
| 🔴 挑战 | 真正的多 Agent 协作 | 扩展 `delegate` 为双向通信 + 并行执行 |

---

## 十、最终总结

### 10.1 项目整体架构图（Mermaid）

```mermaid
flowchart TD
    subgraph 入口层
        CLI[cli.py<br/>main / build_agent / build_arg_parser]
    end

    subgraph 编排层
        PICO[runtime.py: Page<br/>Agent 运行时本体]
        LOOP[agent_loop.py: AgentLoop<br/>ReAct 控制循环]
    end

    subgraph Context层
        CM[context_manager.py<br/>ContextManager<br/>prompt 组装 + 预算控制]
        PP[prompt_prefix.py<br/>System Prompt + 工具签名]
    end

    subgraph Tool层
        TOOLS[tools.py<br/>工具白名单 + 校验]
        TE[tool_executor.py<br/>ToolExecutor 六层安全闸口]
        TC[tool_context.py<br/>窄上下文]
    end

    subgraph Memory层
        LM[features/memory.py<br/>LayeredMemory 三层记忆]
    end

    subgraph Provider层
        MC[providers/clients.py<br/>Fake / Ollama / OpenAI / Anthropic]
    end

    subgraph 持久化层
        SS[session_store.py<br/>Session JSON]
        RS[run_store.py<br/>Run 工件原子写]
        CP[checkpoint.py<br/>Checkpoint + Resume]
        TS[task_state.py<br/>TaskState 状态机]
    end

    subgraph 基础层
        WS[workspace.py<br/>Git 快照 + 路径沙箱]
        SEC[security.py<br/>脱敏 + 环境变量过滤]
    end

    CLI --> PICO
    PICO --> LOOP
    LOOP --> CM
    CM --> PP
    LOOP --> MC
    LOOP --> TE
    TE --> TOOLS
    TE --> TC
    LOOP --> LM
    PICO --> SS
    PICO --> RS
    PICO --> CP
    LOOP --> TS
    PICO --> WS
    PICO --> SEC
```

### 10.2 核心执行链路

```text
用户输入 → cli.main()
  → build_agent(args): 装配 Workspace + ModelClient + Page
    → Page.ask(user_message)
      → AgentLoop.run(message)
        ┌─ while 循环 ──────────────────────────────┐
        │ ① ContextManager.build() → 受控 prompt    │
        │ ② model_client.complete(prompt) → raw     │
        │ ③ Page.parse(raw) → tool | final | retry  │
        │ ④ [if tool] ToolExecutor.execute()        │
        │     → 六层校验 → 执行 → 快照 diff          │
        │ ⑤ record history + trace + checkpoint     │
        │ ⑥ 回到 ① 或返回 final answer              │
        └────────────────────────────────────────────┘
      → report.json + task_state.json + trace.jsonl
```

### 10.3 关键文件速查表

| 想了解什么 | 去哪个文件 |
|---|---|
| Agent 怎么启动的 | `cli.py` |
| Agent 包含哪些模块 | `runtime.py:Page.__init__()` |
| ReAct 循环怎么写 | `agent_loop.py:AgentLoop.run()` |
| Prompt 怎么拼的 | `context_manager.py:ContextManager.build()` |
| System Prompt 内容 | `prompt_prefix.py:build_prompt_prefix()` |
| 工具有哪些、怎么加新工具 | `tools.py` |
| 工具怎么安全执行的 | `tool_executor.py:ToolExecutor.execute()` |
| 上下文太长怎么办 | `context_manager.py` 的 reduction 逻辑 |
| 记忆怎么跨轮保持 | `features/memory.py:LayeredMemory` |
| 怎么支持多个 LLM | `providers/clients.py` |
| Session 怎么恢复 | `checkpoint.py:evaluate_resume_state()` |
| 一次 run 的状态跟踪 | `task_state.py:TaskState` |
| 运行工件存在哪 | `run_store.py:RunStore` |
| 敏感信息怎么保护 | `security.py` |
| 怎么测试 Agent | `tests/test_page.py` + `FakeModelClient` |

### 10.4 关键类/函数清单

| 类/函数 | 文件:行号 | 重要程度 |
|---|---|---|
| `Page` | `runtime.py:53` | 🔴🔴🔴 中心协调者 |
| `Page.ask()` | `runtime.py:502` | 🔴🔴🔴 顶层接口 |
| `Page.parse()` | `runtime.py:645` | 🔴🔴 输出解析 |
| `AgentLoop` | `agent_loop.py:12` | 🔴🔴🔴 控制循环 |
| `AgentLoop.run()` | `agent_loop.py:20` | 🔴🔴🔴 主循环体 |
| `ContextManager` | `context_manager.py:41` | 🔴🔴 Context 管理 |
| `ContextManager.build()` | `context_manager.py:55` | 🔴🔴 Prompt 组装 |
| `build_tool_registry()` | `tools.py:49` | 🔴🔴 工具注册 |
| `validate_tool()` | `tools.py:63` | 🔴 工具校验 |
| `ToolExecutor` | `tool_executor.py:37` | 🔴🔴 安全闸口 |
| `ToolExecutor.execute()` | `tool_executor.py:40` | 🔴🔴 六层校验链 |
| `build_prompt_prefix()` | `prompt_prefix.py:30` | 🔴 System Prompt |
| `LayeredMemory` | `features/memory.py` | 🔴 分层记忆 |
| `DurableMemoryStore` | `features/memory.py` | 🟡 持久记忆 |
| `evaluate_resume_state()` | `checkpoint.py:35` | 🔴 恢复状态评估 |
| `create_checkpoint()` | `checkpoint.py:117` | 🟡 Checkpoint 创建 |
| `build_agent()` | `cli.py:152` | 🔴 CLI 装配 |
| `_build_model_client()` | `cli.py:106` | 🟡 Provider 选择 |
| `FakeModelClient` | `providers/clients.py:17` | 🟡 测试核心 |
| `OpenAICompatibleModelClient` | `providers/clients.py:220` | 🟡 OpenAI 适配 |
| `AnthropicCompatibleModelClient` | `providers/clients.py:348` | 🟡 Anthropic 适配 |
| `TaskState` | `task_state.py:24` | 🟡 状态机 |
| `RunStore` | `run_store.py:18` | 🟡 工件落盘 |
| `WorkspaceContext.build()` | `workspace.py:48` | 🟡 Git 快照 |
| `Page.path()` | `runtime.py:771` | 🟡 路径沙箱核心 |

---

> **最后的话**：Page 是一个设计精良的教学级 Agent 框架。代码量不大（~3160 行 Python），但涵盖了 Agent 框架的几乎所有核心主题：控制循环、工具安全、上下文管理、记忆系统、会话恢复、多 Provider 适配。如果你能完整理解它，并能自己从头写一个 mini-page，你就已经掌握了 Agent 框架工程师的核心能力。
>
> **推荐学习路径**：先读 `examples/mini-page/`（15 分钟理解骨架）→ 再读第一遍主流程（2 小时建立全局理解）→ 再深入 `tool_executor.py` 和 `context_manager.py`（理解精华设计）→ 最后扫一遍 `features/memory.py` 和 `providers/clients.py`（理解扩展点）。
