# Page 与 mini-page 的 LangGraph 实现方案

> 作者视角：AI Agent 工程师
> 日期：2026-06-27
> 前置阅读：[[page-overview]]

---

## 目录

1. [为什么选择 LangGraph](#一为什么选择-langgraph)
2. [mini-page LangGraph 版（教学级）](#二mini-page-langgraph-版教学级)
3. [Page 完整版 LangGraph 方案](#三page-完整版-langgraph-方案)
4. [关键模块的 LangGraph 替代对照](#四关键模块的-langgraph-替代对照)
5. [工作量评估](#五工作量评估)
6. [面试价值分析](#六面试价值分析)

---

## 一、为什么选择 LangGraph

### 1.1 LangGraph 解决了 Page 手写版的哪些痛点

| Page 手写版痛点 | LangGraph 如何解决 |
|---|---|
| `agent_loop.py` 的 while 循环是硬编码的 ReAct，不可替换 | `StateGraph` 让控制流变成声明式图，ReAct / Plan-Execute / 自定义策略都只是换图结构 |
| `providers/clients.py` 用 `urllib.request` 手写 HTTP + SSE | `ChatOpenAI` / `ChatAnthropic` / `ChatOllama` 一行初始化 |
| `checkpoint.py` 自实现 checkpoint 序列化/校验 | LangGraph checkpointer（SqliteSaver / PostgresSaver）原生支持，自动保存每步状态 |
| 流式输出缺失（`complete()` 阻塞等全文） | LangGraph `.astream()` / `.astream_events()` 原生支持 token 级流式 |
| delegate 子 Agent 深度限制 1 层 | LangGraph 子图（subgraph）天然支持任意深度的嵌套 agent |
| 没有 Human-in-the-loop 的标准抽象 | `interrupt()` + `Command(resume=...)` 是 LangGraph 的一等公民 |
| 错误处理直接抛 `RuntimeError` | LangGraph 的 `Command(goto=...)` 支持动态路由 + 错误恢复路径 |
| `context_manager.py` 手写分段预算 + 压缩 | `trim_messages` + `RemoveMessage` 自动化上下文管理 |

### 1.2 LangGraph 核心概念与 Page 概念的对应

| LangGraph 概念 | Page 对应 | 说明 |
|---|---|---|
| `StateGraph` | `AgentLoop.run()` 的 while 循环骨架 | 声明式定义状态流转图 |
| `State` (Annotation) | `TaskState` + `session["history"]` | 图中流转的结构化数据 |
| `Node` | 循环中的每一步（build_prompt / call_model / parse / execute_tool） | 图的执行单元 |
| `Edge` | while 循环中的 `continue` / `return` | 条件跳转逻辑 |
| `ToolNode` | `ToolExecutor.execute()` | 工具执行的标准节点 |
| `checkpointer` | `checkpoint.py` + `session_store.py` | 状态持久化与恢复 |
| `interrupt` | `approval_policy = "ask"` 的审批流程 | 暂停等待人工输入 |
| `Store` (BaseStore) | `features/memory.py` 的 DurableMemoryStore | 跨会话的持久记忆 |
| `ChatModel` | `providers/clients.py` 的各种 Client | 统一的 LLM 调用接口 |

---

## 二、mini-page LangGraph 版（教学级）

### 2.1 目标

保持 mini-page 的教学定位：**<200 行代码，展示 LangGraph 实现 Agent 的最小骨架**。
完整可运行，不依赖真实 LLM API（用 FakeModelClient 测试）。

### 2.2 架构对比

```
┌─── 手写版 mini-page 架构 ───┐     ┌─── LangGraph 版 mini-page 架构 ───┐
│                              │     │                                    │
│  Page.ask()                  │     │  StateGraph("agent")              │
│    └─ AgentLoop.run()        │     │    │                              │
│         while loop:          │     │    ├─ Node: build_prompt          │
│           build_prompt()     │     │    ├─ Node: call_model            │
│           model.complete()   │  →  │    ├─ Node: parse_or_route       │
│           parse()            │     │    │   ├─ [tool] → ToolNode      │
│           execute_tool()     │     │    │   └─ [final] → END          │
│           record()           │     │    └─ Edge: tool → build_prompt   │
│                              │     │                                    │
│  核心架构，手工控制流          │     │  声明式图，框架托管控制流            │
│  ~200 行                      │     │  ~180 行                          │
└──────────────────────────────┘     └────────────────────────────────────┘
```

### 2.3 完整代码

```python
"""
mini-page-langgraph — LangGraph 教学版 Page Agent
~180 行，展示 LangGraph 实现 Agent 的最小必要
依赖: langgraph, langchain-core
"""

from __future__ import annotations

import re
import json
import uuid
from typing import Annotated, Any, Literal, TypedDict
from pathlib import Path

from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage, SystemMessage
from langchain_core.tools import tool
from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import RunnableConfig

# ═══════════════════════════════════════════════════
# 1. 工具定义（与手写版 mini-page 的 5 个工具一致）
# ═══════════════════════════════════════════════════

IGNORED_NAMES = {".git", ".page", "__pycache__", ".pytest_cache", "node_modules"}


@tool
def list_files(path: str = ".") -> str:
    """List files in the workspace."""
    p = Path(path)
    if not p.is_dir():
        return f"error: {path} is not a directory"
    entries = [e for e in sorted(p.iterdir(), key=lambda x: (x.is_file(), x.name.lower()))
               if e.name not in IGNORED_NAMES]
    lines = [f"{'[D]' if e.is_dir() else '[F]'} {e.name}" for e in entries[:120]]
    return "\n".join(lines) or "(empty)"


@tool
def read_file(path: str, start: int = 1, end: int = 120) -> str:
    """Read a UTF-8 file by line range."""
    p = Path(path)
    if not p.is_file():
        return f"error: {path} is not a file"
    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    body = "\n".join(f"{n:>4}: {line}" for n, line in enumerate(lines[start - 1:end], start=start))
    return f"# {path}\n{body}"


@tool
def search(pattern: str, path: str = ".") -> str:
    """Search text in the workspace."""
    import subprocess
    if subprocess.getstatusoutput("where rg")[0] == 0:
        result = subprocess.run(["rg", "-n", "--smart-case", "--max-count", "80", pattern, str(path)],
                                capture_output=True, text=True)
        return result.stdout.strip() or "(no matches)"
    matches = []
    base = Path(path)
    files = [base] if base.is_file() else [f for f in base.rglob("*") if f.is_file()]
    for fp in files:
        if any(part in IGNORED_NAMES for part in fp.parts):
            continue
        for n, line in enumerate(fp.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
            if pattern.lower() in line.lower():
                matches.append(f"{fp}:{n}:{line}")
                if len(matches) >= 80:
                    return "\n".join(matches)
    return "\n".join(matches) or "(no matches)"


@tool
def write_file(path: str, content: str) -> str:
    """Write a text file."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return f"wrote {path}"


@tool
def patch_file(path: str, old_text: str, new_text: str) -> str:
    """Replace one exact text block in a file."""
    p = Path(path)
    if not p.is_file():
        return f"error: {path} is not a file"
    text = p.read_text(encoding="utf-8")
    count = text.count(old_text)
    if count != 1:
        return f"error: old_text must occur exactly once, found {count}"
    p.write_text(text.replace(old_text, new_text, 1), encoding="utf-8")
    return f"patched {path}"


TOOLS = [list_files, read_file, search, write_file, patch_file]
TOOLS_BY_NAME = {t.name: t for t in TOOLS}

# ═══════════════════════════════════════════════════
# 2. 状态定义（对应手写版的 TaskState + history）
# ═══════════════════════════════════════════════════


class AgentState(TypedDict):
    """LangGraph 图的完整状态。checkpointer 自动持久化此状态."""
    messages: Annotated[list[BaseMessage], add_messages]  # 对话历史（自动追加）
    tool_steps: int  # 工具调用计数（代替手写版的 task_state.tool_steps）
    final_answer: str  # 最终输出


def initial_state(user_message: str) -> AgentState:
    return {
        "messages": [HumanMessage(content=user_message)],
        "tool_steps": 0,
        "final_answer": "",
    }

# ═══════════════════════════════════════════════════
# 3. 节点定义（对应手写版 AgentLoop 循环中的步骤）
# ═══════════════════════════════════════════════════

SYSTEM_PROMPT = """You are mini-page, a small local coding agent.
Work in a workspace directory. Use tools to read/write/edit files, then return <final>answer</final>.

Rules:
- Use exactly one tool per step, or return <final> when done
- Never guess — read files before editing
- Paths are relative to the workspace root
"""


def build_prompt(state: AgentState) -> dict:
    """对应 ContextManager.build() — 简化版只插入 system prompt."""
    messages = state["messages"]
    if not messages or not isinstance(messages[0], SystemMessage):
        return {"messages": [SystemMessage(content=SYSTEM_PROMPT)]}
    return {}


def call_model(state: AgentState, config: RunnableConfig) -> dict:
    """对应 model_client.complete() — 调用 LLM."""
    model: BaseChatModel = config["configurable"]["model"]
    response = model.bind_tools(TOOLS).invoke(state["messages"])
    return {"messages": [response]}


def route_after_model(state: AgentState, config: RunnableConfig) -> Literal["tools", "__end__"]:
    """对应 Page.parse() — 判断模型输出去向.

    LangGraph 的 ToolNode 处理原生 tool_calls，不需要手写正则解析 <tool> / <final>.
    如果要兼容非原生 function calling 模型，可在此添加 XML 解析逻辑.
    """
    last_msg = state["messages"][-1]
    max_steps = config.get("configurable", {}).get("max_steps", 6)

    if state["tool_steps"] >= max_steps:
        return "__end__"

    if hasattr(last_msg, "tool_calls") and last_msg.tool_calls:
        return "tools"
    return "__end__"


def before_tools(state: AgentState) -> dict:
    """对应 task_state.record_tool() — 计数."""
    return {"tool_steps": state["tool_steps"] + 1}


def extract_final(state: AgentState) -> dict:
    """提取最终答案."""
    last_msg = state["messages"][-1]
    content = last_msg.content if hasattr(last_msg, "content") else str(last_msg)
    return {"final_answer": str(content)}

# ═══════════════════════════════════════════════════
# 4. 构建图（对应 AgentLoop.run() 的控制流）
# ═══════════════════════════════════════════════════


def build_agent(max_steps: int = 6) -> StateGraph:
    """构建 LangGraph agent 图.

    对应关系:
        手写版 AgentLoop.run() 的 while 循环
        → LangGraph StateGraph 的 build_prompt → call_model → [tools] 循环
    """
    workflow = StateGraph(AgentState)

    # 添加节点
    workflow.add_node("build_prompt", build_prompt)
    workflow.add_node("call_model", call_model)
    workflow.add_node("tools", before_tools)
    workflow.add_node("execute_tools", ToolNode(TOOLS))
    workflow.add_node("extract_final", extract_final)

    # 设置入口
    workflow.set_entry_point("build_prompt")

    # 添加边（声明式控制流，替代手写 while + if/continue）
    workflow.add_edge("build_prompt", "call_model")
    workflow.add_conditional_edges("call_model", route_after_model, {
        "tools": "tools",
        "__end__": "extract_final",
    })
    workflow.add_edge("tools", "execute_tools")
    workflow.add_edge("execute_tools", "build_prompt")  # 回到循环起点
    workflow.add_edge("extract_final", END)

    return workflow

# ═══════════════════════════════════════════════════
# 5. 使用示例
# ═══════════════════════════════════════════════════


class MiniPageLangGraph:
    """对外接口，对应手写版 Page 类."""

    def __init__(self, model: BaseChatModel, max_steps: int = 6):
        self.model = model
        workflow = build_agent(max_steps=max_steps)
        self.app = workflow.compile(checkpointer=MemorySaver())

    def ask(self, user_message: str, thread_id: str | None = None) -> str:
        """对应手写版 Page.ask() → AgentLoop.run()."""
        if thread_id is None:
            thread_id = str(uuid.uuid4())
        config = RunnableConfig(
            configurable={"model": self.model, "max_steps": 6, "thread_id": thread_id}
        )
        result = self.app.invoke(initial_state(user_message), config)
        return result.get("final_answer", "")

    async def astream(self, user_message: str, thread_id: str | None = None):
        """流式输出 — 手写版没有此能力."""
        if thread_id is None:
            thread_id = str(uuid.uuid4())
        config = RunnableConfig(
            configurable={"model": self.model, "max_steps": 6, "thread_id": thread_id}
        )
        async for event in self.app.astream_events(initial_state(user_message), config, version="v2"):
            yield event


# ═══════════════════════════════════════════════════
# 6. 测试（使用 FakeModelClient 等价物）
# ═══════════════════════════════════════════════════

def test_mini_page_langgraph():
    """对应 test_agent_loop.py::test_agent_loop_runs_tool_then_final_and_writes_evidence"""
    from langchain_core.language_models.fake_chat_models import GenericFakeChatModel

    # GenericFakeChatModel 按顺序返回预设消息，等价于手写版的 FakeModelClient
    fake_model = GenericFakeChatModel(
        messages=[
            AIMessage(content="", tool_calls=[{
                "name": "read_file",
                "args": {"path": "hello.txt", "start": 1, "end": 1},
                "id": "call_1",
            }]),
            AIMessage(content="Done."),
        ]
    )

    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "hello.txt").write_text("alpha\n", encoding="utf-8")
        import os
        os.chdir(tmp)
        agent = MiniPageLangGraph(model=fake_model, max_steps=4)
        answer = agent.ask("Inspect hello.txt")
        assert answer == "Done."
        print("✓ test passed")
```

### 2.4 行数对比

| 模块 | 手写版 mini-page | LangGraph 版 mini-page | 变化 |
|---|---|---|---|
| 工具定义 | ~70 行 | ~70 行（`@tool` 装饰器，基本不变） | 持平 |
| 控制循环 | ~55 行 (`agent_loop.py`) | ~30 行 (`build_agent()` 图定义) | **-45%** |
| 状态管理 | ~40 行 (`state.py`) | ~15 行 (`AgentState` TypedDict) | **-62%** |
| 上下文管理 | ~30 行 (`context_manager.py`) | ~10 行 (`build_prompt` 节点) | **-66%** |
| 输出解析 | ~20 行 (`Page.parse()`) | 0 行 (LangGraph ToolNode 处理) | **-100%** |
| Provider 适配 | ~30 行 | 0 行 (LangChain ChatModel) | **-100%** |
| Session 持久化 | ~30 行 | 0 行 (MemorySaver) | **-100%** |
| **总计** | **~200 行** | **~180 行** | **-10%** |

> 说明：mini-page 的 LangGraph 版行数减少不多，因为 mini-page 本身就是极简实现。LangGraph 版的价值在于：
> 1. 代码更声明式（图结构一目了然）
> 2. 自带 checkpoint/streaming/HITL（手写版没有）
> 3. 工具调用使用原生 function calling 协议，不再手写 `<tool>` XML 解析

---

## 三、Page 完整版 LangGraph 方案

### 3.1 目标

完整复刻 Page 的全部能力，同时利用 LangGraph 框架简化核心逻辑。**目标代码量：~2000 行（原版 3160 行，减少约 35%）**。

### 3.2 模块级别的替代方案

```
原版 Page 模块结构                      LangGraph 版模块结构
═══════════════════                    ═══════════════════
page/                                  page_lg/
├── cli.py          (358行)            ├── cli.py          (~150行)  # 大幅简化
├── runtime.py      (779行)            ├── graph.py        (~200行)  # 新：图定义
│   ├── Page 类                         │   └── build_page_graph()
│   ├── parse()                        ├── nodes.py        (~150行)  # 新：节点实现
│   ├── ask()                          │   ├── build_prompt_node
│   └── run_tool()                     │   ├── call_model_node
├── agent_loop.py   (239行)            │   ├── parse_or_route
│   └── AgentLoop.run()                │   └── extract_final
├── context_manager (509行)            ├── context.py      (~200行)  # trim_messages 替代
│   └── ContextManager.build()         │
├── tools.py         (283行)           ├── tools.py        (~200行)  # @tool 装饰器
├── tool_executor.py (160行)           ├── tool_executor.py (~120行) # custom ToolNode
├── prompt_prefix.py  (94行)           ├── prompts.py       (~60行)  # ChatPromptTemplate
├── workspace.py     (134行)           ├── workspace.py    (~130行)  # 基本保留
├── checkpoint.py    (175行)           ├── checkpoint.py    (~60行)  # SqliteSaver 替代
├── task_state.py    (110行)           ├── state.py         (~60行)  # AgentState TypedDict
├── run_store.py      (85行)           ├── run_store.py     (~85行)  # 保留
├── session_store.py  (25行)           │                     (被 checkpointer 替代)
├── security.py      (100行)           ├── security.py     (~100行)  # 保留
├── features/                          ├── memory.py       (~200行)  # Store API
│   └── memory.py    (600行)           │
├── providers/                         │                     (被 LangChain ChatModel 替代)
│   └── clients.py   (447行)           │
└── evaluation/       (不变)            └── evaluation/      (不变)
    ├── evaluator.py                       ├── evaluator.py
    └── metrics.py                         └── metrics.py

总行数: ~3160                          总行数: ~2000 (-35%)
```

### 3.3 核心图设计（替代 AgentLoop + Page.parse + 六层安全闸口）

```python
"""
graph.py — LangGraph 版 Page 的完整图定义
替代原版 agent_loop.py (239行) + runtime.py 中的 ask()/parse() (~200行)
"""

from typing import Annotated, Any, Literal, TypedDict
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.store.base import BaseStore
from langgraph.types import Command, interrupt
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage
from langchain_core.tools import BaseToolType
from langchain_core.runnables import RunnableConfig

from .state import AgentState, TaskMetadata
from .nodes import (
    build_prompt_node,       # 替代 ContextManager.build()
    call_model_node,         # 替代 model_client.complete()
    update_memory_node,      # 替代 update_memory_after_tool()
    write_audit_node,        # 替代 emit_trace() + write_task_state()
    extract_final_node,      # 提取最终答案
)
from .tool_executor import SafeToolNode  # 自定义 ToolNode：六层安全闸口


# ═══════════════════════════════════════════════════
# 图定义（声明式控制流，替代手写 while 循环）
# ═══════════════════════════════════════════════════

def build_page_graph() -> StateGraph:
    """构建完整的 Page Agent 图.

    控制流对比:
        原版:  while tool_steps < max_steps:
                   build_prompt → model.complete → parse → [tool | final | retry]
               → 手动 continue / return

        LG 版: StateGraph(
                   build_prompt → call_model → route
                   → [tool] → safe_execute → update_memory → write_audit → build_prompt
                   → [final] → extract_final → END
                   → [retry] → build_prompt  (model 输出不合格，重试)
               )
               # 框架自动管理循环 + checkpoint
    """
    workflow = StateGraph(AgentState)

    # ── 添加节点 ──────────────────────────────
    workflow.add_node("build_prompt", build_prompt_node)
    workflow.add_node("call_model", call_model_node)
    workflow.add_node("safe_execute_tools", SafeToolNode())  # 六层安全闸口
    workflow.add_node("update_memory", update_memory_node)
    workflow.add_node("write_audit", write_audit_node)
    workflow.add_node("extract_final", extract_final_node)

    # ── 设置入口 ──────────────────────────────
    workflow.set_entry_point("build_prompt")

    # ── 声明式控制流 ──────────────────────────
    workflow.add_edge("build_prompt", "call_model")

    # 核心路由：替代 Page.parse() 的分支逻辑
    workflow.add_conditional_edges(
        "call_model",
        route_after_model,  # 返回 "tools" | "final" | "retry"
        {
            "tools": "safe_execute_tools",
            "final": "extract_final",
            "retry": "build_prompt",  # 重试（格式错误等）
        },
    )

    # tool 执行后的链路
    workflow.add_edge("safe_execute_tools", "update_memory")
    workflow.add_edge("update_memory", "write_audit")
    workflow.add_edge("write_audit", "build_prompt")  # 回到循环起点

    # 结束
    workflow.add_edge("extract_final", END)

    return workflow


def route_after_model(state: AgentState, config: RunnableConfig) -> Literal["tools", "final", "retry"]:
    """路由逻辑 — 替代原版 Page.parse() + AgentLoop 中的 if/elif/else.

    优先级：
    1. 步数耗尽 → final（兜底）
    2. 有 tool_calls → tools
    3. 正常文本输出 → final
    4. 格式异常/重试次数超限 → retry
    """
    task = state["task_metadata"]
    max_steps = config.get("configurable", {}).get("max_steps", 6)
    max_attempts = max_steps + 3

    # 步数或重试次数耗尽 → 强制结束
    if task["tool_steps"] >= max_steps:
        return "final"
    if task["attempts"] >= max_attempts:
        return "final"

    last_msg = state["messages"][-1]

    # LangGraph 原生 tool_calls（优先）
    if hasattr(last_msg, "tool_calls") and last_msg.tool_calls:
        return "tools"

    # 对于不支持原生 function calling 的模型，回退到 XML 解析
    content = str(last_msg.content) if hasattr(last_msg, "content") else ""
    if _has_xml_tool(content) or _has_xml_final(content):
        # 记录到 state 中，在下一个节点中解析
        return "tools" if _has_xml_tool(content) else "final"

    # 格式异常 → 重试
    return "retry"


def _has_xml_tool(text: str) -> bool:
    import re
    return bool(re.search(r"<tool>.*?</tool>", text, re.DOTALL))


def _has_xml_final(text: str) -> bool:
    import re
    return bool(re.search(r"<final>.*?</final>", text, re.DOTALL))
```

### 3.4 状态设计（替代 TaskState + session）

```python
"""
state.py — LangGraph 版 Page 的状态定义
替代 task_state.py (110行) + session_store.py (25行)
"""

from typing import Annotated, Any, TypedDict, NotRequired
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class TaskMetadata(TypedDict):
    """单次 run 的元数据 — 替代 TaskState dataclass."""
    run_id: str
    task_id: str
    user_request: str
    tool_steps: int
    attempts: int
    status: str          # "running" | "completed" | "stopped_step_limit" | "stopped_retry_limit"
    stop_reason: str
    final_answer: str


class WorkspaceSnapshot(TypedDict):
    """工作区快照."""
    cwd: str
    branch: str
    git_status: str
    recent_commits: str
    project_docs: str


class AgentState(TypedDict):
    """LangGraph 图的完整状态.

    LangGraph 的 checkpointer 自动持久化此状态到 SQLite，
    替代原版的 session_store.py + 手动序列化.
    """
    # ── 对话历史（add_messages 自动合并）──
    messages: Annotated[list[BaseMessage], add_messages]

    # ── 任务元数据 ──
    task_metadata: TaskMetadata

    # ── 工作区上下文（不变部分）──
    workspace: WorkspaceSnapshot

    # ── 工具白名单 ──
    allowed_tools: list[str]

    # ── 审批策略 ──
    approval_policy: str  # "ask" | "auto" | "never"

    # ── 审计数据（累积）──
    trace_events: list[dict[str, Any]]
    affected_paths: list[str]

    # ── Checkpoint 恢复标记 ──
    resume_from_checkpoint: NotRequired[dict[str, Any]]
```

### 3.5 安全工具执行器（替代 six-layer ToolExecutor）

```python
"""
tool_executor.py — 自定义 SafeToolNode，保留六层安全闸口
替代原版 tool_executor.py (160行)
"""

from typing import Any
from pathlib import Path
from langgraph.prebuilt import ToolNode
from langgraph.types import Command, interrupt
from langchain_core.messages import ToolMessage


class SafeToolNode:
    """LangGraph 版的安全工具执行器.

    保留原版的六层校验链：
    1. 白名单 → 2. 存在性 → 3. 参数校验 → 4. 防重复 → 5. 审批 → 6. 快照对比

    用 LangGraph 的 interrupt() 替代原版的 input() 审批流程.
    """

    def __init__(self, workspace_root: Path = Path.cwd()):
        self.workspace_root = workspace_root
        self._last_tool_call: tuple[str, dict] | None = None  # 防重复
        self._snapshots: list[dict] = []  # 快照链

    def __call__(self, state: dict, config: dict) -> dict:
        last_msg = state["messages"][-1]
        tool_calls = last_msg.tool_calls if hasattr(last_msg, "tool_calls") else []

        tool_messages = []
        for tc in tool_calls:
            result = self._execute_one(state, config, tc["name"], tc["args"], tc["id"])
            tool_messages.append(result)

        return {"messages": tool_messages}

    def _execute_one(self, state: dict, config: dict, name: str, args: dict, call_id: str) -> ToolMessage:
        allowed = state.get("allowed_tools", [])
        approval = state.get("approval_policy", "auto")
        tools = config.get("configurable", {}).get("tools", {})

        # ── 第 1 层：白名单 ────────────────────
        if allowed and name not in allowed:
            return ToolMessage(content=f"error: tool '{name}' not in allowed list",
                               tool_call_id=call_id, name=name)

        # ── 第 2 层：存在性 ────────────────────
        if name not in tools:
            return ToolMessage(content=f"error: unknown tool '{name}'",
                               tool_call_id=call_id, name=name)

        # ── 第 3 层：参数校验 + 路径沙箱 ────────
        err = self._validate_args(name, args)
        if err:
            return ToolMessage(content=f"error: invalid arguments: {err}",
                               tool_call_id=call_id, name=name)

        # ── 第 4 层：防重复 ────────────────────
        call_key = (name, str(args))
        if call_key == self._last_tool_call:
            return ToolMessage(content=f"error: repeated tool call '{name}' with same args",
                               tool_call_id=call_id, name=name)
        self._last_tool_call = call_key

        # ── 第 5 层：审批（LangGraph interrupt）─
        tool_spec = tools[name]
        if tool_spec.get("risky") and approval == "ask":
            # LangGraph 原生 interrupt：暂停等待人工确认
            approved = interrupt({
                "type": "approval_required",
                "tool": name,
                "args": args,
                "message": f"Approve {name} with args {args}?",
            })
            if not approved:
                return ToolMessage(content=f"error: approval denied for '{name}'",
                                   tool_call_id=call_id, name=name)
        elif tool_spec.get("risky") and approval == "never":
            return ToolMessage(content=f"error: risky tool '{name}' blocked in 'never' mode",
                               tool_call_id=call_id, name=name)

        # ── 第 6 层前：执行前快照 ──────────────
        before_snapshot = self._capture_snapshot(args)

        # ── 真正执行 ───────────────────────────
        try:
            from .tools import TOOLS_BY_NAME
            tool_fn = TOOLS_BY_NAME[name]
            content = tool_fn.invoke(args)
        except Exception as exc:
            return ToolMessage(content=f"error: tool '{name}' failed: {exc}",
                               tool_call_id=call_id, name=name)

        # ── 第 6 层后：执行后快照 + diff ───────
        after_snapshot = self._capture_snapshot(args)
        diff = self._diff_snapshots(before_snapshot, after_snapshot)
        if diff:
            state.setdefault("affected_paths", []).extend(diff)

        return ToolMessage(content=str(content), tool_call_id=call_id, name=name)

    def _validate_args(self, name: str, args: dict) -> str | None:
        """路径沙箱 — 保留原版的 validate_tool 逻辑."""
        path_str = args.get("path", "")
        if path_str:
            resolved = Path(path_str).resolve()
            if not str(resolved).startswith(str(self.workspace_root.resolve())):
                return f"path '{path_str}' escapes workspace root"
        return None

    def _capture_snapshot(self, args: dict) -> dict:
        path_str = args.get("path", "")
        if not path_str:
            return {}
        p = Path(path_str)
        if p.exists() and p.is_file():
            import hashlib
            return {path_str: hashlib.sha256(p.read_bytes()).hexdigest()}
        return {}

    def _diff_snapshots(self, before: dict, after: dict) -> list[str]:
        return [k for k in after if k not in before or before[k] != after[k]]
```

### 3.6 上下文管理简化

```python
"""
context.py — LangGraph 版的上下文管理
替代原版 context_manager.py (509行 → ~200行)

核心变化:
- 原版手写分段预算 + 压缩算法
- LangGraph 版用 trim_messages + 自定义策略
"""

from langchain_core.messages import (
    SystemMessage, HumanMessage, trim_messages, filter_messages
)
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder


def build_prompt_template() -> ChatPromptTemplate:
    """替代原版 build_prompt_prefix() + ContextManager.build().

    原版用字符串拼接，这里用 ChatPromptTemplate 管理.
    """
    return ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT_TEMPLATE),
        MessagesPlaceholder(variable_name="memory"),        # 替代 memory section
        MessagesPlaceholder(variable_name="relevant"),      # 替代 relevant_memory section
        MessagesPlaceholder(variable_name="history"),       # 替代 history section（自动裁剪）
        ("human", "{user_request}"),                       # 替代 current request（永不裁剪）
    ])


def trim_history(messages: list, max_tokens: int = 5200):
    """替代原版 ContextManager 的 history 裁剪逻辑.

    LangGraph 内置 trim_messages 自动按 token 数裁剪，优先保留最新消息.
    """
    return trim_messages(
        messages,
        max_tokens=max_tokens,
        strategy="last",        # 保留最新（原版的策略）
        token_counter=len,      # 简化：用字符数近似
        include_system=False,
        start_on="human",
    )
```

### 3.7 新增能力：子 Agent（原版 delegate 的升级版）

```python
"""
原版的 delegate 是极度受限的子 Agent（只读、步数限制、深度限制 1）。
LangGraph 的 subgraph 机制天然支持任意深度的嵌套 + 完整工具集。
"""

def build_delegate_subgraph(parent_state: dict) -> StateGraph:
    """子 Agent 作为 LangGraph subgraph — 替代原版 delegate."""
    subgraph = StateGraph(DelegateState)

    subgraph.add_node("build_prompt", build_delegate_prompt)
    subgraph.add_node("call_model", call_model_node)
    subgraph.add_node("tools", SafeToolNode())
    subgraph.add_node("summarize", summarize_delegate_result)

    subgraph.set_entry_point("build_prompt")
    subgraph.add_edge("build_prompt", "call_model")
    subgraph.add_conditional_edges("call_model", route_delegate, {
        "tools": "tools",
        "final": "summarize",
        "retry": "build_prompt",
    })
    subgraph.add_edge("tools", "build_prompt")
    subgraph.add_edge("summarize", END)

    # 子图可以有自己的 checkpointer，独立的步数限制
    return subgraph.compile()
```

### 3.8 CLI 层简化

```python
"""
cli.py — LangGraph 版 CLI
原版 358 行 → ~150 行

简化点：
- 不需要 _build_model_client() 大段 if-else（LangChain init_chat_model 替代）
- 不需要手动装配 SessionStore / checkpoint
- 不需要手动选择 approval 分支（interrupt 机制托管）
"""

import argparse
import sys
from pathlib import Path
from langchain.chat_models import init_chat_model
from langgraph.checkpoint.sqlite import SqliteSaver

from .graph import build_page_graph
from .workspace import WorkspaceContext


def main():
    args = _parse_args()

    # 原版 ~100 行的 Provider 选择 → 3 行
    model = init_chat_model(
        args.model or "claude-sonnet-4-6",
        model_provider=args.provider or "anthropic",
    )

    # 工作区（保留）
    workspace = WorkspaceContext.build(Path.cwd())

    # 构建图 + checkpointer（替代 SessionStore + checkpoint.py）
    graph = build_page_graph()
    app = graph.compile(
        checkpointer=SqliteSaver.from_conn_string(".page/checkpoints.db"),
    )

    # 运行
    if args.message:
        config = {
            "configurable": {
                "thread_id": workspace.session_id,
                "model": model,
                "max_steps": args.max_steps,
                "approval_policy": args.approval,
                "workspace": workspace,
            }
        }
        result = app.invoke({"messages": [HumanMessage(content=args.message)]}, config)
        print(result.get("task_metadata", {}).get("final_answer", ""))
    else:
        _run_repl(app, model, workspace)
```

### 3.9 能力增强一览

| 能力 | 原版 Page | LangGraph 版 Page | 增强方式 |
|---|---|---|---|
| **ReAct 循环** | ✅ while 循环 | ✅ StateGraph | 声明式，可替换为其他策略 |
| **流式输出** | ❌ 不支持 | ✅ `.astream_events()` | LangGraph 原生 |
| **多 Agent** | ⚠️ delegate 只读/1层 | ✅ subgraph 任意深度 | 子图机制 |
| **HITL 审批** | ✅ `input()` 阻塞 | ✅ `interrupt()` + `Command(resume=...)` | 可接入 UI 而非终端 |
| **错误恢复** | ❌ 直接抛异常 | ✅ `Command(goto=...)` 动态路由 | 失败后自动重试或降级 |
| **并发 tool 调用** | ❌ 不支持 | ✅ ToolNode 自动并行 | 模型返回多个 tool_call 时并行执行 |
| **多 Provider** | ✅ 手写 447 行 adapter | ✅ `init_chat_model` 一行 | 覆盖更多 Provider |
| **Context 裁剪** | ✅ 手写分段预算 | ✅ `trim_messages` + 自定义策略 | 更灵活的裁剪 |
| **Checkpoint** | ✅ 自实现 JSON | ✅ SqliteSaver / PostgresSaver | 生产级持久化 |
| **Prompt 管理** | ✅ 字符串拼接 | ✅ `ChatPromptTemplate` | 可版本管理、热更新 |
| **路径沙箱** | ✅ 手写 | ✅ 保留 | 不变 |
| **Secret 脱敏** | ✅ 手写 | ✅ 保留 | 不变 |
| **审计追踪** | ✅ trace.jsonl + report.json | ✅ 保留 + LangSmith 集成 | 可选接入 LangSmith |

---

## 四、关键模块的 LangGraph 替代对照

### 4.1 控制流：while 循环 → StateGraph

```python
# ═══════ 原版：手写 while 循环 ═══════
class AgentLoop:
    def run(self, user_message):
        while task_state.tool_steps < max_steps and task_state.attempts < max_attempts:
            prompt = context_manager.build(user_message)   # 感知
            raw = model_client.complete(prompt, tokens)    # 决策
            kind, payload = agent.parse(raw)               # 解析
            if kind == "tool":
                result = agent.execute_tool(name, args)     # 行动
                agent.record(result)                       # 记录
                continue
            if kind == "retry":
                agent.record(payload)
                continue
            return str(payload)                            # final → 结束

# ═══════ LangGraph 版：声明式图 ═══════
workflow = StateGraph(AgentState)
workflow.add_node("build_prompt", build_prompt_node)
workflow.add_node("call_model", call_model_node)
workflow.add_node("tools", SafeToolNode())
workflow.add_node("extract_final", extract_final_node)
workflow.add_edge("build_prompt", "call_model")
workflow.add_conditional_edges("call_model", route, {
    "tools": "tools",
    "final": "extract_final",
    "retry": "build_prompt",
})
workflow.add_edge("tools", "build_prompt")
workflow.add_edge("extract_final", END)
# 框架自动处理: while 循环 / checkpoint / 状态持久化 / 流式输出
```

### 4.2 工具系统对照

| 原版 | LangGraph 版 |
|---|---|
| 手写 `TOOL_SPECS` dict + schema 字符串 | `@tool` 装饰器 + Pydantic 类型自动生成 schema |
| 手写 `validate_tool()` 每个分支 | Pydantic 自动校验 + 自定义 `_validate_args()` |
| `ToolExecutor.execute()` 六层 if-else | `SafeToolNode.__call__()` + `interrupt()` |
| `<tool>` XML 正则解析 | 原生 `tool_calls` JSON（或回退到 XML） |
| `tool["run"](args)` 直接调用 | `tool.invoke(args)` LangChain 标准接口 |
| `partial(runner, context)` 闭包注入 | 工具函数闭包 + `config["configurable"]` 传参 |

### 4.3 上下文管理对照

| 原版 | LangGraph 版 |
|---|---|
| 字符串拼接 5 个 section | `ChatPromptTemplate` + `MessagesPlaceholder` |
| 手写 `DEFAULT_SECTION_BUDGETS` 字典 | `trim_messages(max_tokens=..., strategy="last")` |
| 手写 `reduction_order` 裁剪优先级 | 自定义 `token_counter` + `filter_messages` |
| 手写 history 压缩（read_file 去重等） | `RemoveMessage` + 自定义 `filter_` 函数 |
| 稳定 prefix 的 hash 缓存 | LangChain `RunnableBinding` + 自动 cache |

### 4.4 记忆系统对照

| 原版 `features/memory.py` | LangGraph 版 |
|---|---|
| `LayeredMemory` 类 (~400行) | 部分逻辑移动到 `AgentState` 的字段 |
| `DurableMemoryStore` (~200行) | LangGraph `Store` API (BaseStore) |
| 短期工作集：内存 dict | `AgentState` 中 `recent_files` / `task_summary` 字段 |
| 情节笔记：内存 list | `Store.put()` / `Store.search()`（语义检索） |
| 持久记忆：文件系统 MD | `Store` + 自定义文件系统后端 |
| 手写 `_relevance_search` | `Store.search()` 自动语义检索（可选嵌入） |

---

## 五、工作量评估

### 5.1 mini-page LangGraph 版

| 阶段 | 工作内容 | 耗时 |
|---|---|---|
| 工具迁移 | 5 个 `@tool` 装饰器改写 | 0.5 天 |
| 图定义 | `build_agent()` + 节点 + 路由 | 0.5 天 |
| 测试适配 | `GenericFakeChatModel` 替代 `FakeModelClient` | 0.5 天 |
| 文档 | 注释 + 对照说明 | 0.5 天 |
| **总计** | | **2 天** |

### 5.2 Page 完整版 LangGraph

| 阶段 | 工作内容 | 耗时 |
|---|---|---|
| **框架学习** | LangGraph StateGraph / checkpointer / interrupt / Store | 2 天 |
| **图 + 节点** | `graph.py` + `nodes.py`（替代 agent_loop + runtime 核心） | 3 天 |
| **状态重设计** | `AgentState` + `TaskMetadata` TypedDict | 1 天 |
| **工具迁移** | 6 个基础工具 + delegate 的 `@tool` 改写 | 1.5 天 |
| **SafeToolNode** | 六层安全闸口 + `interrupt()` 审批 | 2 天 |
| **上下文简化** | `trim_messages` + `ChatPromptTemplate` | 1.5 天 |
| **Checkpoint 替换** | SqliteSaver 替代自实现 | 1 天 |
| **Memory 迁移** | Store API + 保留 DurableMemoryStore | 2 天 |
| **CLI 简化** | `init_chat_model` 替代手写 Provider 选择 | 0.5 天 |
| **保留模块移植** | workspace / security / run_store / evaluation | 1.5 天 |
| **流式输出** | 新增 `.astream()` 能力 | 1 天 |
| **子 Agent 增强** | subgraph 替代 delegate | 1.5 天 |
| **测试适配** | 17 个测试的 LangGraph 版改写 | 3 天 |
| **文档** | 架构说明 + API 文档 | 1 天 |
| **总计** | | **22 天 (~4.5 周)** |

### 5.3 代码量变化预估

| 版本 | 原版行数 | LangGraph 版行数 | 变化 |
|---|---|---|---|
| mini-page | ~200 | ~180 | -10% |
| Page 完整版 | ~3160 | ~2000 | **-35%** |
| 其中：手写控制流/Provider/Context | ~1400 | ~400 | **-71%** |
| 其中：保留逻辑（工具/安全/审计/workspace） | ~1000 | ~1000 | 持平 |
| 其中：新增能力（流式/子Agent/错误恢复） | 0 | ~600 | 新增 |

---

## 六、面试价值分析

### 6.1 两个版本分别证明什么

| 维度 | 手写版 Page | LangGraph 版 Page |
|---|---|---|
| **证明的能力** | 理解 Agent 底层原理，能设计状态机和控制循环 | 能用工业级框架快速交付，理解生态和最佳实践 |
| **面试适用性** | Agent 框架工程师 / 基础架构岗位 | AI 应用开发 / MLE / 全栈岗位 |
| **核心技术点** | ReAct 手写、安全沙箱、分段预算、Checkpoint 机制 | StateGraph 设计、checkpointer、interrupt/HITL、Store API、子图 |
| **稀缺性** | 高 — 很少人能解释 Agent 控制循环的每一行 | 中高 — LangGraph 开发者多但能设计复杂图的少 |
| **面试官印象** | "这人懂底层实现" | "这人能工程落地" |
| **Token 成本** | 展示对 LLM 调用成本的精细理解 | 展示对框架优势和局限的判断力 |

### 6.2 建议的面试话术

> "我深入分析过一个零依赖的 Agent harness 源码（Page，~3160 行 Python），理解了 ReAct 控制循环、六层工具安全闸口、分段上下文预算控制的全部设计细节。在此基础上，我用 LangGraph 重新实现了它 —— 核心控制流从手写 while 循环变成了 StateGraph 声明式图，六层安全链通过自定义 ToolNode + interrupt() 保留，Checkpoint 机制从手写 JSON 升级到 SqliteSaver。两种实现方式的对比让我深刻理解了框架做了什么、什么是框架无法替代的。"

### 6.3 面试高频考点覆盖

| 面试题 | 手写版能回答 | LangGraph 版能回答 |
|---|---|---|
| Agent 的控制循环怎么设计？ | ✅ 手写 while 的每个细节 | ✅ StateGraph 节点+边的设计选择 |
| 工具调用的安全性如何保证？ | ✅ 六层校验链逐层解释 | ✅ interrupt() + 自定义 ToolNode |
| 上下文过长怎么处理？ | ✅ 分段预算 + 有序压缩 | ✅ trim_messages + 自适应策略 |
| 会话中断后怎么恢复？ | ✅ Checkpoint 新鲜度检测 | ✅ LangGraph checkpointer 原理 |
| 为什么选 LangGraph 而不是手写？ | — | ✅ 框架优势 vs 手写灵活性的权衡 |
| LangGraph 的 checkpointer 原理？ | — | ✅ SqliteSaver 源码级理解 |
| interrupt vs 传统 input() 的区别？ | — | ✅ 异步恢复、UI 接入、状态持久化 |

---

## 附录：实施路线图

```
Week 1: 学习 + mini-page 实验
  ├─ Day 1-2: LangGraph 核心概念学习（StateGraph, checkpointer, interrupt）
  ├─ Day 3: 实现 mini-page LangGraph 版（~180行）
  └─ Day 4-5: 对照测试，理解差异

Week 2-3: Page 完整版核心重构
  ├─ Day 1-3: graph.py + nodes.py + state.py（替代 agent_loop + runtime 核心）
  ├─ Day 4-5: SafeToolNode + 六层安全链
  ├─ Day 6-7: 上下文管理简化 + Memory 迁移
  └─ Day 8-10: CLI + Checkpoint + 保留模块移植

Week 4: 新增能力 + 测试
  ├─ Day 1-2: 流式输出 + 子 Agent 增强
  ├─ Day 3-5: 测试迁移 + 契约验证
  └─ Bonus: 性能对比 benchmark

Week 5: 文档 + 面试准备
  ├─ Day 1-2: 架构文档 + API 文档
  ├─ Day 3: 两版实现对比博客
  └─ Day 4-5: 面试问答库整理
```

---

> **核心结论**：用 LangGraph 实现 Page 不仅可行，而且是学习 Agent 框架设计的"黄金对比实验"——手写版让你理解底层原理，LangGraph 版让你掌握工业级工具。两个版本都掌握，你对 Agent 的理解就会超越 90% 的面试者。
>
> **推荐顺序**：先吃透手写版 Page 源码 → 用 2 天实现 mini-page LangGraph 版 → 再决定是否做完整版。mini-page 的实验足以让你在面试中展示"框架选型的判断力"。
