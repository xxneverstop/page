# Page 本机开发运行指南（Windows）

> 更新日期：2026-11-26。适用目录：`D:\workspace\page`。命令在 Windows PowerShell 5.1 或更新版本中运行，依据当前源码与配置整理。

## 1. 运行方式一览

Page 是 Python 命令行程序，运行时零第三方依赖。日常用 `uv` 启动；不需要 WSL、Docker 或数据库。使用远端模型时，模型在服务商侧运行，本机只负责组装上下文、执行工具和落盘运行记录。

| 部分 | 在哪里运行 | 用途 |
| --- | --- | --- |
| Page | PowerShell 窗口 A | 提问、执行工具、接收最终回答 |
| 模型 | DeepSeek / OpenAI / Anthropic 等远端 API，或本机 Ollama | 生成回答或要求 Page 执行工具 |
| Web 查看器 | PowerShell 窗口 B，需要时启动 | 在浏览器复盘上下文、模型请求、工具和恢复证据 |
| 终端日志 | PowerShell 窗口 B，需要时启动 | 在终端快速跟随新产生的运行事件 |

## 2. 首次准备

```powershell
Set-Location D:\workspace\page
python --version
uv --version
uv sync --locked --group dev
uv run --locked page --help
```

要求 Python 3.10 及以上。当前开发基线以 [`.python-version`](../../.python-version) 为准（本机为 3.13.14），uv 基线为本机已安装的 0.11.23。`uv sync` 会创建项目的 `.venv`，并按 `uv.lock` 安装开发依赖（pytest、Ruff），首次执行需要联网。

之后统一用 `uv run --locked ...` 调用项目环境，不必手动激活虚拟环境。也可以省略 uv，在仓库根目录直接用 `python -m page` 运行；需要用 pip 注册全局 `page` 命令时，再执行 `python -m pip install -e .`。

## 3. 配置模型

**本机已有 `.env` 时直接核对，不要用模板覆盖。** 仅在文件缺失时复制模板：

```powershell
if (-not (Test-Path -LiteralPath '.env')) {
    Copy-Item -LiteralPath '.env.example' -Destination '.env'
}
notepad .env
```

DeepSeek 的默认配置示例：

```dotenv
PAGE_PROVIDER=deepseek
PAGE_DEEPSEEK_API_KEY=替换成实际密钥
PAGE_DEEPSEEK_API_BASE=https://api.deepseek.com/anthropic
PAGE_DEEPSEEK_MODEL=deepseek-v4-pro
```

| 后端 | 配置入口 | 接口要求 |
| --- | --- | --- |
| `deepseek` | `PAGE_DEEPSEEK_API_KEY`、`PAGE_DEEPSEEK_MODEL`、`PAGE_DEEPSEEK_API_BASE` | Anthropic 兼容的 Messages API |
| `openai` | `PAGE_OPENAI_API_KEY`、`PAGE_OPENAI_MODEL`、`PAGE_OPENAI_API_BASE` | Responses API（`/responses`）；仅支持 Chat Completions 的网关无法直接接入 |
| `anthropic` | `PAGE_ANTHROPIC_API_KEY`、`PAGE_ANTHROPIC_MODEL`、`PAGE_ANTHROPIC_API_BASE` | Anthropic 兼容的 Messages API |
| `ollama` | `--host`、`--model`；默认地址 `http://127.0.0.1:11434` | 先启动本机 Ollama，再指定已安装的模型 |

配置优先级：命令行 `--provider`、`--model`、`--base-url` 最高；`.env` 中的变量会覆盖 PowerShell 里已设置的同名变量。`API_BASE` 填基础地址，客户端按需补 `/v1` 并拼接 `/messages` 或 `/responses`。`.env` 用 UTF-8 无 BOM 保存，`PAGE_SECRET_ENV_NAMES` 可追加需要脱敏的环境变量名。完整模板见 [`.env.example`](../../.env.example)，解析逻辑见 [`page/config.py`](../../page/config.py)。

工具协议默认是 `text`。OpenAI / Anthropic 兼容后端（含 DeepSeek）若服务端支持原生工具调用，可在启动时加 `--tool-protocol native`；Ollama 只支持 `text`。

## 4. 启动 Page 并跑通一次工具调用

交互模式：

```powershell
Set-Location D:\workspace\page
uv run --locked page --provider deepseek --approval never
```

