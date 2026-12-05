# Page 使用手册

> 保存于 2026-07-03 10:45

Page 是一个本地 Coding Agent 执行框架。它可以理解成"跑在终端里的 AI 程序员"——你给它一句话的指令，它在你的仓库里读文件、搜代码、改代码、跑命令，每一步都落在可审计的运行工件里。本文档覆盖从安装、配置到日常使用的完整流程。

---

## 安装

Page 零外部依赖，只用到 Python 标准库。唯一的硬性要求是 Python 3.10 及以上。

```bash
# 从项目根目录安装（开发模式）
cd /path/to/page
pip install -e .
```

安装成功后，`page` 命令会注册到系统 PATH：

```bash
page --help
```

如果提示找不到命令，检查 pip 安装的输出，或者改用 `python -m page` 方式运行。

---

## 快速起步

最简单的用法是直接在命令行里给 Page 一句话指令，它完成任务后返回结果并退出。这叫 one-shot 模式：

```bash
page "修复测试文件中的断言错误"
```

Page 会先扫描当前仓库的 Git 状态（分支、最近提交、项目文档），然后决定用什么工具、怎么修，最后把结果打印出来。

如果你不带任何参数启动，就进入交互式 REPL 模式：

```bash
page
```

进入后看到一个欢迎面板，显示工作区路径、模型名、分支名和当前会话 ID。然后出现 `page>` 提示符，你可以像聊天一样连续输入指令，每次都带着上一轮的上下文。

---

## 配置 Provider 和模型

Page 支持四种模型后端。通过 `--provider` 参数或 `.env` 文件中的环境变量来切换。`cli.py:68-79` 定义了 Provider 选择的三级优先级：**显式 CLI 参数 > `.env` 里的 `PAGE_PROVIDER` > 代码默认值（deepseek）**。

### DeepSeek（默认）

DeepSeek 使用其兼容 Anthropic 协议的端点，配置最简单：

```bash
# .env
PAGE_PROVIDER=deepseek
PAGE_DEEPSEEK_API_KEY=sk-your-deepseek-key
PAGE_DEEPSEEK_MODEL=deepseek-v4-pro
```

直接运行 `page` 就会用 DeepSeek。

### OpenAI 兼容

```bash
# .env
PAGE_OPENAI_API_KEY=sk-your-openai-key
PAGE_OPENAI_MODEL=gpt-5.4
PAGE_OPENAI_API_BASE=https://api.openai.com/v1
```

通过 `--provider openai` 激活：

```bash
page --provider openai "重构这个模块"
```

OpenAI Client 支持 Prompt Cache（`providers/clients.py:220`），对频繁调用场景有帮助。如果你的 API 网关支持 `/responses` 端点，可以配上 `PAGE_OPENAI_API_BASE` 指向自定义地址。

### Anthropic 兼容

```bash
# .env
PAGE_ANTHROPIC_API_KEY=sk-ant-your-key
PAGE_ANTHROPIC_MODEL=claude-sonnet-4-6
PAGE_ANTHROPIC_API_BASE=https://api.anthropic.com
```

通过 `--provider anthropic` 激活。DeepSeek 和 Anthropic 共用同一个 `AnthropicCompatibleModelClient` 类（`cli.py:153-163`），底层调的是 Anthropic `/messages` API。

### Ollama（本地模型）

如果你本地跑了 Ollama，Page 可以直接对接：

```bash
page --provider ollama --model qwen3.5:4b --host http://127.0.0.1:11434
```

Ollama 默认模型是 `qwen3.5:4b`，默认主机 `http://127.0.0.1:11434`，可以通过 `--model` 和 `--host` 覆盖。

### right.codes 共享密钥

如果你用 right.codes 作为统一 API 网关，只需配一个共享密钥，OpenAI 和 Anthropic 两种情况都会回退使用它（`cli.py:128-131`）：

```bash
PAGE_RIGHT_CODES_API_KEY=sk-shared-key
```

