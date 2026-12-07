# Page

Page 是一个用 Python 标准库实现的本地 Coding Agent Harness。它将模型回复、工具执行、上下文预算、会话恢复和运行记录串成一条可测试的执行链路。

## 本地运行

Page 支持 Python 3.10+。开发环境按 [.python-version](.python-version) 和 [uv.lock](uv.lock) 同步。

```powershell
uv sync --locked --group dev
Copy-Item .env.example .env
uv run --locked page --help
```

编辑 `.env` 中对应后端的配置。CLI 的 `--provider` 优先于 `PAGE_PROVIDER`，默认选择 DeepSeek。切换到其他工作区时，可以通过环境变量提供配置，或使用该工作区所在项目的 `.env`。

| 后端 | 接口和配置 |
| --- | --- |
| `deepseek` | Anthropic-compatible Messages API。配置 `PAGE_DEEPSEEK_API_KEY`、`PAGE_DEEPSEEK_MODEL` 和 `PAGE_DEEPSEEK_API_BASE`。 |
| `openai` | OpenAI-compatible Responses API。配置支持 `/responses` 的 `PAGE_OPENAI_API_BASE`。 |
| `anthropic` | Anthropic-compatible Messages API。使用 `PAGE_ANTHROPIC_*` 配置。 |
| `ollama` | 本地 Ollama。使用 `--host` 和 `--model`，自动使用文本工具协议。 |

其他后端默认使用原生工具调用。需要文本协议时加 `--tool-protocol text`。完整配置见 [.env.example](.env.example)。

```powershell
uv run --locked page --approval never "概述当前项目的目录结构"
uv run --locked page
```

使用 `--cwd` 指定工作区。Python 入口可以从 `page` 导入，例如 `from page import Page`。CLI 也可通过 `python -m page` 启动。

## 核心流程

```text
Page.ask → AgentLoop.run → ContextManager → Provider → 解析回复
                 ↑                                     ↓
                 └── 回填工具结果 ← ToolExecutor ← 逐调用检查预算
```

- `runtime.py` 装配会话、模型、工具和持久化组件。`agent_loop.py` 管理轮次、工具预算和退出。 [Runtime](page/core/runtime.py) · [Agent Loop](page/core/agent_loop.py)
- `context/` 组装前缀、历史、会话记忆和相关长期笔记。上下文按字符分段裁剪，文件版本变化会使已保存的摘要失效。 [Context](page/core/context/)
- `providers/` 处理模型请求、原生工具调用及续接，文本协议标签由 `text_protocol.py` 解析。 [Providers](page/core/providers/)
- `tools/` 提供 `list_files`、`read_file`、`search`、`run_shell`、`write_file`、`patch_file` 和 `delegate`。Shell 与写入经过风险审批，委派使用只读子 Agent。 [Tools](page/core/tools/)
- `durability/` 和 `recovery/` 保存 Session、动作日志及 Checkpoint，依据已保存的状态判断是否可继续。 [Durability](page/core/durability/) · [Recovery](page/core/recovery/)
- `observability/` 落盘运行文件，Viewer 在本机读取并展示。 [RunStore](page/core/observability/run_store.py) · [Viewer](viewer/README.md)

原生工具调用按模型给出的顺序处理。`--max-steps` 限制单次请求进入工具执行器的调用数。超额和截断回复中的调用会获得拒绝结果，调用 ID 继续与结果配对。工具审批、路径校验和环境变量过滤用于约束工具。系统级隔离由运行环境提供。

## 会话恢复与验证

在相同工作区及相同模型、协议和预算配置下恢复：

```powershell
uv run --locked page --resume latest
```

`--resume <session_id>` 可恢复指定会话。运行身份不匹配时，Page 在请求模型前停止并保留原检查点。动作日志核对文件前后状态，结果可能为跳过、重试或人工复核。无法证明副作用是否已完成时，按报告中的恢复决策处理。

```powershell
uv run --locked --offline python scripts/interview_demo.py --model fake
uv run --locked --offline python -m pytest -q -m 'not slow'
uv run --locked --offline python -m pytest -q
```

在 Windows 遇到临时目录权限或路径长度错误时，可以为系统临时文件和 pytest 分别指定短路径。pytest 会清理 `--basetemp` 指向的测试目录。

```powershell
New-Item -ItemType Directory -Force -Path 'D:/tmp/page-check/s'
$env:TMPDIR = $env:TEMP = $env:TMP = 'D:/tmp/page-check/s'
uv run --locked --offline python -m pytest -q --basetemp 'D:/tmp/page-check/p'
```

## 运行工件与查看器

会话在 `.page/sessions/`，单次请求的状态、事件流和报告在 `.page/runs/<run_id>/`。

| 文件 | 内容 |
| --- | --- |
| `task_state.json` | 当前运行状态、计数、停止原因 |
| `trace.jsonl` | 关联轮次、模型请求及工具调用的 `page-trace-v2` 事件 |
| `report.json` | 运行结束后的摘要和计量数据 |

```powershell
uv run --locked python viewer/server.py
uv run --locked python scripts/watch_trace.py --once
```

Viewer 默认监听 `http://127.0.0.1:8765`。默认观察项目的 `.page/runs/`。用 `--runs-dir` 查看其他工作区。需要 Prompt、HTTP 请求体、响应体和工具结果明细时，在执行任务前给 Page 加 `--trace-detail`。这些明细可能包含代码和任务内容，按现有规则过滤密钥。 [查看器手册](viewer/README.md) · [Trace 格式](TRACE_FORMAT.md)

## 评测

固定任务定义在 `benchmarks/coding_tasks.json`。评测器复制 fixture 为独立工作区，运行后由 Verifier 检查任务条件。每次运行重新生成工件，默认输出到 `artifacts/`。

| 用途 | 命令 |
| --- | --- |
| 使用 FakeModel 验证固定任务 | `uv run --locked --offline python scripts/run_benchmark.py` |
| 选择单题 | `uv run --locked --offline python scripts/run_benchmark.py --task checkout_discount_testfix` |
| 比较该题的工具步数预算 | `uv run --locked --offline python scripts/run_step_budget_experiment.py --task-ids checkout_discount_testfix --output-json artifacts/step-budget.json` |
| 用已配置的 DeepSeek 验证单题 | `uv run --locked python scripts/run_provider_experiments.py --task-ids checkout_discount_testfix --max-total-runs 1 --output-json artifacts/deepseek.json` |

FakeModel 回归用于核对执行、恢复和验证契约。真实模型运行单独记录模型、调用和用量。 [固定任务](benchmarks/coding_tasks.json) · [评测入口](page/evaluation/evaluator.py)

## 项目导航

- [源码导览](docs/architecture.md)
- [开发路线图](docs/roadmap/roadmap-v2.md)
- [文档和历史资料索引](docs/README.md)。历史资料中的路径与命令对应记录时的 Git 版本。清理前的工件可在提交 `a0eab78` 查看。