看到 `page[...] >` 表示已启动。先输入 `/status`，核对 `provider`、`model` 和 `endpoint`，再输入：

```text
请调用 read_file 读取 README.md 的前 10 行，再用一句话概括项目。
```

出现正常回答即说明模型调用完成；要确认文件确实被读取，按第 5 节查看工具事件。`--approval never` 会拒绝 Shell、写文件等风险工具，读文件和搜索仍可使用。默认策略 `ask` 会在风险操作前逐次询问，`auto` 则自动放行（仅在明确风险可控时使用）。

交互命令：`/help` 查看帮助，`/status` 查看配置，`/sessions` 列出会话，`/session` 查看当前会话，`/memory` 查看记忆摘要，`/reset` 清空当前会话，`/exit` 或 `/quit` 退出。

只执行一条任务、不进入交互：

```powershell
uv run --locked page --provider deepseek --approval never '概述当前项目的目录结构'
```

恢复最近一次会话（工作区相同且模型配置兼容）：

```powershell
uv run --locked page --resume latest
```

也可用 `--resume 会话ID` 指定会话。恢复时沿用原来的后端、模型和工具协议；原会话使用原生工具协议时，需要继续传 `--tool-protocol native`。框架会核对 checkpoint、工作区及动作日志，再决定继续执行还是要求人工复核。

## 5. 观察一次完整执行

运行记录默认写到当前工作区根目录的 `.page/runs/<run_id>/`：

| 文件 | 内容 |
| --- | --- |
| `trace.jsonl` | `page-trace-v2` 事件流，含 Task / Run / Iteration / 模型请求 / 工具调用关联 |
| `task_state.json` | 最终状态和停止原因 |
| `report.json` | 面向复盘的脱敏运行摘要 |

### 5.1 Web 查看器

先正常启动 Page（无需额外参数），再在窗口 B 启动查看器：

```powershell
Set-Location D:\workspace\page
uv run --locked python viewer/server.py
```

浏览器打开 `http://127.0.0.1:8765/`。服务只绑定本机回环地址，默认读取本仓库的 `.page/runs/`，顶部开关控制是否跟随最新 Run。概览、执行、上下文、模型、工具、恢复、评测和原始 Trace 各视图的说明见 [查看器文档](../../viewer/README.md)。

查看其他工作区或归档目录时，传入直接包含 `run_*` 子目录的路径：

```powershell
uv run --locked python viewer/server.py --runs-dir 'D:/path/to/runs' --port 8766
```

按 `Ctrl+C` 结束服务。

### 5.2 终端日志

```powershell
uv run --locked python scripts/watch_trace.py
```

默认跟随新产生的运行；`--once` 只回看最近一次，`--detail` 展开已有字段。按 `Ctrl+C` 退出。脚本固定读取本仓库的 `.page/runs/`，所以用 `--cwd` 把 Page 指向其他工作区时，要去那个工作区的 `.page/runs/` 下找记录。

### 5.3 采集完整正文

查看器与终端日志只能展示已经落盘的字段。需要看到完整提示词、分段正文、HTTP 请求/响应体和工具结果时，用详细模式重新启动 Page，再发一条新请求：

```powershell
uv run --locked page --provider deepseek --approval never --trace-detail
```

详细日志会显著增大本地工件体积，并可能包含问题原文、源码片段和工具输出。运行时会对 API Key、Authorization Header 和已配置凭据做脱敏，但分享前仍需人工检查内容。原生工具协议可能通过服务端对话状态续接，判断模型实际收到什么时以 HTTP 请求体为准。

## 6. 本地开发

修改代码后重启 Page。按现象定位入口：

| 想调什么 | 入口 |
| --- | --- |
| 命令行参数、交互循环、启动装配 | [`page/cli.py`](../../page/cli.py) |
| 一条消息怎样循环、何时再次请求模型 | [`page/core/agent_loop.py`](../../page/core/agent_loop.py) |
| 提示词组装、历史与记忆取舍、上下文预算 | [`page/core/context/manager.py`](../../page/core/context/manager.py) |
| 请求体构造、响应提取、原生工具格式 | [`page/core/providers/clients.py`](../../page/core/providers/clients.py)、[`tool_calling.py`](../../page/core/providers/tool_calling.py) |
| 工具注册、参数校验、审批与执行 | [`page/core/tools/`](../../page/core/tools/) |
| 会话、动作日志、检查点与恢复 | [`page/core/durability/`](../../page/core/durability/)、[`page/core/recovery/`](../../page/core/recovery/) |
| 运行工件写入与查看 | [`page/core/observability/run_store.py`](../../page/core/observability/run_store.py)、[`viewer/server.py`](../../viewer/server.py) |