### 密钥安全

Page 会自动检测和脱敏环境变量中的敏感值。默认受保护的变量名包括所有 `PAGE_*_API_KEY`、`OPENAI_API_KEY`、`ANTHROPIC_API_KEY` 等。如果你有额外的敏感环境变量，通过两种方式告知 Page：

```bash
# 方式 1：命令行
page --secret-env-name MY_CUSTOM_KEY --secret-env-name ANOTHER_SECRET "..."

# 方式 2：.env
PAGE_SECRET_ENV_NAMES=MY_CUSTOM_KEY,ANOTHER_SECRET
```

这些变量在 trace 和 report 输出中会被替换为 `<redacted>`（`cli.py:108-118`）。

---

## One-shot 模式详解

一次执行、一次返回。适合脚本化、CI/CD 集成和简单任务。

```bash
page "找到所有 TODO 注释并列出优先级"
```

工作流程：Page 先采集当前工作区的 Git 快照，然后进入 ReAct 循环——拼 prompt、调模型、解析输出、执行工具（读文件、搜索等），最多执行 `--max-steps` 步（默认 6 步），直到模型返回 `<final>结论</final>` 或者步数耗尽。每步模型输出上限由 `--max-new-tokens` 控制，默认 512 token。

### 常用参数

| 参数 | 默认值 | 说明 |
|---|---|---|
| `--cwd` | `.` | 工作区目录 |
| `--max-steps` | `6` | 最多调用几轮工具后强制结束 |
| `--max-new-tokens` | `512` | 每步模型最大输出 token |
| `--approval` | `ask` | 危险工具的审批策略：`ask` 交互确认、`auto` 自动放行、`never` 自动拒绝 |
| `--temperature` | `0.2` | 采样温度（Ollama 和兼容接口） |
| `--top-p` | `0.9` | Top-p 采样值（仅 Ollama） |
| `--ollama-timeout` | `300` | Ollama 请求超时（秒） |
| `--openai-timeout` | `300` | OpenAI 兼容请求超时（秒） |

审批策略是运行时安全的关键一环。默认 `ask` 意味着每当模型要执行写文件、跑 shell 这类危险操作时，Page 会打印操作详情并等你输入 `y` 确认。自动化场景下改成 `auto`，只读场景下用 `never`（`cli.py:292`）。

---

## 交互模式（REPL）

不带 prompt 直接启动，进入交互对话：

```bash
page
```

欢迎面板打印当前状态：工作区路径、模型名、Git 分支、审批策略、会话 ID。然后 `page>` 提示符出现，可以连续输入指令。

### REPL 内置命令

在 `page>` 提示符下，以下斜杠命令可用（`cli.py:338-352`）：

| 命令 | 功能 |
|---|---|
| `/help` | 打印命令列表 |
| `/memory` | 显示 Agent 的工作记忆（当前任务摘要、最近接触的文件、文件摘要、情节笔记） |
| `/session` | 显示会话文件路径（session.json 位置） |
| `/reset` | 清空当前会话历史和记忆，相当于全新开始 |
| `/exit` 或 `/quit` | 退出 |

会话历史和记忆是跨轮延续的。上一轮读过的文件、执行过的命令结果，下一轮模型都记得。`/reset` 可以清掉——这在"上一轮思路走偏了，想重来"的时候很有用。

工作记忆存在 `.page/sessions/` 目录下，每一次 `ask()` 的运行工件（task_state.json、trace.jsonl、report.json）存在 `.page/runs/` 目录下。

---

## Session 恢复

长时间任务被中断了，或者想回到之前某个会话继续工作，用 session 恢复机制。

```bash
# 恢复最近的会话
page --resume latest

# 恢复指定会话（会话 ID 在欢迎面板里能看到）
page --resume 20260703-104212-32ac80
```

恢复时 Page 会评估 Checkpoint 新鲜度（`checkpoint.py:35-90`）：检查关键文件是否被外部修改过、运行时身份（模型、工具签名、工作区指纹）是否一致。新鲜度状态有三种：

