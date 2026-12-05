# Page → Page 项目改名方案

> 日期：2026-06-27
> 目标：将项目从 page 全面改名为 Page
> 命名规范：
> - 包名/CLI 命令/PyPI 名：`page`（小写）
> - 类名：`Page`（首字母大写）
> - 环境变量前缀：`PAGE_`
> - 运行时数据目录：`.page/`
> - 教学版：`mini-page` / `mini_page`
> - 含义：Page = 侍从，"为你跑腿的代码小助手"

---

## 目录

1. [改动清单总览](#一改动清单总览)
2. [第 1 步：包目录与配置](#二第-1-步包目录与配置)
3. [第 2 步：核心源码](#三第-2-步核心源码)
4. [第 3 步：测试文件](#四第-3-步测试文件)
5. [第 4 步：脚本与评测](#五第-4-步脚本与评测)
6. [第 5 步：mini-page 教学版](#六第-5-步mini-page-教学版)
7. [第 6 步：文档与配置](#七第-6-步文档与配置)
8. [第 7 步：清理与验证](#八第-7-步清理与验证)
9. [执行顺序与风险](#九执行顺序与风险)

---

## 一、改动清单总览

```
改名涉及的文件类型分布：

  核心源码    page/*.py              12 个文件
  测试        tests/*.py             17 个文件
  脚本        scripts/*.py            3 个文件
  配置        pyproject.toml 等       3 个文件
  教学版      examples/mini-page/     8 个文件 + 目录
  文档        *.md, docs/             8 个文件
  其他        .gitignore, .env 等     4 个文件
  ─────────────────────────────────────────
  总计                                ~55 个文件
```

### 改名映射表

| 原内容 | 改为 | 说明 |
|---|---|---|
| `page` (包名/目录名) | `page` | Python 包、CLI 命令名 |
| `Page` (类名) | `Page` | 核心类 `runtime.py` |
| `PAGE_` (环境变量前缀) | `PAGE_` | 所有 `PAGE_*` 环境变量 |
| `.page/` (运行时目录) | `.page/` | sessions/runs/memory 的父目录 |
| `mini-page` / `mini_page` | `mini-page` / `mini_page` | 教学版项目名和包名 |
| `"page"` (用户可见字符串) | `"page"` | prompt_prefix、WELCOME_NAME、REPL 提示符 |

---

## 二、第 1 步：包目录与配置

### 2.1 目录重命名

```bash
# 核心包
mv page/ page/

# 教学版
mv examples/mini-page/ examples/mini-page/
mv examples/mini-page/mini_page/ examples/mini-page/mini_page/
```

### 2.2 `pyproject.toml`

```toml
# 改前
[project]
name = "page"
[project.scripts]
page = "page.cli:main"
[tool.setuptools.packages.find]
include = ["page*"]

# 改后
[project]
name = "page"
[project.scripts]
page = "page.cli:main"
[tool.setuptools.packages.find]
include = ["page*"]
```

### 2.3 `examples/mini-page/pyproject.toml`

```toml
# 改前
[project]
name = "mini-page"
[tool.setuptools.packages.find]
include = ["mini_page*"]

# 改后
[project]
name = "mini-page"
[tool.setuptools.packages.find]
include = ["mini_page*"]
```

### 2.4 `.env.example`

```
# 改前
PAGE_PROVIDER=deepseek
PAGE_OPENAI_API_KEY=sk-...
PAGE_ANTHROPIC_API_KEY=...

# 改后
PAGE_PROVIDER=deepseek
PAGE_OPENAI_API_KEY=sk-...
PAGE_ANTHROPIC_API_KEY=...
```

---

## 三、第 2 步：核心源码

### 3.1 文件级改动概览

```
page/                        # 原 page/
├── __init__.py              # from .cli import ...    (内部 import 自动 OK)
├── __main__.py              # (入口，无需改动)
├── cli.py                   # 🔴 大量改动：类名、env var、提示符、docstring
├── config.py                # 🟢 无 page 引用，无需改动
├── runtime.py               # 🟡 Page 类名 → Page，.page/ → .page/
├── agent_loop.py            # 🟢 无直接引用，内部 import 自动 OK
├── context_manager.py       # 🟢 无直接引用
├── tools.py                 # 🟢 无直接引用
├── tool_executor.py         # 🟢 无直接引用
├── tool_context.py          # 🟢 无直接引用
├── prompt_prefix.py         # 🟡 "You are page..." → "You are page..."
├── workspace.py             # 🟡 IGNORED_PATH_NAMES 含 ".page"
├── checkpoint.py            # 🟢 无直接引用
├── task_state.py            # 🟢 无直接引用
├── run_store.py             # 🟢 无直接引用
├── session_store.py         # 🟢 无直接引用
├── security.py              # 🟢 无直接引用
├── features/
│   └── memory.py            # 🟡 .page/memory → .page/memory
├── providers/
│   └── clients.py           # 🟢 无直接引用
└── evaluation/
    ├── evaluator.py         # 🟡 .page/sessions, .page/runs
    └── metrics.py           # 🟡 .page/sessions (多处)
```

### 3.2 `page/cli.py` — 改动最密集的文件

```python
# ═══════════ 模块 docstring ═══════════
# 改前
# 这个模块负责把"用户怎么启动 page"翻译成 runtime 能理解的对象

# 改后
# 这个模块负责把"用户怎么启动 page"翻译成 runtime 能理解的对象

# ═══════════ import ═══════════
# 改前
from .runtime import Page, SessionStore

# 改后
from .runtime import Page, SessionStore

# ═══════════ 环境变量名 (共 ~15 处) ═══════════
# 改前
"PAGE_OPENAI_API_KEY"        →  "PAGE_OPENAI_API_KEY"
"PAGE_ANTHROPIC_API_KEY"     →  "PAGE_ANTHROPIC_API_KEY"
"PAGE_DEEPSEEK_API_KEY"      →  "PAGE_DEEPSEEK_API_KEY"
"PAGE_RIGHT_CODES_API_KEY"   →  "PAGE_RIGHT_CODES_API_KEY"
"PAGE_OPENAI_MODEL"          →  "PAGE_OPENAI_MODEL"
"PAGE_ANTHROPIC_MODEL"       →  "PAGE_ANTHROPIC_MODEL"
"PAGE_DEEPSEEK_MODEL"        →  "PAGE_DEEPSEEK_MODEL"
"PAGE_OPENAI_API_BASE"       →  "PAGE_OPENAI_API_BASE"
"PAGE_ANTHROPIC_API_BASE"    →  "PAGE_ANTHROPIC_API_BASE"
"PAGE_DEEPSEEK_API_BASE"     →  "PAGE_DEEPSEEK_API_BASE"
"PAGE_PROVIDER"              →  "PAGE_PROVIDER"
"PAGE_SECRET_ENV_NAMES"      →  "PAGE_SECRET_ENV_NAMES"

# ═══════════ 用户可见字符串 ═══════════
# 改前
WELCOME_NAME = "page"

# 改后
WELCOME_NAME = "page"

# ═══════════ REPL 提示符 ═══════════
# 改前
input("\npage> ").strip()

# 改后
input("\npage> ").strip()

# ═══════════ 类引用 ═══════════
# 改前 (共 ~6 处)
Page(...)
Page.from_session(...)
build_arg_parser() 的 help 文本中 "PAGE_PROVIDER"

# 改后
Page(...)
Page.from_session(...)
help 文本中 "PAGE_PROVIDER"

# ═══════════ 运行时目录 ═══════════
# 改前
store = SessionStore(workspace.repo_root + "/.page/sessions")

# 改后
store = SessionStore(workspace.repo_root + "/.page/sessions")
```

### 3.3 `page/runtime.py`

```python
# ═══════════ 类名 ═══════════
# 改前
class Page:
    """..."""

# 改后
class Page:
    """..."""

# ═══════════ 运行时目录 ═══════════
# 改前
self.run_store = run_store or RunStore(Path(workspace.repo_root) / ".page" / "runs")

# 改后
self.run_store = run_store or RunStore(Path(workspace.repo_root) / ".page" / "runs")

# ═══════════ 类名引用（文件内部，约 20+ 处）═══════════
# Page → Page （IDE 重构一键完成）
```

### 3.4 `page/prompt_prefix.py`

```python
# 改前 (第 58 行)
You are page, a small local coding agent working inside a local repository.

# 改后
You are page, a small local coding agent working inside a local repository.
```

### 3.5 `page/workspace.py`

```python
# 改前 (第 19 行)
IGNORED_PATH_NAMES = {".git", ".page", "__pycache__", ".pytest_cache", ...}

# 改后
IGNORED_PATH_NAMES = {".git", ".page", "__pycache__", ".pytest_cache", ...}
```

### 3.6 `page/features/memory.py`

```python
# 改前 (第 421 行)
durable_root = Path(workspace_root) / ".page" / "memory"

# 改后
durable_root = Path(workspace_root) / ".page" / "memory"

# 改前 (第 537 行)
durable_store = DurableMemoryStore(Path(workspace_root) / ".page" / "memory")

# 改后
durable_store = DurableMemoryStore(Path(workspace_root) / ".page" / "memory")

# 改前 (第 603 行)
self.durable_store = DurableMemoryStore(Path(workspace_root) / ".page" / "memory")

# 改后
self.durable_store = DurableMemoryStore(Path(workspace_root) / ".page" / "memory")
```

### 3.7 `page/evaluation/evaluator.py`

```python
# 改前 (第 456-457 行)
session_store = SessionStore(fixture_copy_root / ".page" / "sessions")
run_store = RunStore(fixture_copy_root / ".page" / "runs")

# 改后
session_store = SessionStore(fixture_copy_root / ".page" / "sessions")
run_store = RunStore(fixture_copy_root / ".page" / "runs")
```

### 3.8 `page/evaluation/metrics.py`

```python
# ".page/sessions" 出现 6 次，全部替换为 ".page/sessions"
```

### 3.9 `page/__init__.py`

```python
# 改前
from .cli import build_agent, build_arg_parser, build_welcome, main
from .providers.clients import AnthropicCompatibleModelClient, FakeModelClient, OllamaModelClient, OpenAICompatibleModelClient
from .runtime import Page, SessionStore
from .workspace import WorkspaceContext

__all__ = [
    ...
    "Page",
    ...
]

# 改后
from .cli import build_agent, build_arg_parser, build_welcome, main
from .providers.clients import AnthropicCompatibleModelClient, FakeModelClient, OllamaModelClient, OpenAICompatibleModelClient
from .runtime import Page, SessionStore
from .workspace import WorkspaceContext

__all__ = [
    ...
    "Page",
    ...
]
```

---

## 四、第 3 步：测试文件

### 4.1 全部 17 个测试文件的改动

所有测试文件都需要改两样：
1. import 路径：`from page import Page` → `from page import Page`
2. 运行时目录：`".page/sessions"` → `".page/sessions"`

```python
# ═══════════ 每个测试文件的 import 改法 ═══════════
# 改前
from page import Page, FakeModelClient, ...
from page.runtime import Page
...

# 改后
from page import Page, FakeModelClient, ...
from page.runtime import Page
...

# ═══════════ ".page" 路径替换 ═══════════
# 涉及文件及出现次数：
# test_page.py              ~15 处
# test_agent_loop.py          1 处
# test_context_manager.py     2 处
# test_tools.py               0 处 (无 .page 引用)
# test_tool_executor.py       1 处
# test_safety_invariants.py   1 处
# test_memory.py              2 处
# test_checkpoint.py          1 处
# test_security.py            0 处
# test_task_state.py          0 处
# test_run_store.py           4 处
# test_session_store.py       2 处
# test_allowed_tools.py       1 处
# test_prompt_prefix.py       0 处
# test_public_api_contract.py 0 处
# test_evaluator.py           0 处
# test_metrics.py             0 处

# 总计: ~30 处 ".page" → ".page"
# 总计: ~50 处 Page → Page
```

### 4.2 test_page.py 特殊处理

`test_page.py` 是最大的测试文件（65KB），改动最多：

```python
# 类名引用
Page(...)         →  Page(...)
Page.from_session →  Page.from_session

# 路径引用
".page/sessions"  →  ".page/sessions"
".page/runs"      →  ".page/runs"
".page/memory"    →  ".page/memory"
".page/"          →  ".page/"

# 字符串断言
assert ".page" not in result    →  assert ".page" not in result
"Preserve local agent state under .page/." → "... under .page/."
```

---

## 五、第 4 步：脚本与评测

### 5.1 `scripts/run_provider_experiments.py`

```python
# 改前
from page import ...

# 改后
from page import ...
```

### 5.2 `scripts/run_large_scale_experiments.py`

```python
# 改前
parser.add_argument("--runs-root", required=True, help="Path to .page/runs root.")

# 改后
parser.add_argument("--runs-root", required=True, help="Path to .page/runs root.")
```

### 5.3 `scripts/collect_resume_metrics.py`

```python
# 改前
parser.add_argument("--runs-root", required=True, help="Path to .page/runs root.")

# 改后
parser.add_argument("--runs-root", required=True, help="Path to .page/runs root.")
```

### 5.4 `benchmarks/coding_tasks.json`

检查是否存在 `page` 引用，如有则替换。

---

## 六、第 5 步：mini-page 教学版

### 6.1 目录和包名

```bash
# 目录
examples/mini-page/         →  examples/mini-page/
examples/mini-page/mini_page/ →  examples/mini-page/mini_page/

# 所有 import
from mini_page import ...   →  from mini_page import ...
from mini_page.xxx import ... →  from mini_page.xxx import ...
```

### 6.2 涉及文件

```
examples/mini-page/
├── pyproject.toml           # name: "mini-page", include: ["mini_page*"]
├── mini_page/
│   ├── __init__.py          # from .runtime import Page → Page
│   ├── __main__.py
│   ├── cli.py               # 类名 + 字符串
│   ├── runtime.py           # class Page → class Page
│   ├── agent_loop.py
│   ├── context_manager.py
│   ├── providers.py
│   ├── tools.py
│   ├── tool_executor.py
│   ├── workspace.py
│   └── state.py
└── tests/
    ├── test_agent_loop.py   # from mini_page import ...
    ├── test_contract.py
    └── test_tools.py
```

### 6.3 用户可见文本

```python
# mini_page/prompt_prefix.py (如果有)
"You are mini-page..."  →  "You are mini-page..."

# mini_page/cli.py
WELCOME_NAME = "mini-page"  →  WELCOME_NAME = "mini-page"
```

---

## 七、第 6 步：文档与配置

### 7.1 `README.md`

```
全面替换：
  page          →  page
  Page          →  Page
  pip install page →  pip install page
  python -m page   →  python -m page
  page "message"   →  page "message"
  .page/           →  .page/
```

### 7.2 `page-overview.md` + `docs/mydocs/page-overview.md`

```
全文替换（约 200 处）：
  Page          →  Page
  page 项目     →  page 项目
  文件名 page/xxx.py → page/xxx.py
```

### 7.3 `docs/architecture/agent-harness-v1-overview.md`

```
Page → Page
page → page
```

### 7.4 `docs/mydocs/page-langgraph-implementation.md`

```
Page → Page
page → page
mini-page → mini-page
```

### 7.5 `docs/mydocs/page-interview-study-guide.md`

```
Page → Page
page → page
```

### 7.6 `docs/review-pack/README.md`

```
Page → Page
```

### 7.7 `benchmarks/results/` 下的历史文件

```
# 历史结果文件，建议保留不改（只读，不影响运行）
# 如需干净重来，删除整个 benchmarks/results/ 目录
```

### 7.8 `.gitignore`

```
# 检查是否有 .page/ 的忽略规则，如有则改为 .page/
# 目前 .gitignore 中可能已有 .page/，需要更新
```

### 7.9 `.claude/settings.local.json`

```json
// 改前
{
  "permissions": {
    "allow": [
      "Bash(find \"D:\\\\\\\\workspace\\\\\\\\page\\\\\\\\page\" ...)"
    ]
  }
}

// 改后
{
  "permissions": {
    "allow": [
      "Bash(find \"D:\\\\\\\\workspace\\\\\\\\page\\\\\\\\page\" ...)"
    ]
  }
}
```

### 7.10 `uv.lock`

```bash
# 删除旧的 lock 文件，重新生成
rm uv.lock
uv lock
```

---

## 八、第 7 步：清理与验证

### 8.1 清理 `.page/` 残留目录

```bash
# 如果仓库中已有旧的 .page/ 运行时数据
rm -rf .page/

# 检查 .gitignore 是否已更新
cat .gitignore | grep page
```

### 8.2 清理 `__pycache__`

```bash
# 旧包名对应的缓存
find . -type d -name "__pycache__" -exec rm -rf {} +
find . -type f -name "*.pyc" -delete
```

### 8.3 验证清单

```bash
# 1. 确认没有遗漏的 "page" 引用（排除 .git/ 和 benchmarks/results/）
rg -i "page" --glob '!.git' --glob '!benchmarks/results' --glob '!*.md' --glob '!docs'

# 2. 确认没有遗漏的 "PAGE_" 环境变量
rg "PAGE_"

# 3. 确认没有遗漏的 ".page" 目录引用
rg "\.page"

# 4. 运行全部测试
pytest tests/ -v

# 5. 确认包可以安装
pip install -e .
page --help  # 应该显示帮助

# 6. 确认 mini-page 也可以安装
cd examples/mini-page
pip install -e .
python -m mini_page --help
```

---

## 九、执行顺序与风险

### 9.1 推荐执行顺序

```
Phase 1: 目录 + 配置 (风险低，可 git revert)
  ├─ 1. 新建分支 git checkout -b rename-page-to-page
  ├─ 2. mv page/ page/
  ├─ 3. mv examples/mini-page/ examples/mini-page/
  ├─ 4. mv examples/mini-page/mini_page/ examples/mini-page/mini_page/
  ├─ 5. 修改 pyproject.toml (2 个)
  └─ 6. 修改 .env.example

Phase 2: 核心源码 (逐个文件改，每改完一个就测对应的测试)
  ├─ 7. page/__init__.py (导出 Page → Page)
  ├─ 8. page/runtime.py (class Page → class Page, .page → .page)
  ├─ 9. page/cli.py (env var + 字符串 + import)
  ├─ 10. page/prompt_prefix.py ("You are page" → "You are page")
  ├─ 11. page/workspace.py (IGNORED_PATH_NAMES)
  ├─ 12. page/features/memory.py (.page/memory → .page/memory)
  ├─ 13. page/evaluation/evaluator.py + metrics.py

Phase 3: 测试文件 (批量替换)
  ├─ 14. 全局替换 from page → from page
  ├─ 15. 全局替换 Page( → Page(
  ├─ 16. 全局替换 ".page → ".page
  └─ 17. 运行 pytest tests/ -v 确认全部通过

Phase 4: mini-page
  ├─ 18. 全局替换 mini_page → mini_page
  ├─ 19. 全局替换 mini-page → mini-page
  └─ 20. 运行 cd examples/mini-page && pytest tests/ -v

Phase 5: 文档 + 配置
  ├─ 21. README.md 全文替换
  ├─ 22. docs/ 下所有 .md 全文替换
  ├─ 23. .gitignore + .claude/settings.local.json
  └─ 24. 删除 uv.lock + 重新 uv lock

Phase 6: 验证 + 清理
  ├─ 25. rg -i "page" 确认遗漏
  ├─ 26. pytest tests/ -v 全量通过
  ├─ 27. pip install -e . && page --help
  └─ 28. git commit
```

### 9.2 风险点

| 风险 | 等级 | 对策 |
|---|---|---|
| 环境变量名改了但用户 `.env` 没更新 | 中 | 在 README 和 CHANGELOG 中醒目提示 |
| `".page"` 字符串散布太广，容易遗漏 | 高 | 用 `rg "\.page"` 全局搜索确认，且先统一为常量 |
| `Page` 类名改了但外部引用的测试脚本未更新 | 中 | 全量跑 `pytest` 验证 |
| mini-page 的 import 路径嵌套改错 | 中 | 单独跑 mini-page 的测试 |
| 文档中 page 引用太多，全文替换可能引入错误 | 低 | 逐文件检查（如 "page" 是其他词的一部分时） |
| benchmarks/results/ 下的历史数据引用旧名 | 低 | 历史结果不改，或直接删除 |

### 9.3 建议：先统一硬编码为常量

在改名之前，建议先把散布的 `".page"` 字符串统一提取到一个常量中，这样以后改名只需改一处：

```python
# 在 page/__init__.py 或新建 page/constants.py 中
RUN_DATA_DIR = ".page"  # 唯一的运行时目录名

# 其他文件统一引用
from .constants import RUN_DATA_DIR
store = SessionStore(workspace.repo_root / RUN_DATA_DIR / "sessions")
```

这不在本次改名范围内，但建议在 Phase 2 之后、Phase 3 之前做这个重构，能让之后的维护成本大幅降低。

---

> **预计总耗时**：4-6 小时（含测试验证）
> **核心原则**：先跑通测试，再改文档；每改一个 Phase 就跑一次全量测试，确保不引入回归