测试使用模拟模型或模拟 HTTP 回包，不需要真实 API Key：

```powershell
# 与 Trace 采集相关的快速单测 + 集成测试（模型 → 工具 → 模型）
uv run --locked --offline python -m pytest -q tests/unit/test_watch_trace.py tests/integration/test_run_store.py::test_detailed_trace_shows_model_and_tool_round_trip

# 查看器与 Inspection 关联测试
uv run --locked --offline python -m pytest -q tests/unit/test_trace_web.py tests/integration/test_trace_inspection.py

# 快速回归（排除标注 slow 的基准实验）
uv run --locked --offline python -m pytest -q -m 'not slow'

# 完整回归
uv run --locked --offline python -m pytest -q

# 无 API 密钥的离线恢复演示，结果写入 artifacts/interview-recovery-fake.json
uv run --locked --offline python scripts/interview_demo.py --all --model fake
```

`uv` 的 `--offline` 只限制 uv 自身联网；上述测试和演示都使用 FakeModel，不会请求真实模型。需要逐步调试时，可在 IDE 中选择 `.venv\Scripts\python.exe` 作为解释器，从集成测试下断点。

Windows 上如果 pytest 报临时文件权限或路径过长，在仓库外新建专用短目录再跑：

```powershell
$pageTestRoot = 'D:/tmp/page-check-' + [Guid]::NewGuid().ToString('N').Substring(0, 8)
$pageSystemTemp = Join-Path $pageTestRoot 's'
New-Item -ItemType Directory -Force -Path $pageSystemTemp | Out-Null
$env:TMPDIR = $env:TEMP = $env:TMP = $pageSystemTemp
uv run --locked --offline python -m pytest -q -m 'not slow' --basetemp (Join-Path $pageTestRoot 'p')
```

## 7. 常见问题

| 现象 | 先检查什么 |
| --- | --- |
| 找不到 `page` 命令 | 在仓库根目录用 `uv run --locked page --help`；或直接用 `python -m page --help` 检查源码入口。 |
| 欢迎页正常，提问失败 | `/status` 只说明本地配置已加载。查 `trace.jsonl` 中的 `model_failed.error`，或在终端日志里看模型错误事件。 |
| HTTP `401` / `403` | 检查当前 provider 对应的密钥和账号权限，确认没有把其他后端的 key 填进本后端变量。 |
| HTTP `404` 或返回非 JSON | 核对 `/status` 的 base URL、接口类型和模型名；`openai` 后端必须支持 `/responses`。 |
| 启动即报原生工具协议不支持 | Ollama 只支持 `--tool-protocol text`；其他后端确认服务端支持原生工具调用。 |
| 查看器看不到完整提示词或响应体 | 确认 Page 启动时带了 `--trace-detail`，且查看器打开的是这次运行；旧日志不会补出未采集的正文。 |
| 查看器看不到新运行 | 确认查看器读取的是同一个工作区的 `.page/runs/`；用 `--cwd` 时需另传 `--runs-dir`。确认页面上方“跟随最新”开关处于开启状态。 |
| 恢复会话失败 | 确认工作区一致、模型配置兼容；原生工具协议会话需再次传 `--tool-protocol native`。 |
| pytest 临时文件权限或长路径报错 | 按第 6 节改用仓库外的短临时目录，或加长路径支持。 |

## 8. 每天怎么启动

已有 `.venv` 和 `.env` 时，日常只需：

```powershell
Set-Location D:\workspace\page
uv run --locked page
```

排查某条任务时，在启动命令上加 `--trace-detail`，再按第 5 节打开 Web 查看器或终端日志。更多参数与能力边界以 [根 README](../../README.md) 为准。

> 本次重写核对了当前 CLI 帮助、查看器与日志脚本参数，并运行了第 6 节的两组 Trace / 查看器测试（9 项与 16 项通过、1 项跳过）。未请求真实模型，未读取或修改 `.env` 中的凭据。