- **full-valid**：一切正常，无缝继续
- **partial-stale**：部分文件被外部改过，但大方向还能复用
- **workspace-mismatch**：环境配置变了，从零开始更安全

---

## 工具白名单

Page 暴露给模型的工具是固定白名单，共 7 个（`tools.py:14-51`）：

| 工具 | 参数 | 风险 | 说明 |
|---|---|---|---|
| `list_files` | `path` (默认 `.`) | 安全 | 列出目录内容 |
| `read_file` | `path`, `start` (默认 1), `end` (默认 200) | 安全 | 按行范围读取 UTF-8 文件 |
| `search` | `pattern`, `path` (默认 `.`) | 安全 | 用 ripgrep 或内置 fallback 搜索代码 |
| `run_shell` | `command`, `timeout` (默认 20) | **危险** | 在工作区根目录执行 shell 命令 |
| `write_file` | `path`, `content` | **危险** | 写入文本文件 |
| `patch_file` | `path`, `old_text`, `new_text` | **危险** | 替换文件中的一个精确文本块 |
| `delegate` | `task`, `max_steps` (默认 3) | 安全 | 派发一个只读子 Agent 做调查 |

危险工具需要审批。模型每次调用这类工具前，审批策略决定是否放行。`patch_file` 有一个关键的安全约束：`old_text` 必须在目标文件里恰好出现一次——多了少了都拒绝，防止"不精确修改"（`tools.py` 的 `validate_tool` 分支）。

`delegate` 是一个特殊的子 Agent 能力：模型可以派一个只读、步数更少（默认 3 步）的"小助手"去调查某个问题，然后把调查结果拿回来继续工作。子 Agent 只能读、不能写，且深度最多 1 层——子 Agent 不能再创建孙 Agent（`runtime.py:588-608`）。

---

## 运行工件与审计

每执行一次 `ask()`（不管是 one-shot 还是 REPL 的一轮），Page 都会在 `.page/runs/<run_id>/` 下生成三份工件：

| 工件 | 文件 | 内容 |
|---|---|---|
| Task State | `task_state.json` | 任务状态快照：状态、步数、停止原因、最终答案 |
| Trace | `trace.jsonl` | 逐事件时间线：每步的 prompt 组装、模型调用、工具执行、checkpoint 创建 |
| Report | `report.json` | 运行摘要：综合 task_state + prompt 元数据 + 持久记忆变更 |

你可以用这些工件做三件事：复盘（trace 告诉你模型每一步做了什么、为什么这样做）、调试（report 里的 prompt_metadata 解释了 prefix 是否变化、缓存是否命中）、审计（所有敏感信息（API Key 等）在写入 trace 和 report 前都会脱敏）。

---

## 完整运行示例

以下是一个从零开始的使用流程：

```bash
# 1. 克隆并安装
git clone <your-repo> /tmp/my-project
cd /tmp/my-project
pip install -e /path/to/page

# 2. 配置密钥
cp /path/to/page/.env .env
# 编辑 .env，填入你的 API Key

# 3. One-shot：快速修一个 bug
page --provider deepseek "test_agent_loop.py 的第 17 行断言失败了，帮我看看原因并修复"

# 4. 交互式：连续探索
page
page> 帮我看看这个项目的入口在哪里
page> 有哪些未使用的 import
page> 把重复的工具函数提取成一个公共方法
page> /memory       # 查看工作记忆
page> /exit
```

Page 默认最多走 6 步就会停下来。如果你的任务更复杂（比如要读多个文件、改多处代码），记得调大 `--max-steps`：

```bash
page --max-steps 12 "重构 authentication 模块，把硬编码的配置提取到 .env"
```

`--max-new-tokens` 控制每步模型最多输出多少。对需要长篇代码输出的任务，适当调大：

```bash
page --max-new-tokens 1024 "为所有公开函数写 docstring"
```
