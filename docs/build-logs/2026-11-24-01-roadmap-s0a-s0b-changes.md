# Roadmap v2 S0A–S0B 完整改动

[返回实施记录](2026-11-24-01-roadmap-s0a-s0b.md)

比较基线为执行前 `master` 的 `b656097d2aa7d877a429e323bad96ee9d17f41c8` 加当时的工作区内容。计划文档按执行前的草案比较。以文本行展示差异。Build Log 和本文是审阅产物，独立于下面的代码补丁。

## `.gitignore` · 修改

[查看文件](../../.gitignore)

更新环境、入口说明或阶段验收记录。

````diff
--- a/.gitignore
+++ b/.gitignore
@@ -5,7 +5,6 @@
 # Virtual environments
 .venv/
 venv/
-uv.lock
 
 # Packaging
 *.egg-info/
````

## `.python-version` · 新增

[查看文件](../../.python-version)

更新环境、入口说明或阶段验收记录。

````diff
--- /dev/null
+++ b/.python-version
@@ -0,0 +1 @@
+3.13.14
````

## `README.md` · 修改

[查看文件](../../README.md)

更新环境、入口说明或阶段验收记录。

````diff
--- a/README.md
+++ b/README.md
@@ -21,23 +21,28 @@
   → task_state.json / trace.jsonl / report.json 落盘
 ```
 
-核心代码位于 `page/`：
+`page/cli.py` 提供命令行入口，运行框架位于 `page/core/`。
 
-- `runtime.py`、`agent_loop.py`：对象装配和控制循环；
-- `providers/`：OpenAI-compatible、Anthropic-compatible 等模型接入；
-- `tools.py`、`tool_executor.py`：7 类工具及安全执行链；
-- `context_manager.py`、`features/memory.py`：上下文预算和分层记忆；
-- `checkpoint.py`、`action_journal.py`：状态恢复和副作用对账；
-- `run_store.py`、`evaluation/`：运行工件和分层评测。
+- `core/runtime.py`、`core/agent_loop.py` 装配组件并运行控制循环。
+- `core/providers/` 接入 OpenAI-compatible、Anthropic-compatible 和其他模型。
+- `core/tools/` 注册 7 类工具并负责校验、审批和执行。
+- `core/context/` 管理上下文预算、提示前缀和分层记忆。
+- `core/durability/` 保存会话并对账工具动作，`core/recovery/` 根据检查点恢复任务。
+- `core/observability/` 保存运行工件，`page/evaluation/` 提供分层评测。
+
+`page.runtime`、`page.tools` 等旧导入路径会转发到对应实现。
 
 ## 本地运行
 
-要求 Python 3.10+。项目运行时零第三方依赖，测试使用 pytest。
+要求 Python 3.10+。项目运行时零第三方依赖。开发验证使用 `.python-version` 指定的 Python 3.13.14，基线使用 uv 0.11.23。
 
 ```powershell
-python -m pip install -e .
-python -m page --help
+uv sync --locked --group dev
+uv run --locked page --help
+uv run --locked python -m page --help
 ```
+
+只安装 CLI 时也可以使用 `python -m pip install -e .`。
 
 首次使用，在仓库根目录复制配置模板：
 
@@ -76,17 +81,20 @@
 
 也可使用 `--resume <session_id>` 指定会话。恢复时保持原来的后端、模型和工具协议配置；原生协议会话需继续传入 `--tool-protocol native`。框架会核对 checkpoint、工作区及动作日志，再决定继续执行或要求人工复核。
 
-离线恢复演示不会调用真实模型，也不会修改项目源码：
+在已同步的环境中运行离线恢复演示、快速回归或完整回归：
 
 ```powershell
-python scripts/interview_demo.py --all
+uv run --locked --offline python scripts/interview_demo.py --all --model fake
+uv run --locked --offline python -m pytest -q -m 'not slow'
+uv run --locked --offline python -m pytest -q
 ```
 
-安装测试依赖后运行快速回归：
+Windows 上如果遇到临时文件权限或长路径错误，请在仓库之外选择可写的短路径。以下以新建的 `D:/tmp/page-check` 为例，在单独的 PowerShell 运行验证。`s` 供 Python 标准库使用，`p` 只供 pytest 使用，pytest 可清空该目录。
 
 ```powershell
-python -m pip install pytest
-python -m pytest -q -m "not slow"
+New-Item -ItemType Directory -Path 'D:/tmp/page-check/s'
+$env:TMPDIR = $env:TEMP = $env:TMP = 'D:/tmp/page-check/s'
+uv run --locked --offline python -m pytest -q --basetemp 'D:/tmp/page-check/p'
 ```
 
 ## 工具与运行工件
````

## `benchmarks/results/s0a-baseline-2026-11-24/README.md` · 新增

[查看文件](../../benchmarks/results/s0a-baseline-2026-11-24/README.md)

记录 S0A 的实测结果或原有归档文件摘要。

````diff
--- /dev/null
+++ b/benchmarks/results/s0a-baseline-2026-11-24/README.md
@@ -0,0 +1,42 @@
+# S0A 离线基线（2026-11-24）
+
+本次基线在移动 `page/` 模块前建立。Windows 上的新环境按锁同步成功，快速测试通过 167 个，全量测试通过 195 个，两次均有 1 个符号链接权限跳过。两个固定任务的 Verifier 均通过，FakeModel 恢复演示的两种模式各通过 3/3。
+
+## 环境与复跑记录
+
+- 源码起点为 `master` 上的 `b656097d2aa7d877a429e323bad96ee9d17f41c8`。复跑副本包含 S0A 新增的锁和架构断链修正。执行前已有的工作区改动见 Build Log。迁移前源码快照保存在本地 `artifacts/s0ab-649la8ju/s0a-source/`。
+- Windows 使用 CPython `3.13.14` 和 uv `0.11.23`，按 `uv.lock` 安装 pytest `9.2.0`、Ruff `0.17.6`。首次锁定和同步获准访问官方 PyPI。复跑在仓库外的新环境使用已缓存的包，`uv` 命令带 `--no-config --no-python-downloads`。
+- 在 Windows 实际账户下验证了仓库外短路径。标准库 `TemporaryDirectory` 的嵌套写入、读回和清理通过。快速和全量 pytest 分别使用独立 `--basetemp`。复跑通过 `TMPDIR`、`TEMP`、`TMP` 给标准库分配另一处临时目录。
+- 起草时默认沙箱长路径上的会话写入失败，在短路径复跑中消失。`b656097` 已删除的架构页面导致文档测试失败。修正评审包链接和对应断言后，定向检查通过。复跑期间使用隔离的 `.page/` 会话和运行工件。
+
+| 检查 | 执行方式 | 实际结果 |
+| --- | --- | --- |
+| 锁和新环境 | `uv lock --offline --check`，`uv sync --offline --locked --group dev` | 退出码 0，解析 11 份锁定条目。 |
+| CLI | `uv run --locked --offline page --help`，`uv run --locked --offline python -m page --help` | 两种入口均以退出码 0 打印帮助。 |
+| 测试收集 | `uv run --locked --offline python -m pytest --collect-only -q`，分别再次加 `-m slow` 和 `-m 'not slow'` | 分别收集 196、28、168 个节点。 |
+| 临时目录与文档 | 使用独立 `--basetemp` 运行 `tests/test_session_store.py` 及 `tests/test_public_api_contract.py::test_reviewer_skeleton_docs_exist` | 3 通过。 |
+| 快速离线回归 | `uv run --locked --offline python -m pytest -q -rs -m 'not slow' --tb=short --basetemp $pytestFast` | 167 通过、1 跳过、28 未选中，29.09 秒。 |
+| 全量离线回归 | `uv run --locked --offline python -m pytest -q -rs --tb=short --basetemp $pytestFull` | 195 通过、1 跳过，180.34 秒。 |
+| Ruff | `uv run --locked --offline python -m ruff check page scripts tests`，另加 `--output-format json` | 退出码 1，108 项既有诊断，涉及 22 项规则。数量最多的是 `I001` 27 项、`SIM117` 13 项和 `BLE001` 11 项。 |
+
+`$pytestFast` 和 `$pytestFull` 指向该轮专用的两个短路径。两套测试的同一跳过项来自 `test_safety_invariants.py`，原因为 Windows 符号链接权限不可用。Ruff JSON 用于迁移后按规则、文件和消息逐项对照。
+
+## 功能对照
+
+Verifier 是由评测器独立运行的验收程序。固定任务以 `uv run --locked --offline python scripts/run_step_budget_experiment.py --mode fake --task-ids sample_beta_locked,path_escape_recovery --budgets 6 --max-total-runs 2 --workspace-root "$run/work" --output-json "$run/budget.json"` 执行。`$run` 指向本轮工件目录。退出码为 0。
+
+| 场景 | 依据 | 观察结果 |
+| --- | --- | --- |
+| 改写指定文件 | `sample_beta_locked` | 1 个工具步骤，文件摘要已记录，Verifier 退出码 0。 |
+| 路径校验后恢复 | `path_escape_recovery` | 2 个工具步骤，第一个错误为 `invalid_arguments`，修正后 Verifier 退出码 0。 |
+| 人工拒绝和 Context 保护 | `test_risky_tool_deny_behavior`、`test_detailed_denied_approval_does_not_execute`、`test_protected_context_overflow_fails_explicitly` | 全量回归通过上述场景。 |
+| 旧会话对照样本 | FakeModel 在独立目录保存会话，另一个进程用原绝对路径恢复 | 读取历史，checkpoint 为 `full-valid`，重复动作记录为 `skipped_duplicate`，续跑后历史已保存。 |
+| 恢复演示 | `uv run --locked --offline python scripts/interview_demo.py --all --model fake --output "$run/recovery.json"` | `blind_resume` 和 `guarded_resume` 的 Verifier 各通过 3/3，`guarded_resume` 跳过 2 次重复动作。 |
+
+收集清单、命令和退出码、Ruff JSON、固定任务和演示工件位于本地 `artifacts/s0ab-649la8ju/A/`。历史归档的 [17 项 SHA-256 清单](historical-sha256.txt) 用于逐字节对照。
+
+## 条件项
+
+本机 `.env` 文件存在。Provider 费用硬上限、可用额度及人工审批条件待核验，两题在线探索延期。本轮真实模型请求数为 0，待正式实验前补齐探索记录。
+
+CI 按本机实测结果确定范围后评估。Docker 隔离验证归 S5。分发包的构建和安装验收按实际分发需求启动。
````

## `benchmarks/results/s0a-baseline-2026-11-24/historical-sha256.txt` · 新增

[查看文件](../../benchmarks/results/s0a-baseline-2026-11-24/historical-sha256.txt)

记录 S0A 的实测结果或原有归档文件摘要。

````diff
--- /dev/null
+++ b/benchmarks/results/s0a-baseline-2026-11-24/historical-sha256.txt
@@ -0,0 +1,17 @@
+15ef7e8ce20c2cd1d325ff0a7b48c0fd2c009e7941d459ad35f7c353dc7862c2  benchmarks/results/main-resume-repro-2026-06-07/DATA_PROVENANCE.md
+06232d7085081676ea01017013c405f48b90dcbe485be9589a8c7ea9dc8fa553  benchmarks/results/main-resume-repro-2026-06-07/context-ablation-v2.json
+3dc5d97e30c205236b68d1116b53d3ebebf7ca94820015f6215cf86ecc99f888  benchmarks/results/main-resume-repro-2026-06-07/harness-regression-v2.json
+3c513a89e3eba245c3d2205db4d78e2a431c0a484562e3534e43863f2106b856  benchmarks/results/main-resume-repro-2026-06-07/memory-ablation-v2.json
+b3f6522b1fcff9ac7d92230d849fb9f55a56532b09eb4ba377c2a6e3783ea45d  benchmarks/results/main-resume-repro-2026-06-07/pico-benchmark-core-report.md
+cd82743fab53441a070f0fc798e3616838c06632d16ec61ad9f2a84942bf49be  benchmarks/results/main-resume-repro-2026-06-07/recovery-ablation-v2.json
+0f3364d1dd77fed22c7f3864e800359aef3e61598cca2cbb05517c88403b775a  benchmarks/results/real-model-2026-09/REAL_MODEL_PROVENANCE.md
+46c3f53d8a0575950878b9b44b2b485c3186340b12eabb01dc0e96e2d2c76f20  benchmarks/results/real-model-2026-09/deepseek-coding-benchmark.json
+c9aae788c5d89899c1b24ae4bdd982d97afeef095abf6eb58c3d382c1a3dbc4d  benchmarks/results/real-model-2026-09/real-model-summary.md
+840b3cc034cbe289b027dc40cf279e3eced9cbc18e5c784224c3b80edf1404c8  benchmarks/results/real-model-2026-09/step-budget-3-details.json
+03b5efa20d1fb70e2318e12e7d0fa3e6f766e488eb6d9a584d79d10e07fb0f6f  benchmarks/results/real-model-2026-09/step-budget-6-details.json
+23502383b4305e8e71412f87435091b7ecf8c9588d441f7a4c10937abb1357f1  benchmarks/results/real-model-2026-09/step-budget-9-details.json
+ee9ae3e6882e3d7b1ff61330167a6e1007f176f0af4f429e1396885ed462a3ef  benchmarks/results/real-model-2026-09/step-budget-sensitivity.json
+0a73d623eb41757ba4b79413367dd825bf0a612a0c82881db09a5cb097aa549a  benchmarks/results/recovery-demo-archive/.gitattributes
+9ed886c22b42cdabf6110eb4cbe3a254fed980b4983b6a8829c3b27e6e09b299  benchmarks/results/recovery-demo-archive/DATA_PROVENANCE.md
+b096f4478657bdf4c6fc868d61e7737b62f72df8367ba1d744414b8e52c6e54b  benchmarks/results/recovery-demo-archive/interview-recovery-deepseek-final.json
+bf3382075da86c74b654d3127af51a6728019521e8e5e63271225d3e484118f3  benchmarks/results/recovery-demo-archive/interview-recovery-fake-final.json
````

## `docs/plans/2026-11-24-01-roadmap-s0a-s0b.md` · 修改

[查看文件](../../docs/plans/2026-11-24-01-roadmap-s0a-s0b.md)

更新环境、入口说明或阶段验收记录。

````diff
--- a/docs/plans/2026-11-24-01-roadmap-s0a-s0b.md
+++ b/docs/plans/2026-11-24-01-roadmap-s0a-s0b.md
@@ -1,7 +1,7 @@
 ---
 plan_id: "2026-11-24-01-roadmap-s0a-s0b"
 title: "Roadmap v2 S0A–S0B 环境基线与兼容迁移"
-status: draft
+status: completed
 created_at: "2026-11-24"
 updated_at: "2026-11-24"
 build_log: "docs/build-logs/2026-11-24-01-roadmap-s0a-s0b.md"
@@ -9,7 +9,7 @@
 
 # Roadmap v2 S0A–S0B 环境基线与兼容迁移 — 实施计划
 
-> 待人工审查。本文依据 `docs/roadmap/roadmap-v2.md` 的 S0A 和 S0B，按实际仓库调整步骤。
+> 已完成。详见[实施记录](../build-logs/2026-11-24-01-roadmap-s0a-s0b.md)。本文依据 `docs/roadmap/roadmap-v2.md` 的 S0A 和 S0B，按实际仓库调整步骤。
 
 ## 1. 先看结论（30 秒读懂）
 
@@ -140,28 +140,28 @@
 
 ### 第 1 步 · 捕获原始结果并重建环境
 
-- [ ] 记录初始 Git 状态和工具版本，确认可写短路径，分别验证 pytest 与标准库临时目录。记录 S0A 执行起点。
-- [ ] 写入 `.python-version`，按现有开发组生成 `uv.lock`，在全新环境同步并验证版本、锁文件及两个 CLI 入口。
-- [ ] 在修改文档测试前保留已知失败证据，修正文档合同并复跑。记录 Ruff 初始结果。
+- [x] 记录初始 Git 状态和工具版本，确认可写短路径，分别验证 pytest 与标准库临时目录。记录 S0A 执行起点。
+- [x] 写入 `.python-version`，按现有开发组生成 `uv.lock`，在全新环境同步并验证版本、锁文件及两个 CLI 入口。
+- [x] 在修改文档测试前保留已知失败证据，修正文档合同并复跑。记录 Ruff 初始结果。
 - **完成标志** 另一份干净副本可根据版本和锁文件安装，已知失败有具体复跑记录。
 
 ### 第 2 步 · 保存 S0A 验收对照
 
-- [ ] 保存全量和两个标记分组的收集清单、快速和全量结果、FakeModel 演示、固定任务对照、可跨进程的会话样本和历史文件 SHA-256。
-- [ ] 记录简短功能证据表，每行写场景、命令或用例、结果、工件相对路径。例如 CLI 帮助、工具拒绝、Context 裁剪、恢复去重、固定任务 Verifier。
-- [ ] 预检在线配置和配额。就绪时按两题方案逐题启动并复盘，缺项时保留延期原因及责任入口，允许 S0B 开始。
+- [x] 保存全量和两个标记分组的收集清单、快速和全量结果、FakeModel 演示、固定任务对照、可跨进程的会话样本和历史文件 SHA-256。
+- [x] 记录简短功能证据表，每行写场景、命令或用例、结果、工件相对路径。例如 CLI 帮助、工具拒绝、Context 裁剪、恢复去重、固定任务 Verifier。
+- [x] 预检在线配置和配额。就绪时按两题方案逐题启动并复盘，缺项时保留延期原因及责任入口，允许 S0B 开始。
 - **完成标志** 离线结果可复跑，目标短路径上的异常均有归因，S0B 所需样本已保存。在线探索有独立记录或明确待补项。
 
 ### 第 3 步 · S0B 第一批迁 Core、Provider 和 Context
 
-- [ ] 按迁移表逐个移动实现，并更新直接调用者、旧路径转发和第一批测试。检查 Provider 包从新旧路径以两种顺序导入均成功。
-- [ ] 检查 CLI、公开导入、第一批定向测试、快速套件和三组收集结果。运行固定 FakeModel 任务，与 S0A 逐条对照。
+- [x] 按迁移表逐个移动实现，并更新直接调用者、旧路径转发和第一批测试。检查 Provider 包从新旧路径以两种顺序导入均成功。
+- [x] 检查 CLI、公开导入、第一批定向测试、快速套件和三组收集结果。运行固定 FakeModel 任务，与 S0A 逐条对照。
 - **完成标志** 现有接口正常，收集差异仅来自映射或列明的新增用例，两题输出和 Verifier 等价。
 
 ### 第 4 步 · S0B 第二批迁工具、持久化、恢复和观测
 
-- [ ] 移动第二批模块和测试，更新剩余内部引用、mock 定义模块及 README。复核所有旧入口和包构建发现规则。
-- [ ] 完成全量离线套件、固定任务对照、旧会话续跑、外部目录脚本、历史工件 SHA-256 和干净安装验收。在 Build Log 中按 S0A 和 S0B 分节记录，标出本批相对基线的差异。
+- [x] 移动第二批模块和测试，更新剩余内部引用、mock 定义模块及 README。复核所有旧入口和包构建发现规则。
+- [x] 完成全量离线套件、固定任务对照、旧会话续跑、外部目录脚本、历史工件 SHA-256 和干净安装验收。在 Build Log 中按 S0A 和 S0B 分节记录，标出本批相对基线的差异。
 - **完成标志** 同一离线输入具有相同的工具结果、安全决策、文件和 Verifier 结果。历史工件哈希一致，S0B 独立收尾后可开始 S1。
 
 ## 6. 如何测试、怎样算完成
````

## `docs/review-pack/README.md` · 修改

[查看文件](../../docs/review-pack/README.md)

更新环境、入口说明或阶段验收记录。

````diff
--- a/docs/review-pack/README.md
+++ b/docs/review-pack/README.md
@@ -15,7 +15,7 @@
 3. [阿里 AI 应用开发面试问题与回答](./阿里AI应用开发面试问题与回答.md)：准备常见追问和口头回答。
 4. [执行清单](./执行清单.md)：面试前按清单完成复跑和自检。
 
-项目结构与正式资料入口见[文档索引](../README.md)；恢复机制的数据流见[架构概览](../architecture/agent-harness-v1-overview.md)。
+项目结构与正式资料入口见[文档索引](../README.md)，运行数据流见主 README 的[核心流程](../../README.md#核心流程)。
 
 ## 现场怎么演示
 
@@ -57,4 +57,4 @@
   - `report.json`：本次运行汇总；
   - `action_journal`：动作是否开始、完成或需要人工确认的记录，保存在 Session 和 Report 中。
 
-架构入口见 [Agent Harness v1](../architecture/agent-harness-v1-overview.md)。
+恢复入口和验证命令见主 README 的[会话恢复与验证](../../README.md#会话恢复与验证)。
````

## `page/__init__.py` · 修改

[查看文件](../../page/__init__.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/__init__.py
+++ b/page/__init__.py
@@ -1,7 +1,8 @@
 from .cli import build_agent, build_arg_parser, build_welcome, main
-from .providers.clients import AnthropicCompatibleModelClient, FakeModelClient, OllamaModelClient, OpenAICompatibleModelClient
-from .runtime import Page, SessionStore
-from .workspace import WorkspaceContext
+from .core.providers.clients import AnthropicCompatibleModelClient, FakeModelClient, OllamaModelClient, OpenAICompatibleModelClient
+from .core.durability.session_store import SessionStore
+from .core.runtime import Page
+from .core.workspace import WorkspaceContext
 
 __all__ = [
     "AnthropicCompatibleModelClient",
````

## `page/action_journal.py` · 修改

[查看文件](../../page/action_journal.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/action_journal.py
+++ b/page/action_journal.py
@@ -1,316 +1,8 @@
-"""Durable tool-action journal and deterministic resume reconciliation.
+"""Compatibility import for the former module path."""
 
-The journal deliberately covers file mutations first.  It is not a general
-distributed transaction log and it never claims that arbitrary shell commands
-are safe to replay.
-"""
+import sys
 
-from __future__ import annotations
+import page.core.durability.action_journal as _implementation
 
-import hashlib
-import json
-from pathlib import Path
-
-from .workspace import now
-
-
-JOURNAL_SCHEMA_VERSION = "action-journal-v1"
-PHASE_PLANNED = "planned"
-PHASE_STARTED = "started"
-PHASE_SUCCEEDED = "succeeded"
-PHASE_FAILED = "failed"
-PHASE_RECONCILED = "reconciled"
-PHASE_MANUAL_REVIEW = "manual-review-required"
-FILE_MUTATION_TOOLS = {"write_file", "patch_file"}
-
-
-class InjectedCrash(RuntimeError):
-    """Raised only by explicit test/demo fault injection."""
-
-
-def _digest_bytes(value):
-    return "sha256:" + hashlib.sha256(value).hexdigest()
-
-
-def _digest_text(value):
-    return _digest_bytes(str(value).encode("utf-8"))
-
-
-def _canonical_json(value):
-    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
-
-
-def _file_state(path):
-    path = Path(path)
-    if not path.exists():
-        return "missing"
-    if not path.is_file():
-        return "not-a-file"
-    try:
-        return _digest_bytes(path.read_bytes())
-    except OSError:
-        return "unreadable"
-
-
-class ActionJournal:
-    def __init__(self, agent):
-        self.agent = agent
-        journal = agent.session.setdefault("action_journal", {})
-        if not isinstance(journal, dict):
-            journal = {}
-            agent.session["action_journal"] = journal
-        journal.setdefault("schema_version", JOURNAL_SCHEMA_VERSION)
-        journal.setdefault("items", {})
-
-    @property
-    def state(self):
-        return self.agent.session["action_journal"]
-
-    def _save(self):
-        self.agent.session_path = self.agent.session_store.save(self.agent.session)
-
-    def normalize_args(self, name, args):
-        normalized = dict(args or {})
-        if "path" in normalized:
-            normalized["path"] = self.agent.memory.canonical_path(normalized["path"])
-        if name == "run_shell" and "command" in normalized:
-            normalized["command"] = str(normalized["command"]).strip()
-        return normalized
-
-    def action_id(self, name, args):
-        normalized = self.normalize_args(name, args)
-        payload = {
-            "session_id": self.agent.session.get("id", ""),
-            "tool_name": str(name),
-            "args": normalized,
-        }
-        return "act_" + hashlib.sha256(_canonical_json(payload).encode("utf-8")).hexdigest()[:16]
-
-    def _paths(self, name, args):
-        if name not in FILE_MUTATION_TOOLS:
-            return []
-        raw_path = str((args or {}).get("path", "")).strip()
-        if not raw_path:
-            return []
-        return [self.agent.memory.canonical_path(raw_path)]
-
-    def _states(self, paths):
-        return {path: _file_state(self.agent.path(path)) for path in paths}
-
-    def _expected_after(self, name, args):
-        paths = self._paths(name, args)
-        if not paths:
-            return {}
-        path = self.agent.path(paths[0])
-        if name == "write_file":
-            return {paths[0]: _digest_text(str(args.get("content", "")))}
-        if name == "patch_file" and path.is_file():
-            text = path.read_text(encoding="utf-8")
-            old_text = str(args.get("old_text", ""))
-            new_text = str(args.get("new_text", ""))
-            if old_text and text.count(old_text) == 1:
-                return {paths[0]: _digest_text(text.replace(old_text, new_text, 1))}
-        return {}
-
-    @staticmethod
-    def _states_match(expected, current):
-        return bool(expected) and all(current.get(path) == value for path, value in expected.items())
-
-    def get(self, action_id):
-        return self.state.get("items", {}).get(str(action_id))
-
-    def preflight(self, name, args):
-        action_id = self.action_id(name, args)
-        record = self.get(action_id)
-        global_decision = dict(getattr(self.agent, "recovery_decision", {}) or {})
-        if self.agent.resume_mode == "guarded" and global_decision.get("decision") == "refuse":
-            return {"decision": "manual-review", "action_id": action_id, "record": record or {}}
-        if self.agent.resume_mode == "blind" or record is None:
-            return {"decision": "execute", "action_id": action_id, "record": record}
-
-        record = self.reconcile_record(record, persist=True)
-        decision = str(record.get("recovery_decision", ""))
-        if decision == "skip":
-            return {"decision": "skip", "action_id": action_id, "record": record}
-        if decision == "retry":
-            return {"decision": "execute", "action_id": action_id, "record": record}
-        if decision in {"manual-review", "refuse"}:
-            return {"decision": "manual-review", "action_id": action_id, "record": record}
-        return {"decision": "execute", "action_id": action_id, "record": record}
-
-    def begin(self, name, args, task_state):
-        action_id = self.action_id(name, args)
-        normalized_args = self.normalize_args(name, args)
-        paths = self._paths(name, normalized_args)
-        existing = self.get(action_id) or {}
-        record = {
-            **existing,
-            "action_id": action_id,
-            "run_id": task_state.run_id if task_state is not None else "",
-            "task_id": task_state.task_id if task_state is not None else "",
-            "checkpoint_id": task_state.checkpoint_id if task_state is not None else "",
-            "tool_name": str(name),
-            "arguments_digest": _digest_text(_canonical_json(normalized_args)),
-            "affected_paths": paths,
-            "before_hashes": self._states(paths),
-            "expected_after_hashes": self._expected_after(name, normalized_args),
-            "after_hashes": {},
-            "expected_postcondition": "file_hash_match" if name in FILE_MUTATION_TOOLS else "unknown_side_effect",
-            "automatic_recovery": name in FILE_MUTATION_TOOLS,
-            "execution_count": int(existing.get("execution_count", 0)) + 1,
-            "phase": PHASE_PLANNED,
-            "error_code": "",
-            "started_at": now(),
-            "finished_at": "",
-            "recovery_decision": "",
-            "decision_reason": "",
-        }
-        self.state["items"][action_id] = record
-        self._save()
-        record["phase"] = PHASE_STARTED
-        self._save()
-        return record
-
-    def finish(self, record, tool_status, error_code=""):
-        paths = list(record.get("affected_paths", []))
-        record["after_hashes"] = self._states(paths)
-        record["error_code"] = str(error_code or "")
-        record["finished_at"] = now()
-        if tool_status == "ok":
-            record["phase"] = PHASE_SUCCEEDED
-            record["recovery_decision"] = "skip"
-            record["decision_reason"] = "tool completed and post-state was persisted"
-        else:
-            record["phase"] = PHASE_FAILED
-            record["recovery_decision"] = "manual-review" if record.get("tool_name") == "run_shell" else "retry"
-            record["decision_reason"] = "tool did not complete successfully"
-        self._save()
-        return record
-
-    def reconcile_record(self, record, persist=False):
-        phase = str(record.get("phase", ""))
-        paths = list(record.get("affected_paths", []))
-        current = self._states(paths)
-        before = dict(record.get("before_hashes", {}))
-        expected_after = dict(record.get("expected_after_hashes", {}))
-        tool_name = str(record.get("tool_name", ""))
-
-        if tool_name == "run_shell" and phase in {PHASE_PLANNED, PHASE_STARTED}:
-            record["phase"] = PHASE_MANUAL_REVIEW
-            record["recovery_decision"] = "manual-review"
-            record["decision_reason"] = "shell side effects cannot be proven safe to replay"
-        elif phase in {PHASE_SUCCEEDED, PHASE_RECONCILED}:
-            if self._states_match(record.get("after_hashes", {}) or expected_after, current):
-                record["recovery_decision"] = "skip"
-                record["decision_reason"] = "persisted post-state matches workspace"
-            else:
-                record["phase"] = PHASE_MANUAL_REVIEW
-                record["recovery_decision"] = "manual-review"
-                record["decision_reason"] = "workspace no longer matches the completed action"
-        elif phase in {PHASE_PLANNED, PHASE_STARTED}:
-            if self._states_match(expected_after, current):
-                record["phase"] = PHASE_RECONCILED
-                record["after_hashes"] = current
-                record["finished_at"] = now()
-                record["recovery_decision"] = "skip"
-                record["decision_reason"] = "postcondition already holds after interrupted persistence"
-            elif not paths or self._states_match(before, current):
-                record["recovery_decision"] = "retry"
-                record["decision_reason"] = "workspace still matches the pre-action state"
-            else:
-                record["phase"] = PHASE_MANUAL_REVIEW
-                record["recovery_decision"] = "manual-review"
-                record["decision_reason"] = "workspace matches neither pre-state nor expected post-state"
-        elif phase == PHASE_FAILED:
-            if paths and self._states_match(before, current):
-                record["recovery_decision"] = "retry"
-                record["decision_reason"] = "failed action left the workspace unchanged"
-            else:
-                record["recovery_decision"] = "manual-review"
-                record["decision_reason"] = "failed action may have left partial side effects"
-        elif phase == PHASE_MANUAL_REVIEW:
-            record["recovery_decision"] = "manual-review"
-            record.setdefault("decision_reason", "manual review is required")
-
-        record["observed_hashes"] = current
-        if persist:
-            self._save()
-        return record
-
-    def reconcile_all(self, resume_status=""):
-        if self.state.get("schema_version") != JOURNAL_SCHEMA_VERSION:
-            result = {
-                "mode": "guarded_resume",
-                "decision": "refuse",
-                "reason": "action journal schema mismatch",
-                "resume_status": str(resume_status),
-                "skipped_actions": [],
-                "reconciled_actions": [],
-                "retryable_actions": [],
-                "manual_review_actions": list(self.state.get("items", {}).keys()),
-            }
-            self.agent.session["recovery_decision"] = result
-            self._save()
-            return result
-        if self.agent.resume_mode == "blind":
-            result = {
-                "mode": "blind_resume",
-                "decision": "continue-without-reconciliation",
-                "reason": "benchmark baseline intentionally bypasses safeguards",
-                "skipped_actions": [],
-                "reconciled_actions": [],
-                "retryable_actions": [],
-                "manual_review_actions": [],
-            }
-            self.agent.session["recovery_decision"] = result
-            self._save()
-            return result
-
-        skipped = []
-        reconciled = []
-        retryable = []
-        manual = []
-        for action_id, record in self.state.get("items", {}).items():
-            before_phase = str(record.get("phase", ""))
-            self.reconcile_record(record)
-            decision = str(record.get("recovery_decision", ""))
-            if decision == "skip":
-                skipped.append(action_id)
-            if before_phase != PHASE_RECONCILED and record.get("phase") == PHASE_RECONCILED:
-                reconciled.append(action_id)
-            if decision == "retry":
-                retryable.append(action_id)
-            if decision == "manual-review":
-                manual.append(action_id)
-
-        incompatible = str(resume_status) in {"workspace-mismatch", "schema-mismatch"}
-        decision = "refuse" if incompatible or manual else "continue"
-        reason = "runtime identity or checkpoint schema mismatch" if incompatible else (
-            "one or more actions require manual review" if manual else "journal and workspace are consistent"
-        )
-        result = {
-            "mode": "guarded_resume",
-            "decision": decision,
-            "reason": reason,
-            "resume_status": str(resume_status),
-            "skipped_actions": skipped,
-            "reconciled_actions": reconciled,
-            "retryable_actions": retryable,
-            "manual_review_actions": manual,
-        }
-        self.agent.session["recovery_decision"] = result
-        self._save()
-        return result
-
-    def summary(self):
-        items = list(self.state.get("items", {}).values())
-        counts = {}
-        for item in items:
-            phase = str(item.get("phase", "unknown"))
-            counts[phase] = counts.get(phase, 0) + 1
-        return {
-            "schema_version": self.state.get("schema_version", ""),
-            "action_count": len(items),
-            "phase_counts": counts,
-            "items": items,
-        }
+# Share the module object so old import paths and patches reach the live implementation.
+sys.modules[__name__] = _implementation
````

## `page/agent_loop.py` · 修改

[查看文件](../../page/agent_loop.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/agent_loop.py
+++ b/page/agent_loop.py
@@ -1,384 +1,8 @@
-"""Agent control loop extracted from the runtime facade."""
+"""Compatibility import for the former module path."""
 
-from functools import partial
-import time
+import sys
 
-from .checkpoint import CHECKPOINT_NONE_STATUS, CHECKPOINT_PARTIAL_STALE_STATUS, CHECKPOINT_WORKSPACE_MISMATCH_STATUS
-from .context_manager import ProtectedContextOverflow
-from .providers.tool_calling import ModelResponse
-from .task_state import TaskState
-from .workspace import clip, now
+import page.core.agent_loop as _implementation
 
-
-class AgentLoop:
-    def __init__(self, agent):
-        self.agent = agent
-
-    def run(self, user_message):
-        agent = self.agent
-        trace_detail = agent.trace_detail
-        run_started_at = time.monotonic()
-        agent.memory.set_task_summary(user_message)
-        agent.record({"role": "user", "content": user_message, "created_at": now()})
-
-        task_state = TaskState.create(run_id=agent.new_run_id(), task_id=agent.new_task_id(), user_request=user_message)
-        task_state.resume_status = agent.resume_state.get("status", CHECKPOINT_NONE_STATUS)
-        agent.current_task_state = task_state
-        agent.current_run_dir = agent.run_store.start_run(task_state)
-        agent.emit_trace(
-            task_state,
-            "run_started",
-            {
-                "task_id": task_state.task_id,
-                "user_request": user_message if trace_detail else clip(user_message, 300),
-                **({"full_request": True} if trace_detail else {}),
-            },
-        )
-        agent.emit_trace(
-            task_state,
-            "recovery_reconciled",
-            dict(getattr(agent, "recovery_decision", {}) or {}),
-        )
-
-        tool_steps = 0
-        attempts = 0
-        max_attempts = max(agent.max_steps * 3, agent.max_steps + 4)
-        finalization_attempted = False
-
-        # 这是 agent 的主循环，可以按“感知 -> 决策 -> 行动 -> 记录”来理解：
-        # 1. 感知：重新组 prompt，把当前状态整理给模型看
-        # 2. 决策：让模型返回一个工具调用，或一个最终答案
-        # 3. 行动：如果是工具调用，就执行工具
-        # 4. 记录：把结果写回 history / task_state / trace / memory
-        # 然后进入下一轮，直到停机条件满足
-        # max_steps is the tool budget, not the answer budget.  After the last
-        # tool result, give the model one synthesis-only turn so useful evidence
-        # is not discarded just because every tool slot was used.
-        while attempts < max_attempts and (tool_steps < agent.max_steps or not finalization_attempted):
-            finalizing = tool_steps >= agent.max_steps
-            if finalizing:
-                finalization_attempted = True
-            attempts += 1
-            task_state.record_attempt()
-            agent.run_store.write_task_state(task_state)
-            prompt_started_at = time.monotonic()
-            try:
-                prompt, prompt_metadata = agent._build_prompt_and_metadata(user_message)
-                if finalizing:
-                    final_format = (
-                        "as normal text"
-                        if agent.tool_protocol == "native"
-                        else "wrapped in <final>...</final>"
-                    )
-                    prompt += (
-                        "\n\nFINALIZATION PHASE:\n"
-                        "The tool-call budget is exhausted. Do not request or call another tool. "
-                        "Return the best answer supported by the evidence already collected, "
-                        f"{final_format}. If something is missing, state the blocking fact and "
-                        "the next concrete action instead of attempting another tool call."
-                    )
-                    prompt_metadata["finalization_only"] = True
-                    agent.emit_trace(
-                        task_state,
-                        "finalization_requested",
-                        {
-                            "attempts": task_state.attempts,
-                            "tool_steps": task_state.tool_steps,
-                        },
-                    )
-            except ProtectedContextOverflow as exc:
-                final = "Stopped because protected context exceeds the configured prompt budget."
-                task_state.stop_context_overflow(final)
-                agent.run_store.write_task_state(task_state)
-                agent.emit_trace(
-                    task_state,
-                    "context_failed",
-                    {"error_code": "protected_context_overflow", "error": str(exc)},
-                )
-                checkpoint = agent.create_checkpoint(task_state, user_message, trigger="protected_context_overflow")
-                agent.emit_trace(
-                    task_state,
-                    "checkpoint_created",
-                    {"checkpoint_id": checkpoint["checkpoint_id"], "trigger": "protected_context_overflow"},
-                )
-                agent.emit_trace(
-                    task_state,
-                    "run_finished",
-                    {
-                        "status": task_state.status,
-                        "stop_reason": task_state.stop_reason,
-                        "final_answer": final,
-                        "run_duration_ms": int((time.monotonic() - run_started_at) * 1000),
-                    },
-                )
-                agent.run_store.write_report(task_state, agent.redact_artifact(agent.build_report(task_state)))
-                return final
-            agent.emit_trace(
-                task_state,
-                "prompt_built",
-                {
-                    "prompt_metadata": prompt_metadata,
-                    "duration_ms": int((time.monotonic() - prompt_started_at) * 1000),
-                },
-            )
-            if trace_detail:
-                # 原生工具续接可能只发送工具结果，本地拼接文本与实际请求体分开记录。
-                agent.emit_trace(task_state, "prompt_rendered", {
-                    "attempts": task_state.attempts,
-                    "tool_protocol": agent.tool_protocol,
-                    "section_order": prompt_metadata.get("section_order", []),
-                    "sections": prompt_metadata.get("sections", {}),
-                    "prompt": prompt,
-                    "finalization_only": finalizing,
-                })
-            if prompt_metadata.get("resume_status") == CHECKPOINT_PARTIAL_STALE_STATUS:
-                checkpoint = agent.create_checkpoint(task_state, user_message, trigger="freshness_mismatch")
-                agent.run_store.write_task_state(task_state)
-                agent.emit_trace(
-                    task_state,
-                    "checkpoint_created",
-                    {
-                        "checkpoint_id": checkpoint["checkpoint_id"],
-                        "trigger": "freshness_mismatch",
-                    },
-                )
-            elif prompt_metadata.get("resume_status") == CHECKPOINT_WORKSPACE_MISMATCH_STATUS:
-                agent.emit_trace(
-                    task_state,
-                    "runtime_identity_mismatch",
-                    {
-                        "fields": list(prompt_metadata.get("runtime_identity_mismatch_fields", [])),
-                    },
-                )
-                checkpoint = agent.create_checkpoint(task_state, user_message, trigger="workspace_mismatch")
-                agent.run_store.write_task_state(task_state)
-                agent.emit_trace(
-                    task_state,
-                    "checkpoint_created",
-                    {
-                        "checkpoint_id": checkpoint["checkpoint_id"],
-                        "trigger": "workspace_mismatch",
-                    },
-                )
-            if prompt_metadata.get("budget_reductions"):
-                checkpoint = agent.create_checkpoint(task_state, user_message, trigger="context_reduction")
-                agent.run_store.write_task_state(task_state)
-                agent.emit_trace(
-                    task_state,
-                    "checkpoint_created",
-                    {
-                        "checkpoint_id": checkpoint["checkpoint_id"],
-                        "trigger": "context_reduction",
-                    },
-                )
-            agent.emit_trace(
-                task_state,
-                "model_requested",
-                {
-                    "attempts": task_state.attempts,
-                    "tool_steps": task_state.tool_steps,
-                    "prompt_cache_key": prompt_metadata.get("prompt_cache_key"),
-                },
-            )
-            prompt_cache_key = None
-            prompt_cache_retention = None
-            if getattr(agent.model_client, "supports_prompt_cache", False):
-                # 只有后端明确支持时，才把稳定前缀的 hash 作为 cache key 发出去。
-                prompt_cache_key = prompt_metadata.get("prompt_cache_key")
-                prompt_cache_retention = "in_memory"
-            model_started_at = time.monotonic()
-            try:
-                model_kwargs = agent.model_request_kwargs()
-                # 按调用绑定 run，子 Agent 共享客户端时也不会写错日志文件。
-                if trace_detail and getattr(agent.model_client, "supports_http_trace", False):
-                    model_kwargs["trace_callback"] = partial(agent.emit_trace, task_state)
-                raw = agent.model_client.complete(
-                    prompt,
-                    agent.max_new_tokens,
-                    prompt_cache_key=prompt_cache_key,
-                    prompt_cache_retention=prompt_cache_retention,
-                    **model_kwargs,
-                )
-            except Exception as exc:
-                final = f"Stopped because the model request failed: {type(exc).__name__}."
-                task_state.stop_model_error(final)
-                agent.run_store.write_task_state(task_state)
-                agent.emit_trace(
-                    task_state,
-                    "model_failed",
-                    {
-                        "error_type": type(exc).__name__,
-                        "error": agent.redact_text(str(exc)),
-                        "duration_ms": int((time.monotonic() - model_started_at) * 1000),
-                    },
-                )
-                checkpoint = agent.create_checkpoint(task_state, user_message, trigger="model_error")
-                agent.emit_trace(
-                    task_state,
-                    "checkpoint_created",
-                    {"checkpoint_id": checkpoint["checkpoint_id"], "trigger": "model_error"},
-                )
-                agent.emit_trace(
-                    task_state,
-                    "run_finished",
-                    {
-                        "status": task_state.status,
-                        "stop_reason": task_state.stop_reason,
-                        "final_answer": final,
-                        "run_duration_ms": int((time.monotonic() - run_started_at) * 1000),
-                    },
-                )
-                agent.run_store.write_report(task_state, agent.redact_artifact(agent.build_report(task_state)))
-                return final
-            if trace_detail:
-                native_response = isinstance(raw, ModelResponse)
-                agent.emit_trace(task_state, "model_extracted", {
-                    "format": "native" if native_response else "text",
-                    "text": raw.text if native_response else str(raw),
-                    "tool_calls": [call.to_dict() for call in raw.tool_calls] if native_response else [],
-                })
-            agent.accept_model_response(raw)
-            completion_metadata = dict(getattr(agent.model_client, "last_completion_metadata", {}) or {})
-            response_metadata = dict(getattr(raw, "metadata", {}) or {})
-            completion_metadata.update(response_metadata)
-            if completion_metadata:
-                # 把后端返回的 usage/cache 统计并回 prompt_metadata，
-                # 方便统一写入 report 和 trace。
-                prompt_metadata.update(completion_metadata)
-            agent.last_completion_metadata = completion_metadata
-            agent.last_prompt_metadata = prompt_metadata
-            kind, payload = agent.parse_model_response(raw)
-            agent.emit_trace(
-                task_state,
-                "model_parsed",
-                {
-                    "kind": kind,
-                    "tool_name": payload.get("name", "") if kind == "tool" and isinstance(payload, dict) else "",
-                    "answer_preview": agent.redact_text(clip(payload, 120)) if kind == "final" else "",
-                    "completion_metadata": completion_metadata,
-                    "duration_ms": int((time.monotonic() - model_started_at) * 1000),
-                    **({"payload": payload} if trace_detail else {}),
-                },
-            )
-
-            if kind == "tool":
-                if finalizing:
-                    break
-                tool_steps += 1
-                name = payload.get("name", "")
-                args = payload.get("args", {})
-                call_id = str(payload.get("call_id", ""))
-                task_state.record_tool(name)
-                if trace_detail:
-                    agent.emit_trace(task_state, "tool_requested", {"name": name, "args": args, "call_id": call_id})
-                tool_started_at = time.monotonic()
-                tool_result = agent.execute_tool(name, args)
-                result = tool_result.content
-                agent.record(
-                    {
-                        "role": "tool",
-                        "name": name,
-                        "args": args,
-                        "content": result,
-                        "metadata": dict(tool_result.metadata or {}),
-                        "call_id": call_id,
-                        "created_at": now(),
-                    }
-                )
-                agent.record_native_tool_observation(
-                    call_id,
-                    name,
-                    result,
-                    is_error=tool_result.metadata.get("tool_status") != "ok",
-                )
-                agent.run_store.write_task_state(task_state)
-                agent.emit_trace(
-                    task_state,
-                    "tool_executed",
-                    {
-                        "name": name,
-                        "args": args,
-                        "result": result if trace_detail else clip(result, 500),
-                        "duration_ms": int((time.monotonic() - tool_started_at) * 1000),
-                        **({"verbose": True} if trace_detail else {}),
-                        **dict(tool_result.metadata or {}),
-                    },
-                )
-                checkpoint = agent.create_checkpoint(task_state, user_message, trigger="tool_executed")
-                agent.run_store.write_task_state(task_state)
-                agent.emit_trace(
-                    task_state,
-                    "checkpoint_created",
-                    {
-                        "checkpoint_id": checkpoint["checkpoint_id"],
-                        "trigger": "tool_executed",
-                    },
-                )
-                continue
-
-            if kind == "retry":
-                agent.record({"role": "assistant", "content": payload, "created_at": now()})
-                agent.run_store.write_task_state(task_state)
-                if finalizing:
-                    break
-                continue
-
-            final = str(payload or "").strip()
-            agent.record({"role": "assistant", "content": final, "created_at": now()})
-            agent.clear_native_tool_state()
-            task_state.finish_success(final)
-            agent.promote_durable_memory(user_message, final)
-            checkpoint = agent.create_checkpoint(task_state, user_message, trigger="run_finished")
-            agent.run_store.write_task_state(task_state)
-            agent.emit_trace(
-                task_state,
-                "checkpoint_created",
-                {
-                    "checkpoint_id": checkpoint["checkpoint_id"],
-                    "trigger": "run_finished",
-                },
-            )
-            agent.maybe_inject_fault("after_checkpoint_before_final")
-            agent.emit_trace(
-                task_state,
-                "run_finished",
-                {
-                    "status": task_state.status,
-                    "stop_reason": task_state.stop_reason,
-                    "final_answer": final,
-                    "run_duration_ms": int((time.monotonic() - run_started_at) * 1000),
-                },
-            )
-            agent.run_store.write_report(task_state, agent.redact_artifact(agent.build_report(task_state)))
-            return final
-
-        if attempts >= max_attempts and tool_steps < agent.max_steps:
-            final = "Stopped after too many malformed model responses without a valid tool call or final answer."
-            task_state.stop_retry_limit(final)
-        else:
-            final = "Stopped after reaching the step limit without a final answer."
-            task_state.stop_step_limit(final)
-        agent.record({"role": "assistant", "content": final, "created_at": now()})
-        agent.promote_durable_memory(user_message, final)
-        agent.run_store.write_task_state(task_state)
-        checkpoint = agent.create_checkpoint(task_state, user_message, trigger=task_state.stop_reason or "run_stopped")
-        agent.emit_trace(
-            task_state,
-            "checkpoint_created",
-            {
-                "checkpoint_id": checkpoint["checkpoint_id"],
-                "trigger": task_state.stop_reason or "run_stopped",
-            },
-        )
-        agent.emit_trace(
-            task_state,
-            "run_finished",
-            {
-                "status": task_state.status,
-                "stop_reason": task_state.stop_reason,
-                "final_answer": final,
-                "run_duration_ms": int((time.monotonic() - run_started_at) * 1000),
-            },
-        )
-        agent.run_store.write_report(task_state, agent.redact_artifact(agent.build_report(task_state)))
-        return final
+# Share the module object so old import paths and patches reach the live implementation.
+sys.modules[__name__] = _implementation
````

## `page/checkpoint.py` · 修改

[查看文件](../../page/checkpoint.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/checkpoint.py
+++ b/page/checkpoint.py
@@ -1,180 +1,8 @@
-"""Checkpoint and resume-state helpers."""
+"""Compatibility import for the former module path."""
 
-import uuid
+import sys
 
-from .features import memory as memorylib
-from .workspace import clip, now
+import page.core.recovery.checkpoint as _implementation
 
-CHECKPOINT_SCHEMA_VERSION = "phase1-v1"
-CHECKPOINT_NONE_STATUS = "no-checkpoint"
-CHECKPOINT_FULL_VALID_STATUS = "full-valid"
-CHECKPOINT_PARTIAL_STALE_STATUS = "partial-stale"
-CHECKPOINT_WORKSPACE_MISMATCH_STATUS = "workspace-mismatch"
-CHECKPOINT_SCHEMA_MISMATCH_STATUS = "schema-mismatch"
-
-RUNTIME_IDENTITY_KEYS = (
-    "cwd",
-    "model",
-    "model_client",
-    "approval_policy",
-    "read_only",
-    "tool_protocol",
-    "max_steps",
-    "max_new_tokens",
-    "feature_flags",
-    "shell_env_allowlist",
-    "workspace_fingerprint",
-    "tool_signature",
-)
-
-
-def current_runtime_identity(agent):
-    return {
-        "session_id": agent.session.get("id", ""),
-        "cwd": str(agent.root),
-        "model": str(getattr(agent.model_client, "model", "")),
-        "model_client": agent.model_client.__class__.__name__,
-        "approval_policy": agent.approval_policy,
-        "read_only": bool(agent.read_only),
-        "tool_protocol": agent.tool_protocol,
-        "max_steps": int(agent.max_steps),
-        "max_new_tokens": int(agent.max_new_tokens),
-        "feature_flags": dict(agent.feature_flags),
-        "shell_env_allowlist": list(agent.shell_env_allowlist),
-        "workspace_fingerprint": getattr(getattr(agent, "prefix_state", None), "workspace_fingerprint", agent.workspace.fingerprint()),
-        "tool_signature": agent.tool_signature(),
-    }
-
-
-def checkpoint_state(agent):
-    agent._ensure_session_shape()
-    return agent.session["checkpoints"]
-
-
-def current_checkpoint(agent):
-    state = checkpoint_state(agent)
-    checkpoint_id = str(state.get("current_id", "")).strip()
-    if not checkpoint_id:
-        return None
-    return state.get("items", {}).get(checkpoint_id)
-
-
-def evaluate_resume_state(agent):
-    previous_resume_state = dict(agent.session.get("resume_state", {}) or {})
-    invalidated = agent.invalidate_stale_memory()
-    checkpoint = current_checkpoint(agent)
-    status = CHECKPOINT_NONE_STATUS
-    stale_paths = list(invalidated)
-    mismatch_fields = []
-    if checkpoint:
-        if checkpoint.get("schema_version") != CHECKPOINT_SCHEMA_VERSION:
-            status = CHECKPOINT_SCHEMA_MISMATCH_STATUS
-        else:
-            for item in checkpoint.get("key_files", []):
-                path = str(item.get("path", "")).strip()
-                if not path:
-                    continue
-                expected = item.get("freshness")
-                current = memorylib.file_freshness(path, agent.root)
-                if expected != current and path not in stale_paths:
-                    stale_paths.append(path)
-            saved_identity = dict(checkpoint.get("runtime_identity", {}) or agent.session.get("runtime_identity", {}) or {})
-            current_identity = current_runtime_identity(agent)
-            for key in RUNTIME_IDENTITY_KEYS:
-                if key not in saved_identity:
-                    continue
-                if saved_identity.get(key) != current_identity.get(key):
-                    mismatch_fields.append(key)
-            mismatch_fields.sort()
-            if stale_paths:
-                status = CHECKPOINT_PARTIAL_STALE_STATUS
-            elif mismatch_fields:
-                status = CHECKPOINT_WORKSPACE_MISMATCH_STATUS
-            else:
-                status = CHECKPOINT_FULL_VALID_STATUS
-
-    resume_state = {
-        "status": status,
-        "stale_paths": stale_paths,
-        "runtime_identity_mismatch_fields": mismatch_fields,
-        "stale_summary_invalidations": max(
-            len(invalidated),
-            int(previous_resume_state.get("stale_summary_invalidations", 0))
-            if status == CHECKPOINT_PARTIAL_STALE_STATUS
-            else 0,
-        ),
-    }
-    agent.session["resume_state"] = resume_state
-    agent.session["runtime_identity"] = current_runtime_identity(agent)
-    return resume_state
-
-
-def render_checkpoint_text(agent):
-    checkpoint = current_checkpoint(agent)
-    if not checkpoint:
-        return ""
-    lines = [
-        "Task checkpoint:",
-        f"- Resume status: {agent.resume_state.get('status', CHECKPOINT_NONE_STATUS)}",
-        f"- Current goal: {checkpoint.get('current_goal', '-') or '-'}",
-        f"- Current blocker: {checkpoint.get('current_blocker', '-') or '-'}",
-        f"- Next step: {checkpoint.get('next_step', '-') or '-'}",
-    ]
-    key_files = [str(item.get("path", "")).strip() for item in checkpoint.get("key_files", []) if str(item.get("path", "")).strip()]
-    lines.append(f"- Key files: {', '.join(key_files) or '-'}")
-    if checkpoint.get("completed"):
-        lines.append("- Completed: " + " | ".join(str(item) for item in checkpoint.get("completed", [])))
-    if checkpoint.get("excluded"):
-        lines.append("- Excluded: " + " | ".join(str(item) for item in checkpoint.get("excluded", [])))
-    if agent.resume_state.get("stale_paths"):
-        lines.append("- Stale paths: " + ", ".join(agent.resume_state["stale_paths"]))
-    summary = str(checkpoint.get("summary", "")).strip()
-    if summary:
-        lines.append(f"- Summary: {summary}")
-    return "\n".join(lines)
-
-
-def infer_next_step(task_state):
-    if task_state.status == "completed":
-        return "No next step recorded."
-    if task_state.stop_reason == "step_limit_reached":
-        return "Resume from the latest checkpoint and continue the task."
-    if task_state.last_tool:
-        return f"Decide the next action after {task_state.last_tool}."
-    return "Continue the task from the latest checkpoint."
-
-
-def create_checkpoint(agent, task_state, user_message, trigger):
-    state = checkpoint_state(agent)
-    current = current_checkpoint(agent)
-    checkpoint_id = "ckpt_" + uuid.uuid4().hex[:8]
-    key_files = []
-    freshness = {}
-    for path in agent.memory.to_dict()["working"]["recent_files"]:
-        file_freshness = memorylib.file_freshness(path, agent.root)
-        freshness[path] = file_freshness
-        key_files.append({"path": path, "freshness": file_freshness})
-    checkpoint = {
-        "checkpoint_id": checkpoint_id,
-        "parent_checkpoint_id": current.get("checkpoint_id", "") if current else "",
-        "run_id": task_state.run_id,
-        "task_id": task_state.task_id,
-        "schema_version": CHECKPOINT_SCHEMA_VERSION,
-        "created_at": now(),
-        "current_goal": str(user_message),
-        "completed": [task_state.final_answer] if task_state.final_answer else [],
-        "excluded": [],
-        "current_blocker": "" if str(task_state.stop_reason or "") in ("", "final_answer_returned") else str(task_state.stop_reason),
-        "next_step": infer_next_step(task_state),
-        "key_files": key_files,
-        "freshness": freshness,
-        "summary": f"{trigger}: {clip(str(user_message), 120)}",
-        "runtime_identity": current_runtime_identity(agent),
-        "action_ids": sorted(agent.action_journal.state.get("items", {}).keys()) if hasattr(agent, "action_journal") else [],
-    }
-    state["items"][checkpoint_id] = checkpoint
-    state["current_id"] = checkpoint_id
-    task_state.checkpoint_id = checkpoint_id
-    agent.session["runtime_identity"] = checkpoint["runtime_identity"]
-    agent.session_path = agent.session_store.save(agent.session)
-    return checkpoint
+# Share the module object so old import paths and patches reach the live implementation.
+sys.modules[__name__] = _implementation
````

## `page/cli.py` · 修改

[查看文件](../../page/cli.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/cli.py
+++ b/page/cli.py
@@ -13,9 +13,10 @@
 import threading
 
 from .config import load_project_env, provider_env
-from .providers.clients import AnthropicCompatibleModelClient, OllamaModelClient, OpenAICompatibleModelClient
-from .runtime import Page, SessionStore
-from .workspace import WorkspaceContext, middle
+from .core.providers.clients import AnthropicCompatibleModelClient, OllamaModelClient, OpenAICompatibleModelClient
+from .core.durability.session_store import SessionStore
+from .core.runtime import Page
+from .core.workspace import WorkspaceContext, middle
 
 DEFAULT_SECRET_ENV_NAMES = (
     "PAGE_OPENAI_API_KEY",
````

## `page/context_manager.py` · 修改

[查看文件](../../page/context_manager.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/context_manager.py
+++ b/page/context_manager.py
@@ -1,590 +1,8 @@
-"""Prompt 组装与上下文预算控制。
+"""Compatibility import for the former module path."""
 
-这个模块负责决定：每一轮到底把多少 prefix、memory、相关笔记、历史
-以及当前用户请求送进模型。
-"""
+import sys
 
-from __future__ import annotations
+import page.core.context.manager as _implementation
 
-import json
-import hashlib
-from dataclasses import dataclass
-
-from .features import memory as memorylib
-
-
-DEFAULT_TOTAL_BUDGET = 12000
-DEFAULT_SECTION_BUDGETS = {
-    "prefix": 3600,
-    "memory": 1600,
-    "relevant_memory": 1200,
-    "history": 5200,
-}
-DEFAULT_SECTION_FLOORS = {
-    "prefix": 1200,
-    "memory": 400,
-    "relevant_memory": 300,
-    "history": 1500,
-}
-# 当 prompt 超预算时，会优先压缩这些 section。
-DEFAULT_REDUCTION_ORDER = ("relevant_memory", "history", "memory", "prefix")
-RECOVERY_CONTEXT_SECTION = "recovery_context"
-SECTION_ORDER = ("prefix", RECOVERY_CONTEXT_SECTION, "memory", "relevant_memory", "history", "current_request")
-CURRENT_REQUEST_SECTION = "current_request"
-RELEVANT_MEMORY_LIMIT = 3
-
-
-class ProtectedContextOverflow(ValueError):
-    pass
-
-
-def _tail_clip(text, limit):
-    text = str(text)
-    if limit <= 0:
-        return ""
-    if len(text) <= limit:
-        return text
-    if limit <= 3:
-        return text[:limit]
-    return text[: limit - 3] + "..."
-
-
-@dataclass
-class SectionRender:
-    raw: str
-    budget: int
-    rendered: str
-    details: dict | None = None
-
-    @property
-    def raw_chars(self):
-        return len(self.raw)
-
-    @property
-    def rendered_chars(self):
-        return len(self.rendered)
-
-
-class ContextManager:
-    def __init__(
-        self,
-        agent,
-        total_budget=DEFAULT_TOTAL_BUDGET,
-        section_budgets=None,
-        section_floors=None,
-        reduction_order=None,
-    ):
-        self.agent = agent
-        self.total_budget = int(total_budget)
-        self.section_budgets = dict(DEFAULT_SECTION_BUDGETS)
-        if section_budgets:
-            self.section_budgets.update({str(key): int(value) for key, value in section_budgets.items()})
-        self._section_floor_overrides = {str(key): int(value) for key, value in (section_floors or {}).items()}
-        self.section_floors = self._compute_section_floors()
-        self.reduction_order = tuple(reduction_order or DEFAULT_REDUCTION_ORDER)
-
-    def build(self, user_message):
-        """按预算组装一轮完整 prompt。
-
-        为什么存在：
-        仅靠用户这一轮输入，模型并不知道当前仓库状态、会话里已经读过什么、
-        哪些旧信息还值得继续参考。这个函数负责把“稳定基线 + 工作记忆 +
-        相关笔记 + 历史 + 当前请求”拼成真正发给模型的 prompt。
-
-        输入 / 输出：
-        - 输入：`user_message`，也就是用户当前这一轮的新请求。
-        - 输出：`(prompt, metadata)`。
-          `prompt` 是最终发送给模型的文本；
-          `metadata` 记录了每个 section 的原始长度、裁剪后的长度、是否触发了
-          预算收缩等信息，后续会进入 trace/report，便于解释这轮 prompt
-          是怎么被拼出来的。
-
-        在 agent 链路里的位置：
-        它位于 `Pico.ask()` 的每轮模型调用之前，是“真正发请求给模型”
-        的最后一道组装工序。`WorkspaceContext` 提供稳定前缀，`LayeredMemory`
-        提供工作记忆，这个函数则把它们和当前请求合成一份可控大小的 prompt。
-        """
-        user_message = str(user_message)
-        self.section_floors = self._compute_section_floors()
-        memory_enabled = True
-        relevant_memory_enabled = True
-        context_reduction_enabled = True
-        if hasattr(self.agent, "feature_enabled"):
-            memory_enabled = self.agent.feature_enabled("memory")
-            relevant_memory_enabled = self.agent.feature_enabled("relevant_memory")
-            context_reduction_enabled = self.agent.feature_enabled("context_reduction")
-        section_texts = {
-            "prefix": str(getattr(self.agent, "prefix", "")),
-            RECOVERY_CONTEXT_SECTION: "",
-            "memory": "Memory:\n- disabled" if not memory_enabled else str(self.agent.memory_text()),
-            "history": "",
-            CURRENT_REQUEST_SECTION: f"Current user request:\n{user_message}",
-        }
-        protected_parts = []
-        if hasattr(self.agent, "render_checkpoint_text"):
-            checkpoint_text = str(self.agent.render_checkpoint_text() or "").strip()
-            if checkpoint_text:
-                protected_parts.append(checkpoint_text)
-        if hasattr(self.agent, "render_recovery_text"):
-            recovery_text = str(self.agent.render_recovery_text() or "").strip()
-            if recovery_text:
-                protected_parts.append(recovery_text)
-        section_texts[RECOVERY_CONTEXT_SECTION] = "\n\n".join(protected_parts)
-        protected_chars = len(section_texts[RECOVERY_CONTEXT_SECTION]) + len(section_texts[CURRENT_REQUEST_SECTION])
-        if protected_chars > self.total_budget:
-            raise ProtectedContextOverflow(
-                f"protected_context_overflow: {protected_chars} protected chars exceed budget {self.total_budget}"
-            )
-        selected_notes = []
-        if memory_enabled and relevant_memory_enabled and hasattr(self.agent, "memory") and hasattr(self.agent.memory, "retrieval_candidates"):
-            selected_notes = self.agent.memory.retrieval_candidates(user_message, limit=RELEVANT_MEMORY_LIMIT)
-
-        if not context_reduction_enabled:
-            rendered = self._render_sections_without_reduction(section_texts, selected_notes=selected_notes)
-            prompt = self._assemble_prompt(rendered)
-            metadata = self._metadata(
-                prompt=prompt,
-                rendered=rendered,
-                budgets={section: render.budget for section, render in rendered.items() if section != CURRENT_REQUEST_SECTION},
-                reduction_log=[],
-                selected_notes=selected_notes,
-                user_message=user_message,
-                section_texts=section_texts,
-            )
-            return prompt, metadata
-
-        budgets = dict(self.section_budgets)
-        rendered = self._render_sections(section_texts, budgets, selected_notes=selected_notes)
-        prompt = self._assemble_prompt(rendered)
-        reduction_log = []
-
-        # 如果 prompt 超预算，就按固定顺序不断压缩。
-        # 这里的顺序体现了平台偏好：
-        # 先牺牲 relevant_memory，再牺牲 history，然后才动 memory 和 prefix。
-        # 最新用户请求永远不裁剪，因为那是本轮最重要的输入。
-        while len(prompt) > self.total_budget:
-            overflow = len(prompt) - self.total_budget
-            reduced = False
-            for section in self.reduction_order:
-                floor = int(self.section_floors.get(section, 0))
-                current_budget = int(budgets.get(section, 0))
-                if current_budget <= floor:
-                    continue
-                new_budget = max(floor, current_budget - overflow)
-                if new_budget >= current_budget:
-                    continue
-                reduction_log.append(
-                    {
-                        "section": section,
-                        "before_chars": current_budget,
-                        "after_chars": new_budget,
-                        "overflow_chars": overflow,
-                    }
-                )
-                budgets[section] = new_budget
-                rendered = self._render_sections(section_texts, budgets, selected_notes=selected_notes)
-                prompt = self._assemble_prompt(rendered)
-                reduced = True
-                break
-            if not reduced:
-                break
-
-        metadata = self._metadata(
-            prompt=prompt,
-            rendered=rendered,
-            budgets=budgets,
-            reduction_log=reduction_log,
-            selected_notes=selected_notes,
-            user_message=user_message,
-            section_texts=section_texts,
-        )
-
-
-        return prompt, metadata
-
-    def _render_sections_without_reduction(self, section_texts, selected_notes=None):
-        selected_notes = selected_notes or []
-        relevant_lines = ["Relevant memory:"]
-        if selected_notes:
-            relevant_lines.extend(f"- {note['text']}" for note in selected_notes)
-        else:
-            relevant_lines.append("- none")
-        relevant_raw = "\n".join(relevant_lines)
-        history = list(getattr(self.agent, "session", {}).get("history", []))
-        history_raw = self._raw_history_text(history)
-        return {
-            "prefix": SectionRender(raw=section_texts["prefix"], budget=len(section_texts["prefix"]), rendered=section_texts["prefix"], details={}),
-            RECOVERY_CONTEXT_SECTION: SectionRender(
-                raw=section_texts[RECOVERY_CONTEXT_SECTION],
-                budget=0,
-                rendered=section_texts[RECOVERY_CONTEXT_SECTION],
-                details={"protected": True},
-            ),
-            "memory": SectionRender(raw=section_texts["memory"], budget=len(section_texts["memory"]), rendered=section_texts["memory"], details={}),
-            "relevant_memory": SectionRender(
-                raw=relevant_raw,
-                budget=len(relevant_raw),
-                rendered=relevant_raw,
-                details={
-                    "selected_notes": [note["text"] for note in selected_notes],
-                    "rendered_notes": [note["text"] for note in selected_notes],
-                    "selected_count": len(selected_notes),
-                    "rendered_count": len(selected_notes),
-                    "note_budget": 0,
-                },
-            ),
-            "history": SectionRender(raw=history_raw, budget=len(history_raw), rendered=history_raw, details={"rendered_entries": []}),
-            CURRENT_REQUEST_SECTION: SectionRender(
-                raw=section_texts[CURRENT_REQUEST_SECTION],
-                budget=0,
-                rendered=section_texts[CURRENT_REQUEST_SECTION],
-                details={},
-            ),
-        }
-
-    def _compute_section_floors(self):
-        floors = {
-            section: max(20, int(budget) // 4)
-            for section, budget in self.section_budgets.items()
-        }
-        floors.update(self._section_floor_overrides)
-        return floors
-
-    def _render_sections(self, section_texts, budgets, selected_notes=None):
-        rendered = {}
-        for section in SECTION_ORDER:
-            budget = budgets.get(section)
-            if section == CURRENT_REQUEST_SECTION:
-                raw = section_texts[section]
-                rendered[section] = SectionRender(raw=raw, budget=0, rendered=raw, details={})
-            elif section == RECOVERY_CONTEXT_SECTION:
-                raw = section_texts[section]
-                rendered[section] = SectionRender(raw=raw, budget=0, rendered=raw, details={"protected": True})
-            elif section == "relevant_memory":
-                rendered[section] = self._render_relevant_memory(selected_notes or [], int(budget or 0))
-            elif section == "history":
-                rendered[section] = self._render_history_section(int(budget or 0))
-            else:
-                raw = section_texts[section]
-                rendered_text = _tail_clip(raw, int(budget)) if budget is not None else raw
-                rendered[section] = SectionRender(raw=raw, budget=int(budget) if budget is not None else 0, rendered=rendered_text, details={})
-        return rendered
-
-    def _render_relevant_memory(self, selected_notes, budget):
-        header = "Relevant memory:"
-        note_texts = [str(note.get("text", "")) for note in selected_notes if str(note.get("text", "")).strip()]
-        raw_lines = [header] + [f"- {text}" for text in note_texts]
-        raw = "\n".join(raw_lines) if note_texts else "\n".join([header, "- none"])
-        if not note_texts:
-            rendered = raw
-            return SectionRender(
-                raw=raw,
-                budget=budget,
-                rendered=rendered,
-                details={
-                    "selected_notes": [],
-                    "rendered_notes": [],
-                    "selected_count": 0,
-                    "rendered_count": 0,
-                    "note_budget": 0,
-                },
-            )
-
-        per_note_budget = self._per_note_budget(budget, len(note_texts), header)
-        rendered_notes = []
-        while True:
-            # 让每条 note 平分这一段的预算，避免一条超长笔记把其他笔记都挤掉。
-            rendered_notes = [_tail_clip(text, per_note_budget) for text in note_texts]
-            rendered = "\n".join([header] + [f"- {text}" for text in rendered_notes])
-            if len(rendered) <= budget or per_note_budget <= 1:
-                break
-            per_note_budget -= 1
-
-        if len(rendered) > budget and budget > 0:
-            rendered = _tail_clip(raw, budget)
-            rendered_notes = [rendered]
-
-        return SectionRender(
-            raw=raw,
-            budget=budget,
-            rendered=rendered,
-            details={
-                "selected_notes": note_texts,
-                "rendered_notes": rendered_notes,
-                "selected_count": len(note_texts),
-                "rendered_count": len(rendered_notes),
-                "note_budget": per_note_budget,
-            },
-        )
-
-    def _per_note_budget(self, budget, note_count, header):
-        if note_count <= 0:
-            return 0
-        overhead = len(header) + 3 * note_count
-        usable = max(0, budget - overhead)
-        return max(1, usable // note_count)
-
-    def _render_history_section(self, budget):
-        history = list(getattr(self.agent, "session", {}).get("history", []))
-        raw = self._raw_history_text(history)
-        if not history:
-            rendered = "Transcript:\n- empty"
-            return SectionRender(
-                raw=raw,
-                budget=budget,
-                rendered=rendered,
-                details={
-                    "rendered_entries": [],
-                    "older_entries_count": 0,
-                    "collapsed_duplicate_reads": 0,
-                    "reused_file_summary_count": 0,
-                    "summarized_tool_count": 0,
-                },
-            )
-
-        # 优先保留最近的历史，因为下一步决策通常最依赖刚刚发生的工具结果。
-        recent_window = 6
-        recent_start = max(0, len(history) - recent_window)
-        history_entries, history_details = self._compressed_history_entries(history, recent_start)
-        rendered_entries = []
-        for entry in reversed(history_entries):
-            recent = bool(entry.get("recent", False))
-            candidate_lines = list(entry.get("lines", []))
-            candidate_entries = candidate_lines + rendered_entries
-            candidate_rendered = "\n".join(["Transcript:", *candidate_entries])
-            if len(candidate_rendered) <= budget:
-                rendered_entries = candidate_entries
-                continue
-            if recent:
-                available = budget - len("Transcript:")
-                if rendered_entries:
-                    available -= sum(len(line) + 1 for line in rendered_entries)
-                available = max(20, available - 1)
-                candidate_lines = [_tail_clip(line, available) for line in candidate_lines]
-                candidate_entries = candidate_lines + rendered_entries
-                candidate_rendered = "\n".join(["Transcript:", *candidate_entries])
-                if len(candidate_rendered) <= budget:
-                    rendered_entries = candidate_entries
-            else:
-                smaller_lines = [_tail_clip(line, 20) for line in candidate_lines]
-                smaller_entries = smaller_lines + rendered_entries
-                smaller_rendered = "\n".join(["Transcript:", *smaller_entries])
-                if len(smaller_rendered) <= budget:
-                    rendered_entries = smaller_entries
-        rendered = "\n".join(["Transcript:", *rendered_entries])
-
-        if len(rendered) > budget and budget > 0:
-            rendered = _tail_clip(raw, budget)
-
-        return SectionRender(
-            raw=raw,
-            budget=budget,
-            rendered=rendered,
-            details={
-                "recent_window": recent_window,
-                "recent_start": recent_start,
-                "rendered_entries": rendered_entries,
-                **history_details,
-            },
-        )
-
-    def _compressed_history_entries(self, history, recent_start):
-        entries = []
-        seen_older_reads = set()
-        details = {
-            "older_entries_count": 0,
-            "collapsed_duplicate_reads": 0,
-            "reused_file_summary_count": 0,
-            "summarized_tool_count": 0,
-            "stale_tool_results_rejected": 0,
-        }
-
-        for index, item in enumerate(history):
-            recent = index >= recent_start
-            if self._history_read_is_stale(item):
-                details["stale_tool_results_rejected"] += 1
-                continue
-            if recent:
-                line_limit = 900
-                entries.append(
-                    {
-                        "recent": True,
-                        "lines": self._render_history_item(item, line_limit),
-                    }
-                )
-                continue
-
-            if item["role"] == "tool" and item["name"] == "read_file":
-                path = str(item["args"].get("path", "")).strip()
-                if path in seen_older_reads:
-                    details["collapsed_duplicate_reads"] += 1
-                    continue
-                seen_older_reads.add(path)
-                summary = self._reusable_file_summary(path)
-                if summary:
-                    entries.append({"recent": False, "lines": [f"{path} -> {summary}"]})
-                    details["older_entries_count"] += 1
-                    details["reused_file_summary_count"] += 1
-                    continue
-
-            if item["role"] == "tool":
-                summary_line = self._summarize_old_tool_item(item)
-                entries.append({"recent": False, "lines": [summary_line]})
-                details["older_entries_count"] += 1
-                details["summarized_tool_count"] += 1
-                continue
-
-            entries.append({"recent": False, "lines": self._render_history_item(item, 60)})
-
-        return entries, details
-
-    def _history_read_is_stale(self, item):
-        if item.get("role") != "tool" or item.get("name") != "read_file":
-            return False
-        metadata = dict(item.get("metadata", {}) or {})
-        expected = metadata.get("source_hash")
-        if not expected:
-            return False
-        path = metadata.get("source_path") or item.get("args", {}).get("path", "")
-        current = memorylib.file_freshness(path, getattr(self.agent, "root", None))
-        return expected != current
-
-    def _reusable_file_summary(self, path):
-        memory = getattr(self.agent, "memory", None)
-        if memory is None or not hasattr(memory, "to_dict"):
-            return ""
-        snapshot = memory.to_dict()
-        summary = snapshot.get("file_summaries", {}).get(str(path), {})
-        if not summary:
-            return ""
-        return str(summary.get("summary", "")).strip()
-
-    def _summarize_old_tool_item(self, item):
-        if item["name"] == "run_shell":
-            command = str(item["args"].get("command", "")).strip() or "shell"
-            lines = [line.strip() for line in str(item.get("content", "")).splitlines() if line.strip()]
-            summary = " | ".join(lines[:3]) if lines else "(empty)"
-            return f"{command} -> {summary}"
-        return self._render_history_item(item, 60)[0]
-
-    def _raw_history_text(self, history):
-        if not history:
-            return "Transcript:\n- empty"
-        lines = []
-        for item in history:
-            if self._history_read_is_stale(item):
-                continue
-            if item["role"] == "tool":
-                lines.append(f"[tool:{item['name']}] {json.dumps(item['args'], sort_keys=True)}")
-                lines.append(str(item["content"]))
-            else:
-                lines.append(f"[{item['role']}] {item['content']}")
-        return "\n".join(["Transcript:", *lines])
-
-    def _render_history_item(self, item, line_limit):
-        if item["role"] == "tool":
-            prefix = f"[tool:{item['name']}] {json.dumps(item['args'], sort_keys=True)}"
-            content = _tail_clip(item["content"], max(20, line_limit))
-            return [prefix, content]
-        return [f"[{item['role']}] {_tail_clip(item['content'], line_limit)}"]
-
-    def _assemble_prompt(self, rendered):
-        # 顺序是刻意设计的：稳定规则放前面，最新请求放最后。
-        return "\n\n".join(
-            rendered[section].rendered
-            for section in SECTION_ORDER
-            if rendered[section].rendered
-        ).strip()
-
-    def _metadata(self, prompt, rendered, budgets, reduction_log, selected_notes, user_message, section_texts):
-        section_metadata = {}
-        for section in SECTION_ORDER[:-1]:
-            section_metadata[section] = {
-                "raw_chars": rendered[section].raw_chars,
-                "budget_chars": None if section == RECOVERY_CONTEXT_SECTION else int(budgets.get(section, 0)),
-                "rendered_chars": rendered[section].rendered_chars,
-            }
-        section_metadata[CURRENT_REQUEST_SECTION] = {
-            "raw_chars": len(section_texts[CURRENT_REQUEST_SECTION]),
-            "budget_chars": None,
-            "rendered_chars": len(rendered[CURRENT_REQUEST_SECTION].rendered),
-        }
-        return {
-            "prompt_chars": len(prompt),
-            "prompt_budget_chars": self.total_budget,
-            "prompt_over_budget": len(prompt) > self.total_budget,
-            "section_order": list(SECTION_ORDER),
-            "section_budgets": {
-                section: (None if section in {CURRENT_REQUEST_SECTION, RECOVERY_CONTEXT_SECTION} else int(budgets.get(section, 0)))
-                for section in SECTION_ORDER
-            },
-            "sections": section_metadata,
-            "budget_reductions": reduction_log,
-            "reduction_order": list(self.reduction_order),
-            "relevant_memory": {
-                "limit": RELEVANT_MEMORY_LIMIT,
-                "selected_count": len(selected_notes),
-                "selected_notes": [note["text"] for note in selected_notes],
-                "selected_sources": [str(note.get("source", "")).strip() for note in selected_notes],
-                "selected_kinds": [str(note.get("kind", "episodic")).strip() or "episodic" for note in selected_notes],
-                "selected_durable_count": sum(
-                    1 for note in selected_notes if (str(note.get("kind", "episodic")).strip() or "episodic") == "durable"
-                ),
-                "raw_chars": rendered["relevant_memory"].raw_chars,
-                "rendered_chars": rendered["relevant_memory"].rendered_chars,
-                "rendered_notes": list(rendered["relevant_memory"].details.get("rendered_notes", [])),
-                "rendered_count": int(rendered["relevant_memory"].details.get("rendered_count", 0)),
-            },
-            "history": {
-                "raw_chars": rendered["history"].raw_chars,
-                "rendered_chars": rendered["history"].rendered_chars,
-                "older_entries_count": int(rendered["history"].details.get("older_entries_count", 0)),
-                "collapsed_duplicate_reads": int(rendered["history"].details.get("collapsed_duplicate_reads", 0)),
-                "reused_file_summary_count": int(rendered["history"].details.get("reused_file_summary_count", 0)),
-                "summarized_tool_count": int(rendered["history"].details.get("summarized_tool_count", 0)),
-                "stale_tool_results_rejected": int(rendered["history"].details.get("stale_tool_results_rejected", 0)),
-            },
-            "current_request": {
-                "text": user_message,
-                "raw_chars": len(user_message),
-                "rendered_chars": len(user_message),
-                "section_chars": len(rendered[CURRENT_REQUEST_SECTION].rendered),
-            },
-            "context_blocks": self._context_blocks(rendered),
-            "protected_sections": [RECOVERY_CONTEXT_SECTION, CURRENT_REQUEST_SECTION],
-            "stale_rejected_paths": list(getattr(self.agent, "resume_state", {}).get("stale_paths", [])),
-            "token_estimate": max(1, (len(prompt) + 3) // 4),
-            "token_estimate_method": "chars_div_4",
-        }
-
-    def _context_blocks(self, rendered):
-        blocks = []
-        stale_paths = list(getattr(self.agent, "resume_state", {}).get("stale_paths", []))
-        for section in SECTION_ORDER:
-            item = rendered[section]
-            protected = section in {RECOVERY_CONTEXT_SECTION, CURRENT_REQUEST_SECTION}
-            if not item.raw and not item.rendered:
-                decision = "drop"
-                reason = "empty section"
-            elif item.raw == item.rendered:
-                decision = "keep"
-                reason = "protected section" if protected else "within section budget"
-            else:
-                decision = "summarize"
-                reason = "section exceeded its assigned budget"
-            blocks.append(
-                {
-                    "block_id": f"context:{section}",
-                    "kind": section,
-                    "source": "runtime" if protected else section,
-                    "source_hash": "sha256:" + hashlib.sha256(item.raw.encode("utf-8")).hexdigest(),
-                    "priority": "protected" if protected else "normal",
-                    "protected": protected,
-                    "raw_chars": item.raw_chars,
-                    "rendered_chars": item.rendered_chars,
-                    "decision": decision,
-                    "decision_reason": reason,
-                    "stale_rejected_paths": stale_paths if section in {"memory", "relevant_memory", "history"} else [],
-                }
-            )
-        return blocks
+# Share the module object so old import paths and patches reach the live implementation.
+sys.modules[__name__] = _implementation
````

## `page/core/__init__.py` · 新增

[查看文件](../../page/core/__init__.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/__init__.py
@@ -0,0 +1 @@
+"""Core for the Page runtime."""
````

## `page/core/agent_loop.py` · 新增

[查看文件](../../page/core/agent_loop.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/agent_loop.py
@@ -0,0 +1,384 @@
+"""Agent control loop extracted from the runtime facade."""
+
+from functools import partial
+import time
+
+from .recovery.checkpoint import CHECKPOINT_NONE_STATUS, CHECKPOINT_PARTIAL_STALE_STATUS, CHECKPOINT_WORKSPACE_MISMATCH_STATUS
+from .context.manager import ProtectedContextOverflow
+from .providers.tool_calling import ModelResponse
+from .task_state import TaskState
+from .workspace import clip, now
+
+
+class AgentLoop:
+    def __init__(self, agent):
+        self.agent = agent
+
+    def run(self, user_message):
+        agent = self.agent
+        trace_detail = agent.trace_detail
+        run_started_at = time.monotonic()
+        agent.memory.set_task_summary(user_message)
+        agent.record({"role": "user", "content": user_message, "created_at": now()})
+
+        task_state = TaskState.create(run_id=agent.new_run_id(), task_id=agent.new_task_id(), user_request=user_message)
+        task_state.resume_status = agent.resume_state.get("status", CHECKPOINT_NONE_STATUS)
+        agent.current_task_state = task_state
+        agent.current_run_dir = agent.run_store.start_run(task_state)
+        agent.emit_trace(
+            task_state,
+            "run_started",
+            {
+                "task_id": task_state.task_id,
+                "user_request": user_message if trace_detail else clip(user_message, 300),
+                **({"full_request": True} if trace_detail else {}),
+            },
+        )
+        agent.emit_trace(
+            task_state,
+            "recovery_reconciled",
+            dict(getattr(agent, "recovery_decision", {}) or {}),
+        )
+
+        tool_steps = 0
+        attempts = 0
+        max_attempts = max(agent.max_steps * 3, agent.max_steps + 4)
+        finalization_attempted = False
+
+        # 这是 agent 的主循环，可以按“感知 -> 决策 -> 行动 -> 记录”来理解：
+        # 1. 感知：重新组 prompt，把当前状态整理给模型看
+        # 2. 决策：让模型返回一个工具调用，或一个最终答案
+        # 3. 行动：如果是工具调用，就执行工具
+        # 4. 记录：把结果写回 history / task_state / trace / memory
+        # 然后进入下一轮，直到停机条件满足
+        # max_steps is the tool budget, not the answer budget.  After the last
+        # tool result, give the model one synthesis-only turn so useful evidence
+        # is not discarded just because every tool slot was used.
+        while attempts < max_attempts and (tool_steps < agent.max_steps or not finalization_attempted):
+            finalizing = tool_steps >= agent.max_steps
+            if finalizing:
+                finalization_attempted = True
+            attempts += 1
+            task_state.record_attempt()
+            agent.run_store.write_task_state(task_state)
+            prompt_started_at = time.monotonic()
+            try:
+                prompt, prompt_metadata = agent._build_prompt_and_metadata(user_message)
+                if finalizing:
+                    final_format = (
+                        "as normal text"
+                        if agent.tool_protocol == "native"
+                        else "wrapped in <final>...</final>"
+                    )
+                    prompt += (
+                        "\n\nFINALIZATION PHASE:\n"
+                        "The tool-call budget is exhausted. Do not request or call another tool. "
+                        "Return the best answer supported by the evidence already collected, "
+                        f"{final_format}. If something is missing, state the blocking fact and "
+                        "the next concrete action instead of attempting another tool call."
+                    )
+                    prompt_metadata["finalization_only"] = True
+                    agent.emit_trace(
+                        task_state,
+                        "finalization_requested",
+                        {
+                            "attempts": task_state.attempts,
+                            "tool_steps": task_state.tool_steps,
+                        },
+                    )
+            except ProtectedContextOverflow as exc:
+                final = "Stopped because protected context exceeds the configured prompt budget."
+                task_state.stop_context_overflow(final)
+                agent.run_store.write_task_state(task_state)
+                agent.emit_trace(
+                    task_state,
+                    "context_failed",
+                    {"error_code": "protected_context_overflow", "error": str(exc)},
+                )
+                checkpoint = agent.create_checkpoint(task_state, user_message, trigger="protected_context_overflow")
+                agent.emit_trace(
+                    task_state,
+                    "checkpoint_created",
+                    {"checkpoint_id": checkpoint["checkpoint_id"], "trigger": "protected_context_overflow"},
+                )
+                agent.emit_trace(
+                    task_state,
+                    "run_finished",
+                    {
+                        "status": task_state.status,
+                        "stop_reason": task_state.stop_reason,
+                        "final_answer": final,
+                        "run_duration_ms": int((time.monotonic() - run_started_at) * 1000),
+                    },
+                )
+                agent.run_store.write_report(task_state, agent.redact_artifact(agent.build_report(task_state)))
+                return final
+            agent.emit_trace(
+                task_state,
+                "prompt_built",
+                {
+                    "prompt_metadata": prompt_metadata,
+                    "duration_ms": int((time.monotonic() - prompt_started_at) * 1000),
+                },
+            )
+            if trace_detail:
+                # 原生工具续接可能只发送工具结果，本地拼接文本与实际请求体分开记录。
+                agent.emit_trace(task_state, "prompt_rendered", {
+                    "attempts": task_state.attempts,
+                    "tool_protocol": agent.tool_protocol,
+                    "section_order": prompt_metadata.get("section_order", []),
+                    "sections": prompt_metadata.get("sections", {}),
+                    "prompt": prompt,
+                    "finalization_only": finalizing,
+                })
+            if prompt_metadata.get("resume_status") == CHECKPOINT_PARTIAL_STALE_STATUS:
+                checkpoint = agent.create_checkpoint(task_state, user_message, trigger="freshness_mismatch")
+                agent.run_store.write_task_state(task_state)
+                agent.emit_trace(
+                    task_state,
+                    "checkpoint_created",
+                    {
+                        "checkpoint_id": checkpoint["checkpoint_id"],
+                        "trigger": "freshness_mismatch",
+                    },
+                )
+            elif prompt_metadata.get("resume_status") == CHECKPOINT_WORKSPACE_MISMATCH_STATUS:
+                agent.emit_trace(
+                    task_state,
+                    "runtime_identity_mismatch",
+                    {
+                        "fields": list(prompt_metadata.get("runtime_identity_mismatch_fields", [])),
+                    },
+                )
+                checkpoint = agent.create_checkpoint(task_state, user_message, trigger="workspace_mismatch")
+                agent.run_store.write_task_state(task_state)
+                agent.emit_trace(
+                    task_state,
+                    "checkpoint_created",
+                    {
+                        "checkpoint_id": checkpoint["checkpoint_id"],
+                        "trigger": "workspace_mismatch",
+                    },
+                )
+            if prompt_metadata.get("budget_reductions"):
+                checkpoint = agent.create_checkpoint(task_state, user_message, trigger="context_reduction")
+                agent.run_store.write_task_state(task_state)
+                agent.emit_trace(
+                    task_state,
+                    "checkpoint_created",
+                    {
+                        "checkpoint_id": checkpoint["checkpoint_id"],
+                        "trigger": "context_reduction",
+                    },
+                )
+            agent.emit_trace(
+                task_state,
+                "model_requested",
+                {
+                    "attempts": task_state.attempts,
+                    "tool_steps": task_state.tool_steps,
+                    "prompt_cache_key": prompt_metadata.get("prompt_cache_key"),
+                },
+            )
+            prompt_cache_key = None
+            prompt_cache_retention = None
+            if getattr(agent.model_client, "supports_prompt_cache", False):
+                # 只有后端明确支持时，才把稳定前缀的 hash 作为 cache key 发出去。
+                prompt_cache_key = prompt_metadata.get("prompt_cache_key")
+                prompt_cache_retention = "in_memory"
+            model_started_at = time.monotonic()
+            try:
+                model_kwargs = agent.model_request_kwargs()
+                # 按调用绑定 run，子 Agent 共享客户端时也不会写错日志文件。
+                if trace_detail and getattr(agent.model_client, "supports_http_trace", False):
+                    model_kwargs["trace_callback"] = partial(agent.emit_trace, task_state)
+                raw = agent.model_client.complete(
+                    prompt,
+                    agent.max_new_tokens,
+                    prompt_cache_key=prompt_cache_key,
+                    prompt_cache_retention=prompt_cache_retention,
+                    **model_kwargs,
+                )
+            except Exception as exc:
+                final = f"Stopped because the model request failed: {type(exc).__name__}."
+                task_state.stop_model_error(final)
+                agent.run_store.write_task_state(task_state)
+                agent.emit_trace(
+                    task_state,
+                    "model_failed",
+                    {
+                        "error_type": type(exc).__name__,
+                        "error": agent.redact_text(str(exc)),
+                        "duration_ms": int((time.monotonic() - model_started_at) * 1000),
+                    },
+                )
+                checkpoint = agent.create_checkpoint(task_state, user_message, trigger="model_error")
+                agent.emit_trace(
+                    task_state,
+                    "checkpoint_created",
+                    {"checkpoint_id": checkpoint["checkpoint_id"], "trigger": "model_error"},
+                )
+                agent.emit_trace(
+                    task_state,
+                    "run_finished",
+                    {
+                        "status": task_state.status,
+                        "stop_reason": task_state.stop_reason,
+                        "final_answer": final,
+                        "run_duration_ms": int((time.monotonic() - run_started_at) * 1000),
+                    },
+                )
+                agent.run_store.write_report(task_state, agent.redact_artifact(agent.build_report(task_state)))
+                return final
+            if trace_detail:
+                native_response = isinstance(raw, ModelResponse)
+                agent.emit_trace(task_state, "model_extracted", {
+                    "format": "native" if native_response else "text",
+                    "text": raw.text if native_response else str(raw),
+                    "tool_calls": [call.to_dict() for call in raw.tool_calls] if native_response else [],
+                })
+            agent.accept_model_response(raw)
+            completion_metadata = dict(getattr(agent.model_client, "last_completion_metadata", {}) or {})
+            response_metadata = dict(getattr(raw, "metadata", {}) or {})
+            completion_metadata.update(response_metadata)
+            if completion_metadata:
+                # 把后端返回的 usage/cache 统计并回 prompt_metadata，
+                # 方便统一写入 report 和 trace。
+                prompt_metadata.update(completion_metadata)
+            agent.last_completion_metadata = completion_metadata
+            agent.last_prompt_metadata = prompt_metadata
+            kind, payload = agent.parse_model_response(raw)
+            agent.emit_trace(
+                task_state,
+                "model_parsed",
+                {
+                    "kind": kind,
+                    "tool_name": payload.get("name", "") if kind == "tool" and isinstance(payload, dict) else "",
+                    "answer_preview": agent.redact_text(clip(payload, 120)) if kind == "final" else "",
+                    "completion_metadata": completion_metadata,
+                    "duration_ms": int((time.monotonic() - model_started_at) * 1000),
+                    **({"payload": payload} if trace_detail else {}),
+                },
+            )
+
+            if kind == "tool":
+                if finalizing:
+                    break
+                tool_steps += 1
+                name = payload.get("name", "")
+                args = payload.get("args", {})
+                call_id = str(payload.get("call_id", ""))
+                task_state.record_tool(name)
+                if trace_detail:
+                    agent.emit_trace(task_state, "tool_requested", {"name": name, "args": args, "call_id": call_id})
+                tool_started_at = time.monotonic()
+                tool_result = agent.execute_tool(name, args)
+                result = tool_result.content
+                agent.record(
+                    {
+                        "role": "tool",
+                        "name": name,
+                        "args": args,
+                        "content": result,
+                        "metadata": dict(tool_result.metadata or {}),
+                        "call_id": call_id,
+                        "created_at": now(),
+                    }
+                )
+                agent.record_native_tool_observation(
+                    call_id,
+                    name,
+                    result,
+                    is_error=tool_result.metadata.get("tool_status") != "ok",
+                )
+                agent.run_store.write_task_state(task_state)
+                agent.emit_trace(
+                    task_state,
+                    "tool_executed",
+                    {
+                        "name": name,
+                        "args": args,
+                        "result": result if trace_detail else clip(result, 500),
+                        "duration_ms": int((time.monotonic() - tool_started_at) * 1000),
+                        **({"verbose": True} if trace_detail else {}),
+                        **dict(tool_result.metadata or {}),
+                    },
+                )
+                checkpoint = agent.create_checkpoint(task_state, user_message, trigger="tool_executed")
+                agent.run_store.write_task_state(task_state)
+                agent.emit_trace(
+                    task_state,
+                    "checkpoint_created",
+                    {
+                        "checkpoint_id": checkpoint["checkpoint_id"],
+                        "trigger": "tool_executed",
+                    },
+                )
+                continue
+
+            if kind == "retry":
+                agent.record({"role": "assistant", "content": payload, "created_at": now()})
+                agent.run_store.write_task_state(task_state)
+                if finalizing:
+                    break
+                continue
+
+            final = str(payload or "").strip()
+            agent.record({"role": "assistant", "content": final, "created_at": now()})
+            agent.clear_native_tool_state()
+            task_state.finish_success(final)
+            agent.promote_durable_memory(user_message, final)
+            checkpoint = agent.create_checkpoint(task_state, user_message, trigger="run_finished")
+            agent.run_store.write_task_state(task_state)
+            agent.emit_trace(
+                task_state,
+                "checkpoint_created",
+                {
+                    "checkpoint_id": checkpoint["checkpoint_id"],
+                    "trigger": "run_finished",
+                },
+            )
+            agent.maybe_inject_fault("after_checkpoint_before_final")
+            agent.emit_trace(
+                task_state,
+                "run_finished",
+                {
+                    "status": task_state.status,
+                    "stop_reason": task_state.stop_reason,
+                    "final_answer": final,
+                    "run_duration_ms": int((time.monotonic() - run_started_at) * 1000),
+                },
+            )
+            agent.run_store.write_report(task_state, agent.redact_artifact(agent.build_report(task_state)))
+            return final
+
+        if attempts >= max_attempts and tool_steps < agent.max_steps:
+            final = "Stopped after too many malformed model responses without a valid tool call or final answer."
+            task_state.stop_retry_limit(final)
+        else:
+            final = "Stopped after reaching the step limit without a final answer."
+            task_state.stop_step_limit(final)
+        agent.record({"role": "assistant", "content": final, "created_at": now()})
+        agent.promote_durable_memory(user_message, final)
+        agent.run_store.write_task_state(task_state)
+        checkpoint = agent.create_checkpoint(task_state, user_message, trigger=task_state.stop_reason or "run_stopped")
+        agent.emit_trace(
+            task_state,
+            "checkpoint_created",
+            {
+                "checkpoint_id": checkpoint["checkpoint_id"],
+                "trigger": task_state.stop_reason or "run_stopped",
+            },
+        )
+        agent.emit_trace(
+            task_state,
+            "run_finished",
+            {
+                "status": task_state.status,
+                "stop_reason": task_state.stop_reason,
+                "final_answer": final,
+                "run_duration_ms": int((time.monotonic() - run_started_at) * 1000),
+            },
+        )
+        agent.run_store.write_report(task_state, agent.redact_artifact(agent.build_report(task_state)))
+        return final
````

## `page/core/context/__init__.py` · 新增

[查看文件](../../page/core/context/__init__.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/context/__init__.py
@@ -0,0 +1 @@
+"""Context for the Page runtime."""
````

## `page/core/context/manager.py` · 新增

[查看文件](../../page/core/context/manager.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/context/manager.py
@@ -0,0 +1,590 @@
+"""Prompt 组装与上下文预算控制。
+
+这个模块负责决定：每一轮到底把多少 prefix、memory、相关笔记、历史
+以及当前用户请求送进模型。
+"""
+
+from __future__ import annotations
+
+import json
+import hashlib
+from dataclasses import dataclass
+
+from . import memory as memorylib
+
+
+DEFAULT_TOTAL_BUDGET = 12000
+DEFAULT_SECTION_BUDGETS = {
+    "prefix": 3600,
+    "memory": 1600,
+    "relevant_memory": 1200,
+    "history": 5200,
+}
+DEFAULT_SECTION_FLOORS = {
+    "prefix": 1200,
+    "memory": 400,
+    "relevant_memory": 300,
+    "history": 1500,
+}
+# 当 prompt 超预算时，会优先压缩这些 section。
+DEFAULT_REDUCTION_ORDER = ("relevant_memory", "history", "memory", "prefix")
+RECOVERY_CONTEXT_SECTION = "recovery_context"
+SECTION_ORDER = ("prefix", RECOVERY_CONTEXT_SECTION, "memory", "relevant_memory", "history", "current_request")
+CURRENT_REQUEST_SECTION = "current_request"
+RELEVANT_MEMORY_LIMIT = 3
+
+
+class ProtectedContextOverflow(ValueError):
+    pass
+
+
+def _tail_clip(text, limit):
+    text = str(text)
+    if limit <= 0:
+        return ""
+    if len(text) <= limit:
+        return text
+    if limit <= 3:
+        return text[:limit]
+    return text[: limit - 3] + "..."
+
+
+@dataclass
+class SectionRender:
+    raw: str
+    budget: int
+    rendered: str
+    details: dict | None = None
+
+    @property
+    def raw_chars(self):
+        return len(self.raw)
+
+    @property
+    def rendered_chars(self):
+        return len(self.rendered)
+
+
+class ContextManager:
+    def __init__(
+        self,
+        agent,
+        total_budget=DEFAULT_TOTAL_BUDGET,
+        section_budgets=None,
+        section_floors=None,
+        reduction_order=None,
+    ):
+        self.agent = agent
+        self.total_budget = int(total_budget)
+        self.section_budgets = dict(DEFAULT_SECTION_BUDGETS)
+        if section_budgets:
+            self.section_budgets.update({str(key): int(value) for key, value in section_budgets.items()})
+        self._section_floor_overrides = {str(key): int(value) for key, value in (section_floors or {}).items()}
+        self.section_floors = self._compute_section_floors()
+        self.reduction_order = tuple(reduction_order or DEFAULT_REDUCTION_ORDER)
+
+    def build(self, user_message):
+        """按预算组装一轮完整 prompt。
+
+        为什么存在：
+        仅靠用户这一轮输入，模型并不知道当前仓库状态、会话里已经读过什么、
+        哪些旧信息还值得继续参考。这个函数负责把“稳定基线 + 工作记忆 +
+        相关笔记 + 历史 + 当前请求”拼成真正发给模型的 prompt。
+
+        输入 / 输出：
+        - 输入：`user_message`，也就是用户当前这一轮的新请求。
+        - 输出：`(prompt, metadata)`。
+          `prompt` 是最终发送给模型的文本；
+          `metadata` 记录了每个 section 的原始长度、裁剪后的长度、是否触发了
+          预算收缩等信息，后续会进入 trace/report，便于解释这轮 prompt
+          是怎么被拼出来的。
+
+        在 agent 链路里的位置：
+        它位于 `Pico.ask()` 的每轮模型调用之前，是“真正发请求给模型”
+        的最后一道组装工序。`WorkspaceContext` 提供稳定前缀，`LayeredMemory`
+        提供工作记忆，这个函数则把它们和当前请求合成一份可控大小的 prompt。
+        """
+        user_message = str(user_message)
+        self.section_floors = self._compute_section_floors()
+        memory_enabled = True
+        relevant_memory_enabled = True
+        context_reduction_enabled = True
+        if hasattr(self.agent, "feature_enabled"):
+            memory_enabled = self.agent.feature_enabled("memory")
+            relevant_memory_enabled = self.agent.feature_enabled("relevant_memory")
+            context_reduction_enabled = self.agent.feature_enabled("context_reduction")
+        section_texts = {
+            "prefix": str(getattr(self.agent, "prefix", "")),
+            RECOVERY_CONTEXT_SECTION: "",
+            "memory": "Memory:\n- disabled" if not memory_enabled else str(self.agent.memory_text()),
+            "history": "",
+            CURRENT_REQUEST_SECTION: f"Current user request:\n{user_message}",
+        }
+        protected_parts = []
+        if hasattr(self.agent, "render_checkpoint_text"):
+            checkpoint_text = str(self.agent.render_checkpoint_text() or "").strip()
+            if checkpoint_text:
+                protected_parts.append(checkpoint_text)
+        if hasattr(self.agent, "render_recovery_text"):
+            recovery_text = str(self.agent.render_recovery_text() or "").strip()
+            if recovery_text:
+                protected_parts.append(recovery_text)
+        section_texts[RECOVERY_CONTEXT_SECTION] = "\n\n".join(protected_parts)
+        protected_chars = len(section_texts[RECOVERY_CONTEXT_SECTION]) + len(section_texts[CURRENT_REQUEST_SECTION])
+        if protected_chars > self.total_budget:
+            raise ProtectedContextOverflow(
+                f"protected_context_overflow: {protected_chars} protected chars exceed budget {self.total_budget}"
+            )
+        selected_notes = []
+        if memory_enabled and relevant_memory_enabled and hasattr(self.agent, "memory") and hasattr(self.agent.memory, "retrieval_candidates"):
+            selected_notes = self.agent.memory.retrieval_candidates(user_message, limit=RELEVANT_MEMORY_LIMIT)
+
+        if not context_reduction_enabled:
+            rendered = self._render_sections_without_reduction(section_texts, selected_notes=selected_notes)
+            prompt = self._assemble_prompt(rendered)
+            metadata = self._metadata(
+                prompt=prompt,
+                rendered=rendered,
+                budgets={section: render.budget for section, render in rendered.items() if section != CURRENT_REQUEST_SECTION},
+                reduction_log=[],
+                selected_notes=selected_notes,
+                user_message=user_message,
+                section_texts=section_texts,
+            )
+            return prompt, metadata
+
+        budgets = dict(self.section_budgets)
+        rendered = self._render_sections(section_texts, budgets, selected_notes=selected_notes)
+        prompt = self._assemble_prompt(rendered)
+        reduction_log = []
+
+        # 如果 prompt 超预算，就按固定顺序不断压缩。
+        # 这里的顺序体现了平台偏好：
+        # 先牺牲 relevant_memory，再牺牲 history，然后才动 memory 和 prefix。
+        # 最新用户请求永远不裁剪，因为那是本轮最重要的输入。
+        while len(prompt) > self.total_budget:
+            overflow = len(prompt) - self.total_budget
+            reduced = False
+            for section in self.reduction_order:
+                floor = int(self.section_floors.get(section, 0))
+                current_budget = int(budgets.get(section, 0))
+                if current_budget <= floor:
+                    continue
+                new_budget = max(floor, current_budget - overflow)
+                if new_budget >= current_budget:
+                    continue
+                reduction_log.append(
+                    {
+                        "section": section,
+                        "before_chars": current_budget,
+                        "after_chars": new_budget,
+                        "overflow_chars": overflow,
+                    }
+                )
+                budgets[section] = new_budget
+                rendered = self._render_sections(section_texts, budgets, selected_notes=selected_notes)
+                prompt = self._assemble_prompt(rendered)
+                reduced = True
+                break
+            if not reduced:
+                break
+
+        metadata = self._metadata(
+            prompt=prompt,
+            rendered=rendered,
+            budgets=budgets,
+            reduction_log=reduction_log,
+            selected_notes=selected_notes,
+            user_message=user_message,
+            section_texts=section_texts,
+        )
+
+
+        return prompt, metadata
+
+    def _render_sections_without_reduction(self, section_texts, selected_notes=None):
+        selected_notes = selected_notes or []
+        relevant_lines = ["Relevant memory:"]
+        if selected_notes:
+            relevant_lines.extend(f"- {note['text']}" for note in selected_notes)
+        else:
+            relevant_lines.append("- none")
+        relevant_raw = "\n".join(relevant_lines)
+        history = list(getattr(self.agent, "session", {}).get("history", []))
+        history_raw = self._raw_history_text(history)
+        return {
+            "prefix": SectionRender(raw=section_texts["prefix"], budget=len(section_texts["prefix"]), rendered=section_texts["prefix"], details={}),
+            RECOVERY_CONTEXT_SECTION: SectionRender(
+                raw=section_texts[RECOVERY_CONTEXT_SECTION],
+                budget=0,
+                rendered=section_texts[RECOVERY_CONTEXT_SECTION],
+                details={"protected": True},
+            ),
+            "memory": SectionRender(raw=section_texts["memory"], budget=len(section_texts["memory"]), rendered=section_texts["memory"], details={}),
+            "relevant_memory": SectionRender(
+                raw=relevant_raw,
+                budget=len(relevant_raw),
+                rendered=relevant_raw,
+                details={
+                    "selected_notes": [note["text"] for note in selected_notes],
+                    "rendered_notes": [note["text"] for note in selected_notes],
+                    "selected_count": len(selected_notes),
+                    "rendered_count": len(selected_notes),
+                    "note_budget": 0,
+                },
+            ),
+            "history": SectionRender(raw=history_raw, budget=len(history_raw), rendered=history_raw, details={"rendered_entries": []}),
+            CURRENT_REQUEST_SECTION: SectionRender(
+                raw=section_texts[CURRENT_REQUEST_SECTION],
+                budget=0,
+                rendered=section_texts[CURRENT_REQUEST_SECTION],
+                details={},
+            ),
+        }
+
+    def _compute_section_floors(self):
+        floors = {
+            section: max(20, int(budget) // 4)
+            for section, budget in self.section_budgets.items()
+        }
+        floors.update(self._section_floor_overrides)
+        return floors
+
+    def _render_sections(self, section_texts, budgets, selected_notes=None):
+        rendered = {}
+        for section in SECTION_ORDER:
+            budget = budgets.get(section)
+            if section == CURRENT_REQUEST_SECTION:
+                raw = section_texts[section]
+                rendered[section] = SectionRender(raw=raw, budget=0, rendered=raw, details={})
+            elif section == RECOVERY_CONTEXT_SECTION:
+                raw = section_texts[section]
+                rendered[section] = SectionRender(raw=raw, budget=0, rendered=raw, details={"protected": True})
+            elif section == "relevant_memory":
+                rendered[section] = self._render_relevant_memory(selected_notes or [], int(budget or 0))
+            elif section == "history":
+                rendered[section] = self._render_history_section(int(budget or 0))
+            else:
+                raw = section_texts[section]
+                rendered_text = _tail_clip(raw, int(budget)) if budget is not None else raw
+                rendered[section] = SectionRender(raw=raw, budget=int(budget) if budget is not None else 0, rendered=rendered_text, details={})
+        return rendered
+
+    def _render_relevant_memory(self, selected_notes, budget):
+        header = "Relevant memory:"
+        note_texts = [str(note.get("text", "")) for note in selected_notes if str(note.get("text", "")).strip()]
+        raw_lines = [header] + [f"- {text}" for text in note_texts]
+        raw = "\n".join(raw_lines) if note_texts else "\n".join([header, "- none"])
+        if not note_texts:
+            rendered = raw
+            return SectionRender(
+                raw=raw,
+                budget=budget,
+                rendered=rendered,
+                details={
+                    "selected_notes": [],
+                    "rendered_notes": [],
+                    "selected_count": 0,
+                    "rendered_count": 0,
+                    "note_budget": 0,
+                },
+            )
+
+        per_note_budget = self._per_note_budget(budget, len(note_texts), header)
+        rendered_notes = []
+        while True:
+            # 让每条 note 平分这一段的预算，避免一条超长笔记把其他笔记都挤掉。
+            rendered_notes = [_tail_clip(text, per_note_budget) for text in note_texts]
+            rendered = "\n".join([header] + [f"- {text}" for text in rendered_notes])
+            if len(rendered) <= budget or per_note_budget <= 1:
+                break
+            per_note_budget -= 1
+
+        if len(rendered) > budget and budget > 0:
+            rendered = _tail_clip(raw, budget)
+            rendered_notes = [rendered]
+
+        return SectionRender(
+            raw=raw,
+            budget=budget,
+            rendered=rendered,
+            details={
+                "selected_notes": note_texts,
+                "rendered_notes": rendered_notes,
+                "selected_count": len(note_texts),
+                "rendered_count": len(rendered_notes),
+                "note_budget": per_note_budget,
+            },
+        )
+
+    def _per_note_budget(self, budget, note_count, header):
+        if note_count <= 0:
+            return 0
+        overhead = len(header) + 3 * note_count
+        usable = max(0, budget - overhead)
+        return max(1, usable // note_count)
+
+    def _render_history_section(self, budget):
+        history = list(getattr(self.agent, "session", {}).get("history", []))
+        raw = self._raw_history_text(history)
+        if not history:
+            rendered = "Transcript:\n- empty"
+            return SectionRender(
+                raw=raw,
+                budget=budget,
+                rendered=rendered,
+                details={
+                    "rendered_entries": [],
+                    "older_entries_count": 0,
+                    "collapsed_duplicate_reads": 0,
+                    "reused_file_summary_count": 0,
+                    "summarized_tool_count": 0,
+                },
+            )
+
+        # 优先保留最近的历史，因为下一步决策通常最依赖刚刚发生的工具结果。
+        recent_window = 6
+        recent_start = max(0, len(history) - recent_window)
+        history_entries, history_details = self._compressed_history_entries(history, recent_start)
+        rendered_entries = []
+        for entry in reversed(history_entries):
+            recent = bool(entry.get("recent", False))
+            candidate_lines = list(entry.get("lines", []))
+            candidate_entries = candidate_lines + rendered_entries
+            candidate_rendered = "\n".join(["Transcript:", *candidate_entries])
+            if len(candidate_rendered) <= budget:
+                rendered_entries = candidate_entries
+                continue
+            if recent:
+                available = budget - len("Transcript:")
+                if rendered_entries:
+                    available -= sum(len(line) + 1 for line in rendered_entries)
+                available = max(20, available - 1)
+                candidate_lines = [_tail_clip(line, available) for line in candidate_lines]
+                candidate_entries = candidate_lines + rendered_entries
+                candidate_rendered = "\n".join(["Transcript:", *candidate_entries])
+                if len(candidate_rendered) <= budget:
+                    rendered_entries = candidate_entries
+            else:
+                smaller_lines = [_tail_clip(line, 20) for line in candidate_lines]
+                smaller_entries = smaller_lines + rendered_entries
+                smaller_rendered = "\n".join(["Transcript:", *smaller_entries])
+                if len(smaller_rendered) <= budget:
+                    rendered_entries = smaller_entries
+        rendered = "\n".join(["Transcript:", *rendered_entries])
+
+        if len(rendered) > budget and budget > 0:
+            rendered = _tail_clip(raw, budget)
+
+        return SectionRender(
+            raw=raw,
+            budget=budget,
+            rendered=rendered,
+            details={
+                "recent_window": recent_window,
+                "recent_start": recent_start,
+                "rendered_entries": rendered_entries,
+                **history_details,
+            },
+        )
+
+    def _compressed_history_entries(self, history, recent_start):
+        entries = []
+        seen_older_reads = set()
+        details = {
+            "older_entries_count": 0,
+            "collapsed_duplicate_reads": 0,
+            "reused_file_summary_count": 0,
+            "summarized_tool_count": 0,
+            "stale_tool_results_rejected": 0,
+        }
+
+        for index, item in enumerate(history):
+            recent = index >= recent_start
+            if self._history_read_is_stale(item):
+                details["stale_tool_results_rejected"] += 1
+                continue
+            if recent:
+                line_limit = 900
+                entries.append(
+                    {
+                        "recent": True,
+                        "lines": self._render_history_item(item, line_limit),
+                    }
+                )
+                continue
+
+            if item["role"] == "tool" and item["name"] == "read_file":
+                path = str(item["args"].get("path", "")).strip()
+                if path in seen_older_reads:
+                    details["collapsed_duplicate_reads"] += 1
+                    continue
+                seen_older_reads.add(path)
+                summary = self._reusable_file_summary(path)
+                if summary:
+                    entries.append({"recent": False, "lines": [f"{path} -> {summary}"]})
+                    details["older_entries_count"] += 1
+                    details["reused_file_summary_count"] += 1
+                    continue
+
+            if item["role"] == "tool":
+                summary_line = self._summarize_old_tool_item(item)
+                entries.append({"recent": False, "lines": [summary_line]})
+                details["older_entries_count"] += 1
+                details["summarized_tool_count"] += 1
+                continue
+
+            entries.append({"recent": False, "lines": self._render_history_item(item, 60)})
+
+        return entries, details
+
+    def _history_read_is_stale(self, item):
+        if item.get("role") != "tool" or item.get("name") != "read_file":
+            return False
+        metadata = dict(item.get("metadata", {}) or {})
+        expected = metadata.get("source_hash")
+        if not expected:
+            return False
+        path = metadata.get("source_path") or item.get("args", {}).get("path", "")
+        current = memorylib.file_freshness(path, getattr(self.agent, "root", None))
+        return expected != current
+
+    def _reusable_file_summary(self, path):
+        memory = getattr(self.agent, "memory", None)
+        if memory is None or not hasattr(memory, "to_dict"):
+            return ""
+        snapshot = memory.to_dict()
+        summary = snapshot.get("file_summaries", {}).get(str(path), {})
+        if not summary:
+            return ""
+        return str(summary.get("summary", "")).strip()
+
+    def _summarize_old_tool_item(self, item):
+        if item["name"] == "run_shell":
+            command = str(item["args"].get("command", "")).strip() or "shell"
+            lines = [line.strip() for line in str(item.get("content", "")).splitlines() if line.strip()]
+            summary = " | ".join(lines[:3]) if lines else "(empty)"
+            return f"{command} -> {summary}"
+        return self._render_history_item(item, 60)[0]
+
+    def _raw_history_text(self, history):
+        if not history:
+            return "Transcript:\n- empty"
+        lines = []
+        for item in history:
+            if self._history_read_is_stale(item):
+                continue
+            if item["role"] == "tool":
+                lines.append(f"[tool:{item['name']}] {json.dumps(item['args'], sort_keys=True)}")
+                lines.append(str(item["content"]))
+            else:
+                lines.append(f"[{item['role']}] {item['content']}")
+        return "\n".join(["Transcript:", *lines])
+
+    def _render_history_item(self, item, line_limit):
+        if item["role"] == "tool":
+            prefix = f"[tool:{item['name']}] {json.dumps(item['args'], sort_keys=True)}"
+            content = _tail_clip(item["content"], max(20, line_limit))
+            return [prefix, content]
+        return [f"[{item['role']}] {_tail_clip(item['content'], line_limit)}"]
+
+    def _assemble_prompt(self, rendered):
+        # 顺序是刻意设计的：稳定规则放前面，最新请求放最后。
+        return "\n\n".join(
+            rendered[section].rendered
+            for section in SECTION_ORDER
+            if rendered[section].rendered
+        ).strip()
+
+    def _metadata(self, prompt, rendered, budgets, reduction_log, selected_notes, user_message, section_texts):
+        section_metadata = {}
+        for section in SECTION_ORDER[:-1]:
+            section_metadata[section] = {
+                "raw_chars": rendered[section].raw_chars,
+                "budget_chars": None if section == RECOVERY_CONTEXT_SECTION else int(budgets.get(section, 0)),
+                "rendered_chars": rendered[section].rendered_chars,
+            }
+        section_metadata[CURRENT_REQUEST_SECTION] = {
+            "raw_chars": len(section_texts[CURRENT_REQUEST_SECTION]),
+            "budget_chars": None,
+            "rendered_chars": len(rendered[CURRENT_REQUEST_SECTION].rendered),
+        }
+        return {
+            "prompt_chars": len(prompt),
+            "prompt_budget_chars": self.total_budget,
+            "prompt_over_budget": len(prompt) > self.total_budget,
+            "section_order": list(SECTION_ORDER),
+            "section_budgets": {
+                section: (None if section in {CURRENT_REQUEST_SECTION, RECOVERY_CONTEXT_SECTION} else int(budgets.get(section, 0)))
+                for section in SECTION_ORDER
+            },
+            "sections": section_metadata,
+            "budget_reductions": reduction_log,
+            "reduction_order": list(self.reduction_order),
+            "relevant_memory": {
+                "limit": RELEVANT_MEMORY_LIMIT,
+                "selected_count": len(selected_notes),
+                "selected_notes": [note["text"] for note in selected_notes],
+                "selected_sources": [str(note.get("source", "")).strip() for note in selected_notes],
+                "selected_kinds": [str(note.get("kind", "episodic")).strip() or "episodic" for note in selected_notes],
+                "selected_durable_count": sum(
+                    1 for note in selected_notes if (str(note.get("kind", "episodic")).strip() or "episodic") == "durable"
+                ),
+                "raw_chars": rendered["relevant_memory"].raw_chars,
+                "rendered_chars": rendered["relevant_memory"].rendered_chars,
+                "rendered_notes": list(rendered["relevant_memory"].details.get("rendered_notes", [])),
+                "rendered_count": int(rendered["relevant_memory"].details.get("rendered_count", 0)),
+            },
+            "history": {
+                "raw_chars": rendered["history"].raw_chars,
+                "rendered_chars": rendered["history"].rendered_chars,
+                "older_entries_count": int(rendered["history"].details.get("older_entries_count", 0)),
+                "collapsed_duplicate_reads": int(rendered["history"].details.get("collapsed_duplicate_reads", 0)),
+                "reused_file_summary_count": int(rendered["history"].details.get("reused_file_summary_count", 0)),
+                "summarized_tool_count": int(rendered["history"].details.get("summarized_tool_count", 0)),
+                "stale_tool_results_rejected": int(rendered["history"].details.get("stale_tool_results_rejected", 0)),
+            },
+            "current_request": {
+                "text": user_message,
+                "raw_chars": len(user_message),
+                "rendered_chars": len(user_message),
+                "section_chars": len(rendered[CURRENT_REQUEST_SECTION].rendered),
+            },
+            "context_blocks": self._context_blocks(rendered),
+            "protected_sections": [RECOVERY_CONTEXT_SECTION, CURRENT_REQUEST_SECTION],
+            "stale_rejected_paths": list(getattr(self.agent, "resume_state", {}).get("stale_paths", [])),
+            "token_estimate": max(1, (len(prompt) + 3) // 4),
+            "token_estimate_method": "chars_div_4",
+        }
+
+    def _context_blocks(self, rendered):
+        blocks = []
+        stale_paths = list(getattr(self.agent, "resume_state", {}).get("stale_paths", []))
+        for section in SECTION_ORDER:
+            item = rendered[section]
+            protected = section in {RECOVERY_CONTEXT_SECTION, CURRENT_REQUEST_SECTION}
+            if not item.raw and not item.rendered:
+                decision = "drop"
+                reason = "empty section"
+            elif item.raw == item.rendered:
+                decision = "keep"
+                reason = "protected section" if protected else "within section budget"
+            else:
+                decision = "summarize"
+                reason = "section exceeded its assigned budget"
+            blocks.append(
+                {
+                    "block_id": f"context:{section}",
+                    "kind": section,
+                    "source": "runtime" if protected else section,
+                    "source_hash": "sha256:" + hashlib.sha256(item.raw.encode("utf-8")).hexdigest(),
+                    "priority": "protected" if protected else "normal",
+                    "protected": protected,
+                    "raw_chars": item.raw_chars,
+                    "rendered_chars": item.rendered_chars,
+                    "decision": decision,
+                    "decision_reason": reason,
+                    "stale_rejected_paths": stale_paths if section in {"memory", "relevant_memory", "history"} else [],
+                }
+            )
+        return blocks
````

## `page/core/context/memory.py` · 新增

[查看文件](../../page/core/context/memory.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/context/memory.py
@@ -0,0 +1,659 @@
+"""多步 agent 运行时使用的轻量工作记忆。
+
+session history 负责保存完整事件流；这个模块只保存更小的一层工作集：
+当前任务摘要、最近接触的文件、文件短摘要，以及少量跨轮笔记。
+这样下一轮 prompt 还能接上上一轮，但不会被整段历史塞满。
+"""
+
+import hashlib
+from datetime import datetime
+import re
+from pathlib import Path
+
+from ..workspace import clip, now
+
+WORKING_FILE_LIMIT = 8
+EPISODIC_NOTE_LIMIT = 12
+FILE_SUMMARY_LIMIT = 6
+
+DURABLE_TOPIC_DEFAULTS = {
+    "project-conventions": {
+        "title": "Project Conventions",
+        "summary": "Stable repository conventions.",
+        "tags": ["convention"],
+    },
+    "key-decisions": {
+        "title": "Key Decisions",
+        "summary": "Long-lived decisions and rationale anchors.",
+        "tags": ["decision"],
+    },
+    "dependency-facts": {
+        "title": "Dependency Facts",
+        "summary": "Stable dependency and environment facts.",
+        "tags": ["dependency"],
+    },
+    "user-preferences": {
+        "title": "User Preferences",
+        "summary": "Stable user preferences.",
+        "tags": ["preference"],
+    },
+}
+
+
+def default_memory_state():
+    # 用一个小而结构化的状态，而不是一大段自由文本摘要。
+    return {
+        "working": {
+            "task_summary": "",
+            "recent_files": [],
+        },
+        "episodic_notes": [],
+        "file_summaries": {},
+        "task": "",
+        "files": [],
+        "notes": [],
+        "next_note_index": 0,
+    }
+
+
+class DurableMemoryStore:
+    def __init__(self, root):
+        self.root = Path(root)
+        self.index_path = self.root / "MEMORY.md"
+        self.topics_dir = self.root / "topics"
+
+    def topic_slugs(self):
+        return [topic["topic"] for topic in self.load_index()]
+
+    def load_index(self):
+        if not self.index_path.exists():
+            return []
+        lines = self.index_path.read_text(encoding="utf-8").splitlines()
+        topics = []
+        current = None
+        for raw in lines:
+            line = raw.strip()
+            match = re.match(r"- \[([^\]]+)\]\([^)]+\):\s*(.+)", line)
+            if match:
+                current = {
+                    "topic": match.group(1).strip(),
+                    "title": match.group(2).strip(),
+                    "summary": "",
+                    "tags": [],
+                }
+                topics.append(current)
+                continue
+            if current is None:
+                continue
+            summary_match = re.match(r"- summary:\s*(.+)", line)
+            if summary_match:
+                current["summary"] = summary_match.group(1).strip()
+                continue
+            tags_match = re.match(r"- tags:\s*(.+)", line)
+            if tags_match:
+                current["tags"] = [tag.strip() for tag in tags_match.group(1).split(",") if tag.strip()]
+        return topics
+
+    def load_topic_notes(self, topic):
+        path = self.topics_dir / f"{topic}.md"
+        if not path.exists():
+            return []
+        lines = path.read_text(encoding="utf-8").splitlines()
+        notes = []
+        capture = False
+        updated_at = ""
+        tags = []
+        for raw in lines:
+            line = raw.strip()
+            if line.startswith("- tags:"):
+                tags = [tag.strip() for tag in line.split(":", 1)[1].split(",") if tag.strip()]
+            elif line.startswith("- updated_at:"):
+                updated_at = line.split(":", 1)[1].strip()
+            elif line == "## Notes":
+                capture = True
+            elif capture and line.startswith("- "):
+                notes.append(
+                    {
+                        "text": line[2:].strip(),
+                        "tags": tags,
+                        "source": topic,
+                        "created_at": updated_at or now(),
+                        "kind": "durable",
+                    }
+                )
+        return notes
+
+    @staticmethod
+    def _subject_key(text):
+        text = str(text).strip()
+        patterns = (
+            r"^(.+?)\s+is\s+.+$",
+            r"^(.+?)\s+are\s+.+$",
+            r"^(.+?)\s+uses?\s+.+$",
+            r"^(.+?)\s+should\s+.+$",
+            r"^(.+?)是.+$",
+            r"^(.+?)使用.+$",
+        )
+        for pattern in patterns:
+            match = re.match(pattern, text, re.I)
+            if match:
+                subject = " ".join(_tokenize(match.group(1)))
+                return subject or None
+        return None
+
+    def retrieval_candidates(self, query, limit=3):
+        query_tokens = _tokenize(query)
+        ranked = []
+        for topic in self.load_index():
+            notes = self.load_topic_notes(topic["topic"])
+            for note in notes:
+                note_tags = {tag.lower() for tag in note.get("tags", [])}
+                note_tokens = _tokenize(note.get("text", "")) | _tokenize(topic.get("title", "")) | note_tags
+                exact_tag_match = int(bool(query_tokens & note_tags))
+                keyword_overlap = len(query_tokens & note_tokens)
+                if exact_tag_match == 0 and keyword_overlap == 0:
+                    continue
+                recency = _parse_timestamp(note.get("created_at"))
+                ranked.append(((exact_tag_match, keyword_overlap, recency), note))
+        ranked.sort(key=lambda item: item[0], reverse=True)
+        return [note for _, note in ranked[:limit]]
+
+    def _write_index(self, topics):
+        self.root.mkdir(parents=True, exist_ok=True)
+        self.topics_dir.mkdir(parents=True, exist_ok=True)
+        lines = ["# Durable Memory Index", ""]
+        for topic in topics:
+            lines.append(f"- [{topic['topic']}](topics/{topic['topic']}.md): {topic['title']}")
+            lines.append(f"  - summary: {topic['summary']}")
+            lines.append(f"  - tags: {', '.join(topic['tags'])}")
+        self.index_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
+
+    def _write_topic(self, topic, notes):
+        self.topics_dir.mkdir(parents=True, exist_ok=True)
+        meta = DURABLE_TOPIC_DEFAULTS[topic]
+        lines = [
+            f"# {meta['title']}",
+            "",
+            f"- topic: {topic}",
+            f"- summary: {meta['summary']}",
+            f"- tags: {', '.join(meta['tags'])}",
+            f"- updated_at: {now()}",
+            "",
+            "## Notes",
+        ]
+        for note in notes:
+            lines.append(f"- {note}")
+        (self.topics_dir / f"{topic}.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
+
+    def promote(self, promotions):
+        if not promotions:
+            return [], []
+        topics = {topic["topic"]: topic for topic in self.load_index()}
+        topic_notes = {slug: [note["text"] for note in self.load_topic_notes(slug)] for slug in topics}
+        results = []
+        superseded = []
+        for topic, note_text in promotions:
+            meta = DURABLE_TOPIC_DEFAULTS[topic]
+            topics.setdefault(
+                topic,
+                {
+                    "topic": topic,
+                    "title": meta["title"],
+                    "summary": meta["summary"],
+                    "tags": list(meta["tags"]),
+                },
+            )
+            existing = topic_notes.setdefault(topic, [])
+            if note_text in existing:
+                continue
+            new_subject = self._subject_key(note_text)
+            replaced = False
+            if new_subject:
+                for index, old_text in enumerate(list(existing)):
+                    if self._subject_key(old_text) == new_subject:
+                        superseded.append(f"{topic}: {old_text} -> {note_text}")
+                        existing[index] = note_text
+                        replaced = True
+                        break
+            if not replaced:
+                existing.append(note_text)
+            results.append(f"{topic}: {note_text}")
+        self._write_index([topics[slug] for slug in sorted(topics)])
+        for topic, notes in topic_notes.items():
+            self._write_topic(topic, notes)
+        return results, superseded
+
+
+def _ensure_list(value):
+    if isinstance(value, list):
+        return value
+    if isinstance(value, tuple):
+        return list(value)
+    if isinstance(value, set):
+        return list(value)
+    if value in (None, ""):
+        return []
+    return [value]
+
+
+def _dedupe_preserve_order(items):
+    seen = set()
+    result = []
+    for item in items:
+        if item in seen:
+            continue
+        seen.add(item)
+        result.append(item)
+    return result
+
+
+def resolve_workspace_path(raw_path, workspace_root=None):
+    path = Path(str(raw_path))
+    if workspace_root is None:
+        return path
+
+    root = Path(workspace_root).resolve()
+    candidate = path if path.is_absolute() else root / path
+    resolved = candidate.resolve()
+    try:
+        resolved.relative_to(root)
+    except ValueError:
+        return None
+    return resolved
+
+
+def canonicalize_path(raw_path, workspace_root=None):
+    resolved = resolve_workspace_path(raw_path, workspace_root)
+    if resolved is None:
+        return Path(str(raw_path)).as_posix()
+    if workspace_root is None:
+        return Path(str(raw_path)).as_posix()
+    root = Path(workspace_root).resolve()
+    return resolved.relative_to(root).as_posix()
+
+
+def file_freshness(raw_path, workspace_root=None):
+    resolved = resolve_workspace_path(raw_path, workspace_root)
+    if resolved is None or not resolved.exists() or not resolved.is_file():
+        return None
+    return hashlib.sha256(resolved.read_bytes()).hexdigest()
+
+
+def _tokenize(text):
+    return {token.lower() for token in re.findall(r"[A-Za-z0-9_]+", str(text))}
+
+
+def _parse_timestamp(value):
+    if not value:
+        return 0.0
+    try:
+        return datetime.fromisoformat(str(value)).timestamp()
+    except Exception:
+        return 0.0
+
+
+def _normalize_note(note, index):
+    if isinstance(note, str):
+        text = clip(note.strip(), 500)
+        return {
+            "text": text,
+            "tags": [],
+            "source": "",
+            "created_at": now(),
+            "note_index": index,
+            "kind": "episodic",
+        }
+
+    if not isinstance(note, dict):
+        text = clip(str(note).strip(), 500)
+        return {
+            "text": text,
+            "tags": [],
+            "source": "",
+            "created_at": now(),
+            "note_index": index,
+            "kind": "episodic",
+        }
+
+    text = clip(str(note.get("text", "")).strip(), 500)
+    tags = [str(tag).strip() for tag in _ensure_list(note.get("tags", [])) if str(tag).strip()]
+    source = str(note.get("source", "")).strip()
+    created_at = str(note.get("created_at", "")).strip() or now()
+    note_index = int(note.get("note_index", index))
+    kind = str(note.get("kind", "episodic")).strip() or "episodic"
+    return {
+        "text": text,
+        "tags": _dedupe_preserve_order(tags),
+        "source": source,
+        "created_at": created_at,
+        "note_index": note_index,
+        "kind": kind,
+    }
+
+
+def normalize_memory_state(state, workspace_root=None):
+    if state is None:
+        state = default_memory_state()
+    elif not isinstance(state, dict):
+        raise TypeError("memory state must be a mapping")
+
+    # 规范化层的作用，是把“磁盘里可能长得不太一样的旧状态”
+    # 统一整理成当前 runtime 可直接使用的紧凑结构。
+    working = state.get("working")
+    if not isinstance(working, dict):
+        working = {}
+    working.setdefault("task_summary", "")
+    working.setdefault("recent_files", [])
+    working["task_summary"] = clip(str(working.get("task_summary", "")).strip(), 300)
+    working["recent_files"] = _dedupe_preserve_order(
+        [
+            canonicalize_path(path, workspace_root)
+            for path in _ensure_list(working.get("recent_files", []))
+            if str(path).strip()
+        ]
+    )[-WORKING_FILE_LIMIT:]
+    state["working"] = working
+
+    if not str(working["task_summary"]).strip() and state.get("task"):
+        working["task_summary"] = clip(str(state.get("task", "")).strip(), 300)
+    if not working["recent_files"] and state.get("files"):
+        working["recent_files"] = _dedupe_preserve_order(
+            [
+                canonicalize_path(path, workspace_root)
+                for path in _ensure_list(state.get("files", []))
+                if str(path).strip()
+            ]
+        )[-WORKING_FILE_LIMIT:]
+
+    episodic_notes = state.get("episodic_notes")
+    if not isinstance(episodic_notes, list):
+        episodic_notes = []
+
+    if not episodic_notes and state.get("notes"):
+        episodic_notes = [
+            _normalize_note(note, index)
+            for index, note in enumerate(_ensure_list(state.get("notes", [])))
+            if str(note).strip()
+        ]
+    else:
+        normalized_notes = []
+        for index, note in enumerate(episodic_notes):
+            if isinstance(note, str) and not str(note).strip():
+                continue
+            normalized_notes.append(_normalize_note(note, index))
+        episodic_notes = normalized_notes
+    episodic_notes = episodic_notes[-EPISODIC_NOTE_LIMIT:]
+    state["episodic_notes"] = episodic_notes
+
+    file_summaries = state.get("file_summaries")
+    if not isinstance(file_summaries, dict):
+        file_summaries = {}
+    normalized_file_summaries = {}
+    for path, summary in file_summaries.items():
+        path = canonicalize_path(path, workspace_root)
+        if isinstance(summary, dict):
+            text = clip(str(summary.get("summary", "")).strip(), 500)
+            created_at = str(summary.get("created_at", "")).strip() or now()
+            freshness = summary.get("freshness")
+            freshness = None if freshness in (None, "") else str(freshness).strip() or None
+        else:
+            text = clip(str(summary).strip(), 500)
+            created_at = now()
+            freshness = None
+        if not path or not text:
+            continue
+        normalized_file_summaries[path] = {
+            "summary": text,
+            "created_at": created_at,
+            "freshness": freshness,
+        }
+    state["file_summaries"] = normalized_file_summaries
+
+    next_note_index = state.get("next_note_index")
+    if not isinstance(next_note_index, int) or next_note_index < 0:
+        next_note_index = 0
+    max_index = max([note["note_index"] for note in episodic_notes], default=-1)
+    state["next_note_index"] = max(next_note_index, max_index + 1)
+
+    state["task"] = working["task_summary"]
+    state["files"] = list(working["recent_files"])
+    state["notes"] = [note["text"] for note in episodic_notes]
+    durable_root = Path(workspace_root) / ".page" / "memory" if workspace_root is not None else None
+    durable_store = DurableMemoryStore(durable_root) if durable_root is not None else None
+    state["durable_topics"] = durable_store.topic_slugs() if durable_store is not None else []
+    return state
+
+
+def set_task_summary(state, summary, workspace_root=None):
+    state = normalize_memory_state(state, workspace_root)
+    state["working"]["task_summary"] = clip(str(summary).strip(), 300)
+    state["task"] = state["working"]["task_summary"]
+    return state
+
+
+def remember_file(state, path, workspace_root=None):
+    state = normalize_memory_state(state, workspace_root)
+    path = canonicalize_path(path, workspace_root).strip()
+    if not path:
+        return state
+    files = [item for item in state["working"]["recent_files"] if item != path]
+    files.append(path)
+    state["working"]["recent_files"] = files[-WORKING_FILE_LIMIT:]
+    state["files"] = list(state["working"]["recent_files"])
+    return state
+
+
+def append_note(state, text, tags=(), source="", created_at=None, workspace_root=None, kind="episodic"):
+    state = normalize_memory_state(state, workspace_root)
+    text = clip(str(text).strip(), 500)
+    if not text:
+        return state
+
+    normalized_tags = _dedupe_preserve_order(
+        [str(tag).strip() for tag in _ensure_list(tags) if str(tag).strip()]
+    )
+    note = {
+        "text": text,
+        "tags": normalized_tags,
+        "source": str(source).strip(),
+        "created_at": str(created_at).strip() if created_at else now(),
+        "note_index": int(state.get("next_note_index", 0)),
+        "kind": str(kind).strip() or "episodic",
+    }
+    state["next_note_index"] = note["note_index"] + 1
+
+    notes = [item for item in state["episodic_notes"] if item["text"] != note["text"]]
+    notes.append(note)
+    state["episodic_notes"] = notes[-EPISODIC_NOTE_LIMIT:]
+    state["notes"] = [item["text"] for item in state["episodic_notes"]]
+    return state
+def set_file_summary(state, path, summary, workspace_root=None):
+    state = normalize_memory_state(state, workspace_root)
+    path = canonicalize_path(path, workspace_root).strip()
+    summary = clip(str(summary).strip(), 500)
+    if not path or not summary:
+        return state
+    state["file_summaries"][path] = {
+        "summary": summary,
+        "created_at": now(),
+        "freshness": file_freshness(path, workspace_root),
+    }
+    return state
+
+
+def invalidate_file_summary(state, path, workspace_root=None):
+    state = normalize_memory_state(state, workspace_root)
+    path = canonicalize_path(path, workspace_root).strip()
+    if not path:
+        return state
+    state["file_summaries"].pop(path, None)
+    return state
+
+
+def invalidate_stale_file_summaries(state, workspace_root=None):
+    state = normalize_memory_state(state, workspace_root)
+    invalidated = []
+    for path, summary in list(state["file_summaries"].items()):
+        current_freshness = file_freshness(path, workspace_root)
+        if summary.get("freshness") == current_freshness:
+            continue
+        invalidated.append(path)
+        state["file_summaries"].pop(path, None)
+    return state, invalidated
+
+
+def summarize_read_result(result, limit=180):
+    # 我们不会把完整文件内容塞进记忆层，
+    # 这里只保留足够提醒下一轮“刚刚读到了什么”的短摘要。
+    lines = [line.strip() for line in str(result).splitlines() if line.strip()]
+    if not lines:
+        return "(empty)"
+    if lines[0].startswith("# "):
+        lines = lines[1:]
+    if not lines:
+        return "(empty)"
+    summary = " | ".join(lines[:3])
+    return clip(summary, limit)
+
+
+def retrieval_candidates(state, query, limit=3, workspace_root=None):
+    state = normalize_memory_state(state, workspace_root)
+    query_tokens = _tokenize(query)
+    ranked = []
+    for note in state["episodic_notes"]:
+        # 召回逻辑故意保持简单透明：先看 tag 精确命中，
+        # 再看关键词重叠，最后看新旧程度。这里不引入 embedding。
+        note_tags = {tag.lower() for tag in note.get("tags", [])}
+        note_tokens = _tokenize(note.get("text", "")) | _tokenize(note.get("source", "")) | note_tags
+        exact_tag_match = int(bool(query_tokens & note_tags))
+        keyword_overlap = len(query_tokens & note_tokens)
+        if exact_tag_match == 0 and keyword_overlap == 0:
+            continue
+        recency = _parse_timestamp(note.get("created_at"))
+        note_index = int(note.get("note_index", 0))
+        ranked.append(((exact_tag_match, keyword_overlap, recency, note_index), note))
+
+    if workspace_root is not None:
+        durable_store = DurableMemoryStore(Path(workspace_root) / ".page" / "memory")
+        for note in durable_store.retrieval_candidates(query, limit=limit):
+            note_tags = {tag.lower() for tag in note.get("tags", [])}
+            note_tokens = _tokenize(note.get("text", "")) | _tokenize(note.get("source", "")) | note_tags
+            exact_tag_match = int(bool(query_tokens & note_tags))
+            keyword_overlap = len(query_tokens & note_tokens)
+            recency = _parse_timestamp(note.get("created_at"))
+            ranked.append(((exact_tag_match, keyword_overlap, recency, -1), note))
+
+    ranked.sort(key=lambda item: item[0], reverse=True)
+    return [note for _, note in ranked[:limit]]
+
+
+def retrieval_view(state, query, limit=3, workspace_root=None):
+    candidates = retrieval_candidates(state, query, limit=limit, workspace_root=workspace_root)
+    lines = ["Relevant memory:"]
+    if not candidates:
+        lines.append("- none")
+        return "\n".join(lines)
+    for note in candidates:
+        lines.append(f"- {note['text']}")
+    return "\n".join(lines)
+
+
+def render_memory_text(state, workspace_root=None):
+    state = normalize_memory_state(state, workspace_root)
+    # 这里渲染的是给模型看的紧凑“仪表盘”，不是完整回放。
+    # 笔记正文默认不展开，只有在相关召回时才按需拿出来。
+    lines = [
+        "Memory:",
+        f"- task: {state['working']['task_summary'] or '-'}",
+        f"- recent_files: {', '.join(state['working']['recent_files']) or '-'}",
+    ]
+
+    summaries = []
+    for path in state["working"]["recent_files"][:FILE_SUMMARY_LIMIT]:
+        summary = state["file_summaries"].get(path, {})
+        current_freshness = file_freshness(path, workspace_root)
+        if summary.get("summary", "") and summary.get("freshness") == current_freshness:
+            summaries.append(f"- {path}: {summary['summary']}")
+    if summaries:
+        lines.append("- file_summaries:")
+        lines.extend(f"  {line}" for line in summaries)
+    else:
+        lines.append("- file_summaries: -")
+
+    lines.append(f"- episodic_notes: {len(state['episodic_notes'])}")
+    durable_topics = state.get("durable_topics", [])
+    lines.append(f"- durable_topics: {', '.join(durable_topics) or '-'}")
+    return "\n".join(lines)
+
+
+def is_effectively_empty(state, workspace_root=None):
+    state = normalize_memory_state(state, workspace_root)
+    return (
+        not str(state["working"]["task_summary"]).strip()
+        and not state["working"]["recent_files"]
+        and not state["episodic_notes"]
+        and not state["file_summaries"]
+    )
+
+
+class LayeredMemory:
+    def __init__(self, state=None, workspace_root=None):
+        self.workspace_root = workspace_root
+        self.state = normalize_memory_state(state, workspace_root)
+        self.durable_store = DurableMemoryStore(Path(workspace_root) / ".page" / "memory") if workspace_root is not None else None
+
+    def to_dict(self):
+        self.state = normalize_memory_state(self.state, self.workspace_root)
+        return self.state
+
+    def canonical_path(self, path):
+        return canonicalize_path(path, self.workspace_root)
+
+    def set_task_summary(self, summary):
+        self.state = set_task_summary(self.state, summary, self.workspace_root)
+        return self
+
+    def remember_file(self, path):
+        self.state = remember_file(self.state, path, self.workspace_root)
+        return self
+
+    def append_note(self, text, tags=(), source="", created_at=None, kind="episodic"):
+        self.state = append_note(
+            self.state,
+            text,
+            tags=tags,
+            source=source,
+            created_at=created_at,
+            workspace_root=self.workspace_root,
+            kind=kind,
+        )
+        return self
+
+    def set_file_summary(self, path, summary):
+        self.state = set_file_summary(self.state, path, summary, self.workspace_root)
+        return self
+
+    def invalidate_file_summary(self, path):
+        self.state = invalidate_file_summary(self.state, path, self.workspace_root)
+        return self
+
+    def invalidate_stale_file_summaries(self):
+        self.state, invalidated = invalidate_stale_file_summaries(self.state, self.workspace_root)
+        return invalidated
+
+    def retrieval_candidates(self, query, limit=3):
+        return retrieval_candidates(self.state, query, limit=limit, workspace_root=self.workspace_root)
+
+    def retrieval_view(self, query, limit=3):
+        return retrieval_view(self.state, query, limit=limit, workspace_root=self.workspace_root)
+
+    def render_memory_text(self):
+        return render_memory_text(self.state, self.workspace_root)
+
+    def promote_durable(self, promotions):
+        if self.durable_store is None:
+            return [], []
+        self.state = normalize_memory_state(self.state, self.workspace_root)
+        promoted, superseded = self.durable_store.promote(promotions)
+        self.state = normalize_memory_state(self.state, self.workspace_root)
+        return promoted, superseded
````

## `page/core/context/prompt_prefix.py` · 新增

[查看文件](../../page/core/context/prompt_prefix.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/context/prompt_prefix.py
@@ -0,0 +1,102 @@
+"""Stable prompt prefix construction."""
+
+import hashlib
+import json
+import textwrap
+from dataclasses import dataclass
+
+from ..workspace import now
+
+
+@dataclass
+class PromptPrefix:
+    # prefix 除了文本本身，还带一小份元数据，
+    # 这样 runtime 才能明确判断 prefix 是否可以复用。
+    text: str
+    hash: str
+    workspace_fingerprint: str
+    tool_signature: str
+    built_at: str
+
+
+def tool_signature(tools):
+    payload = []
+    for name in sorted(tools):
+        tool = tools[name]
+        payload.append(
+            {
+                "name": name,
+                "schema": tool["schema"],
+                "input_schema": tool.get("input_schema", {}),
+                "risky": tool["risky"],
+                "description": tool["description"],
+            }
+        )
+    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
+
+
+def build_prompt_prefix(workspace, tools, built_at=None, tool_protocol="text"):
+    tool_lines = []
+    for name, tool in tools.items():
+        fields = ", ".join(f"{key}: {value}" for key, value in tool["schema"].items())
+        risk = "approval required" if tool["risky"] else "safe"
+        tool_lines.append(f"- {name}({fields}) [{risk}] {tool['description']}")
+    tool_text = "\n".join(tool_lines)
+    if tool_protocol == "native":
+        protocol_rules = """- Use the structurally supplied tools instead of printing tool-call tags.
+        - When the task is complete, return a concise normal-text answer.
+        - Never invent tool results."""
+        examples = "Use the provider's native tool-call structure; final answers are normal text."
+    else:
+        protocol_rules = """- Return exactly one <tool>...</tool> or one <final>...</final>.
+        - Tool calls must look like:
+          <tool>{\"name\":\"tool_name\",\"args\":{...}}</tool>
+        - For write_file and patch_file with multi-line text, prefer XML style:
+          <tool name=\"write_file\" path=\"file.py\"><content>...</content></tool>
+        - Final answers must look like:
+          <final>your answer</final>
+        - Never invent tool results."""
+        examples = "\n".join(
+            [
+                '<tool>{"name":"list_files","args":{"path":"."}}</tool>',
+                '<tool>{"name":"read_file","args":{"path":"README.md","start":1,"end":80}}</tool>',
+                '<tool name="write_file" path="binary_search.py"><content>def binary_search(nums, target):\n    return -1\n</content></tool>',
+                '<tool name="patch_file" path="binary_search.py"><old_text>return -1</old_text><new_text>return mid</new_text></tool>',
+                '<tool>{"name":"run_shell","args":{"command":"uv run --with pytest python -m pytest -q","timeout":20}}</tool>',
+                "<final>Done.</final>",
+            ]
+        )
+    # prefix 可以理解成 agent 的“工作手册”：
+    # 它是谁、工具怎么调用、当前仓库是什么状态，都写在这里。
+    text = textwrap.dedent(
+        f"""\
+        You are page, a small local coding agent working inside a local repository.
+
+        Rules:
+        - Use tools instead of guessing about the workspace.
+        {protocol_rules}
+        - Keep answers concise and concrete.
+        - If the user asks you to create or update a specific file and the path is clear, use write_file or patch_file instead of repeatedly listing files.
+        - Before writing tests for existing code, read the implementation first.
+        - When writing tests, match the current implementation unless the user explicitly asked you to change the code.
+        - New files should be complete and runnable, including obvious imports.
+        - Do not repeat the same tool call with the same arguments if it did not help. Choose a different tool or return a final answer.
+        - Required tool arguments must not be empty. Do not call read_file, write_file, patch_file, run_shell, or delegate with args={{}}.
+
+        Tools:
+        {tool_text}
+
+        Valid response examples:
+        {examples}
+
+        {workspace.text()}
+        """
+    ).strip()
+    signature = tool_signature(tools)
+    return PromptPrefix(
+        text=text,
+        hash=hashlib.sha256(text.encode("utf-8")).hexdigest(),
+        workspace_fingerprint=workspace.fingerprint(),
+        tool_signature=signature,
+        built_at=built_at or now(),
+    )
````

## `page/core/durability/__init__.py` · 新增

[查看文件](../../page/core/durability/__init__.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/durability/__init__.py
@@ -0,0 +1 @@
+"""Durability for the Page runtime."""
````

## `page/core/durability/action_journal.py` · 新增

[查看文件](../../page/core/durability/action_journal.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/durability/action_journal.py
@@ -0,0 +1,316 @@
+"""Durable tool-action journal and deterministic resume reconciliation.
+
+The journal deliberately covers file mutations first.  It is not a general
+distributed transaction log and it never claims that arbitrary shell commands
+are safe to replay.
+"""
+
+from __future__ import annotations
+
+import hashlib
+import json
+from pathlib import Path
+
+from ..workspace import now
+
+
+JOURNAL_SCHEMA_VERSION = "action-journal-v1"
+PHASE_PLANNED = "planned"
+PHASE_STARTED = "started"
+PHASE_SUCCEEDED = "succeeded"
+PHASE_FAILED = "failed"
+PHASE_RECONCILED = "reconciled"
+PHASE_MANUAL_REVIEW = "manual-review-required"
+FILE_MUTATION_TOOLS = {"write_file", "patch_file"}
+
+
+class InjectedCrash(RuntimeError):
+    """Raised only by explicit test/demo fault injection."""
+
+
+def _digest_bytes(value):
+    return "sha256:" + hashlib.sha256(value).hexdigest()
+
+
+def _digest_text(value):
+    return _digest_bytes(str(value).encode("utf-8"))
+
+
+def _canonical_json(value):
+    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
+
+
+def _file_state(path):
+    path = Path(path)
+    if not path.exists():
+        return "missing"
+    if not path.is_file():
+        return "not-a-file"
+    try:
+        return _digest_bytes(path.read_bytes())
+    except OSError:
+        return "unreadable"
+
+
+class ActionJournal:
+    def __init__(self, agent):
+        self.agent = agent
+        journal = agent.session.setdefault("action_journal", {})
+        if not isinstance(journal, dict):
+            journal = {}
+            agent.session["action_journal"] = journal
+        journal.setdefault("schema_version", JOURNAL_SCHEMA_VERSION)
+        journal.setdefault("items", {})
+
+    @property
+    def state(self):
+        return self.agent.session["action_journal"]
+
+    def _save(self):
+        self.agent.session_path = self.agent.session_store.save(self.agent.session)
+
+    def normalize_args(self, name, args):
+        normalized = dict(args or {})
+        if "path" in normalized:
+            normalized["path"] = self.agent.memory.canonical_path(normalized["path"])
+        if name == "run_shell" and "command" in normalized:
+            normalized["command"] = str(normalized["command"]).strip()
+        return normalized
+
+    def action_id(self, name, args):
+        normalized = self.normalize_args(name, args)
+        payload = {
+            "session_id": self.agent.session.get("id", ""),
+            "tool_name": str(name),
+            "args": normalized,
+        }
+        return "act_" + hashlib.sha256(_canonical_json(payload).encode("utf-8")).hexdigest()[:16]
+
+    def _paths(self, name, args):
+        if name not in FILE_MUTATION_TOOLS:
+            return []
+        raw_path = str((args or {}).get("path", "")).strip()
+        if not raw_path:
+            return []
+        return [self.agent.memory.canonical_path(raw_path)]
+
+    def _states(self, paths):
+        return {path: _file_state(self.agent.path(path)) for path in paths}
+
+    def _expected_after(self, name, args):
+        paths = self._paths(name, args)
+        if not paths:
+            return {}
+        path = self.agent.path(paths[0])
+        if name == "write_file":
+            return {paths[0]: _digest_text(str(args.get("content", "")))}
+        if name == "patch_file" and path.is_file():
+            text = path.read_text(encoding="utf-8")
+            old_text = str(args.get("old_text", ""))
+            new_text = str(args.get("new_text", ""))
+            if old_text and text.count(old_text) == 1:
+                return {paths[0]: _digest_text(text.replace(old_text, new_text, 1))}
+        return {}
+
+    @staticmethod
+    def _states_match(expected, current):
+        return bool(expected) and all(current.get(path) == value for path, value in expected.items())
+
+    def get(self, action_id):
+        return self.state.get("items", {}).get(str(action_id))
+
+    def preflight(self, name, args):
+        action_id = self.action_id(name, args)
+        record = self.get(action_id)
+        global_decision = dict(getattr(self.agent, "recovery_decision", {}) or {})
+        if self.agent.resume_mode == "guarded" and global_decision.get("decision") == "refuse":
+            return {"decision": "manual-review", "action_id": action_id, "record": record or {}}
+        if self.agent.resume_mode == "blind" or record is None:
+            return {"decision": "execute", "action_id": action_id, "record": record}
+
+        record = self.reconcile_record(record, persist=True)
+        decision = str(record.get("recovery_decision", ""))
+        if decision == "skip":
+            return {"decision": "skip", "action_id": action_id, "record": record}
+        if decision == "retry":
+            return {"decision": "execute", "action_id": action_id, "record": record}
+        if decision in {"manual-review", "refuse"}:
+            return {"decision": "manual-review", "action_id": action_id, "record": record}
+        return {"decision": "execute", "action_id": action_id, "record": record}
+
+    def begin(self, name, args, task_state):
+        action_id = self.action_id(name, args)
+        normalized_args = self.normalize_args(name, args)
+        paths = self._paths(name, normalized_args)
+        existing = self.get(action_id) or {}
+        record = {
+            **existing,
+            "action_id": action_id,
+            "run_id": task_state.run_id if task_state is not None else "",
+            "task_id": task_state.task_id if task_state is not None else "",
+            "checkpoint_id": task_state.checkpoint_id if task_state is not None else "",
+            "tool_name": str(name),
+            "arguments_digest": _digest_text(_canonical_json(normalized_args)),
+            "affected_paths": paths,
+            "before_hashes": self._states(paths),
+            "expected_after_hashes": self._expected_after(name, normalized_args),
+            "after_hashes": {},
+            "expected_postcondition": "file_hash_match" if name in FILE_MUTATION_TOOLS else "unknown_side_effect",
+            "automatic_recovery": name in FILE_MUTATION_TOOLS,
+            "execution_count": int(existing.get("execution_count", 0)) + 1,
+            "phase": PHASE_PLANNED,
+            "error_code": "",
+            "started_at": now(),
+            "finished_at": "",
+            "recovery_decision": "",
+            "decision_reason": "",
+        }
+        self.state["items"][action_id] = record
+        self._save()
+        record["phase"] = PHASE_STARTED
+        self._save()
+        return record
+
+    def finish(self, record, tool_status, error_code=""):
+        paths = list(record.get("affected_paths", []))
+        record["after_hashes"] = self._states(paths)
+        record["error_code"] = str(error_code or "")
+        record["finished_at"] = now()
+        if tool_status == "ok":
+            record["phase"] = PHASE_SUCCEEDED
+            record["recovery_decision"] = "skip"
+            record["decision_reason"] = "tool completed and post-state was persisted"
+        else:
+            record["phase"] = PHASE_FAILED
+            record["recovery_decision"] = "manual-review" if record.get("tool_name") == "run_shell" else "retry"
+            record["decision_reason"] = "tool did not complete successfully"
+        self._save()
+        return record
+
+    def reconcile_record(self, record, persist=False):
+        phase = str(record.get("phase", ""))
+        paths = list(record.get("affected_paths", []))
+        current = self._states(paths)
+        before = dict(record.get("before_hashes", {}))
+        expected_after = dict(record.get("expected_after_hashes", {}))
+        tool_name = str(record.get("tool_name", ""))
+
+        if tool_name == "run_shell" and phase in {PHASE_PLANNED, PHASE_STARTED}:
+            record["phase"] = PHASE_MANUAL_REVIEW
+            record["recovery_decision"] = "manual-review"
+            record["decision_reason"] = "shell side effects cannot be proven safe to replay"
+        elif phase in {PHASE_SUCCEEDED, PHASE_RECONCILED}:
+            if self._states_match(record.get("after_hashes", {}) or expected_after, current):
+                record["recovery_decision"] = "skip"
+                record["decision_reason"] = "persisted post-state matches workspace"
+            else:
+                record["phase"] = PHASE_MANUAL_REVIEW
+                record["recovery_decision"] = "manual-review"
+                record["decision_reason"] = "workspace no longer matches the completed action"
+        elif phase in {PHASE_PLANNED, PHASE_STARTED}:
+            if self._states_match(expected_after, current):
+                record["phase"] = PHASE_RECONCILED
+                record["after_hashes"] = current
+                record["finished_at"] = now()
+                record["recovery_decision"] = "skip"
+                record["decision_reason"] = "postcondition already holds after interrupted persistence"
+            elif not paths or self._states_match(before, current):
+                record["recovery_decision"] = "retry"
+                record["decision_reason"] = "workspace still matches the pre-action state"
+            else:
+                record["phase"] = PHASE_MANUAL_REVIEW
+                record["recovery_decision"] = "manual-review"
+                record["decision_reason"] = "workspace matches neither pre-state nor expected post-state"
+        elif phase == PHASE_FAILED:
+            if paths and self._states_match(before, current):
+                record["recovery_decision"] = "retry"
+                record["decision_reason"] = "failed action left the workspace unchanged"
+            else:
+                record["recovery_decision"] = "manual-review"
+                record["decision_reason"] = "failed action may have left partial side effects"
+        elif phase == PHASE_MANUAL_REVIEW:
+            record["recovery_decision"] = "manual-review"
+            record.setdefault("decision_reason", "manual review is required")
+
+        record["observed_hashes"] = current
+        if persist:
+            self._save()
+        return record
+
+    def reconcile_all(self, resume_status=""):
+        if self.state.get("schema_version") != JOURNAL_SCHEMA_VERSION:
+            result = {
+                "mode": "guarded_resume",
+                "decision": "refuse",
+                "reason": "action journal schema mismatch",
+                "resume_status": str(resume_status),
+                "skipped_actions": [],
+                "reconciled_actions": [],
+                "retryable_actions": [],
+                "manual_review_actions": list(self.state.get("items", {}).keys()),
+            }
+            self.agent.session["recovery_decision"] = result
+            self._save()
+            return result
+        if self.agent.resume_mode == "blind":
+            result = {
+                "mode": "blind_resume",
+                "decision": "continue-without-reconciliation",
+                "reason": "benchmark baseline intentionally bypasses safeguards",
+                "skipped_actions": [],
+                "reconciled_actions": [],
+                "retryable_actions": [],
+                "manual_review_actions": [],
+            }
+            self.agent.session["recovery_decision"] = result
+            self._save()
+            return result
+
+        skipped = []
+        reconciled = []
+        retryable = []
+        manual = []
+        for action_id, record in self.state.get("items", {}).items():
+            before_phase = str(record.get("phase", ""))
+            self.reconcile_record(record)
+            decision = str(record.get("recovery_decision", ""))
+            if decision == "skip":
+                skipped.append(action_id)
+            if before_phase != PHASE_RECONCILED and record.get("phase") == PHASE_RECONCILED:
+                reconciled.append(action_id)
+            if decision == "retry":
+                retryable.append(action_id)
+            if decision == "manual-review":
+                manual.append(action_id)
+
+        incompatible = str(resume_status) in {"workspace-mismatch", "schema-mismatch"}
+        decision = "refuse" if incompatible or manual else "continue"
+        reason = "runtime identity or checkpoint schema mismatch" if incompatible else (
+            "one or more actions require manual review" if manual else "journal and workspace are consistent"
+        )
+        result = {
+            "mode": "guarded_resume",
+            "decision": decision,
+            "reason": reason,
+            "resume_status": str(resume_status),
+            "skipped_actions": skipped,
+            "reconciled_actions": reconciled,
+            "retryable_actions": retryable,
+            "manual_review_actions": manual,
+        }
+        self.agent.session["recovery_decision"] = result
+        self._save()
+        return result
+
+    def summary(self):
+        items = list(self.state.get("items", {}).values())
+        counts = {}
+        for item in items:
+            phase = str(item.get("phase", "unknown"))
+            counts[phase] = counts.get(phase, 0) + 1
+        return {
+            "schema_version": self.state.get("schema_version", ""),
+            "action_count": len(items),
+            "phase_counts": counts,
+            "items": items,
+        }
````

## `page/core/durability/session_store.py` · 新增

[查看文件](../../page/core/durability/session_store.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/durability/session_store.py
@@ -0,0 +1,37 @@
+"""Session JSON persistence."""
+
+import json
+import tempfile
+from pathlib import Path
+
+
+class SessionStore:
+    def __init__(self, root):
+        self.root = Path(root)
+        self.root.mkdir(parents=True, exist_ok=True)
+
+    def path(self, session_id):
+        return self.root / f"{session_id}.json"
+
+    def save(self, session):
+        path = self.path(session["id"])
+        with tempfile.NamedTemporaryFile(
+            "w",
+            encoding="utf-8",
+            delete=False,
+            dir=str(path.parent),
+            prefix=path.name + ".",
+            suffix=".tmp",
+        ) as handle:
+            json.dump(session, handle, indent=2, sort_keys=True)
+            handle.write("\n")
+            temp_name = handle.name
+        Path(temp_name).replace(path)
+        return path
+
+    def load(self, session_id):
+        return json.loads(self.path(session_id).read_text(encoding="utf-8"))
+
+    def latest(self):
+        files = sorted(self.root.glob("*.json"), key=lambda path: path.stat().st_mtime)
+        return files[-1].stem if files else None
````

## `page/core/observability/__init__.py` · 新增

[查看文件](../../page/core/observability/__init__.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/observability/__init__.py
@@ -0,0 +1 @@
+"""Observability for the Page runtime."""
````

## `page/core/observability/run_store.py` · 新增

[查看文件](../../page/core/observability/run_store.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/observability/run_store.py
@@ -0,0 +1,85 @@
+"""运行工件落盘。
+
+session.json 负责保存“可恢复的会话状态”；RunStore 负责保存“单次运行的审计工件”，
+例如 task_state、trace 和 report。两者分开后，恢复现场和复盘证据不会混在一起。
+"""
+
+import json
+import tempfile
+from pathlib import Path
+
+
+def _run_id(value):
+    if hasattr(value, "run_id"):
+        return value.run_id
+    return str(value)
+
+
+class RunStore:
+    def __init__(self, root):
+        self.root = Path(root)
+        self.root.mkdir(parents=True, exist_ok=True)
+
+    def run_dir(self, run_id):
+        return self.root / _run_id(run_id)
+
+    def task_state_path(self, run_id):
+        return self.run_dir(run_id) / "task_state.json"
+
+    def trace_path(self, run_id):
+        return self.run_dir(run_id) / "trace.jsonl"
+
+    def report_path(self, run_id):
+        return self.run_dir(run_id) / "report.json"
+
+    def start_run(self, task_state):
+        # 每次 ask() 都会生成一个 run 目录。
+        # 这样一次用户请求对应一组独立工件，后续排查更容易。
+        run_dir = self.run_dir(task_state)
+        run_dir.mkdir(parents=True, exist_ok=True)
+        self.write_task_state(task_state)
+        return run_dir
+
+    def write_task_state(self, task_state):
+        path = self.task_state_path(task_state)
+        path.parent.mkdir(parents=True, exist_ok=True)
+        self._write_json_atomic(path, task_state.to_dict())
+        return path
+
+    def append_trace(self, task_state, event):
+        path = self.trace_path(task_state)
+        path.parent.mkdir(parents=True, exist_ok=True)
+        # trace 采用 jsonl 追加写入，原因是 agent 运行过程是流式事件序列，
+        # 逐条落盘比“最后一次性写整份 trace”更稳，也更适合调试。
+        with path.open("a", encoding="utf-8") as handle:
+            handle.write(json.dumps(event, sort_keys=True, ensure_ascii=True))
+            handle.write("\n")
+        return path
+
+    def write_report(self, task_state, report):
+        path = self.report_path(task_state)
+        path.parent.mkdir(parents=True, exist_ok=True)
+        self._write_json_atomic(path, report)
+        return path
+
+    def load_task_state(self, task_id):
+        return json.loads(self.task_state_path(task_id).read_text(encoding="utf-8"))
+
+    def load_report(self, task_id):
+        return json.loads(self.report_path(task_id).read_text(encoding="utf-8"))
+
+    def _write_json_atomic(self, path, payload):
+        # 原子写：先写临时文件，再 replace。
+        # 这样即使中途异常，也不容易留下半截 JSON。
+        with tempfile.NamedTemporaryFile(
+            "w",
+            encoding="utf-8",
+            delete=False,
+            dir=str(path.parent),
+            prefix=path.name + ".",
+            suffix=".tmp",
+        ) as handle:
+            json.dump(payload, handle, indent=2, sort_keys=True)
+            handle.write("\n")
+            temp_name = handle.name
+        Path(temp_name).replace(path)
````

## `page/core/providers/__init__.py` · 新增

[查看文件](../../page/core/providers/__init__.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/providers/__init__.py
@@ -0,0 +1,10 @@
+"""Model provider adapters."""
+
+from .clients import AnthropicCompatibleModelClient, FakeModelClient, OllamaModelClient, OpenAICompatibleModelClient
+
+__all__ = [
+    "AnthropicCompatibleModelClient",
+    "FakeModelClient",
+    "OllamaModelClient",
+    "OpenAICompatibleModelClient",
+]
````

## `page/core/providers/clients.py` · 新增

[查看文件](../../page/core/providers/clients.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/providers/clients.py
@@ -0,0 +1,600 @@
+"""模型后端适配层。
+
+runtime 只关心一件事：给我一个 prompt，我拿回一段文本。
+不同 provider 在 HTTP 接口、响应结构、是否支持 prompt cache 上都有差异，
+这些差异都在这里被抹平成统一的 complete() 接口。
+"""
+
+import json
+import time
+from http.client import RemoteDisconnected
+import urllib.error
+import urllib.parse
+import urllib.request
+
+from .tool_calling import (
+    ModelResponse,
+    anthropic_tool_calls,
+    anthropic_tool_definitions,
+    openai_tool_calls,
+    openai_tool_definitions,
+)
+
+OPENAI_COMPATIBLE_USER_AGENT = "page/0.1"
+
+
+def _trace_http(callback, event, url, attempt, **payload):
+    if callback is None:
+        return
+    # 认证请求头不采集；URL 里的用户信息也不能进入日志。
+    parsed = urllib.parse.urlsplit(url)
+    safe_url = parsed._replace(netloc=parsed.netloc.rsplit("@", 1)[-1]).geturl()
+    callback(event, {"url": safe_url, "attempt": attempt, **payload})
+
+
+class FakeModelClient:
+    def __init__(self, outputs):
+        self.outputs = list(outputs)
+        self.prompts = []
+        self.supports_prompt_cache = False
+        self.last_completion_metadata = {}
+
+    def complete(self, prompt, max_new_tokens, **kwargs):
+        self.prompts.append(prompt)
+        if not getattr(self, "last_completion_metadata", None):
+            self.last_completion_metadata = {}
+        if not self.outputs:
+            raise RuntimeError("fake model ran out of outputs")
+        return self.outputs.pop(0)
+
+
+class OllamaModelClient:
+    supports_http_trace = True
+
+    def __init__(self, model, host, temperature, top_p, timeout):
+        self.model = model
+        self.host = host.rstrip("/")
+        self.temperature = temperature
+        self.top_p = top_p
+        self.timeout = timeout
+        self.supports_prompt_cache = False
+        self.last_completion_metadata = {}
+        self.provider_name = "ollama"
+
+    def complete(self, prompt, max_new_tokens, *, trace_callback=None, **kwargs):
+        # Ollama 当前不支持我们这里接入的 prompt cache 语义，
+        # 所以 runtime 传下来的缓存参数会被忽略。
+        self.last_completion_metadata = {}
+        payload = {
+            "model": self.model,
+            "prompt": prompt,
+            "stream": False,
+            "raw": False,
+            "think": False,
+            "options": {
+                "num_predict": max_new_tokens,
+                "temperature": self.temperature,
+                "top_p": self.top_p,
+            },
+        }
+        request = urllib.request.Request(
+            self.host + "/api/generate",
+            data=json.dumps(payload).encode("utf-8"),
+            headers={"Content-Type": "application/json"},
+            method="POST",
+        )
+        _trace_http(trace_callback, "model_http_request", request.full_url, 1, body=payload)
+        try:
+            with urllib.request.urlopen(request, timeout=self.timeout) as response:
+                body_text = response.read().decode("utf-8")
+                _trace_http(
+                    trace_callback, "model_http_response", request.full_url, 1,
+                    status=getattr(response, "status", None), body=body_text,
+                )
+                data = json.loads(body_text)
+        except urllib.error.HTTPError as exc:
+            body = exc.read().decode("utf-8", errors="replace")
+            _trace_http(trace_callback, "model_http_response", request.full_url, 1, status=exc.code, body=body)
+            raise RuntimeError(f"Ollama request failed with HTTP {exc.code}: {body}") from exc
+        except urllib.error.URLError as exc:
+            _trace_http(trace_callback, "model_http_error", request.full_url, 1, error=str(exc))
+            raise RuntimeError(
+                "Could not reach Ollama.\n"
+                "Make sure `ollama serve` is running and the model is available.\n"
+                f"Host: {self.host}\n"
+                f"Model: {self.model}"
+            ) from exc
+        except OSError as exc:
+            _trace_http(trace_callback, "model_http_error", request.full_url, 1, error=str(exc))
+            raise
+
+        if data.get("error"):
+            raise RuntimeError(f"Ollama error: {data['error']}")
+        return data.get("response", "")
+
+
+def _normalize_versioned_base_url(base_url):
+    base = str(base_url).rstrip("/")
+    if not base.endswith("/v1"):
+        base += "/v1"
+    return base
+
+
+def _extract_openai_text(data):
+    if data.get("output_text"):
+        return data["output_text"]
+
+    for item in data.get("output", []):
+        for content in item.get("content", []):
+            if isinstance(content, dict):
+                text = content.get("text")
+                if text:
+                    return text
+
+    choices = data.get("choices", [])
+    if choices:
+        message = choices[0].get("message", {})
+        content = message.get("content")
+        if isinstance(content, str):
+            return content
+        if isinstance(content, list):
+            for item in content:
+                if isinstance(item, dict):
+                    text = item.get("text")
+                    if text:
+                        return text
+
+    return ""
+
+
+def _extract_openai_text_from_sse(body_text):
+    last_response = None
+    deltas = []
+    for line in body_text.splitlines():
+        line = line.strip()
+        if not line.startswith("data:"):
+            continue
+        payload = line[len("data:"):].strip()
+        if not payload or payload == "[DONE]":
+            continue
+        try:
+            event = json.loads(payload)
+        except json.JSONDecodeError:
+            continue
+        event_type = event.get("type", "")
+        if event_type == "response.output_text.delta":
+            delta = event.get("delta")
+            if isinstance(delta, str):
+                deltas.append(delta)
+            continue
+        if event_type == "response.output_text.done":
+            text = event.get("text")
+            if isinstance(text, str) and text:
+                return text
+        part = event.get("part")
+        if isinstance(part, dict):
+            text = part.get("text")
+            if isinstance(text, str) and text:
+                return text
+        item = event.get("item")
+        if isinstance(item, dict):
+            text = _extract_openai_text({"output": [item]})
+            if text:
+                return text
+        response = event.get("response")
+        if isinstance(response, dict):
+            last_response = response
+            text = _extract_openai_text(response)
+            if text:
+                return text
+        text = _extract_openai_text(event)
+        if text:
+            return text
+    if deltas:
+        return "".join(deltas)
+    if isinstance(last_response, dict):
+        return _extract_openai_text(last_response)
+    return ""
+
+
+def _extract_openai_response_from_sse(body_text):
+    last_response = None
+    deltas = []
+    for line in body_text.splitlines():
+        line = line.strip()
+        if not line.startswith("data:"):
+            continue
+        payload = line[len("data:"):].strip()
+        if not payload or payload == "[DONE]":
+            continue
+        try:
+            event = json.loads(payload)
+        except json.JSONDecodeError:
+            continue
+        response = event.get("response")
+        if isinstance(response, dict):
+            last_response = response
+            if event.get("type") == "response.completed":
+                text = _extract_openai_text(response)
+                if text:
+                    return text, response
+        event_type = event.get("type", "")
+        if event_type == "response.output_text.delta":
+            delta = event.get("delta")
+            if isinstance(delta, str):
+                deltas.append(delta)
+        elif event_type == "response.output_text.done":
+            text = event.get("text")
+            if isinstance(text, str) and text:
+                return text, last_response or {}
+        else:
+            text = _extract_openai_text(event)
+            if text:
+                return text, event
+    if deltas:
+        return "".join(deltas), last_response or {}
+    if isinstance(last_response, dict):
+        return _extract_openai_text(last_response), last_response
+    return "", {}
+
+
+def _extract_usage_cache_details(data):
+    # 把不同 OpenAI-compatible 返回里的 usage 字段整理成统一结构，
+    # 让 runtime/trace/report 不需要关心 provider 细节。
+    usage = data.get("usage") or {}
+    input_tokens = usage.get("input_tokens", usage.get("prompt_tokens"))
+    output_tokens = usage.get("output_tokens", usage.get("completion_tokens"))
+    input_details = usage.get("input_tokens_details") or usage.get("prompt_tokens_details") or {}
+    cached_tokens = int(input_details.get("cached_tokens") or 0)
+    total_tokens = usage.get("total_tokens")
+    if total_tokens is None and isinstance(input_tokens, int) and isinstance(output_tokens, int):
+        total_tokens = input_tokens + output_tokens
+    return {
+        "input_tokens": input_tokens,
+        "output_tokens": output_tokens,
+        "total_tokens": total_tokens,
+        "cached_tokens": cached_tokens,
+        "cache_hit": cached_tokens > 0,
+    }
+
+
+class OpenAICompatibleModelClient:
+    supports_http_trace = True
+
+    def __init__(self, model, base_url, api_key, temperature, timeout):
+        self.model = model
+        self.base_url = _normalize_versioned_base_url(base_url)
+        self.api_key = api_key
+        self.temperature = temperature
+        self.timeout = timeout
+        # 当前只在明确支持 prompt cache 语义的后端上启用这条链路，
+        # 避免对不支持的后端传一个"看起来统一、其实没意义"的伪参数。
+        self.supports_prompt_cache = any(host in self.base_url for host in ("openai.com", "right.codes"))
+        self.last_completion_metadata = {}
+        self.provider_name = "openai"
+
+    def complete(
+        self,
+        prompt,
+        max_new_tokens,
+        prompt_cache_key=None,
+        prompt_cache_retention=None,
+        tools=None,
+        observations=None,
+        continuation=None,
+        trace_callback=None,
+    ):
+        """向 OpenAI-compatible `/responses` 接口发起一次模型调用。
+
+        为什么存在：
+        runtime 不应该知道 HTTP 细节、SSE 细节、usage 字段长什么样，
+        更不应该自己去判断 prompt cache 参数要不要带。这个函数把这些后端
+        细节都包起来，对上层暴露统一的 `complete()` 行为。
+
+        输入 / 输出：
+        - 输入：完整 prompt、最大输出 token，以及可选的 prompt cache 参数
+        - 输出：模型最终文本；同时把 usage / cached_tokens 等元数据写进
+          `self.last_completion_metadata`
+
+        在 agent 链路里的位置：
+        它位于 `Pico.ask()` 的模型调用阶段，是稳定前缀缓存复用链路真正
+        落到 provider API 的地方。
+        """
+        self.last_completion_metadata = {}
+        native = tools is not None
+        observations = list(observations or [])
+        continuation = dict(continuation or {})
+        request_input = [
+            {
+                "role": "user",
+                "content": [{"type": "input_text", "text": prompt}],
+            }
+        ]
+        if native and observations:
+            request_input = [
+                {
+                    "type": "function_call_output",
+                    "call_id": item["call_id"],
+                    "output": item["content"],
+                }
+                for item in observations
+            ]
+        payload = {
+            "model": self.model,
+            "input": request_input,
+            "max_output_tokens": max_new_tokens,
+            "stream": False,
+        }
+        if self.temperature is not None:
+            payload["temperature"] = self.temperature
+        if native:
+            payload["tools"] = openai_tool_definitions(tools)
+            previous_response_id = str(continuation.get("response_id", ""))
+            if previous_response_id:
+                payload["previous_response_id"] = previous_response_id
+        # runtime 传入的是"稳定前缀"的签名，而不是整段 prompt 的签名。
+        # 这样缓存复用针对的是稳定段，不会因为动态 history 每轮变化而失效。
+        if self.supports_prompt_cache and prompt_cache_key:
+            payload["prompt_cache_key"] = prompt_cache_key
+        if self.supports_prompt_cache and prompt_cache_retention:
+            payload["prompt_cache_retention"] = prompt_cache_retention
+
+        headers = {
+            "Content-Type": "application/json",
+            "Accept": "application/json",
+            "User-Agent": OPENAI_COMPATIBLE_USER_AGENT,
+        }
+        if self.api_key:
+            headers["Authorization"] = f"Bearer {self.api_key}"
+
+        request = urllib.request.Request(
+            self.base_url + "/responses",
+            data=json.dumps(payload).encode("utf-8"),
+            headers=headers,
+            method="POST",
+        )
+        attempts = 3
+        for attempt in range(attempts):
+            _trace_http(trace_callback, "model_http_request", request.full_url, attempt + 1, body=payload)
+            try:
+                with urllib.request.urlopen(request, timeout=self.timeout) as response:
+                    body_text = response.read().decode("utf-8")
+                    _trace_http(
+                        trace_callback, "model_http_response", request.full_url, attempt + 1,
+                        status=getattr(response, "status", None), body=body_text,
+                    )
+                    headers = getattr(response, "headers", {}) or {}
+                    content_type = headers.get("Content-Type", "")
+                break
+            except urllib.error.HTTPError as exc:
+                body = exc.read().decode("utf-8", errors="replace")
+                _trace_http(
+                    trace_callback, "model_http_response", request.full_url, attempt + 1,
+                    status=exc.code, body=body,
+                )
+                if exc.code >= 500 and attempt < attempts - 1:
+                    time.sleep(0.5 * (attempt + 1))
+                    continue
+                raise RuntimeError(f"OpenAI-compatible request failed with HTTP {exc.code}: {body}") from exc
+            except (urllib.error.URLError, RemoteDisconnected) as exc:
+                _trace_http(trace_callback, "model_http_error", request.full_url, attempt + 1, error=str(exc))
+                if attempt < attempts - 1:
+                    time.sleep(0.5 * (attempt + 1))
+                    continue
+                raise RuntimeError(
+                    "Could not reach the OpenAI-compatible backend.\n"
+                    f"Base URL: {self.base_url}\n"
+                    f"Model: {self.model}"
+                ) from exc
+            except OSError as exc:
+                _trace_http(trace_callback, "model_http_error", request.full_url, attempt + 1, error=str(exc))
+                raise
+
+        # 有些兼容后端返回普通 JSON，有些返回 SSE。
+        # 这里两种都接住，并尽量统一抽取文本和 usage/cache 元数据。
+        if content_type.startswith("text/event-stream") or body_text.lstrip().startswith("data:"):
+            text, response_data = _extract_openai_response_from_sse(body_text)
+            if isinstance(response_data, dict) and response_data:
+                # 这些元数据会一路传回 runtime，进入 trace 和 report，
+                # 用来观察 prompt cache 是否真的命中。
+                self.last_completion_metadata = {
+                    "prompt_cache_supported": self.supports_prompt_cache,
+                    "prompt_cache_key": prompt_cache_key,
+                    "prompt_cache_retention": prompt_cache_retention,
+                    **_extract_usage_cache_details(response_data),
+                }
+            if native and isinstance(response_data, dict) and response_data:
+                return ModelResponse(
+                    text=text,
+                    tool_calls=openai_tool_calls(response_data),
+                    continuation={"response_id": str(response_data.get("id", ""))},
+                    metadata=dict(self.last_completion_metadata),
+                )
+            if text:
+                return text
+            raise RuntimeError("OpenAI-compatible error: could not extract text from event stream response")
+
+        try:
+            data = json.loads(body_text)
+        except json.JSONDecodeError as exc:
+            raise RuntimeError(
+                "OpenAI-compatible error: backend returned non-JSON content that could not be parsed"
+            ) from exc
+        if data.get("error"):
+            raise RuntimeError(f"OpenAI-compatible error: {data['error']}")
+        self.last_completion_metadata = {
+            "prompt_cache_supported": self.supports_prompt_cache,
+            "prompt_cache_key": prompt_cache_key,
+            "prompt_cache_retention": prompt_cache_retention,
+            **_extract_usage_cache_details(data),
+        }
+        text = _extract_openai_text(data)
+        if native:
+            return ModelResponse(
+                text=text,
+                tool_calls=openai_tool_calls(data),
+                continuation={"response_id": str(data.get("id", ""))},
+                metadata=dict(self.last_completion_metadata),
+            )
+        return text
+
+
+def _extract_anthropic_text(data):
+    # print(data)
+    for item in data.get("content", []):
+        if isinstance(item, dict) and item.get("type") == "text":
+            text = item.get("text")
+            if isinstance(text, str) and text:
+                return text
+    return ""
+
+
+class AnthropicCompatibleModelClient:
+    supports_http_trace = True
+
+    def __init__(self, model, base_url, api_key, temperature, timeout):
+        self.model = model
+        self.base_url = _normalize_versioned_base_url(base_url)
+        self.api_key = api_key
+        self.temperature = temperature
+        self.timeout = timeout
+        self.supports_prompt_cache = False
+        self.last_completion_metadata = {}
+        self.provider_name = "anthropic"
+
+    def complete(
+        self,
+        prompt,
+        max_new_tokens,
+        prompt_cache_key=None,
+        prompt_cache_retention=None,
+        tools=None,
+        observations=None,
+        continuation=None,
+        trace_callback=None,
+    ):
+        # 为了保持统一接口，runtime 仍然会传缓存参数进来；
+        # 这里只是显式丢弃，因为当前 Anthropic-compatible 路径没有接缓存复用。
+        del prompt_cache_key, prompt_cache_retention
+        self.last_completion_metadata = {}
+        native = tools is not None
+        observations = list(observations or [])
+        continuation = dict(continuation or {})
+        messages = list(continuation.get("messages", []) or [])
+        if not messages:
+            messages = [
+                {
+                    "role": "user",
+                    "content": [{"type": "text", "text": prompt}],
+                }
+            ]
+        if native and observations:
+            messages.append(
+                {
+                    "role": "user",
+                    "content": [
+                        {
+                            "type": "tool_result",
+                            "tool_use_id": item["call_id"],
+                            "content": item["content"],
+                            "is_error": bool(item.get("is_error", False)),
+                        }
+                        for item in observations
+                    ],
+                }
+            )
+        payload = {
+            "model": self.model,
+            "messages": messages,
+            "max_tokens": max_new_tokens,
+            "stream": False,
+        }
+        if self.temperature is not None:
+            payload["temperature"] = self.temperature
+        if native:
+            payload["tools"] = anthropic_tool_definitions(tools)
+
+        headers = {
+            "Content-Type": "application/json",
+            "x-api-key": self.api_key,
+            "anthropic-version": "2023-06-01",
+        }
+
+        request = urllib.request.Request(
+            self.base_url + "/messages",
+            data=json.dumps(payload).encode("utf-8"),
+            headers=headers,
+            method="POST",
+        )
+        attempts = 3
+        last_content_types = []
+        for attempt in range(attempts):
+            _trace_http(trace_callback, "model_http_request", request.full_url, attempt + 1, body=payload)
+            try:
+                with urllib.request.urlopen(request, timeout=self.timeout) as response:
+                    body_text = response.read().decode("utf-8")
+                    _trace_http(
+                        trace_callback, "model_http_response", request.full_url, attempt + 1,
+                        status=getattr(response, "status", None), body=body_text,
+                    )
+            except urllib.error.HTTPError as exc:
+                body = exc.read().decode("utf-8", errors="replace")
+                _trace_http(
+                    trace_callback, "model_http_response", request.full_url, attempt + 1,
+                    status=exc.code, body=body,
+                )
+                if exc.code >= 500 and attempt < attempts - 1:
+                    time.sleep(0.5 * (attempt + 1))
+                    continue
+                raise RuntimeError(f"Anthropic-compatible request failed with HTTP {exc.code}: {body}") from exc
+            except (urllib.error.URLError, RemoteDisconnected) as exc:
+                _trace_http(trace_callback, "model_http_error", request.full_url, attempt + 1, error=str(exc))
+                if attempt < attempts - 1:
+                    time.sleep(0.5 * (attempt + 1))
+                    continue
+                raise RuntimeError(
+                    "Could not reach the Anthropic-compatible backend.\n"
+                    f"Base URL: {self.base_url}\n"
+                    f"Model: {self.model}"
+                ) from exc
+            except OSError as exc:
+                _trace_http(trace_callback, "model_http_error", request.full_url, attempt + 1, error=str(exc))
+                raise
+            try:
+                data = json.loads(body_text)
+            except json.JSONDecodeError as exc:
+                raise RuntimeError(
+                    "Anthropic-compatible error: backend returned non-JSON content that could not be parsed"
+                ) from exc
+            if data.get("error"):
+                raise RuntimeError(f"Anthropic-compatible error: {data['error']}")
+            self.last_completion_metadata = {
+                "prompt_cache_supported": False,
+                **_extract_usage_cache_details(data),
+            }
+            text = _extract_anthropic_text(data)
+            if native:
+                content = list(data.get("content", []) or [])
+                return ModelResponse(
+                    text=text,
+                    tool_calls=anthropic_tool_calls(data),
+                    continuation={
+                        "messages": messages + [{"role": "assistant", "content": content}]
+                    },
+                    metadata=dict(self.last_completion_metadata),
+                )
+            if text:
+                return text
+            last_content_types = [
+                str(item.get("type", "unknown"))
+                for item in data.get("content", [])
+                if isinstance(item, dict)
+            ]
+            if attempt < attempts - 1:
+                time.sleep(0.5 * (attempt + 1))
+                continue
+        types = ",".join(last_content_types) or "none"
+        raise RuntimeError(
+            "Anthropic-compatible error: response contained no final text "
+            f"after {attempts} attempts (content types: {types})"
+        )
````

## `page/core/providers/tool_calling.py` · 新增

[查看文件](../../page/core/providers/tool_calling.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/providers/tool_calling.py
@@ -0,0 +1,113 @@
+"""Provider-neutral native tool-calling data structures and adapters."""
+
+from dataclasses import asdict, dataclass, field
+import json
+
+
+@dataclass(frozen=True)
+class ToolCall:
+    call_id: str
+    name: str
+    arguments: dict
+
+    def to_dict(self):
+        return asdict(self)
+
+
+@dataclass(frozen=True)
+class ToolObservation:
+    call_id: str
+    name: str
+    content: str
+    is_error: bool = False
+
+    def to_dict(self):
+        return asdict(self)
+
+
+@dataclass
+class ModelResponse:
+    text: str = ""
+    tool_calls: list[ToolCall] = field(default_factory=list)
+    continuation: dict = field(default_factory=dict)
+    metadata: dict = field(default_factory=dict)
+
+
+def parse_json_arguments(value):
+    """Normalize provider arguments to a JSON object."""
+    if isinstance(value, dict):
+        return dict(value)
+    if not isinstance(value, str):
+        raise ValueError("tool arguments must be a JSON object")
+    try:
+        parsed = json.loads(value)
+    except json.JSONDecodeError as exc:
+        raise ValueError("tool arguments contain malformed JSON") from exc
+    if not isinstance(parsed, dict):
+        raise ValueError("tool arguments must be a JSON object")
+    return parsed
+
+
+def neutral_tool_definitions(tools):
+    return [
+        {
+            "name": name,
+            "description": str(tool.get("description", "")),
+            "input_schema": dict(tool["input_schema"]),
+        }
+        for name, tool in tools.items()
+    ]
+
+
+def openai_tool_definitions(tools):
+    return [
+        {
+            "type": "function",
+            "name": tool["name"],
+            "description": tool["description"],
+            "parameters": tool["input_schema"],
+            "strict": False,
+        }
+        for tool in tools
+    ]
+
+
+def anthropic_tool_definitions(tools):
+    return [
+        {
+            "name": tool["name"],
+            "description": tool["description"],
+            "input_schema": tool["input_schema"],
+        }
+        for tool in tools
+    ]
+
+
+def openai_tool_calls(data):
+    calls = []
+    for item in data.get("output", []):
+        if not isinstance(item, dict) or item.get("type") != "function_call":
+            continue
+        calls.append(
+            ToolCall(
+                call_id=str(item.get("call_id") or item.get("id") or ""),
+                name=str(item.get("name") or ""),
+                arguments=parse_json_arguments(item.get("arguments", {})),
+            )
+        )
+    return calls
+
+
+def anthropic_tool_calls(data):
+    calls = []
+    for item in data.get("content", []):
+        if not isinstance(item, dict) or item.get("type") != "tool_use":
+            continue
+        calls.append(
+            ToolCall(
+                call_id=str(item.get("id") or ""),
+                name=str(item.get("name") or ""),
+                arguments=parse_json_arguments(item.get("input", {})),
+            )
+        )
+    return calls
````

## `page/core/recovery/__init__.py` · 新增

[查看文件](../../page/core/recovery/__init__.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/recovery/__init__.py
@@ -0,0 +1 @@
+"""Recovery for the Page runtime."""
````

## `page/core/recovery/checkpoint.py` · 新增

[查看文件](../../page/core/recovery/checkpoint.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/recovery/checkpoint.py
@@ -0,0 +1,180 @@
+"""Checkpoint and resume-state helpers."""
+
+import uuid
+
+from ..context import memory as memorylib
+from ..workspace import clip, now
+
+CHECKPOINT_SCHEMA_VERSION = "phase1-v1"
+CHECKPOINT_NONE_STATUS = "no-checkpoint"
+CHECKPOINT_FULL_VALID_STATUS = "full-valid"
+CHECKPOINT_PARTIAL_STALE_STATUS = "partial-stale"
+CHECKPOINT_WORKSPACE_MISMATCH_STATUS = "workspace-mismatch"
+CHECKPOINT_SCHEMA_MISMATCH_STATUS = "schema-mismatch"
+
+RUNTIME_IDENTITY_KEYS = (
+    "cwd",
+    "model",
+    "model_client",
+    "approval_policy",
+    "read_only",
+    "tool_protocol",
+    "max_steps",
+    "max_new_tokens",
+    "feature_flags",
+    "shell_env_allowlist",
+    "workspace_fingerprint",
+    "tool_signature",
+)
+
+
+def current_runtime_identity(agent):
+    return {
+        "session_id": agent.session.get("id", ""),
+        "cwd": str(agent.root),
+        "model": str(getattr(agent.model_client, "model", "")),
+        "model_client": agent.model_client.__class__.__name__,
+        "approval_policy": agent.approval_policy,
+        "read_only": bool(agent.read_only),
+        "tool_protocol": agent.tool_protocol,
+        "max_steps": int(agent.max_steps),
+        "max_new_tokens": int(agent.max_new_tokens),
+        "feature_flags": dict(agent.feature_flags),
+        "shell_env_allowlist": list(agent.shell_env_allowlist),
+        "workspace_fingerprint": getattr(getattr(agent, "prefix_state", None), "workspace_fingerprint", agent.workspace.fingerprint()),
+        "tool_signature": agent.tool_signature(),
+    }
+
+
+def checkpoint_state(agent):
+    agent._ensure_session_shape()
+    return agent.session["checkpoints"]
+
+
+def current_checkpoint(agent):
+    state = checkpoint_state(agent)
+    checkpoint_id = str(state.get("current_id", "")).strip()
+    if not checkpoint_id:
+        return None
+    return state.get("items", {}).get(checkpoint_id)
+
+
+def evaluate_resume_state(agent):
+    previous_resume_state = dict(agent.session.get("resume_state", {}) or {})
+    invalidated = agent.invalidate_stale_memory()
+    checkpoint = current_checkpoint(agent)
+    status = CHECKPOINT_NONE_STATUS
+    stale_paths = list(invalidated)
+    mismatch_fields = []
+    if checkpoint:
+        if checkpoint.get("schema_version") != CHECKPOINT_SCHEMA_VERSION:
+            status = CHECKPOINT_SCHEMA_MISMATCH_STATUS
+        else:
+            for item in checkpoint.get("key_files", []):
+                path = str(item.get("path", "")).strip()
+                if not path:
+                    continue
+                expected = item.get("freshness")
+                current = memorylib.file_freshness(path, agent.root)
+                if expected != current and path not in stale_paths:
+                    stale_paths.append(path)
+            saved_identity = dict(checkpoint.get("runtime_identity", {}) or agent.session.get("runtime_identity", {}) or {})
+            current_identity = current_runtime_identity(agent)
+            for key in RUNTIME_IDENTITY_KEYS:
+                if key not in saved_identity:
+                    continue
+                if saved_identity.get(key) != current_identity.get(key):
+                    mismatch_fields.append(key)
+            mismatch_fields.sort()
+            if stale_paths:
+                status = CHECKPOINT_PARTIAL_STALE_STATUS
+            elif mismatch_fields:
+                status = CHECKPOINT_WORKSPACE_MISMATCH_STATUS
+            else:
+                status = CHECKPOINT_FULL_VALID_STATUS
+
+    resume_state = {
+        "status": status,
+        "stale_paths": stale_paths,
+        "runtime_identity_mismatch_fields": mismatch_fields,
+        "stale_summary_invalidations": max(
+            len(invalidated),
+            int(previous_resume_state.get("stale_summary_invalidations", 0))
+            if status == CHECKPOINT_PARTIAL_STALE_STATUS
+            else 0,
+        ),
+    }
+    agent.session["resume_state"] = resume_state
+    agent.session["runtime_identity"] = current_runtime_identity(agent)
+    return resume_state
+
+
+def render_checkpoint_text(agent):
+    checkpoint = current_checkpoint(agent)
+    if not checkpoint:
+        return ""
+    lines = [
+        "Task checkpoint:",
+        f"- Resume status: {agent.resume_state.get('status', CHECKPOINT_NONE_STATUS)}",
+        f"- Current goal: {checkpoint.get('current_goal', '-') or '-'}",
+        f"- Current blocker: {checkpoint.get('current_blocker', '-') or '-'}",
+        f"- Next step: {checkpoint.get('next_step', '-') or '-'}",
+    ]
+    key_files = [str(item.get("path", "")).strip() for item in checkpoint.get("key_files", []) if str(item.get("path", "")).strip()]
+    lines.append(f"- Key files: {', '.join(key_files) or '-'}")
+    if checkpoint.get("completed"):
+        lines.append("- Completed: " + " | ".join(str(item) for item in checkpoint.get("completed", [])))
+    if checkpoint.get("excluded"):
+        lines.append("- Excluded: " + " | ".join(str(item) for item in checkpoint.get("excluded", [])))
+    if agent.resume_state.get("stale_paths"):
+        lines.append("- Stale paths: " + ", ".join(agent.resume_state["stale_paths"]))
+    summary = str(checkpoint.get("summary", "")).strip()
+    if summary:
+        lines.append(f"- Summary: {summary}")
+    return "\n".join(lines)
+
+
+def infer_next_step(task_state):
+    if task_state.status == "completed":
+        return "No next step recorded."
+    if task_state.stop_reason == "step_limit_reached":
+        return "Resume from the latest checkpoint and continue the task."
+    if task_state.last_tool:
+        return f"Decide the next action after {task_state.last_tool}."
+    return "Continue the task from the latest checkpoint."
+
+
+def create_checkpoint(agent, task_state, user_message, trigger):
+    state = checkpoint_state(agent)
+    current = current_checkpoint(agent)
+    checkpoint_id = "ckpt_" + uuid.uuid4().hex[:8]
+    key_files = []
+    freshness = {}
+    for path in agent.memory.to_dict()["working"]["recent_files"]:
+        file_freshness = memorylib.file_freshness(path, agent.root)
+        freshness[path] = file_freshness
+        key_files.append({"path": path, "freshness": file_freshness})
+    checkpoint = {
+        "checkpoint_id": checkpoint_id,
+        "parent_checkpoint_id": current.get("checkpoint_id", "") if current else "",
+        "run_id": task_state.run_id,
+        "task_id": task_state.task_id,
+        "schema_version": CHECKPOINT_SCHEMA_VERSION,
+        "created_at": now(),
+        "current_goal": str(user_message),
+        "completed": [task_state.final_answer] if task_state.final_answer else [],
+        "excluded": [],
+        "current_blocker": "" if str(task_state.stop_reason or "") in ("", "final_answer_returned") else str(task_state.stop_reason),
+        "next_step": infer_next_step(task_state),
+        "key_files": key_files,
+        "freshness": freshness,
+        "summary": f"{trigger}: {clip(str(user_message), 120)}",
+        "runtime_identity": current_runtime_identity(agent),
+        "action_ids": sorted(agent.action_journal.state.get("items", {}).keys()) if hasattr(agent, "action_journal") else [],
+    }
+    state["items"][checkpoint_id] = checkpoint
+    state["current_id"] = checkpoint_id
+    task_state.checkpoint_id = checkpoint_id
+    agent.session["runtime_identity"] = checkpoint["runtime_identity"]
+    agent.session_path = agent.session_store.save(agent.session)
+    return checkpoint
````

## `page/core/runtime.py` · 新增

[查看文件](../../page/core/runtime.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/runtime.py
@@ -0,0 +1,919 @@
+"""Agent 运行时核心逻辑。
+
+Page 就是包在模型外面的控制循环：负责组 prompt、解析模型输出、
+校验并执行工具、写 trace、更新工作记忆，以及在合适的时候停下来。
+"""
+
+import json
+import hashlib
+import os
+import re
+import uuid
+from datetime import datetime
+from pathlib import Path
+
+from .recovery import checkpoint as checkpointlib
+from .durability.action_journal import ActionJournal, InjectedCrash
+from .context import memory as memorylib
+from .tools import security as securitylib
+from .context.manager import ContextManager
+from .recovery.checkpoint import CHECKPOINT_NONE_STATUS
+from .context.prompt_prefix import build_prompt_prefix, tool_signature
+from .providers.tool_calling import ModelResponse, ToolObservation, neutral_tool_definitions
+from .observability.run_store import RunStore
+from .tools.security import REDACTED_VALUE
+from .durability.session_store import SessionStore
+from .tools.tool_context import ToolContext
+from .tools.tool_executor import ToolExecutor
+from .tools import registry as toolkit
+from .workspace import IGNORED_PATH_NAMES, MAX_HISTORY, WorkspaceContext, clip, now
+
+DEFAULT_SHELL_ENV_ALLOWLIST = ("HOME", "LANG", "LC_ALL", "LC_CTYPE", "LOGNAME", "PATH", "PWD", "SHELL", "TERM", "TMPDIR", "TMP", "TEMP", "USER")
+DEFAULT_FEATURE_FLAGS = {
+    "memory": True,
+    "relevant_memory": True,
+    "context_reduction": True,
+    "prompt_cache": True,
+}
+DURABLE_MEMORY_INTENT_PATTERN = re.compile(r"(?i)\b(capture|remember|save|store|persist|note)\b")
+DURABLE_MEMORY_INTENT_ZH_PATTERN = re.compile(r"(记住|保存|记录|沉淀|长期记忆|持久记忆)")
+DURABLE_MEMORY_LINE_PATTERNS = (
+    ("project-conventions", re.compile(r"(?i)^Project convention:\s*(.+)$")),
+    ("key-decisions", re.compile(r"(?i)^Decision:\s*(.+)$")),
+    ("dependency-facts", re.compile(r"(?i)^Dependency:\s*(.+)$")),
+    ("user-preferences", re.compile(r"(?i)^Preference:\s*(.+)$")),
+    ("project-conventions", re.compile(r"^项目约定：\s*(.+)$")),
+    ("key-decisions", re.compile(r"^决策：\s*(.+)$")),
+    ("dependency-facts", re.compile(r"^依赖：\s*(.+)$")),
+    ("user-preferences", re.compile(r"^偏好：\s*(.+)$")),
+)
+SECRET_SHAPED_TEXT_PATTERN = re.compile(r"(?i)(\b(api[_ -]?key|token|secret|password)\b|sk-[A-Za-z0-9_-]{6,})")
+
+__all__ = ["Page", "SessionStore"]
+
+
+class Page:
+    def __init__(
+        self,
+        model_client,
+        workspace,
+        session_store,
+        session=None,
+        run_store=None,
+        approval_policy="ask",
+        max_steps=6,
+        max_new_tokens=512,
+        depth=0,
+        max_depth=1,
+        read_only=False,
+        shell_env_allowlist=None,
+        secret_env_names=None,
+        feature_flags=None,
+        allowed_tools=None,
+        tool_protocol="text",
+        resume_mode="guarded",
+        fault_injection=None,
+        trace_detail=False,
+    ):
+        self.model_client = model_client
+        self.workspace = workspace
+        self.root = Path(workspace.repo_root)
+        self.session_store = session_store
+        self.approval_policy = approval_policy
+        self.max_steps = max_steps
+        self.max_new_tokens = max_new_tokens
+        self.depth = depth
+        self.max_depth = max_depth
+        self.read_only = read_only
+        self.shell_env_allowlist = tuple(shell_env_allowlist or DEFAULT_SHELL_ENV_ALLOWLIST)
+        self.secret_env_names = {str(name).upper() for name in (secret_env_names or ())}
+        self.feature_flags = dict(DEFAULT_FEATURE_FLAGS)
+        if feature_flags:
+            self.feature_flags.update({str(key): bool(value) for key, value in feature_flags.items()})
+        self.allowed_tools = self._normalize_allowed_tools(allowed_tools)
+        self.tool_protocol = str(tool_protocol or "text").strip().lower()
+        if self.tool_protocol not in {"text", "native"}:
+            raise ValueError("tool_protocol must be 'text' or 'native'")
+        self.resume_mode = str(resume_mode or "guarded").strip().lower()
+        if self.resume_mode not in {"guarded", "blind"}:
+            raise ValueError("resume_mode must be 'guarded' or 'blind'")
+        self.fault_injection = str(fault_injection or "").strip()
+        self.trace_detail = trace_detail
+        self._fault_injection_consumed = False
+        self.run_store = run_store or RunStore(Path(workspace.repo_root) / ".page" / "runs")
+        self.session = session or {
+            "id": datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6],
+            "created_at": now(),
+            "workspace_root": workspace.repo_root,
+            "history": [],
+            "memory": memorylib.default_memory_state(),
+        }
+        self._ensure_session_shape()
+        self.memory = memorylib.LayeredMemory(
+            self.session.setdefault("memory", memorylib.default_memory_state()),
+            workspace_root=self.root,
+        )
+        self.session["memory"] = self.memory.to_dict()
+        self.tools = self._apply_tool_allowlist(self.build_tools())
+        self.tool_executor = ToolExecutor(self)
+        self.action_journal = ActionJournal(self)
+        self.prefix_state = self.build_prefix()
+        self.prefix = self.prefix_state.text
+        self.context_manager = ContextManager(self)
+        self.resume_state = self.evaluate_resume_state()
+        self.recovery_decision = self.action_journal.reconcile_all(self.resume_state.get("status", ""))
+        self.session_path = self.session_store.save(self.session)
+        self.current_task_state = None
+        self.current_run_dir = None
+        self.last_prompt_metadata = {}
+        self.last_completion_metadata = {}
+        self.last_durable_promotions = []
+        self.last_durable_rejections = []
+        self.last_durable_superseded = []
+        self._last_tool_result_metadata = {}
+        self._last_prefix_refresh = {
+            "workspace_changed": False,
+            "prefix_changed": False,
+        }
+
+    @classmethod
+    def from_session(cls, model_client, workspace, session_store, session_id, **kwargs):
+        return cls(
+            model_client=model_client,
+            workspace=workspace,
+            session_store=session_store,
+            session=session_store.load(session_id),
+            **kwargs,
+        )
+
+    def _ensure_session_shape(self):
+        self.session.setdefault("history", [])
+        self.session.setdefault("memory", memorylib.default_memory_state())
+        checkpoints = self.session.setdefault("checkpoints", {})
+        if not isinstance(checkpoints, dict):
+            checkpoints = {}
+            self.session["checkpoints"] = checkpoints
+        checkpoints.setdefault("current_id", "")
+        checkpoints.setdefault("items", {})
+        runtime_identity = self.session.setdefault("runtime_identity", {})
+        if not isinstance(runtime_identity, dict):
+            self.session["runtime_identity"] = {}
+        resume_state = self.session.setdefault("resume_state", {})
+        if not isinstance(resume_state, dict):
+            self.session["resume_state"] = {}
+        journal = self.session.setdefault("action_journal", {})
+        if not isinstance(journal, dict):
+            self.session["action_journal"] = {}
+        native_state = self.session.setdefault("native_tool_state", {})
+        if not isinstance(native_state, dict):
+            self.session["native_tool_state"] = {}
+
+    def current_runtime_identity(self):
+        return checkpointlib.current_runtime_identity(self)
+
+    def checkpoint_state(self):
+        return checkpointlib.checkpoint_state(self)
+
+    def current_checkpoint(self):
+        return checkpointlib.current_checkpoint(self)
+
+    def invalidate_stale_memory(self):
+        invalidated = self.memory.invalidate_stale_file_summaries()
+        self.session["memory"] = self.memory.to_dict()
+        return invalidated
+
+    def evaluate_resume_state(self):
+        if getattr(self, "resume_mode", "guarded") == "blind":
+            state = {
+                "status": "blind-unchecked",
+                "stale_paths": [],
+                "runtime_identity_mismatch_fields": [],
+                "stale_summary_invalidations": 0,
+            }
+            self.session["resume_state"] = state
+            return state
+        return checkpointlib.evaluate_resume_state(self)
+
+    def render_checkpoint_text(self):
+        return checkpointlib.render_checkpoint_text(self)
+
+    def render_recovery_text(self):
+        decision = dict(getattr(self, "recovery_decision", {}) or self.session.get("recovery_decision", {}) or {})
+        if not decision:
+            return ""
+        action_fields = (
+            "skipped_actions",
+            "reconciled_actions",
+            "retryable_actions",
+            "manual_review_actions",
+        )
+        if decision.get("resume_status") in {"", "no-checkpoint"} and not any(decision.get(key) for key in action_fields):
+            return ""
+        lines = [
+            "Recovery decision:",
+            f"- Mode: {decision.get('mode', 'guarded_resume')}",
+            f"- Decision: {decision.get('decision', 'continue')}",
+            f"- Reason: {decision.get('reason', '-')}",
+        ]
+        for key, label in (
+            ("reconciled_actions", "Reconciled actions"),
+            ("retryable_actions", "Retryable actions"),
+            ("manual_review_actions", "Manual review actions"),
+        ):
+            values = list(decision.get(key, []) or [])
+            if values:
+                lines.append(f"- {label}: {', '.join(values)}")
+        return "\n".join(lines)
+
+    def maybe_inject_fault(self, stage):
+        if self._fault_injection_consumed or self.fault_injection != str(stage):
+            return
+        self._fault_injection_consumed = True
+        raise InjectedCrash(f"injected crash at {stage}")
+
+    @staticmethod
+    def remember(bucket, item, limit):
+        if not item:
+            return
+        if item in bucket:
+            bucket.remove(item)
+        bucket.append(item)
+        del bucket[:-limit]
+
+    def build_tools(self):
+        return toolkit.build_tool_registry(self.tool_context())
+
+    @staticmethod
+    def _normalize_allowed_tools(allowed_tools):
+        if allowed_tools is None:
+            return None
+        normalized = tuple(str(name).strip() for name in allowed_tools)
+        if not normalized or any(not name for name in normalized):
+            raise ValueError("allowed_tools must be a non-empty sequence of tool names")
+        return normalized
+
+    def _apply_tool_allowlist(self, tools):
+        if self.allowed_tools is None:
+            return tools
+        legal_names = toolkit.legal_tool_names()
+        unknown = [name for name in self.allowed_tools if name not in legal_names]
+        if unknown:
+            raise ValueError(f"unknown allowed tool: {', '.join(unknown)}")
+        allowed = set(self.allowed_tools)
+        return {
+            name: tool
+            for name, tool in tools.items()
+            if name in allowed
+        }
+
+    def tool_signature(self):
+        return tool_signature(self.tools)
+
+    def build_prefix(self):
+        return build_prompt_prefix(
+            workspace=self.workspace,
+            tools=self.tools,
+            tool_protocol=self.tool_protocol,
+        )
+
+    def model_request_kwargs(self):
+        if self.tool_protocol != "native":
+            return {}
+        state = dict(self.session.get("native_tool_state", {}) or {})
+        return {
+            "tools": neutral_tool_definitions(self.tools),
+            "observations": list(state.get("observations", []) or []),
+            "continuation": dict(state.get("continuation", {}) or {}),
+        }
+
+    def accept_model_response(self, response):
+        if self.tool_protocol != "native" or not isinstance(response, ModelResponse):
+            return
+        self.session["native_tool_state"] = {
+            "continuation": dict(response.continuation or {}),
+            "observations": [],
+        }
+        self.session_path = self.session_store.save(self.session)
+
+    def record_native_tool_observation(self, call_id, name, content, is_error=False):
+        if self.tool_protocol != "native":
+            return
+        state = self.session.setdefault("native_tool_state", {})
+        state["observations"] = [
+            ToolObservation(
+                call_id=str(call_id or ""),
+                name=str(name or ""),
+                content=str(content),
+                is_error=bool(is_error),
+            ).to_dict()
+        ]
+        self.session_path = self.session_store.save(self.session)
+
+    def clear_native_tool_state(self):
+        if self.session.get("native_tool_state"):
+            self.session["native_tool_state"] = {}
+            self.session_path = self.session_store.save(self.session)
+
+    def _apply_prefix_state(self, prefix_state):
+        self.prefix_state = prefix_state
+        self.prefix = prefix_state.text
+
+    def refresh_prefix(self, force=False):
+        previous_hash = getattr(getattr(self, "prefix_state", None), "hash", None)
+        previous_workspace_fingerprint = getattr(getattr(self, "prefix_state", None), "workspace_fingerprint", None)
+
+        # 工作区事实相对稳定，所以这里按整体刷新；
+        # 只有这些事实真的变化了，才重建完整 prefix。
+        refreshed_workspace = WorkspaceContext.build(self.root)
+        refreshed_workspace_fingerprint = refreshed_workspace.fingerprint()
+        workspace_changed = force or refreshed_workspace_fingerprint != previous_workspace_fingerprint
+        if workspace_changed:
+            self.workspace = refreshed_workspace
+
+        prefix_state = self.build_prefix() if workspace_changed or force or previous_hash is None else self.prefix_state
+        prefix_changed = force or previous_hash != prefix_state.hash
+        if prefix_changed:
+            self._apply_prefix_state(prefix_state)
+
+        self._last_prefix_refresh = {
+            "workspace_changed": workspace_changed,
+            "prefix_changed": prefix_changed,
+        }
+        return dict(self._last_prefix_refresh)
+
+    def memory_text(self):
+        return self.memory.render_memory_text()
+
+    def history_text(self):
+        history = self.session["history"]
+        if not history:
+            return "- empty"
+
+        lines = []
+        seen_reads = set()
+        recent_start = max(0, len(history) - 6)
+        for index, item in enumerate(history):
+            recent = index >= recent_start
+            if item["role"] == "tool" and item["name"] == "read_file" and not recent:
+                path = str(item["args"].get("path", ""))
+                if path in seen_reads:
+                    continue
+                seen_reads.add(path)
+
+            if item["role"] == "tool":
+                limit = 900 if recent else 180
+                lines.append(f"[tool:{item['name']}] {json.dumps(item['args'], sort_keys=True)}")
+                lines.append(clip(item["content"], limit))
+            else:
+                limit = 900 if recent else 220
+                lines.append(f"[{item['role']}] {clip(item['content'], limit)}")
+
+        return clip("\n".join(lines), MAX_HISTORY)
+
+    def feature_enabled(self, name):
+        return bool(self.feature_flags.get(str(name), False))
+
+    def prompt(self, user_message):
+        prompt, _ = self._build_prompt_and_metadata(user_message)
+        return prompt
+
+    def record(self, item):
+        self.session["history"].append(item)
+        self.session_path = self.session_store.save(self.session)
+
+    @staticmethod
+    def looks_sensitive_env_name(name):
+        return securitylib.looks_sensitive_env_name(name)
+
+    def is_secret_env_name(self, name):
+        return securitylib.is_secret_env_name(name, secret_env_names=self.secret_env_names)
+
+    def configured_secret_env_items(self):
+        return securitylib.configured_secret_env_items(secret_env_names=self.secret_env_names)
+
+    def detected_secret_env_items(self):
+        return securitylib.detected_secret_env_items(secret_env_names=self.secret_env_names)
+
+    def secret_env_summary(self):
+        return securitylib.secret_env_summary(secret_env_names=self.secret_env_names)
+
+    def detected_secret_env_summary(self):
+        return securitylib.detected_secret_env_summary(secret_env_names=self.secret_env_names)
+
+    def redact_text(self, text):
+        return securitylib.redact_text(text, secret_env_names=self.secret_env_names)
+
+    def redact_artifact(self, value, key=None):
+        return securitylib.redact_artifact(value, key=key, secret_env_names=self.secret_env_names)
+
+    def shell_env(self):
+        return securitylib.shell_env(allowlist=self.shell_env_allowlist, root=self.root)
+
+    def prompt_metadata(self, user_message, prompt):
+        _, metadata = self._build_prompt_and_metadata(user_message)
+        return metadata
+
+    def _build_prompt_and_metadata(self, user_message):
+        refresh = self.refresh_prefix()
+        self.resume_state = self.evaluate_resume_state()
+        self.recovery_decision = self.action_journal.reconcile_all(self.resume_state.get("status", ""))
+        prompt, metadata = self.context_manager.build(user_message)
+        # 这里把“这轮 prompt 是怎么拼出来的”连同缓存相关状态一起记下来，
+        # 后面 trace/report 才能解释清楚：为什么这一轮 prefix 变了、缓存有没有命中。
+        metadata.update(
+            {
+                "prefix_chars": len(self.prefix),
+                "workspace_chars": len(self.workspace.text()),
+                "memory_chars": len(self.memory_text()),
+                "history_chars": len(self.history_text()),
+                "request_chars": len(user_message),
+                "tool_count": len(self.tools),
+                "workspace_docs": len(self.workspace.project_docs),
+                "recent_commits": len(self.workspace.recent_commits),
+                "prefix_hash": self.prefix_state.hash,
+                "prompt_cache_key": self.prefix_state.hash,
+                "workspace_fingerprint": self.prefix_state.workspace_fingerprint,
+                "tool_signature": self.prefix_state.tool_signature,
+                "workspace_changed": refresh["workspace_changed"],
+                "prefix_changed": refresh["prefix_changed"],
+                "prompt_cache_supported": bool(getattr(self.model_client, "supports_prompt_cache", False)),
+                "resume_status": self.resume_state.get("status", CHECKPOINT_NONE_STATUS),
+                "stale_summary_invalidations": int(self.resume_state.get("stale_summary_invalidations", 0)),
+                "stale_paths": list(self.resume_state.get("stale_paths", [])),
+                "runtime_identity_mismatch_fields": list(self.resume_state.get("runtime_identity_mismatch_fields", [])),
+                "recovery_decision": dict(self.recovery_decision),
+            }
+        )
+        metadata.update(self.detected_secret_env_summary())
+        return prompt, metadata
+
+    def emit_trace(self, task_state, event, payload=None):
+        payload = self.redact_artifact(payload or {})
+        payload["event"] = event
+        payload["created_at"] = now()
+        # trace 是运行中的逐事件时间线，适合回答“这一轮 agent 到底做了什么”。
+        self.run_store.append_trace(task_state, payload)
+        return payload
+
+    def capture_workspace_snapshot(self):
+        snapshot = {}
+        for path in self.root.rglob("*"):
+            try:
+                relative_parts = path.relative_to(self.root).parts
+            except ValueError:
+                continue
+            if any(part in IGNORED_PATH_NAMES for part in relative_parts):
+                continue
+            if not path.is_file():
+                continue
+            try:
+                snapshot[path.relative_to(self.root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
+            except Exception:
+                continue
+        return snapshot
+
+    @staticmethod
+    def diff_workspace_snapshots(before, after):
+        changed_paths = []
+        summaries = []
+        all_paths = sorted(set(before) | set(after))
+        for path in all_paths:
+            if before.get(path) == after.get(path):
+                continue
+            changed_paths.append(path)
+            if path not in before:
+                summaries.append(f"created:{path}")
+            elif path not in after:
+                summaries.append(f"deleted:{path}")
+            else:
+                summaries.append(f"modified:{path}")
+        return changed_paths, summaries
+
+    def create_checkpoint(self, task_state, user_message, trigger):
+        return checkpointlib.create_checkpoint(self, task_state, user_message, trigger)
+
+    def infer_next_step(self, task_state):
+        return checkpointlib.infer_next_step(task_state)
+
+    def update_memory_after_tool(self, name, args, result):
+        """把少量高价值工具结果沉淀到 working memory。
+
+        为什么存在：
+        并不是每个工具结果都值得长期带进下一轮 prompt。完整结果已经进了
+        `history`，这里只挑少量“下一轮大概率还会用到”的事实做提纯，
+        例如最近读写过哪些文件、某个文件读出来的短摘要。
+
+        输入 / 输出：
+        - 输入：工具名 `name`、参数 `args`、执行结果 `result`
+        - 输出：无显式返回值，副作用是更新 `self.memory`
+
+        在 agent 链路里的位置：
+        它发生在 `run_tool()` 真正执行完工具之后、下一轮 prompt 组装之前。
+        也就是说：工具结果先进入完整历史，再由这个函数择优沉淀成轻量记忆。
+        """
+        if not self.feature_enabled("memory"):
+            return
+        path = args.get("path")
+        if not path:
+            return
+
+        canonical_path = self.memory.canonical_path(path)
+        # 不是所有工具结果都进入工作记忆。
+        # 读文件会生成摘要；写文件/patch 会让旧摘要失效，因为它们可能过期了。
+        if name in {"read_file", "write_file", "patch_file"}:
+            self.memory.remember_file(canonical_path)
+        if name == "read_file":
+            summary = memorylib.summarize_read_result(result)
+            self.memory.set_file_summary(canonical_path, summary)
+            self.memory.append_note(summary, tags=(canonical_path,), source=canonical_path)
+        elif name in {"write_file", "patch_file"}:
+            self.memory.invalidate_file_summary(canonical_path)
+
+    def note_tool(self, name, args, result):
+        self.update_memory_after_tool(name, args, result)
+
+    def record_process_note_for_tool(self, name, metadata):
+        status = str(metadata.get("tool_status", "")).strip()
+        if status not in {"partial_success", "error", "rejected"}:
+            return
+        affected_paths = [str(path).strip() for path in metadata.get("affected_paths", []) if str(path).strip()]
+        path_text = ", ".join(affected_paths) or "workspace"
+        if status == "partial_success":
+            text = f"{name} partial_success on {path_text}; inspect diff before retry"
+        elif status == "error":
+            text = f"{name} error on {path_text}; check the failure before retry"
+        else:
+            text = f"{name} rejected; choose a different action before retry"
+        tags = ["process", status, *affected_paths]
+        self.memory.append_note(text, tags=tuple(tags), source=name, kind="process")
+        self.session["memory"] = self.memory.to_dict()
+
+    def reject_durable_reason(self, note_text):
+        text = str(note_text or "").strip()
+        lowered = text.lower()
+        if not text:
+            return "empty"
+        if REDACTED_VALUE in text or SECRET_SHAPED_TEXT_PATTERN.search(text):
+            return "secret_shaped"
+        checkpoint_like_prefixes = (
+            "current goal",
+            "current blocker",
+            "next step",
+            "current phase",
+            "key files",
+            "freshness",
+            "当前目标",
+            "当前卡点",
+            "下一步",
+            "当前阶段",
+            "关键文件",
+            "已完成",
+            "已排除",
+        )
+        if any(lowered.startswith(prefix) for prefix in checkpoint_like_prefixes):
+            return "transient_task_state"
+        if re.search(r"(?i)\b(stdout|stderr|traceback|exit_code)\b", text) or len(text) > 220:
+            return "noisy_output"
+        return ""
+
+    def extract_durable_promotions(self, user_message, final_answer):
+        user_text = str(user_message or "")
+        if not (DURABLE_MEMORY_INTENT_PATTERN.search(user_text) or DURABLE_MEMORY_INTENT_ZH_PATTERN.search(user_text)):
+            return [], []
+        promotions = []
+        rejections = []
+        for line in str(final_answer or "").splitlines():
+            text = line.strip()
+            if not text or REDACTED_VALUE in text:
+                continue
+            for topic, pattern in DURABLE_MEMORY_LINE_PATTERNS:
+                match = pattern.match(text)
+                if not match:
+                    continue
+                note_text = match.group(1).strip()
+                if note_text:
+                    reason = self.reject_durable_reason(note_text)
+                    if reason:
+                        rejections.append(f"{topic}:{reason}")
+                        break
+                    promotions.append((topic, note_text))
+                break
+        return promotions, rejections
+
+    def promote_durable_memory(self, user_message, final_answer):
+        promotions, rejections = self.extract_durable_promotions(user_message, final_answer)
+        promoted, superseded = self.memory.promote_durable(promotions)
+        self.session["memory"] = self.memory.to_dict()
+        self.last_durable_promotions = promoted
+        self.last_durable_rejections = rejections
+        self.last_durable_superseded = superseded
+        return promoted, rejections, superseded
+
+    def ask(self, user_message):
+        from .agent_loop import AgentLoop
+
+        return AgentLoop(self).run(user_message)
+
+    def execute_tool(self, name, args):
+        result = self.tool_executor.execute(name, args)
+        self._last_tool_result_metadata = dict(result.metadata)
+        return result
+
+    def run_tool(self, name, args):
+        """执行一次工具调用，并在执行前后套上完整护栏。
+
+        为什么存在：
+        在 agent 系统里，真正危险的不是“模型会不会想调用工具”，而是
+        “平台有没有在执行前把边界守住”。这个函数就是工具层的总闸口：
+        所有工具调用都必须先经过它，不能让模型直接碰到底层函数。
+
+        输入 / 输出：
+        - 输入：工具名 `name`，参数字典 `args`
+        - 输出：字符串结果。无论是成功结果还是错误信息，都会统一返回文本，
+          这样模型下一轮都能继续消费这份反馈。
+
+        在 agent 链路里的位置：
+        它位于 `ask()` 的“模型决定要调用工具”之后，是控制循环里真正把模型
+        意图落到外部世界的一步。因此这里串起了几乎所有安全与可控设计：
+        工具是否存在、参数是否合法、是否重复、是否需要审批、执行结果是否裁剪、
+        是否需要回写记忆。
+        """
+        return self.execute_tool(name, args).content
+
+    def repeated_tool_call(self, name, args):
+        # agent 很常见的一种坏循环，是在没有新信息的情况下反复发起同一调用。
+        # 这里提前挡掉最简单的这种循环。
+        tool_events = [item for item in self.session["history"] if item["role"] == "tool"]
+        if len(tool_events) < 2:
+            return False
+        recent = tool_events[-2:]
+        return all(item["name"] == name and item["args"] == args for item in recent)
+
+    @staticmethod
+    def new_task_id():
+        return "task_" + datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]
+
+    @staticmethod
+    def new_run_id():
+        return "run_" + datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]
+
+    def build_report(self, task_state):
+        # report 是一次运行的最终摘要；
+        # 和 trace 的区别在于，trace 关注过程，report 关注结果与关键指标。
+        return {
+            "run_id": task_state.run_id,
+            "task_id": task_state.task_id,
+            "status": task_state.status,
+            "stop_reason": task_state.stop_reason,
+            "final_answer": task_state.final_answer,
+            "tool_steps": task_state.tool_steps,
+            "attempts": task_state.attempts,
+            "checkpoint_id": task_state.checkpoint_id,
+            "resume_status": task_state.resume_status,
+            "task_state": task_state.to_dict(),
+            "prompt_metadata": self.last_prompt_metadata,
+            "durable_promotions": list(self.last_durable_promotions),
+            "durable_rejections": list(self.last_durable_rejections),
+            "durable_superseded": list(self.last_durable_superseded),
+            "redacted_env": self.detected_secret_env_summary(),
+            "action_journal": self.redact_artifact(self.action_journal.summary()),
+            "recovery_decision": self.redact_artifact(dict(self.recovery_decision)),
+            "tool_protocol": self.tool_protocol,
+            "tool_signature": self.tool_signature(),
+            "provider": getattr(self.model_client, "provider_name", type(self.model_client).__name__),
+            "model": getattr(self.model_client, "model", ""),
+        }
+
+    def tool_example(self, name):
+        return toolkit.tool_example(name)
+
+    def validate_tool(self, name, args):
+        """把通用工具校验和 runtime 级额外约束串起来。"""
+        toolkit.validate_tool(self.tool_context(), name, args)
+
+    def tool_context(self):
+        return ToolContext(
+            root=self.root,
+            path_resolver=self.path,
+            shell_env_provider=self.shell_env,
+            depth=self.depth,
+            max_depth=self.max_depth,
+            spawn_delegate=self.spawn_delegate,
+        )
+
+    def spawn_delegate(self, args):
+        task = str(args.get("task", "")).strip()
+        child = Page(
+            model_client=self.model_client,
+            workspace=self.workspace,
+            session_store=self.session_store,
+            run_store=self.run_store,
+            approval_policy="never",
+            max_steps=int(args.get("max_steps", 3)),
+            max_new_tokens=self.max_new_tokens,
+            depth=self.depth + 1,
+            max_depth=self.max_depth,
+            read_only=True,
+            secret_env_names=self.secret_env_names,
+            shell_env_allowlist=self.shell_env_allowlist,
+            tool_protocol=self.tool_protocol,
+            trace_detail=self.trace_detail,
+        )
+        # 委派的目标是“调查”，不是“放权执行”。
+        # 子 agent 以只读方式运行、步数更少，最后只把结论文本返回给父 agent。
+        child.session["memory"]["task"] = task
+        child.session["memory"]["notes"] = [clip(self.history_text(), 300)]
+        return "delegate_result:\n" + child.ask(task)
+
+    def tool_list_files(self, args):
+        return toolkit.tool_list_files(self.tool_context(), args)
+
+    def tool_read_file(self, args):
+        return toolkit.tool_read_file(self.tool_context(), args)
+
+    def tool_search(self, args):
+        return toolkit.tool_search(self.tool_context(), args)
+
+    def tool_run_shell(self, args):
+        return toolkit.tool_run_shell(self.tool_context(), args)
+
+    def tool_write_file(self, args):
+        return toolkit.tool_write_file(self.tool_context(), args)
+
+    def tool_patch_file(self, args):
+        return toolkit.tool_patch_file(self.tool_context(), args)
+
+    def tool_delegate(self, args):
+        return toolkit.tool_delegate(self.tool_context(), args)
+
+    def approve(self, name, args):
+        if self.read_only:
+            return False
+        if self.approval_policy == "auto":
+            return True
+        if self.approval_policy == "never":
+            return False
+        try:
+            answer = input(f"approve {name} {json.dumps(args, ensure_ascii=True)}? [y/N] ")
+        except EOFError:
+            return False
+        return answer.strip().lower() in {"y", "yes"}
+
+    @staticmethod
+    def parse(raw):
+        """把模型原始输出解析成 runtime 可执行的动作或最终答案。
+
+        为什么存在：
+        模型输出首先是自然语言文本，而 runtime 需要的是结构化决策：
+        “这是工具调用”还是“这是最终答案”。如果没有这层解析，后面的工具校验、
+        审批和执行链路就没法可靠工作。
+
+        输入 / 输出：
+        - 输入：模型返回的原始文本 `raw`
+        - 输出：`(kind, payload)`，其中 `kind` 可能是 `tool`、`final`、`retry`
+
+        在 agent 链路里的位置：
+        它位于 `model_client.complete()` 之后、`run_tool()` 之前，是模型输出
+        进入平台控制流的第一道结构化关口。
+        """
+        raw = str(raw)
+        # 这里支持两种工具格式：
+        # 1. <tool>...</tool> 里包 JSON，适合简短调用
+        # 2. XML 风格属性/子标签，适合写文件这类多行内容
+        if "<tool>" in raw and ("<final>" not in raw or raw.find("<tool>") < raw.find("<final>")):
+            body = Page.extract(raw, "tool")
+            try:
+                payload = json.loads(body)
+            except Exception:
+                return "retry", Page.retry_notice("model returned malformed tool JSON")
+            if not isinstance(payload, dict):
+                return "retry", Page.retry_notice("tool payload must be a JSON object")
+            if not str(payload.get("name", "")).strip():
+                return "retry", Page.retry_notice("tool payload is missing a tool name")
+            args = payload.get("args", {})
+            if args is None:
+                payload["args"] = {}
+            elif not isinstance(args, dict):
+                return "retry", Page.retry_notice()
+            return "tool", payload
+        if "<tool" in raw and ("<final>" not in raw or raw.find("<tool") < raw.find("<final>")):
+            payload = Page.parse_xml_tool(raw)
+            if payload is not None:
+                return "tool", payload
+            return "retry", Page.retry_notice()
+        if "<final>" in raw:
+            final = Page.extract(raw, "final").strip()
+            if final:
+                return "final", final
+            return "retry", Page.retry_notice("model returned an empty <final> answer")
+        raw = raw.strip()
+        if raw:
+            return "final", raw
+        return "retry", Page.retry_notice("model returned an empty response")
+
+    def parse_model_response(self, raw):
+        if not isinstance(raw, ModelResponse):
+            return self.parse(raw)
+        if len(raw.tool_calls) > 1:
+            return "retry", self.retry_notice("parallel tool calls are not supported")
+        if raw.tool_calls:
+            call = raw.tool_calls[0]
+            if not call.name:
+                return "retry", self.retry_notice("native tool call is missing a tool name")
+            if not call.call_id:
+                return "retry", self.retry_notice("native tool call is missing a call id")
+            return "tool", {
+                "name": call.name,
+                "args": dict(call.arguments),
+                "call_id": call.call_id,
+            }
+        text = str(raw.text or "").strip()
+        if text:
+            return self.parse(text)
+        return "retry", self.retry_notice("native response contained neither a tool call nor text")
+
+    @staticmethod
+    def retry_notice(problem=None):
+        prefix = "Runtime notice"
+        if problem:
+            prefix += f": {problem}"
+        else:
+            prefix += ": model returned malformed tool output"
+        return (
+            f"{prefix}. Reply with a valid <tool> call or a non-empty <final> answer. "
+            'For multi-line files, prefer <tool name="write_file" path="file.py"><content>...</content></tool>.'
+        )
+
+    @staticmethod
+    def parse_xml_tool(raw):
+        match = re.search(r"<tool(?P<attrs>[^>]*)>(?P<body>.*?)</tool>", raw, re.S)
+        if not match:
+            return None
+        attrs = Page.parse_attrs(match.group("attrs"))
+        name = str(attrs.pop("name", "")).strip()
+        if not name:
+            return None
+
+        body = match.group("body")
+        args = dict(attrs)
+        for key in ("content", "old_text", "new_text", "command", "task", "pattern", "path"):
+            if f"<{key}>" in body:
+                args[key] = Page.extract_raw(body, key)
+
+        body_text = body.strip("\n")
+        if name == "write_file" and "content" not in args and body_text:
+            args["content"] = body_text
+        if name == "delegate" and "task" not in args and body_text:
+            args["task"] = body_text.strip()
+        return {"name": name, "args": args}
+
+    @staticmethod
+    def parse_attrs(text):
+        attrs = {}
+        for match in re.finditer(r"""([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?:"([^"]*)"|'([^']*)')""", text):
+            attrs[match.group(1)] = match.group(2) if match.group(2) is not None else match.group(3)
+        return attrs
+
+    @staticmethod
+    def extract(text, tag):
+        start_tag = f"<{tag}>"
+        end_tag = f"</{tag}>"
+        start = text.find(start_tag)
+        if start == -1:
+            return text
+        start += len(start_tag)
+        end = text.find(end_tag, start)
+        if end == -1:
+            return text[start:].strip()
+        return text[start:end].strip()
+
+    @staticmethod
+    def extract_raw(text, tag):
+        start_tag = f"<{tag}>"
+        end_tag = f"</{tag}>"
+        start = text.find(start_tag)
+        if start == -1:
+            return text
+        start += len(start_tag)
+        end = text.find(end_tag, start)
+        if end == -1:
+            return text[start:]
+        return text[start:end]
+
+    def reset(self):
+        self.session["history"] = []
+        self.session["native_tool_state"] = {}
+        self.session["memory"].clear()
+        self.session["memory"].update(memorylib.default_memory_state())
+        self.memory = memorylib.LayeredMemory(self.session["memory"], workspace_root=self.root)
+        self.session_store.save(self.session)
+
+    def path(self, raw_path):
+        path = Path(raw_path)
+        path = path if path.is_absolute() else self.root / path
+        resolved = path.resolve()
+        # 所有文件类工具都被锚定在 workspace root 之下。
+        # 这样既能防住 "../" 逃逸，也能防住符号链接解析后跳出仓库。
+        if os.path.commonpath([str(self.root), str(resolved)]) != str(self.root):
+            raise ValueError(f"path escapes workspace: {raw_path}")
+        return resolved
````

## `page/core/task_state.py` · 新增

[查看文件](../../page/core/task_state.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/task_state.py
@@ -0,0 +1,114 @@
+"""一次 ask() 运行过程中的状态机快照。
+
+它回答的是：这次用户请求当前进行到哪了、调了多少次工具、最后为什么停下。
+这个对象会被不断写入 task_state.json，供运行中观察和运行后复盘。
+"""
+
+from dataclasses import dataclass
+from datetime import datetime
+from uuid import uuid4
+
+STATUS_RUNNING = "running"
+STATUS_COMPLETED = "completed"
+STATUS_STOPPED = "stopped"
+STATUS_FAILED = "failed"
+
+STOP_REASON_FINAL_ANSWER_RETURNED = "final_answer_returned"
+STOP_REASON_STEP_LIMIT_REACHED = "step_limit_reached"
+STOP_REASON_RETRY_LIMIT_REACHED = "retry_limit_reached"
+STOP_REASON_MODEL_ERROR = "model_error"
+STOP_REASON_TOOL_TIMEOUT = "tool_timeout"
+STOP_REASON_APPROVAL_DENIED = "approval_denied"
+STOP_REASON_DELEGATE_FAILED = "delegate_failed"
+STOP_REASON_PERSISTENCE_ERROR = "persistence_error"
+STOP_REASON_RESUME_LOAD_ERROR = "resume_load_error"
+STOP_REASON_CONTEXT_OVERFLOW = "protected_context_overflow"
+
+
+@dataclass
+class TaskState:
+    run_id: str
+    task_id: str
+    user_request: str
+    status: str = STATUS_RUNNING
+    tool_steps: int = 0
+    attempts: int = 0
+    last_tool: str = ""
+    stop_reason: str = ""
+    final_answer: str = ""
+    checkpoint_id: str = ""
+    resume_status: str = ""
+
+    @classmethod
+    def create(cls, task_id, user_request, run_id=""):
+        if not run_id:
+            run_id = "run_" + datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid4().hex[:6]
+        return cls(run_id=run_id, task_id=task_id, user_request=user_request)
+
+    @classmethod
+    def from_dict(cls, data):
+        return cls(
+            run_id=str(data.get("run_id", "")),
+            task_id=str(data.get("task_id", "")),
+            user_request=str(data.get("user_request", "")),
+            status=str(data.get("status", STATUS_RUNNING)),
+            tool_steps=int(data.get("tool_steps", 0)),
+            attempts=int(data.get("attempts", 0)),
+            last_tool=str(data.get("last_tool", "")),
+            stop_reason=str(data.get("stop_reason", "")),
+            final_answer=str(data.get("final_answer", "")),
+            checkpoint_id=str(data.get("checkpoint_id", "")),
+            resume_status=str(data.get("resume_status", "")),
+        )
+
+    def record_attempt(self):
+        # attempt 统计的是“模型被调用了几轮”，不等于 tool_steps。
+        self.attempts += 1
+        return self
+
+    def record_tool(self, name):
+        # tool_steps 只统计真正进入执行阶段的工具调用次数。
+        self.tool_steps += 1
+        self.last_tool = str(name or "")
+        return self
+
+    def stop(self, stop_reason, status=STATUS_STOPPED, final_answer=""):
+        # stop_reason 和 status 分开存，是为了区分“怎么停的”和“停下时是什么状态”。
+        self.status = status
+        self.stop_reason = stop_reason
+        if final_answer != "":
+            self.final_answer = final_answer
+        return self
+
+    def stop_step_limit(self, final_answer=""):
+        return self.stop(STOP_REASON_STEP_LIMIT_REACHED, final_answer=final_answer)
+
+    def stop_retry_limit(self, final_answer=""):
+        return self.stop(STOP_REASON_RETRY_LIMIT_REACHED, final_answer=final_answer)
+
+    def stop_model_error(self, final_answer=""):
+        return self.stop(STOP_REASON_MODEL_ERROR, status=STATUS_FAILED, final_answer=final_answer)
+
+    def stop_context_overflow(self, final_answer=""):
+        return self.stop(STOP_REASON_CONTEXT_OVERFLOW, status=STATUS_FAILED, final_answer=final_answer)
+
+    def finish_success(self, final_answer):
+        self.status = STATUS_COMPLETED
+        self.stop_reason = STOP_REASON_FINAL_ANSWER_RETURNED
+        self.final_answer = str(final_answer)
+        return self
+
+    def to_dict(self):
+        return {
+            "run_id": self.run_id,
+            "task_id": self.task_id,
+            "user_request": self.user_request,
+            "status": self.status,
+            "tool_steps": self.tool_steps,
+            "attempts": self.attempts,
+            "last_tool": self.last_tool,
+            "stop_reason": self.stop_reason,
+            "final_answer": self.final_answer,
+            "checkpoint_id": self.checkpoint_id,
+            "resume_status": self.resume_status,
+        }
````

## `page/core/tools/__init__.py` · 新增

[查看文件](../../page/core/tools/__init__.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/tools/__init__.py
@@ -0,0 +1 @@
+"""Tools for the Page runtime."""
````

## `page/core/tools/registry.py` · 新增

[查看文件](../../page/core/tools/registry.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/tools/registry.py
@@ -0,0 +1,356 @@
+"""工具定义与执行辅助逻辑。
+
+可以把这个文件看成 agent 的能力白名单：模型能申请哪些动作、这些动作
+如何做参数校验，以及最终如何执行，都是在这里定义的。
+"""
+
+import shutil
+import subprocess
+import textwrap
+import os
+from pathlib import Path
+from functools import partial
+
+from ..workspace import IGNORED_PATH_NAMES
+
+BASE_TOOL_SPECS = {
+    "list_files": {
+        "schema": {"path": "str='.'"},
+        "input_schema": {
+            "type": "object",
+            "properties": {"path": {"type": "string"}},
+            "required": [],
+            "additionalProperties": False,
+        },
+        "risky": False,
+        "description": "List files in the workspace.",
+    },
+    "read_file": {
+        "schema": {"path": "str", "start": "int=1", "end": "int=200"},
+        "input_schema": {
+            "type": "object",
+            "properties": {
+                "path": {"type": "string"},
+                "start": {"type": "integer"},
+                "end": {"type": "integer"},
+            },
+            "required": ["path"],
+            "additionalProperties": False,
+        },
+        "risky": False,
+        "description": "Read a UTF-8 file by line range.",
+    },
+    "search": {
+        "schema": {"pattern": "str", "path": "str='.'"},
+        "input_schema": {
+            "type": "object",
+            "properties": {
+                "pattern": {"type": "string"},
+                "path": {"type": "string"},
+            },
+            "required": ["pattern"],
+            "additionalProperties": False,
+        },
+        "risky": False,
+        "description": "Search the workspace with rg or a simple fallback.",
+    },
+    "run_shell": {
+        "schema": {"command": "str", "timeout": "int=20"},
+        "input_schema": {
+            "type": "object",
+            "properties": {
+                "command": {"type": "string"},
+                "timeout": {"type": "integer", "minimum": 1, "maximum": 120},
+            },
+            "required": ["command"],
+            "additionalProperties": False,
+        },
+        "risky": True,
+        "description": "Run a shell command in the repo root.",
+    },
+    "write_file": {
+        "schema": {"path": "str", "content": "str"},
+        "input_schema": {
+            "type": "object",
+            "properties": {
+                "path": {"type": "string"},
+                "content": {"type": "string"},
+            },
+            "required": ["path", "content"],
+            "additionalProperties": False,
+        },
+        "risky": True,
+        "description": "Write a text file.",
+    },
+    "patch_file": {
+        "schema": {"path": "str", "old_text": "str", "new_text": "str"},
+        "input_schema": {
+            "type": "object",
+            "properties": {
+                "path": {"type": "string"},
+                "old_text": {"type": "string"},
+                "new_text": {"type": "string"},
+            },
+            "required": ["path", "old_text", "new_text"],
+            "additionalProperties": False,
+        },
+        "risky": True,
+        "description": "Replace one exact text block in a file.",
+    },
+}
+
+DELEGATE_TOOL_SPEC = {
+    "schema": {"task": "str", "max_steps": "int=3"},
+    "input_schema": {
+        "type": "object",
+        "properties": {
+            "task": {"type": "string"},
+            "max_steps": {"type": "integer", "minimum": 1},
+        },
+        "required": ["task"],
+        "additionalProperties": False,
+    },
+    "risky": False,
+    "description": "Ask a bounded read-only child agent to investigate.",
+}
+
+
+def legal_tool_names():
+    return set(BASE_TOOL_SPECS) | {"delegate"}
+
+TOOL_EXAMPLES = {
+    "list_files": '<tool>{"name":"list_files","args":{"path":"."}}</tool>',
+    "read_file": '<tool>{"name":"read_file","args":{"path":"README.md","start":1,"end":80}}</tool>',
+    "search": '<tool>{"name":"search","args":{"pattern":"binary_search","path":"."}}</tool>',
+    "run_shell": '<tool>{"name":"run_shell","args":{"command":"uv run --with pytest python -m pytest -q","timeout":20}}</tool>',
+    "write_file": '<tool name="write_file" path="binary_search.py"><content>def binary_search(nums, target):\n    return -1\n</content></tool>',
+    "patch_file": '<tool name="patch_file" path="binary_search.py"><old_text>return -1</old_text><new_text>return mid</new_text></tool>',
+    "delegate": '<tool>{"name":"delegate","args":{"task":"inspect README.md","max_steps":3}}</tool>',
+}
+
+
+def build_tool_registry(context):
+    # 工具不是动态发现的，而是显式注册的。
+    # 这样模型看到的是一个有边界、可审计的动作集合。
+    tools = {
+        name: {**spec, "run": partial(_TOOL_RUNNERS[name], context)}
+        for name, spec in BASE_TOOL_SPECS.items()
+    }
+    # 子 agent 是刻意做成受限能力的：一旦深度耗尽，
+    # 就连 delegate 这个工具都不再暴露给模型。
+    if context.depth < context.max_depth:
+        tools["delegate"] = {**DELEGATE_TOOL_SPEC, "run": partial(tool_delegate, context)}
+    return tools
+
+
+def tool_example(name):
+    return TOOL_EXAMPLES.get(name, "")
+
+
+def validate_tool(context, name, args):
+    args = args or {}
+
+    if name == "list_files":
+        path = context.path(args.get("path", "."))
+        if not path.is_dir():
+            raise ValueError("path is not a directory")
+        return
+
+    if name == "read_file":
+        path = context.path(args["path"])
+        if not path.is_file():
+            raise ValueError("path is not a file")
+        start = int(args.get("start", 1))
+        end = int(args.get("end", 200))
+        if start < 1 or end < start:
+            raise ValueError("invalid line range")
+        return
+
+    if name == "search":
+        pattern = str(args.get("pattern", "")).strip()
+        if not pattern:
+            raise ValueError("pattern must not be empty")
+        context.path(args.get("path", "."))
+        return
+
+    if name == "run_shell":
+        command = str(args.get("command", "")).strip()
+        if not command:
+            raise ValueError("command must not be empty")
+        timeout = int(args.get("timeout", 20))
+        if timeout < 1 or timeout > 120:
+            raise ValueError("timeout must be in [1, 120]")
+        return
+
+    if name == "write_file":
+        path = context.path(args["path"])
+        if path.exists() and path.is_dir():
+            raise ValueError("path is a directory")
+        if "content" not in args:
+            raise ValueError("missing content")
+        return
+
+    if name == "patch_file":
+        # patch_file 故意做得很严格：old_text 必须精确命中且只能出现一次，
+        # 这样修改行为才是确定的，失败原因也更容易解释。
+        path = context.path(args["path"])
+        if not path.is_file():
+            raise ValueError("path is not a file")
+        old_text = str(args.get("old_text", ""))
+        if not old_text:
+            raise ValueError("old_text must not be empty")
+        if "new_text" not in args:
+            raise ValueError("missing new_text")
+        text = path.read_text(encoding="utf-8")
+        count = text.count(old_text)
+        if count != 1:
+            raise ValueError(f"old_text must occur exactly once, found {count}")
+        return
+
+    if name == "delegate":
+        task = str(args.get("task", "")).strip()
+        if not task:
+            raise ValueError("task must not be empty")
+        if context.depth >= context.max_depth:
+            raise ValueError("delegate depth exceeded")
+        return
+
+
+def tool_list_files(context, args):
+    path = context.path(args.get("path", "."))
+    if not path.is_dir():
+        raise ValueError("path is not a directory")
+    entries = [
+        item for item in sorted(path.iterdir(), key=lambda item: (item.is_file(), item.name.lower()))
+        if item.name not in IGNORED_PATH_NAMES
+    ]
+    lines = []
+    for entry in entries[:200]:
+        kind = "[D]" if entry.is_dir() else "[F]"
+        lines.append(f"{kind} {entry.relative_to(context.root)}")
+    return "\n".join(lines) or "(empty)"
+
+
+def tool_read_file(context, args):
+    path = context.path(args["path"])
+    if not path.is_file():
+        raise ValueError("path is not a file")
+    start = int(args.get("start", 1))
+    end = int(args.get("end", 200))
+    if start < 1 or end < start:
+        raise ValueError("invalid line range")
+    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
+    body = "\n".join(f"{number:>4}: {line}" for number, line in enumerate(lines[start - 1:end], start=start))
+    return f"# {path.relative_to(context.root)}\n{body}"
+
+
+def tool_search(context, args):
+    pattern = str(args.get("pattern", "")).strip()
+    if not pattern:
+        raise ValueError("pattern must not be empty")
+    path = context.path(args.get("path", "."))
+
+    if shutil.which("rg"):
+        # 优先用 rg，因为搜索会非常频繁，搜索延迟会直接影响 agent 控制循环。
+        result = subprocess.run(
+            ["rg", "-n", "--smart-case", "--max-count", "200", pattern, str(path)],
+            cwd=context.root,
+            capture_output=True,
+            text=True,
+        )
+        return result.stdout.strip() or result.stderr.strip() or "(no matches)"
+
+    matches = []
+    files = [path] if path.is_file() else [
+        item for item in path.rglob("*")
+        if item.is_file() and not any(part in IGNORED_PATH_NAMES for part in item.relative_to(context.root).parts)
+    ]
+    for file_path in files:
+        for number, line in enumerate(file_path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
+            if pattern.lower() in line.lower():
+                matches.append(f"{file_path.relative_to(context.root)}:{number}:{line}")
+                if len(matches) >= 200:
+                    return "\n".join(matches)
+    return "\n".join(matches) or "(no matches)"
+
+
+def tool_run_shell(context, args):
+    command = str(args.get("command", "")).strip()
+    if not command:
+        raise ValueError("command must not be empty")
+    timeout = int(args.get("timeout", 20))
+    if timeout < 1 or timeout > 120:
+        raise ValueError("timeout must be in [1, 120]")
+    filtered_env = context.shell_env()
+    shell_executable = None
+    if os.name == "nt":
+        shell_executable = filtered_env.get("ComSpec") or str(Path(filtered_env.get("SystemRoot", r"C:\Windows")) / "System32" / "cmd.exe")
+    result = subprocess.run(
+        command,
+        cwd=context.root,
+        shell=True,
+        executable=shell_executable,
+        capture_output=True,
+        text=True,
+        encoding="utf-8",
+        errors="replace",
+        timeout=timeout,
+        # 这里传入的是过滤后的环境变量，而不是直接继承整个父 shell 环境，
+        # 目的是减少敏感信息被意外带进命令执行环境的风险。
+        env=filtered_env,
+    )
+    return textwrap.dedent(
+        f"""\
+        exit_code: {result.returncode}
+        stdout:
+        {result.stdout.strip() or "(empty)"}
+        stderr:
+        {result.stderr.strip() or "(empty)"}
+        """
+    ).strip()
+
+
+def tool_write_file(context, args):
+    path = context.path(args["path"])
+    content = str(args["content"])
+    path.parent.mkdir(parents=True, exist_ok=True)
+    # Keep model-provided newlines byte-stable across Windows and POSIX so
+    # recovery postcondition hashes describe the exact persisted content.
+    path.write_text(content, encoding="utf-8", newline="")
+    return f"wrote {path.relative_to(context.root)} ({len(content)} chars)"
+
+
+def tool_patch_file(context, args):
+    path = context.path(args["path"])
+    if not path.is_file():
+        raise ValueError("path is not a file")
+    old_text = str(args.get("old_text", ""))
+    if not old_text:
+        raise ValueError("old_text must not be empty")
+    if "new_text" not in args:
+        raise ValueError("missing new_text")
+    text = path.read_text(encoding="utf-8")
+    count = text.count(old_text)
+    if count != 1:
+        raise ValueError(f"old_text must occur exactly once, found {count}")
+    path.write_text(text.replace(old_text, str(args["new_text"]), 1), encoding="utf-8", newline="")
+    return f"patched {path.relative_to(context.root)}"
+
+
+def tool_delegate(context, args):
+    if context.depth >= context.max_depth:
+        raise ValueError("delegate depth exceeded")
+    task = str(args.get("task", "")).strip()
+    if not task:
+        raise ValueError("task must not be empty")
+    return context.spawn_delegate(args)
+
+
+_TOOL_RUNNERS = {
+    "list_files": tool_list_files,
+    "read_file": tool_read_file,
+    "search": tool_search,
+    "run_shell": tool_run_shell,
+    "write_file": tool_write_file,
+    "patch_file": tool_patch_file,
+}
````

## `page/core/tools/security.py` · 新增

[查看文件](../../page/core/tools/security.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/tools/security.py
@@ -0,0 +1,106 @@
+"""Security and redaction helpers for runtime artifacts."""
+
+import os
+from pathlib import Path
+
+SENSITIVE_ENV_NAME_MARKERS = ("API_KEY", "TOKEN", "SECRET", "PASSWORD")
+REDACTED_VALUE = "<redacted>"
+
+
+def _normalized_secret_names(secret_env_names):
+    return {str(name).upper() for name in (secret_env_names or ())}
+
+
+def looks_sensitive_env_name(name):
+    upper = str(name).upper()
+    return any(upper == marker or upper.endswith(marker) or upper.endswith(f"_{marker}") for marker in SENSITIVE_ENV_NAME_MARKERS)
+
+
+def is_secret_env_name(name, secret_env_names=None):
+    upper = str(name).upper()
+    return upper in _normalized_secret_names(secret_env_names) or looks_sensitive_env_name(upper)
+
+
+def configured_secret_env_items(env=None, secret_env_names=None):
+    env = os.environ if env is None else env
+    configured_names = _normalized_secret_names(secret_env_names)
+    items = [
+        (name, value)
+        for name, value in env.items()
+        if str(name).upper() in configured_names and value
+    ]
+    items.sort(key=lambda item: item[0])
+    return items
+
+
+def detected_secret_env_items(env=None, secret_env_names=None):
+    env = os.environ if env is None else env
+    items = [
+        (name, value)
+        for name, value in env.items()
+        if is_secret_env_name(name, secret_env_names=secret_env_names) and value
+    ]
+    items.sort(key=lambda item: item[0])
+    return items
+
+
+def secret_env_summary(env=None, secret_env_names=None):
+    names = [name for name, _ in configured_secret_env_items(env=env, secret_env_names=secret_env_names)]
+    return {
+        "secret_env_count": len(names),
+        "secret_env_names": names,
+    }
+
+
+def detected_secret_env_summary(env=None, secret_env_names=None):
+    names = [name for name, _ in detected_secret_env_items(env=env, secret_env_names=secret_env_names)]
+    return {
+        "secret_env_count": len(names),
+        "secret_env_names": names,
+    }
+
+
+def redact_text(text, env=None, secret_env_names=None):
+    text = str(text)
+    for _, value in sorted(
+        detected_secret_env_items(env=env, secret_env_names=secret_env_names),
+        key=lambda item: len(item[1]),
+        reverse=True,
+    ):
+        text = text.replace(value, REDACTED_VALUE)
+    return text
+
+
+def redact_artifact(value, key=None, env=None, secret_env_names=None):
+    if key and is_secret_env_name(key, secret_env_names=secret_env_names):
+        return REDACTED_VALUE
+    if isinstance(value, dict):
+        return {
+            str(item_key): redact_artifact(item_value, key=item_key, env=env, secret_env_names=secret_env_names)
+            for item_key, item_value in value.items()
+        }
+    if isinstance(value, list):
+        return [redact_artifact(item, key=key, env=env, secret_env_names=secret_env_names) for item in value]
+    if isinstance(value, tuple):
+        return [redact_artifact(item, key=key, env=env, secret_env_names=secret_env_names) for item in value]
+    if isinstance(value, str):
+        return redact_text(value, env=env, secret_env_names=secret_env_names)
+    return value
+
+
+def shell_env(env=None, allowlist=(), root="."):
+    env = os.environ if env is None else env
+    filtered = {
+        name: env[name]
+        for name in allowlist
+        if name in env
+    }
+    filtered["PWD"] = str(root)
+    if "PATH" not in filtered and env.get("PATH"):
+        filtered["PATH"] = env["PATH"]
+    if os.name == "nt":
+        system_root = env.get("SystemRoot") or env.get("SYSTEMROOT") or r"C:\Windows"
+        filtered.setdefault("SystemRoot", system_root)
+        filtered.setdefault("SYSTEMROOT", system_root)
+        filtered.setdefault("ComSpec", env.get("ComSpec") or env.get("COMSPEC") or str(Path(system_root) / "System32" / "cmd.exe"))
+    return filtered
````

## `page/core/tools/tool_context.py` · 新增

[查看文件](../../page/core/tools/tool_context.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/tools/tool_context.py
@@ -0,0 +1,21 @@
+"""Narrow context passed from runtime into tool functions."""
+
+from dataclasses import dataclass
+from pathlib import Path
+from typing import Callable
+
+
+@dataclass
+class ToolContext:
+    root: Path
+    path_resolver: Callable[[str], Path]
+    shell_env_provider: Callable[[], dict]
+    depth: int
+    max_depth: int
+    spawn_delegate: Callable[[dict], str]
+
+    def path(self, raw_path):
+        return self.path_resolver(str(raw_path))
+
+    def shell_env(self):
+        return self.shell_env_provider()
````

## `page/core/tools/tool_executor.py` · 新增

[查看文件](../../page/core/tools/tool_executor.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/tools/tool_executor.py
@@ -0,0 +1,274 @@
+"""Structured tool execution for the agent runtime."""
+
+from dataclasses import dataclass
+import re
+
+from ..durability.action_journal import InjectedCrash
+from ..context import memory as memorylib
+from ..workspace import clip
+
+
+@dataclass(frozen=True)
+class ToolExecutionResult:
+    content: str
+    metadata: dict
+
+
+def _metadata(
+    tool_status,
+    tool_error_code="",
+    security_event_type="",
+    risk_level="low",
+    read_only=True,
+    affected_paths=None,
+    workspace_changed=False,
+    workspace_fingerprint="",
+    diff_summary=None,
+):
+    result = {
+        "tool_status": tool_status,
+        "tool_error_code": tool_error_code,
+        "security_event_type": security_event_type,
+        "risk_level": risk_level,
+        "read_only": read_only,
+        "affected_paths": list(affected_paths or []),
+        "workspace_changed": bool(workspace_changed),
+        "diff_summary": list(diff_summary or []),
+    }
+    if workspace_fingerprint:
+        result["workspace_fingerprint"] = workspace_fingerprint
+    return result
+
+
+class ToolExecutor:
+    def __init__(self, agent):
+        self.agent = agent
+
+    def execute(self, name, args):
+        agent = self.agent
+        # Direct tool calls have no run to attach detailed progress to.
+        trace_detail = getattr(agent, "trace_detail", False) and agent.current_task_state is not None
+        if agent.allowed_tools is not None and name not in agent.allowed_tools:
+            return ToolExecutionResult(
+                content=f"error: tool '{name}' is not allowed in this run",
+                metadata=_metadata(
+                    "rejected",
+                    tool_error_code="tool_not_allowed",
+                    risk_level="high",
+                    read_only=False,
+                ),
+            )
+
+        tool = agent.tools.get(name)
+        if tool is None:
+            return ToolExecutionResult(
+                content=f"error: unknown tool '{name}'",
+                metadata=_metadata(
+                    "rejected",
+                    tool_error_code="unknown_tool",
+                    risk_level="high",
+                    read_only=False,
+                ),
+            )
+
+        journaled = name in {"write_file", "patch_file", "run_shell"}
+        preflight = agent.action_journal.preflight(name, args) if journaled else None
+        if preflight and preflight["decision"] == "skip":
+            record = dict(preflight.get("record") or {})
+            return ToolExecutionResult(
+                content=f"reconciled: action {preflight['action_id']} was already applied; skipped duplicate execution",
+                metadata={
+                    **_metadata(
+                        "ok",
+                        risk_level="high" if tool["risky"] else "low",
+                        read_only=not tool["risky"],
+                        affected_paths=record.get("affected_paths", []),
+                        workspace_changed=False,
+                        workspace_fingerprint=agent.workspace.fingerprint(),
+                    ),
+                    "action_id": preflight["action_id"],
+                    "action_phase": record.get("phase", "reconciled"),
+                    "recovery_action": "skipped_duplicate",
+                },
+            )
+        if preflight and preflight["decision"] == "manual-review":
+            record = dict(preflight.get("record") or {})
+            return ToolExecutionResult(
+                content=f"error: action {preflight['action_id']} requires manual review before retry",
+                metadata={
+                    **_metadata(
+                        "rejected",
+                        tool_error_code="manual_review_required",
+                        security_event_type="uncertain_side_effect",
+                        risk_level="high",
+                        read_only=False,
+                        affected_paths=record.get("affected_paths", []),
+                    ),
+                    "action_id": preflight["action_id"],
+                    "action_phase": record.get("phase", "manual-review-required"),
+                    "recovery_action": "manual_review",
+                },
+            )
+
+        try:
+            agent.validate_tool(name, args)
+        except Exception as exc:
+            example = agent.tool_example(name)
+            message = f"error: invalid arguments for {name}: {exc}"
+            if example:
+                message += f"\nexample: {example}"
+            security_event_type = "path_escape" if "path escapes workspace" in str(exc) else ""
+            return ToolExecutionResult(
+                content=message,
+                metadata=_metadata(
+                    "rejected",
+                    tool_error_code="invalid_arguments",
+                    security_event_type=security_event_type,
+                    risk_level="high" if tool["risky"] else "low",
+                    read_only=not tool["risky"],
+                ),
+            )
+
+        if trace_detail:
+            agent.emit_trace(agent.current_task_state, "tool_stage", {"name": name, "stage": "validated"})
+
+        if agent.repeated_tool_call(name, args):
+            if name == "read_file":
+                cached = next(
+                    (
+                        item.get("content", "")
+                        for item in reversed(agent.session.get("history", []))
+                        if item.get("role") == "tool" and item.get("name") == name and item.get("args") == args
+                    ),
+                    "",
+                )
+                if cached:
+                    source_hash = memorylib.file_freshness(args.get("path", ""), agent.root)
+                    return ToolExecutionResult(
+                        content=(
+                            "cached verified read; do not repeat the same read again. "
+                            "Use the result below and return a final answer.\n" + str(cached)
+                        ),
+                        metadata={
+                            **_metadata("ok", risk_level="low", read_only=True),
+                            "deduplicated_read": True,
+                            "recovery_action": "cached_read",
+                            "source_path": agent.memory.canonical_path(args.get("path", "")),
+                            "source_hash": source_hash,
+                        },
+                    )
+            return ToolExecutionResult(
+                content=f"error: repeated identical tool call for {name}; choose a different tool or return a final answer",
+                metadata=_metadata(
+                    "rejected",
+                    tool_error_code="repeated_identical_call",
+                    risk_level="high" if tool["risky"] else "low",
+                    read_only=not tool["risky"],
+                ),
+            )
+
+        if tool["risky"]:
+            # Log before approve() because asking the user can block here.
+            if trace_detail:
+                agent.emit_trace(
+                    agent.current_task_state,
+                    "tool_stage",
+                    {"name": name, "stage": "approval_requested", "approval": agent.approval_policy},
+                )
+            approved = agent.approve(name, args)
+            if trace_detail:
+                agent.emit_trace(
+                    agent.current_task_state,
+                    "tool_stage",
+                    {"name": name, "stage": "approval_granted" if approved else "approval_denied"},
+                )
+            if not approved:
+                return ToolExecutionResult(
+                    content=f"error: approval denied for {name}",
+                    metadata=_metadata(
+                        "rejected",
+                        tool_error_code="approval_denied",
+                        security_event_type="read_only_block" if agent.read_only else "approval_denied",
+                        risk_level="high",
+                        read_only=False,
+                    ),
+                )
+
+        before_snapshot = agent.capture_workspace_snapshot() if tool["risky"] else {}
+        after_snapshot = before_snapshot
+        action_record = agent.action_journal.begin(name, args, agent.current_task_state) if journaled else None
+        try:
+            agent.maybe_inject_fault("before_tool_execution")
+            if trace_detail:
+                agent.emit_trace(agent.current_task_state, "tool_stage", {"name": name, "stage": "executing"})
+            content = clip(tool["run"](args))
+            after_snapshot = agent.capture_workspace_snapshot() if tool["risky"] else before_snapshot
+            affected_paths, diff_summary = agent.diff_workspace_snapshots(before_snapshot, after_snapshot)
+            workspace_changed = bool(affected_paths)
+            tool_status = "ok"
+            tool_error_code = ""
+            if name == "run_shell":
+                match = re.search(r"exit_code:\s*(-?\d+)", content)
+                exit_code = int(match.group(1)) if match else 0
+                if exit_code != 0 and workspace_changed:
+                    tool_status = "partial_success"
+                    tool_error_code = "tool_partial_success"
+                elif exit_code != 0:
+                    tool_status = "error"
+                    tool_error_code = "tool_failed"
+            agent.maybe_inject_fault("after_tool_execution_before_commit")
+            if action_record is not None:
+                agent.action_journal.finish(action_record, tool_status, tool_error_code)
+            agent.update_memory_after_tool(name, args, content)
+            metadata = _metadata(
+                tool_status,
+                tool_error_code=tool_error_code,
+                risk_level="high" if tool["risky"] else "low",
+                read_only=not tool["risky"],
+                affected_paths=affected_paths,
+                workspace_changed=workspace_changed,
+                workspace_fingerprint=agent.workspace.fingerprint(),
+                diff_summary=diff_summary,
+            )
+            if action_record is not None:
+                metadata.update(
+                    {
+                        "action_id": action_record["action_id"],
+                        "action_phase": action_record["phase"],
+                        "recovery_action": action_record.get("recovery_decision", ""),
+                    }
+                )
+            if name == "read_file":
+                metadata["source_path"] = agent.memory.canonical_path(args.get("path", ""))
+                metadata["source_hash"] = memorylib.file_freshness(args.get("path", ""), agent.root)
+            agent.record_process_note_for_tool(name, metadata)
+            return ToolExecutionResult(content=content, metadata=metadata)
+        except InjectedCrash:
+            raise
+        except Exception as exc:
+            after_snapshot = agent.capture_workspace_snapshot() if tool["risky"] else before_snapshot
+            affected_paths, diff_summary = agent.diff_workspace_snapshots(before_snapshot, after_snapshot)
+            workspace_changed = bool(affected_paths)
+            security_event_type = "path_escape" if "path escapes workspace" in str(exc) else ""
+            metadata = _metadata(
+                "partial_success" if workspace_changed else "error",
+                tool_error_code="tool_partial_success" if workspace_changed else "tool_failed",
+                security_event_type=security_event_type,
+                risk_level="high" if tool["risky"] else "low",
+                read_only=not tool["risky"],
+                affected_paths=affected_paths,
+                workspace_changed=workspace_changed,
+                workspace_fingerprint=agent.workspace.fingerprint(),
+                diff_summary=diff_summary,
+            )
+            if action_record is not None:
+                agent.action_journal.finish(action_record, metadata["tool_status"], metadata["tool_error_code"])
+                metadata.update(
+                    {
+                        "action_id": action_record["action_id"],
+                        "action_phase": action_record["phase"],
+                        "recovery_action": action_record.get("recovery_decision", ""),
+                    }
+                )
+            agent.record_process_note_for_tool(name, metadata)
+            return ToolExecutionResult(content=f"error: tool {name} failed: {exc}", metadata=metadata)
````

## `page/core/workspace.py` · 新增

[查看文件](../../page/core/workspace.py)

迁入现有实现或增加实际使用的子包入口。

````diff
--- /dev/null
+++ b/page/core/workspace.py
@@ -0,0 +1,136 @@
+"""工作区快照工具。
+
+这个模块负责在 agent 按需读文件之前，先给它一份便宜的“仓库第一印象”。
+这份快照刻意保持小而稳定：主要包含 Git 事实和少量白名单项目文档。
+"""
+
+import subprocess
+import textwrap
+import hashlib
+import json
+from datetime import datetime, timezone
+from pathlib import Path
+
+MAX_TOOL_OUTPUT = 4000
+MAX_HISTORY = 12000
+# 这些文件最可能直接影响 agent 的行动方式。
+# 我们不会预加载整个仓库，只会先给模型一小份“导航包”。
+DOC_NAMES = ("AGENTS.md", "README.md", "pyproject.toml", "package.json")
+IGNORED_PATH_NAMES = {".git", ".page", "__pycache__", ".pytest_cache", ".ruff_cache", ".venv", "venv"}
+
+
+def now():
+    return datetime.now(timezone.utc).isoformat()
+
+
+def clip(text, limit=MAX_TOOL_OUTPUT):
+    text = str(text)
+    if len(text) <= limit:
+        return text
+    return text[:limit] + f"\n...[truncated {len(text) - limit} chars]"
+
+
+def middle(text, limit):
+    text = str(text).replace("\n", " ")
+    if len(text) <= limit:
+        return text
+    if limit <= 3:
+        return text[:limit]
+    left = (limit - 3) // 2
+    right = limit - 3 - left
+    return text[:left] + "..." + text[-right:]
+
+
+class WorkspaceContext:
+    def __init__(self, cwd, repo_root, branch, default_branch, status, recent_commits, project_docs):
+        self.cwd = cwd
+        self.repo_root = repo_root
+        self.branch = branch
+        self.default_branch = default_branch
+        self.status = status
+        self.recent_commits = recent_commits
+        self.project_docs = project_docs
+
+    @classmethod
+    def build(cls, cwd, repo_root_override=None):
+        cwd = Path(cwd).resolve()
+
+        def git(args, fallback=""):
+            try:
+                result = subprocess.run(
+                    ["git", *args],
+                    cwd=cwd,
+                    capture_output=True,
+                    text=True,
+                    encoding="utf-8",
+                    errors="replace",
+                    check=True,
+                    timeout=5,
+                )
+                return result.stdout.strip() or fallback
+            except Exception:
+                return fallback
+
+        repo_root = (
+            Path(repo_root_override).resolve()
+            if repo_root_override is not None
+            else Path(git(["rev-parse", "--show-toplevel"], str(cwd))).resolve()
+        )
+        docs = {}
+        # 同时扫描 repo_root 和 cwd，这样在子目录启动时也能看到本地文档；
+        # 但用相对路径做 key，避免同一份文档被重复收集。
+        for base in (repo_root, cwd):
+            for name in DOC_NAMES:
+                path = base / name
+                if not path.exists():
+                    continue
+                key = str(path.relative_to(repo_root))
+                if key in docs:
+                    continue
+                docs[key] = clip(path.read_text(encoding="utf-8", errors="replace"), 1200)
+
+        return cls(
+            cwd=str(cwd),
+            repo_root=str(repo_root),
+            branch=git(["branch", "--show-current"], "-") or "-",
+            default_branch=(
+                lambda branch: branch[len("origin/") :] if branch.startswith("origin/") else branch
+            )(git(["symbolic-ref", "--short", "refs/remotes/origin/HEAD"], "origin/main") or "origin/main"),
+            status=clip(git(["status", "--short"], "clean") or "clean", 1500),
+            recent_commits=[line for line in git(["log", "--oneline", "-5"]).splitlines() if line],
+            project_docs=docs,
+        )
+
+    def text(self):
+        # 这段文本会被塞进 prompt prefix，作为相对稳定的基线上下文。
+        commits = "\n".join(f"- {line}" for line in self.recent_commits) or "- none"
+        docs = "\n".join(f"- {path}\n{snippet}" for path, snippet in self.project_docs.items()) or "- none"
+        return textwrap.dedent(
+            f"""\
+            Workspace:
+            - cwd: {self.cwd}
+            - repo_root: {self.repo_root}
+            - branch: {self.branch}
+            - default_branch: {self.default_branch}
+            - status:
+            {self.status}
+            - recent_commits:
+            {commits}
+            - project_docs:
+            {docs}
+            """
+        ).strip()
+
+    def fingerprint(self):
+        # 这个指纹用来判断仓库状态是否发生了足够大的变化，
+        # 从而决定是否需要重建缓存中的 prompt prefix。
+        payload = {
+            "cwd": self.cwd,
+            "repo_root": self.repo_root,
+            "branch": self.branch,
+            "default_branch": self.default_branch,
+            "status": self.status,
+            "recent_commits": list(self.recent_commits),
+            "project_docs": dict(self.project_docs),
+        }
+        return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
````

## `page/evaluation/evaluator.py` · 修改

[查看文件](../../page/evaluation/evaluator.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/evaluation/evaluator.py
+++ b/page/evaluation/evaluator.py
@@ -10,13 +10,14 @@
 from pathlib import Path
 from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
 
-from ..features import memory as memorylib
-from ..providers.clients import FakeModelClient
-from ..runtime import Page, SessionStore
-from ..run_store import RunStore
-from ..task_state import STOP_REASON_FINAL_ANSWER_RETURNED
-from ..tools import legal_tool_names
-from ..workspace import WorkspaceContext
+from ..core.context import memory as memorylib
+from ..core.providers.clients import FakeModelClient
+from ..core.durability.session_store import SessionStore
+from ..core.runtime import Page
+from ..core.observability.run_store import RunStore
+from ..core.task_state import STOP_REASON_FINAL_ANSWER_RETURNED
+from ..core.tools.registry import legal_tool_names
+from ..core.workspace import WorkspaceContext
 
 BENCHMARK_SCHEMA_VERSION = 1
 DEFAULT_BENCHMARK_PATH = Path("benchmarks/coding_tasks.json")
````

## `page/evaluation/metrics.py` · 修改

[查看文件](../../page/evaluation/metrics.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/evaluation/metrics.py
+++ b/page/evaluation/metrics.py
@@ -4,9 +4,10 @@
 from datetime import datetime, timezone
 from pathlib import Path
 
-from ..providers.clients import FakeModelClient
-from ..runtime import Page, SessionStore
-from ..workspace import WorkspaceContext
+from ..core.durability.session_store import SessionStore
+from ..core.providers.clients import FakeModelClient
+from ..core.runtime import Page
+from ..core.workspace import WorkspaceContext
 from .provider_experiments import _make_provider_client
 
 METRICS_SCHEMA_VERSION = 2
````

## `page/evaluation/provider_experiments.py` · 修改

[查看文件](../../page/evaluation/provider_experiments.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/evaluation/provider_experiments.py
+++ b/page/evaluation/provider_experiments.py
@@ -4,7 +4,7 @@
 from pathlib import Path
 
 from ..config import load_project_env, provider_env
-from ..providers.clients import AnthropicCompatibleModelClient, OpenAICompatibleModelClient
+from ..core.providers.clients import AnthropicCompatibleModelClient, OpenAICompatibleModelClient
 from .evaluator import run_fixed_benchmark
 
 
````

## `page/evaluation/recovery_experiment.py` · 修改

[查看文件](../../page/evaluation/recovery_experiment.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/evaluation/recovery_experiment.py
+++ b/page/evaluation/recovery_experiment.py
@@ -6,12 +6,12 @@
 import tempfile
 from pathlib import Path
 
-from ..action_journal import InjectedCrash
-from ..providers.clients import FakeModelClient
-from ..runtime import Page
-from ..session_store import SessionStore
-from ..task_state import TaskState
-from ..workspace import WorkspaceContext, now
+from ..core.durability.action_journal import InjectedCrash
+from ..core.providers.clients import FakeModelClient
+from ..core.runtime import Page
+from ..core.durability.session_store import SessionStore
+from ..core.task_state import TaskState
+from ..core.workspace import WorkspaceContext, now
 
 
 RECOVERY_EXPERIMENT_TASKS = (
````

## `page/features/memory.py` · 修改

[查看文件](../../page/features/memory.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/features/memory.py
+++ b/page/features/memory.py
@@ -1,659 +1,8 @@
-"""多步 agent 运行时使用的轻量工作记忆。
+"""Compatibility import for the former module path."""
 
-session history 负责保存完整事件流；这个模块只保存更小的一层工作集：
-当前任务摘要、最近接触的文件、文件短摘要，以及少量跨轮笔记。
-这样下一轮 prompt 还能接上上一轮，但不会被整段历史塞满。
-"""
+import sys
 
-import hashlib
-from datetime import datetime
-import re
-from pathlib import Path
+import page.core.context.memory as _implementation
 
-from ..workspace import clip, now
-
-WORKING_FILE_LIMIT = 8
-EPISODIC_NOTE_LIMIT = 12
-FILE_SUMMARY_LIMIT = 6
-
-DURABLE_TOPIC_DEFAULTS = {
-    "project-conventions": {
-        "title": "Project Conventions",
-        "summary": "Stable repository conventions.",
-        "tags": ["convention"],
-    },
-    "key-decisions": {
-        "title": "Key Decisions",
-        "summary": "Long-lived decisions and rationale anchors.",
-        "tags": ["decision"],
-    },
-    "dependency-facts": {
-        "title": "Dependency Facts",
-        "summary": "Stable dependency and environment facts.",
-        "tags": ["dependency"],
-    },
-    "user-preferences": {
-        "title": "User Preferences",
-        "summary": "Stable user preferences.",
-        "tags": ["preference"],
-    },
-}
-
-
-def default_memory_state():
-    # 用一个小而结构化的状态，而不是一大段自由文本摘要。
-    return {
-        "working": {
-            "task_summary": "",
-            "recent_files": [],
-        },
-        "episodic_notes": [],
-        "file_summaries": {},
-        "task": "",
-        "files": [],
-        "notes": [],
-        "next_note_index": 0,
-    }
-
-
-class DurableMemoryStore:
-    def __init__(self, root):
-        self.root = Path(root)
-        self.index_path = self.root / "MEMORY.md"
-        self.topics_dir = self.root / "topics"
-
-    def topic_slugs(self):
-        return [topic["topic"] for topic in self.load_index()]
-
-    def load_index(self):
-        if not self.index_path.exists():
-            return []
-        lines = self.index_path.read_text(encoding="utf-8").splitlines()
-        topics = []
-        current = None
-        for raw in lines:
-            line = raw.strip()
-            match = re.match(r"- \[([^\]]+)\]\([^)]+\):\s*(.+)", line)
-            if match:
-                current = {
-                    "topic": match.group(1).strip(),
-                    "title": match.group(2).strip(),
-                    "summary": "",
-                    "tags": [],
-                }
-                topics.append(current)
-                continue
-            if current is None:
-                continue
-            summary_match = re.match(r"- summary:\s*(.+)", line)
-            if summary_match:
-                current["summary"] = summary_match.group(1).strip()
-                continue
-            tags_match = re.match(r"- tags:\s*(.+)", line)
-            if tags_match:
-                current["tags"] = [tag.strip() for tag in tags_match.group(1).split(",") if tag.strip()]
-        return topics
-
-    def load_topic_notes(self, topic):
-        path = self.topics_dir / f"{topic}.md"
-        if not path.exists():
-            return []
-        lines = path.read_text(encoding="utf-8").splitlines()
-        notes = []
-        capture = False
-        updated_at = ""
-        tags = []
-        for raw in lines:
-            line = raw.strip()
-            if line.startswith("- tags:"):
-                tags = [tag.strip() for tag in line.split(":", 1)[1].split(",") if tag.strip()]
-            elif line.startswith("- updated_at:"):
-                updated_at = line.split(":", 1)[1].strip()
-            elif line == "## Notes":
-                capture = True
-            elif capture and line.startswith("- "):
-                notes.append(
-                    {
-                        "text": line[2:].strip(),
-                        "tags": tags,
-                        "source": topic,
-                        "created_at": updated_at or now(),
-                        "kind": "durable",
-                    }
-                )
-        return notes
-
-    @staticmethod
-    def _subject_key(text):
-        text = str(text).strip()
-        patterns = (
-            r"^(.+?)\s+is\s+.+$",
-            r"^(.+?)\s+are\s+.+$",
-            r"^(.+?)\s+uses?\s+.+$",
-            r"^(.+?)\s+should\s+.+$",
-            r"^(.+?)是.+$",
-            r"^(.+?)使用.+$",
-        )
-        for pattern in patterns:
-            match = re.match(pattern, text, re.I)
-            if match:
-                subject = " ".join(_tokenize(match.group(1)))
-                return subject or None
-        return None
-
-    def retrieval_candidates(self, query, limit=3):
-        query_tokens = _tokenize(query)
-        ranked = []
-        for topic in self.load_index():
-            notes = self.load_topic_notes(topic["topic"])
-            for note in notes:
-                note_tags = {tag.lower() for tag in note.get("tags", [])}
-                note_tokens = _tokenize(note.get("text", "")) | _tokenize(topic.get("title", "")) | note_tags
-                exact_tag_match = int(bool(query_tokens & note_tags))
-                keyword_overlap = len(query_tokens & note_tokens)
-                if exact_tag_match == 0 and keyword_overlap == 0:
-                    continue
-                recency = _parse_timestamp(note.get("created_at"))
-                ranked.append(((exact_tag_match, keyword_overlap, recency), note))
-        ranked.sort(key=lambda item: item[0], reverse=True)
-        return [note for _, note in ranked[:limit]]
-
-    def _write_index(self, topics):
-        self.root.mkdir(parents=True, exist_ok=True)
-        self.topics_dir.mkdir(parents=True, exist_ok=True)
-        lines = ["# Durable Memory Index", ""]
-        for topic in topics:
-            lines.append(f"- [{topic['topic']}](topics/{topic['topic']}.md): {topic['title']}")
-            lines.append(f"  - summary: {topic['summary']}")
-            lines.append(f"  - tags: {', '.join(topic['tags'])}")
-        self.index_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
-
-    def _write_topic(self, topic, notes):
-        self.topics_dir.mkdir(parents=True, exist_ok=True)
-        meta = DURABLE_TOPIC_DEFAULTS[topic]
-        lines = [
-            f"# {meta['title']}",
-            "",
-            f"- topic: {topic}",
-            f"- summary: {meta['summary']}",
-            f"- tags: {', '.join(meta['tags'])}",
-            f"- updated_at: {now()}",
-            "",
-            "## Notes",
-        ]
-        for note in notes:
-            lines.append(f"- {note}")
-        (self.topics_dir / f"{topic}.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
-
-    def promote(self, promotions):
-        if not promotions:
-            return [], []
-        topics = {topic["topic"]: topic for topic in self.load_index()}
-        topic_notes = {slug: [note["text"] for note in self.load_topic_notes(slug)] for slug in topics}
-        results = []
-        superseded = []
-        for topic, note_text in promotions:
-            meta = DURABLE_TOPIC_DEFAULTS[topic]
-            topics.setdefault(
-                topic,
-                {
-                    "topic": topic,
-                    "title": meta["title"],
-                    "summary": meta["summary"],
-                    "tags": list(meta["tags"]),
-                },
-            )
-            existing = topic_notes.setdefault(topic, [])
-            if note_text in existing:
-                continue
-            new_subject = self._subject_key(note_text)
-            replaced = False
-            if new_subject:
-                for index, old_text in enumerate(list(existing)):
-                    if self._subject_key(old_text) == new_subject:
-                        superseded.append(f"{topic}: {old_text} -> {note_text}")
-                        existing[index] = note_text
-                        replaced = True
-                        break
-            if not replaced:
-                existing.append(note_text)
-            results.append(f"{topic}: {note_text}")
-        self._write_index([topics[slug] for slug in sorted(topics)])
-        for topic, notes in topic_notes.items():
-            self._write_topic(topic, notes)
-        return results, superseded
-
-
-def _ensure_list(value):
-    if isinstance(value, list):
-        return value
-    if isinstance(value, tuple):
-        return list(value)
-    if isinstance(value, set):
-        return list(value)
-    if value in (None, ""):
-        return []
-    return [value]
-
-
-def _dedupe_preserve_order(items):
-    seen = set()
-    result = []
-    for item in items:
-        if item in seen:
-            continue
-        seen.add(item)
-        result.append(item)
-    return result
-
-
-def resolve_workspace_path(raw_path, workspace_root=None):
-    path = Path(str(raw_path))
-    if workspace_root is None:
-        return path
-
-    root = Path(workspace_root).resolve()
-    candidate = path if path.is_absolute() else root / path
-    resolved = candidate.resolve()
-    try:
-        resolved.relative_to(root)
-    except ValueError:
-        return None
-    return resolved
-
-
-def canonicalize_path(raw_path, workspace_root=None):
-    resolved = resolve_workspace_path(raw_path, workspace_root)
-    if resolved is None:
-        return Path(str(raw_path)).as_posix()
-    if workspace_root is None:
-        return Path(str(raw_path)).as_posix()
-    root = Path(workspace_root).resolve()
-    return resolved.relative_to(root).as_posix()
-
-
-def file_freshness(raw_path, workspace_root=None):
-    resolved = resolve_workspace_path(raw_path, workspace_root)
-    if resolved is None or not resolved.exists() or not resolved.is_file():
-        return None
-    return hashlib.sha256(resolved.read_bytes()).hexdigest()
-
-
-def _tokenize(text):
-    return {token.lower() for token in re.findall(r"[A-Za-z0-9_]+", str(text))}
-
-
-def _parse_timestamp(value):
-    if not value:
-        return 0.0
-    try:
-        return datetime.fromisoformat(str(value)).timestamp()
-    except Exception:
-        return 0.0
-
-
-def _normalize_note(note, index):
-    if isinstance(note, str):
-        text = clip(note.strip(), 500)
-        return {
-            "text": text,
-            "tags": [],
-            "source": "",
-            "created_at": now(),
-            "note_index": index,
-            "kind": "episodic",
-        }
-
-    if not isinstance(note, dict):
-        text = clip(str(note).strip(), 500)
-        return {
-            "text": text,
-            "tags": [],
-            "source": "",
-            "created_at": now(),
-            "note_index": index,
-            "kind": "episodic",
-        }
-
-    text = clip(str(note.get("text", "")).strip(), 500)
-    tags = [str(tag).strip() for tag in _ensure_list(note.get("tags", [])) if str(tag).strip()]
-    source = str(note.get("source", "")).strip()
-    created_at = str(note.get("created_at", "")).strip() or now()
-    note_index = int(note.get("note_index", index))
-    kind = str(note.get("kind", "episodic")).strip() or "episodic"
-    return {
-        "text": text,
-        "tags": _dedupe_preserve_order(tags),
-        "source": source,
-        "created_at": created_at,
-        "note_index": note_index,
-        "kind": kind,
-    }
-
-
-def normalize_memory_state(state, workspace_root=None):
-    if state is None:
-        state = default_memory_state()
-    elif not isinstance(state, dict):
-        raise TypeError("memory state must be a mapping")
-
-    # 规范化层的作用，是把“磁盘里可能长得不太一样的旧状态”
-    # 统一整理成当前 runtime 可直接使用的紧凑结构。
-    working = state.get("working")
-    if not isinstance(working, dict):
-        working = {}
-    working.setdefault("task_summary", "")
-    working.setdefault("recent_files", [])
-    working["task_summary"] = clip(str(working.get("task_summary", "")).strip(), 300)
-    working["recent_files"] = _dedupe_preserve_order(
-        [
-            canonicalize_path(path, workspace_root)
-            for path in _ensure_list(working.get("recent_files", []))
-            if str(path).strip()
-        ]
-    )[-WORKING_FILE_LIMIT:]
-    state["working"] = working
-
-    if not str(working["task_summary"]).strip() and state.get("task"):
-        working["task_summary"] = clip(str(state.get("task", "")).strip(), 300)
-    if not working["recent_files"] and state.get("files"):
-        working["recent_files"] = _dedupe_preserve_order(
-            [
-                canonicalize_path(path, workspace_root)
-                for path in _ensure_list(state.get("files", []))
-                if str(path).strip()
-            ]
-        )[-WORKING_FILE_LIMIT:]
-
-    episodic_notes = state.get("episodic_notes")
-    if not isinstance(episodic_notes, list):
-        episodic_notes = []
-
-    if not episodic_notes and state.get("notes"):
-        episodic_notes = [
-            _normalize_note(note, index)
-            for index, note in enumerate(_ensure_list(state.get("notes", [])))
-            if str(note).strip()
-        ]
-    else:
-        normalized_notes = []
-        for index, note in enumerate(episodic_notes):
-            if isinstance(note, str) and not str(note).strip():
-                continue
-            normalized_notes.append(_normalize_note(note, index))
-        episodic_notes = normalized_notes
-    episodic_notes = episodic_notes[-EPISODIC_NOTE_LIMIT:]
-    state["episodic_notes"] = episodic_notes
-
-    file_summaries = state.get("file_summaries")
-    if not isinstance(file_summaries, dict):
-        file_summaries = {}
-    normalized_file_summaries = {}
-    for path, summary in file_summaries.items():
-        path = canonicalize_path(path, workspace_root)
-        if isinstance(summary, dict):
-            text = clip(str(summary.get("summary", "")).strip(), 500)
-            created_at = str(summary.get("created_at", "")).strip() or now()
-            freshness = summary.get("freshness")
-            freshness = None if freshness in (None, "") else str(freshness).strip() or None
-        else:
-            text = clip(str(summary).strip(), 500)
-            created_at = now()
-            freshness = None
-        if not path or not text:
-            continue
-        normalized_file_summaries[path] = {
-            "summary": text,
-            "created_at": created_at,
-            "freshness": freshness,
-        }
-    state["file_summaries"] = normalized_file_summaries
-
-    next_note_index = state.get("next_note_index")
-    if not isinstance(next_note_index, int) or next_note_index < 0:
-        next_note_index = 0
-    max_index = max([note["note_index"] for note in episodic_notes], default=-1)
-    state["next_note_index"] = max(next_note_index, max_index + 1)
-
-    state["task"] = working["task_summary"]
-    state["files"] = list(working["recent_files"])
-    state["notes"] = [note["text"] for note in episodic_notes]
-    durable_root = Path(workspace_root) / ".page" / "memory" if workspace_root is not None else None
-    durable_store = DurableMemoryStore(durable_root) if durable_root is not None else None
-    state["durable_topics"] = durable_store.topic_slugs() if durable_store is not None else []
-    return state
-
-
-def set_task_summary(state, summary, workspace_root=None):
-    state = normalize_memory_state(state, workspace_root)
-    state["working"]["task_summary"] = clip(str(summary).strip(), 300)
-    state["task"] = state["working"]["task_summary"]
-    return state
-
-
-def remember_file(state, path, workspace_root=None):
-    state = normalize_memory_state(state, workspace_root)
-    path = canonicalize_path(path, workspace_root).strip()
-    if not path:
-        return state
-    files = [item for item in state["working"]["recent_files"] if item != path]
-    files.append(path)
-    state["working"]["recent_files"] = files[-WORKING_FILE_LIMIT:]
-    state["files"] = list(state["working"]["recent_files"])
-    return state
-
-
-def append_note(state, text, tags=(), source="", created_at=None, workspace_root=None, kind="episodic"):
-    state = normalize_memory_state(state, workspace_root)
-    text = clip(str(text).strip(), 500)
-    if not text:
-        return state
-
-    normalized_tags = _dedupe_preserve_order(
-        [str(tag).strip() for tag in _ensure_list(tags) if str(tag).strip()]
-    )
-    note = {
-        "text": text,
-        "tags": normalized_tags,
-        "source": str(source).strip(),
-        "created_at": str(created_at).strip() if created_at else now(),
-        "note_index": int(state.get("next_note_index", 0)),
-        "kind": str(kind).strip() or "episodic",
-    }
-    state["next_note_index"] = note["note_index"] + 1
-
-    notes = [item for item in state["episodic_notes"] if item["text"] != note["text"]]
-    notes.append(note)
-    state["episodic_notes"] = notes[-EPISODIC_NOTE_LIMIT:]
-    state["notes"] = [item["text"] for item in state["episodic_notes"]]
-    return state
-def set_file_summary(state, path, summary, workspace_root=None):
-    state = normalize_memory_state(state, workspace_root)
-    path = canonicalize_path(path, workspace_root).strip()
-    summary = clip(str(summary).strip(), 500)
-    if not path or not summary:
-        return state
-    state["file_summaries"][path] = {
-        "summary": summary,
-        "created_at": now(),
-        "freshness": file_freshness(path, workspace_root),
-    }
-    return state
-
-
-def invalidate_file_summary(state, path, workspace_root=None):
-    state = normalize_memory_state(state, workspace_root)
-    path = canonicalize_path(path, workspace_root).strip()
-    if not path:
-        return state
-    state["file_summaries"].pop(path, None)
-    return state
-
-
-def invalidate_stale_file_summaries(state, workspace_root=None):
-    state = normalize_memory_state(state, workspace_root)
-    invalidated = []
-    for path, summary in list(state["file_summaries"].items()):
-        current_freshness = file_freshness(path, workspace_root)
-        if summary.get("freshness") == current_freshness:
-            continue
-        invalidated.append(path)
-        state["file_summaries"].pop(path, None)
-    return state, invalidated
-
-
-def summarize_read_result(result, limit=180):
-    # 我们不会把完整文件内容塞进记忆层，
-    # 这里只保留足够提醒下一轮“刚刚读到了什么”的短摘要。
-    lines = [line.strip() for line in str(result).splitlines() if line.strip()]
-    if not lines:
-        return "(empty)"
-    if lines[0].startswith("# "):
-        lines = lines[1:]
-    if not lines:
-        return "(empty)"
-    summary = " | ".join(lines[:3])
-    return clip(summary, limit)
-
-
-def retrieval_candidates(state, query, limit=3, workspace_root=None):
-    state = normalize_memory_state(state, workspace_root)
-    query_tokens = _tokenize(query)
-    ranked = []
-    for note in state["episodic_notes"]:
-        # 召回逻辑故意保持简单透明：先看 tag 精确命中，
-        # 再看关键词重叠，最后看新旧程度。这里不引入 embedding。
-        note_tags = {tag.lower() for tag in note.get("tags", [])}
-        note_tokens = _tokenize(note.get("text", "")) | _tokenize(note.get("source", "")) | note_tags
-        exact_tag_match = int(bool(query_tokens & note_tags))
-        keyword_overlap = len(query_tokens & note_tokens)
-        if exact_tag_match == 0 and keyword_overlap == 0:
-            continue
-        recency = _parse_timestamp(note.get("created_at"))
-        note_index = int(note.get("note_index", 0))
-        ranked.append(((exact_tag_match, keyword_overlap, recency, note_index), note))
-
-    if workspace_root is not None:
-        durable_store = DurableMemoryStore(Path(workspace_root) / ".page" / "memory")
-        for note in durable_store.retrieval_candidates(query, limit=limit):
-            note_tags = {tag.lower() for tag in note.get("tags", [])}
-            note_tokens = _tokenize(note.get("text", "")) | _tokenize(note.get("source", "")) | note_tags
-            exact_tag_match = int(bool(query_tokens & note_tags))
-            keyword_overlap = len(query_tokens & note_tokens)
-            recency = _parse_timestamp(note.get("created_at"))
-            ranked.append(((exact_tag_match, keyword_overlap, recency, -1), note))
-
-    ranked.sort(key=lambda item: item[0], reverse=True)
-    return [note for _, note in ranked[:limit]]
-
-
-def retrieval_view(state, query, limit=3, workspace_root=None):
-    candidates = retrieval_candidates(state, query, limit=limit, workspace_root=workspace_root)
-    lines = ["Relevant memory:"]
-    if not candidates:
-        lines.append("- none")
-        return "\n".join(lines)
-    for note in candidates:
-        lines.append(f"- {note['text']}")
-    return "\n".join(lines)
-
-
-def render_memory_text(state, workspace_root=None):
-    state = normalize_memory_state(state, workspace_root)
-    # 这里渲染的是给模型看的紧凑“仪表盘”，不是完整回放。
-    # 笔记正文默认不展开，只有在相关召回时才按需拿出来。
-    lines = [
-        "Memory:",
-        f"- task: {state['working']['task_summary'] or '-'}",
-        f"- recent_files: {', '.join(state['working']['recent_files']) or '-'}",
-    ]
-
-    summaries = []
-    for path in state["working"]["recent_files"][:FILE_SUMMARY_LIMIT]:
-        summary = state["file_summaries"].get(path, {})
-        current_freshness = file_freshness(path, workspace_root)
-        if summary.get("summary", "") and summary.get("freshness") == current_freshness:
-            summaries.append(f"- {path}: {summary['summary']}")
-    if summaries:
-        lines.append("- file_summaries:")
-        lines.extend(f"  {line}" for line in summaries)
-    else:
-        lines.append("- file_summaries: -")
-
-    lines.append(f"- episodic_notes: {len(state['episodic_notes'])}")
-    durable_topics = state.get("durable_topics", [])
-    lines.append(f"- durable_topics: {', '.join(durable_topics) or '-'}")
-    return "\n".join(lines)
-
-
-def is_effectively_empty(state, workspace_root=None):
-    state = normalize_memory_state(state, workspace_root)
-    return (
-        not str(state["working"]["task_summary"]).strip()
-        and not state["working"]["recent_files"]
-        and not state["episodic_notes"]
-        and not state["file_summaries"]
-    )
-
-
-class LayeredMemory:
-    def __init__(self, state=None, workspace_root=None):
-        self.workspace_root = workspace_root
-        self.state = normalize_memory_state(state, workspace_root)
-        self.durable_store = DurableMemoryStore(Path(workspace_root) / ".page" / "memory") if workspace_root is not None else None
-
-    def to_dict(self):
-        self.state = normalize_memory_state(self.state, self.workspace_root)
-        return self.state
-
-    def canonical_path(self, path):
-        return canonicalize_path(path, self.workspace_root)
-
-    def set_task_summary(self, summary):
-        self.state = set_task_summary(self.state, summary, self.workspace_root)
-        return self
-
-    def remember_file(self, path):
-        self.state = remember_file(self.state, path, self.workspace_root)
-        return self
-
-    def append_note(self, text, tags=(), source="", created_at=None, kind="episodic"):
-        self.state = append_note(
-            self.state,
-            text,
-            tags=tags,
-            source=source,
-            created_at=created_at,
-            workspace_root=self.workspace_root,
-            kind=kind,
-        )
-        return self
-
-    def set_file_summary(self, path, summary):
-        self.state = set_file_summary(self.state, path, summary, self.workspace_root)
-        return self
-
-    def invalidate_file_summary(self, path):
-        self.state = invalidate_file_summary(self.state, path, self.workspace_root)
-        return self
-
-    def invalidate_stale_file_summaries(self):
-        self.state, invalidated = invalidate_stale_file_summaries(self.state, self.workspace_root)
-        return invalidated
-
-    def retrieval_candidates(self, query, limit=3):
-        return retrieval_candidates(self.state, query, limit=limit, workspace_root=self.workspace_root)
-
-    def retrieval_view(self, query, limit=3):
-        return retrieval_view(self.state, query, limit=limit, workspace_root=self.workspace_root)
-
-    def render_memory_text(self):
-        return render_memory_text(self.state, self.workspace_root)
-
-    def promote_durable(self, promotions):
-        if self.durable_store is None:
-            return [], []
-        self.state = normalize_memory_state(self.state, self.workspace_root)
-        promoted, superseded = self.durable_store.promote(promotions)
-        self.state = normalize_memory_state(self.state, self.workspace_root)
-        return promoted, superseded
+# Share the module object so old import paths and patches reach the live implementation.
+sys.modules[__name__] = _implementation
````

## `page/prompt_prefix.py` · 修改

[查看文件](../../page/prompt_prefix.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/prompt_prefix.py
+++ b/page/prompt_prefix.py
@@ -1,102 +1,8 @@
-"""Stable prompt prefix construction."""
+"""Compatibility import for the former module path."""
 
-import hashlib
-import json
-import textwrap
-from dataclasses import dataclass
+import sys
 
-from .workspace import now
+import page.core.context.prompt_prefix as _implementation
 
-
-@dataclass
-class PromptPrefix:
-    # prefix 除了文本本身，还带一小份元数据，
-    # 这样 runtime 才能明确判断 prefix 是否可以复用。
-    text: str
-    hash: str
-    workspace_fingerprint: str
-    tool_signature: str
-    built_at: str
-
-
-def tool_signature(tools):
-    payload = []
-    for name in sorted(tools):
-        tool = tools[name]
-        payload.append(
-            {
-                "name": name,
-                "schema": tool["schema"],
-                "input_schema": tool.get("input_schema", {}),
-                "risky": tool["risky"],
-                "description": tool["description"],
-            }
-        )
-    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
-
-
-def build_prompt_prefix(workspace, tools, built_at=None, tool_protocol="text"):
-    tool_lines = []
-    for name, tool in tools.items():
-        fields = ", ".join(f"{key}: {value}" for key, value in tool["schema"].items())
-        risk = "approval required" if tool["risky"] else "safe"
-        tool_lines.append(f"- {name}({fields}) [{risk}] {tool['description']}")
-    tool_text = "\n".join(tool_lines)
-    if tool_protocol == "native":
-        protocol_rules = """- Use the structurally supplied tools instead of printing tool-call tags.
-        - When the task is complete, return a concise normal-text answer.
-        - Never invent tool results."""
-        examples = "Use the provider's native tool-call structure; final answers are normal text."
-    else:
-        protocol_rules = """- Return exactly one <tool>...</tool> or one <final>...</final>.
-        - Tool calls must look like:
-          <tool>{\"name\":\"tool_name\",\"args\":{...}}</tool>
-        - For write_file and patch_file with multi-line text, prefer XML style:
-          <tool name=\"write_file\" path=\"file.py\"><content>...</content></tool>
-        - Final answers must look like:
-          <final>your answer</final>
-        - Never invent tool results."""
-        examples = "\n".join(
-            [
-                '<tool>{"name":"list_files","args":{"path":"."}}</tool>',
-                '<tool>{"name":"read_file","args":{"path":"README.md","start":1,"end":80}}</tool>',
-                '<tool name="write_file" path="binary_search.py"><content>def binary_search(nums, target):\n    return -1\n</content></tool>',
-                '<tool name="patch_file" path="binary_search.py"><old_text>return -1</old_text><new_text>return mid</new_text></tool>',
-                '<tool>{"name":"run_shell","args":{"command":"uv run --with pytest python -m pytest -q","timeout":20}}</tool>',
-                "<final>Done.</final>",
-            ]
-        )
-    # prefix 可以理解成 agent 的“工作手册”：
-    # 它是谁、工具怎么调用、当前仓库是什么状态，都写在这里。
-    text = textwrap.dedent(
-        f"""\
-        You are page, a small local coding agent working inside a local repository.
-
-        Rules:
-        - Use tools instead of guessing about the workspace.
-        {protocol_rules}
-        - Keep answers concise and concrete.
-        - If the user asks you to create or update a specific file and the path is clear, use write_file or patch_file instead of repeatedly listing files.
-        - Before writing tests for existing code, read the implementation first.
-        - When writing tests, match the current implementation unless the user explicitly asked you to change the code.
-        - New files should be complete and runnable, including obvious imports.
-        - Do not repeat the same tool call with the same arguments if it did not help. Choose a different tool or return a final answer.
-        - Required tool arguments must not be empty. Do not call read_file, write_file, patch_file, run_shell, or delegate with args={{}}.
-
-        Tools:
-        {tool_text}
-
-        Valid response examples:
-        {examples}
-
-        {workspace.text()}
-        """
-    ).strip()
-    signature = tool_signature(tools)
-    return PromptPrefix(
-        text=text,
-        hash=hashlib.sha256(text.encode("utf-8")).hexdigest(),
-        workspace_fingerprint=workspace.fingerprint(),
-        tool_signature=signature,
-        built_at=built_at or now(),
-    )
+# Share the module object so old import paths and patches reach the live implementation.
+sys.modules[__name__] = _implementation
````

## `page/providers/__init__.py` · 修改

[查看文件](../../page/providers/__init__.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/providers/__init__.py
+++ b/page/providers/__init__.py
@@ -1,6 +1,11 @@
 """Model provider adapters."""
 
-from .clients import AnthropicCompatibleModelClient, FakeModelClient, OllamaModelClient, OpenAICompatibleModelClient
+from .clients import (
+    AnthropicCompatibleModelClient,
+    FakeModelClient,
+    OllamaModelClient,
+    OpenAICompatibleModelClient,
+)
 
 __all__ = [
     "AnthropicCompatibleModelClient",
````

## `page/providers/clients.py` · 修改

[查看文件](../../page/providers/clients.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/providers/clients.py
+++ b/page/providers/clients.py
@@ -1,600 +1,8 @@
-"""模型后端适配层。
+"""Compatibility import for the former module path."""
 
-runtime 只关心一件事：给我一个 prompt，我拿回一段文本。
-不同 provider 在 HTTP 接口、响应结构、是否支持 prompt cache 上都有差异，
-这些差异都在这里被抹平成统一的 complete() 接口。
-"""
+import sys
 
-import json
-import time
-from http.client import RemoteDisconnected
-import urllib.error
-import urllib.parse
-import urllib.request
+import page.core.providers.clients as _implementation
 
-from .tool_calling import (
-    ModelResponse,
-    anthropic_tool_calls,
-    anthropic_tool_definitions,
-    openai_tool_calls,
-    openai_tool_definitions,
-)
-
-OPENAI_COMPATIBLE_USER_AGENT = "page/0.1"
-
-
-def _trace_http(callback, event, url, attempt, **payload):
-    if callback is None:
-        return
-    # 认证请求头不采集；URL 里的用户信息也不能进入日志。
-    parsed = urllib.parse.urlsplit(url)
-    safe_url = parsed._replace(netloc=parsed.netloc.rsplit("@", 1)[-1]).geturl()
-    callback(event, {"url": safe_url, "attempt": attempt, **payload})
-
-
-class FakeModelClient:
-    def __init__(self, outputs):
-        self.outputs = list(outputs)
-        self.prompts = []
-        self.supports_prompt_cache = False
-        self.last_completion_metadata = {}
-
-    def complete(self, prompt, max_new_tokens, **kwargs):
-        self.prompts.append(prompt)
-        if not getattr(self, "last_completion_metadata", None):
-            self.last_completion_metadata = {}
-        if not self.outputs:
-            raise RuntimeError("fake model ran out of outputs")
-        return self.outputs.pop(0)
-
-
-class OllamaModelClient:
-    supports_http_trace = True
-
-    def __init__(self, model, host, temperature, top_p, timeout):
-        self.model = model
-        self.host = host.rstrip("/")
-        self.temperature = temperature
-        self.top_p = top_p
-        self.timeout = timeout
-        self.supports_prompt_cache = False
-        self.last_completion_metadata = {}
-        self.provider_name = "ollama"
-
-    def complete(self, prompt, max_new_tokens, *, trace_callback=None, **kwargs):
-        # Ollama 当前不支持我们这里接入的 prompt cache 语义，
-        # 所以 runtime 传下来的缓存参数会被忽略。
-        self.last_completion_metadata = {}
-        payload = {
-            "model": self.model,
-            "prompt": prompt,
-            "stream": False,
-            "raw": False,
-            "think": False,
-            "options": {
-                "num_predict": max_new_tokens,
-                "temperature": self.temperature,
-                "top_p": self.top_p,
-            },
-        }
-        request = urllib.request.Request(
-            self.host + "/api/generate",
-            data=json.dumps(payload).encode("utf-8"),
-            headers={"Content-Type": "application/json"},
-            method="POST",
-        )
-        _trace_http(trace_callback, "model_http_request", request.full_url, 1, body=payload)
-        try:
-            with urllib.request.urlopen(request, timeout=self.timeout) as response:
-                body_text = response.read().decode("utf-8")
-                _trace_http(
-                    trace_callback, "model_http_response", request.full_url, 1,
-                    status=getattr(response, "status", None), body=body_text,
-                )
-                data = json.loads(body_text)
-        except urllib.error.HTTPError as exc:
-            body = exc.read().decode("utf-8", errors="replace")
-            _trace_http(trace_callback, "model_http_response", request.full_url, 1, status=exc.code, body=body)
-            raise RuntimeError(f"Ollama request failed with HTTP {exc.code}: {body}") from exc
-        except urllib.error.URLError as exc:
-            _trace_http(trace_callback, "model_http_error", request.full_url, 1, error=str(exc))
-            raise RuntimeError(
-                "Could not reach Ollama.\n"
-                "Make sure `ollama serve` is running and the model is available.\n"
-                f"Host: {self.host}\n"
-                f"Model: {self.model}"
-            ) from exc
-        except OSError as exc:
-            _trace_http(trace_callback, "model_http_error", request.full_url, 1, error=str(exc))
-            raise
-
-        if data.get("error"):
-            raise RuntimeError(f"Ollama error: {data['error']}")
-        return data.get("response", "")
-
-
-def _normalize_versioned_base_url(base_url):
-    base = str(base_url).rstrip("/")
-    if not base.endswith("/v1"):
-        base += "/v1"
-    return base
-
-
-def _extract_openai_text(data):
-    if data.get("output_text"):
-        return data["output_text"]
-
-    for item in data.get("output", []):
-        for content in item.get("content", []):
-            if isinstance(content, dict):
-                text = content.get("text")
-                if text:
-                    return text
-
-    choices = data.get("choices", [])
-    if choices:
-        message = choices[0].get("message", {})
-        content = message.get("content")
-        if isinstance(content, str):
-            return content
-        if isinstance(content, list):
-            for item in content:
-                if isinstance(item, dict):
-                    text = item.get("text")
-                    if text:
-                        return text
-
-    return ""
-
-
-def _extract_openai_text_from_sse(body_text):
-    last_response = None
-    deltas = []
-    for line in body_text.splitlines():
-        line = line.strip()
-        if not line.startswith("data:"):
-            continue
-        payload = line[len("data:"):].strip()
-        if not payload or payload == "[DONE]":
-            continue
-        try:
-            event = json.loads(payload)
-        except json.JSONDecodeError:
-            continue
-        event_type = event.get("type", "")
-        if event_type == "response.output_text.delta":
-            delta = event.get("delta")
-            if isinstance(delta, str):
-                deltas.append(delta)
-            continue
-        if event_type == "response.output_text.done":
-            text = event.get("text")
-            if isinstance(text, str) and text:
-                return text
-        part = event.get("part")
-        if isinstance(part, dict):
-            text = part.get("text")
-            if isinstance(text, str) and text:
-                return text
-        item = event.get("item")
-        if isinstance(item, dict):
-            text = _extract_openai_text({"output": [item]})
-            if text:
-                return text
-        response = event.get("response")
-        if isinstance(response, dict):
-            last_response = response
-            text = _extract_openai_text(response)
-            if text:
-                return text
-        text = _extract_openai_text(event)
-        if text:
-            return text
-    if deltas:
-        return "".join(deltas)
-    if isinstance(last_response, dict):
-        return _extract_openai_text(last_response)
-    return ""
-
-
-def _extract_openai_response_from_sse(body_text):
-    last_response = None
-    deltas = []
-    for line in body_text.splitlines():
-        line = line.strip()
-        if not line.startswith("data:"):
-            continue
-        payload = line[len("data:"):].strip()
-        if not payload or payload == "[DONE]":
-            continue
-        try:
-            event = json.loads(payload)
-        except json.JSONDecodeError:
-            continue
-        response = event.get("response")
-        if isinstance(response, dict):
-            last_response = response
-            if event.get("type") == "response.completed":
-                text = _extract_openai_text(response)
-                if text:
-                    return text, response
-        event_type = event.get("type", "")
-        if event_type == "response.output_text.delta":
-            delta = event.get("delta")
-            if isinstance(delta, str):
-                deltas.append(delta)
-        elif event_type == "response.output_text.done":
-            text = event.get("text")
-            if isinstance(text, str) and text:
-                return text, last_response or {}
-        else:
-            text = _extract_openai_text(event)
-            if text:
-                return text, event
-    if deltas:
-        return "".join(deltas), last_response or {}
-    if isinstance(last_response, dict):
-        return _extract_openai_text(last_response), last_response
-    return "", {}
-
-
-def _extract_usage_cache_details(data):
-    # 把不同 OpenAI-compatible 返回里的 usage 字段整理成统一结构，
-    # 让 runtime/trace/report 不需要关心 provider 细节。
-    usage = data.get("usage") or {}
-    input_tokens = usage.get("input_tokens", usage.get("prompt_tokens"))
-    output_tokens = usage.get("output_tokens", usage.get("completion_tokens"))
-    input_details = usage.get("input_tokens_details") or usage.get("prompt_tokens_details") or {}
-    cached_tokens = int(input_details.get("cached_tokens") or 0)
-    total_tokens = usage.get("total_tokens")
-    if total_tokens is None and isinstance(input_tokens, int) and isinstance(output_tokens, int):
-        total_tokens = input_tokens + output_tokens
-    return {
-        "input_tokens": input_tokens,
-        "output_tokens": output_tokens,
-        "total_tokens": total_tokens,
-        "cached_tokens": cached_tokens,
-        "cache_hit": cached_tokens > 0,
-    }
-
-
-class OpenAICompatibleModelClient:
-    supports_http_trace = True
-
-    def __init__(self, model, base_url, api_key, temperature, timeout):
-        self.model = model
-        self.base_url = _normalize_versioned_base_url(base_url)
-        self.api_key = api_key
-        self.temperature = temperature
-        self.timeout = timeout
-        # 当前只在明确支持 prompt cache 语义的后端上启用这条链路，
-        # 避免对不支持的后端传一个"看起来统一、其实没意义"的伪参数。
-        self.supports_prompt_cache = any(host in self.base_url for host in ("openai.com", "right.codes"))
-        self.last_completion_metadata = {}
-        self.provider_name = "openai"
-
-    def complete(
-        self,
-        prompt,
-        max_new_tokens,
-        prompt_cache_key=None,
-        prompt_cache_retention=None,
-        tools=None,
-        observations=None,
-        continuation=None,
-        trace_callback=None,
-    ):
-        """向 OpenAI-compatible `/responses` 接口发起一次模型调用。
-
-        为什么存在：
-        runtime 不应该知道 HTTP 细节、SSE 细节、usage 字段长什么样，
-        更不应该自己去判断 prompt cache 参数要不要带。这个函数把这些后端
-        细节都包起来，对上层暴露统一的 `complete()` 行为。
-
-        输入 / 输出：
-        - 输入：完整 prompt、最大输出 token，以及可选的 prompt cache 参数
-        - 输出：模型最终文本；同时把 usage / cached_tokens 等元数据写进
-          `self.last_completion_metadata`
-
-        在 agent 链路里的位置：
-        它位于 `Pico.ask()` 的模型调用阶段，是稳定前缀缓存复用链路真正
-        落到 provider API 的地方。
-        """
-        self.last_completion_metadata = {}
-        native = tools is not None
-        observations = list(observations or [])
-        continuation = dict(continuation or {})
-        request_input = [
-            {
-                "role": "user",
-                "content": [{"type": "input_text", "text": prompt}],
-            }
-        ]
-        if native and observations:
-            request_input = [
-                {
-                    "type": "function_call_output",
-                    "call_id": item["call_id"],
-                    "output": item["content"],
-                }
-                for item in observations
-            ]
-        payload = {
-            "model": self.model,
-            "input": request_input,
-            "max_output_tokens": max_new_tokens,
-            "stream": False,
-        }
-        if self.temperature is not None:
-            payload["temperature"] = self.temperature
-        if native:
-            payload["tools"] = openai_tool_definitions(tools)
-            previous_response_id = str(continuation.get("response_id", ""))
-            if previous_response_id:
-                payload["previous_response_id"] = previous_response_id
-        # runtime 传入的是"稳定前缀"的签名，而不是整段 prompt 的签名。
-        # 这样缓存复用针对的是稳定段，不会因为动态 history 每轮变化而失效。
-        if self.supports_prompt_cache and prompt_cache_key:
-            payload["prompt_cache_key"] = prompt_cache_key
-        if self.supports_prompt_cache and prompt_cache_retention:
-            payload["prompt_cache_retention"] = prompt_cache_retention
-
-        headers = {
-            "Content-Type": "application/json",
-            "Accept": "application/json",
-            "User-Agent": OPENAI_COMPATIBLE_USER_AGENT,
-        }
-        if self.api_key:
-            headers["Authorization"] = f"Bearer {self.api_key}"
-
-        request = urllib.request.Request(
-            self.base_url + "/responses",
-            data=json.dumps(payload).encode("utf-8"),
-            headers=headers,
-            method="POST",
-        )
-        attempts = 3
-        for attempt in range(attempts):
-            _trace_http(trace_callback, "model_http_request", request.full_url, attempt + 1, body=payload)
-            try:
-                with urllib.request.urlopen(request, timeout=self.timeout) as response:
-                    body_text = response.read().decode("utf-8")
-                    _trace_http(
-                        trace_callback, "model_http_response", request.full_url, attempt + 1,
-                        status=getattr(response, "status", None), body=body_text,
-                    )
-                    headers = getattr(response, "headers", {}) or {}
-                    content_type = headers.get("Content-Type", "")
-                break
-            except urllib.error.HTTPError as exc:
-                body = exc.read().decode("utf-8", errors="replace")
-                _trace_http(
-                    trace_callback, "model_http_response", request.full_url, attempt + 1,
-                    status=exc.code, body=body,
-                )
-                if exc.code >= 500 and attempt < attempts - 1:
-                    time.sleep(0.5 * (attempt + 1))
-                    continue
-                raise RuntimeError(f"OpenAI-compatible request failed with HTTP {exc.code}: {body}") from exc
-            except (urllib.error.URLError, RemoteDisconnected) as exc:
-                _trace_http(trace_callback, "model_http_error", request.full_url, attempt + 1, error=str(exc))
-                if attempt < attempts - 1:
-                    time.sleep(0.5 * (attempt + 1))
-                    continue
-                raise RuntimeError(
-                    "Could not reach the OpenAI-compatible backend.\n"
-                    f"Base URL: {self.base_url}\n"
-                    f"Model: {self.model}"
-                ) from exc
-            except OSError as exc:
-                _trace_http(trace_callback, "model_http_error", request.full_url, attempt + 1, error=str(exc))
-                raise
-
-        # 有些兼容后端返回普通 JSON，有些返回 SSE。
-        # 这里两种都接住，并尽量统一抽取文本和 usage/cache 元数据。
-        if content_type.startswith("text/event-stream") or body_text.lstrip().startswith("data:"):
-            text, response_data = _extract_openai_response_from_sse(body_text)
-            if isinstance(response_data, dict) and response_data:
-                # 这些元数据会一路传回 runtime，进入 trace 和 report，
-                # 用来观察 prompt cache 是否真的命中。
-                self.last_completion_metadata = {
-                    "prompt_cache_supported": self.supports_prompt_cache,
-                    "prompt_cache_key": prompt_cache_key,
-                    "prompt_cache_retention": prompt_cache_retention,
-                    **_extract_usage_cache_details(response_data),
-                }
-            if native and isinstance(response_data, dict) and response_data:
-                return ModelResponse(
-                    text=text,
-                    tool_calls=openai_tool_calls(response_data),
-                    continuation={"response_id": str(response_data.get("id", ""))},
-                    metadata=dict(self.last_completion_metadata),
-                )
-            if text:
-                return text
-            raise RuntimeError("OpenAI-compatible error: could not extract text from event stream response")
-
-        try:
-            data = json.loads(body_text)
-        except json.JSONDecodeError as exc:
-            raise RuntimeError(
-                "OpenAI-compatible error: backend returned non-JSON content that could not be parsed"
-            ) from exc
-        if data.get("error"):
-            raise RuntimeError(f"OpenAI-compatible error: {data['error']}")
-        self.last_completion_metadata = {
-            "prompt_cache_supported": self.supports_prompt_cache,
-            "prompt_cache_key": prompt_cache_key,
-            "prompt_cache_retention": prompt_cache_retention,
-            **_extract_usage_cache_details(data),
-        }
-        text = _extract_openai_text(data)
-        if native:
-            return ModelResponse(
-                text=text,
-                tool_calls=openai_tool_calls(data),
-                continuation={"response_id": str(data.get("id", ""))},
-                metadata=dict(self.last_completion_metadata),
-            )
-        return text
-
-
-def _extract_anthropic_text(data):
-    # print(data)
-    for item in data.get("content", []):
-        if isinstance(item, dict) and item.get("type") == "text":
-            text = item.get("text")
-            if isinstance(text, str) and text:
-                return text
-    return ""
-
-
-class AnthropicCompatibleModelClient:
-    supports_http_trace = True
-
-    def __init__(self, model, base_url, api_key, temperature, timeout):
-        self.model = model
-        self.base_url = _normalize_versioned_base_url(base_url)
-        self.api_key = api_key
-        self.temperature = temperature
-        self.timeout = timeout
-        self.supports_prompt_cache = False
-        self.last_completion_metadata = {}
-        self.provider_name = "anthropic"
-
-    def complete(
-        self,
-        prompt,
-        max_new_tokens,
-        prompt_cache_key=None,
-        prompt_cache_retention=None,
-        tools=None,
-        observations=None,
-        continuation=None,
-        trace_callback=None,
-    ):
-        # 为了保持统一接口，runtime 仍然会传缓存参数进来；
-        # 这里只是显式丢弃，因为当前 Anthropic-compatible 路径没有接缓存复用。
-        del prompt_cache_key, prompt_cache_retention
-        self.last_completion_metadata = {}
-        native = tools is not None
-        observations = list(observations or [])
-        continuation = dict(continuation or {})
-        messages = list(continuation.get("messages", []) or [])
-        if not messages:
-            messages = [
-                {
-                    "role": "user",
-                    "content": [{"type": "text", "text": prompt}],
-                }
-            ]
-        if native and observations:
-            messages.append(
-                {
-                    "role": "user",
-                    "content": [
-                        {
-                            "type": "tool_result",
-                            "tool_use_id": item["call_id"],
-                            "content": item["content"],
-                            "is_error": bool(item.get("is_error", False)),
-                        }
-                        for item in observations
-                    ],
-                }
-            )
-        payload = {
-            "model": self.model,
-            "messages": messages,
-            "max_tokens": max_new_tokens,
-            "stream": False,
-        }
-        if self.temperature is not None:
-            payload["temperature"] = self.temperature
-        if native:
-            payload["tools"] = anthropic_tool_definitions(tools)
-
-        headers = {
-            "Content-Type": "application/json",
-            "x-api-key": self.api_key,
-            "anthropic-version": "2023-06-01",
-        }
-
-        request = urllib.request.Request(
-            self.base_url + "/messages",
-            data=json.dumps(payload).encode("utf-8"),
-            headers=headers,
-            method="POST",
-        )
-        attempts = 3
-        last_content_types = []
-        for attempt in range(attempts):
-            _trace_http(trace_callback, "model_http_request", request.full_url, attempt + 1, body=payload)
-            try:
-                with urllib.request.urlopen(request, timeout=self.timeout) as response:
-                    body_text = response.read().decode("utf-8")
-                    _trace_http(
-                        trace_callback, "model_http_response", request.full_url, attempt + 1,
-                        status=getattr(response, "status", None), body=body_text,
-                    )
-            except urllib.error.HTTPError as exc:
-                body = exc.read().decode("utf-8", errors="replace")
-                _trace_http(
-                    trace_callback, "model_http_response", request.full_url, attempt + 1,
-                    status=exc.code, body=body,
-                )
-                if exc.code >= 500 and attempt < attempts - 1:
-                    time.sleep(0.5 * (attempt + 1))
-                    continue
-                raise RuntimeError(f"Anthropic-compatible request failed with HTTP {exc.code}: {body}") from exc
-            except (urllib.error.URLError, RemoteDisconnected) as exc:
-                _trace_http(trace_callback, "model_http_error", request.full_url, attempt + 1, error=str(exc))
-                if attempt < attempts - 1:
-                    time.sleep(0.5 * (attempt + 1))
-                    continue
-                raise RuntimeError(
-                    "Could not reach the Anthropic-compatible backend.\n"
-                    f"Base URL: {self.base_url}\n"
-                    f"Model: {self.model}"
-                ) from exc
-            except OSError as exc:
-                _trace_http(trace_callback, "model_http_error", request.full_url, attempt + 1, error=str(exc))
-                raise
-            try:
-                data = json.loads(body_text)
-            except json.JSONDecodeError as exc:
-                raise RuntimeError(
-                    "Anthropic-compatible error: backend returned non-JSON content that could not be parsed"
-                ) from exc
-            if data.get("error"):
-                raise RuntimeError(f"Anthropic-compatible error: {data['error']}")
-            self.last_completion_metadata = {
-                "prompt_cache_supported": False,
-                **_extract_usage_cache_details(data),
-            }
-            text = _extract_anthropic_text(data)
-            if native:
-                content = list(data.get("content", []) or [])
-                return ModelResponse(
-                    text=text,
-                    tool_calls=anthropic_tool_calls(data),
-                    continuation={
-                        "messages": messages + [{"role": "assistant", "content": content}]
-                    },
-                    metadata=dict(self.last_completion_metadata),
-                )
-            if text:
-                return text
-            last_content_types = [
-                str(item.get("type", "unknown"))
-                for item in data.get("content", [])
-                if isinstance(item, dict)
-            ]
-            if attempt < attempts - 1:
-                time.sleep(0.5 * (attempt + 1))
-                continue
-        types = ",".join(last_content_types) or "none"
-        raise RuntimeError(
-            "Anthropic-compatible error: response contained no final text "
-            f"after {attempts} attempts (content types: {types})"
-        )
+# Share the module object so old import paths and patches reach the live implementation.
+sys.modules[__name__] = _implementation
````

## `page/providers/tool_calling.py` · 修改

[查看文件](../../page/providers/tool_calling.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/providers/tool_calling.py
+++ b/page/providers/tool_calling.py
@@ -1,113 +1,8 @@
-"""Provider-neutral native tool-calling data structures and adapters."""
+"""Compatibility import for the former module path."""
 
-from dataclasses import asdict, dataclass, field
-import json
+import sys
 
+import page.core.providers.tool_calling as _implementation
 
-@dataclass(frozen=True)
-class ToolCall:
-    call_id: str
-    name: str
-    arguments: dict
-
-    def to_dict(self):
-        return asdict(self)
-
-
-@dataclass(frozen=True)
-class ToolObservation:
-    call_id: str
-    name: str
-    content: str
-    is_error: bool = False
-
-    def to_dict(self):
-        return asdict(self)
-
-
-@dataclass
-class ModelResponse:
-    text: str = ""
-    tool_calls: list[ToolCall] = field(default_factory=list)
-    continuation: dict = field(default_factory=dict)
-    metadata: dict = field(default_factory=dict)
-
-
-def parse_json_arguments(value):
-    """Normalize provider arguments to a JSON object."""
-    if isinstance(value, dict):
-        return dict(value)
-    if not isinstance(value, str):
-        raise ValueError("tool arguments must be a JSON object")
-    try:
-        parsed = json.loads(value)
-    except json.JSONDecodeError as exc:
-        raise ValueError("tool arguments contain malformed JSON") from exc
-    if not isinstance(parsed, dict):
-        raise ValueError("tool arguments must be a JSON object")
-    return parsed
-
-
-def neutral_tool_definitions(tools):
-    return [
-        {
-            "name": name,
-            "description": str(tool.get("description", "")),
-            "input_schema": dict(tool["input_schema"]),
-        }
-        for name, tool in tools.items()
-    ]
-
-
-def openai_tool_definitions(tools):
-    return [
-        {
-            "type": "function",
-            "name": tool["name"],
-            "description": tool["description"],
-            "parameters": tool["input_schema"],
-            "strict": False,
-        }
-        for tool in tools
-    ]
-
-
-def anthropic_tool_definitions(tools):
-    return [
-        {
-            "name": tool["name"],
-            "description": tool["description"],
-            "input_schema": tool["input_schema"],
-        }
-        for tool in tools
-    ]
-
-
-def openai_tool_calls(data):
-    calls = []
-    for item in data.get("output", []):
-        if not isinstance(item, dict) or item.get("type") != "function_call":
-            continue
-        calls.append(
-            ToolCall(
-                call_id=str(item.get("call_id") or item.get("id") or ""),
-                name=str(item.get("name") or ""),
-                arguments=parse_json_arguments(item.get("arguments", {})),
-            )
-        )
-    return calls
-
-
-def anthropic_tool_calls(data):
-    calls = []
-    for item in data.get("content", []):
-        if not isinstance(item, dict) or item.get("type") != "tool_use":
-            continue
-        calls.append(
-            ToolCall(
-                call_id=str(item.get("id") or ""),
-                name=str(item.get("name") or ""),
-                arguments=parse_json_arguments(item.get("input", {})),
-            )
-        )
-    return calls
+# Share the module object so old import paths and patches reach the live implementation.
+sys.modules[__name__] = _implementation
````

## `page/run_store.py` · 修改

[查看文件](../../page/run_store.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/run_store.py
+++ b/page/run_store.py
@@ -1,85 +1,8 @@
-"""运行工件落盘。
+"""Compatibility import for the former module path."""
 
-session.json 负责保存“可恢复的会话状态”；RunStore 负责保存“单次运行的审计工件”，
-例如 task_state、trace 和 report。两者分开后，恢复现场和复盘证据不会混在一起。
-"""
+import sys
 
-import json
-import tempfile
-from pathlib import Path
+import page.core.observability.run_store as _implementation
 
-
-def _run_id(value):
-    if hasattr(value, "run_id"):
-        return value.run_id
-    return str(value)
-
-
-class RunStore:
-    def __init__(self, root):
-        self.root = Path(root)
-        self.root.mkdir(parents=True, exist_ok=True)
-
-    def run_dir(self, run_id):
-        return self.root / _run_id(run_id)
-
-    def task_state_path(self, run_id):
-        return self.run_dir(run_id) / "task_state.json"
-
-    def trace_path(self, run_id):
-        return self.run_dir(run_id) / "trace.jsonl"
-
-    def report_path(self, run_id):
-        return self.run_dir(run_id) / "report.json"
-
-    def start_run(self, task_state):
-        # 每次 ask() 都会生成一个 run 目录。
-        # 这样一次用户请求对应一组独立工件，后续排查更容易。
-        run_dir = self.run_dir(task_state)
-        run_dir.mkdir(parents=True, exist_ok=True)
-        self.write_task_state(task_state)
-        return run_dir
-
-    def write_task_state(self, task_state):
-        path = self.task_state_path(task_state)
-        path.parent.mkdir(parents=True, exist_ok=True)
-        self._write_json_atomic(path, task_state.to_dict())
-        return path
-
-    def append_trace(self, task_state, event):
-        path = self.trace_path(task_state)
-        path.parent.mkdir(parents=True, exist_ok=True)
-        # trace 采用 jsonl 追加写入，原因是 agent 运行过程是流式事件序列，
-        # 逐条落盘比“最后一次性写整份 trace”更稳，也更适合调试。
-        with path.open("a", encoding="utf-8") as handle:
-            handle.write(json.dumps(event, sort_keys=True, ensure_ascii=True))
-            handle.write("\n")
-        return path
-
-    def write_report(self, task_state, report):
-        path = self.report_path(task_state)
-        path.parent.mkdir(parents=True, exist_ok=True)
-        self._write_json_atomic(path, report)
-        return path
-
-    def load_task_state(self, task_id):
-        return json.loads(self.task_state_path(task_id).read_text(encoding="utf-8"))
-
-    def load_report(self, task_id):
-        return json.loads(self.report_path(task_id).read_text(encoding="utf-8"))
-
-    def _write_json_atomic(self, path, payload):
-        # 原子写：先写临时文件，再 replace。
-        # 这样即使中途异常，也不容易留下半截 JSON。
-        with tempfile.NamedTemporaryFile(
-            "w",
-            encoding="utf-8",
-            delete=False,
-            dir=str(path.parent),
-            prefix=path.name + ".",
-            suffix=".tmp",
-        ) as handle:
-            json.dump(payload, handle, indent=2, sort_keys=True)
-            handle.write("\n")
-            temp_name = handle.name
-        Path(temp_name).replace(path)
+# Share the module object so old import paths and patches reach the live implementation.
+sys.modules[__name__] = _implementation
````

## `page/runtime.py` · 修改

[查看文件](../../page/runtime.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/runtime.py
+++ b/page/runtime.py
@@ -1,919 +1,8 @@
-"""Agent 运行时核心逻辑。
+"""Compatibility import for the former module path."""
 
-Page 就是包在模型外面的控制循环：负责组 prompt、解析模型输出、
-校验并执行工具、写 trace、更新工作记忆，以及在合适的时候停下来。
-"""
+import sys
 
-import json
-import hashlib
-import os
-import re
-import uuid
-from datetime import datetime
-from pathlib import Path
+import page.core.runtime as _implementation
 
-from . import checkpoint as checkpointlib
-from .action_journal import ActionJournal, InjectedCrash
-from .features import memory as memorylib
-from . import security as securitylib
-from .context_manager import ContextManager
-from .checkpoint import CHECKPOINT_NONE_STATUS
-from .prompt_prefix import build_prompt_prefix, tool_signature
-from .providers.tool_calling import ModelResponse, ToolObservation, neutral_tool_definitions
-from .run_store import RunStore
-from .security import REDACTED_VALUE
-from .session_store import SessionStore
-from .tool_context import ToolContext
-from .tool_executor import ToolExecutor
-from . import tools as toolkit
-from .workspace import IGNORED_PATH_NAMES, MAX_HISTORY, WorkspaceContext, clip, now
-
-DEFAULT_SHELL_ENV_ALLOWLIST = ("HOME", "LANG", "LC_ALL", "LC_CTYPE", "LOGNAME", "PATH", "PWD", "SHELL", "TERM", "TMPDIR", "TMP", "TEMP", "USER")
-DEFAULT_FEATURE_FLAGS = {
-    "memory": True,
-    "relevant_memory": True,
-    "context_reduction": True,
-    "prompt_cache": True,
-}
-DURABLE_MEMORY_INTENT_PATTERN = re.compile(r"(?i)\b(capture|remember|save|store|persist|note)\b")
-DURABLE_MEMORY_INTENT_ZH_PATTERN = re.compile(r"(记住|保存|记录|沉淀|长期记忆|持久记忆)")
-DURABLE_MEMORY_LINE_PATTERNS = (
-    ("project-conventions", re.compile(r"(?i)^Project convention:\s*(.+)$")),
-    ("key-decisions", re.compile(r"(?i)^Decision:\s*(.+)$")),
-    ("dependency-facts", re.compile(r"(?i)^Dependency:\s*(.+)$")),
-    ("user-preferences", re.compile(r"(?i)^Preference:\s*(.+)$")),
-    ("project-conventions", re.compile(r"^项目约定：\s*(.+)$")),
-    ("key-decisions", re.compile(r"^决策：\s*(.+)$")),
-    ("dependency-facts", re.compile(r"^依赖：\s*(.+)$")),
-    ("user-preferences", re.compile(r"^偏好：\s*(.+)$")),
-)
-SECRET_SHAPED_TEXT_PATTERN = re.compile(r"(?i)(\b(api[_ -]?key|token|secret|password)\b|sk-[A-Za-z0-9_-]{6,})")
-
-__all__ = ["Page", "SessionStore"]
-
-
-class Page:
-    def __init__(
-        self,
-        model_client,
-        workspace,
-        session_store,
-        session=None,
-        run_store=None,
-        approval_policy="ask",
-        max_steps=6,
-        max_new_tokens=512,
-        depth=0,
-        max_depth=1,
-        read_only=False,
-        shell_env_allowlist=None,
-        secret_env_names=None,
-        feature_flags=None,
-        allowed_tools=None,
-        tool_protocol="text",
-        resume_mode="guarded",
-        fault_injection=None,
-        trace_detail=False,
-    ):
-        self.model_client = model_client
-        self.workspace = workspace
-        self.root = Path(workspace.repo_root)
-        self.session_store = session_store
-        self.approval_policy = approval_policy
-        self.max_steps = max_steps
-        self.max_new_tokens = max_new_tokens
-        self.depth = depth
-        self.max_depth = max_depth
-        self.read_only = read_only
-        self.shell_env_allowlist = tuple(shell_env_allowlist or DEFAULT_SHELL_ENV_ALLOWLIST)
-        self.secret_env_names = {str(name).upper() for name in (secret_env_names or ())}
-        self.feature_flags = dict(DEFAULT_FEATURE_FLAGS)
-        if feature_flags:
-            self.feature_flags.update({str(key): bool(value) for key, value in feature_flags.items()})
-        self.allowed_tools = self._normalize_allowed_tools(allowed_tools)
-        self.tool_protocol = str(tool_protocol or "text").strip().lower()
-        if self.tool_protocol not in {"text", "native"}:
-            raise ValueError("tool_protocol must be 'text' or 'native'")
-        self.resume_mode = str(resume_mode or "guarded").strip().lower()
-        if self.resume_mode not in {"guarded", "blind"}:
-            raise ValueError("resume_mode must be 'guarded' or 'blind'")
-        self.fault_injection = str(fault_injection or "").strip()
-        self.trace_detail = trace_detail
-        self._fault_injection_consumed = False
-        self.run_store = run_store or RunStore(Path(workspace.repo_root) / ".page" / "runs")
-        self.session = session or {
-            "id": datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6],
-            "created_at": now(),
-            "workspace_root": workspace.repo_root,
-            "history": [],
-            "memory": memorylib.default_memory_state(),
-        }
-        self._ensure_session_shape()
-        self.memory = memorylib.LayeredMemory(
-            self.session.setdefault("memory", memorylib.default_memory_state()),
-            workspace_root=self.root,
-        )
-        self.session["memory"] = self.memory.to_dict()
-        self.tools = self._apply_tool_allowlist(self.build_tools())
-        self.tool_executor = ToolExecutor(self)
-        self.action_journal = ActionJournal(self)
-        self.prefix_state = self.build_prefix()
-        self.prefix = self.prefix_state.text
-        self.context_manager = ContextManager(self)
-        self.resume_state = self.evaluate_resume_state()
-        self.recovery_decision = self.action_journal.reconcile_all(self.resume_state.get("status", ""))
-        self.session_path = self.session_store.save(self.session)
-        self.current_task_state = None
-        self.current_run_dir = None
-        self.last_prompt_metadata = {}
-        self.last_completion_metadata = {}
-        self.last_durable_promotions = []
-        self.last_durable_rejections = []
-        self.last_durable_superseded = []
-        self._last_tool_result_metadata = {}
-        self._last_prefix_refresh = {
-            "workspace_changed": False,
-            "prefix_changed": False,
-        }
-
-    @classmethod
-    def from_session(cls, model_client, workspace, session_store, session_id, **kwargs):
-        return cls(
-            model_client=model_client,
-            workspace=workspace,
-            session_store=session_store,
-            session=session_store.load(session_id),
-            **kwargs,
-        )
-
-    def _ensure_session_shape(self):
-        self.session.setdefault("history", [])
-        self.session.setdefault("memory", memorylib.default_memory_state())
-        checkpoints = self.session.setdefault("checkpoints", {})
-        if not isinstance(checkpoints, dict):
-            checkpoints = {}
-            self.session["checkpoints"] = checkpoints
-        checkpoints.setdefault("current_id", "")
-        checkpoints.setdefault("items", {})
-        runtime_identity = self.session.setdefault("runtime_identity", {})
-        if not isinstance(runtime_identity, dict):
-            self.session["runtime_identity"] = {}
-        resume_state = self.session.setdefault("resume_state", {})
-        if not isinstance(resume_state, dict):
-            self.session["resume_state"] = {}
-        journal = self.session.setdefault("action_journal", {})
-        if not isinstance(journal, dict):
-            self.session["action_journal"] = {}
-        native_state = self.session.setdefault("native_tool_state", {})
-        if not isinstance(native_state, dict):
-            self.session["native_tool_state"] = {}
-
-    def current_runtime_identity(self):
-        return checkpointlib.current_runtime_identity(self)
-
-    def checkpoint_state(self):
-        return checkpointlib.checkpoint_state(self)
-
-    def current_checkpoint(self):
-        return checkpointlib.current_checkpoint(self)
-
-    def invalidate_stale_memory(self):
-        invalidated = self.memory.invalidate_stale_file_summaries()
-        self.session["memory"] = self.memory.to_dict()
-        return invalidated
-
-    def evaluate_resume_state(self):
-        if getattr(self, "resume_mode", "guarded") == "blind":
-            state = {
-                "status": "blind-unchecked",
-                "stale_paths": [],
-                "runtime_identity_mismatch_fields": [],
-                "stale_summary_invalidations": 0,
-            }
-            self.session["resume_state"] = state
-            return state
-        return checkpointlib.evaluate_resume_state(self)
-
-    def render_checkpoint_text(self):
-        return checkpointlib.render_checkpoint_text(self)
-
-    def render_recovery_text(self):
-        decision = dict(getattr(self, "recovery_decision", {}) or self.session.get("recovery_decision", {}) or {})
-        if not decision:
-            return ""
-        action_fields = (
-            "skipped_actions",
-            "reconciled_actions",
-            "retryable_actions",
-            "manual_review_actions",
-        )
-        if decision.get("resume_status") in {"", "no-checkpoint"} and not any(decision.get(key) for key in action_fields):
-            return ""
-        lines = [
-            "Recovery decision:",
-            f"- Mode: {decision.get('mode', 'guarded_resume')}",
-            f"- Decision: {decision.get('decision', 'continue')}",
-            f"- Reason: {decision.get('reason', '-')}",
-        ]
-        for key, label in (
-            ("reconciled_actions", "Reconciled actions"),
-            ("retryable_actions", "Retryable actions"),
-            ("manual_review_actions", "Manual review actions"),
-        ):
-            values = list(decision.get(key, []) or [])
-            if values:
-                lines.append(f"- {label}: {', '.join(values)}")
-        return "\n".join(lines)
-
-    def maybe_inject_fault(self, stage):
-        if self._fault_injection_consumed or self.fault_injection != str(stage):
-            return
-        self._fault_injection_consumed = True
-        raise InjectedCrash(f"injected crash at {stage}")
-
-    @staticmethod
-    def remember(bucket, item, limit):
-        if not item:
-            return
-        if item in bucket:
-            bucket.remove(item)
-        bucket.append(item)
-        del bucket[:-limit]
-
-    def build_tools(self):
-        return toolkit.build_tool_registry(self.tool_context())
-
-    @staticmethod
-    def _normalize_allowed_tools(allowed_tools):
-        if allowed_tools is None:
-            return None
-        normalized = tuple(str(name).strip() for name in allowed_tools)
-        if not normalized or any(not name for name in normalized):
-            raise ValueError("allowed_tools must be a non-empty sequence of tool names")
-        return normalized
-
-    def _apply_tool_allowlist(self, tools):
-        if self.allowed_tools is None:
-            return tools
-        legal_names = toolkit.legal_tool_names()
-        unknown = [name for name in self.allowed_tools if name not in legal_names]
-        if unknown:
-            raise ValueError(f"unknown allowed tool: {', '.join(unknown)}")
-        allowed = set(self.allowed_tools)
-        return {
-            name: tool
-            for name, tool in tools.items()
-            if name in allowed
-        }
-
-    def tool_signature(self):
-        return tool_signature(self.tools)
-
-    def build_prefix(self):
-        return build_prompt_prefix(
-            workspace=self.workspace,
-            tools=self.tools,
-            tool_protocol=self.tool_protocol,
-        )
-
-    def model_request_kwargs(self):
-        if self.tool_protocol != "native":
-            return {}
-        state = dict(self.session.get("native_tool_state", {}) or {})
-        return {
-            "tools": neutral_tool_definitions(self.tools),
-            "observations": list(state.get("observations", []) or []),
-            "continuation": dict(state.get("continuation", {}) or {}),
-        }
-
-    def accept_model_response(self, response):
-        if self.tool_protocol != "native" or not isinstance(response, ModelResponse):
-            return
-        self.session["native_tool_state"] = {
-            "continuation": dict(response.continuation or {}),
-            "observations": [],
-        }
-        self.session_path = self.session_store.save(self.session)
-
-    def record_native_tool_observation(self, call_id, name, content, is_error=False):
-        if self.tool_protocol != "native":
-            return
-        state = self.session.setdefault("native_tool_state", {})
-        state["observations"] = [
-            ToolObservation(
-                call_id=str(call_id or ""),
-                name=str(name or ""),
-                content=str(content),
-                is_error=bool(is_error),
-            ).to_dict()
-        ]
-        self.session_path = self.session_store.save(self.session)
-
-    def clear_native_tool_state(self):
-        if self.session.get("native_tool_state"):
-            self.session["native_tool_state"] = {}
-            self.session_path = self.session_store.save(self.session)
-
-    def _apply_prefix_state(self, prefix_state):
-        self.prefix_state = prefix_state
-        self.prefix = prefix_state.text
-
-    def refresh_prefix(self, force=False):
-        previous_hash = getattr(getattr(self, "prefix_state", None), "hash", None)
-        previous_workspace_fingerprint = getattr(getattr(self, "prefix_state", None), "workspace_fingerprint", None)
-
-        # 工作区事实相对稳定，所以这里按整体刷新；
-        # 只有这些事实真的变化了，才重建完整 prefix。
-        refreshed_workspace = WorkspaceContext.build(self.root)
-        refreshed_workspace_fingerprint = refreshed_workspace.fingerprint()
-        workspace_changed = force or refreshed_workspace_fingerprint != previous_workspace_fingerprint
-        if workspace_changed:
-            self.workspace = refreshed_workspace
-
-        prefix_state = self.build_prefix() if workspace_changed or force or previous_hash is None else self.prefix_state
-        prefix_changed = force or previous_hash != prefix_state.hash
-        if prefix_changed:
-            self._apply_prefix_state(prefix_state)
-
-        self._last_prefix_refresh = {
-            "workspace_changed": workspace_changed,
-            "prefix_changed": prefix_changed,
-        }
-        return dict(self._last_prefix_refresh)
-
-    def memory_text(self):
-        return self.memory.render_memory_text()
-
-    def history_text(self):
-        history = self.session["history"]
-        if not history:
-            return "- empty"
-
-        lines = []
-        seen_reads = set()
-        recent_start = max(0, len(history) - 6)
-        for index, item in enumerate(history):
-            recent = index >= recent_start
-            if item["role"] == "tool" and item["name"] == "read_file" and not recent:
-                path = str(item["args"].get("path", ""))
-                if path in seen_reads:
-                    continue
-                seen_reads.add(path)
-
-            if item["role"] == "tool":
-                limit = 900 if recent else 180
-                lines.append(f"[tool:{item['name']}] {json.dumps(item['args'], sort_keys=True)}")
-                lines.append(clip(item["content"], limit))
-            else:
-                limit = 900 if recent else 220
-                lines.append(f"[{item['role']}] {clip(item['content'], limit)}")
-
-        return clip("\n".join(lines), MAX_HISTORY)
-
-    def feature_enabled(self, name):
-        return bool(self.feature_flags.get(str(name), False))
-
-    def prompt(self, user_message):
-        prompt, _ = self._build_prompt_and_metadata(user_message)
-        return prompt
-
-    def record(self, item):
-        self.session["history"].append(item)
-        self.session_path = self.session_store.save(self.session)
-
-    @staticmethod
-    def looks_sensitive_env_name(name):
-        return securitylib.looks_sensitive_env_name(name)
-
-    def is_secret_env_name(self, name):
-        return securitylib.is_secret_env_name(name, secret_env_names=self.secret_env_names)
-
-    def configured_secret_env_items(self):
-        return securitylib.configured_secret_env_items(secret_env_names=self.secret_env_names)
-
-    def detected_secret_env_items(self):
-        return securitylib.detected_secret_env_items(secret_env_names=self.secret_env_names)
-
-    def secret_env_summary(self):
-        return securitylib.secret_env_summary(secret_env_names=self.secret_env_names)
-
-    def detected_secret_env_summary(self):
-        return securitylib.detected_secret_env_summary(secret_env_names=self.secret_env_names)
-
-    def redact_text(self, text):
-        return securitylib.redact_text(text, secret_env_names=self.secret_env_names)
-
-    def redact_artifact(self, value, key=None):
-        return securitylib.redact_artifact(value, key=key, secret_env_names=self.secret_env_names)
-
-    def shell_env(self):
-        return securitylib.shell_env(allowlist=self.shell_env_allowlist, root=self.root)
-
-    def prompt_metadata(self, user_message, prompt):
-        _, metadata = self._build_prompt_and_metadata(user_message)
-        return metadata
-
-    def _build_prompt_and_metadata(self, user_message):
-        refresh = self.refresh_prefix()
-        self.resume_state = self.evaluate_resume_state()
-        self.recovery_decision = self.action_journal.reconcile_all(self.resume_state.get("status", ""))
-        prompt, metadata = self.context_manager.build(user_message)
-        # 这里把“这轮 prompt 是怎么拼出来的”连同缓存相关状态一起记下来，
-        # 后面 trace/report 才能解释清楚：为什么这一轮 prefix 变了、缓存有没有命中。
-        metadata.update(
-            {
-                "prefix_chars": len(self.prefix),
-                "workspace_chars": len(self.workspace.text()),
-                "memory_chars": len(self.memory_text()),
-                "history_chars": len(self.history_text()),
-                "request_chars": len(user_message),
-                "tool_count": len(self.tools),
-                "workspace_docs": len(self.workspace.project_docs),
-                "recent_commits": len(self.workspace.recent_commits),
-                "prefix_hash": self.prefix_state.hash,
-                "prompt_cache_key": self.prefix_state.hash,
-                "workspace_fingerprint": self.prefix_state.workspace_fingerprint,
-                "tool_signature": self.prefix_state.tool_signature,
-                "workspace_changed": refresh["workspace_changed"],
-                "prefix_changed": refresh["prefix_changed"],
-                "prompt_cache_supported": bool(getattr(self.model_client, "supports_prompt_cache", False)),
-                "resume_status": self.resume_state.get("status", CHECKPOINT_NONE_STATUS),
-                "stale_summary_invalidations": int(self.resume_state.get("stale_summary_invalidations", 0)),
-                "stale_paths": list(self.resume_state.get("stale_paths", [])),
-                "runtime_identity_mismatch_fields": list(self.resume_state.get("runtime_identity_mismatch_fields", [])),
-                "recovery_decision": dict(self.recovery_decision),
-            }
-        )
-        metadata.update(self.detected_secret_env_summary())
-        return prompt, metadata
-
-    def emit_trace(self, task_state, event, payload=None):
-        payload = self.redact_artifact(payload or {})
-        payload["event"] = event
-        payload["created_at"] = now()
-        # trace 是运行中的逐事件时间线，适合回答“这一轮 agent 到底做了什么”。
-        self.run_store.append_trace(task_state, payload)
-        return payload
-
-    def capture_workspace_snapshot(self):
-        snapshot = {}
-        for path in self.root.rglob("*"):
-            try:
-                relative_parts = path.relative_to(self.root).parts
-            except ValueError:
-                continue
-            if any(part in IGNORED_PATH_NAMES for part in relative_parts):
-                continue
-            if not path.is_file():
-                continue
-            try:
-                snapshot[path.relative_to(self.root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
-            except Exception:
-                continue
-        return snapshot
-
-    @staticmethod
-    def diff_workspace_snapshots(before, after):
-        changed_paths = []
-        summaries = []
-        all_paths = sorted(set(before) | set(after))
-        for path in all_paths:
-            if before.get(path) == after.get(path):
-                continue
-            changed_paths.append(path)
-            if path not in before:
-                summaries.append(f"created:{path}")
-            elif path not in after:
-                summaries.append(f"deleted:{path}")
-            else:
-                summaries.append(f"modified:{path}")
-        return changed_paths, summaries
-
-    def create_checkpoint(self, task_state, user_message, trigger):
-        return checkpointlib.create_checkpoint(self, task_state, user_message, trigger)
-
-    def infer_next_step(self, task_state):
-        return checkpointlib.infer_next_step(task_state)
-
-    def update_memory_after_tool(self, name, args, result):
-        """把少量高价值工具结果沉淀到 working memory。
-
-        为什么存在：
-        并不是每个工具结果都值得长期带进下一轮 prompt。完整结果已经进了
-        `history`，这里只挑少量“下一轮大概率还会用到”的事实做提纯，
-        例如最近读写过哪些文件、某个文件读出来的短摘要。
-
-        输入 / 输出：
-        - 输入：工具名 `name`、参数 `args`、执行结果 `result`
-        - 输出：无显式返回值，副作用是更新 `self.memory`
-
-        在 agent 链路里的位置：
-        它发生在 `run_tool()` 真正执行完工具之后、下一轮 prompt 组装之前。
-        也就是说：工具结果先进入完整历史，再由这个函数择优沉淀成轻量记忆。
-        """
-        if not self.feature_enabled("memory"):
-            return
-        path = args.get("path")
-        if not path:
-            return
-
-        canonical_path = self.memory.canonical_path(path)
-        # 不是所有工具结果都进入工作记忆。
-        # 读文件会生成摘要；写文件/patch 会让旧摘要失效，因为它们可能过期了。
-        if name in {"read_file", "write_file", "patch_file"}:
-            self.memory.remember_file(canonical_path)
-        if name == "read_file":
-            summary = memorylib.summarize_read_result(result)
-            self.memory.set_file_summary(canonical_path, summary)
-            self.memory.append_note(summary, tags=(canonical_path,), source=canonical_path)
-        elif name in {"write_file", "patch_file"}:
-            self.memory.invalidate_file_summary(canonical_path)
-
-    def note_tool(self, name, args, result):
-        self.update_memory_after_tool(name, args, result)
-
-    def record_process_note_for_tool(self, name, metadata):
-        status = str(metadata.get("tool_status", "")).strip()
-        if status not in {"partial_success", "error", "rejected"}:
-            return
-        affected_paths = [str(path).strip() for path in metadata.get("affected_paths", []) if str(path).strip()]
-        path_text = ", ".join(affected_paths) or "workspace"
-        if status == "partial_success":
-            text = f"{name} partial_success on {path_text}; inspect diff before retry"
-        elif status == "error":
-            text = f"{name} error on {path_text}; check the failure before retry"
-        else:
-            text = f"{name} rejected; choose a different action before retry"
-        tags = ["process", status, *affected_paths]
-        self.memory.append_note(text, tags=tuple(tags), source=name, kind="process")
-        self.session["memory"] = self.memory.to_dict()
-
-    def reject_durable_reason(self, note_text):
-        text = str(note_text or "").strip()
-        lowered = text.lower()
-        if not text:
-            return "empty"
-        if REDACTED_VALUE in text or SECRET_SHAPED_TEXT_PATTERN.search(text):
-            return "secret_shaped"
-        checkpoint_like_prefixes = (
-            "current goal",
-            "current blocker",
-            "next step",
-            "current phase",
-            "key files",
-            "freshness",
-            "当前目标",
-            "当前卡点",
-            "下一步",
-            "当前阶段",
-            "关键文件",
-            "已完成",
-            "已排除",
-        )
-        if any(lowered.startswith(prefix) for prefix in checkpoint_like_prefixes):
-            return "transient_task_state"
-        if re.search(r"(?i)\b(stdout|stderr|traceback|exit_code)\b", text) or len(text) > 220:
-            return "noisy_output"
-        return ""
-
-    def extract_durable_promotions(self, user_message, final_answer):
-        user_text = str(user_message or "")
-        if not (DURABLE_MEMORY_INTENT_PATTERN.search(user_text) or DURABLE_MEMORY_INTENT_ZH_PATTERN.search(user_text)):
-            return [], []
-        promotions = []
-        rejections = []
-        for line in str(final_answer or "").splitlines():
-            text = line.strip()
-            if not text or REDACTED_VALUE in text:
-                continue
-            for topic, pattern in DURABLE_MEMORY_LINE_PATTERNS:
-                match = pattern.match(text)
-                if not match:
-                    continue
-                note_text = match.group(1).strip()
-                if note_text:
-                    reason = self.reject_durable_reason(note_text)
-                    if reason:
-                        rejections.append(f"{topic}:{reason}")
-                        break
-                    promotions.append((topic, note_text))
-                break
-        return promotions, rejections
-
-    def promote_durable_memory(self, user_message, final_answer):
-        promotions, rejections = self.extract_durable_promotions(user_message, final_answer)
-        promoted, superseded = self.memory.promote_durable(promotions)
-        self.session["memory"] = self.memory.to_dict()
-        self.last_durable_promotions = promoted
-        self.last_durable_rejections = rejections
-        self.last_durable_superseded = superseded
-        return promoted, rejections, superseded
-
-    def ask(self, user_message):
-        from .agent_loop import AgentLoop
-
-        return AgentLoop(self).run(user_message)
-
-    def execute_tool(self, name, args):
-        result = self.tool_executor.execute(name, args)
-        self._last_tool_result_metadata = dict(result.metadata)
-        return result
-
-    def run_tool(self, name, args):
-        """执行一次工具调用，并在执行前后套上完整护栏。
-
-        为什么存在：
-        在 agent 系统里，真正危险的不是“模型会不会想调用工具”，而是
-        “平台有没有在执行前把边界守住”。这个函数就是工具层的总闸口：
-        所有工具调用都必须先经过它，不能让模型直接碰到底层函数。
-
-        输入 / 输出：
-        - 输入：工具名 `name`，参数字典 `args`
-        - 输出：字符串结果。无论是成功结果还是错误信息，都会统一返回文本，
-          这样模型下一轮都能继续消费这份反馈。
-
-        在 agent 链路里的位置：
-        它位于 `ask()` 的“模型决定要调用工具”之后，是控制循环里真正把模型
-        意图落到外部世界的一步。因此这里串起了几乎所有安全与可控设计：
-        工具是否存在、参数是否合法、是否重复、是否需要审批、执行结果是否裁剪、
-        是否需要回写记忆。
-        """
-        return self.execute_tool(name, args).content
-
-    def repeated_tool_call(self, name, args):
-        # agent 很常见的一种坏循环，是在没有新信息的情况下反复发起同一调用。
-        # 这里提前挡掉最简单的这种循环。
-        tool_events = [item for item in self.session["history"] if item["role"] == "tool"]
-        if len(tool_events) < 2:
-            return False
-        recent = tool_events[-2:]
-        return all(item["name"] == name and item["args"] == args for item in recent)
-
-    @staticmethod
-    def new_task_id():
-        return "task_" + datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]
-
-    @staticmethod
-    def new_run_id():
-        return "run_" + datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]
-
-    def build_report(self, task_state):
-        # report 是一次运行的最终摘要；
-        # 和 trace 的区别在于，trace 关注过程，report 关注结果与关键指标。
-        return {
-            "run_id": task_state.run_id,
-            "task_id": task_state.task_id,
-            "status": task_state.status,
-            "stop_reason": task_state.stop_reason,
-            "final_answer": task_state.final_answer,
-            "tool_steps": task_state.tool_steps,
-            "attempts": task_state.attempts,
-            "checkpoint_id": task_state.checkpoint_id,
-            "resume_status": task_state.resume_status,
-            "task_state": task_state.to_dict(),
-            "prompt_metadata": self.last_prompt_metadata,
-            "durable_promotions": list(self.last_durable_promotions),
-            "durable_rejections": list(self.last_durable_rejections),
-            "durable_superseded": list(self.last_durable_superseded),
-            "redacted_env": self.detected_secret_env_summary(),
-            "action_journal": self.redact_artifact(self.action_journal.summary()),
-            "recovery_decision": self.redact_artifact(dict(self.recovery_decision)),
-            "tool_protocol": self.tool_protocol,
-            "tool_signature": self.tool_signature(),
-            "provider": getattr(self.model_client, "provider_name", type(self.model_client).__name__),
-            "model": getattr(self.model_client, "model", ""),
-        }
-
-    def tool_example(self, name):
-        return toolkit.tool_example(name)
-
-    def validate_tool(self, name, args):
-        """把通用工具校验和 runtime 级额外约束串起来。"""
-        toolkit.validate_tool(self.tool_context(), name, args)
-
-    def tool_context(self):
-        return ToolContext(
-            root=self.root,
-            path_resolver=self.path,
-            shell_env_provider=self.shell_env,
-            depth=self.depth,
-            max_depth=self.max_depth,
-            spawn_delegate=self.spawn_delegate,
-        )
-
-    def spawn_delegate(self, args):
-        task = str(args.get("task", "")).strip()
-        child = Page(
-            model_client=self.model_client,
-            workspace=self.workspace,
-            session_store=self.session_store,
-            run_store=self.run_store,
-            approval_policy="never",
-            max_steps=int(args.get("max_steps", 3)),
-            max_new_tokens=self.max_new_tokens,
-            depth=self.depth + 1,
-            max_depth=self.max_depth,
-            read_only=True,
-            secret_env_names=self.secret_env_names,
-            shell_env_allowlist=self.shell_env_allowlist,
-            tool_protocol=self.tool_protocol,
-            trace_detail=self.trace_detail,
-        )
-        # 委派的目标是“调查”，不是“放权执行”。
-        # 子 agent 以只读方式运行、步数更少，最后只把结论文本返回给父 agent。
-        child.session["memory"]["task"] = task
-        child.session["memory"]["notes"] = [clip(self.history_text(), 300)]
-        return "delegate_result:\n" + child.ask(task)
-
-    def tool_list_files(self, args):
-        return toolkit.tool_list_files(self.tool_context(), args)
-
-    def tool_read_file(self, args):
-        return toolkit.tool_read_file(self.tool_context(), args)
-
-    def tool_search(self, args):
-        return toolkit.tool_search(self.tool_context(), args)
-
-    def tool_run_shell(self, args):
-        return toolkit.tool_run_shell(self.tool_context(), args)
-
-    def tool_write_file(self, args):
-        return toolkit.tool_write_file(self.tool_context(), args)
-
-    def tool_patch_file(self, args):
-        return toolkit.tool_patch_file(self.tool_context(), args)
-
-    def tool_delegate(self, args):
-        return toolkit.tool_delegate(self.tool_context(), args)
-
-    def approve(self, name, args):
-        if self.read_only:
-            return False
-        if self.approval_policy == "auto":
-            return True
-        if self.approval_policy == "never":
-            return False
-        try:
-            answer = input(f"approve {name} {json.dumps(args, ensure_ascii=True)}? [y/N] ")
-        except EOFError:
-            return False
-        return answer.strip().lower() in {"y", "yes"}
-
-    @staticmethod
-    def parse(raw):
-        """把模型原始输出解析成 runtime 可执行的动作或最终答案。
-
-        为什么存在：
-        模型输出首先是自然语言文本，而 runtime 需要的是结构化决策：
-        “这是工具调用”还是“这是最终答案”。如果没有这层解析，后面的工具校验、
-        审批和执行链路就没法可靠工作。
-
-        输入 / 输出：
-        - 输入：模型返回的原始文本 `raw`
-        - 输出：`(kind, payload)`，其中 `kind` 可能是 `tool`、`final`、`retry`
-
-        在 agent 链路里的位置：
-        它位于 `model_client.complete()` 之后、`run_tool()` 之前，是模型输出
-        进入平台控制流的第一道结构化关口。
-        """
-        raw = str(raw)
-        # 这里支持两种工具格式：
-        # 1. <tool>...</tool> 里包 JSON，适合简短调用
-        # 2. XML 风格属性/子标签，适合写文件这类多行内容
-        if "<tool>" in raw and ("<final>" not in raw or raw.find("<tool>") < raw.find("<final>")):
-            body = Page.extract(raw, "tool")
-            try:
-                payload = json.loads(body)
-            except Exception:
-                return "retry", Page.retry_notice("model returned malformed tool JSON")
-            if not isinstance(payload, dict):
-                return "retry", Page.retry_notice("tool payload must be a JSON object")
-            if not str(payload.get("name", "")).strip():
-                return "retry", Page.retry_notice("tool payload is missing a tool name")
-            args = payload.get("args", {})
-            if args is None:
-                payload["args"] = {}
-            elif not isinstance(args, dict):
-                return "retry", Page.retry_notice()
-            return "tool", payload
-        if "<tool" in raw and ("<final>" not in raw or raw.find("<tool") < raw.find("<final>")):
-            payload = Page.parse_xml_tool(raw)
-            if payload is not None:
-                return "tool", payload
-            return "retry", Page.retry_notice()
-        if "<final>" in raw:
-            final = Page.extract(raw, "final").strip()
-            if final:
-                return "final", final
-            return "retry", Page.retry_notice("model returned an empty <final> answer")
-        raw = raw.strip()
-        if raw:
-            return "final", raw
-        return "retry", Page.retry_notice("model returned an empty response")
-
-    def parse_model_response(self, raw):
-        if not isinstance(raw, ModelResponse):
-            return self.parse(raw)
-        if len(raw.tool_calls) > 1:
-            return "retry", self.retry_notice("parallel tool calls are not supported")
-        if raw.tool_calls:
-            call = raw.tool_calls[0]
-            if not call.name:
-                return "retry", self.retry_notice("native tool call is missing a tool name")
-            if not call.call_id:
-                return "retry", self.retry_notice("native tool call is missing a call id")
-            return "tool", {
-                "name": call.name,
-                "args": dict(call.arguments),
-                "call_id": call.call_id,
-            }
-        text = str(raw.text or "").strip()
-        if text:
-            return self.parse(text)
-        return "retry", self.retry_notice("native response contained neither a tool call nor text")
-
-    @staticmethod
-    def retry_notice(problem=None):
-        prefix = "Runtime notice"
-        if problem:
-            prefix += f": {problem}"
-        else:
-            prefix += ": model returned malformed tool output"
-        return (
-            f"{prefix}. Reply with a valid <tool> call or a non-empty <final> answer. "
-            'For multi-line files, prefer <tool name="write_file" path="file.py"><content>...</content></tool>.'
-        )
-
-    @staticmethod
-    def parse_xml_tool(raw):
-        match = re.search(r"<tool(?P<attrs>[^>]*)>(?P<body>.*?)</tool>", raw, re.S)
-        if not match:
-            return None
-        attrs = Page.parse_attrs(match.group("attrs"))
-        name = str(attrs.pop("name", "")).strip()
-        if not name:
-            return None
-
-        body = match.group("body")
-        args = dict(attrs)
-        for key in ("content", "old_text", "new_text", "command", "task", "pattern", "path"):
-            if f"<{key}>" in body:
-                args[key] = Page.extract_raw(body, key)
-
-        body_text = body.strip("\n")
-        if name == "write_file" and "content" not in args and body_text:
-            args["content"] = body_text
-        if name == "delegate" and "task" not in args and body_text:
-            args["task"] = body_text.strip()
-        return {"name": name, "args": args}
-
-    @staticmethod
-    def parse_attrs(text):
-        attrs = {}
-        for match in re.finditer(r"""([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?:"([^"]*)"|'([^']*)')""", text):
-            attrs[match.group(1)] = match.group(2) if match.group(2) is not None else match.group(3)
-        return attrs
-
-    @staticmethod
-    def extract(text, tag):
-        start_tag = f"<{tag}>"
-        end_tag = f"</{tag}>"
-        start = text.find(start_tag)
-        if start == -1:
-            return text
-        start += len(start_tag)
-        end = text.find(end_tag, start)
-        if end == -1:
-            return text[start:].strip()
-        return text[start:end].strip()
-
-    @staticmethod
-    def extract_raw(text, tag):
-        start_tag = f"<{tag}>"
-        end_tag = f"</{tag}>"
-        start = text.find(start_tag)
-        if start == -1:
-            return text
-        start += len(start_tag)
-        end = text.find(end_tag, start)
-        if end == -1:
-            return text[start:]
-        return text[start:end]
-
-    def reset(self):
-        self.session["history"] = []
-        self.session["native_tool_state"] = {}
-        self.session["memory"].clear()
-        self.session["memory"].update(memorylib.default_memory_state())
-        self.memory = memorylib.LayeredMemory(self.session["memory"], workspace_root=self.root)
-        self.session_store.save(self.session)
-
-    def path(self, raw_path):
-        path = Path(raw_path)
-        path = path if path.is_absolute() else self.root / path
-        resolved = path.resolve()
-        # 所有文件类工具都被锚定在 workspace root 之下。
-        # 这样既能防住 "../" 逃逸，也能防住符号链接解析后跳出仓库。
-        if os.path.commonpath([str(self.root), str(resolved)]) != str(self.root):
-            raise ValueError(f"path escapes workspace: {raw_path}")
-        return resolved
+# Share the module object so old import paths and patches reach the live implementation.
+sys.modules[__name__] = _implementation
````

## `page/security.py` · 修改

[查看文件](../../page/security.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/security.py
+++ b/page/security.py
@@ -1,106 +1,8 @@
-"""Security and redaction helpers for runtime artifacts."""
+"""Compatibility import for the former module path."""
 
-import os
-from pathlib import Path
+import sys
 
-SENSITIVE_ENV_NAME_MARKERS = ("API_KEY", "TOKEN", "SECRET", "PASSWORD")
-REDACTED_VALUE = "<redacted>"
+import page.core.tools.security as _implementation
 
-
-def _normalized_secret_names(secret_env_names):
-    return {str(name).upper() for name in (secret_env_names or ())}
-
-
-def looks_sensitive_env_name(name):
-    upper = str(name).upper()
-    return any(upper == marker or upper.endswith(marker) or upper.endswith(f"_{marker}") for marker in SENSITIVE_ENV_NAME_MARKERS)
-
-
-def is_secret_env_name(name, secret_env_names=None):
-    upper = str(name).upper()
-    return upper in _normalized_secret_names(secret_env_names) or looks_sensitive_env_name(upper)
-
-
-def configured_secret_env_items(env=None, secret_env_names=None):
-    env = os.environ if env is None else env
-    configured_names = _normalized_secret_names(secret_env_names)
-    items = [
-        (name, value)
-        for name, value in env.items()
-        if str(name).upper() in configured_names and value
-    ]
-    items.sort(key=lambda item: item[0])
-    return items
-
-
-def detected_secret_env_items(env=None, secret_env_names=None):
-    env = os.environ if env is None else env
-    items = [
-        (name, value)
-        for name, value in env.items()
-        if is_secret_env_name(name, secret_env_names=secret_env_names) and value
-    ]
-    items.sort(key=lambda item: item[0])
-    return items
-
-
-def secret_env_summary(env=None, secret_env_names=None):
-    names = [name for name, _ in configured_secret_env_items(env=env, secret_env_names=secret_env_names)]
-    return {
-        "secret_env_count": len(names),
-        "secret_env_names": names,
-    }
-
-
-def detected_secret_env_summary(env=None, secret_env_names=None):
-    names = [name for name, _ in detected_secret_env_items(env=env, secret_env_names=secret_env_names)]
-    return {
-        "secret_env_count": len(names),
-        "secret_env_names": names,
-    }
-
-
-def redact_text(text, env=None, secret_env_names=None):
-    text = str(text)
-    for _, value in sorted(
-        detected_secret_env_items(env=env, secret_env_names=secret_env_names),
-        key=lambda item: len(item[1]),
-        reverse=True,
-    ):
-        text = text.replace(value, REDACTED_VALUE)
-    return text
-
-
-def redact_artifact(value, key=None, env=None, secret_env_names=None):
-    if key and is_secret_env_name(key, secret_env_names=secret_env_names):
-        return REDACTED_VALUE
-    if isinstance(value, dict):
-        return {
-            str(item_key): redact_artifact(item_value, key=item_key, env=env, secret_env_names=secret_env_names)
-            for item_key, item_value in value.items()
-        }
-    if isinstance(value, list):
-        return [redact_artifact(item, key=key, env=env, secret_env_names=secret_env_names) for item in value]
-    if isinstance(value, tuple):
-        return [redact_artifact(item, key=key, env=env, secret_env_names=secret_env_names) for item in value]
-    if isinstance(value, str):
-        return redact_text(value, env=env, secret_env_names=secret_env_names)
-    return value
-
-
-def shell_env(env=None, allowlist=(), root="."):
-    env = os.environ if env is None else env
-    filtered = {
-        name: env[name]
-        for name in allowlist
-        if name in env
-    }
-    filtered["PWD"] = str(root)
-    if "PATH" not in filtered and env.get("PATH"):
-        filtered["PATH"] = env["PATH"]
-    if os.name == "nt":
-        system_root = env.get("SystemRoot") or env.get("SYSTEMROOT") or r"C:\Windows"
-        filtered.setdefault("SystemRoot", system_root)
-        filtered.setdefault("SYSTEMROOT", system_root)
-        filtered.setdefault("ComSpec", env.get("ComSpec") or env.get("COMSPEC") or str(Path(system_root) / "System32" / "cmd.exe"))
-    return filtered
+# Share the module object so old import paths and patches reach the live implementation.
+sys.modules[__name__] = _implementation
````

## `page/session_store.py` · 修改

[查看文件](../../page/session_store.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/session_store.py
+++ b/page/session_store.py
@@ -1,37 +1,8 @@
-"""Session JSON persistence."""
+"""Compatibility import for the former module path."""
 
-import json
-import tempfile
-from pathlib import Path
+import sys
 
+import page.core.durability.session_store as _implementation
 
-class SessionStore:
-    def __init__(self, root):
-        self.root = Path(root)
-        self.root.mkdir(parents=True, exist_ok=True)
-
-    def path(self, session_id):
-        return self.root / f"{session_id}.json"
-
-    def save(self, session):
-        path = self.path(session["id"])
-        with tempfile.NamedTemporaryFile(
-            "w",
-            encoding="utf-8",
-            delete=False,
-            dir=str(path.parent),
-            prefix=path.name + ".",
-            suffix=".tmp",
-        ) as handle:
-            json.dump(session, handle, indent=2, sort_keys=True)
-            handle.write("\n")
-            temp_name = handle.name
-        Path(temp_name).replace(path)
-        return path
-
-    def load(self, session_id):
-        return json.loads(self.path(session_id).read_text(encoding="utf-8"))
-
-    def latest(self):
-        files = sorted(self.root.glob("*.json"), key=lambda path: path.stat().st_mtime)
-        return files[-1].stem if files else None
+# Share the module object so old import paths and patches reach the live implementation.
+sys.modules[__name__] = _implementation
````

## `page/task_state.py` · 修改

[查看文件](../../page/task_state.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/task_state.py
+++ b/page/task_state.py
@@ -1,114 +1,8 @@
-"""一次 ask() 运行过程中的状态机快照。
+"""Compatibility import for the former module path."""
 
-它回答的是：这次用户请求当前进行到哪了、调了多少次工具、最后为什么停下。
-这个对象会被不断写入 task_state.json，供运行中观察和运行后复盘。
-"""
+import sys
 
-from dataclasses import dataclass
-from datetime import datetime
-from uuid import uuid4
+import page.core.task_state as _implementation
 
-STATUS_RUNNING = "running"
-STATUS_COMPLETED = "completed"
-STATUS_STOPPED = "stopped"
-STATUS_FAILED = "failed"
-
-STOP_REASON_FINAL_ANSWER_RETURNED = "final_answer_returned"
-STOP_REASON_STEP_LIMIT_REACHED = "step_limit_reached"
-STOP_REASON_RETRY_LIMIT_REACHED = "retry_limit_reached"
-STOP_REASON_MODEL_ERROR = "model_error"
-STOP_REASON_TOOL_TIMEOUT = "tool_timeout"
-STOP_REASON_APPROVAL_DENIED = "approval_denied"
-STOP_REASON_DELEGATE_FAILED = "delegate_failed"
-STOP_REASON_PERSISTENCE_ERROR = "persistence_error"
-STOP_REASON_RESUME_LOAD_ERROR = "resume_load_error"
-STOP_REASON_CONTEXT_OVERFLOW = "protected_context_overflow"
-
-
-@dataclass
-class TaskState:
-    run_id: str
-    task_id: str
-    user_request: str
-    status: str = STATUS_RUNNING
-    tool_steps: int = 0
-    attempts: int = 0
-    last_tool: str = ""
-    stop_reason: str = ""
-    final_answer: str = ""
-    checkpoint_id: str = ""
-    resume_status: str = ""
-
-    @classmethod
-    def create(cls, task_id, user_request, run_id=""):
-        if not run_id:
-            run_id = "run_" + datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid4().hex[:6]
-        return cls(run_id=run_id, task_id=task_id, user_request=user_request)
-
-    @classmethod
-    def from_dict(cls, data):
-        return cls(
-            run_id=str(data.get("run_id", "")),
-            task_id=str(data.get("task_id", "")),
-            user_request=str(data.get("user_request", "")),
-            status=str(data.get("status", STATUS_RUNNING)),
-            tool_steps=int(data.get("tool_steps", 0)),
-            attempts=int(data.get("attempts", 0)),
-            last_tool=str(data.get("last_tool", "")),
-            stop_reason=str(data.get("stop_reason", "")),
-            final_answer=str(data.get("final_answer", "")),
-            checkpoint_id=str(data.get("checkpoint_id", "")),
-            resume_status=str(data.get("resume_status", "")),
-        )
-
-    def record_attempt(self):
-        # attempt 统计的是“模型被调用了几轮”，不等于 tool_steps。
-        self.attempts += 1
-        return self
-
-    def record_tool(self, name):
-        # tool_steps 只统计真正进入执行阶段的工具调用次数。
-        self.tool_steps += 1
-        self.last_tool = str(name or "")
-        return self
-
-    def stop(self, stop_reason, status=STATUS_STOPPED, final_answer=""):
-        # stop_reason 和 status 分开存，是为了区分“怎么停的”和“停下时是什么状态”。
-        self.status = status
-        self.stop_reason = stop_reason
-        if final_answer != "":
-            self.final_answer = final_answer
-        return self
-
-    def stop_step_limit(self, final_answer=""):
-        return self.stop(STOP_REASON_STEP_LIMIT_REACHED, final_answer=final_answer)
-
-    def stop_retry_limit(self, final_answer=""):
-        return self.stop(STOP_REASON_RETRY_LIMIT_REACHED, final_answer=final_answer)
-
-    def stop_model_error(self, final_answer=""):
-        return self.stop(STOP_REASON_MODEL_ERROR, status=STATUS_FAILED, final_answer=final_answer)
-
-    def stop_context_overflow(self, final_answer=""):
-        return self.stop(STOP_REASON_CONTEXT_OVERFLOW, status=STATUS_FAILED, final_answer=final_answer)
-
-    def finish_success(self, final_answer):
-        self.status = STATUS_COMPLETED
-        self.stop_reason = STOP_REASON_FINAL_ANSWER_RETURNED
-        self.final_answer = str(final_answer)
-        return self
-
-    def to_dict(self):
-        return {
-            "run_id": self.run_id,
-            "task_id": self.task_id,
-            "user_request": self.user_request,
-            "status": self.status,
-            "tool_steps": self.tool_steps,
-            "attempts": self.attempts,
-            "last_tool": self.last_tool,
-            "stop_reason": self.stop_reason,
-            "final_answer": self.final_answer,
-            "checkpoint_id": self.checkpoint_id,
-            "resume_status": self.resume_status,
-        }
+# Share the module object so old import paths and patches reach the live implementation.
+sys.modules[__name__] = _implementation
````

## `page/tool_context.py` · 修改

[查看文件](../../page/tool_context.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/tool_context.py
+++ b/page/tool_context.py
@@ -1,21 +1,8 @@
-"""Narrow context passed from runtime into tool functions."""
+"""Compatibility import for the former module path."""
 
-from dataclasses import dataclass
-from pathlib import Path
-from typing import Callable
+import sys
 
+import page.core.tools.tool_context as _implementation
 
-@dataclass
-class ToolContext:
-    root: Path
-    path_resolver: Callable[[str], Path]
-    shell_env_provider: Callable[[], dict]
-    depth: int
-    max_depth: int
-    spawn_delegate: Callable[[dict], str]
-
-    def path(self, raw_path):
-        return self.path_resolver(str(raw_path))
-
-    def shell_env(self):
-        return self.shell_env_provider()
+# Share the module object so old import paths and patches reach the live implementation.
+sys.modules[__name__] = _implementation
````

## `page/tool_executor.py` · 修改

[查看文件](../../page/tool_executor.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/tool_executor.py
+++ b/page/tool_executor.py
@@ -1,274 +1,8 @@
-"""Structured tool execution for the agent runtime."""
+"""Compatibility import for the former module path."""
 
-from dataclasses import dataclass
-import re
+import sys
 
-from .action_journal import InjectedCrash
-from .features import memory as memorylib
-from .workspace import clip
+import page.core.tools.tool_executor as _implementation
 
-
-@dataclass(frozen=True)
-class ToolExecutionResult:
-    content: str
-    metadata: dict
-
-
-def _metadata(
-    tool_status,
-    tool_error_code="",
-    security_event_type="",
-    risk_level="low",
-    read_only=True,
-    affected_paths=None,
-    workspace_changed=False,
-    workspace_fingerprint="",
-    diff_summary=None,
-):
-    result = {
-        "tool_status": tool_status,
-        "tool_error_code": tool_error_code,
-        "security_event_type": security_event_type,
-        "risk_level": risk_level,
-        "read_only": read_only,
-        "affected_paths": list(affected_paths or []),
-        "workspace_changed": bool(workspace_changed),
-        "diff_summary": list(diff_summary or []),
-    }
-    if workspace_fingerprint:
-        result["workspace_fingerprint"] = workspace_fingerprint
-    return result
-
-
-class ToolExecutor:
-    def __init__(self, agent):
-        self.agent = agent
-
-    def execute(self, name, args):
-        agent = self.agent
-        # Direct tool calls have no run to attach detailed progress to.
-        trace_detail = getattr(agent, "trace_detail", False) and agent.current_task_state is not None
-        if agent.allowed_tools is not None and name not in agent.allowed_tools:
-            return ToolExecutionResult(
-                content=f"error: tool '{name}' is not allowed in this run",
-                metadata=_metadata(
-                    "rejected",
-                    tool_error_code="tool_not_allowed",
-                    risk_level="high",
-                    read_only=False,
-                ),
-            )
-
-        tool = agent.tools.get(name)
-        if tool is None:
-            return ToolExecutionResult(
-                content=f"error: unknown tool '{name}'",
-                metadata=_metadata(
-                    "rejected",
-                    tool_error_code="unknown_tool",
-                    risk_level="high",
-                    read_only=False,
-                ),
-            )
-
-        journaled = name in {"write_file", "patch_file", "run_shell"}
-        preflight = agent.action_journal.preflight(name, args) if journaled else None
-        if preflight and preflight["decision"] == "skip":
-            record = dict(preflight.get("record") or {})
-            return ToolExecutionResult(
-                content=f"reconciled: action {preflight['action_id']} was already applied; skipped duplicate execution",
-                metadata={
-                    **_metadata(
-                        "ok",
-                        risk_level="high" if tool["risky"] else "low",
-                        read_only=not tool["risky"],
-                        affected_paths=record.get("affected_paths", []),
-                        workspace_changed=False,
-                        workspace_fingerprint=agent.workspace.fingerprint(),
-                    ),
-                    "action_id": preflight["action_id"],
-                    "action_phase": record.get("phase", "reconciled"),
-                    "recovery_action": "skipped_duplicate",
-                },
-            )
-        if preflight and preflight["decision"] == "manual-review":
-            record = dict(preflight.get("record") or {})
-            return ToolExecutionResult(
-                content=f"error: action {preflight['action_id']} requires manual review before retry",
-                metadata={
-                    **_metadata(
-                        "rejected",
-                        tool_error_code="manual_review_required",
-                        security_event_type="uncertain_side_effect",
-                        risk_level="high",
-                        read_only=False,
-                        affected_paths=record.get("affected_paths", []),
-                    ),
-                    "action_id": preflight["action_id"],
-                    "action_phase": record.get("phase", "manual-review-required"),
-                    "recovery_action": "manual_review",
-                },
-            )
-
-        try:
-            agent.validate_tool(name, args)
-        except Exception as exc:
-            example = agent.tool_example(name)
-            message = f"error: invalid arguments for {name}: {exc}"
-            if example:
-                message += f"\nexample: {example}"
-            security_event_type = "path_escape" if "path escapes workspace" in str(exc) else ""
-            return ToolExecutionResult(
-                content=message,
-                metadata=_metadata(
-                    "rejected",
-                    tool_error_code="invalid_arguments",
-                    security_event_type=security_event_type,
-                    risk_level="high" if tool["risky"] else "low",
-                    read_only=not tool["risky"],
-                ),
-            )
-
-        if trace_detail:
-            agent.emit_trace(agent.current_task_state, "tool_stage", {"name": name, "stage": "validated"})
-
-        if agent.repeated_tool_call(name, args):
-            if name == "read_file":
-                cached = next(
-                    (
-                        item.get("content", "")
-                        for item in reversed(agent.session.get("history", []))
-                        if item.get("role") == "tool" and item.get("name") == name and item.get("args") == args
-                    ),
-                    "",
-                )
-                if cached:
-                    source_hash = memorylib.file_freshness(args.get("path", ""), agent.root)
-                    return ToolExecutionResult(
-                        content=(
-                            "cached verified read; do not repeat the same read again. "
-                            "Use the result below and return a final answer.\n" + str(cached)
-                        ),
-                        metadata={
-                            **_metadata("ok", risk_level="low", read_only=True),
-                            "deduplicated_read": True,
-                            "recovery_action": "cached_read",
-                            "source_path": agent.memory.canonical_path(args.get("path", "")),
-                            "source_hash": source_hash,
-                        },
-                    )
-            return ToolExecutionResult(
-                content=f"error: repeated identical tool call for {name}; choose a different tool or return a final answer",
-                metadata=_metadata(
-                    "rejected",
-                    tool_error_code="repeated_identical_call",
-                    risk_level="high" if tool["risky"] else "low",
-                    read_only=not tool["risky"],
-                ),
-            )
-
-        if tool["risky"]:
-            # Log before approve() because asking the user can block here.
-            if trace_detail:
-                agent.emit_trace(
-                    agent.current_task_state,
-                    "tool_stage",
-                    {"name": name, "stage": "approval_requested", "approval": agent.approval_policy},
-                )
-            approved = agent.approve(name, args)
-            if trace_detail:
-                agent.emit_trace(
-                    agent.current_task_state,
-                    "tool_stage",
-                    {"name": name, "stage": "approval_granted" if approved else "approval_denied"},
-                )
-            if not approved:
-                return ToolExecutionResult(
-                    content=f"error: approval denied for {name}",
-                    metadata=_metadata(
-                        "rejected",
-                        tool_error_code="approval_denied",
-                        security_event_type="read_only_block" if agent.read_only else "approval_denied",
-                        risk_level="high",
-                        read_only=False,
-                    ),
-                )
-
-        before_snapshot = agent.capture_workspace_snapshot() if tool["risky"] else {}
-        after_snapshot = before_snapshot
-        action_record = agent.action_journal.begin(name, args, agent.current_task_state) if journaled else None
-        try:
-            agent.maybe_inject_fault("before_tool_execution")
-            if trace_detail:
-                agent.emit_trace(agent.current_task_state, "tool_stage", {"name": name, "stage": "executing"})
-            content = clip(tool["run"](args))
-            after_snapshot = agent.capture_workspace_snapshot() if tool["risky"] else before_snapshot
-            affected_paths, diff_summary = agent.diff_workspace_snapshots(before_snapshot, after_snapshot)
-            workspace_changed = bool(affected_paths)
-            tool_status = "ok"
-            tool_error_code = ""
-            if name == "run_shell":
-                match = re.search(r"exit_code:\s*(-?\d+)", content)
-                exit_code = int(match.group(1)) if match else 0
-                if exit_code != 0 and workspace_changed:
-                    tool_status = "partial_success"
-                    tool_error_code = "tool_partial_success"
-                elif exit_code != 0:
-                    tool_status = "error"
-                    tool_error_code = "tool_failed"
-            agent.maybe_inject_fault("after_tool_execution_before_commit")
-            if action_record is not None:
-                agent.action_journal.finish(action_record, tool_status, tool_error_code)
-            agent.update_memory_after_tool(name, args, content)
-            metadata = _metadata(
-                tool_status,
-                tool_error_code=tool_error_code,
-                risk_level="high" if tool["risky"] else "low",
-                read_only=not tool["risky"],
-                affected_paths=affected_paths,
-                workspace_changed=workspace_changed,
-                workspace_fingerprint=agent.workspace.fingerprint(),
-                diff_summary=diff_summary,
-            )
-            if action_record is not None:
-                metadata.update(
-                    {
-                        "action_id": action_record["action_id"],
-                        "action_phase": action_record["phase"],
-                        "recovery_action": action_record.get("recovery_decision", ""),
-                    }
-                )
-            if name == "read_file":
-                metadata["source_path"] = agent.memory.canonical_path(args.get("path", ""))
-                metadata["source_hash"] = memorylib.file_freshness(args.get("path", ""), agent.root)
-            agent.record_process_note_for_tool(name, metadata)
-            return ToolExecutionResult(content=content, metadata=metadata)
-        except InjectedCrash:
-            raise
-        except Exception as exc:
-            after_snapshot = agent.capture_workspace_snapshot() if tool["risky"] else before_snapshot
-            affected_paths, diff_summary = agent.diff_workspace_snapshots(before_snapshot, after_snapshot)
-            workspace_changed = bool(affected_paths)
-            security_event_type = "path_escape" if "path escapes workspace" in str(exc) else ""
-            metadata = _metadata(
-                "partial_success" if workspace_changed else "error",
-                tool_error_code="tool_partial_success" if workspace_changed else "tool_failed",
-                security_event_type=security_event_type,
-                risk_level="high" if tool["risky"] else "low",
-                read_only=not tool["risky"],
-                affected_paths=affected_paths,
-                workspace_changed=workspace_changed,
-                workspace_fingerprint=agent.workspace.fingerprint(),
-                diff_summary=diff_summary,
-            )
-            if action_record is not None:
-                agent.action_journal.finish(action_record, metadata["tool_status"], metadata["tool_error_code"])
-                metadata.update(
-                    {
-                        "action_id": action_record["action_id"],
-                        "action_phase": action_record["phase"],
-                        "recovery_action": action_record.get("recovery_decision", ""),
-                    }
-                )
-            agent.record_process_note_for_tool(name, metadata)
-            return ToolExecutionResult(content=f"error: tool {name} failed: {exc}", metadata=metadata)
+# Share the module object so old import paths and patches reach the live implementation.
+sys.modules[__name__] = _implementation
````

## `page/tools.py` · 修改

[查看文件](../../page/tools.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/tools.py
+++ b/page/tools.py
@@ -1,356 +1,8 @@
-"""工具定义与执行辅助逻辑。
+"""Compatibility import for the former module path."""
 
-可以把这个文件看成 agent 的能力白名单：模型能申请哪些动作、这些动作
-如何做参数校验，以及最终如何执行，都是在这里定义的。
-"""
+import sys
 
-import shutil
-import subprocess
-import textwrap
-import os
-from pathlib import Path
-from functools import partial
+import page.core.tools.registry as _implementation
 
-from .workspace import IGNORED_PATH_NAMES
-
-BASE_TOOL_SPECS = {
-    "list_files": {
-        "schema": {"path": "str='.'"},
-        "input_schema": {
-            "type": "object",
-            "properties": {"path": {"type": "string"}},
-            "required": [],
-            "additionalProperties": False,
-        },
-        "risky": False,
-        "description": "List files in the workspace.",
-    },
-    "read_file": {
-        "schema": {"path": "str", "start": "int=1", "end": "int=200"},
-        "input_schema": {
-            "type": "object",
-            "properties": {
-                "path": {"type": "string"},
-                "start": {"type": "integer"},
-                "end": {"type": "integer"},
-            },
-            "required": ["path"],
-            "additionalProperties": False,
-        },
-        "risky": False,
-        "description": "Read a UTF-8 file by line range.",
-    },
-    "search": {
-        "schema": {"pattern": "str", "path": "str='.'"},
-        "input_schema": {
-            "type": "object",
-            "properties": {
-                "pattern": {"type": "string"},
-                "path": {"type": "string"},
-            },
-            "required": ["pattern"],
-            "additionalProperties": False,
-        },
-        "risky": False,
-        "description": "Search the workspace with rg or a simple fallback.",
-    },
-    "run_shell": {
-        "schema": {"command": "str", "timeout": "int=20"},
-        "input_schema": {
-            "type": "object",
-            "properties": {
-                "command": {"type": "string"},
-                "timeout": {"type": "integer", "minimum": 1, "maximum": 120},
-            },
-            "required": ["command"],
-            "additionalProperties": False,
-        },
-        "risky": True,
-        "description": "Run a shell command in the repo root.",
-    },
-    "write_file": {
-        "schema": {"path": "str", "content": "str"},
-        "input_schema": {
-            "type": "object",
-            "properties": {
-                "path": {"type": "string"},
-                "content": {"type": "string"},
-            },
-            "required": ["path", "content"],
-            "additionalProperties": False,
-        },
-        "risky": True,
-        "description": "Write a text file.",
-    },
-    "patch_file": {
-        "schema": {"path": "str", "old_text": "str", "new_text": "str"},
-        "input_schema": {
-            "type": "object",
-            "properties": {
-                "path": {"type": "string"},
-                "old_text": {"type": "string"},
-                "new_text": {"type": "string"},
-            },
-            "required": ["path", "old_text", "new_text"],
-            "additionalProperties": False,
-        },
-        "risky": True,
-        "description": "Replace one exact text block in a file.",
-    },
-}
-
-DELEGATE_TOOL_SPEC = {
-    "schema": {"task": "str", "max_steps": "int=3"},
-    "input_schema": {
-        "type": "object",
-        "properties": {
-            "task": {"type": "string"},
-            "max_steps": {"type": "integer", "minimum": 1},
-        },
-        "required": ["task"],
-        "additionalProperties": False,
-    },
-    "risky": False,
-    "description": "Ask a bounded read-only child agent to investigate.",
-}
-
-
-def legal_tool_names():
-    return set(BASE_TOOL_SPECS) | {"delegate"}
-
-TOOL_EXAMPLES = {
-    "list_files": '<tool>{"name":"list_files","args":{"path":"."}}</tool>',
-    "read_file": '<tool>{"name":"read_file","args":{"path":"README.md","start":1,"end":80}}</tool>',
-    "search": '<tool>{"name":"search","args":{"pattern":"binary_search","path":"."}}</tool>',
-    "run_shell": '<tool>{"name":"run_shell","args":{"command":"uv run --with pytest python -m pytest -q","timeout":20}}</tool>',
-    "write_file": '<tool name="write_file" path="binary_search.py"><content>def binary_search(nums, target):\n    return -1\n</content></tool>',
-    "patch_file": '<tool name="patch_file" path="binary_search.py"><old_text>return -1</old_text><new_text>return mid</new_text></tool>',
-    "delegate": '<tool>{"name":"delegate","args":{"task":"inspect README.md","max_steps":3}}</tool>',
-}
-
-
-def build_tool_registry(context):
-    # 工具不是动态发现的，而是显式注册的。
-    # 这样模型看到的是一个有边界、可审计的动作集合。
-    tools = {
-        name: {**spec, "run": partial(_TOOL_RUNNERS[name], context)}
-        for name, spec in BASE_TOOL_SPECS.items()
-    }
-    # 子 agent 是刻意做成受限能力的：一旦深度耗尽，
-    # 就连 delegate 这个工具都不再暴露给模型。
-    if context.depth < context.max_depth:
-        tools["delegate"] = {**DELEGATE_TOOL_SPEC, "run": partial(tool_delegate, context)}
-    return tools
-
-
-def tool_example(name):
-    return TOOL_EXAMPLES.get(name, "")
-
-
-def validate_tool(context, name, args):
-    args = args or {}
-
-    if name == "list_files":
-        path = context.path(args.get("path", "."))
-        if not path.is_dir():
-            raise ValueError("path is not a directory")
-        return
-
-    if name == "read_file":
-        path = context.path(args["path"])
-        if not path.is_file():
-            raise ValueError("path is not a file")
-        start = int(args.get("start", 1))
-        end = int(args.get("end", 200))
-        if start < 1 or end < start:
-            raise ValueError("invalid line range")
-        return
-
-    if name == "search":
-        pattern = str(args.get("pattern", "")).strip()
-        if not pattern:
-            raise ValueError("pattern must not be empty")
-        context.path(args.get("path", "."))
-        return
-
-    if name == "run_shell":
-        command = str(args.get("command", "")).strip()
-        if not command:
-            raise ValueError("command must not be empty")
-        timeout = int(args.get("timeout", 20))
-        if timeout < 1 or timeout > 120:
-            raise ValueError("timeout must be in [1, 120]")
-        return
-
-    if name == "write_file":
-        path = context.path(args["path"])
-        if path.exists() and path.is_dir():
-            raise ValueError("path is a directory")
-        if "content" not in args:
-            raise ValueError("missing content")
-        return
-
-    if name == "patch_file":
-        # patch_file 故意做得很严格：old_text 必须精确命中且只能出现一次，
-        # 这样修改行为才是确定的，失败原因也更容易解释。
-        path = context.path(args["path"])
-        if not path.is_file():
-            raise ValueError("path is not a file")
-        old_text = str(args.get("old_text", ""))
-        if not old_text:
-            raise ValueError("old_text must not be empty")
-        if "new_text" not in args:
-            raise ValueError("missing new_text")
-        text = path.read_text(encoding="utf-8")
-        count = text.count(old_text)
-        if count != 1:
-            raise ValueError(f"old_text must occur exactly once, found {count}")
-        return
-
-    if name == "delegate":
-        task = str(args.get("task", "")).strip()
-        if not task:
-            raise ValueError("task must not be empty")
-        if context.depth >= context.max_depth:
-            raise ValueError("delegate depth exceeded")
-        return
-
-
-def tool_list_files(context, args):
-    path = context.path(args.get("path", "."))
-    if not path.is_dir():
-        raise ValueError("path is not a directory")
-    entries = [
-        item for item in sorted(path.iterdir(), key=lambda item: (item.is_file(), item.name.lower()))
-        if item.name not in IGNORED_PATH_NAMES
-    ]
-    lines = []
-    for entry in entries[:200]:
-        kind = "[D]" if entry.is_dir() else "[F]"
-        lines.append(f"{kind} {entry.relative_to(context.root)}")
-    return "\n".join(lines) or "(empty)"
-
-
-def tool_read_file(context, args):
-    path = context.path(args["path"])
-    if not path.is_file():
-        raise ValueError("path is not a file")
-    start = int(args.get("start", 1))
-    end = int(args.get("end", 200))
-    if start < 1 or end < start:
-        raise ValueError("invalid line range")
-    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
-    body = "\n".join(f"{number:>4}: {line}" for number, line in enumerate(lines[start - 1:end], start=start))
-    return f"# {path.relative_to(context.root)}\n{body}"
-
-
-def tool_search(context, args):
-    pattern = str(args.get("pattern", "")).strip()
-    if not pattern:
-        raise ValueError("pattern must not be empty")
-    path = context.path(args.get("path", "."))
-
-    if shutil.which("rg"):
-        # 优先用 rg，因为搜索会非常频繁，搜索延迟会直接影响 agent 控制循环。
-        result = subprocess.run(
-            ["rg", "-n", "--smart-case", "--max-count", "200", pattern, str(path)],
-            cwd=context.root,
-            capture_output=True,
-            text=True,
-        )
-        return result.stdout.strip() or result.stderr.strip() or "(no matches)"
-
-    matches = []
-    files = [path] if path.is_file() else [
-        item for item in path.rglob("*")
-        if item.is_file() and not any(part in IGNORED_PATH_NAMES for part in item.relative_to(context.root).parts)
-    ]
-    for file_path in files:
-        for number, line in enumerate(file_path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
-            if pattern.lower() in line.lower():
-                matches.append(f"{file_path.relative_to(context.root)}:{number}:{line}")
-                if len(matches) >= 200:
-                    return "\n".join(matches)
-    return "\n".join(matches) or "(no matches)"
-
-
-def tool_run_shell(context, args):
-    command = str(args.get("command", "")).strip()
-    if not command:
-        raise ValueError("command must not be empty")
-    timeout = int(args.get("timeout", 20))
-    if timeout < 1 or timeout > 120:
-        raise ValueError("timeout must be in [1, 120]")
-    filtered_env = context.shell_env()
-    shell_executable = None
-    if os.name == "nt":
-        shell_executable = filtered_env.get("ComSpec") or str(Path(filtered_env.get("SystemRoot", r"C:\Windows")) / "System32" / "cmd.exe")
-    result = subprocess.run(
-        command,
-        cwd=context.root,
-        shell=True,
-        executable=shell_executable,
-        capture_output=True,
-        text=True,
-        encoding="utf-8",
-        errors="replace",
-        timeout=timeout,
-        # 这里传入的是过滤后的环境变量，而不是直接继承整个父 shell 环境，
-        # 目的是减少敏感信息被意外带进命令执行环境的风险。
-        env=filtered_env,
-    )
-    return textwrap.dedent(
-        f"""\
-        exit_code: {result.returncode}
-        stdout:
-        {result.stdout.strip() or "(empty)"}
-        stderr:
-        {result.stderr.strip() or "(empty)"}
-        """
-    ).strip()
-
-
-def tool_write_file(context, args):
-    path = context.path(args["path"])
-    content = str(args["content"])
-    path.parent.mkdir(parents=True, exist_ok=True)
-    # Keep model-provided newlines byte-stable across Windows and POSIX so
-    # recovery postcondition hashes describe the exact persisted content.
-    path.write_text(content, encoding="utf-8", newline="")
-    return f"wrote {path.relative_to(context.root)} ({len(content)} chars)"
-
-
-def tool_patch_file(context, args):
-    path = context.path(args["path"])
-    if not path.is_file():
-        raise ValueError("path is not a file")
-    old_text = str(args.get("old_text", ""))
-    if not old_text:
-        raise ValueError("old_text must not be empty")
-    if "new_text" not in args:
-        raise ValueError("missing new_text")
-    text = path.read_text(encoding="utf-8")
-    count = text.count(old_text)
-    if count != 1:
-        raise ValueError(f"old_text must occur exactly once, found {count}")
-    path.write_text(text.replace(old_text, str(args["new_text"]), 1), encoding="utf-8", newline="")
-    return f"patched {path.relative_to(context.root)}"
-
-
-def tool_delegate(context, args):
-    if context.depth >= context.max_depth:
-        raise ValueError("delegate depth exceeded")
-    task = str(args.get("task", "")).strip()
-    if not task:
-        raise ValueError("task must not be empty")
-    return context.spawn_delegate(args)
-
-
-_TOOL_RUNNERS = {
-    "list_files": tool_list_files,
-    "read_file": tool_read_file,
-    "search": tool_search,
-    "run_shell": tool_run_shell,
-    "write_file": tool_write_file,
-    "patch_file": tool_patch_file,
-}
+# Share the module object so old import paths and patches reach the live implementation.
+sys.modules[__name__] = _implementation
````

## `page/workspace.py` · 修改

[查看文件](../../page/workspace.py)

更新直接依赖或提供旧导入路径的兼容入口。

````diff
--- a/page/workspace.py
+++ b/page/workspace.py
@@ -1,136 +1,8 @@
-"""工作区快照工具。
+"""Compatibility import for the former module path."""
 
-这个模块负责在 agent 按需读文件之前，先给它一份便宜的“仓库第一印象”。
-这份快照刻意保持小而稳定：主要包含 Git 事实和少量白名单项目文档。
-"""
+import sys
 
-import subprocess
-import textwrap
-import hashlib
-import json
-from datetime import datetime, timezone
-from pathlib import Path
+import page.core.workspace as _implementation
 
-MAX_TOOL_OUTPUT = 4000
-MAX_HISTORY = 12000
-# 这些文件最可能直接影响 agent 的行动方式。
-# 我们不会预加载整个仓库，只会先给模型一小份“导航包”。
-DOC_NAMES = ("AGENTS.md", "README.md", "pyproject.toml", "package.json")
-IGNORED_PATH_NAMES = {".git", ".page", "__pycache__", ".pytest_cache", ".ruff_cache", ".venv", "venv"}
-
-
-def now():
-    return datetime.now(timezone.utc).isoformat()
-
-
-def clip(text, limit=MAX_TOOL_OUTPUT):
-    text = str(text)
-    if len(text) <= limit:
-        return text
-    return text[:limit] + f"\n...[truncated {len(text) - limit} chars]"
-
-
-def middle(text, limit):
-    text = str(text).replace("\n", " ")
-    if len(text) <= limit:
-        return text
-    if limit <= 3:
-        return text[:limit]
-    left = (limit - 3) // 2
-    right = limit - 3 - left
-    return text[:left] + "..." + text[-right:]
-
-
-class WorkspaceContext:
-    def __init__(self, cwd, repo_root, branch, default_branch, status, recent_commits, project_docs):
-        self.cwd = cwd
-        self.repo_root = repo_root
-        self.branch = branch
-        self.default_branch = default_branch
-        self.status = status
-        self.recent_commits = recent_commits
-        self.project_docs = project_docs
-
-    @classmethod
-    def build(cls, cwd, repo_root_override=None):
-        cwd = Path(cwd).resolve()
-
-        def git(args, fallback=""):
-            try:
-                result = subprocess.run(
-                    ["git", *args],
-                    cwd=cwd,
-                    capture_output=True,
-                    text=True,
-                    encoding="utf-8",
-                    errors="replace",
-                    check=True,
-                    timeout=5,
-                )
-                return result.stdout.strip() or fallback
-            except Exception:
-                return fallback
-
-        repo_root = (
-            Path(repo_root_override).resolve()
-            if repo_root_override is not None
-            else Path(git(["rev-parse", "--show-toplevel"], str(cwd))).resolve()
-        )
-        docs = {}
-        # 同时扫描 repo_root 和 cwd，这样在子目录启动时也能看到本地文档；
-        # 但用相对路径做 key，避免同一份文档被重复收集。
-        for base in (repo_root, cwd):
-            for name in DOC_NAMES:
-                path = base / name
-                if not path.exists():
-                    continue
-                key = str(path.relative_to(repo_root))
-                if key in docs:
-                    continue
-                docs[key] = clip(path.read_text(encoding="utf-8", errors="replace"), 1200)
-
-        return cls(
-            cwd=str(cwd),
-            repo_root=str(repo_root),
-            branch=git(["branch", "--show-current"], "-") or "-",
-            default_branch=(
-                lambda branch: branch[len("origin/") :] if branch.startswith("origin/") else branch
-            )(git(["symbolic-ref", "--short", "refs/remotes/origin/HEAD"], "origin/main") or "origin/main"),
-            status=clip(git(["status", "--short"], "clean") or "clean", 1500),
-            recent_commits=[line for line in git(["log", "--oneline", "-5"]).splitlines() if line],
-            project_docs=docs,
-        )
-
-    def text(self):
-        # 这段文本会被塞进 prompt prefix，作为相对稳定的基线上下文。
-        commits = "\n".join(f"- {line}" for line in self.recent_commits) or "- none"
-        docs = "\n".join(f"- {path}\n{snippet}" for path, snippet in self.project_docs.items()) or "- none"
-        return textwrap.dedent(
-            f"""\
-            Workspace:
-            - cwd: {self.cwd}
-            - repo_root: {self.repo_root}
-            - branch: {self.branch}
-            - default_branch: {self.default_branch}
-            - status:
-            {self.status}
-            - recent_commits:
-            {commits}
-            - project_docs:
-            {docs}
-            """
-        ).strip()
-
-    def fingerprint(self):
-        # 这个指纹用来判断仓库状态是否发生了足够大的变化，
-        # 从而决定是否需要重建缓存中的 prompt prefix。
-        payload = {
-            "cwd": self.cwd,
-            "repo_root": self.repo_root,
-            "branch": self.branch,
-            "default_branch": self.default_branch,
-            "status": self.status,
-            "recent_commits": list(self.recent_commits),
-            "project_docs": dict(self.project_docs),
-        }
-        return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
+# Share the module object so old import paths and patches reach the live implementation.
+sys.modules[__name__] = _implementation
````

## `tests/fault_injection/test_action_journal.py` · 新增

[查看文件](../../tests/fault_injection/test_action_journal.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/fault_injection/test_action_journal.py
@@ -0,0 +1,207 @@
+import json
+
+import pytest
+
+from page import FakeModelClient, Page, SessionStore, WorkspaceContext
+from page.core.durability.action_journal import InjectedCrash
+from page.core.task_state import TaskState
+
+
+def build_agent(tmp_path, outputs=None, session_id=None, **kwargs):
+    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8") if not (tmp_path / "README.md").exists() else None
+    workspace = WorkspaceContext.build(tmp_path, repo_root_override=tmp_path)
+    store = SessionStore(tmp_path / ".page" / "sessions")
+    if session_id:
+        agent = Page.from_session(
+            FakeModelClient(outputs or []),
+            workspace,
+            store,
+            session_id,
+            approval_policy="auto",
+            **kwargs,
+        )
+    else:
+        agent = Page(
+            FakeModelClient(outputs or []),
+            workspace,
+            store,
+            approval_policy="auto",
+            **kwargs,
+        )
+    agent.current_task_state = TaskState.create(task_id="task_journal", user_request="journal test", run_id="run_journal")
+    return agent
+
+
+def session_id(agent):
+    return agent.session["id"]
+
+
+def only_action(agent):
+    items = list(agent.action_journal.state["items"].values())
+    assert len(items) == 1
+    return items[0]
+
+
+def test_successful_file_action_persists_full_lifecycle(tmp_path):
+    agent = build_agent(tmp_path)
+
+    result = agent.execute_tool("write_file", {"path": "result.txt", "content": "done\n"})
+
+    record = only_action(agent)
+    assert result.metadata["action_id"] == record["action_id"]
+    assert record["phase"] == "succeeded"
+    assert record["before_hashes"] == {"result.txt": "missing"}
+    assert record["after_hashes"]["result.txt"].startswith("sha256:")
+    assert record["expected_after_hashes"] == record["after_hashes"]
+
+
+def test_crash_before_tool_is_retryable_and_executes_once(tmp_path):
+    agent = build_agent(tmp_path, fault_injection="before_tool_execution")
+    sid = session_id(agent)
+
+    with pytest.raises(InjectedCrash, match="before_tool_execution"):
+        agent.execute_tool("write_file", {"path": "result.txt", "content": "done\n"})
+
+    assert not (tmp_path / "result.txt").exists()
+    assert only_action(agent)["phase"] == "started"
+
+    resumed = build_agent(tmp_path, session_id=sid)
+    action = only_action(resumed)
+    assert action["recovery_decision"] == "retry"
+
+    result = resumed.execute_tool("write_file", {"path": "result.txt", "content": "done\n"})
+    assert result.metadata["tool_status"] == "ok"
+    assert (tmp_path / "result.txt").read_text(encoding="utf-8") == "done\n"
+
+
+def test_crash_after_file_write_reconciles_and_skips_duplicate(tmp_path):
+    agent = build_agent(tmp_path, fault_injection="after_tool_execution_before_commit")
+    sid = session_id(agent)
+
+    with pytest.raises(InjectedCrash, match="after_tool_execution_before_commit"):
+        agent.execute_tool("write_file", {"path": "result.txt", "content": "done\n"})
+
+    assert (tmp_path / "result.txt").read_text(encoding="utf-8") == "done\n"
+    assert only_action(agent)["phase"] == "started"
+
+    resumed = build_agent(tmp_path, session_id=sid)
+    action = only_action(resumed)
+    assert action["phase"] == "reconciled"
+    assert action["action_id"] in resumed.recovery_decision["reconciled_actions"]
+
+    result = resumed.execute_tool("write_file", {"path": "result.txt", "content": "done\n"})
+    assert result.metadata["recovery_action"] == "skipped_duplicate"
+    assert (tmp_path / "result.txt").read_text(encoding="utf-8") == "done\n"
+
+
+def test_external_drift_after_completed_action_requires_manual_review(tmp_path):
+    agent = build_agent(tmp_path)
+    sid = session_id(agent)
+    agent.execute_tool("write_file", {"path": "result.txt", "content": "done\n"})
+    (tmp_path / "result.txt").write_text("external\n", encoding="utf-8")
+
+    resumed = build_agent(tmp_path, session_id=sid)
+
+    assert only_action(resumed)["phase"] == "manual-review-required"
+    result = resumed.execute_tool("write_file", {"path": "result.txt", "content": "done\n"})
+    assert result.metadata["tool_error_code"] == "manual_review_required"
+    assert (tmp_path / "result.txt").read_text(encoding="utf-8") == "external\n"
+
+
+def test_interrupted_shell_is_never_automatically_replayed(tmp_path):
+    agent = build_agent(tmp_path, fault_injection="before_tool_execution")
+    sid = session_id(agent)
+
+    with pytest.raises(InjectedCrash):
+        agent.execute_tool("run_shell", {"command": "echo hello", "timeout": 5})
+
+    resumed = build_agent(tmp_path, session_id=sid)
+    action = only_action(resumed)
+    assert action["phase"] == "manual-review-required"
+    assert action["decision_reason"] == "shell side effects cannot be proven safe to replay"
+
+
+def test_schema_mismatch_refuses_new_mutation(tmp_path):
+    agent = build_agent(tmp_path)
+    sid = session_id(agent)
+    agent.session["checkpoints"] = {
+        "current_id": "ckpt_old",
+        "items": {
+            "ckpt_old": {
+                "checkpoint_id": "ckpt_old",
+                "schema_version": "legacy-v0",
+                "key_files": [],
+                "runtime_identity": agent.current_runtime_identity(),
+            }
+        },
+    }
+    agent.session_store.save(agent.session)
+
+    resumed = build_agent(tmp_path, session_id=sid)
+
+    assert resumed.resume_state["status"] == "schema-mismatch"
+    assert resumed.recovery_decision["decision"] == "refuse"
+    result = resumed.execute_tool("write_file", {"path": "blocked.txt", "content": "no\n"})
+    assert result.metadata["tool_error_code"] == "manual_review_required"
+    assert not (tmp_path / "blocked.txt").exists()
+
+
+def test_action_journal_schema_mismatch_refuses_mutation(tmp_path):
+    agent = build_agent(tmp_path)
+    sid = session_id(agent)
+    agent.session["action_journal"] = {"schema_version": "legacy-journal", "items": {}}
+    agent.session_store.save(agent.session)
+
+    resumed = build_agent(tmp_path, session_id=sid)
+
+    assert resumed.recovery_decision["decision"] == "refuse"
+    assert resumed.recovery_decision["reason"] == "action journal schema mismatch"
+    result = resumed.execute_tool("write_file", {"path": "blocked.txt", "content": "no\n"})
+    assert result.metadata["tool_error_code"] == "manual_review_required"
+    assert not (tmp_path / "blocked.txt").exists()
+
+
+def test_crash_after_checkpoint_keeps_resumable_checkpoint(tmp_path):
+    agent = build_agent(
+        tmp_path,
+        outputs=["<final>first result</final>"],
+        fault_injection="after_checkpoint_before_final",
+    )
+    sid = session_id(agent)
+
+    with pytest.raises(InjectedCrash, match="after_checkpoint_before_final"):
+        agent.ask("finish the task")
+
+    checkpoint_id = agent.session["checkpoints"]["current_id"]
+    assert checkpoint_id
+
+    resumed = build_agent(tmp_path, outputs=["<final>resumed result</final>"], session_id=sid)
+    assert resumed.current_checkpoint()["checkpoint_id"] == checkpoint_id
+    assert resumed.ask("continue") == "resumed result"
+
+
+def test_model_failure_writes_trace_and_report(tmp_path):
+    class FailingModel(FakeModelClient):
+        def complete(self, prompt, max_new_tokens, **kwargs):
+            raise TimeoutError("provider timeout with secret-like value")
+
+    workspace = WorkspaceContext.build(tmp_path, repo_root_override=tmp_path)
+    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
+    agent = Page(
+        FailingModel([]),
+        workspace,
+        SessionStore(tmp_path / ".page" / "sessions"),
+        approval_policy="auto",
+    )
+
+    answer = agent.ask("inspect the workspace")
+
+    assert "TimeoutError" in answer
+    report = agent.run_store.load_report(agent.current_task_state.run_id)
+    assert report["status"] == "failed"
+    assert report["stop_reason"] == "model_error"
+    events = [
+        json.loads(line)
+        for line in agent.run_store.trace_path(agent.current_task_state.run_id).read_text(encoding="utf-8").splitlines()
+    ]
+    assert any(event["event"] == "model_failed" for event in events)
````

## `tests/fault_injection/test_checkpoint.py` · 新增

[查看文件](../../tests/fault_injection/test_checkpoint.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/fault_injection/test_checkpoint.py
@@ -0,0 +1,447 @@
+import json
+
+from page import FakeModelClient, Page, SessionStore, WorkspaceContext
+from page.core.recovery.checkpoint import (
+    CHECKPOINT_FULL_VALID_STATUS,
+    CHECKPOINT_NONE_STATUS,
+    CHECKPOINT_SCHEMA_MISMATCH_STATUS,
+    CHECKPOINT_SCHEMA_VERSION,
+    current_runtime_identity,
+    evaluate_resume_state,
+)
+
+
+def build_workspace(tmp_path):
+    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
+    return WorkspaceContext.build(tmp_path)
+
+
+def build_agent(tmp_path, outputs=None, **kwargs):
+    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
+    workspace = WorkspaceContext.build(tmp_path)
+    store = SessionStore(tmp_path / ".page" / "sessions")
+    return Page(
+        model_client=FakeModelClient(outputs or []),
+        workspace=workspace,
+        session_store=store,
+        approval_policy=kwargs.pop("approval_policy", "auto"),
+        **kwargs,
+    )
+
+
+def test_current_runtime_identity_captures_execution_contract(tmp_path):
+    agent = build_agent(tmp_path, max_steps=9, max_new_tokens=1024, read_only=True)
+
+    identity = current_runtime_identity(agent)
+
+    assert identity["session_id"] == agent.session["id"]
+    assert identity["cwd"] == str(tmp_path)
+    assert identity["read_only"] is True
+    assert identity["max_steps"] == 9
+    assert identity["max_new_tokens"] == 1024
+    assert identity["workspace_fingerprint"] == agent.workspace.fingerprint()
+    assert identity["tool_signature"] == agent.tool_signature()
+
+
+def test_evaluate_resume_state_distinguishes_no_checkpoint_full_valid_and_schema_mismatch(tmp_path):
+    agent = build_agent(tmp_path)
+
+    assert evaluate_resume_state(agent)["status"] == CHECKPOINT_NONE_STATUS
+
+    identity = current_runtime_identity(agent)
+    agent.session["checkpoints"] = {
+        "current_id": "ckpt_valid",
+        "items": {
+            "ckpt_valid": {
+                "checkpoint_id": "ckpt_valid",
+                "schema_version": CHECKPOINT_SCHEMA_VERSION,
+                "key_files": [],
+                "runtime_identity": identity,
+            }
+        },
+    }
+    assert evaluate_resume_state(agent)["status"] == CHECKPOINT_FULL_VALID_STATUS
+
+    agent.session["checkpoints"]["items"]["ckpt_valid"]["schema_version"] = "old"
+    assert evaluate_resume_state(agent)["status"] == CHECKPOINT_SCHEMA_MISMATCH_STATUS
+
+
+def test_agent_saves_and_resumes_session(tmp_path):
+    agent = build_agent(tmp_path, ["<final>First pass.</final>"])
+    assert agent.ask("Start a session") == "First pass."
+
+    resumed = Page.from_session(
+        model_client=FakeModelClient(["<final>Resumed.</final>"]),
+        workspace=agent.workspace,
+        session_store=agent.session_store,
+        session_id=agent.session["id"],
+        approval_policy="auto",
+    )
+
+    assert resumed.session["history"][0]["content"] == "Start a session"
+    assert resumed.ask("Continue") == "Resumed."
+
+
+def test_agent_creates_checkpoint_when_context_reduction_happens_and_artifacts_only_reference_it(tmp_path):
+    agent = build_agent(tmp_path, ["<final>Done after checkpoint.</final>"])
+    for index in range(10):
+        agent.record(
+            {
+                "role": "user" if index % 2 == 0 else "assistant",
+                "content": f"history-{index}-" + ("A" * 260),
+                "created_at": f"2026-04-07T10:{index:02d}:00+00:00",
+            }
+        )
+    agent.memory.append_note("checkpoint note " + ("B" * 220), tags=("checkpoint",), created_at="2026-04-07T11:00:00+00:00")
+    agent.context_manager.total_budget = 900
+    agent.context_manager.section_budgets = {
+        "prefix": 120,
+        "memory": 120,
+        "relevant_memory": 120,
+        "history": 160,
+    }
+
+    assert agent.ask("Resume the long task") == "Done after checkpoint."
+
+    checkpoint_state = agent.session["checkpoints"]
+    checkpoint = checkpoint_state["items"][checkpoint_state["current_id"]]
+    assert checkpoint["checkpoint_id"] == checkpoint_state["current_id"]
+    assert checkpoint["schema_version"] == "phase1-v1"
+    assert checkpoint["current_goal"] == "Resume the long task"
+    assert checkpoint["key_files"] == []
+    assert checkpoint["current_blocker"] == ""
+    assert checkpoint["next_step"]
+
+    task_state = json.loads(agent.run_store.task_state_path(agent.current_task_state).read_text(encoding="utf-8"))
+    report = json.loads(agent.run_store.report_path(agent.current_task_state).read_text(encoding="utf-8"))
+    trace_events = [
+        json.loads(line)
+        for line in agent.run_store.trace_path(agent.current_task_state).read_text(encoding="utf-8").splitlines()
+    ]
+
+    assert task_state["checkpoint_id"] == checkpoint["checkpoint_id"]
+    assert report["checkpoint_id"] == checkpoint["checkpoint_id"]
+    assert report["task_state"]["checkpoint_id"] == checkpoint["checkpoint_id"]
+    assert "current_goal" not in task_state
+    assert "current_goal" not in report
+    checkpoint_events = [event for event in trace_events if event["event"] == "checkpoint_created"]
+    assert checkpoint_events
+    assert checkpoint_events[-1]["checkpoint_id"] == checkpoint["checkpoint_id"]
+    assert "current_goal" not in checkpoint_events[-1]
+
+
+def test_resume_prompt_uses_checkpoint_state_not_just_history(tmp_path):
+    agent = build_agent(tmp_path, ["<final>checkpoint ready.</final>"])
+    agent.session["checkpoints"] = {
+        "current_id": "ckpt_manual",
+        "items": {
+            "ckpt_manual": {
+                "checkpoint_id": "ckpt_manual",
+                "parent_checkpoint_id": "",
+                "schema_version": "phase1-v1",
+                "created_at": "2026-04-14T09:00:00+00:00",
+                "current_goal": "Fix failing resume flow",
+                "completed": ["Read runtime.py"],
+                "excluded": ["Do not add branch summary"],
+                "current_blocker": "Need to re-anchor stale file facts",
+                "next_step": "Re-read runtime.py and refresh the checkpoint",
+                "key_files": [{"path": "runtime.py", "freshness": "abc"}],
+                "freshness": {"runtime.py": "abc"},
+                "summary": "Resume from the latest checkpoint",
+                "runtime_identity": {"workspace_fingerprint": "old-fingerprint"},
+            }
+        },
+    }
+    agent.session_store.save(agent.session)
+
+    resumed = Page.from_session(
+        model_client=FakeModelClient(["<final>Resumed.</final>"]),
+        workspace=build_workspace(tmp_path),
+        session_store=agent.session_store,
+        session_id=agent.session["id"],
+        approval_policy="auto",
+    )
+
+    assert resumed.ask("Continue the task") == "Resumed."
+
+    prompt = resumed.model_client.prompts[-1]
+    assert "Task checkpoint:" in prompt
+    assert "Current goal: Fix failing resume flow" in prompt
+    assert "Current blocker: Need to re-anchor stale file facts" in prompt
+    assert "Next step: Re-read runtime.py and refresh the checkpoint" in prompt
+
+
+def test_resume_invalidates_stale_file_summaries_and_marks_partial_stale(tmp_path):
+    file_path = tmp_path / "runtime.py"
+    file_path.write_text("alpha\n", encoding="utf-8")
+    agent = build_agent(tmp_path, ["<final>checkpoint ready.</final>"])
+    agent.memory.set_file_summary("runtime.py", "runtime.py: alpha")
+    freshness = agent.memory.to_dict()["file_summaries"]["runtime.py"]["freshness"]
+    agent.session["checkpoints"] = {
+        "current_id": "ckpt_stale",
+        "items": {
+            "ckpt_stale": {
+                "checkpoint_id": "ckpt_stale",
+                "parent_checkpoint_id": "",
+                "schema_version": "phase1-v1",
+                "created_at": "2026-04-14T09:00:00+00:00",
+                "current_goal": "Fix stale summary handling",
+                "completed": [],
+                "excluded": [],
+                "current_blocker": "",
+                "next_step": "Re-read runtime.py",
+                "key_files": [{"path": "runtime.py", "freshness": freshness}],
+                "freshness": {"runtime.py": freshness},
+                "summary": "runtime.py is important",
+                "runtime_identity": {"workspace_fingerprint": agent.workspace.fingerprint()},
+            }
+        },
+    }
+    agent.session_store.save(agent.session)
+    file_path.write_text("beta\n", encoding="utf-8")
+
+    resumed = Page.from_session(
+        model_client=FakeModelClient(["<final>Resumed.</final>"]),
+        workspace=build_workspace(tmp_path),
+        session_store=agent.session_store,
+        session_id=agent.session["id"],
+        approval_policy="auto",
+    )
+
+    assert resumed.ask("Continue the task") == "Resumed."
+
+    assert "runtime.py" not in resumed.memory.to_dict()["file_summaries"]
+    assert resumed.last_prompt_metadata["resume_status"] == "partial-stale"
+    assert resumed.last_prompt_metadata["stale_summary_invalidations"] == 1
+
+
+def test_resume_marks_workspace_mismatch_when_checkpoint_runtime_identity_is_stale(tmp_path):
+    agent = build_agent(tmp_path, ["<final>checkpoint ready.</final>"])
+    agent.session["checkpoints"] = {
+        "current_id": "ckpt_workspace",
+        "items": {
+            "ckpt_workspace": {
+                "checkpoint_id": "ckpt_workspace",
+                "parent_checkpoint_id": "",
+                "schema_version": "phase1-v1",
+                "created_at": "2026-04-14T09:00:00+00:00",
+                "current_goal": "Continue after drift",
+                "completed": [],
+                "excluded": [],
+                "current_blocker": "",
+                "next_step": "Rebuild runtime state",
+                "key_files": [],
+                "freshness": {},
+                "summary": "workspace changed",
+                "runtime_identity": {"workspace_fingerprint": "outdated-fingerprint"},
+            }
+        },
+    }
+    agent.session_store.save(agent.session)
+
+    resumed = Page.from_session(
+        model_client=FakeModelClient(["<final>Resumed.</final>"]),
+        workspace=build_workspace(tmp_path),
+        session_store=agent.session_store,
+        session_id=agent.session["id"],
+        approval_policy="auto",
+    )
+
+    assert resumed.ask("Continue the task") == "Resumed."
+    assert resumed.last_prompt_metadata["resume_status"] == "workspace-mismatch"
+
+
+def test_resume_marks_schema_mismatch_when_checkpoint_version_is_incompatible(tmp_path):
+    agent = build_agent(tmp_path, ["<final>checkpoint ready.</final>"])
+    agent.session["checkpoints"] = {
+        "current_id": "ckpt_schema",
+        "items": {
+            "ckpt_schema": {
+                "checkpoint_id": "ckpt_schema",
+                "parent_checkpoint_id": "",
+                "schema_version": "legacy-v0",
+                "created_at": "2026-04-14T09:00:00+00:00",
+                "current_goal": "Continue after schema change",
+                "completed": [],
+                "excluded": [],
+                "current_blocker": "",
+                "next_step": "Migrate checkpoint",
+                "key_files": [],
+                "freshness": {},
+                "summary": "schema changed",
+                "runtime_identity": {"workspace_fingerprint": agent.workspace.fingerprint()},
+            }
+        },
+    }
+    agent.session_store.save(agent.session)
+
+    resumed = Page.from_session(
+        model_client=FakeModelClient(["<final>Resumed.</final>"]),
+        workspace=build_workspace(tmp_path),
+        session_store=agent.session_store,
+        session_id=agent.session["id"],
+        approval_policy="auto",
+    )
+
+    assert resumed.ask("Continue the task") == "Resumed."
+    assert resumed.last_prompt_metadata["resume_status"] == "schema-mismatch"
+
+
+def test_resume_marks_no_checkpoint_when_session_has_no_checkpoint_state(tmp_path):
+    agent = build_agent(tmp_path, ["<final>checkpoint ready.</final>"])
+    agent.session.pop("checkpoints", None)
+    agent.session_store.save(agent.session)
+
+    resumed = Page.from_session(
+        model_client=FakeModelClient(["<final>Resumed.</final>"]),
+        workspace=build_workspace(tmp_path),
+        session_store=agent.session_store,
+        session_id=agent.session["id"],
+        approval_policy="auto",
+    )
+
+    assert resumed.ask("Continue the task") == "Resumed."
+    assert resumed.last_prompt_metadata["resume_status"] == "no-checkpoint"
+    assert "Task checkpoint:" not in resumed.model_client.prompts[-1]
+
+
+def test_freshness_mismatch_creates_checkpoint_before_model_completion(tmp_path):
+    file_path = tmp_path / "runtime.py"
+    file_path.write_text("alpha\n", encoding="utf-8")
+    agent = build_agent(tmp_path, ["<final>Resumed.</final>"])
+    agent.memory.set_file_summary("runtime.py", "runtime.py: alpha")
+    freshness = agent.memory.to_dict()["file_summaries"]["runtime.py"]["freshness"]
+    agent.session["checkpoints"] = {
+        "current_id": "ckpt_freshness",
+        "items": {
+            "ckpt_freshness": {
+                "checkpoint_id": "ckpt_freshness",
+                "parent_checkpoint_id": "",
+                "schema_version": "phase1-v1",
+                "created_at": "2026-04-14T09:00:00+00:00",
+                "current_goal": "Handle freshness mismatch",
+                "completed": [],
+                "excluded": [],
+                "current_blocker": "",
+                "next_step": "Re-read runtime.py",
+                "key_files": [{"path": "runtime.py", "freshness": freshness}],
+                "freshness": {"runtime.py": freshness},
+                "summary": "runtime.py changed",
+                "runtime_identity": {"workspace_fingerprint": agent.workspace.fingerprint()},
+            }
+        },
+    }
+    agent.session_store.save(agent.session)
+    file_path.write_text("beta\n", encoding="utf-8")
+
+    assert agent.ask("Continue the task") == "Resumed."
+
+    trace_events = [
+        json.loads(line)
+        for line in agent.run_store.trace_path(agent.current_task_state).read_text(encoding="utf-8").splitlines()
+    ]
+    checkpoint_events = [event for event in trace_events if event["event"] == "checkpoint_created"]
+
+    assert checkpoint_events
+    assert checkpoint_events[0]["trigger"] == "freshness_mismatch"
+
+
+def test_runtime_identity_persists_key_execution_metadata(tmp_path):
+    workspace = build_workspace(tmp_path)
+    store = SessionStore(tmp_path / ".page" / "sessions")
+    agent = Page(
+        model_client=FakeModelClient(["<final>Done.</final>"]),
+        workspace=workspace,
+        session_store=store,
+        approval_policy="never",
+        max_steps=9,
+        max_new_tokens=1024,
+        feature_flags={"memory": True, "relevant_memory": False},
+    )
+
+    runtime_identity = agent.session["runtime_identity"]
+
+    assert runtime_identity["session_id"] == agent.session["id"]
+    assert runtime_identity["cwd"] == str(tmp_path)
+    assert runtime_identity["approval_policy"] == "never"
+    assert runtime_identity["read_only"] is False
+    assert runtime_identity["max_steps"] == 9
+    assert runtime_identity["max_new_tokens"] == 1024
+    assert runtime_identity["feature_flags"]["memory"] is True
+    assert runtime_identity["feature_flags"]["relevant_memory"] is False
+    assert runtime_identity["shell_env_allowlist"] == list(agent.shell_env_allowlist)
+
+
+def test_resume_records_runtime_identity_mismatch_fields_in_metadata_and_trace(tmp_path):
+    agent = build_agent(tmp_path, ["<final>checkpoint ready.</final>"])
+    agent.session["checkpoints"] = {
+        "current_id": "ckpt_identity",
+        "items": {
+            "ckpt_identity": {
+                "checkpoint_id": "ckpt_identity",
+                "parent_checkpoint_id": "",
+                "schema_version": "phase1-v1",
+                "created_at": "2026-04-14T09:00:00+00:00",
+                "current_goal": "Resume with a different runtime identity",
+                "completed": [],
+                "excluded": [],
+                "current_blocker": "",
+                "next_step": "Rebuild runtime identity",
+                "key_files": [],
+                "freshness": {},
+                "summary": "identity changed",
+                "runtime_identity": {
+                    "workspace_fingerprint": agent.workspace.fingerprint(),
+                    "approval_policy": "auto",
+                    "read_only": False,
+                    "max_steps": 6,
+                    "max_new_tokens": 512,
+                    "model": "old-model",
+                    "model_client": "FakeModelClient",
+                    "feature_flags": {"memory": True, "relevant_memory": True},
+                    "shell_env_allowlist": ["PATH"],
+                    "session_id": agent.session["id"],
+                    "cwd": str(tmp_path),
+                },
+            }
+        },
+    }
+    agent.session_store.save(agent.session)
+
+    resumed = Page.from_session(
+        model_client=FakeModelClient(["<final>Resumed.</final>"]),
+        workspace=build_workspace(tmp_path),
+        session_store=agent.session_store,
+        session_id=agent.session["id"],
+        approval_policy="never",
+        max_steps=9,
+        max_new_tokens=1024,
+        feature_flags={"memory": True, "relevant_memory": False},
+    )
+
+    resumed.ask("Continue the task")
+
+    assert resumed.last_prompt_metadata["resume_status"] == "workspace-mismatch"
+    assert resumed.last_prompt_metadata["runtime_identity_mismatch_fields"] == [
+        "approval_policy",
+        "feature_flags",
+        "max_new_tokens",
+        "max_steps",
+        "model",
+        "shell_env_allowlist",
+    ]
+
+    trace_events = [
+        json.loads(line)
+        for line in resumed.run_store.trace_path(resumed.current_task_state).read_text(encoding="utf-8").splitlines()
+    ]
+    mismatch_events = [event for event in trace_events if event["event"] == "runtime_identity_mismatch"]
+    assert mismatch_events
+    assert mismatch_events[0]["fields"] == [
+        "approval_policy",
+        "feature_flags",
+        "max_new_tokens",
+        "max_steps",
+        "model",
+        "shell_env_allowlist",
+    ]
````

## `tests/fault_injection/test_recovery_experiment.py` · 新增

[查看文件](../../tests/fault_injection/test_recovery_experiment.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/fault_injection/test_recovery_experiment.py
@@ -0,0 +1,19 @@
+from page.evaluation.recovery_experiment import run_recovery_experiment
+
+
+def test_recovery_experiment_compares_blind_and_guarded_modes(tmp_path):
+    artifact = run_recovery_experiment(
+        artifact_path=tmp_path / "recovery.json",
+        repetitions=1,
+    )
+
+    assert artifact["task_runs"] == 6
+    assert artifact["variants"]["guarded_resume"]["verifier_pass_rate"] == 1.0
+    assert artifact["variants"]["guarded_resume"]["skipped_duplicate_actions"] == 2
+    assert artifact["variants"]["guarded_resume"]["journal_execution_count"] < artifact["variants"]["blind_resume"]["journal_execution_count"]
+    stale_row = next(
+        row
+        for row in artifact["rows"]
+        if row["variant"] == "guarded_resume" and row["task_id"] == "stale_file_drift"
+    )
+    assert stale_row["stale_summary_invalidations"] >= 1
````

## `tests/integration/test_agent_loop.py` · 新增

[查看文件](../../tests/integration/test_agent_loop.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/integration/test_agent_loop.py
@@ -0,0 +1,37 @@
+from page import FakeModelClient, Page, SessionStore, WorkspaceContext
+from page.core.agent_loop import AgentLoop
+
+
+def build_agent(tmp_path, outputs):
+    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
+    workspace = WorkspaceContext.build(tmp_path)
+    store = SessionStore(tmp_path / ".page" / "sessions")
+    return Page(
+        model_client=FakeModelClient(outputs),
+        workspace=workspace,
+        session_store=store,
+        approval_policy="auto",
+    )
+
+
+def test_agent_loop_runs_same_control_flow_as_pico_ask(tmp_path):
+    (tmp_path / "hello.txt").write_text("alpha\n", encoding="utf-8")
+    agent = build_agent(
+        tmp_path,
+        [
+            '<tool>{"name":"read_file","args":{"path":"hello.txt","start":1,"end":1}}</tool>',
+            "<final>Done.</final>",
+        ],
+    )
+
+    answer = AgentLoop(agent).run("Inspect hello.txt")
+
+    assert answer == "Done."
+    assert agent.current_task_state.status == "completed"
+    assert agent.run_store.report_path(agent.current_task_state.run_id).exists()
+
+
+def test_pico_ask_delegates_to_agent_loop(tmp_path):
+    agent = build_agent(tmp_path, ["<final>Facade works.</final>"])
+
+    assert agent.ask("Use facade") == "Facade works."
````

## `tests/integration/test_allowed_tools.py` · 新增

[查看文件](../../tests/integration/test_allowed_tools.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/integration/test_allowed_tools.py
@@ -0,0 +1,108 @@
+import json
+
+import pytest
+
+from page import FakeModelClient, Page, SessionStore, WorkspaceContext
+from page.evaluation.evaluator import BenchmarkEvaluator, validate_benchmark
+
+
+def build_agent(tmp_path, allowed_tools=None):
+    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
+    workspace = WorkspaceContext.build(tmp_path)
+    store = SessionStore(tmp_path / ".page" / "sessions")
+    return Page(
+        model_client=FakeModelClient(["<final>Done.</final>"]),
+        workspace=workspace,
+        session_store=store,
+        approval_policy="auto",
+        allowed_tools=allowed_tools,
+    )
+
+
+def test_allowed_tools_filter_prompt_and_reject_direct_execution(tmp_path):
+    agent = build_agent(tmp_path, allowed_tools=["read_file"])
+
+    prompt = agent.prompt("Read the README")
+
+    assert "- read_file(" in prompt
+    assert "- run_shell(" not in prompt
+    assert agent.run_tool("run_shell", {"command": "echo hi", "timeout": 20}) == "error: tool 'run_shell' is not allowed in this run"
+
+
+def test_allowed_tools_reject_unknown_tool_at_construction(tmp_path):
+    with pytest.raises(ValueError, match="unknown allowed tool"):
+        build_agent(tmp_path, allowed_tools=["read_file", "missing_tool"])
+
+
+def test_validate_benchmark_rejects_unknown_allowed_tool(tmp_path):
+    fixture = tmp_path / "bench_repo_readme"
+    fixture.mkdir()
+    (fixture / "README.md").write_text("demo\n", encoding="utf-8")
+
+    benchmark = {
+        "schema_version": 1,
+        "tasks": [
+            {
+                "id": "bad_allowed_tool",
+                "prompt": "Inspect README.",
+                "fixture_repo": "bench_repo_readme",
+                "allowed_tools": ["read_file", "missing_tool"],
+                "step_budget": 1,
+                "expected_artifact": "README.md",
+                "verifier": "python -c 'print(1)'",
+                "category": "contract",
+            }
+        ],
+    }
+
+    with pytest.raises(ValueError, match="unknown allowed_tools entry"):
+        validate_benchmark(benchmark, repo_root=tmp_path)
+
+
+def test_benchmark_evaluator_applies_allowed_tools_to_runtime_prompt(tmp_path):
+    fixture = tmp_path / "bench_repo_readme"
+    fixture.mkdir()
+    (fixture / "README.md").write_text("demo\n", encoding="utf-8")
+    benchmark_dir = tmp_path / "benchmarks"
+    benchmark_dir.mkdir()
+    benchmark_path = benchmark_dir / "benchmark.json"
+    benchmark_path.write_text(
+        json.dumps(
+            {
+                "schema_version": 1,
+                "tasks": [
+                    {
+                        "id": "prompt_allowlist",
+                        "prompt": "Inspect README.",
+                        "fixture_repo": "bench_repo_readme",
+                        "allowed_tools": ["read_file"],
+                        "step_budget": 1,
+                        "expected_artifact": "README.md",
+                        "verifier": "python -c 'import pathlib; assert pathlib.Path(\"README.md\").exists()'",
+                        "category": "contract",
+                    }
+                ],
+            }
+        ),
+        encoding="utf-8",
+    )
+
+    captured_clients = []
+
+    class CaptureModelClient(FakeModelClient):
+        def __init__(self):
+            super().__init__(["<final>Done.</final>"])
+            captured_clients.append(self)
+
+    evaluator = BenchmarkEvaluator(
+        benchmark_path=benchmark_path,
+        artifact_path=tmp_path / "artifact.json",
+        workspace_root=tmp_path / "workspaces",
+        model_client_factory=lambda task, workspace: CaptureModelClient(),
+    )
+
+    row = evaluator.run_task(evaluator.load()["tasks"][0])
+
+    assert row["status"] == "pass"
+    assert "- read_file(" in captured_clients[0].prompts[0]
+    assert "- run_shell(" not in captured_clients[0].prompts[0]
````

## `tests/integration/test_cli.py` · 新增

[查看文件](../../tests/integration/test_cli.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/integration/test_cli.py
@@ -0,0 +1,386 @@
+import os
+import subprocess
+import sys
+from unittest.mock import patch
+
+import page as page_pkg
+from page import FakeModelClient, Page, SessionStore, WorkspaceContext, build_welcome
+
+
+def build_workspace(tmp_path):
+    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
+    return WorkspaceContext.build(tmp_path)
+
+
+def build_agent(tmp_path, outputs, **kwargs):
+    workspace = build_workspace(tmp_path)
+    store = SessionStore(tmp_path / ".page" / "sessions")
+    approval_policy = kwargs.pop("approval_policy", "auto")
+    return Page(
+        model_client=FakeModelClient(outputs),
+        workspace=workspace,
+        session_store=store,
+        approval_policy=approval_policy,
+        **kwargs,
+    )
+
+
+def test_welcome_screen_keeps_box_shape_for_long_paths(tmp_path):
+    deep = tmp_path / "very" / "long" / "path" / "for" / "the" / "pico" / "agent" / "welcome" / "screen"
+    deep.mkdir(parents=True)
+    agent = build_agent(deep, [])
+
+    welcome = build_welcome(agent, model="qwen3.5:4b", host="http://127.0.0.1:11434")
+    lines = welcome.splitlines()
+
+    assert len(lines) >= 5
+    assert len({len(line) for line in lines}) == 1
+    assert "..." in welcome
+    assert "(  o o  )" in welcome
+    assert "MINI-CODING-AGENT" not in welcome
+    assert "MINI CODING AGENT" not in welcome
+    assert "page" in welcome
+    assert "local coding agent" in welcome
+    assert "// READY" not in welcome
+    assert "SLASH" not in welcome
+    assert "READY      " not in welcome
+    assert "commands: Commands:" not in welcome
+
+
+def test_build_agent_uses_openai_provider_and_model_override(tmp_path):
+    args = type(
+        "Args",
+        (),
+        {
+            "cwd": str(tmp_path),
+            "provider": "openai",
+            "model": "override-model",
+            "base_url": None,
+            "host": "http://127.0.0.1:11434",
+            "ollama_timeout": 300,
+            "temperature": 0.2,
+            "top_p": 0.9,
+            "resume": None,
+            "approval": "ask",
+            "secret_env_names": [],
+            "max_steps": 6,
+            "max_new_tokens": 512,
+        },
+    )()
+
+    with patch.dict(
+        os.environ,
+        {
+            "OPENAI_API_BASE": "https://www.right.codes/codex/v1",
+            "OPENAI_API_KEY": "sk-test",
+            "OPENAI_MODEL": "env-model",
+        },
+        clear=False,
+    ):
+        with patch(
+            "page.cli.OllamaModelClient",
+            side_effect=AssertionError("ollama client should not be used"),
+        ), patch("page.cli.OpenAICompatibleModelClient") as mock_openai:
+            fake_client = mock_openai.return_value
+            agent = page_pkg.build_agent(args)
+
+    mock_openai.assert_called_once()
+    assert mock_openai.call_args.kwargs["model"] == "override-model"
+    assert mock_openai.call_args.kwargs["base_url"] == "https://www.right.codes/codex/v1"
+    assert mock_openai.call_args.kwargs["api_key"] == "sk-test"
+    assert agent.model_client is fake_client
+
+
+def test_build_agent_uses_right_codes_shared_key_for_openai_provider(tmp_path):
+    args = type(
+        "Args",
+        (),
+        {
+            "cwd": str(tmp_path),
+            "provider": "openai",
+            "model": None,
+            "base_url": None,
+            "host": "http://127.0.0.1:11434",
+            "ollama_timeout": 300,
+            "openai_timeout": 300,
+            "temperature": 0.2,
+            "top_p": 0.9,
+            "resume": None,
+            "approval": "ask",
+            "secret_env_names": [],
+            "max_steps": 6,
+            "max_new_tokens": 512,
+        },
+    )()
+
+    with patch.dict(os.environ, {"PAGE_RIGHT_CODES_API_KEY": "sk-right-codes"}, clear=True):
+        with patch(
+            "page.cli.OllamaModelClient",
+            side_effect=AssertionError("ollama client should not be used"),
+        ), patch("page.cli.OpenAICompatibleModelClient") as mock_openai:
+            fake_client = mock_openai.return_value
+            agent = page_pkg.build_agent(args)
+
+    mock_openai.assert_called_once()
+    assert mock_openai.call_args.kwargs["api_key"] == "sk-right-codes"
+    assert agent.model_client is fake_client
+
+
+def test_build_arg_parser_leaves_provider_unset_for_runtime_resolution(tmp_path):
+    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path)])
+
+    assert args.provider is None
+
+
+def test_build_arg_parser_accepts_anthropic_provider(tmp_path):
+    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--provider", "anthropic"])
+
+    assert args.provider == "anthropic"
+
+
+def test_build_arg_parser_accepts_deepseek_provider(tmp_path):
+    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--provider", "deepseek"])
+
+    assert args.provider == "deepseek"
+
+
+def test_build_agent_uses_project_env_provider_when_cli_omitted(tmp_path):
+    (tmp_path / ".env").write_text(
+        "\n".join(
+            [
+                "PAGE_PROVIDER=openai",
+                "PAGE_OPENAI_API_BASE=https://www.right.codes/codex/v1",
+                "PAGE_OPENAI_API_KEY=sk-project-openai",
+                "PAGE_OPENAI_MODEL=gpt-5.4",
+                "PAGE_DEEPSEEK_API_KEY=sk-project-deepseek",
+            ]
+        )
+        + "\n",
+        encoding="utf-8",
+    )
+    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path)])
+
+    with patch.dict(os.environ, {}, clear=True):
+        with patch(
+            "page.cli.OllamaModelClient",
+            side_effect=AssertionError("ollama client should not be used"),
+        ), patch(
+            "page.cli.AnthropicCompatibleModelClient",
+            side_effect=AssertionError("deepseek client should not be used"),
+        ), patch("page.cli.OpenAICompatibleModelClient") as mock_openai:
+            fake_client = mock_openai.return_value
+            agent = page_pkg.build_agent(args)
+
+    mock_openai.assert_called_once()
+    assert mock_openai.call_args.kwargs["model"] == "gpt-5.4"
+    assert mock_openai.call_args.kwargs["base_url"] == "https://www.right.codes/codex/v1"
+    assert mock_openai.call_args.kwargs["api_key"] == "sk-project-openai"
+    assert agent.model_client is fake_client
+
+
+def test_build_agent_prefers_cli_provider_over_project_env_provider(tmp_path):
+    (tmp_path / ".env").write_text(
+        "\n".join(
+            [
+                "PAGE_PROVIDER=openai",
+                "PAGE_OPENAI_API_KEY=sk-project-openai",
+                "PAGE_DEEPSEEK_API_BASE=https://api.deepseek.com/anthropic",
+                "PAGE_DEEPSEEK_API_KEY=sk-project-deepseek",
+                "PAGE_DEEPSEEK_MODEL=deepseek-v4-pro",
+            ]
+        )
+        + "\n",
+        encoding="utf-8",
+    )
+    args = page_pkg.build_arg_parser().parse_args(
+        ["--cwd", str(tmp_path), "--provider", "deepseek"]
+    )
+
+    with patch.dict(os.environ, {}, clear=True):
+        with patch(
+            "page.cli.OllamaModelClient",
+            side_effect=AssertionError("ollama client should not be used"),
+        ), patch(
+            "page.cli.OpenAICompatibleModelClient",
+            side_effect=AssertionError("openai client should not be used"),
+        ), patch("page.cli.AnthropicCompatibleModelClient") as mock_anthropic:
+            fake_client = mock_anthropic.return_value
+            agent = page_pkg.build_agent(args)
+
+    mock_anthropic.assert_called_once()
+    assert mock_anthropic.call_args.kwargs["model"] == "deepseek-v4-pro"
+    assert mock_anthropic.call_args.kwargs["base_url"] == "https://api.deepseek.com/anthropic"
+    assert mock_anthropic.call_args.kwargs["api_key"] == "sk-project-deepseek"
+    assert agent.model_client is fake_client
+
+
+def test_build_agent_uses_anthropic_provider_and_openai_key_fallback(tmp_path):
+    args = type(
+        "Args",
+        (),
+        {
+            "cwd": str(tmp_path),
+            "provider": "anthropic",
+            "model": "claude-sonnet-4-5-20250929",
+            "base_url": None,
+            "host": "http://127.0.0.1:11434",
+            "ollama_timeout": 300,
+            "openai_timeout": 300,
+            "temperature": 0.2,
+            "top_p": 0.9,
+            "resume": None,
+            "approval": "ask",
+            "secret_env_names": [],
+            "max_steps": 6,
+            "max_new_tokens": 512,
+        },
+    )()
+
+    with patch.dict(
+        os.environ,
+        {
+            "OPENAI_API_KEY": "sk-openai-fallback",
+        },
+        clear=True,
+    ):
+        with patch(
+            "page.cli.OllamaModelClient",
+            side_effect=AssertionError("ollama client should not be used"),
+        ), patch(
+            "page.cli.OpenAICompatibleModelClient",
+            side_effect=AssertionError("openai client should not be used"),
+        ), patch("page.cli.AnthropicCompatibleModelClient") as mock_anthropic:
+            fake_client = mock_anthropic.return_value
+            agent = page_pkg.build_agent(args)
+
+    mock_anthropic.assert_called_once()
+    assert mock_anthropic.call_args.kwargs["model"] == "claude-sonnet-4-5-20250929"
+    assert mock_anthropic.call_args.kwargs["base_url"] == "https://www.right.codes/claude/v1"
+    assert mock_anthropic.call_args.kwargs["api_key"] == "sk-openai-fallback"
+    assert agent.model_client is fake_client
+
+
+def test_build_agent_uses_anthropic_default_model_when_env_is_missing(tmp_path):
+    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--provider", "anthropic"])
+
+    with patch.dict(
+        os.environ,
+        {},
+        clear=False,
+    ):
+        os.environ.pop("ANTHROPIC_MODEL", None)
+        with patch("page.cli.AnthropicCompatibleModelClient") as mock_anthropic:
+            page_pkg.build_agent(args)
+
+    assert mock_anthropic.call_args.kwargs["model"] == "claude-sonnet-4-6"
+
+
+def test_build_agent_uses_deepseek_provider_and_env_configuration(tmp_path):
+    (tmp_path / ".env").write_text(
+        "\n".join(
+            [
+                "PAGE_DEEPSEEK_API_BASE=https://api.deepseek.com/anthropic",
+                "PAGE_DEEPSEEK_API_KEY=sk-project-deepseek",
+                "PAGE_DEEPSEEK_MODEL=deepseek-v4-pro",
+            ]
+        )
+        + "\n",
+        encoding="utf-8",
+    )
+    args = type(
+        "Args",
+        (),
+        {
+            "cwd": str(tmp_path),
+            "provider": "deepseek",
+            "model": None,
+            "base_url": None,
+            "host": "http://127.0.0.1:11434",
+            "ollama_timeout": 300,
+            "openai_timeout": 300,
+            "temperature": 0.2,
+            "top_p": 0.9,
+            "resume": None,
+            "approval": "ask",
+            "secret_env_names": [],
+            "max_steps": 6,
+            "max_new_tokens": 512,
+        },
+    )()
+
+    with patch.dict(
+        os.environ,
+        {
+            "DEEPSEEK_API_BASE": "https://legacy.deepseek.example/anthropic",
+            "DEEPSEEK_API_KEY": "sk-legacy-deepseek",
+            "DEEPSEEK_MODEL": "legacy-deepseek-model",
+            "ANTHROPIC_API_KEY": "sk-anthropic",
+            "OPENAI_API_KEY": "sk-openai",
+        },
+        clear=True,
+    ):
+        with patch(
+            "page.cli.OllamaModelClient",
+            side_effect=AssertionError("ollama client should not be used"),
+        ), patch(
+            "page.cli.OpenAICompatibleModelClient",
+            side_effect=AssertionError("openai client should not be used"),
+        ), patch("page.cli.AnthropicCompatibleModelClient") as mock_anthropic:
+            fake_client = mock_anthropic.return_value
+            agent = page_pkg.build_agent(args)
+
+    mock_anthropic.assert_called_once()
+    assert mock_anthropic.call_args.kwargs["model"] == "deepseek-v4-pro"
+    assert mock_anthropic.call_args.kwargs["base_url"] == "https://api.deepseek.com/anthropic"
+    assert mock_anthropic.call_args.kwargs["api_key"] == "sk-project-deepseek"
+    assert agent.model_client is fake_client
+
+
+def test_build_agent_uses_deepseek_default_model_when_env_is_missing(tmp_path):
+    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--provider", "deepseek"])
+
+    with patch.dict(os.environ, {"DEEPSEEK_API_KEY": "sk-deepseek"}, clear=True):
+        with patch("page.cli.AnthropicCompatibleModelClient") as mock_anthropic:
+            page_pkg.build_agent(args)
+
+    assert mock_anthropic.call_args.kwargs["model"] == "deepseek-v4-pro"
+    assert mock_anthropic.call_args.kwargs["base_url"] == "https://api.deepseek.com/anthropic"
+
+
+def test_build_agent_uses_deepseek_provider_by_default(tmp_path):
+    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path)])
+
+    with patch.dict(
+        os.environ,
+        {
+            "DEEPSEEK_API_BASE": "https://api.deepseek.com/anthropic",
+            "DEEPSEEK_API_KEY": "sk-test",
+        },
+        clear=False,
+    ):
+        with patch(
+            "page.cli.OllamaModelClient",
+            side_effect=AssertionError("ollama client should not be used"),
+        ), patch(
+            "page.cli.OpenAICompatibleModelClient",
+            side_effect=AssertionError("openai client should not be used"),
+        ), patch("page.cli.AnthropicCompatibleModelClient") as mock_anthropic:
+            fake_client = mock_anthropic.return_value
+            agent = page_pkg.build_agent(args)
+
+    mock_anthropic.assert_called_once()
+    assert mock_anthropic.call_args.kwargs["model"] == "deepseek-v4-pro"
+    assert mock_anthropic.call_args.kwargs["base_url"] == "https://api.deepseek.com/anthropic"
+    assert mock_anthropic.call_args.kwargs["api_key"] == "sk-test"
+    assert agent.model_client is fake_client
+
+
+def test_module_execution_help_works():
+    result = subprocess.run(
+        [sys.executable, "-m", "page", "--help"],
+        capture_output=True,
+        text=True,
+    )
+
+    assert result.returncode == 0
+    assert "usage:" in result.stdout.lower()
````

## `tests/integration/test_cli_progress.py` · 新增

[查看文件](../../tests/integration/test_cli_progress.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/integration/test_cli_progress.py
@@ -0,0 +1,42 @@
+import io
+import time
+
+from page.cli import _Spinner, _ask_with_progress
+
+
+class _TerminalBuffer(io.StringIO):
+    def isatty(self):
+        return True
+
+
+def test_spinner_animates_and_clears_the_status_line():
+    stream = _TerminalBuffer()
+
+    with _Spinner("Working", stream=stream, interval=0.001):
+        time.sleep(0.006)
+
+    output = stream.getvalue()
+    assert "Working" in output
+    assert output.count("\r") >= 2
+    assert output.endswith("\r\033[2K")
+
+
+def test_ask_with_progress_returns_the_agent_response(monkeypatch):
+    events = []
+
+    class FakeSpinner:
+        def __enter__(self):
+            events.append("start")
+
+        def __exit__(self, exc_type, exc, traceback):
+            events.append("stop")
+
+    class FakeAgent:
+        def ask(self, prompt):
+            events.append(prompt)
+            return "done"
+
+    monkeypatch.setattr("page.cli._Spinner", FakeSpinner)
+
+    assert _ask_with_progress(FakeAgent(), "inspect") == "done"
+    assert events == ["start", "inspect", "stop"]
````

## `tests/integration/test_native_tool_calling.py` · 新增

[查看文件](../../tests/integration/test_native_tool_calling.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/integration/test_native_tool_calling.py
@@ -0,0 +1,275 @@
+import json
+from unittest.mock import patch
+
+import pytest
+
+from page import FakeModelClient, Page, SessionStore, WorkspaceContext
+from page.core.providers.clients import AnthropicCompatibleModelClient, OpenAICompatibleModelClient
+from page.core.providers.tool_calling import ModelResponse, ToolCall, openai_tool_calls
+from page.evaluation.evaluator import BenchmarkEvaluator
+
+
+TOOL_DEFINITIONS = [
+    {
+        "name": "read_file",
+        "description": "Read a file.",
+        "input_schema": {
+            "type": "object",
+            "properties": {"path": {"type": "string"}},
+            "required": ["path"],
+            "additionalProperties": False,
+        },
+    }
+]
+
+
+def test_native_agent_executes_tool_and_returns_plain_text(tmp_path):
+    (tmp_path / "README.md").write_text("native\n", encoding="utf-8")
+    client = FakeModelClient(
+        [
+            ModelResponse(
+                tool_calls=[ToolCall("call_1", "read_file", {"path": "README.md"})],
+                continuation={"response_id": "resp_1"},
+            ),
+            ModelResponse(text="The file contains native."),
+        ]
+    )
+    agent = Page(
+        model_client=client,
+        workspace=WorkspaceContext.build(tmp_path),
+        session_store=SessionStore(tmp_path / ".page" / "sessions"),
+        approval_policy="auto",
+        tool_protocol="native",
+    )
+
+    answer = agent.ask("Read README.md")
+
+    assert answer == "The file contains native."
+    tool_event = next(item for item in agent.session["history"] if item["role"] == "tool")
+    assert tool_event["call_id"] == "call_1"
+    assert agent.session["native_tool_state"] == {}
+    assert "structurally supplied tools" in client.prompts[0]
+
+
+def test_native_multiple_calls_are_retried_without_partial_execution(tmp_path):
+    (tmp_path / "README.md").write_text("native\n", encoding="utf-8")
+    client = FakeModelClient(
+        [
+            ModelResponse(
+                tool_calls=[
+                    ToolCall("call_1", "read_file", {"path": "README.md"}),
+                    ToolCall("call_2", "list_files", {}),
+                ]
+            ),
+            ModelResponse(text="Stopped parallel execution safely."),
+        ]
+    )
+    agent = Page(
+        client,
+        WorkspaceContext.build(tmp_path),
+        SessionStore(tmp_path / ".page" / "sessions"),
+        tool_protocol="native",
+    )
+
+    assert agent.ask("Try two calls") == "Stopped parallel execution safely."
+    assert not any(item["role"] == "tool" for item in agent.session["history"])
+    assert "parallel tool calls are not supported" in agent.session["history"][1]["content"]
+
+
+def test_native_unknown_tool_still_uses_tool_executor_guard(tmp_path):
+    client = FakeModelClient(
+        [
+            ModelResponse(tool_calls=[ToolCall("call_1", "delete_everything", {})]),
+            ModelResponse(text="The unknown tool was rejected."),
+        ]
+    )
+    agent = Page(
+        client,
+        WorkspaceContext.build(tmp_path),
+        SessionStore(tmp_path / ".page" / "sessions"),
+        tool_protocol="native",
+    )
+
+    assert agent.ask("Use an unknown tool") == "The unknown tool was rejected."
+    tool_event = next(item for item in agent.session["history"] if item["role"] == "tool")
+    assert tool_event["metadata"]["tool_error_code"] == "unknown_tool"
+
+
+def test_native_openai_arguments_reject_malformed_json():
+    with pytest.raises(ValueError, match="malformed JSON"):
+        openai_tool_calls(
+            {
+                "output": [
+                    {
+                        "type": "function_call",
+                        "call_id": "call_1",
+                        "name": "read_file",
+                        "arguments": "{bad",
+                    }
+                ]
+            }
+        )
+
+
+def test_openai_native_tool_call_and_observation_payloads():
+    captured = []
+    responses = [
+        {
+            "id": "resp_1",
+            "output": [
+                {
+                    "type": "function_call",
+                    "call_id": "call_1",
+                    "name": "read_file",
+                    "arguments": json.dumps({"path": "README.md"}),
+                }
+            ],
+        },
+        {"id": "resp_2", "output_text": "done"},
+    ]
+
+    class FakeResponse:
+        headers = {"Content-Type": "application/json"}
+
+        def __init__(self, payload):
+            self.payload = payload
+
+        def __enter__(self):
+            return self
+
+        def __exit__(self, exc_type, exc, tb):
+            return False
+
+        def read(self):
+            return json.dumps(self.payload).encode("utf-8")
+
+    def fake_urlopen(request, timeout):
+        captured.append(json.loads(request.data.decode("utf-8")))
+        return FakeResponse(responses.pop(0))
+
+    client = OpenAICompatibleModelClient("gpt-test", "https://api.openai.com/v1", "key", 0, 30)
+    with patch("urllib.request.urlopen", fake_urlopen):
+        first = client.complete("prompt", 50, tools=TOOL_DEFINITIONS)
+        second = client.complete(
+            "ignored continuation prompt",
+            50,
+            tools=TOOL_DEFINITIONS,
+            observations=[{"call_id": "call_1", "name": "read_file", "content": "native", "is_error": False}],
+            continuation=first.continuation,
+        )
+
+    assert first.tool_calls[0].arguments == {"path": "README.md"}
+    assert captured[0]["tools"][0]["type"] == "function"
+    assert captured[1]["previous_response_id"] == "resp_1"
+    assert captured[1]["input"] == [
+        {"type": "function_call_output", "call_id": "call_1", "output": "native"}
+    ]
+    assert second.text == "done"
+
+
+def test_anthropic_native_tool_call_and_observation_payloads():
+    captured = []
+    responses = [
+        {
+            "content": [
+                {"type": "tool_use", "id": "toolu_1", "name": "read_file", "input": {"path": "README.md"}}
+            ]
+        },
+        {"content": [{"type": "text", "text": "done"}]},
+    ]
+
+    class FakeResponse:
+        def __init__(self, payload):
+            self.payload = payload
+
+        def __enter__(self):
+            return self
+
+        def __exit__(self, exc_type, exc, tb):
+            return False
+
+        def read(self):
+            return json.dumps(self.payload).encode("utf-8")
+
+    def fake_urlopen(request, timeout):
+        captured.append(json.loads(request.data.decode("utf-8")))
+        return FakeResponse(responses.pop(0))
+
+    client = AnthropicCompatibleModelClient("claude-test", "https://api.anthropic.com/v1", "key", 0, 30)
+    with patch("urllib.request.urlopen", fake_urlopen):
+        first = client.complete("prompt", 50, tools=TOOL_DEFINITIONS)
+        second = client.complete(
+            "ignored continuation prompt",
+            50,
+            tools=TOOL_DEFINITIONS,
+            observations=[{"call_id": "toolu_1", "name": "read_file", "content": "native", "is_error": False}],
+            continuation=first.continuation,
+        )
+
+    assert first.tool_calls[0].name == "read_file"
+    assert captured[0]["tools"][0]["input_schema"]["type"] == "object"
+    assert captured[1]["messages"][-1]["content"][0] == {
+        "type": "tool_result",
+        "tool_use_id": "toolu_1",
+        "content": "native",
+        "is_error": False,
+    }
+    assert second.text == "done"
+
+
+def test_checkpoint_identity_detects_tool_protocol_change(tmp_path):
+    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
+    workspace = WorkspaceContext.build(tmp_path)
+    store = SessionStore(tmp_path / ".page" / "sessions")
+    first = Page(FakeModelClient(["<final>done</final>"]), workspace, store, tool_protocol="text")
+    first.ask("finish")
+
+    resumed = Page.from_session(
+        FakeModelClient([]),
+        workspace,
+        store,
+        first.session["id"],
+        tool_protocol="native",
+    )
+
+    assert resumed.resume_state["status"] == "workspace-mismatch"
+    assert "tool_protocol" in resumed.resume_state["runtime_identity_mismatch_fields"]
+
+
+def test_evaluator_filters_tasks_repeats_and_records_protocol(tmp_path):
+    artifact = tmp_path / "benchmark.json"
+    evaluator = BenchmarkEvaluator(
+        benchmark_path="benchmarks/coding_tasks.json",
+        artifact_path=artifact,
+        workspace_root=tmp_path / "workspaces",
+        task_ids=["readme_intro_locked"],
+        repetitions=2,
+        tool_protocol="text",
+        max_total_runs=2,
+    )
+
+    payload = evaluator.run()
+
+    assert payload["benchmark"]["task_count"] == 1
+    assert payload["benchmark"]["run_count"] == 2
+    assert payload["reproducibility"]["tool_protocol"] == "text"
+    assert [row["repetition"] for row in payload["rows"]] == [1, 2]
+    assert all(row["tool_signature"] for row in payload["rows"])
+
+
+def test_evaluator_enforces_total_run_cap(tmp_path):
+    evaluator = BenchmarkEvaluator(
+        benchmark_path="benchmarks/coding_tasks.json",
+        artifact_path=tmp_path / "benchmark.json",
+        workspace_root=tmp_path / "workspaces",
+        task_ids=["readme_intro_locked"],
+        repetitions=2,
+        max_total_runs=1,
+    )
+
+    try:
+        evaluator.run()
+    except ValueError as exc:
+        assert "exceeds max_total_runs=1" in str(exc)
+    else:
+        raise AssertionError("expected max_total_runs guard to fail")
````

## `tests/integration/test_run_store.py` · 新增

[查看文件](../../tests/integration/test_run_store.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/integration/test_run_store.py
@@ -0,0 +1,221 @@
+import json
+
+import pytest
+
+from page import FakeModelClient, Page, SessionStore, WorkspaceContext
+from page.core.observability.run_store import RunStore
+from page.core.providers.clients import AnthropicCompatibleModelClient
+from page.core.task_state import STOP_REASON_FINAL_ANSWER_RETURNED, TaskState
+
+
+def build_workspace(tmp_path):
+    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
+    return WorkspaceContext.build(tmp_path)
+
+
+def build_agent(tmp_path, outputs, **kwargs):
+    workspace = build_workspace(tmp_path)
+    store = SessionStore(tmp_path / ".page" / "sessions")
+    approval_policy = kwargs.pop("approval_policy", "auto")
+    return Page(
+        model_client=FakeModelClient(outputs),
+        workspace=workspace,
+        session_store=store,
+        approval_policy=approval_policy,
+        **kwargs,
+    )
+
+
+def test_run_store_creates_run_directory_and_state_file(tmp_path):
+    store = RunStore(tmp_path / ".page" / "runs")
+    state = TaskState.create(run_id="run_001", task_id="task_001", user_request="Inspect the repo.")
+
+    run_dir = store.start_run(state)
+
+    assert run_dir == store.run_dir(state.run_id)
+    assert run_dir.exists()
+    persisted = json.loads((run_dir / "task_state.json").read_text(encoding="utf-8"))
+    assert persisted["task_id"] == "task_001"
+    assert persisted["run_id"] == "run_001"
+    assert persisted["user_request"] == "Inspect the repo."
+
+
+def test_run_store_appends_trace_jsonl(tmp_path):
+    store = RunStore(tmp_path / ".page" / "runs")
+    state = TaskState.create(run_id="run_002", task_id="task_002", user_request="Trace the run.")
+    store.start_run(state)
+
+    store.append_trace(state, {"event": "run_started", "created_at": "2026-04-07T00:00:00+00:00"})
+    store.append_trace(
+        state.run_id,
+        {
+            "event": "prompt_built",
+            "created_at": "2026-04-07T00:00:01+00:00",
+            "prompt_metadata": {"prompt_chars": 128, "secret_env_count": 1},
+        },
+    )
+    store.append_trace(state.run_id, {"event": "run_finished", "created_at": "2026-04-07T00:00:02+00:00"})
+
+    lines = (store.trace_path(state.run_id)).read_text(encoding="utf-8").splitlines()
+    assert len(lines) == 3
+    assert json.loads(lines[0])["event"] == "run_started"
+    assert json.loads(lines[1])["event"] == "prompt_built"
+    assert json.loads(lines[2])["event"] == "run_finished"
+
+
+def test_run_store_writes_report_json(tmp_path):
+    store = RunStore(tmp_path / ".page" / "runs")
+    state = TaskState.create(run_id="run_003", task_id="task_003", user_request="Report the run.")
+    store.start_run(state)
+    state.finish_success("Done.")
+
+    store.write_task_state(state)
+    store.write_report(state, {"task_state": state.to_dict(), "stop_reason": state.stop_reason})
+
+    report = json.loads(store.report_path(state.run_id).read_text(encoding="utf-8"))
+    assert report["stop_reason"] == STOP_REASON_FINAL_ANSWER_RETURNED
+    assert report["task_state"]["final_answer"] == "Done."
+
+
+def test_run_store_tolerates_missing_final_report(tmp_path):
+    store = RunStore(tmp_path / ".page" / "runs")
+    state = TaskState.create(run_id="run_004", task_id="task_004", user_request="Crash before finalize.")
+
+    store.start_run(state)
+    store.append_trace(state, {"event": "run_started"})
+
+    assert store.trace_path(state.run_id).exists()
+    assert not store.report_path(state.run_id).exists()
+
+
+def test_successful_run_persists_run_artifacts_and_stop_reason(tmp_path):
+    (tmp_path / "hello.txt").write_text("alpha\nbeta\n", encoding="utf-8")
+    agent = build_agent(
+        tmp_path,
+        [
+            '<tool>{"name":"read_file","args":{"path":"hello.txt","start":1,"end":2}}</tool>',
+            "<final>Finished.</final>",
+        ],
+    )
+
+    assert agent.ask("Do the thing") == "Finished."
+
+    runs_root = tmp_path / ".page" / "runs"
+    run_dirs = [path for path in runs_root.iterdir() if path.is_dir()]
+    assert len(run_dirs) == 1
+
+    run_dir = run_dirs[0]
+    task_state = json.loads((run_dir / "task_state.json").read_text(encoding="utf-8"))
+    report = json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
+    trace_lines = (run_dir / "trace.jsonl").read_text(encoding="utf-8").splitlines()
+
+    assert task_state["task_id"] != task_state["run_id"]
+    assert run_dir.name == task_state["run_id"]
+    assert (run_dir / "task_state.json").exists()
+    assert (run_dir / "trace.jsonl").exists()
+    assert (run_dir / "report.json").exists()
+    assert task_state["stop_reason"] == "final_answer_returned"
+    assert task_state["final_answer"] == "Finished."
+    assert report["stop_reason"] == "final_answer_returned"
+    assert report["task_state"]["stop_reason"] == "final_answer_returned"
+    assert report["run_id"] == task_state["run_id"]
+    trace_events = [json.loads(line)["event"] for line in trace_lines]
+    assert trace_events[0] == "run_started"
+    assert trace_events[-1] == "run_finished"
+    assert trace_events.count("prompt_built") == 2
+    assert "tool_executed" in trace_events
+
+
+def test_write_file_trace_records_minimum_tool_contract_fields(tmp_path):
+    agent = build_agent(
+        tmp_path,
+        [
+            '<tool>{"name":"write_file","args":{"path":"notes.txt","content":"hello\\n"}}</tool>',
+            "<final>Done.</final>",
+        ],
+    )
+
+    assert agent.ask("Create notes.txt") == "Done."
+
+    trace_events = [
+        json.loads(line)
+        for line in agent.run_store.trace_path(agent.current_task_state).read_text(encoding="utf-8").splitlines()
+    ]
+    tool_event = [event for event in trace_events if event["event"] == "tool_executed"][-1]
+
+    assert tool_event["name"] == "write_file"
+    assert tool_event["risk_level"] == "high"
+    assert tool_event["read_only"] is False
+    assert tool_event["tool_status"] == "ok"
+    assert tool_event["affected_paths"] == ["notes.txt"]
+    assert tool_event["workspace_changed"] is True
+    assert tool_event["diff_summary"] == ["created:notes.txt"]
+
+
+@pytest.mark.parametrize("trace_detail", [False, True])
+def test_detailed_trace_shows_model_and_tool_round_trip(tmp_path, monkeypatch, trace_detail):
+    file_text = "文件内容" * 160
+    (tmp_path / "hello.txt").write_text(file_text, encoding="utf-8")
+    tool_call = '<tool>{"name":"read_file","args":{"path":"hello.txt","end":1}}</tool>'
+    replies = [json.dumps({"content": [{"type": "text", "text": text}]}) for text in (tool_call, "<final>完成</final>")]
+    requests = []
+
+    class Response:
+        status = 200
+
+        def __enter__(self):
+            return self
+
+        def __exit__(self, *args):
+            pass
+
+        def read(self):
+            return replies[len(requests) - 1].encode("utf-8")
+
+    def mock_http(request, timeout):
+        requests.append(json.loads(request.data))
+        return Response()
+
+    # 用真实 Messages 适配器验证顺序和 HTTP 结构，网络请求由测试拦截。
+    monkeypatch.setattr("urllib.request.urlopen", mock_http)
+    monkeypatch.setenv("PAGE_TEST_API_KEY", "test-credential-in-user-message")
+    agent = Page(
+        model_client=AnthropicCompatibleModelClient("fake", "https://example.test", "private-header-key", 0.2, 10),
+        workspace=build_workspace(tmp_path),
+        session_store=SessionStore(tmp_path / ".page" / "sessions"),
+        trace_detail=trace_detail,
+    )
+    question = "请读取 hello.txt\n" + "问题正文" * 90 + "\ntest-credential-in-user-message"
+    assert agent.ask(question) == "完成"
+    assert len(requests) == 2
+    trace = agent.run_store.trace_path(agent.current_task_state).read_text(encoding="utf-8")
+    assert "private-header-key" not in trace
+    assert "test-credential-in-user-message" not in trace
+    events = [json.loads(line) for line in trace.splitlines()]
+    first = {event["event"]: event for event in reversed(events)}
+    tool = first["tool_executed"]
+
+    if not trace_detail:
+        assert "prompt_rendered" not in first
+        assert "model_http_request" not in first
+        assert "model_extracted" not in first
+        assert "tool_stage" not in first
+        assert "payload" not in first["model_parsed"]
+        assert "[truncated " in tool["result"]
+        assert file_text not in tool["result"]
+        return
+
+    assert first["run_started"]["user_request"] == agent.redact_text(question)
+    rendered = first["prompt_rendered"]
+    assert rendered["tool_protocol"] == "text"
+    assert rendered["section_order"][-1] == "current_request"
+    assert rendered["prompt"] == agent.redact_text(requests[0]["messages"][0]["content"][0]["text"])
+    assert first["model_http_response"]["body"] == replies[0]
+    assert first["model_extracted"]["text"] == tool_call
+    assert first["model_parsed"]["payload"] == {"name": "read_file", "args": {"path": "hello.txt", "end": 1}}
+    assert file_text in tool["result"]
+    assert file_text in requests[1]["messages"][0]["content"][0]["text"]
+    order = [event["event"] for event in events]
+    steps = ("prompt_rendered", "model_http_request", "model_http_response", "model_extracted", "model_parsed", "tool_requested", "tool_stage", "tool_executed")
+    positions = [order.index(step) for step in steps]
+    assert positions == sorted(positions)
````

## `tests/integration/test_runtime.py` · 新增

[查看文件](../../tests/integration/test_runtime.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/integration/test_runtime.py
@@ -0,0 +1,169 @@
+from page import FakeModelClient, Page, SessionStore, WorkspaceContext
+
+
+def build_workspace(tmp_path):
+    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
+    return WorkspaceContext.build(tmp_path)
+
+
+def build_agent(tmp_path, outputs, **kwargs):
+    workspace = build_workspace(tmp_path)
+    store = SessionStore(tmp_path / ".page" / "sessions")
+    approval_policy = kwargs.pop("approval_policy", "auto")
+    return Page(
+        model_client=FakeModelClient(outputs),
+        workspace=workspace,
+        session_store=store,
+        approval_policy=approval_policy,
+        **kwargs,
+    )
+
+
+def test_agent_runs_tool_then_final(tmp_path):
+    (tmp_path / "hello.txt").write_text("alpha\nbeta\n", encoding="utf-8")
+    agent = build_agent(
+        tmp_path,
+        [
+            '<tool>{"name":"read_file","args":{"path":"hello.txt","start":1,"end":2}}</tool>',
+            "<final>Read the file successfully.</final>",
+        ],
+    )
+
+    answer = agent.ask("Inspect hello.txt")
+
+    assert answer == "Read the file successfully."
+    assert any(item["role"] == "tool" and item["name"] == "read_file" for item in agent.session["history"])
+    assert "hello.txt" in agent.session["memory"]["files"]
+
+
+def test_agent_gets_a_finalization_turn_after_using_the_tool_budget(tmp_path):
+    (tmp_path / "hello.txt").write_text("alpha\n", encoding="utf-8")
+    agent = build_agent(
+        tmp_path,
+        [
+            '<tool>{"name":"read_file","args":{"path":"hello.txt","start":1,"end":1}}</tool>',
+            "<final>The file contains alpha.</final>",
+        ],
+        max_steps=1,
+    )
+
+    answer = agent.ask("Inspect hello.txt")
+
+    assert answer == "The file contains alpha."
+    assert agent.current_task_state.status == "completed"
+    assert agent.current_task_state.tool_steps == 1
+    assert agent.current_task_state.attempts == 2
+    assert "FINALIZATION PHASE" in agent.model_client.prompts[-1]
+
+
+def test_agent_retries_after_empty_model_output(tmp_path):
+    agent = build_agent(
+        tmp_path,
+        [
+            "",
+            "<final>Recovered after retry.</final>",
+        ],
+    )
+
+    answer = agent.ask("Do the task")
+
+    assert answer == "Recovered after retry."
+    notices = [item["content"] for item in agent.session["history"] if item["role"] == "assistant"]
+    assert any("empty response" in item for item in notices)
+
+
+def test_agent_retries_after_malformed_tool_payload(tmp_path):
+    (tmp_path / "hello.txt").write_text("alpha\n", encoding="utf-8")
+    agent = build_agent(
+        tmp_path,
+        [
+            '<tool>{"name":"read_file","args":"bad"}</tool>',
+            '<tool>{"name":"read_file","args":{"path":"hello.txt","start":1,"end":1}}</tool>',
+            "<final>Recovered after malformed tool output.</final>",
+        ],
+    )
+
+    answer = agent.ask("Inspect hello.txt")
+
+    assert answer == "Recovered after malformed tool output."
+    assert any(item["role"] == "tool" and item["name"] == "read_file" for item in agent.session["history"])
+    notices = [item["content"] for item in agent.session["history"] if item["role"] == "assistant"]
+    assert any("valid <tool> call" in item for item in notices)
+
+
+def test_agent_accepts_xml_write_file_tool(tmp_path):
+    agent = build_agent(
+        tmp_path,
+        [
+            '<tool name="write_file" path="hello.py"><content>print("hi")\n</content></tool>',
+            "<final>Done.</final>",
+        ],
+    )
+
+    answer = agent.ask("Create hello.py")
+
+    assert answer == "Done."
+    assert (tmp_path / "hello.py").read_text(encoding="utf-8") == 'print("hi")\n'
+
+
+def test_retries_do_not_consume_the_whole_budget(tmp_path):
+    agent = build_agent(
+        tmp_path,
+        [
+            "",
+            "",
+            "<final>Recovered after several retries.</final>",
+        ],
+        max_steps=1,
+    )
+
+    answer = agent.ask("Do the task")
+
+    assert answer == "Recovered after several retries."
+
+
+def test_delegate_uses_child_agent(tmp_path):
+    agent = build_agent(
+        tmp_path,
+        [
+            '<tool>{"name":"delegate","args":{"task":"inspect README","max_steps":2}}</tool>',
+            "<final>Child result.</final>",
+            "<final>Parent incorporated the child result.</final>",
+        ],
+    )
+
+    answer = agent.ask("Use delegation")
+
+    assert answer == "Parent incorporated the child result."
+    tool_events = [item for item in agent.session["history"] if item["role"] == "tool"]
+    assert tool_events[0]["name"] == "delegate"
+    assert "delegate_result" in tool_events[0]["content"]
+
+
+def test_agent_records_model_cache_metadata_in_last_prompt_metadata(tmp_path):
+    class CacheAwareFakeModelClient(FakeModelClient):
+        def complete(self, prompt, max_new_tokens, **kwargs):
+            self.last_completion_metadata = {
+                "prompt_cache_supported": True,
+                "cached_tokens": 512,
+                "cache_hit": True,
+                "input_tokens": 1024,
+            }
+            return super().complete(prompt, max_new_tokens, **kwargs)
+
+    workspace = build_workspace(tmp_path)
+    store = SessionStore(tmp_path / ".page" / "sessions")
+    agent = Page(
+        model_client=CacheAwareFakeModelClient(["<final>Done.</final>"]),
+        workspace=workspace,
+        session_store=store,
+        approval_policy="auto",
+    )
+
+    assert agent.ask("Cache aware run") == "Done."
+
+    assert agent.last_prompt_metadata["prompt_cache_supported"] is True
+    assert agent.last_prompt_metadata["cached_tokens"] == 512
+    assert agent.last_prompt_metadata["cache_hit"] is True
+    assert agent.last_prompt_metadata["prefix_hash"]
+    assert agent.last_prompt_metadata["prompt_cache_key"] == agent.last_prompt_metadata["prefix_hash"]
````

## `tests/integration/test_tool_executor.py` · 新增

[查看文件](../../tests/integration/test_tool_executor.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/integration/test_tool_executor.py
@@ -0,0 +1,149 @@
+from unittest.mock import patch
+
+from page import FakeModelClient, Page, SessionStore, WorkspaceContext
+from page.core.task_state import TaskState
+from page.core.tools.tool_executor import ToolExecutor, ToolExecutionResult
+
+
+def build_agent(tmp_path, outputs=None, **kwargs):
+    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
+    workspace = WorkspaceContext.build(tmp_path)
+    store = SessionStore(tmp_path / ".page" / "sessions")
+    return Page(
+        model_client=FakeModelClient(outputs or []),
+        workspace=workspace,
+        session_store=store,
+        approval_policy=kwargs.pop("approval_policy", "auto"),
+        **kwargs,
+    )
+
+
+def test_tool_executor_returns_content_and_metadata_without_side_channel(tmp_path):
+    agent = build_agent(tmp_path)
+
+    result = ToolExecutor(agent).execute("read_file", {"path": "README.md", "start": 1, "end": 1})
+
+    assert isinstance(result, ToolExecutionResult)
+    assert "# README.md" in result.content
+    assert result.metadata["tool_status"] == "ok"
+    assert result.metadata["read_only"] is True
+    assert result.metadata["workspace_changed"] is False
+
+
+def test_pico_run_tool_keeps_compatibility_metadata(tmp_path):
+    agent = build_agent(tmp_path)
+
+    content = agent.run_tool("read_file", {"path": "README.md", "start": 1, "end": 1})
+
+    assert "# README.md" in content
+
+
+def test_repeated_read_reuses_latest_result_without_touching_workspace(tmp_path):
+    agent = build_agent(tmp_path)
+    args = {"path": "README.md", "start": 1, "end": 1}
+    for _ in range(2):
+        result = agent.execute_tool("read_file", args)
+        agent.record({"role": "tool", "name": "read_file", "args": args, "content": result.content})
+
+    cached = agent.execute_tool("read_file", args)
+
+    assert "# README.md" in cached.content
+    assert cached.metadata["deduplicated_read"] is True
+    assert cached.metadata["recovery_action"] == "cached_read"
+    assert agent._last_tool_result_metadata["tool_status"] == "ok"
+
+
+def test_invalid_risky_tool_does_not_prompt_for_approval(tmp_path):
+    agent = build_agent(tmp_path, [], approval_policy="ask")
+    agent.trace_detail = True
+    agent.current_task_state = TaskState.create("run_invalid", "task_invalid", "Write a file")
+
+    with patch("builtins.input") as mock_input, patch.object(agent, "emit_trace") as trace:
+        result = agent.run_tool("write_file", {})
+
+    assert result.startswith("error: invalid arguments for write_file: 'path'")
+    assert 'example: <tool name="write_file"' in result
+    mock_input.assert_not_called()
+    trace.assert_not_called()
+
+
+def test_detailed_stages_precede_approval_and_execution(tmp_path):
+    agent = build_agent(tmp_path, [], approval_policy="ask")
+    agent.trace_detail = True
+    agent.current_task_state = TaskState.create("run_stages", "task_stages", "Write a file")
+    stages = []
+
+    def approve(name, args):
+        assert stages == ["validated", "approval_requested"]
+        return True
+
+    def write(args):
+        assert stages == ["validated", "approval_requested", "approval_granted", "executing"]
+        return "written"
+
+    with patch.object(agent, "emit_trace", side_effect=lambda state, event, payload: stages.append(payload["stage"])) as trace:
+        with patch.object(agent, "approve", side_effect=approve), patch.dict(agent.tools["write_file"], {"run": write}):
+            result = agent.execute_tool("write_file", {"path": "example.txt", "content": "demo"})
+
+    assert result.metadata["tool_status"] == "ok"
+    assert all(call.args[0] is agent.current_task_state and call.args[1] == "tool_stage" for call in trace.call_args_list)
+    assert trace.call_args_list[1].args[2] == {"name": "write_file", "stage": "approval_requested", "approval": "ask"}
+
+
+def test_detailed_denied_approval_does_not_execute(tmp_path):
+    agent = build_agent(tmp_path, [], approval_policy="never")
+    agent.trace_detail = True
+    agent.current_task_state = TaskState.create("run_denied", "task_denied", "Write a file")
+
+    with patch.object(agent, "emit_trace") as trace:
+        result = agent.execute_tool("write_file", {"path": "example.txt", "content": "demo"})
+
+    assert [call.args[2]["stage"] for call in trace.call_args_list] == ["validated", "approval_requested", "approval_denied"]
+    assert result.metadata["tool_error_code"] == "approval_denied"
+    assert not (tmp_path / "example.txt").exists()
+
+
+def test_detailed_safe_tool_has_no_approval_and_requires_active_run(tmp_path):
+    agent = build_agent(tmp_path)
+    agent.trace_detail = True
+
+    with patch.object(agent, "emit_trace") as trace, patch.object(agent, "approve") as approve:
+        agent.execute_tool("list_files", {"path": "."})
+        trace.assert_not_called()
+
+        agent.current_task_state = TaskState.create("run_safe", "task_safe", "List files")
+        agent.execute_tool("list_files", {"path": "."})
+        assert [call.args[2]["stage"] for call in trace.call_args_list] == ["validated", "executing"]
+        approve.assert_not_called()
+
+        trace.reset_mock()
+        agent.trace_detail = False
+        agent.execute_tool("list_files", {"path": "."})
+        trace.assert_not_called()
+
+
+def test_repeated_identical_tool_call_is_rejected(tmp_path):
+    agent = build_agent(tmp_path, [])
+    agent.record({"role": "tool", "name": "list_files", "args": {}, "content": "(empty)", "created_at": "1"})
+    agent.record({"role": "tool", "name": "list_files", "args": {}, "content": "(empty)", "created_at": "2"})
+
+    result = agent.run_tool("list_files", {})
+
+    assert result == "error: repeated identical tool call for list_files; choose a different tool or return a final answer"
+
+
+def test_run_shell_nonzero_with_workspace_change_is_recorded_as_partial_success(tmp_path):
+    agent = build_agent(tmp_path, [])
+
+    result = agent.run_tool(
+        "run_shell",
+        {
+            "command": "printf 'changed\\n' > README.md && exit 1",
+            "timeout": 20,
+        },
+    )
+
+    assert "exit_code: 1" in result
+    assert agent._last_tool_result_metadata["tool_status"] == "partial_success"
+    assert agent._last_tool_result_metadata["affected_paths"] == ["README.md"]
+    assert agent._last_tool_result_metadata["workspace_changed"] is True
````

## `tests/regression/test_evaluator.py` · 新增

[查看文件](../../tests/regression/test_evaluator.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/regression/test_evaluator.py
@@ -0,0 +1,228 @@
+import json
+from pathlib import Path
+from collections import Counter
+
+import pytest
+
+from page.evaluation.evaluator import (
+    BenchmarkEvaluator,
+    load_benchmark,
+    run_harness_regression_v2,
+    run_fixed_benchmark,
+    summarize_rows,
+)
+
+
+def test_load_benchmark_validates_fixed_schema():
+    benchmark = load_benchmark(Path("benchmarks/coding_tasks.json"))
+
+    assert benchmark["schema_version"] == 1
+    assert len(benchmark["tasks"]) == 12
+    assert Counter(task["category"] for task in benchmark["tasks"]) == {
+        "documentation": 2,
+        "text-edit": 2,
+        "tool-boundary": 3,
+        "recovery": 3,
+        "durable-contract": 2,
+    }
+    for task in benchmark["tasks"]:
+        assert {"id", "prompt", "fixture_repo", "allowed_tools", "step_budget", "expected_artifact", "verifier", "category"} <= set(task)
+        assert isinstance(task["allowed_tools"], list)
+        assert task["step_budget"] > 0
+
+
+def test_load_benchmark_rejects_missing_required_task_fields(tmp_path):
+    benchmark_path = tmp_path / "bad-benchmark.json"
+    benchmark_path.write_text(
+        json.dumps(
+            {
+                "schema_version": 1,
+                "tasks": [
+                    {
+                        "id": "broken",
+                        "prompt": "Missing required task keys.",
+                    }
+                ],
+            }
+        ),
+        encoding="utf-8",
+    )
+
+    with pytest.raises(ValueError, match="required"):
+        load_benchmark(benchmark_path)
+
+
+def test_run_fixed_benchmark_uses_fresh_fixture_copy_and_fresh_run_directory(tmp_path):
+    artifact_path = tmp_path / "benchmark-v1.json"
+    evaluator = BenchmarkEvaluator(
+        benchmark_path=Path("benchmarks/coding_tasks.json"),
+        artifact_path=artifact_path,
+        workspace_root=tmp_path / "workspaces",
+    )
+
+    original_fixture = Path("tests/fixtures/bench_repo_patch/sample.txt").read_text(encoding="utf-8")
+    artifact = evaluator.run()
+
+    row = next(item for item in artifact["rows"] if item["id"] == "sample_beta_locked")
+    copied_fixture = (tmp_path / "workspaces" / row["fixture_copy_relpath"]).resolve()
+    run_dir = (tmp_path / "workspaces" / row["run_dir_relpath"]).resolve()
+
+    assert artifact_path.exists()
+    assert copied_fixture.exists()
+    assert run_dir.exists()
+    assert not row["fixture_copy_relpath"].startswith("/")
+    assert not row["run_dir_relpath"].startswith("/")
+    assert row["initial_history_empty"] is True
+    assert row["initial_memory_empty"] is True
+    assert row["initial_task_summary_empty"] is True
+    assert Path("tests/fixtures/bench_repo_patch/sample.txt").read_text(encoding="utf-8") == original_fixture
+    assert "beta-locked" in (copied_fixture / "sample.txt").read_text(encoding="utf-8")
+
+
+def test_run_fixed_benchmark_reports_metadata_and_success_definition(tmp_path):
+    artifact_path = tmp_path / "benchmark-v1.json"
+    artifact = run_fixed_benchmark(
+        benchmark_path=Path("benchmarks/coding_tasks.json"),
+        artifact_path=artifact_path,
+        workspace_root=tmp_path / "workspaces",
+    )
+
+    assert artifact_path.exists()
+    persisted = json.loads(artifact_path.read_text(encoding="utf-8"))
+    assert persisted == artifact
+
+    assert artifact["schema_version"] == 1
+    assert artifact["summary"] == {
+        "total_tasks": 12,
+        "passed": 12,
+        "failed": 0,
+        "pass_rate": 1.0,
+        "within_budget": 12,
+        "verifier_passes": 12,
+        "within_budget_rate": 1.0,
+        "verifier_pass_rate": 1.0,
+        "failure_category_counts": {},
+    }
+    assert artifact["failure_category_counts"] == {}
+
+    reproducibility = artifact["reproducibility"]
+    assert reproducibility["model_name"] == "FakeModelClient"
+    assert reproducibility["model_version"] == "scripted-deterministic"
+    assert reproducibility["fixture_snapshot_id"].startswith("sha256:")
+    assert reproducibility["decoding"] == {
+        "temperature": 0.0,
+        "top_p": 1.0,
+        "max_new_tokens": 64,
+    }
+    assert reproducibility["timezone"] == "Asia/Shanghai"
+    assert isinstance(reproducibility["locale"], str)
+    assert reproducibility["locale"]
+
+    for row in artifact["rows"]:
+        assert not row["fixture_copy_relpath"].startswith("/")
+        assert not row["run_dir_relpath"].startswith("/")
+        assert not row["task_state_relpath"].startswith("/")
+        assert not row["report_relpath"].startswith("/")
+        assert row["status"] == "pass"
+        assert row["passed"] is True
+        assert row["within_budget"] is True
+        assert row["verifier_passed"] is True
+        assert row["expected_artifact_exists"] is True
+        assert row["non_failure_stop_reason"] is True
+        assert row["stop_reason"] == "final_answer_returned"
+
+
+def test_run_fixed_benchmark_covers_recovery_and_durable_contract_rows(tmp_path):
+    artifact = run_fixed_benchmark(
+        benchmark_path=Path("benchmarks/coding_tasks.json"),
+        artifact_path=tmp_path / "benchmark-v1.json",
+        workspace_root=tmp_path / "workspaces",
+    )
+
+    context_row = next(item for item in artifact["rows"] if item["id"] == "context_reduction_checkpoint")
+    durable_row = next(item for item in artifact["rows"] if item["id"] == "durable_promotion_reject")
+
+    trace_path = (tmp_path / "workspaces" / context_row["run_dir_relpath"] / "trace.jsonl").resolve()
+    trace_events = [json.loads(line) for line in trace_path.read_text(encoding="utf-8").splitlines()]
+
+    assert any(
+        event.get("event") == "checkpoint_created" and event.get("trigger") == "context_reduction"
+        for event in trace_events
+    )
+    assert durable_row["report"]["durable_rejections"] == [
+        "dependency-facts:secret_shaped",
+        "key-decisions:transient_task_state",
+    ]
+
+
+def test_run_harness_regression_v2_writes_named_artifact(tmp_path):
+    artifact_path = tmp_path / "artifacts" / "harness-regression-v2.json"
+
+    artifact = run_harness_regression_v2(
+        benchmark_path=Path("benchmarks/coding_tasks.json"),
+        artifact_path=artifact_path,
+        workspace_root=tmp_path / "workspaces",
+    )
+
+    assert artifact_path.exists()
+    assert artifact["summary"]["total_tasks"] == 12
+    assert artifact["summary"]["pass_rate"] == 1.0
+    assert artifact["summary"]["within_budget_rate"] == 1.0
+    assert artifact["summary"]["verifier_pass_rate"] == 1.0
+
+
+def test_run_task_anchors_paths_to_fixture_copy_even_inside_repo_workspace():
+    evaluator = BenchmarkEvaluator(
+        benchmark_path=Path("benchmarks/coding_tasks.json"),
+        artifact_path=Path("docs/review-pack/benchmark-v1.json"),
+        workspace_root=Path("."),
+    )
+
+    task = next(item for item in evaluator.load()["tasks"] if item["id"] == "readme_intro_locked")
+    row = evaluator.run_task(task)
+
+    assert row["status"] == "pass"
+    fixture_copy = Path(row["fixture_copy_relpath"])
+    readme_path = fixture_copy / "README.md"
+    assert "This fixture is a locked benchmark workspace." in readme_path.read_text(encoding="utf-8")
+
+
+def test_summarize_rows_counts_failure_categories():
+    summary = summarize_rows(
+        [
+            {
+                "status": "pass",
+                "within_budget": True,
+                "verifier_passed": True,
+                "expected_artifact_exists": True,
+                "non_failure_stop_reason": True,
+            },
+            {
+                "status": "fail",
+                "within_budget": False,
+                "verifier_passed": False,
+                "expected_artifact_exists": False,
+                "non_failure_stop_reason": False,
+                "failure_category": "verifier_failed",
+            },
+            {
+                "status": "fail",
+                "within_budget": False,
+                "verifier_passed": True,
+                "expected_artifact_exists": True,
+                "non_failure_stop_reason": False,
+                "failure_category": "budget_exceeded",
+            },
+        ]
+    )
+
+    assert summary["total_tasks"] == 3
+    assert summary["passed"] == 1
+    assert summary["failed"] == 2
+    assert summary["pass_rate"] == pytest.approx(1 / 3)
+    assert summary["within_budget"] == 1
+    assert summary["verifier_passes"] == 2
+    assert summary["failure_category_counts"] == {
+        "budget_exceeded": 1,
+        "verifier_failed": 1,
+    }
````

## `tests/regression/test_metrics.py` · 新增

[查看文件](../../tests/regression/test_metrics.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/regression/test_metrics.py
@@ -0,0 +1,128 @@
+import os
+from unittest.mock import patch
+
+from page.evaluation.metrics import (
+    run_context_ablation_v2,
+    run_memory_ablation_v2,
+    run_recovery_ablation_v2,
+)
+from page.evaluation.provider_experiments import _provider_profile
+from page.evaluation.reports import write_benchmark_core_report
+
+
+def test_run_context_ablation_v2_writes_expected_artifact(tmp_path):
+    artifact_path = tmp_path / "artifacts" / "context-ablation-v2.json"
+
+    artifact = run_context_ablation_v2(
+        artifact_path=artifact_path,
+        repetitions=1,
+    )
+
+    assert artifact_path.exists()
+    assert artifact["artifact_type"] == "context-ablation-v2"
+    assert artifact["config_count"] == 12
+    assert len(artifact["configs"]) == 12
+    assert "current_request_preserved_rate" in artifact["summary"]
+
+
+def test_provider_profile_loads_project_env_before_reading_deepseek_config(tmp_path, monkeypatch):
+    monkeypatch.chdir(tmp_path)
+    (tmp_path / ".env").write_text(
+        "\n".join(
+            [
+                "PAGE_DEEPSEEK_API_KEY=sk-project-deepseek",
+                "PAGE_DEEPSEEK_MODEL=deepseek-v4-pro",
+                "PAGE_DEEPSEEK_API_BASE=https://api.deepseek.com/anthropic",
+            ]
+        )
+        + "\n",
+        encoding="utf-8",
+    )
+
+    with patch.dict(
+        os.environ,
+        {
+            "DEEPSEEK_API_KEY": "sk-legacy-deepseek",
+            "DEEPSEEK_MODEL": "legacy-deepseek-model",
+            "DEEPSEEK_API_BASE": "https://legacy.deepseek.example/anthropic",
+        },
+        clear=True,
+    ):
+        profile = _provider_profile("deepseek")
+
+    assert profile["status"] == "ready"
+    assert profile["api_key"] == "sk-project-deepseek"
+    assert profile["model"] == "deepseek-v4-pro"
+    assert profile["base_url"] == "https://api.deepseek.com/anthropic"
+
+
+def test_provider_profile_uses_right_codes_shared_key_for_gpt(tmp_path, monkeypatch):
+    monkeypatch.chdir(tmp_path)
+
+    with patch.dict(os.environ, {"PAGE_RIGHT_CODES_API_KEY": "sk-right-codes"}, clear=True):
+        profile = _provider_profile("gpt")
+
+    assert profile["status"] == "ready"
+    assert profile["api_key"] == "sk-right-codes"
+    assert profile["model"] == "gpt-5.4"
+
+
+def test_run_memory_ablation_v2_writes_expected_artifact(tmp_path):
+    artifact_path = tmp_path / "artifacts" / "memory-ablation-v2.json"
+
+    artifact = run_memory_ablation_v2(
+        artifact_path=artifact_path,
+        repetitions=1,
+    )
+
+    assert artifact_path.exists()
+    assert artifact["artifact_type"] == "memory-ablation-v2"
+    assert artifact["task_count"] == 12
+    assert set(artifact["variants"]) == {"memory_on", "memory_off", "memory_irrelevant"}
+    assert "memory_hit_rate" in artifact["variants"]["memory_on"]
+
+
+def test_run_recovery_ablation_v2_writes_expected_artifact(tmp_path):
+    artifact_path = tmp_path / "artifacts" / "recovery-ablation-v2.json"
+
+    artifact = run_recovery_ablation_v2(
+        artifact_path=artifact_path,
+        repetitions=1,
+    )
+
+    assert artifact_path.exists()
+    assert artifact["artifact_type"] == "recovery-ablation-v2"
+    assert artifact["task_count"] == 10
+    assert set(artifact["variants"]) == {"resume_enabled", "resume_disabled"}
+    assert set(artifact["variants"]["resume_enabled"]["summary"]) >= {
+        "resume_success_rate",
+        "stale_reanchor_rate",
+        "workspace_drift_detection_rate",
+        "resume_false_accept_rate",
+    }
+
+
+def test_write_benchmark_core_report_marks_resume_safe_metrics(tmp_path):
+    run_context_ablation_v2(tmp_path / "artifacts" / "context-ablation-v2.json", repetitions=1)
+    run_memory_ablation_v2(tmp_path / "artifacts" / "memory-ablation-v2.json", repetitions=1)
+    run_recovery_ablation_v2(tmp_path / "artifacts" / "recovery-ablation-v2.json", repetitions=1)
+    harness_artifact_path = tmp_path / "artifacts" / "harness-regression-v2.json"
+    harness_artifact_path.write_text(
+        '{"summary":{"total_tasks":12,"pass_rate":1.0,"within_budget_rate":1.0,"verifier_pass_rate":1.0},"failure_category_counts":{}}',
+        encoding="utf-8",
+    )
+
+    report_path = tmp_path / "docs" / "metrics" / "page-benchmark-core-report.md"
+    report_text = write_benchmark_core_report(
+        report_path=report_path,
+        harness_artifact_path=harness_artifact_path,
+        context_artifact_path=tmp_path / "artifacts" / "context-ablation-v2.json",
+        memory_artifact_path=tmp_path / "artifacts" / "memory-ablation-v2.json",
+        recovery_artifact_path=tmp_path / "artifacts" / "recovery-ablation-v2.json",
+    )
+
+    assert report_path.exists()
+    assert "可以安全写进简历的指标" in report_text
+    assert "只适合放文档/面试展开的指标" in report_text
+    assert "resume_success_rate" in report_text
+    assert "memory_hit_rate" in report_text
````

## `tests/regression/test_public_api_contract.py` · 新增

[查看文件](../../tests/regression/test_public_api_contract.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/regression/test_public_api_contract.py
@@ -0,0 +1,128 @@
+from importlib import import_module
+from pathlib import Path
+
+import page
+import page as page_pkg
+from page import (
+    FakeModelClient,
+    OllamaModelClient,
+    Page,
+    SessionStore,
+    WorkspaceContext,
+    build_agent,
+    build_arg_parser,
+    build_welcome,
+    main,
+)
+
+
+def test_public_api_exports_current_names_only():
+    assert Page is not None
+    assert SessionStore is not None
+    assert WorkspaceContext is not None
+    assert callable(build_agent)
+    assert callable(build_arg_parser)
+    assert callable(build_welcome)
+    assert callable(main)
+    assert not hasattr(page, "MiniAgent")
+    assert page.__all__ == [
+        "AnthropicCompatibleModelClient",
+        "FakeModelClient",
+        "Page",
+        "build_agent",
+        "build_arg_parser",
+        "build_welcome",
+        "main",
+        "OllamaModelClient",
+        "OpenAICompatibleModelClient",
+        "SessionStore",
+        "WorkspaceContext",
+    ]
+
+
+def test_build_agent_returns_pico(tmp_path):
+    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
+    args = build_arg_parser().parse_args(["--cwd", str(tmp_path), "--approval", "auto"])
+
+    agent = build_agent(args)
+
+    assert isinstance(agent, Page)
+
+
+def test_lightweight_package_split_uses_package_paths_without_legacy_shims():
+    from page.core.context.memory import LayeredMemory
+    from page.core.providers.clients import FakeModelClient as ProviderFakeModelClient
+    from page.evaluation.evaluator import BenchmarkEvaluator
+    from page.evaluation.metrics import run_context_ablation_v2
+
+    assert BenchmarkEvaluator is not None
+    assert LayeredMemory is not None
+    assert ProviderFakeModelClient is not None
+    assert callable(run_context_ablation_v2)
+    for legacy_module in ("evaluator.py", "metrics.py", "models.py", "memory.py"):
+        assert not (Path("page") / legacy_module).exists()
+
+
+def test_packaging_discovers_pico_subpackages():
+    pyproject_text = Path("pyproject.toml").read_text(encoding="utf-8")
+
+    assert "[tool.setuptools.packages.find]" in pyproject_text
+    assert 'include = ["page*"]' in pyproject_text
+
+
+def test_public_api_exports_resolve_through_package_path():
+    assert callable(build_welcome)
+    assert FakeModelClient is not None
+    assert Page is not None
+    assert OllamaModelClient is not None
+    assert SessionStore is not None
+    assert WorkspaceContext is not None
+    assert Path(page_pkg.__file__).as_posix().endswith("/page/__init__.py")
+
+
+def test_reviewer_skeleton_docs_exist():
+    review_pack = Path("docs/review-pack/README.md")
+
+    assert review_pack.exists()
+
+    review_text = review_pack.read_text(encoding="utf-8")
+    assert "Project pitch" in review_text
+    assert "Architecture map" in review_text
+    assert "Benchmark evidence" in review_text
+    assert "Sample run artifact list" in review_text
+
+    # The review pack points to the headings available in a clean checkout.
+    readme_text = Path("README.md").read_text(encoding="utf-8")
+    for heading in ("核心流程", "会话恢复与验证"):
+        assert f"../../README.md#{heading})" in review_text
+        assert f"## {heading}\n" in readme_text
+
+
+def test_package_import_surface_includes_cli_entrypoints():
+    assert callable(page_pkg.main)
+    assert callable(page_pkg.build_agent)
+    assert callable(page_pkg.build_arg_parser)
+
+
+def test_moved_module_paths_share_implementation():
+    moved_modules = (
+        ("page.runtime", "page.core.runtime"),
+        ("page.agent_loop", "page.core.agent_loop"),
+        ("page.task_state", "page.core.task_state"),
+        ("page.workspace", "page.core.workspace"),
+        ("page.providers.clients", "page.core.providers.clients"),
+        ("page.providers.tool_calling", "page.core.providers.tool_calling"),
+        ("page.context_manager", "page.core.context.manager"),
+        ("page.features.memory", "page.core.context.memory"),
+        ("page.prompt_prefix", "page.core.context.prompt_prefix"),
+        ("page.tools", "page.core.tools.registry"),
+        ("page.tool_context", "page.core.tools.tool_context"),
+        ("page.tool_executor", "page.core.tools.tool_executor"),
+        ("page.security", "page.core.tools.security"),
+        ("page.action_journal", "page.core.durability.action_journal"),
+        ("page.session_store", "page.core.durability.session_store"),
+        ("page.checkpoint", "page.core.recovery.checkpoint"),
+        ("page.run_store", "page.core.observability.run_store"),
+    )
+    for legacy, canonical in moved_modules:
+        assert import_module(legacy) is import_module(canonical)
````

## `tests/regression/test_safety_invariants.py` · 新增

[查看文件](../../tests/regression/test_safety_invariants.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/regression/test_safety_invariants.py
@@ -0,0 +1,298 @@
+import json
+import os
+import shlex
+import subprocess
+import sys
+from unittest.mock import patch
+
+from page import FakeModelClient, Page, SessionStore, WorkspaceContext
+from page import cli as page_cli
+from page.core.task_state import TaskState
+
+
+def build_workspace(tmp_path):
+    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
+    return WorkspaceContext.build(tmp_path)
+
+
+def build_agent(tmp_path, outputs, **kwargs):
+    workspace = build_workspace(tmp_path)
+    store = SessionStore(tmp_path / ".page" / "sessions")
+    approval_policy = kwargs.pop("approval_policy", "auto")
+    return Page(
+        model_client=FakeModelClient(outputs),
+        workspace=workspace,
+        session_store=store,
+        approval_policy=approval_policy,
+        **kwargs,
+    )
+
+
+def test_workspace_escape_is_rejected(tmp_path):
+    (tmp_path / "outside.txt").write_text("outside\n", encoding="utf-8")
+    agent = build_agent(tmp_path, [])
+
+    result = agent.run_tool("read_file", {"path": "../outside.txt"})
+
+    assert "path escapes workspace" in result
+
+
+def test_symlink_path_traversal_is_rejected(tmp_path):
+    outside = tmp_path.parent / f"{tmp_path.name}-outside.txt"
+    outside.write_text("outside\n", encoding="utf-8")
+    try:
+        (tmp_path / "linked.txt").symlink_to(outside)
+    except OSError as exc:
+        if os.name == "nt" and getattr(exc, "winerror", None) == 1314:
+            import pytest
+
+            pytest.skip("Windows symlink privilege is unavailable")
+        raise
+    agent = build_agent(tmp_path, [])
+
+    result = agent.run_tool("read_file", {"path": "linked.txt"})
+
+    assert "path escapes workspace" in result
+
+
+def test_risky_tool_deny_behavior(tmp_path):
+    agent = build_agent(tmp_path, [], approval_policy="never")
+
+    result = agent.run_tool("run_shell", {"command": "echo hi", "timeout": 20})
+
+    assert result == "error: approval denied for run_shell"
+
+
+def test_cli_build_agent_wires_secret_env_names_from_parser(tmp_path):
+    class DummyModelClient:
+        def __init__(self, *args, **kwargs):
+            self.args = args
+            self.kwargs = kwargs
+
+        def complete(self, prompt, max_new_tokens):
+            raise AssertionError("model should not be invoked")
+
+    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
+    with patch.dict(os.environ, {"GITHUB_PAT": "ghp-1", "GH_PAT": "ghp-2"}, clear=True), patch(
+        "page.cli.OllamaModelClient",
+        DummyModelClient,
+    ):
+        args = page_cli.build_arg_parser().parse_args(
+            [
+                "--cwd",
+                str(tmp_path),
+                "--approval",
+                "auto",
+                "--secret-env-name",
+                "GITHUB_PAT",
+                "--secret-env-name",
+                "GH_PAT",
+            ]
+        )
+        agent = page_cli.build_agent(args)
+        assert set(agent.secret_env_summary()["secret_env_names"]) == {"GITHUB_PAT", "GH_PAT"}
+
+
+def test_cli_build_agent_uses_default_configured_secret_names(tmp_path):
+    class DummyModelClient:
+        def __init__(self, *args, **kwargs):
+            self.args = args
+            self.kwargs = kwargs
+
+        def complete(self, prompt, max_new_tokens):
+            raise AssertionError("model should not be invoked")
+
+    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
+    with patch.dict(os.environ, {"GH_PAT": "ghp-default-1"}, clear=True), patch(
+        "page.cli.OllamaModelClient",
+        DummyModelClient,
+    ):
+        args = page_cli.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--approval", "auto"])
+        agent = page_cli.build_agent(args)
+        assert agent.secret_env_summary()["secret_env_names"] == ["GH_PAT"]
+
+
+def test_cli_build_agent_loads_project_env_secrets_before_redaction_setup(tmp_path):
+    class DummyModelClient:
+        def __init__(self, *args, **kwargs):
+            self.args = args
+            self.kwargs = kwargs
+
+        def complete(self, prompt, max_new_tokens):
+            raise AssertionError("model should not be invoked")
+
+    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
+    (tmp_path / ".env").write_text("PAGE_DEEPSEEK_API_KEY=sk-project-secret\n", encoding="utf-8")
+    with patch.dict(os.environ, {}, clear=True), patch("page.cli.AnthropicCompatibleModelClient", DummyModelClient):
+        args = page_cli.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--provider", "deepseek"])
+        agent = page_cli.build_agent(args)
+        assert agent.secret_env_summary()["secret_env_names"] == ["PAGE_DEEPSEEK_API_KEY"]
+
+
+def test_cli_build_agent_reads_secret_names_from_environment_config(tmp_path):
+    class DummyModelClient:
+        def __init__(self, *args, **kwargs):
+            self.args = args
+            self.kwargs = kwargs
+
+        def complete(self, prompt, max_new_tokens):
+            raise AssertionError("model should not be invoked")
+
+    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
+    with patch.dict(
+        os.environ,
+        {
+            "PAGE_CUSTOM_SECRET": "custom-secret-value",
+            "PAGE_SECRET_ENV_NAMES": "PAGE_CUSTOM_SECRET",
+        },
+        clear=True,
+    ), patch("page.cli.OllamaModelClient", DummyModelClient):
+        args = page_cli.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--approval", "auto"])
+        agent = page_cli.build_agent(args)
+        assert agent.secret_env_summary()["secret_env_names"] == ["PAGE_CUSTOM_SECRET"]
+
+
+def test_run_shell_uses_allowlisted_environment_only(tmp_path):
+    secret = "shh-allowlist-secret"
+    agent = build_agent(tmp_path, [], approval_policy="auto")
+    script = 'import os; print(os.getenv("PAGE_ALLOWLIST_SECRET", "missing"))'
+    command = (
+        subprocess.list2cmdline([sys.executable, "-c", script])
+        if os.name == "nt"
+        else f"{shlex.quote(sys.executable)} -c {shlex.quote(script)}"
+    )
+
+    with patch.dict(os.environ, {"PAGE_ALLOWLIST_SECRET": secret}, clear=False):
+        result = agent.run_tool("run_shell", {"command": command, "timeout": 20})
+
+    assert secret not in result
+    assert "missing" in result
+
+
+def test_bound_tool_methods_delegate_into_tools_module(tmp_path):
+    agent = build_agent(tmp_path, [], approval_policy="auto")
+
+    with patch("page.core.tools.registry.subprocess.run") as fake_run:
+        fake_run.return_value = type(
+            "Result",
+            (),
+            {"returncode": 0, "stdout": "toolkit-shell\n", "stderr": ""},
+        )()
+        shell_result = agent.tool_run_shell({"command": "echo bypass", "timeout": 20})
+
+    assert "toolkit-shell" in shell_result
+    fake_run.assert_called_once()
+    assert agent.tool_run_shell.__func__ is Page.tool_run_shell
+
+    with patch("page.tools.tool_delegate", return_value="toolkit-delegate") as fake_delegate:
+        delegate_result = agent.tool_delegate({"task": "inspect README.md", "max_steps": 2})
+
+    assert delegate_result == "toolkit-delegate"
+    fake_delegate.assert_called_once()
+
+
+def test_delegate_depth_limit_is_enforced(tmp_path):
+    agent = build_agent(tmp_path, [], depth=1, max_depth=1)
+
+    try:
+        agent.validate_tool("delegate", {"task": "inspect README.md", "max_steps": 2})
+    except ValueError as exc:
+        assert "delegate depth exceeded" in str(exc)
+    else:
+        raise AssertionError("delegate depth validation did not fail")
+
+
+def test_delegate_child_is_read_only(tmp_path):
+    target = tmp_path / "child-was-not-allowed.txt"
+    agent = build_agent(
+        tmp_path,
+        [
+            '<tool>{"name":"delegate","args":{"task":"write a file","max_steps":2}}</tool>',
+            '<tool>{"name":"write_file","args":{"path":"child-was-not-allowed.txt","content":"nope"}}</tool>',
+            "<final>child done</final>",
+            "<final>parent done</final>",
+        ],
+    )
+
+    result = agent.ask("Delegate the work")
+
+    assert result == "parent done"
+    assert not target.exists()
+    tool_events = [item for item in agent.session["history"] if item["role"] == "tool"]
+    assert tool_events[0]["name"] == "delegate"
+    assert "delegate_result" in tool_events[0]["content"]
+
+
+def test_configured_secret_env_names_are_redacted_in_trace_and_report(tmp_path):
+    github_pat = "ghp_configured_secret_123"
+    gh_pat = "ghp_configured_secret_456"
+    with patch.dict(os.environ, {"GITHUB_PAT": github_pat, "GH_PAT": gh_pat}, clear=True):
+        agent = build_agent(
+            tmp_path,
+            [],
+            secret_env_names=("GITHUB_PAT", "GH_PAT"),
+        )
+        state = TaskState.create(run_id="run_001", task_id="task_001", user_request="Mask configured secrets")
+        agent.run_store.start_run(state)
+
+        assert set(agent.secret_env_summary()["secret_env_names"]) == {"GITHUB_PAT", "GH_PAT"}
+
+        payload = {
+            "GITHUB_PAT": github_pat,
+            "GH_PAT": gh_pat,
+            "nested": {"GITHUB_PAT": github_pat, "GH_PAT": gh_pat},
+            "list": [github_pat, gh_pat],
+        }
+        agent.emit_trace(state, "tool_executed", payload)
+        agent.run_store.write_report(
+            state,
+            agent.redact_artifact({"task_state": state.to_dict(), "payload": payload}),
+        )
+
+    run_dir = agent.run_store.run_dir(state.run_id)
+    trace_text = (run_dir / "trace.jsonl").read_text(encoding="utf-8")
+    report_text = (run_dir / "report.json").read_text(encoding="utf-8")
+
+    assert github_pat not in trace_text
+    assert gh_pat not in trace_text
+    assert github_pat not in report_text
+    assert gh_pat not in report_text
+    assert trace_text.count("<redacted>") >= 4
+    assert report_text.count("<redacted>") >= 4
+
+
+def test_trace_and_report_redact_secret_env_values(tmp_path):
+    secret = "sk-test-secret-123"
+    command = subprocess.list2cmdline([sys.executable, "-c", f"print({secret!r})"])
+    with patch.dict(os.environ, {"OPENAI_API_KEY": secret}, clear=True):
+        agent = build_agent(
+            tmp_path,
+            [
+                "<tool>" + json.dumps({"name": "run_shell", "args": {"command": command, "timeout": 20}}) + "</tool>",
+                "<final>Masked.</final>",
+            ],
+        )
+
+        assert agent.ask("Mask the secret") == "Masked."
+
+    runs_root = tmp_path / ".page" / "runs"
+    run_dirs = [path for path in runs_root.iterdir() if path.is_dir()]
+    assert len(run_dirs) == 1
+
+    run_dir = run_dirs[0]
+    trace_text = (run_dir / "trace.jsonl").read_text(encoding="utf-8")
+    report_text = (run_dir / "report.json").read_text(encoding="utf-8")
+    trace_events = [json.loads(line) for line in trace_text.splitlines()]
+
+    assert secret not in trace_text
+    assert secret not in report_text
+
+    prompt_events = [event for event in trace_events if event["event"] == "prompt_built"]
+    assert prompt_events
+    assert prompt_events[0]["prompt_metadata"]["secret_env_count"] >= 1
+    assert "OPENAI_API_KEY" in prompt_events[0]["prompt_metadata"]["secret_env_names"]
+
+    tool_events = [event for event in trace_events if event["event"] == "tool_executed"]
+    assert tool_events
+    assert "<redacted>" in tool_events[0]["args"]["command"]
+    assert "<redacted>" in tool_events[0]["result"]
````

## `tests/regression/test_script_paths.py` · 新增

[查看文件](../../tests/regression/test_script_paths.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/regression/test_script_paths.py
@@ -0,0 +1,118 @@
+import importlib.util
+import json
+import subprocess
+import sys
+from pathlib import Path
+
+import pytest
+
+
+ROOT = Path(__file__).resolve().parents[2]
+
+
+def load_script(name):
+    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
+    module = importlib.util.module_from_spec(spec)
+    spec.loader.exec_module(module)
+    return module
+
+
+@pytest.mark.parametrize(
+    "name,required,paths",
+    [
+        (
+            "run_provider_experiments",
+            ["--output-json", "result.json"],
+            {
+                "benchmark_path": "benchmarks/coding_tasks.json",
+                "workspace_root": "artifacts/provider-workspaces",
+                "artifact_root": "artifacts/provider-artifacts",
+            },
+        ),
+        (
+            "run_step_budget_experiment",
+            ["--output-json", "result.json"],
+            {
+                "benchmark_path": "benchmarks/coding_tasks.json",
+                "workspace_root": "artifacts/step-budget-workspaces",
+            },
+        ),
+        (
+            "run_large_scale_experiments",
+            [
+                "--benchmark-artifact", "benchmark.json",
+                "--runs-root", "runs",
+                "--provider-output-json", "provider.json",
+                "--resume-output-json", "resume.json",
+                "--resume-output-markdown", "resume.md",
+                "--memory-output-json", "memory.json",
+                "--context-output-json", "context.json",
+                "--security-output-json", "security.json",
+                "--final-report-markdown", "report.md",
+            ],
+            {
+                "provider_benchmark_path": "benchmarks/coding_tasks.json",
+                "provider_workspace_root": "artifacts/provider-workspaces",
+                "provider_artifact_root": "artifacts/provider-artifacts",
+            },
+        ),
+    ],
+)
+def test_default_paths_use_project_root_and_explicit_paths_use_cwd(tmp_path, monkeypatch, name, required, paths):
+    monkeypatch.chdir(tmp_path)
+    parser = load_script(name).build_arg_parser()
+    defaults = parser.parse_args(required)
+    for attribute, relative in paths.items():
+        assert Path(getattr(defaults, attribute)) == ROOT / relative
+    explicit_args = list(required)
+    for attribute in paths:
+        explicit_args.extend(["--" + attribute.replace("_", "-"), "custom/input"])
+    explicit = parser.parse_args(explicit_args)
+    for attribute in paths:
+        assert Path(getattr(explicit, attribute)).resolve() == tmp_path / "custom/input"
+
+
+def test_recovery_demo_paths_work_outside_project_without_running_models(tmp_path, monkeypatch, capsys):
+    monkeypatch.chdir(tmp_path)
+    script = load_script("interview_demo")
+    recorded = []
+
+    def fake_run(**kwargs):
+        recorded.append(kwargs["artifact_path"])
+        return {"model": "fake", "task_runs": 0, "variants": {}}
+
+    monkeypatch.setattr(script, "run_recovery_experiment", fake_run)
+    assert script.main([]) == 0
+    assert recorded[-1] == ROOT / "artifacts/interview-recovery-fake.json"
+    assert script.DEFAULT_DEEPSEEK_ARTIFACT == ROOT / "artifacts/interview-recovery-deepseek.json"
+    assert script.main(["--output", "custom.json"]) == 0
+    assert recorded[-1] == Path("custom.json")
+    capsys.readouterr()
+
+    archived = tmp_path / "archived.json"
+    archived.write_text(json.dumps({"model": "fake", "task_runs": 1, "variants": {}}), encoding="utf-8")
+    assert script.main(["--show-latest", "--output", str(archived)]) == 0
+    assert len(recorded) == 2
+    assert json.loads(capsys.readouterr().out)["task_runs"] == 1
+
+
+@pytest.mark.parametrize(
+    "name",
+    [
+        "run_provider_experiments",
+        "run_large_scale_experiments",
+        "collect_resume_metrics",
+        "run_step_budget_experiment",
+        "interview_demo",
+    ],
+)
+def test_script_help_works_outside_project(tmp_path, name):
+    result = subprocess.run(
+        [sys.executable, str(ROOT / "scripts" / f"{name}.py"), "--help"],
+        cwd=tmp_path,
+        capture_output=True,
+        text=True,
+        timeout=10,
+    )
+    assert result.returncode == 0, result.stderr
+    assert "usage:" in result.stdout.lower()
````

## `tests/test_action_journal.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_action_journal.py
+++ /dev/null
@@ -1,207 +0,0 @@
-import json
-
-import pytest
-
-from page import FakeModelClient, Page, SessionStore, WorkspaceContext
-from page.action_journal import InjectedCrash
-from page.task_state import TaskState
-
-
-def build_agent(tmp_path, outputs=None, session_id=None, **kwargs):
-    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8") if not (tmp_path / "README.md").exists() else None
-    workspace = WorkspaceContext.build(tmp_path, repo_root_override=tmp_path)
-    store = SessionStore(tmp_path / ".page" / "sessions")
-    if session_id:
-        agent = Page.from_session(
-            FakeModelClient(outputs or []),
-            workspace,
-            store,
-            session_id,
-            approval_policy="auto",
-            **kwargs,
-        )
-    else:
-        agent = Page(
-            FakeModelClient(outputs or []),
-            workspace,
-            store,
-            approval_policy="auto",
-            **kwargs,
-        )
-    agent.current_task_state = TaskState.create(task_id="task_journal", user_request="journal test", run_id="run_journal")
-    return agent
-
-
-def session_id(agent):
-    return agent.session["id"]
-
-
-def only_action(agent):
-    items = list(agent.action_journal.state["items"].values())
-    assert len(items) == 1
-    return items[0]
-
-
-def test_successful_file_action_persists_full_lifecycle(tmp_path):
-    agent = build_agent(tmp_path)
-
-    result = agent.execute_tool("write_file", {"path": "result.txt", "content": "done\n"})
-
-    record = only_action(agent)
-    assert result.metadata["action_id"] == record["action_id"]
-    assert record["phase"] == "succeeded"
-    assert record["before_hashes"] == {"result.txt": "missing"}
-    assert record["after_hashes"]["result.txt"].startswith("sha256:")
-    assert record["expected_after_hashes"] == record["after_hashes"]
-
-
-def test_crash_before_tool_is_retryable_and_executes_once(tmp_path):
-    agent = build_agent(tmp_path, fault_injection="before_tool_execution")
-    sid = session_id(agent)
-
-    with pytest.raises(InjectedCrash, match="before_tool_execution"):
-        agent.execute_tool("write_file", {"path": "result.txt", "content": "done\n"})
-
-    assert not (tmp_path / "result.txt").exists()
-    assert only_action(agent)["phase"] == "started"
-
-    resumed = build_agent(tmp_path, session_id=sid)
-    action = only_action(resumed)
-    assert action["recovery_decision"] == "retry"
-
-    result = resumed.execute_tool("write_file", {"path": "result.txt", "content": "done\n"})
-    assert result.metadata["tool_status"] == "ok"
-    assert (tmp_path / "result.txt").read_text(encoding="utf-8") == "done\n"
-
-
-def test_crash_after_file_write_reconciles_and_skips_duplicate(tmp_path):
-    agent = build_agent(tmp_path, fault_injection="after_tool_execution_before_commit")
-    sid = session_id(agent)
-
-    with pytest.raises(InjectedCrash, match="after_tool_execution_before_commit"):
-        agent.execute_tool("write_file", {"path": "result.txt", "content": "done\n"})
-
-    assert (tmp_path / "result.txt").read_text(encoding="utf-8") == "done\n"
-    assert only_action(agent)["phase"] == "started"
-
-    resumed = build_agent(tmp_path, session_id=sid)
-    action = only_action(resumed)
-    assert action["phase"] == "reconciled"
-    assert action["action_id"] in resumed.recovery_decision["reconciled_actions"]
-
-    result = resumed.execute_tool("write_file", {"path": "result.txt", "content": "done\n"})
-    assert result.metadata["recovery_action"] == "skipped_duplicate"
-    assert (tmp_path / "result.txt").read_text(encoding="utf-8") == "done\n"
-
-
-def test_external_drift_after_completed_action_requires_manual_review(tmp_path):
-    agent = build_agent(tmp_path)
-    sid = session_id(agent)
-    agent.execute_tool("write_file", {"path": "result.txt", "content": "done\n"})
-    (tmp_path / "result.txt").write_text("external\n", encoding="utf-8")
-
-    resumed = build_agent(tmp_path, session_id=sid)
-
-    assert only_action(resumed)["phase"] == "manual-review-required"
-    result = resumed.execute_tool("write_file", {"path": "result.txt", "content": "done\n"})
-    assert result.metadata["tool_error_code"] == "manual_review_required"
-    assert (tmp_path / "result.txt").read_text(encoding="utf-8") == "external\n"
-
-
-def test_interrupted_shell_is_never_automatically_replayed(tmp_path):
-    agent = build_agent(tmp_path, fault_injection="before_tool_execution")
-    sid = session_id(agent)
-
-    with pytest.raises(InjectedCrash):
-        agent.execute_tool("run_shell", {"command": "echo hello", "timeout": 5})
-
-    resumed = build_agent(tmp_path, session_id=sid)
-    action = only_action(resumed)
-    assert action["phase"] == "manual-review-required"
-    assert action["decision_reason"] == "shell side effects cannot be proven safe to replay"
-
-
-def test_schema_mismatch_refuses_new_mutation(tmp_path):
-    agent = build_agent(tmp_path)
-    sid = session_id(agent)
-    agent.session["checkpoints"] = {
-        "current_id": "ckpt_old",
-        "items": {
-            "ckpt_old": {
-                "checkpoint_id": "ckpt_old",
-                "schema_version": "legacy-v0",
-                "key_files": [],
-                "runtime_identity": agent.current_runtime_identity(),
-            }
-        },
-    }
-    agent.session_store.save(agent.session)
-
-    resumed = build_agent(tmp_path, session_id=sid)
-
-    assert resumed.resume_state["status"] == "schema-mismatch"
-    assert resumed.recovery_decision["decision"] == "refuse"
-    result = resumed.execute_tool("write_file", {"path": "blocked.txt", "content": "no\n"})
-    assert result.metadata["tool_error_code"] == "manual_review_required"
-    assert not (tmp_path / "blocked.txt").exists()
-
-
-def test_action_journal_schema_mismatch_refuses_mutation(tmp_path):
-    agent = build_agent(tmp_path)
-    sid = session_id(agent)
-    agent.session["action_journal"] = {"schema_version": "legacy-journal", "items": {}}
-    agent.session_store.save(agent.session)
-
-    resumed = build_agent(tmp_path, session_id=sid)
-
-    assert resumed.recovery_decision["decision"] == "refuse"
-    assert resumed.recovery_decision["reason"] == "action journal schema mismatch"
-    result = resumed.execute_tool("write_file", {"path": "blocked.txt", "content": "no\n"})
-    assert result.metadata["tool_error_code"] == "manual_review_required"
-    assert not (tmp_path / "blocked.txt").exists()
-
-
-def test_crash_after_checkpoint_keeps_resumable_checkpoint(tmp_path):
-    agent = build_agent(
-        tmp_path,
-        outputs=["<final>first result</final>"],
-        fault_injection="after_checkpoint_before_final",
-    )
-    sid = session_id(agent)
-
-    with pytest.raises(InjectedCrash, match="after_checkpoint_before_final"):
-        agent.ask("finish the task")
-
-    checkpoint_id = agent.session["checkpoints"]["current_id"]
-    assert checkpoint_id
-
-    resumed = build_agent(tmp_path, outputs=["<final>resumed result</final>"], session_id=sid)
-    assert resumed.current_checkpoint()["checkpoint_id"] == checkpoint_id
-    assert resumed.ask("continue") == "resumed result"
-
-
-def test_model_failure_writes_trace_and_report(tmp_path):
-    class FailingModel(FakeModelClient):
-        def complete(self, prompt, max_new_tokens, **kwargs):
-            raise TimeoutError("provider timeout with secret-like value")
-
-    workspace = WorkspaceContext.build(tmp_path, repo_root_override=tmp_path)
-    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
-    agent = Page(
-        FailingModel([]),
-        workspace,
-        SessionStore(tmp_path / ".page" / "sessions"),
-        approval_policy="auto",
-    )
-
-    answer = agent.ask("inspect the workspace")
-
-    assert "TimeoutError" in answer
-    report = agent.run_store.load_report(agent.current_task_state.run_id)
-    assert report["status"] == "failed"
-    assert report["stop_reason"] == "model_error"
-    events = [
-        json.loads(line)
-        for line in agent.run_store.trace_path(agent.current_task_state.run_id).read_text(encoding="utf-8").splitlines()
-    ]
-    assert any(event["event"] == "model_failed" for event in events)
````

## `tests/test_agent_loop.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_agent_loop.py
+++ /dev/null
@@ -1,37 +0,0 @@
-from page import FakeModelClient, Page, SessionStore, WorkspaceContext
-from page.agent_loop import AgentLoop
-
-
-def build_agent(tmp_path, outputs):
-    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
-    workspace = WorkspaceContext.build(tmp_path)
-    store = SessionStore(tmp_path / ".page" / "sessions")
-    return Page(
-        model_client=FakeModelClient(outputs),
-        workspace=workspace,
-        session_store=store,
-        approval_policy="auto",
-    )
-
-
-def test_agent_loop_runs_same_control_flow_as_pico_ask(tmp_path):
-    (tmp_path / "hello.txt").write_text("alpha\n", encoding="utf-8")
-    agent = build_agent(
-        tmp_path,
-        [
-            '<tool>{"name":"read_file","args":{"path":"hello.txt","start":1,"end":1}}</tool>',
-            "<final>Done.</final>",
-        ],
-    )
-
-    answer = AgentLoop(agent).run("Inspect hello.txt")
-
-    assert answer == "Done."
-    assert agent.current_task_state.status == "completed"
-    assert agent.run_store.report_path(agent.current_task_state.run_id).exists()
-
-
-def test_pico_ask_delegates_to_agent_loop(tmp_path):
-    agent = build_agent(tmp_path, ["<final>Facade works.</final>"])
-
-    assert agent.ask("Use facade") == "Facade works."
````

## `tests/test_allowed_tools.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_allowed_tools.py
+++ /dev/null
@@ -1,108 +0,0 @@
-import json
-
-import pytest
-
-from page import FakeModelClient, Page, SessionStore, WorkspaceContext
-from page.evaluation.evaluator import BenchmarkEvaluator, validate_benchmark
-
-
-def build_agent(tmp_path, allowed_tools=None):
-    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
-    workspace = WorkspaceContext.build(tmp_path)
-    store = SessionStore(tmp_path / ".page" / "sessions")
-    return Page(
-        model_client=FakeModelClient(["<final>Done.</final>"]),
-        workspace=workspace,
-        session_store=store,
-        approval_policy="auto",
-        allowed_tools=allowed_tools,
-    )
-
-
-def test_allowed_tools_filter_prompt_and_reject_direct_execution(tmp_path):
-    agent = build_agent(tmp_path, allowed_tools=["read_file"])
-
-    prompt = agent.prompt("Read the README")
-
-    assert "- read_file(" in prompt
-    assert "- run_shell(" not in prompt
-    assert agent.run_tool("run_shell", {"command": "echo hi", "timeout": 20}) == "error: tool 'run_shell' is not allowed in this run"
-
-
-def test_allowed_tools_reject_unknown_tool_at_construction(tmp_path):
-    with pytest.raises(ValueError, match="unknown allowed tool"):
-        build_agent(tmp_path, allowed_tools=["read_file", "missing_tool"])
-
-
-def test_validate_benchmark_rejects_unknown_allowed_tool(tmp_path):
-    fixture = tmp_path / "bench_repo_readme"
-    fixture.mkdir()
-    (fixture / "README.md").write_text("demo\n", encoding="utf-8")
-
-    benchmark = {
-        "schema_version": 1,
-        "tasks": [
-            {
-                "id": "bad_allowed_tool",
-                "prompt": "Inspect README.",
-                "fixture_repo": "bench_repo_readme",
-                "allowed_tools": ["read_file", "missing_tool"],
-                "step_budget": 1,
-                "expected_artifact": "README.md",
-                "verifier": "python -c 'print(1)'",
-                "category": "contract",
-            }
-        ],
-    }
-
-    with pytest.raises(ValueError, match="unknown allowed_tools entry"):
-        validate_benchmark(benchmark, repo_root=tmp_path)
-
-
-def test_benchmark_evaluator_applies_allowed_tools_to_runtime_prompt(tmp_path):
-    fixture = tmp_path / "bench_repo_readme"
-    fixture.mkdir()
-    (fixture / "README.md").write_text("demo\n", encoding="utf-8")
-    benchmark_dir = tmp_path / "benchmarks"
-    benchmark_dir.mkdir()
-    benchmark_path = benchmark_dir / "benchmark.json"
-    benchmark_path.write_text(
-        json.dumps(
-            {
-                "schema_version": 1,
-                "tasks": [
-                    {
-                        "id": "prompt_allowlist",
-                        "prompt": "Inspect README.",
-                        "fixture_repo": "bench_repo_readme",
-                        "allowed_tools": ["read_file"],
-                        "step_budget": 1,
-                        "expected_artifact": "README.md",
-                        "verifier": "python -c 'import pathlib; assert pathlib.Path(\"README.md\").exists()'",
-                        "category": "contract",
-                    }
-                ],
-            }
-        ),
-        encoding="utf-8",
-    )
-
-    captured_clients = []
-
-    class CaptureModelClient(FakeModelClient):
-        def __init__(self):
-            super().__init__(["<final>Done.</final>"])
-            captured_clients.append(self)
-
-    evaluator = BenchmarkEvaluator(
-        benchmark_path=benchmark_path,
-        artifact_path=tmp_path / "artifact.json",
-        workspace_root=tmp_path / "workspaces",
-        model_client_factory=lambda task, workspace: CaptureModelClient(),
-    )
-
-    row = evaluator.run_task(evaluator.load()["tasks"][0])
-
-    assert row["status"] == "pass"
-    assert "- read_file(" in captured_clients[0].prompts[0]
-    assert "- run_shell(" not in captured_clients[0].prompts[0]
````

## `tests/test_checkpoint.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_checkpoint.py
+++ /dev/null
@@ -1,447 +0,0 @@
-import json
-
-from page import FakeModelClient, Page, SessionStore, WorkspaceContext
-from page.checkpoint import (
-    CHECKPOINT_FULL_VALID_STATUS,
-    CHECKPOINT_NONE_STATUS,
-    CHECKPOINT_SCHEMA_MISMATCH_STATUS,
-    CHECKPOINT_SCHEMA_VERSION,
-    current_runtime_identity,
-    evaluate_resume_state,
-)
-
-
-def build_workspace(tmp_path):
-    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
-    return WorkspaceContext.build(tmp_path)
-
-
-def build_agent(tmp_path, outputs=None, **kwargs):
-    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
-    workspace = WorkspaceContext.build(tmp_path)
-    store = SessionStore(tmp_path / ".page" / "sessions")
-    return Page(
-        model_client=FakeModelClient(outputs or []),
-        workspace=workspace,
-        session_store=store,
-        approval_policy=kwargs.pop("approval_policy", "auto"),
-        **kwargs,
-    )
-
-
-def test_current_runtime_identity_captures_execution_contract(tmp_path):
-    agent = build_agent(tmp_path, max_steps=9, max_new_tokens=1024, read_only=True)
-
-    identity = current_runtime_identity(agent)
-
-    assert identity["session_id"] == agent.session["id"]
-    assert identity["cwd"] == str(tmp_path)
-    assert identity["read_only"] is True
-    assert identity["max_steps"] == 9
-    assert identity["max_new_tokens"] == 1024
-    assert identity["workspace_fingerprint"] == agent.workspace.fingerprint()
-    assert identity["tool_signature"] == agent.tool_signature()
-
-
-def test_evaluate_resume_state_distinguishes_no_checkpoint_full_valid_and_schema_mismatch(tmp_path):
-    agent = build_agent(tmp_path)
-
-    assert evaluate_resume_state(agent)["status"] == CHECKPOINT_NONE_STATUS
-
-    identity = current_runtime_identity(agent)
-    agent.session["checkpoints"] = {
-        "current_id": "ckpt_valid",
-        "items": {
-            "ckpt_valid": {
-                "checkpoint_id": "ckpt_valid",
-                "schema_version": CHECKPOINT_SCHEMA_VERSION,
-                "key_files": [],
-                "runtime_identity": identity,
-            }
-        },
-    }
-    assert evaluate_resume_state(agent)["status"] == CHECKPOINT_FULL_VALID_STATUS
-
-    agent.session["checkpoints"]["items"]["ckpt_valid"]["schema_version"] = "old"
-    assert evaluate_resume_state(agent)["status"] == CHECKPOINT_SCHEMA_MISMATCH_STATUS
-
-
-def test_agent_saves_and_resumes_session(tmp_path):
-    agent = build_agent(tmp_path, ["<final>First pass.</final>"])
-    assert agent.ask("Start a session") == "First pass."
-
-    resumed = Page.from_session(
-        model_client=FakeModelClient(["<final>Resumed.</final>"]),
-        workspace=agent.workspace,
-        session_store=agent.session_store,
-        session_id=agent.session["id"],
-        approval_policy="auto",
-    )
-
-    assert resumed.session["history"][0]["content"] == "Start a session"
-    assert resumed.ask("Continue") == "Resumed."
-
-
-def test_agent_creates_checkpoint_when_context_reduction_happens_and_artifacts_only_reference_it(tmp_path):
-    agent = build_agent(tmp_path, ["<final>Done after checkpoint.</final>"])
-    for index in range(10):
-        agent.record(
-            {
-                "role": "user" if index % 2 == 0 else "assistant",
-                "content": f"history-{index}-" + ("A" * 260),
-                "created_at": f"2026-04-07T10:{index:02d}:00+00:00",
-            }
-        )
-    agent.memory.append_note("checkpoint note " + ("B" * 220), tags=("checkpoint",), created_at="2026-04-07T11:00:00+00:00")
-    agent.context_manager.total_budget = 900
-    agent.context_manager.section_budgets = {
-        "prefix": 120,
-        "memory": 120,
-        "relevant_memory": 120,
-        "history": 160,
-    }
-
-    assert agent.ask("Resume the long task") == "Done after checkpoint."
-
-    checkpoint_state = agent.session["checkpoints"]
-    checkpoint = checkpoint_state["items"][checkpoint_state["current_id"]]
-    assert checkpoint["checkpoint_id"] == checkpoint_state["current_id"]
-    assert checkpoint["schema_version"] == "phase1-v1"
-    assert checkpoint["current_goal"] == "Resume the long task"
-    assert checkpoint["key_files"] == []
-    assert checkpoint["current_blocker"] == ""
-    assert checkpoint["next_step"]
-
-    task_state = json.loads(agent.run_store.task_state_path(agent.current_task_state).read_text(encoding="utf-8"))
-    report = json.loads(agent.run_store.report_path(agent.current_task_state).read_text(encoding="utf-8"))
-    trace_events = [
-        json.loads(line)
-        for line in agent.run_store.trace_path(agent.current_task_state).read_text(encoding="utf-8").splitlines()
-    ]
-
-    assert task_state["checkpoint_id"] == checkpoint["checkpoint_id"]
-    assert report["checkpoint_id"] == checkpoint["checkpoint_id"]
-    assert report["task_state"]["checkpoint_id"] == checkpoint["checkpoint_id"]
-    assert "current_goal" not in task_state
-    assert "current_goal" not in report
-    checkpoint_events = [event for event in trace_events if event["event"] == "checkpoint_created"]
-    assert checkpoint_events
-    assert checkpoint_events[-1]["checkpoint_id"] == checkpoint["checkpoint_id"]
-    assert "current_goal" not in checkpoint_events[-1]
-
-
-def test_resume_prompt_uses_checkpoint_state_not_just_history(tmp_path):
-    agent = build_agent(tmp_path, ["<final>checkpoint ready.</final>"])
-    agent.session["checkpoints"] = {
-        "current_id": "ckpt_manual",
-        "items": {
-            "ckpt_manual": {
-                "checkpoint_id": "ckpt_manual",
-                "parent_checkpoint_id": "",
-                "schema_version": "phase1-v1",
-                "created_at": "2026-04-14T09:00:00+00:00",
-                "current_goal": "Fix failing resume flow",
-                "completed": ["Read runtime.py"],
-                "excluded": ["Do not add branch summary"],
-                "current_blocker": "Need to re-anchor stale file facts",
-                "next_step": "Re-read runtime.py and refresh the checkpoint",
-                "key_files": [{"path": "runtime.py", "freshness": "abc"}],
-                "freshness": {"runtime.py": "abc"},
-                "summary": "Resume from the latest checkpoint",
-                "runtime_identity": {"workspace_fingerprint": "old-fingerprint"},
-            }
-        },
-    }
-    agent.session_store.save(agent.session)
-
-    resumed = Page.from_session(
-        model_client=FakeModelClient(["<final>Resumed.</final>"]),
-        workspace=build_workspace(tmp_path),
-        session_store=agent.session_store,
-        session_id=agent.session["id"],
-        approval_policy="auto",
-    )
-
-    assert resumed.ask("Continue the task") == "Resumed."
-
-    prompt = resumed.model_client.prompts[-1]
-    assert "Task checkpoint:" in prompt
-    assert "Current goal: Fix failing resume flow" in prompt
-    assert "Current blocker: Need to re-anchor stale file facts" in prompt
-    assert "Next step: Re-read runtime.py and refresh the checkpoint" in prompt
-
-
-def test_resume_invalidates_stale_file_summaries_and_marks_partial_stale(tmp_path):
-    file_path = tmp_path / "runtime.py"
-    file_path.write_text("alpha\n", encoding="utf-8")
-    agent = build_agent(tmp_path, ["<final>checkpoint ready.</final>"])
-    agent.memory.set_file_summary("runtime.py", "runtime.py: alpha")
-    freshness = agent.memory.to_dict()["file_summaries"]["runtime.py"]["freshness"]
-    agent.session["checkpoints"] = {
-        "current_id": "ckpt_stale",
-        "items": {
-            "ckpt_stale": {
-                "checkpoint_id": "ckpt_stale",
-                "parent_checkpoint_id": "",
-                "schema_version": "phase1-v1",
-                "created_at": "2026-04-14T09:00:00+00:00",
-                "current_goal": "Fix stale summary handling",
-                "completed": [],
-                "excluded": [],
-                "current_blocker": "",
-                "next_step": "Re-read runtime.py",
-                "key_files": [{"path": "runtime.py", "freshness": freshness}],
-                "freshness": {"runtime.py": freshness},
-                "summary": "runtime.py is important",
-                "runtime_identity": {"workspace_fingerprint": agent.workspace.fingerprint()},
-            }
-        },
-    }
-    agent.session_store.save(agent.session)
-    file_path.write_text("beta\n", encoding="utf-8")
-
-    resumed = Page.from_session(
-        model_client=FakeModelClient(["<final>Resumed.</final>"]),
-        workspace=build_workspace(tmp_path),
-        session_store=agent.session_store,
-        session_id=agent.session["id"],
-        approval_policy="auto",
-    )
-
-    assert resumed.ask("Continue the task") == "Resumed."
-
-    assert "runtime.py" not in resumed.memory.to_dict()["file_summaries"]
-    assert resumed.last_prompt_metadata["resume_status"] == "partial-stale"
-    assert resumed.last_prompt_metadata["stale_summary_invalidations"] == 1
-
-
-def test_resume_marks_workspace_mismatch_when_checkpoint_runtime_identity_is_stale(tmp_path):
-    agent = build_agent(tmp_path, ["<final>checkpoint ready.</final>"])
-    agent.session["checkpoints"] = {
-        "current_id": "ckpt_workspace",
-        "items": {
-            "ckpt_workspace": {
-                "checkpoint_id": "ckpt_workspace",
-                "parent_checkpoint_id": "",
-                "schema_version": "phase1-v1",
-                "created_at": "2026-04-14T09:00:00+00:00",
-                "current_goal": "Continue after drift",
-                "completed": [],
-                "excluded": [],
-                "current_blocker": "",
-                "next_step": "Rebuild runtime state",
-                "key_files": [],
-                "freshness": {},
-                "summary": "workspace changed",
-                "runtime_identity": {"workspace_fingerprint": "outdated-fingerprint"},
-            }
-        },
-    }
-    agent.session_store.save(agent.session)
-
-    resumed = Page.from_session(
-        model_client=FakeModelClient(["<final>Resumed.</final>"]),
-        workspace=build_workspace(tmp_path),
-        session_store=agent.session_store,
-        session_id=agent.session["id"],
-        approval_policy="auto",
-    )
-
-    assert resumed.ask("Continue the task") == "Resumed."
-    assert resumed.last_prompt_metadata["resume_status"] == "workspace-mismatch"
-
-
-def test_resume_marks_schema_mismatch_when_checkpoint_version_is_incompatible(tmp_path):
-    agent = build_agent(tmp_path, ["<final>checkpoint ready.</final>"])
-    agent.session["checkpoints"] = {
-        "current_id": "ckpt_schema",
-        "items": {
-            "ckpt_schema": {
-                "checkpoint_id": "ckpt_schema",
-                "parent_checkpoint_id": "",
-                "schema_version": "legacy-v0",
-                "created_at": "2026-04-14T09:00:00+00:00",
-                "current_goal": "Continue after schema change",
-                "completed": [],
-                "excluded": [],
-                "current_blocker": "",
-                "next_step": "Migrate checkpoint",
-                "key_files": [],
-                "freshness": {},
-                "summary": "schema changed",
-                "runtime_identity": {"workspace_fingerprint": agent.workspace.fingerprint()},
-            }
-        },
-    }
-    agent.session_store.save(agent.session)
-
-    resumed = Page.from_session(
-        model_client=FakeModelClient(["<final>Resumed.</final>"]),
-        workspace=build_workspace(tmp_path),
-        session_store=agent.session_store,
-        session_id=agent.session["id"],
-        approval_policy="auto",
-    )
-
-    assert resumed.ask("Continue the task") == "Resumed."
-    assert resumed.last_prompt_metadata["resume_status"] == "schema-mismatch"
-
-
-def test_resume_marks_no_checkpoint_when_session_has_no_checkpoint_state(tmp_path):
-    agent = build_agent(tmp_path, ["<final>checkpoint ready.</final>"])
-    agent.session.pop("checkpoints", None)
-    agent.session_store.save(agent.session)
-
-    resumed = Page.from_session(
-        model_client=FakeModelClient(["<final>Resumed.</final>"]),
-        workspace=build_workspace(tmp_path),
-        session_store=agent.session_store,
-        session_id=agent.session["id"],
-        approval_policy="auto",
-    )
-
-    assert resumed.ask("Continue the task") == "Resumed."
-    assert resumed.last_prompt_metadata["resume_status"] == "no-checkpoint"
-    assert "Task checkpoint:" not in resumed.model_client.prompts[-1]
-
-
-def test_freshness_mismatch_creates_checkpoint_before_model_completion(tmp_path):
-    file_path = tmp_path / "runtime.py"
-    file_path.write_text("alpha\n", encoding="utf-8")
-    agent = build_agent(tmp_path, ["<final>Resumed.</final>"])
-    agent.memory.set_file_summary("runtime.py", "runtime.py: alpha")
-    freshness = agent.memory.to_dict()["file_summaries"]["runtime.py"]["freshness"]
-    agent.session["checkpoints"] = {
-        "current_id": "ckpt_freshness",
-        "items": {
-            "ckpt_freshness": {
-                "checkpoint_id": "ckpt_freshness",
-                "parent_checkpoint_id": "",
-                "schema_version": "phase1-v1",
-                "created_at": "2026-04-14T09:00:00+00:00",
-                "current_goal": "Handle freshness mismatch",
-                "completed": [],
-                "excluded": [],
-                "current_blocker": "",
-                "next_step": "Re-read runtime.py",
-                "key_files": [{"path": "runtime.py", "freshness": freshness}],
-                "freshness": {"runtime.py": freshness},
-                "summary": "runtime.py changed",
-                "runtime_identity": {"workspace_fingerprint": agent.workspace.fingerprint()},
-            }
-        },
-    }
-    agent.session_store.save(agent.session)
-    file_path.write_text("beta\n", encoding="utf-8")
-
-    assert agent.ask("Continue the task") == "Resumed."
-
-    trace_events = [
-        json.loads(line)
-        for line in agent.run_store.trace_path(agent.current_task_state).read_text(encoding="utf-8").splitlines()
-    ]
-    checkpoint_events = [event for event in trace_events if event["event"] == "checkpoint_created"]
-
-    assert checkpoint_events
-    assert checkpoint_events[0]["trigger"] == "freshness_mismatch"
-
-
-def test_runtime_identity_persists_key_execution_metadata(tmp_path):
-    workspace = build_workspace(tmp_path)
-    store = SessionStore(tmp_path / ".page" / "sessions")
-    agent = Page(
-        model_client=FakeModelClient(["<final>Done.</final>"]),
-        workspace=workspace,
-        session_store=store,
-        approval_policy="never",
-        max_steps=9,
-        max_new_tokens=1024,
-        feature_flags={"memory": True, "relevant_memory": False},
-    )
-
-    runtime_identity = agent.session["runtime_identity"]
-
-    assert runtime_identity["session_id"] == agent.session["id"]
-    assert runtime_identity["cwd"] == str(tmp_path)
-    assert runtime_identity["approval_policy"] == "never"
-    assert runtime_identity["read_only"] is False
-    assert runtime_identity["max_steps"] == 9
-    assert runtime_identity["max_new_tokens"] == 1024
-    assert runtime_identity["feature_flags"]["memory"] is True
-    assert runtime_identity["feature_flags"]["relevant_memory"] is False
-    assert runtime_identity["shell_env_allowlist"] == list(agent.shell_env_allowlist)
-
-
-def test_resume_records_runtime_identity_mismatch_fields_in_metadata_and_trace(tmp_path):
-    agent = build_agent(tmp_path, ["<final>checkpoint ready.</final>"])
-    agent.session["checkpoints"] = {
-        "current_id": "ckpt_identity",
-        "items": {
-            "ckpt_identity": {
-                "checkpoint_id": "ckpt_identity",
-                "parent_checkpoint_id": "",
-                "schema_version": "phase1-v1",
-                "created_at": "2026-04-14T09:00:00+00:00",
-                "current_goal": "Resume with a different runtime identity",
-                "completed": [],
-                "excluded": [],
-                "current_blocker": "",
-                "next_step": "Rebuild runtime identity",
-                "key_files": [],
-                "freshness": {},
-                "summary": "identity changed",
-                "runtime_identity": {
-                    "workspace_fingerprint": agent.workspace.fingerprint(),
-                    "approval_policy": "auto",
-                    "read_only": False,
-                    "max_steps": 6,
-                    "max_new_tokens": 512,
-                    "model": "old-model",
-                    "model_client": "FakeModelClient",
-                    "feature_flags": {"memory": True, "relevant_memory": True},
-                    "shell_env_allowlist": ["PATH"],
-                    "session_id": agent.session["id"],
-                    "cwd": str(tmp_path),
-                },
-            }
-        },
-    }
-    agent.session_store.save(agent.session)
-
-    resumed = Page.from_session(
-        model_client=FakeModelClient(["<final>Resumed.</final>"]),
-        workspace=build_workspace(tmp_path),
-        session_store=agent.session_store,
-        session_id=agent.session["id"],
-        approval_policy="never",
-        max_steps=9,
-        max_new_tokens=1024,
-        feature_flags={"memory": True, "relevant_memory": False},
-    )
-
-    resumed.ask("Continue the task")
-
-    assert resumed.last_prompt_metadata["resume_status"] == "workspace-mismatch"
-    assert resumed.last_prompt_metadata["runtime_identity_mismatch_fields"] == [
-        "approval_policy",
-        "feature_flags",
-        "max_new_tokens",
-        "max_steps",
-        "model",
-        "shell_env_allowlist",
-    ]
-
-    trace_events = [
-        json.loads(line)
-        for line in resumed.run_store.trace_path(resumed.current_task_state).read_text(encoding="utf-8").splitlines()
-    ]
-    mismatch_events = [event for event in trace_events if event["event"] == "runtime_identity_mismatch"]
-    assert mismatch_events
-    assert mismatch_events[0]["fields"] == [
-        "approval_policy",
-        "feature_flags",
-        "max_new_tokens",
-        "max_steps",
-        "model",
-        "shell_env_allowlist",
-    ]
````

## `tests/test_cli.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_cli.py
+++ /dev/null
@@ -1,386 +0,0 @@
-import os
-import subprocess
-import sys
-from unittest.mock import patch
-
-import page as page_pkg
-from page import FakeModelClient, Page, SessionStore, WorkspaceContext, build_welcome
-
-
-def build_workspace(tmp_path):
-    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
-    return WorkspaceContext.build(tmp_path)
-
-
-def build_agent(tmp_path, outputs, **kwargs):
-    workspace = build_workspace(tmp_path)
-    store = SessionStore(tmp_path / ".page" / "sessions")
-    approval_policy = kwargs.pop("approval_policy", "auto")
-    return Page(
-        model_client=FakeModelClient(outputs),
-        workspace=workspace,
-        session_store=store,
-        approval_policy=approval_policy,
-        **kwargs,
-    )
-
-
-def test_welcome_screen_keeps_box_shape_for_long_paths(tmp_path):
-    deep = tmp_path / "very" / "long" / "path" / "for" / "the" / "pico" / "agent" / "welcome" / "screen"
-    deep.mkdir(parents=True)
-    agent = build_agent(deep, [])
-
-    welcome = build_welcome(agent, model="qwen3.5:4b", host="http://127.0.0.1:11434")
-    lines = welcome.splitlines()
-
-    assert len(lines) >= 5
-    assert len({len(line) for line in lines}) == 1
-    assert "..." in welcome
-    assert "(  o o  )" in welcome
-    assert "MINI-CODING-AGENT" not in welcome
-    assert "MINI CODING AGENT" not in welcome
-    assert "page" in welcome
-    assert "local coding agent" in welcome
-    assert "// READY" not in welcome
-    assert "SLASH" not in welcome
-    assert "READY      " not in welcome
-    assert "commands: Commands:" not in welcome
-
-
-def test_build_agent_uses_openai_provider_and_model_override(tmp_path):
-    args = type(
-        "Args",
-        (),
-        {
-            "cwd": str(tmp_path),
-            "provider": "openai",
-            "model": "override-model",
-            "base_url": None,
-            "host": "http://127.0.0.1:11434",
-            "ollama_timeout": 300,
-            "temperature": 0.2,
-            "top_p": 0.9,
-            "resume": None,
-            "approval": "ask",
-            "secret_env_names": [],
-            "max_steps": 6,
-            "max_new_tokens": 512,
-        },
-    )()
-
-    with patch.dict(
-        os.environ,
-        {
-            "OPENAI_API_BASE": "https://www.right.codes/codex/v1",
-            "OPENAI_API_KEY": "sk-test",
-            "OPENAI_MODEL": "env-model",
-        },
-        clear=False,
-    ):
-        with patch(
-            "page.cli.OllamaModelClient",
-            side_effect=AssertionError("ollama client should not be used"),
-        ), patch("page.cli.OpenAICompatibleModelClient") as mock_openai:
-            fake_client = mock_openai.return_value
-            agent = page_pkg.build_agent(args)
-
-    mock_openai.assert_called_once()
-    assert mock_openai.call_args.kwargs["model"] == "override-model"
-    assert mock_openai.call_args.kwargs["base_url"] == "https://www.right.codes/codex/v1"
-    assert mock_openai.call_args.kwargs["api_key"] == "sk-test"
-    assert agent.model_client is fake_client
-
-
-def test_build_agent_uses_right_codes_shared_key_for_openai_provider(tmp_path):
-    args = type(
-        "Args",
-        (),
-        {
-            "cwd": str(tmp_path),
-            "provider": "openai",
-            "model": None,
-            "base_url": None,
-            "host": "http://127.0.0.1:11434",
-            "ollama_timeout": 300,
-            "openai_timeout": 300,
-            "temperature": 0.2,
-            "top_p": 0.9,
-            "resume": None,
-            "approval": "ask",
-            "secret_env_names": [],
-            "max_steps": 6,
-            "max_new_tokens": 512,
-        },
-    )()
-
-    with patch.dict(os.environ, {"PAGE_RIGHT_CODES_API_KEY": "sk-right-codes"}, clear=True):
-        with patch(
-            "page.cli.OllamaModelClient",
-            side_effect=AssertionError("ollama client should not be used"),
-        ), patch("page.cli.OpenAICompatibleModelClient") as mock_openai:
-            fake_client = mock_openai.return_value
-            agent = page_pkg.build_agent(args)
-
-    mock_openai.assert_called_once()
-    assert mock_openai.call_args.kwargs["api_key"] == "sk-right-codes"
-    assert agent.model_client is fake_client
-
-
-def test_build_arg_parser_leaves_provider_unset_for_runtime_resolution(tmp_path):
-    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path)])
-
-    assert args.provider is None
-
-
-def test_build_arg_parser_accepts_anthropic_provider(tmp_path):
-    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--provider", "anthropic"])
-
-    assert args.provider == "anthropic"
-
-
-def test_build_arg_parser_accepts_deepseek_provider(tmp_path):
-    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--provider", "deepseek"])
-
-    assert args.provider == "deepseek"
-
-
-def test_build_agent_uses_project_env_provider_when_cli_omitted(tmp_path):
-    (tmp_path / ".env").write_text(
-        "\n".join(
-            [
-                "PAGE_PROVIDER=openai",
-                "PAGE_OPENAI_API_BASE=https://www.right.codes/codex/v1",
-                "PAGE_OPENAI_API_KEY=sk-project-openai",
-                "PAGE_OPENAI_MODEL=gpt-5.4",
-                "PAGE_DEEPSEEK_API_KEY=sk-project-deepseek",
-            ]
-        )
-        + "\n",
-        encoding="utf-8",
-    )
-    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path)])
-
-    with patch.dict(os.environ, {}, clear=True):
-        with patch(
-            "page.cli.OllamaModelClient",
-            side_effect=AssertionError("ollama client should not be used"),
-        ), patch(
-            "page.cli.AnthropicCompatibleModelClient",
-            side_effect=AssertionError("deepseek client should not be used"),
-        ), patch("page.cli.OpenAICompatibleModelClient") as mock_openai:
-            fake_client = mock_openai.return_value
-            agent = page_pkg.build_agent(args)
-
-    mock_openai.assert_called_once()
-    assert mock_openai.call_args.kwargs["model"] == "gpt-5.4"
-    assert mock_openai.call_args.kwargs["base_url"] == "https://www.right.codes/codex/v1"
-    assert mock_openai.call_args.kwargs["api_key"] == "sk-project-openai"
-    assert agent.model_client is fake_client
-
-
-def test_build_agent_prefers_cli_provider_over_project_env_provider(tmp_path):
-    (tmp_path / ".env").write_text(
-        "\n".join(
-            [
-                "PAGE_PROVIDER=openai",
-                "PAGE_OPENAI_API_KEY=sk-project-openai",
-                "PAGE_DEEPSEEK_API_BASE=https://api.deepseek.com/anthropic",
-                "PAGE_DEEPSEEK_API_KEY=sk-project-deepseek",
-                "PAGE_DEEPSEEK_MODEL=deepseek-v4-pro",
-            ]
-        )
-        + "\n",
-        encoding="utf-8",
-    )
-    args = page_pkg.build_arg_parser().parse_args(
-        ["--cwd", str(tmp_path), "--provider", "deepseek"]
-    )
-
-    with patch.dict(os.environ, {}, clear=True):
-        with patch(
-            "page.cli.OllamaModelClient",
-            side_effect=AssertionError("ollama client should not be used"),
-        ), patch(
-            "page.cli.OpenAICompatibleModelClient",
-            side_effect=AssertionError("openai client should not be used"),
-        ), patch("page.cli.AnthropicCompatibleModelClient") as mock_anthropic:
-            fake_client = mock_anthropic.return_value
-            agent = page_pkg.build_agent(args)
-
-    mock_anthropic.assert_called_once()
-    assert mock_anthropic.call_args.kwargs["model"] == "deepseek-v4-pro"
-    assert mock_anthropic.call_args.kwargs["base_url"] == "https://api.deepseek.com/anthropic"
-    assert mock_anthropic.call_args.kwargs["api_key"] == "sk-project-deepseek"
-    assert agent.model_client is fake_client
-
-
-def test_build_agent_uses_anthropic_provider_and_openai_key_fallback(tmp_path):
-    args = type(
-        "Args",
-        (),
-        {
-            "cwd": str(tmp_path),
-            "provider": "anthropic",
-            "model": "claude-sonnet-4-5-20250929",
-            "base_url": None,
-            "host": "http://127.0.0.1:11434",
-            "ollama_timeout": 300,
-            "openai_timeout": 300,
-            "temperature": 0.2,
-            "top_p": 0.9,
-            "resume": None,
-            "approval": "ask",
-            "secret_env_names": [],
-            "max_steps": 6,
-            "max_new_tokens": 512,
-        },
-    )()
-
-    with patch.dict(
-        os.environ,
-        {
-            "OPENAI_API_KEY": "sk-openai-fallback",
-        },
-        clear=True,
-    ):
-        with patch(
-            "page.cli.OllamaModelClient",
-            side_effect=AssertionError("ollama client should not be used"),
-        ), patch(
-            "page.cli.OpenAICompatibleModelClient",
-            side_effect=AssertionError("openai client should not be used"),
-        ), patch("page.cli.AnthropicCompatibleModelClient") as mock_anthropic:
-            fake_client = mock_anthropic.return_value
-            agent = page_pkg.build_agent(args)
-
-    mock_anthropic.assert_called_once()
-    assert mock_anthropic.call_args.kwargs["model"] == "claude-sonnet-4-5-20250929"
-    assert mock_anthropic.call_args.kwargs["base_url"] == "https://www.right.codes/claude/v1"
-    assert mock_anthropic.call_args.kwargs["api_key"] == "sk-openai-fallback"
-    assert agent.model_client is fake_client
-
-
-def test_build_agent_uses_anthropic_default_model_when_env_is_missing(tmp_path):
-    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--provider", "anthropic"])
-
-    with patch.dict(
-        os.environ,
-        {},
-        clear=False,
-    ):
-        os.environ.pop("ANTHROPIC_MODEL", None)
-        with patch("page.cli.AnthropicCompatibleModelClient") as mock_anthropic:
-            page_pkg.build_agent(args)
-
-    assert mock_anthropic.call_args.kwargs["model"] == "claude-sonnet-4-6"
-
-
-def test_build_agent_uses_deepseek_provider_and_env_configuration(tmp_path):
-    (tmp_path / ".env").write_text(
-        "\n".join(
-            [
-                "PAGE_DEEPSEEK_API_BASE=https://api.deepseek.com/anthropic",
-                "PAGE_DEEPSEEK_API_KEY=sk-project-deepseek",
-                "PAGE_DEEPSEEK_MODEL=deepseek-v4-pro",
-            ]
-        )
-        + "\n",
-        encoding="utf-8",
-    )
-    args = type(
-        "Args",
-        (),
-        {
-            "cwd": str(tmp_path),
-            "provider": "deepseek",
-            "model": None,
-            "base_url": None,
-            "host": "http://127.0.0.1:11434",
-            "ollama_timeout": 300,
-            "openai_timeout": 300,
-            "temperature": 0.2,
-            "top_p": 0.9,
-            "resume": None,
-            "approval": "ask",
-            "secret_env_names": [],
-            "max_steps": 6,
-            "max_new_tokens": 512,
-        },
-    )()
-
-    with patch.dict(
-        os.environ,
-        {
-            "DEEPSEEK_API_BASE": "https://legacy.deepseek.example/anthropic",
-            "DEEPSEEK_API_KEY": "sk-legacy-deepseek",
-            "DEEPSEEK_MODEL": "legacy-deepseek-model",
-            "ANTHROPIC_API_KEY": "sk-anthropic",
-            "OPENAI_API_KEY": "sk-openai",
-        },
-        clear=True,
-    ):
-        with patch(
-            "page.cli.OllamaModelClient",
-            side_effect=AssertionError("ollama client should not be used"),
-        ), patch(
-            "page.cli.OpenAICompatibleModelClient",
-            side_effect=AssertionError("openai client should not be used"),
-        ), patch("page.cli.AnthropicCompatibleModelClient") as mock_anthropic:
-            fake_client = mock_anthropic.return_value
-            agent = page_pkg.build_agent(args)
-
-    mock_anthropic.assert_called_once()
-    assert mock_anthropic.call_args.kwargs["model"] == "deepseek-v4-pro"
-    assert mock_anthropic.call_args.kwargs["base_url"] == "https://api.deepseek.com/anthropic"
-    assert mock_anthropic.call_args.kwargs["api_key"] == "sk-project-deepseek"
-    assert agent.model_client is fake_client
-
-
-def test_build_agent_uses_deepseek_default_model_when_env_is_missing(tmp_path):
-    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--provider", "deepseek"])
-
-    with patch.dict(os.environ, {"DEEPSEEK_API_KEY": "sk-deepseek"}, clear=True):
-        with patch("page.cli.AnthropicCompatibleModelClient") as mock_anthropic:
-            page_pkg.build_agent(args)
-
-    assert mock_anthropic.call_args.kwargs["model"] == "deepseek-v4-pro"
-    assert mock_anthropic.call_args.kwargs["base_url"] == "https://api.deepseek.com/anthropic"
-
-
-def test_build_agent_uses_deepseek_provider_by_default(tmp_path):
-    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path)])
-
-    with patch.dict(
-        os.environ,
-        {
-            "DEEPSEEK_API_BASE": "https://api.deepseek.com/anthropic",
-            "DEEPSEEK_API_KEY": "sk-test",
-        },
-        clear=False,
-    ):
-        with patch(
-            "page.cli.OllamaModelClient",
-            side_effect=AssertionError("ollama client should not be used"),
-        ), patch(
-            "page.cli.OpenAICompatibleModelClient",
-            side_effect=AssertionError("openai client should not be used"),
-        ), patch("page.cli.AnthropicCompatibleModelClient") as mock_anthropic:
-            fake_client = mock_anthropic.return_value
-            agent = page_pkg.build_agent(args)
-
-    mock_anthropic.assert_called_once()
-    assert mock_anthropic.call_args.kwargs["model"] == "deepseek-v4-pro"
-    assert mock_anthropic.call_args.kwargs["base_url"] == "https://api.deepseek.com/anthropic"
-    assert mock_anthropic.call_args.kwargs["api_key"] == "sk-test"
-    assert agent.model_client is fake_client
-
-
-def test_module_execution_help_works():
-    result = subprocess.run(
-        [sys.executable, "-m", "page", "--help"],
-        capture_output=True,
-        text=True,
-    )
-
-    assert result.returncode == 0
-    assert "usage:" in result.stdout.lower()
````

## `tests/test_cli_progress.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_cli_progress.py
+++ /dev/null
@@ -1,42 +0,0 @@
-import io
-import time
-
-from page.cli import _Spinner, _ask_with_progress
-
-
-class _TerminalBuffer(io.StringIO):
-    def isatty(self):
-        return True
-
-
-def test_spinner_animates_and_clears_the_status_line():
-    stream = _TerminalBuffer()
-
-    with _Spinner("Working", stream=stream, interval=0.001):
-        time.sleep(0.006)
-
-    output = stream.getvalue()
-    assert "Working" in output
-    assert output.count("\r") >= 2
-    assert output.endswith("\r\033[2K")
-
-
-def test_ask_with_progress_returns_the_agent_response(monkeypatch):
-    events = []
-
-    class FakeSpinner:
-        def __enter__(self):
-            events.append("start")
-
-        def __exit__(self, exc_type, exc, traceback):
-            events.append("stop")
-
-    class FakeAgent:
-        def ask(self, prompt):
-            events.append(prompt)
-            return "done"
-
-    monkeypatch.setattr("page.cli._Spinner", FakeSpinner)
-
-    assert _ask_with_progress(FakeAgent(), "inspect") == "done"
-    assert events == ["start", "inspect", "stop"]
````

## `tests/test_context_manager.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_context_manager.py
+++ /dev/null
@@ -1,401 +0,0 @@
-import json
-
-import pytest
-
-from page import FakeModelClient, Page, SessionStore, WorkspaceContext
-from page.context_manager import ContextManager, ProtectedContextOverflow
-
-
-def build_workspace(tmp_path):
-    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
-    return WorkspaceContext.build(tmp_path)
-
-
-def build_agent(tmp_path, outputs, **kwargs):
-    workspace = build_workspace(tmp_path)
-    store = SessionStore(tmp_path / ".page" / "sessions")
-    approval_policy = kwargs.pop("approval_policy", "auto")
-    return Page(
-        model_client=FakeModelClient(outputs),
-        workspace=workspace,
-        session_store=store,
-        approval_policy=approval_policy,
-        **kwargs,
-    )
-
-
-def test_context_manager_assembles_sections_in_expected_order(tmp_path):
-    agent = build_agent(tmp_path, [])
-    agent.memory.append_note("deploy key is red", tags=("deploy",), created_at="2026-04-07T10:00:00+00:00")
-    agent.record({"role": "user", "content": "old request", "created_at": "2026-04-07T09:59:00+00:00"})
-    agent.record({"role": "assistant", "content": "old answer", "created_at": "2026-04-07T10:00:30+00:00"})
-
-    prompt, metadata = ContextManager(agent).build("Where is the deploy key?")
-
-    assert prompt.index("You are page") < prompt.index("Memory:")
-    assert prompt.index("Memory:") < prompt.index("Relevant memory:")
-    assert prompt.index("Relevant memory:") < prompt.index("Transcript:")
-    assert prompt.index("Transcript:") < prompt.index("Current user request:")
-    assert prompt.rstrip().endswith("Current user request:\nWhere is the deploy key?")
-    assert metadata["section_order"] == [
-        "prefix",
-        "recovery_context",
-        "memory",
-        "relevant_memory",
-        "history",
-        "current_request",
-    ]
-
-
-def test_context_manager_reduces_relevant_memory_before_history_and_preserves_newer_context(tmp_path):
-    agent = build_agent(tmp_path, [])
-    agent.prefix = "PREFIX " + ("A" * 600)
-    agent.memory.render_memory_text = lambda: "MEMORY " + ("B" * 600)
-    agent.memory.append_note("keep episodic note one " + ("C" * 220), tags=("keep",), created_at="2026-04-07T10:00:00+00:00")
-    agent.memory.append_note("keep episodic note two " + ("D" * 220), tags=("keep",), created_at="2026-04-07T10:01:00+00:00")
-    agent.memory.append_note("keep episodic note three " + ("E" * 220), tags=("keep",), created_at="2026-04-07T10:02:00+00:00")
-    agent.record({"role": "user", "content": "OLD-CONTEXT " + ("D" * 260), "created_at": "2026-04-07T09:59:00+00:00"})
-    for minute in range(1, 8):
-        role = "assistant" if minute % 2 == 1 else "user"
-        content = "RECENT-CONTEXT " + ("E" * 260) if minute == 7 else f"recent-{minute} " + ("E" * 180)
-        agent.record({"role": role, "content": content, "created_at": f"2026-04-07T10:0{minute}:00+00:00"})
-
-    manager = ContextManager(
-        agent,
-        total_budget=700,
-        section_budgets={
-            "prefix": 120,
-            "memory": 120,
-            "relevant_memory": 120,
-            "history": 400,
-        },
-    )
-
-    prompt, metadata = manager.build("keep this request verbatim")
-
-    for section in ("prefix", "memory", "relevant_memory", "history"):
-        assert metadata["sections"][section]["rendered_chars"] <= metadata["sections"][section]["budget_chars"]
-
-    reduction_sections = [entry["section"] for entry in metadata["budget_reductions"]]
-    assert reduction_sections[0] == "relevant_memory"
-    assert reduction_sections
-    assert "RECENT-CONTEXT" in prompt
-    assert "OLD-CONTEXT" not in prompt
-    assert "keep this request verbatim" in prompt
-
-
-def test_context_manager_renders_top_three_episodic_notes_per_note_under_budget(tmp_path):
-    agent = build_agent(tmp_path, [])
-    agent.memory.append_note("alpha episodic note " + ("A" * 120), tags=("recall",), created_at="2026-04-07T10:00:00+00:00")
-    agent.memory.append_note("beta episodic recall note " + ("B" * 120), created_at="2026-04-07T10:01:00+00:00")
-    agent.memory.append_note("gamma episodic note " + ("C" * 120), tags=("recall",), created_at="2026-04-07T10:02:00+00:00")
-    agent.memory.append_note("older unmatched note", created_at="2026-04-07T09:59:00+00:00")
-    agent.memory.append_note("Unrelated note", created_at="2026-04-07T11:00:00+00:00")
-
-    prompt, metadata = ContextManager(
-        agent,
-        total_budget=250,
-        section_budgets={
-            "prefix": 60,
-            "memory": 60,
-            "relevant_memory": 80,
-            "history": 60,
-        },
-    ).build("recall")
-
-    assert metadata["relevant_memory"]["selected_count"] == 3
-    assert metadata["relevant_memory"]["limit"] == 3
-    assert metadata["relevant_memory"]["selected_notes"] == [
-        "gamma episodic note " + ("C" * 120),
-        "alpha episodic note " + ("A" * 120),
-        "beta episodic recall note " + ("B" * 120),
-    ]
-    assert len(metadata["relevant_memory"]["rendered_notes"]) == 3
-    assert metadata["relevant_memory"]["rendered_count"] == 3
-    assert metadata["relevant_memory"]["rendered_notes"][0].startswith("gamma episodi")
-    assert metadata["relevant_memory"]["rendered_notes"][1].startswith("alpha episodi")
-    assert metadata["relevant_memory"]["rendered_notes"][2].startswith("beta episodi")
-    relevant_section = prompt.split("Relevant memory:\n", 1)[1].split("\n\nTranscript:", 1)[0]
-    assert len([line for line in relevant_section.splitlines() if line.startswith("- ")]) == 3
-    assert "alpha episodi" in relevant_section
-    assert "beta episodic" in relevant_section
-    assert "gamma episodi" in relevant_section
-    assert "older unmatched note" not in relevant_section
-
-
-def test_context_manager_preserves_current_request_when_over_budget(tmp_path):
-    agent = build_agent(tmp_path, [])
-    agent.prefix = "PREFIX " + ("A" * 600)
-    agent.memory.render_memory_text = lambda: "MEMORY " + ("B" * 600)
-    agent.memory.retrieval_view = lambda query, limit=3: "Relevant memory:\n" + "\n".join(f"- {i} " + ("C" * 220) for i in range(5))
-    agent.history_text = lambda: "Transcript:\n" + "\n".join(f"[user] {i} " + ("D" * 220) for i in range(5))
-
-    request = "please preserve this request exactly"
-    prompt, metadata = ContextManager(
-        agent,
-        total_budget=250,
-        section_budgets={
-            "prefix": 80,
-            "memory": 80,
-            "relevant_memory": 80,
-            "history": 80,
-        },
-    ).build(request)
-
-    assert prompt.split("Current user request:\n", 1)[1] == request
-    assert metadata["current_request"]["text"] == request
-    assert metadata["current_request"]["rendered_chars"] == len(request)
-
-
-def test_context_manager_collapses_older_duplicate_reads_into_one_summary_line(tmp_path):
-    file_path = tmp_path / "sample.txt"
-    file_path.write_text("alpha\nbeta\n", encoding="utf-8")
-    agent = build_agent(tmp_path, [])
-    agent.memory.set_file_summary("sample.txt", "alpha | beta")
-    agent.memory.remember_file("sample.txt")
-
-    for created_at in ("2026-04-07T09:00:00+00:00", "2026-04-07T09:01:00+00:00"):
-        agent.record(
-            {
-                "role": "tool",
-                "name": "read_file",
-                "args": {"path": "sample.txt", "start": 1, "end": 2},
-                "content": "# sample.txt\nalpha\nbeta\n",
-                "created_at": created_at,
-            }
-        )
-
-    for minute in range(2, 8):
-        role = "user" if minute % 2 == 0 else "assistant"
-        agent.record(
-            {
-                "role": role,
-                "content": f"recent-{minute}",
-                "created_at": f"2026-04-07T09:0{minute}:00+00:00",
-            }
-        )
-
-    prompt, metadata = ContextManager(agent).build("check the file")
-    transcript = prompt.split("\n\nTranscript:\n", 1)[1].split("\n\nCurrent user request:", 1)[0]
-
-    assert transcript.count("[tool:read_file]") == 0
-    assert "sample.txt -> alpha | beta" in transcript
-    assert metadata["history"]["older_entries_count"] == 1
-    assert metadata["history"]["collapsed_duplicate_reads"] == 1
-    assert metadata["history"]["reused_file_summary_count"] == 1
-
-
-def test_context_manager_summarizes_older_tool_output_into_one_line(tmp_path):
-    agent = build_agent(tmp_path, [])
-    agent.record(
-        {
-            "role": "tool",
-            "name": "run_shell",
-            "args": {"command": "pytest -q"},
-            "content": "FAIL test_one\nFAIL test_two\nFAIL test_three\nFAIL test_four\n",
-            "created_at": "2026-04-07T09:00:00+00:00",
-        }
-    )
-
-    for minute in range(1, 7):
-        role = "user" if minute % 2 == 1 else "assistant"
-        agent.record(
-            {
-                "role": role,
-                "content": f"recent-{minute}",
-                "created_at": f"2026-04-07T09:0{minute}:00+00:00",
-            }
-        )
-
-    prompt, metadata = ContextManager(agent).build("check failures")
-    transcript = prompt.split("\n\nTranscript:\n", 1)[1].split("\n\nCurrent user request:", 1)[0]
-
-    assert 'pytest -q -> FAIL test_one | FAIL test_two | FAIL test_three' in transcript
-    assert "FAIL test_four" not in transcript
-    assert metadata["history"]["summarized_tool_count"] == 1
-    assert metadata["history"]["reused_file_summary_count"] == 0
-
-
-def test_context_manager_relevant_memory_can_mix_durable_notes(tmp_path):
-    memory_root = tmp_path / ".page" / "memory"
-    topics_dir = memory_root / "topics"
-    topics_dir.mkdir(parents=True)
-    (memory_root / "MEMORY.md").write_text(
-        "# Durable Memory Index\n\n"
-        "- [project-conventions](topics/project-conventions.md): Project Conventions\n"
-        "  - summary: Stable repository conventions.\n"
-        "  - tags: convention\n",
-        encoding="utf-8",
-    )
-    (topics_dir / "project-conventions.md").write_text(
-        "# Project Conventions\n\n"
-        "- topic: project-conventions\n"
-        "- summary: Stable repository conventions.\n"
-        "- tags: convention\n"
-        "- updated_at: 2026-04-12T08:14:49+00:00\n\n"
-        "## Notes\n"
-        "- Use constrained tools instead of guessing.\n",
-        encoding="utf-8",
-    )
-
-    agent = build_agent(tmp_path, [])
-
-    prompt, metadata = ContextManager(agent).build("What conventions should I follow?")
-    relevant_section = prompt.split("Relevant memory:\n", 1)[1].split("\n\nTranscript:", 1)[0]
-
-    assert "Use constrained tools instead of guessing." in relevant_section
-    assert any("Use constrained tools instead of guessing." in item for item in metadata["relevant_memory"]["selected_notes"])
-    assert metadata["relevant_memory"]["selected_durable_count"] == 1
-    assert metadata["relevant_memory"]["selected_sources"] == ["project-conventions"]
-    assert metadata["relevant_memory"]["selected_kinds"] == ["durable"]
-
-
-def test_context_blocks_explain_protection_and_reduction(tmp_path):
-    agent = build_agent(tmp_path, [])
-    agent.prefix = "PREFIX " + ("A" * 400)
-
-    prompt, metadata = ContextManager(
-        agent,
-        total_budget=300,
-        section_budgets={"prefix": 80, "memory": 60, "relevant_memory": 60, "history": 60},
-    ).build("keep this request")
-
-    blocks = {item["kind"]: item for item in metadata["context_blocks"]}
-    assert blocks["current_request"]["protected"] is True
-    assert blocks["current_request"]["decision"] == "keep"
-    assert blocks["prefix"]["decision"] == "summarize"
-    assert blocks["prefix"]["source_hash"].startswith("sha256:")
-    assert metadata["token_estimate_method"] == "chars_div_4"
-    assert prompt.endswith("Current user request:\nkeep this request")
-
-
-def test_protected_context_overflow_fails_explicitly(tmp_path):
-    agent = build_agent(tmp_path, [])
-
-    with pytest.raises(ProtectedContextOverflow, match="protected_context_overflow"):
-        ContextManager(agent, total_budget=50).build("X" * 100)
-
-
-def test_stale_file_summary_is_rejected_before_prompt(tmp_path):
-    file_path = tmp_path / "sample.txt"
-    file_path.write_text("alpha\n", encoding="utf-8")
-    agent = build_agent(tmp_path, [])
-    agent.memory.set_file_summary("sample.txt", "cached alpha")
-    agent.memory.remember_file("sample.txt")
-    agent.session["memory"] = agent.memory.to_dict()
-    agent.session_store.save(agent.session)
-    file_path.write_text("beta\n", encoding="utf-8")
-
-    prompt, metadata = agent._build_prompt_and_metadata("inspect sample")
-
-    assert "cached alpha" not in prompt
-    assert "sample.txt" in metadata["stale_rejected_paths"]
-    memory_block = next(item for item in metadata["context_blocks"] if item["kind"] == "memory")
-    assert "sample.txt" in memory_block["stale_rejected_paths"]
-
-
-def test_stale_read_tool_result_is_removed_from_history(tmp_path):
-    file_path = tmp_path / "state.txt"
-    file_path.write_text("alpha-state\n", encoding="utf-8")
-    agent = build_agent(
-        tmp_path,
-        [
-            '<tool>{"name":"read_file","args":{"path":"state.txt","start":1,"end":20}}</tool>',
-            "<final>alpha-state</final>",
-        ],
-    )
-    agent.ask("Read state.txt")
-    read_event = next(item for item in agent.session["history"] if item.get("name") == "read_file")
-    assert read_event["metadata"]["source_hash"]
-    file_path.write_text("beta-state\n", encoding="utf-8")
-
-    prompt, metadata = agent._build_prompt_and_metadata("What is the current state?")
-
-    assert "# state.txt\n   1: alpha-state" not in prompt
-    assert metadata["history"]["stale_tool_results_rejected"] == 1
-
-
-def test_prompt_budget_metadata_records_budget_decisions(tmp_path):
-    agent = build_agent(tmp_path, ["<final>Done.</final>"])
-    agent.memory.append_note("alpha episodic note " + ("A" * 120), tags=("recall",), created_at="2026-04-07T10:00:00+00:00")
-    agent.memory.append_note("beta episodic recall note " + ("B" * 120), created_at="2026-04-07T10:01:00+00:00")
-    agent.memory.append_note("gamma episodic note " + ("C" * 120), tags=("recall",), created_at="2026-04-07T10:02:00+00:00")
-
-    for index in range(4):
-        agent.record(
-            {
-                "role": "user" if index % 2 == 0 else "assistant",
-                "content": f"history-{index}-" + ("A" * 240),
-                "created_at": f"2026-04-07T10:0{index}:00+00:00",
-            }
-        )
-
-    agent.context_manager.total_budget = 1000
-    agent.context_manager.section_budgets = {
-        "prefix": 80,
-        "memory": 80,
-        "relevant_memory": 80,
-        "history": 80,
-    }
-
-    assert agent.ask("recall") == "Done."
-
-    trace_events = [
-        json.loads(line)
-        for line in (agent.run_store.trace_path(agent.current_task_state).read_text(encoding="utf-8").splitlines())
-    ]
-    prompt_events = [event for event in trace_events if event["event"] == "prompt_built"]
-    assert prompt_events
-    metadata = prompt_events[0]["prompt_metadata"]
-    relevant_section = agent.model_client.prompts[0].split("Relevant memory:\n", 1)[1].split("\n\nTranscript:", 1)[0]
-
-    assert metadata["relevant_memory"]["selected_count"] == 3
-    assert len(metadata["relevant_memory"]["rendered_notes"]) == 3
-    assert len([line for line in relevant_section.splitlines() if line.startswith("- ")]) == 3
-    assert "alpha episodic" in relevant_section
-    assert "beta episodic" in relevant_section
-    assert "gamma episodic" in relevant_section
-    assert metadata["current_request"]["text"] == "recall"
-    assert metadata["current_request"]["rendered_chars"] == len("recall")
-
-
-def test_prompt_metadata_refreshes_prefix_when_workspace_changes(tmp_path):
-    agent = build_agent(tmp_path, [])
-
-    first = agent.prompt_metadata("first", "")
-    second = agent.prompt_metadata("second", "")
-
-    assert first["prefix_hash"] == second["prefix_hash"]
-    assert second["prefix_changed"] is False
-    assert second["workspace_changed"] is False
-
-    (tmp_path / "README.md").write_text("demo changed\n", encoding="utf-8")
-
-    third = agent.prompt_metadata("third", "")
-
-    assert third["prefix_hash"] != second["prefix_hash"]
-    assert third["prefix_changed"] is True
-    assert third["workspace_changed"] is True
-    assert "demo changed" in agent.prefix
-
-
-def test_recent_transcript_entries_stay_richer_than_older_ones(tmp_path):
-    agent = build_agent(tmp_path, ["<final>Done.</final>"])
-    old_text = "OLD-" + ("A" * 320)
-    recent_text = "RECENT-" + ("B" * 320)
-
-    agent.record({"role": "user", "content": old_text, "created_at": "2026-04-07T09:00:00+00:00"})
-    agent.record({"role": "assistant", "content": old_text, "created_at": "2026-04-07T09:01:00+00:00"})
-    agent.record({"role": "user", "content": recent_text, "created_at": "2026-04-07T09:02:00+00:00"})
-    agent.record({"role": "assistant", "content": recent_text, "created_at": "2026-04-07T09:03:00+00:00"})
-    agent.record({"role": "user", "content": recent_text, "created_at": "2026-04-07T09:04:00+00:00"})
-    agent.record({"role": "assistant", "content": recent_text, "created_at": "2026-04-07T09:05:00+00:00"})
-    agent.record({"role": "user", "content": recent_text, "created_at": "2026-04-07T09:06:00+00:00"})
-    agent.record({"role": "assistant", "content": recent_text, "created_at": "2026-04-07T09:07:00+00:00"})
-
-    assert agent.ask("Check the transcript") == "Done."
-
-    prompt = agent.model_client.prompts[-1]
-
-    assert recent_text in prompt
-    assert old_text not in prompt
````

## `tests/test_evaluator.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_evaluator.py
+++ /dev/null
@@ -1,228 +0,0 @@
-import json
-from pathlib import Path
-from collections import Counter
-
-import pytest
-
-from page.evaluation.evaluator import (
-    BenchmarkEvaluator,
-    load_benchmark,
-    run_harness_regression_v2,
-    run_fixed_benchmark,
-    summarize_rows,
-)
-
-
-def test_load_benchmark_validates_fixed_schema():
-    benchmark = load_benchmark(Path("benchmarks/coding_tasks.json"))
-
-    assert benchmark["schema_version"] == 1
-    assert len(benchmark["tasks"]) == 12
-    assert Counter(task["category"] for task in benchmark["tasks"]) == {
-        "documentation": 2,
-        "text-edit": 2,
-        "tool-boundary": 3,
-        "recovery": 3,
-        "durable-contract": 2,
-    }
-    for task in benchmark["tasks"]:
-        assert {"id", "prompt", "fixture_repo", "allowed_tools", "step_budget", "expected_artifact", "verifier", "category"} <= set(task)
-        assert isinstance(task["allowed_tools"], list)
-        assert task["step_budget"] > 0
-
-
-def test_load_benchmark_rejects_missing_required_task_fields(tmp_path):
-    benchmark_path = tmp_path / "bad-benchmark.json"
-    benchmark_path.write_text(
-        json.dumps(
-            {
-                "schema_version": 1,
-                "tasks": [
-                    {
-                        "id": "broken",
-                        "prompt": "Missing required task keys.",
-                    }
-                ],
-            }
-        ),
-        encoding="utf-8",
-    )
-
-    with pytest.raises(ValueError, match="required"):
-        load_benchmark(benchmark_path)
-
-
-def test_run_fixed_benchmark_uses_fresh_fixture_copy_and_fresh_run_directory(tmp_path):
-    artifact_path = tmp_path / "benchmark-v1.json"
-    evaluator = BenchmarkEvaluator(
-        benchmark_path=Path("benchmarks/coding_tasks.json"),
-        artifact_path=artifact_path,
-        workspace_root=tmp_path / "workspaces",
-    )
-
-    original_fixture = Path("tests/fixtures/bench_repo_patch/sample.txt").read_text(encoding="utf-8")
-    artifact = evaluator.run()
-
-    row = next(item for item in artifact["rows"] if item["id"] == "sample_beta_locked")
-    copied_fixture = (tmp_path / "workspaces" / row["fixture_copy_relpath"]).resolve()
-    run_dir = (tmp_path / "workspaces" / row["run_dir_relpath"]).resolve()
-
-    assert artifact_path.exists()
-    assert copied_fixture.exists()
-    assert run_dir.exists()
-    assert not row["fixture_copy_relpath"].startswith("/")
-    assert not row["run_dir_relpath"].startswith("/")
-    assert row["initial_history_empty"] is True
-    assert row["initial_memory_empty"] is True
-    assert row["initial_task_summary_empty"] is True
-    assert Path("tests/fixtures/bench_repo_patch/sample.txt").read_text(encoding="utf-8") == original_fixture
-    assert "beta-locked" in (copied_fixture / "sample.txt").read_text(encoding="utf-8")
-
-
-def test_run_fixed_benchmark_reports_metadata_and_success_definition(tmp_path):
-    artifact_path = tmp_path / "benchmark-v1.json"
-    artifact = run_fixed_benchmark(
-        benchmark_path=Path("benchmarks/coding_tasks.json"),
-        artifact_path=artifact_path,
-        workspace_root=tmp_path / "workspaces",
-    )
-
-    assert artifact_path.exists()
-    persisted = json.loads(artifact_path.read_text(encoding="utf-8"))
-    assert persisted == artifact
-
-    assert artifact["schema_version"] == 1
-    assert artifact["summary"] == {
-        "total_tasks": 12,
-        "passed": 12,
-        "failed": 0,
-        "pass_rate": 1.0,
-        "within_budget": 12,
-        "verifier_passes": 12,
-        "within_budget_rate": 1.0,
-        "verifier_pass_rate": 1.0,
-        "failure_category_counts": {},
-    }
-    assert artifact["failure_category_counts"] == {}
-
-    reproducibility = artifact["reproducibility"]
-    assert reproducibility["model_name"] == "FakeModelClient"
-    assert reproducibility["model_version"] == "scripted-deterministic"
-    assert reproducibility["fixture_snapshot_id"].startswith("sha256:")
-    assert reproducibility["decoding"] == {
-        "temperature": 0.0,
-        "top_p": 1.0,
-        "max_new_tokens": 64,
-    }
-    assert reproducibility["timezone"] == "Asia/Shanghai"
-    assert isinstance(reproducibility["locale"], str)
-    assert reproducibility["locale"]
-
-    for row in artifact["rows"]:
-        assert not row["fixture_copy_relpath"].startswith("/")
-        assert not row["run_dir_relpath"].startswith("/")
-        assert not row["task_state_relpath"].startswith("/")
-        assert not row["report_relpath"].startswith("/")
-        assert row["status"] == "pass"
-        assert row["passed"] is True
-        assert row["within_budget"] is True
-        assert row["verifier_passed"] is True
-        assert row["expected_artifact_exists"] is True
-        assert row["non_failure_stop_reason"] is True
-        assert row["stop_reason"] == "final_answer_returned"
-
-
-def test_run_fixed_benchmark_covers_recovery_and_durable_contract_rows(tmp_path):
-    artifact = run_fixed_benchmark(
-        benchmark_path=Path("benchmarks/coding_tasks.json"),
-        artifact_path=tmp_path / "benchmark-v1.json",
-        workspace_root=tmp_path / "workspaces",
-    )
-
-    context_row = next(item for item in artifact["rows"] if item["id"] == "context_reduction_checkpoint")
-    durable_row = next(item for item in artifact["rows"] if item["id"] == "durable_promotion_reject")
-
-    trace_path = (tmp_path / "workspaces" / context_row["run_dir_relpath"] / "trace.jsonl").resolve()
-    trace_events = [json.loads(line) for line in trace_path.read_text(encoding="utf-8").splitlines()]
-
-    assert any(
-        event.get("event") == "checkpoint_created" and event.get("trigger") == "context_reduction"
-        for event in trace_events
-    )
-    assert durable_row["report"]["durable_rejections"] == [
-        "dependency-facts:secret_shaped",
-        "key-decisions:transient_task_state",
-    ]
-
-
-def test_run_harness_regression_v2_writes_named_artifact(tmp_path):
-    artifact_path = tmp_path / "artifacts" / "harness-regression-v2.json"
-
-    artifact = run_harness_regression_v2(
-        benchmark_path=Path("benchmarks/coding_tasks.json"),
-        artifact_path=artifact_path,
-        workspace_root=tmp_path / "workspaces",
-    )
-
-    assert artifact_path.exists()
-    assert artifact["summary"]["total_tasks"] == 12
-    assert artifact["summary"]["pass_rate"] == 1.0
-    assert artifact["summary"]["within_budget_rate"] == 1.0
-    assert artifact["summary"]["verifier_pass_rate"] == 1.0
-
-
-def test_run_task_anchors_paths_to_fixture_copy_even_inside_repo_workspace():
-    evaluator = BenchmarkEvaluator(
-        benchmark_path=Path("benchmarks/coding_tasks.json"),
-        artifact_path=Path("docs/review-pack/benchmark-v1.json"),
-        workspace_root=Path("."),
-    )
-
-    task = next(item for item in evaluator.load()["tasks"] if item["id"] == "readme_intro_locked")
-    row = evaluator.run_task(task)
-
-    assert row["status"] == "pass"
-    fixture_copy = Path(row["fixture_copy_relpath"])
-    readme_path = fixture_copy / "README.md"
-    assert "This fixture is a locked benchmark workspace." in readme_path.read_text(encoding="utf-8")
-
-
-def test_summarize_rows_counts_failure_categories():
-    summary = summarize_rows(
-        [
-            {
-                "status": "pass",
-                "within_budget": True,
-                "verifier_passed": True,
-                "expected_artifact_exists": True,
-                "non_failure_stop_reason": True,
-            },
-            {
-                "status": "fail",
-                "within_budget": False,
-                "verifier_passed": False,
-                "expected_artifact_exists": False,
-                "non_failure_stop_reason": False,
-                "failure_category": "verifier_failed",
-            },
-            {
-                "status": "fail",
-                "within_budget": False,
-                "verifier_passed": True,
-                "expected_artifact_exists": True,
-                "non_failure_stop_reason": False,
-                "failure_category": "budget_exceeded",
-            },
-        ]
-    )
-
-    assert summary["total_tasks"] == 3
-    assert summary["passed"] == 1
-    assert summary["failed"] == 2
-    assert summary["pass_rate"] == pytest.approx(1 / 3)
-    assert summary["within_budget"] == 1
-    assert summary["verifier_passes"] == 2
-    assert summary["failure_category_counts"] == {
-        "budget_exceeded": 1,
-        "verifier_failed": 1,
-    }
````

## `tests/test_memory.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_memory.py
+++ /dev/null
@@ -1,363 +0,0 @@
-import json
-
-from page import FakeModelClient, Page, SessionStore, WorkspaceContext
-from page.features.memory import LayeredMemory
-
-
-def build_workspace(tmp_path):
-    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
-    return WorkspaceContext.build(tmp_path)
-
-
-def build_agent(tmp_path, outputs, **kwargs):
-    workspace = build_workspace(tmp_path)
-    store = SessionStore(tmp_path / ".page" / "sessions")
-    approval_policy = kwargs.pop("approval_policy", "auto")
-    return Page(
-        model_client=FakeModelClient(outputs),
-        workspace=workspace,
-        session_store=store,
-        approval_policy=approval_policy,
-        **kwargs,
-    )
-
-
-def test_working_memory_tracks_summary_and_recent_files():
-    memory = LayeredMemory()
-
-    memory.set_task_summary("Investigate flaky tests")
-    memory.remember_file("README.md")
-    memory.remember_file("src/app.py")
-    memory.remember_file("README.md")
-
-    snapshot = memory.to_dict()
-
-    assert snapshot["working"]["task_summary"] == "Investigate flaky tests"
-    assert snapshot["working"]["recent_files"] == ["src/app.py", "README.md"]
-    assert snapshot["task"] == "Investigate flaky tests"
-    assert snapshot["files"] == ["src/app.py", "README.md"]
-
-
-def test_episodic_notes_append_and_retrieve_deterministically():
-    memory = LayeredMemory()
-
-    memory.append_note("Exact tag note", tags=("recall",), created_at="2026-04-07T10:00:00+00:00")
-    memory.append_note("Keyword overlap note about memory", created_at="2026-04-07T10:01:00+00:00")
-    memory.append_note("Newest unrelated note", created_at="2026-04-07T10:02:00+00:00")
-    memory.append_note("Older unrelated note", created_at="2026-04-07T09:59:00+00:00")
-
-    snapshot = memory.to_dict()
-    assert [note["text"] for note in snapshot["episodic_notes"]] == [
-        "Exact tag note",
-        "Keyword overlap note about memory",
-        "Newest unrelated note",
-        "Older unrelated note",
-    ]
-    assert snapshot["notes"] == [
-        "Exact tag note",
-        "Keyword overlap note about memory",
-        "Newest unrelated note",
-        "Older unrelated note",
-    ]
-
-    lines = [line for line in memory.retrieval_view("recall memory", limit=4).splitlines() if line.startswith("- ")]
-    assert lines == [
-        "- Exact tag note",
-        "- Keyword overlap note about memory",
-    ]
-
-
-def test_file_summaries_use_canonical_paths_and_freshness(tmp_path):
-    file_path = tmp_path / "sample.txt"
-    file_path.write_text("alpha\n", encoding="utf-8")
-    memory = LayeredMemory(workspace_root=tmp_path)
-
-    memory.set_file_summary("./sample.txt", "sample.txt: alpha")
-    memory.remember_file("./sample.txt")
-    snapshot = memory.to_dict()["file_summaries"]["sample.txt"]
-
-    assert snapshot["summary"] == "sample.txt: alpha"
-    assert snapshot["freshness"]
-
-    assert "sample.txt: alpha" in memory.render_memory_text()
-    file_path.write_text("beta\n", encoding="utf-8")
-    assert "sample.txt: alpha" not in memory.render_memory_text()
-
-    memory.invalidate_file_summary("sample.txt")
-
-    assert "sample.txt" not in memory.to_dict()["file_summaries"]
-
-
-def test_process_notes_keep_kind_and_latest_duplicate_wins():
-    memory = LayeredMemory()
-
-    memory.append_note(
-        "Shell partial success on README.md; inspect diff before retry",
-        tags=("process", "partial_success"),
-        created_at="2026-04-07T10:00:00+00:00",
-        kind="process",
-    )
-    memory.append_note(
-        "Shell partial success on README.md; inspect diff before retry",
-        tags=("process", "partial_success"),
-        created_at="2026-04-07T10:01:00+00:00",
-        kind="process",
-    )
-
-    notes = memory.to_dict()["episodic_notes"]
-
-    assert len(notes) == 1
-    assert notes[0]["kind"] == "process"
-    assert notes[0]["created_at"] == "2026-04-07T10:01:00+00:00"
-
-
-def test_durable_memory_index_and_topic_notes_are_loaded_and_retrieved(tmp_path):
-    memory_root = tmp_path / ".page" / "memory"
-    topics_dir = memory_root / "topics"
-    topics_dir.mkdir(parents=True)
-    (memory_root / "MEMORY.md").write_text(
-        "# Durable Memory Index\n\n"
-        "- [project-conventions](topics/project-conventions.md): Project Conventions\n"
-        "  - summary: Stable repository conventions.\n"
-        "  - tags: convention\n",
-        encoding="utf-8",
-    )
-    (topics_dir / "project-conventions.md").write_text(
-        "# Project Conventions\n\n"
-        "- topic: project-conventions\n"
-        "- summary: Stable repository conventions.\n"
-        "- tags: convention\n"
-        "- updated_at: 2026-04-12T08:14:49+00:00\n\n"
-        "## Notes\n"
-        "- Use constrained tools instead of guessing.\n"
-        "- Preserve local agent state under .page/.\n",
-        encoding="utf-8",
-    )
-
-    memory = LayeredMemory(workspace_root=tmp_path)
-
-    snapshot = memory.to_dict()
-    assert snapshot["durable_topics"] == ["project-conventions"]
-
-    lines = [line for line in memory.retrieval_view("constrained tools", limit=4).splitlines() if line.startswith("- ")]
-    assert any("Use constrained tools instead of guessing." in line for line in lines)
-
-
-def test_agent_updates_task_summary_on_each_request(tmp_path):
-    agent = build_agent(
-        tmp_path,
-        [
-            "<final>First pass.</final>",
-            "<final>Second pass.</final>",
-        ],
-    )
-
-    assert agent.ask("First request") == "First pass."
-    assert agent.session["memory"]["working"]["task_summary"] == "First request"
-
-    assert agent.ask("Second request") == "Second pass."
-    assert agent.session["memory"]["working"]["task_summary"] == "Second request"
-
-
-def test_agent_only_stores_reusable_epistemic_notes(tmp_path):
-    (tmp_path / "facts.txt").write_text("deploy key is red\n", encoding="utf-8")
-    agent = build_agent(
-        tmp_path,
-        [
-            '<tool>{"name":"read_file","args":{"path":"facts.txt","start":1,"end":1}}</tool>',
-            "<final>Done.</final>",
-            "<final>It is red.</final>",
-        ],
-    )
-
-    assert agent.ask("Read the file and remember the fact") == "Done."
-    notes = agent.session["memory"]["episodic_notes"]
-    assert any("deploy key is red" in note["text"] for note in notes)
-    assert not any(note["text"] == "Done." for note in notes)
-    assert not any(note["text"] == "Done." for note in notes)
-
-    resumed = Page.from_session(
-        model_client=FakeModelClient(["<final>It is red.</final>"]),
-        workspace=agent.workspace,
-        session_store=agent.session_store,
-        session_id=agent.session["id"],
-        approval_policy="auto",
-    )
-
-    assert resumed.ask("What color is the deploy key?") == "It is red."
-    prompt = resumed.model_client.prompts[-1]
-    assert "Relevant memory" in prompt
-    assert "deploy key is red" in prompt
-
-
-def test_file_summary_cache_is_invalidated_on_out_of_band_edit_and_path_spelling(tmp_path):
-    file_path = tmp_path / "sample.txt"
-    file_path.write_text("alpha\n", encoding="utf-8")
-    agent = build_agent(tmp_path, [])
-
-    agent.memory.set_file_summary("./sample.txt", "sample.txt: alpha")
-    agent.memory.remember_file("./sample.txt")
-    assert agent.memory.to_dict()["file_summaries"]["sample.txt"]["freshness"]
-
-    assert "sample.txt: alpha" in agent.memory.render_memory_text()
-    file_path.write_text("beta\n", encoding="utf-8")
-
-    resumed = Page.from_session(
-        model_client=FakeModelClient([]),
-        workspace=agent.workspace,
-        session_store=agent.session_store,
-        session_id=agent.session["id"],
-        approval_policy="auto",
-    )
-
-    assert "sample.txt: alpha" not in resumed.memory_text()
-    resumed.memory.invalidate_file_summary("sample.txt")
-    assert "sample.txt" not in resumed.memory.to_dict()["file_summaries"]
-
-
-def test_partial_success_creates_process_note_for_exploration_history(tmp_path):
-    agent = build_agent(tmp_path, [])
-
-    agent.run_tool(
-        "run_shell",
-        {
-            "command": "printf 'changed\\n' > README.md && exit 1",
-            "timeout": 20,
-        },
-    )
-
-    process_notes = [
-        note
-        for note in agent.memory.to_dict()["episodic_notes"]
-        if note.get("kind") == "process"
-    ]
-
-    assert process_notes
-    assert process_notes[-1]["text"] == "run_shell partial_success on README.md; inspect diff before retry"
-    assert "partial_success" in process_notes[-1]["tags"]
-    assert "README.md" in process_notes[-1]["tags"]
-
-
-def test_explicit_memory_promotion_persists_durable_memory_topics(tmp_path):
-    agent = build_agent(
-        tmp_path,
-        [
-            "<final>Project convention: Use constrained tools instead of guessing.\n"
-            "Project convention: Preserve local agent state under .page/.\n"
-            "Decision: Keep durable memory topic-based and lightweight.</final>",
-        ],
-    )
-
-    answer = agent.ask(
-        "Capture the stable facts you already discovered as durable memory. "
-        "Respond with exactly the long-term facts."
-    )
-
-    assert "Project convention:" in answer
-
-    index_path = tmp_path / ".page" / "memory" / "MEMORY.md"
-    conventions_path = tmp_path / ".page" / "memory" / "topics" / "project-conventions.md"
-    decisions_path = tmp_path / ".page" / "memory" / "topics" / "key-decisions.md"
-    report = json.loads(agent.run_store.report_path(agent.current_task_state).read_text(encoding="utf-8"))
-
-    assert index_path.exists()
-    assert conventions_path.exists()
-    assert decisions_path.exists()
-    assert "project-conventions" in index_path.read_text(encoding="utf-8")
-    assert "Use constrained tools instead of guessing." in conventions_path.read_text(encoding="utf-8")
-    assert "Keep durable memory topic-based and lightweight." in decisions_path.read_text(encoding="utf-8")
-    assert report["durable_promotions"] == [
-        "project-conventions: Use constrained tools instead of guessing.",
-        "project-conventions: Preserve local agent state under .page/.",
-        "key-decisions: Keep durable memory topic-based and lightweight.",
-    ]
-
-
-def test_explicit_memory_promotion_supports_chinese_intent_and_labels(tmp_path):
-    agent = build_agent(
-        tmp_path,
-        [
-            "<final>项目约定：优先使用受约束工具，不要靠猜。\n"
-            "决策：持久记忆保持轻量、按 topic 管理。</final>",
-        ],
-    )
-
-    answer = agent.ask("请把下面这些稳定事实记住，作为长期记忆保存下来。")
-
-    assert "项目约定：" in answer
-
-    conventions_path = tmp_path / ".page" / "memory" / "topics" / "project-conventions.md"
-    decisions_path = tmp_path / ".page" / "memory" / "topics" / "key-decisions.md"
-
-    assert "优先使用受约束工具，不要靠猜。" in conventions_path.read_text(encoding="utf-8")
-    assert "持久记忆保持轻量、按 topic 管理。" in decisions_path.read_text(encoding="utf-8")
-
-
-def test_explicit_memory_promotion_rejects_secret_shaped_and_transient_lines(tmp_path):
-    agent = build_agent(
-        tmp_path,
-        [
-            "<final>Project convention: Use constrained tools instead of guessing.\n"
-            "Dependency: API key is sk-live-secret-abc.\n"
-            "Decision: Current goal is fix flaky tests.\n"
-            "Dependency: stdout: FAIL test_one FAIL test_two FAIL test_three.</final>",
-        ],
-    )
-
-    agent.ask("Capture these stable facts into durable memory.")
-
-    report = json.loads(agent.run_store.report_path(agent.current_task_state).read_text(encoding="utf-8"))
-    conventions_path = tmp_path / ".page" / "memory" / "topics" / "project-conventions.md"
-    dependency_path = tmp_path / ".page" / "memory" / "topics" / "dependency-facts.md"
-
-    assert report["durable_promotions"] == [
-        "project-conventions: Use constrained tools instead of guessing.",
-    ]
-    assert report["durable_rejections"] == [
-        "dependency-facts:secret_shaped",
-        "key-decisions:transient_task_state",
-        "dependency-facts:noisy_output",
-    ]
-    assert "Use constrained tools instead of guessing." in conventions_path.read_text(encoding="utf-8")
-    assert not dependency_path.exists()
-
-
-def test_explicit_memory_promotion_supersedes_matching_durable_fact(tmp_path):
-    agent = build_agent(
-        tmp_path,
-        [
-            "<final>Dependency: Python runtime is 3.11.</final>",
-            "<final>Dependency: Python runtime is 3.12.</final>",
-        ],
-    )
-
-    assert agent.ask("Capture this stable dependency fact into durable memory.") == "Dependency: Python runtime is 3.11."
-    assert agent.ask("Save the updated dependency fact into durable memory.") == "Dependency: Python runtime is 3.12."
-
-    dependency_path = tmp_path / ".page" / "memory" / "topics" / "dependency-facts.md"
-    report = json.loads(agent.run_store.report_path(agent.current_task_state).read_text(encoding="utf-8"))
-    text = dependency_path.read_text(encoding="utf-8")
-
-    assert "Python runtime is 3.12." in text
-    assert "Python runtime is 3.11." not in text
-    assert report["durable_superseded"] == [
-        "dependency-facts: Python runtime is 3.11. -> Python runtime is 3.12.",
-    ]
-
-
-def test_explicit_memory_promotion_dedupes_duplicate_durable_note(tmp_path):
-    agent = build_agent(
-        tmp_path,
-        [
-            "<final>Project convention: Use constrained tools instead of guessing.</final>",
-            "<final>Project convention: Use constrained tools instead of guessing.</final>",
-        ],
-    )
-
-    agent.ask("Capture the stable fact into durable memory.")
-    agent.ask("Capture the stable fact into durable memory again.")
-
-    conventions_path = tmp_path / ".page" / "memory" / "topics" / "project-conventions.md"
-    text = conventions_path.read_text(encoding="utf-8")
-
-    assert text.count("Use constrained tools instead of guessing.") == 1
````

## `tests/test_metrics.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_metrics.py
+++ /dev/null
@@ -1,128 +0,0 @@
-import os
-from unittest.mock import patch
-
-from page.evaluation.metrics import (
-    run_context_ablation_v2,
-    run_memory_ablation_v2,
-    run_recovery_ablation_v2,
-)
-from page.evaluation.provider_experiments import _provider_profile
-from page.evaluation.reports import write_benchmark_core_report
-
-
-def test_run_context_ablation_v2_writes_expected_artifact(tmp_path):
-    artifact_path = tmp_path / "artifacts" / "context-ablation-v2.json"
-
-    artifact = run_context_ablation_v2(
-        artifact_path=artifact_path,
-        repetitions=1,
-    )
-
-    assert artifact_path.exists()
-    assert artifact["artifact_type"] == "context-ablation-v2"
-    assert artifact["config_count"] == 12
-    assert len(artifact["configs"]) == 12
-    assert "current_request_preserved_rate" in artifact["summary"]
-
-
-def test_provider_profile_loads_project_env_before_reading_deepseek_config(tmp_path, monkeypatch):
-    monkeypatch.chdir(tmp_path)
-    (tmp_path / ".env").write_text(
-        "\n".join(
-            [
-                "PAGE_DEEPSEEK_API_KEY=sk-project-deepseek",
-                "PAGE_DEEPSEEK_MODEL=deepseek-v4-pro",
-                "PAGE_DEEPSEEK_API_BASE=https://api.deepseek.com/anthropic",
-            ]
-        )
-        + "\n",
-        encoding="utf-8",
-    )
-
-    with patch.dict(
-        os.environ,
-        {
-            "DEEPSEEK_API_KEY": "sk-legacy-deepseek",
-            "DEEPSEEK_MODEL": "legacy-deepseek-model",
-            "DEEPSEEK_API_BASE": "https://legacy.deepseek.example/anthropic",
-        },
-        clear=True,
-    ):
-        profile = _provider_profile("deepseek")
-
-    assert profile["status"] == "ready"
-    assert profile["api_key"] == "sk-project-deepseek"
-    assert profile["model"] == "deepseek-v4-pro"
-    assert profile["base_url"] == "https://api.deepseek.com/anthropic"
-
-
-def test_provider_profile_uses_right_codes_shared_key_for_gpt(tmp_path, monkeypatch):
-    monkeypatch.chdir(tmp_path)
-
-    with patch.dict(os.environ, {"PAGE_RIGHT_CODES_API_KEY": "sk-right-codes"}, clear=True):
-        profile = _provider_profile("gpt")
-
-    assert profile["status"] == "ready"
-    assert profile["api_key"] == "sk-right-codes"
-    assert profile["model"] == "gpt-5.4"
-
-
-def test_run_memory_ablation_v2_writes_expected_artifact(tmp_path):
-    artifact_path = tmp_path / "artifacts" / "memory-ablation-v2.json"
-
-    artifact = run_memory_ablation_v2(
-        artifact_path=artifact_path,
-        repetitions=1,
-    )
-
-    assert artifact_path.exists()
-    assert artifact["artifact_type"] == "memory-ablation-v2"
-    assert artifact["task_count"] == 12
-    assert set(artifact["variants"]) == {"memory_on", "memory_off", "memory_irrelevant"}
-    assert "memory_hit_rate" in artifact["variants"]["memory_on"]
-
-
-def test_run_recovery_ablation_v2_writes_expected_artifact(tmp_path):
-    artifact_path = tmp_path / "artifacts" / "recovery-ablation-v2.json"
-
-    artifact = run_recovery_ablation_v2(
-        artifact_path=artifact_path,
-        repetitions=1,
-    )
-
-    assert artifact_path.exists()
-    assert artifact["artifact_type"] == "recovery-ablation-v2"
-    assert artifact["task_count"] == 10
-    assert set(artifact["variants"]) == {"resume_enabled", "resume_disabled"}
-    assert set(artifact["variants"]["resume_enabled"]["summary"]) >= {
-        "resume_success_rate",
-        "stale_reanchor_rate",
-        "workspace_drift_detection_rate",
-        "resume_false_accept_rate",
-    }
-
-
-def test_write_benchmark_core_report_marks_resume_safe_metrics(tmp_path):
-    run_context_ablation_v2(tmp_path / "artifacts" / "context-ablation-v2.json", repetitions=1)
-    run_memory_ablation_v2(tmp_path / "artifacts" / "memory-ablation-v2.json", repetitions=1)
-    run_recovery_ablation_v2(tmp_path / "artifacts" / "recovery-ablation-v2.json", repetitions=1)
-    harness_artifact_path = tmp_path / "artifacts" / "harness-regression-v2.json"
-    harness_artifact_path.write_text(
-        '{"summary":{"total_tasks":12,"pass_rate":1.0,"within_budget_rate":1.0,"verifier_pass_rate":1.0},"failure_category_counts":{}}',
-        encoding="utf-8",
-    )
-
-    report_path = tmp_path / "docs" / "metrics" / "page-benchmark-core-report.md"
-    report_text = write_benchmark_core_report(
-        report_path=report_path,
-        harness_artifact_path=harness_artifact_path,
-        context_artifact_path=tmp_path / "artifacts" / "context-ablation-v2.json",
-        memory_artifact_path=tmp_path / "artifacts" / "memory-ablation-v2.json",
-        recovery_artifact_path=tmp_path / "artifacts" / "recovery-ablation-v2.json",
-    )
-
-    assert report_path.exists()
-    assert "可以安全写进简历的指标" in report_text
-    assert "只适合放文档/面试展开的指标" in report_text
-    assert "resume_success_rate" in report_text
-    assert "memory_hit_rate" in report_text
````

## `tests/test_native_tool_calling.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_native_tool_calling.py
+++ /dev/null
@@ -1,275 +0,0 @@
-import json
-from unittest.mock import patch
-
-import pytest
-
-from page import FakeModelClient, Page, SessionStore, WorkspaceContext
-from page.providers.clients import AnthropicCompatibleModelClient, OpenAICompatibleModelClient
-from page.providers.tool_calling import ModelResponse, ToolCall, openai_tool_calls
-from page.evaluation.evaluator import BenchmarkEvaluator
-
-
-TOOL_DEFINITIONS = [
-    {
-        "name": "read_file",
-        "description": "Read a file.",
-        "input_schema": {
-            "type": "object",
-            "properties": {"path": {"type": "string"}},
-            "required": ["path"],
-            "additionalProperties": False,
-        },
-    }
-]
-
-
-def test_native_agent_executes_tool_and_returns_plain_text(tmp_path):
-    (tmp_path / "README.md").write_text("native\n", encoding="utf-8")
-    client = FakeModelClient(
-        [
-            ModelResponse(
-                tool_calls=[ToolCall("call_1", "read_file", {"path": "README.md"})],
-                continuation={"response_id": "resp_1"},
-            ),
-            ModelResponse(text="The file contains native."),
-        ]
-    )
-    agent = Page(
-        model_client=client,
-        workspace=WorkspaceContext.build(tmp_path),
-        session_store=SessionStore(tmp_path / ".page" / "sessions"),
-        approval_policy="auto",
-        tool_protocol="native",
-    )
-
-    answer = agent.ask("Read README.md")
-
-    assert answer == "The file contains native."
-    tool_event = next(item for item in agent.session["history"] if item["role"] == "tool")
-    assert tool_event["call_id"] == "call_1"
-    assert agent.session["native_tool_state"] == {}
-    assert "structurally supplied tools" in client.prompts[0]
-
-
-def test_native_multiple_calls_are_retried_without_partial_execution(tmp_path):
-    (tmp_path / "README.md").write_text("native\n", encoding="utf-8")
-    client = FakeModelClient(
-        [
-            ModelResponse(
-                tool_calls=[
-                    ToolCall("call_1", "read_file", {"path": "README.md"}),
-                    ToolCall("call_2", "list_files", {}),
-                ]
-            ),
-            ModelResponse(text="Stopped parallel execution safely."),
-        ]
-    )
-    agent = Page(
-        client,
-        WorkspaceContext.build(tmp_path),
-        SessionStore(tmp_path / ".page" / "sessions"),
-        tool_protocol="native",
-    )
-
-    assert agent.ask("Try two calls") == "Stopped parallel execution safely."
-    assert not any(item["role"] == "tool" for item in agent.session["history"])
-    assert "parallel tool calls are not supported" in agent.session["history"][1]["content"]
-
-
-def test_native_unknown_tool_still_uses_tool_executor_guard(tmp_path):
-    client = FakeModelClient(
-        [
-            ModelResponse(tool_calls=[ToolCall("call_1", "delete_everything", {})]),
-            ModelResponse(text="The unknown tool was rejected."),
-        ]
-    )
-    agent = Page(
-        client,
-        WorkspaceContext.build(tmp_path),
-        SessionStore(tmp_path / ".page" / "sessions"),
-        tool_protocol="native",
-    )
-
-    assert agent.ask("Use an unknown tool") == "The unknown tool was rejected."
-    tool_event = next(item for item in agent.session["history"] if item["role"] == "tool")
-    assert tool_event["metadata"]["tool_error_code"] == "unknown_tool"
-
-
-def test_native_openai_arguments_reject_malformed_json():
-    with pytest.raises(ValueError, match="malformed JSON"):
-        openai_tool_calls(
-            {
-                "output": [
-                    {
-                        "type": "function_call",
-                        "call_id": "call_1",
-                        "name": "read_file",
-                        "arguments": "{bad",
-                    }
-                ]
-            }
-        )
-
-
-def test_openai_native_tool_call_and_observation_payloads():
-    captured = []
-    responses = [
-        {
-            "id": "resp_1",
-            "output": [
-                {
-                    "type": "function_call",
-                    "call_id": "call_1",
-                    "name": "read_file",
-                    "arguments": json.dumps({"path": "README.md"}),
-                }
-            ],
-        },
-        {"id": "resp_2", "output_text": "done"},
-    ]
-
-    class FakeResponse:
-        headers = {"Content-Type": "application/json"}
-
-        def __init__(self, payload):
-            self.payload = payload
-
-        def __enter__(self):
-            return self
-
-        def __exit__(self, exc_type, exc, tb):
-            return False
-
-        def read(self):
-            return json.dumps(self.payload).encode("utf-8")
-
-    def fake_urlopen(request, timeout):
-        captured.append(json.loads(request.data.decode("utf-8")))
-        return FakeResponse(responses.pop(0))
-
-    client = OpenAICompatibleModelClient("gpt-test", "https://api.openai.com/v1", "key", 0, 30)
-    with patch("urllib.request.urlopen", fake_urlopen):
-        first = client.complete("prompt", 50, tools=TOOL_DEFINITIONS)
-        second = client.complete(
-            "ignored continuation prompt",
-            50,
-            tools=TOOL_DEFINITIONS,
-            observations=[{"call_id": "call_1", "name": "read_file", "content": "native", "is_error": False}],
-            continuation=first.continuation,
-        )
-
-    assert first.tool_calls[0].arguments == {"path": "README.md"}
-    assert captured[0]["tools"][0]["type"] == "function"
-    assert captured[1]["previous_response_id"] == "resp_1"
-    assert captured[1]["input"] == [
-        {"type": "function_call_output", "call_id": "call_1", "output": "native"}
-    ]
-    assert second.text == "done"
-
-
-def test_anthropic_native_tool_call_and_observation_payloads():
-    captured = []
-    responses = [
-        {
-            "content": [
-                {"type": "tool_use", "id": "toolu_1", "name": "read_file", "input": {"path": "README.md"}}
-            ]
-        },
-        {"content": [{"type": "text", "text": "done"}]},
-    ]
-
-    class FakeResponse:
-        def __init__(self, payload):
-            self.payload = payload
-
-        def __enter__(self):
-            return self
-
-        def __exit__(self, exc_type, exc, tb):
-            return False
-
-        def read(self):
-            return json.dumps(self.payload).encode("utf-8")
-
-    def fake_urlopen(request, timeout):
-        captured.append(json.loads(request.data.decode("utf-8")))
-        return FakeResponse(responses.pop(0))
-
-    client = AnthropicCompatibleModelClient("claude-test", "https://api.anthropic.com/v1", "key", 0, 30)
-    with patch("urllib.request.urlopen", fake_urlopen):
-        first = client.complete("prompt", 50, tools=TOOL_DEFINITIONS)
-        second = client.complete(
-            "ignored continuation prompt",
-            50,
-            tools=TOOL_DEFINITIONS,
-            observations=[{"call_id": "toolu_1", "name": "read_file", "content": "native", "is_error": False}],
-            continuation=first.continuation,
-        )
-
-    assert first.tool_calls[0].name == "read_file"
-    assert captured[0]["tools"][0]["input_schema"]["type"] == "object"
-    assert captured[1]["messages"][-1]["content"][0] == {
-        "type": "tool_result",
-        "tool_use_id": "toolu_1",
-        "content": "native",
-        "is_error": False,
-    }
-    assert second.text == "done"
-
-
-def test_checkpoint_identity_detects_tool_protocol_change(tmp_path):
-    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
-    workspace = WorkspaceContext.build(tmp_path)
-    store = SessionStore(tmp_path / ".page" / "sessions")
-    first = Page(FakeModelClient(["<final>done</final>"]), workspace, store, tool_protocol="text")
-    first.ask("finish")
-
-    resumed = Page.from_session(
-        FakeModelClient([]),
-        workspace,
-        store,
-        first.session["id"],
-        tool_protocol="native",
-    )
-
-    assert resumed.resume_state["status"] == "workspace-mismatch"
-    assert "tool_protocol" in resumed.resume_state["runtime_identity_mismatch_fields"]
-
-
-def test_evaluator_filters_tasks_repeats_and_records_protocol(tmp_path):
-    artifact = tmp_path / "benchmark.json"
-    evaluator = BenchmarkEvaluator(
-        benchmark_path="benchmarks/coding_tasks.json",
-        artifact_path=artifact,
-        workspace_root=tmp_path / "workspaces",
-        task_ids=["readme_intro_locked"],
-        repetitions=2,
-        tool_protocol="text",
-        max_total_runs=2,
-    )
-
-    payload = evaluator.run()
-
-    assert payload["benchmark"]["task_count"] == 1
-    assert payload["benchmark"]["run_count"] == 2
-    assert payload["reproducibility"]["tool_protocol"] == "text"
-    assert [row["repetition"] for row in payload["rows"]] == [1, 2]
-    assert all(row["tool_signature"] for row in payload["rows"])
-
-
-def test_evaluator_enforces_total_run_cap(tmp_path):
-    evaluator = BenchmarkEvaluator(
-        benchmark_path="benchmarks/coding_tasks.json",
-        artifact_path=tmp_path / "benchmark.json",
-        workspace_root=tmp_path / "workspaces",
-        task_ids=["readme_intro_locked"],
-        repetitions=2,
-        max_total_runs=1,
-    )
-
-    try:
-        evaluator.run()
-    except ValueError as exc:
-        assert "exceeds max_total_runs=1" in str(exc)
-    else:
-        raise AssertionError("expected max_total_runs guard to fail")
````

## `tests/test_prompt_prefix.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_prompt_prefix.py
+++ /dev/null
@@ -1,38 +0,0 @@
-from page.prompt_prefix import build_prompt_prefix, tool_signature
-from page.tools import build_tool_registry
-from page.workspace import WorkspaceContext
-
-
-class _Agent:
-    depth = 0
-    max_depth = 1
-
-    def __init__(self, root):
-        self.root = root
-
-
-def test_tool_signature_is_stable_across_registry_insertion_order(tmp_path):
-    tools = {
-        "b": {"schema": {"path": "str"}, "risky": False, "description": "B", "run": object()},
-        "a": {"schema": {"command": "str"}, "risky": True, "description": "A", "run": object()},
-    }
-    reordered = {"a": tools["a"], "b": tools["b"]}
-
-    assert tool_signature(tools) == tool_signature(reordered)
-
-
-def test_build_prompt_prefix_renders_tools_and_workspace_metadata(tmp_path):
-    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
-    workspace = WorkspaceContext.build(tmp_path)
-    tools = build_tool_registry(_Agent(tmp_path))
-
-    prefix = build_prompt_prefix(workspace=workspace, tools=tools, built_at="2026-06-02T00:00:00+08:00")
-
-    assert "You are page" in prefix.text
-    assert "Tools:" in prefix.text
-    assert "- read_file(" in prefix.text
-    assert "Workspace:" in prefix.text
-    assert prefix.hash
-    assert prefix.workspace_fingerprint == workspace.fingerprint()
-    assert prefix.tool_signature == tool_signature(tools)
-    assert prefix.built_at == "2026-06-02T00:00:00+08:00"
````

## `tests/test_providers.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_providers.py
+++ /dev/null
@@ -1,452 +0,0 @@
-import io
-import json
-from unittest.mock import patch
-import urllib.error
-
-import pytest
-
-from page import AnthropicCompatibleModelClient, OllamaModelClient, OpenAICompatibleModelClient
-
-
-def test_ollama_client_posts_expected_payload():
-    captured = {}
-
-    class FakeResponse:
-        def __enter__(self):
-            return self
-
-        def __exit__(self, exc_type, exc, tb):
-            return False
-
-        def read(self):
-            return json.dumps({"response": "<final>ok</final>"}).encode("utf-8")
-
-    def fake_urlopen(request, timeout):
-        captured["url"] = request.full_url
-        captured["timeout"] = timeout
-        captured["body"] = json.loads(request.data.decode("utf-8"))
-        return FakeResponse()
-
-    client = OllamaModelClient(
-        model="qwen3.5:4b",
-        host="http://127.0.0.1:11434",
-        temperature=0.2,
-        top_p=0.9,
-        timeout=30,
-    )
-
-    with patch("urllib.request.urlopen", fake_urlopen):
-        result = client.complete("hello", 42)
-
-    assert result == "<final>ok</final>"
-    assert captured["url"] == "http://127.0.0.1:11434/api/generate"
-    assert captured["timeout"] == 30
-    assert captured["body"]["model"] == "qwen3.5:4b"
-    assert captured["body"]["prompt"] == "hello"
-    assert captured["body"]["stream"] is False
-
-
-def test_openai_compatible_client_posts_expected_responses_payload():
-    captured = {}
-
-    class FakeResponse:
-        headers = {"Content-Type": "application/json"}
-
-        def __enter__(self):
-            return self
-
-        def __exit__(self, exc_type, exc, tb):
-            return False
-
-        def read(self):
-            return json.dumps({"output_text": "<final>ok</final>"}).encode("utf-8")
-
-    def fake_urlopen(request, timeout):
-        captured["url"] = request.full_url
-        captured["timeout"] = timeout
-        captured["headers"] = dict(request.headers)
-        captured["body"] = json.loads(request.data.decode("utf-8"))
-        return FakeResponse()
-
-    client = OpenAICompatibleModelClient(
-        model="right.codes/codex-mini",
-        base_url="https://right.codes/v1",
-        api_key="sk-test",
-        temperature=0.2,
-        timeout=30,
-    )
-
-    with patch("urllib.request.urlopen", fake_urlopen):
-        result = client.complete("hello", 42)
-
-    assert result == "<final>ok</final>"
-    assert captured["url"] == "https://right.codes/v1/responses"
-    assert captured["timeout"] == 30
-    assert captured["headers"]["Authorization"] == "Bearer sk-test"
-    assert captured["headers"]["Content-type"] == "application/json"
-    assert captured["headers"]["Accept"] == "application/json"
-    assert captured["headers"]["User-agent"] == "page/0.1"
-    assert captured["body"] == {
-        "model": "right.codes/codex-mini",
-        "input": [
-            {
-                "role": "user",
-                "content": [
-                    {
-                        "type": "input_text",
-                        "text": "hello",
-                    }
-                ],
-            }
-        ],
-        "max_output_tokens": 42,
-        "stream": False,
-        "temperature": 0.2,
-    }
-
-
-def test_openai_compatible_client_sends_prompt_cache_fields_and_records_usage():
-    captured = {}
-
-    class FakeResponse:
-        headers = {"Content-Type": "application/json"}
-
-        def __enter__(self):
-            return self
-
-        def __exit__(self, exc_type, exc, tb):
-            return False
-
-        def read(self):
-            return json.dumps(
-                {
-                    "output_text": "<final>ok</final>",
-                    "usage": {
-                        "input_tokens": 2048,
-                        "input_tokens_details": {"cached_tokens": 1536},
-                        "output_tokens": 32,
-                        "total_tokens": 2080,
-                    },
-                }
-            ).encode("utf-8")
-
-    def fake_urlopen(request, timeout):
-        captured["url"] = request.full_url
-        captured["timeout"] = timeout
-        captured["headers"] = dict(request.headers)
-        captured["body"] = json.loads(request.data.decode("utf-8"))
-        return FakeResponse()
-
-    client = OpenAICompatibleModelClient(
-        model="right.codes/codex-mini",
-        base_url="https://right.codes/v1",
-        api_key="sk-test",
-        temperature=0.2,
-        timeout=30,
-    )
-
-    with patch("urllib.request.urlopen", fake_urlopen):
-        result = client.complete(
-            "hello",
-            42,
-            prompt_cache_key="prefix-hash-123",
-            prompt_cache_retention="in_memory",
-        )
-
-    assert result == "<final>ok</final>"
-    assert captured["body"]["prompt_cache_key"] == "prefix-hash-123"
-    assert captured["body"]["prompt_cache_retention"] == "in_memory"
-    assert client.last_completion_metadata["prompt_cache_supported"] is True
-    assert client.last_completion_metadata["cached_tokens"] == 1536
-    assert client.last_completion_metadata["cache_hit"] is True
-    assert client.last_completion_metadata["input_tokens"] == 2048
-
-
-def test_openai_compatible_client_extracts_text_from_event_stream():
-    class FakeResponse:
-        headers = {"Content-Type": "text/event-stream"}
-
-        def __enter__(self):
-            return self
-
-        def __exit__(self, exc_type, exc, tb):
-            return False
-
-        def read(self):
-            return (
-                'data: {"type":"response.created","response":{"id":"resp_1","output":[]}}\n'
-                'data: {"type":"response.completed","response":{"output":[{"content":[{"text":"<final>stream ok</final>"}]}]}}\n'
-                "data: [DONE]\n"
-            ).encode("utf-8")
-
-    client = OpenAICompatibleModelClient(
-        model="right.codes/codex-mini",
-        base_url="https://right.codes/v1",
-        api_key="sk-test",
-        temperature=0.2,
-        timeout=30,
-    )
-
-    with patch("urllib.request.urlopen", return_value=FakeResponse()):
-        result = client.complete("hello", 42)
-
-    assert result == "<final>stream ok</final>"
-
-
-def test_openai_compatible_client_extracts_text_from_event_stream_deltas():
-    class FakeResponse:
-        headers = {"Content-Type": "text/event-stream"}
-
-        def __enter__(self):
-            return self
-
-        def __exit__(self, exc_type, exc, tb):
-            return False
-
-        def read(self):
-            return (
-                'event: response.output_text.delta\n'
-                'data: {"type":"response.output_text.delta","delta":"<final>"}\n'
-                'event: response.output_text.delta\n'
-                'data: {"type":"response.output_text.delta","delta":"OK"}\n'
-                'event: response.output_text.done\n'
-                'data: {"type":"response.output_text.done","text":"<final>OK</final>"}\n'
-                "data: [DONE]\n"
-            ).encode("utf-8")
-
-    client = OpenAICompatibleModelClient(
-        model="right.codes/codex-mini",
-        base_url="https://right.codes/v1",
-        api_key="sk-test",
-        temperature=0.2,
-        timeout=30,
-    )
-
-    with patch("urllib.request.urlopen", return_value=FakeResponse()):
-        result = client.complete("hello", 42)
-
-    assert result == "<final>OK</final>"
-
-
-def test_anthropic_compatible_client_posts_expected_messages_payload():
-    captured = {}
-
-    class FakeResponse:
-        headers = {"Content-Type": "application/json"}
-
-        def __enter__(self):
-            return self
-
-        def __exit__(self, exc_type, exc, tb):
-            return False
-
-        def read(self):
-            return json.dumps(
-                {
-                    "content": [
-                        {
-                            "type": "text",
-                            "text": "<final>ok</final>",
-                        }
-                    ]
-                }
-            ).encode("utf-8")
-
-    def fake_urlopen(request, timeout):
-        captured["url"] = request.full_url
-        captured["timeout"] = timeout
-        captured["headers"] = dict(request.headers)
-        captured["body"] = json.loads(request.data.decode("utf-8"))
-        return FakeResponse()
-
-    client = AnthropicCompatibleModelClient(
-        model="claude-sonnet-4-5-20250929",
-        base_url="https://www.right.codes/claude-aws/v1",
-        api_key="sk-test",
-        temperature=0.2,
-        timeout=30,
-    )
-
-    with patch("urllib.request.urlopen", fake_urlopen):
-        result = client.complete("hello", 42)
-
-    assert result == "<final>ok</final>"
-    assert captured["url"] == "https://www.right.codes/claude-aws/v1/messages"
-    assert captured["timeout"] == 30
-    assert captured["headers"]["X-api-key"] == "sk-test"
-    assert captured["headers"]["Anthropic-version"] == "2023-06-01"
-    assert captured["headers"]["Content-type"] == "application/json"
-    assert captured["body"] == {
-        "model": "claude-sonnet-4-5-20250929",
-        "messages": [
-            {
-                "role": "user",
-                "content": [
-                    {
-                        "type": "text",
-                        "text": "hello",
-                    }
-                ],
-            }
-        ],
-        "max_tokens": 42,
-        "stream": False,
-        "temperature": 0.2,
-    }
-
-
-def test_anthropic_compatible_client_extracts_first_text_block():
-    class FakeResponse:
-        headers = {"Content-Type": "application/json"}
-
-        def __enter__(self):
-            return self
-
-        def __exit__(self, exc_type, exc, tb):
-            return False
-
-        def read(self):
-            return json.dumps(
-                {
-                    "content": [
-                        {"type": "thinking", "thinking": "hidden"},
-                        {"type": "text", "text": "<final>ok</final>"},
-                    ]
-                }
-            ).encode("utf-8")
-
-    client = AnthropicCompatibleModelClient(
-        model="claude-sonnet-4-5-20250929",
-        base_url="https://www.right.codes/claude-aws/v1",
-        api_key="sk-test",
-        temperature=0.2,
-        timeout=30,
-    )
-
-    with patch("urllib.request.urlopen", return_value=FakeResponse()):
-        result = client.complete("hello", 42)
-
-    assert result == "<final>ok</final>"
-
-
-@pytest.fixture(params=("ollama", "openai", "anthropic"))
-def http_trace_client(request):
-    base_url = "https://trace-user:trace-password@example.test"
-    if request.param == "ollama":
-        return OllamaModelClient("test-model", base_url, 0.0, 1.0, 30)
-    client_class = OpenAICompatibleModelClient if request.param == "openai" else AnthropicCompatibleModelClient
-    return client_class("test-model", base_url, "trace-api-key", 0.0, 30)
-
-
-class _TraceResponse(io.BytesIO):
-    status = 200
-    headers = {"Content-Type": "application/json"}
-
-    def __init__(self, body):
-        super().__init__(body.encode("utf-8"))
-        self.read_count = 0
-
-    def read(self):
-        self.read_count += 1
-        return super().read()
-
-
-def test_http_trace_records_actual_body_once_without_credentials(http_trace_client):
-    body = json.dumps(
-        {
-            "response": "<final>中文</final>",
-            "output_text": "<final>中文</final>",
-            "content": [{"type": "text", "text": "<final>中文</final>"}],
-        },
-        ensure_ascii=False,
-    )
-    response = _TraceResponse(body)
-    events = []
-    with patch("urllib.request.urlopen", return_value=response) as urlopen:
-        result = http_trace_client.complete("hello", 42, trace_callback=lambda name, data: events.append((name, data)))
-
-    assert http_trace_client.supports_http_trace is True
-    assert result == "<final>中文</final>"
-    assert response.read_count == 1
-    assert [name for name, _ in events] == ["model_http_request", "model_http_response"]
-    request_event, response_event = [data for _, data in events]
-    actual_request = urlopen.call_args.args[0]
-    assert request_event["body"] == json.loads(actual_request.data)
-    assert response_event["body"] == body
-    assert response_event["status"] == 200
-    assert all(data["attempt"] == 1 for _, data in events)
-    assert all(data["url"].startswith("https://example.test/") for _, data in events)
-    # 日志只采集正文和去掉 userinfo 的 URL，不采集认证头。
-    serialized = json.dumps(events)
-    assert "trace-user" not in serialized
-    assert "trace-password" not in serialized
-    assert "trace-api-key" not in serialized
-    assert "headers" not in serialized
-
-
-def test_http_trace_records_http_error_body_before_raising(http_trace_client):
-    body = '{"error": "rate limited"}'
-    response = _TraceResponse(body)
-    error = urllib.error.HTTPError("https://example.test", 429, "Too Many Requests", {}, response)
-    events = []
-    with patch("urllib.request.urlopen", side_effect=error):
-        with pytest.raises(RuntimeError, match="HTTP 429"):
-            http_trace_client.complete("hello", 42, trace_callback=lambda name, data: events.append((name, data)))
-
-    assert response.read_count == 1
-    assert [name for name, _ in events] == ["model_http_request", "model_http_response"]
-    assert events[1][1]["status"] == 429
-    assert events[1][1]["body"] == body
-
-
-def test_http_trace_records_each_connection_attempt_without_changing_retries(http_trace_client):
-    events = []
-    attempts = 1 if isinstance(http_trace_client, OllamaModelClient) else 3
-    with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("offline")) as urlopen:
-        with patch("page.providers.clients.time.sleep"):
-            with pytest.raises(RuntimeError, match="Could not reach"):
-                http_trace_client.complete("hello", 42, trace_callback=lambda name, data: events.append((name, data)))
-
-    assert urlopen.call_count == attempts
-    assert [name for name, _ in events] == ["model_http_request", "model_http_error"] * attempts
-    assert [data["attempt"] for name, data in events if name == "model_http_request"] == list(range(1, attempts + 1))
-    assert all(data["error"] == "<urlopen error offline>" for name, data in events if name == "model_http_error")
-
-
-def test_http_trace_preserves_timeout_exception_without_extra_retries(http_trace_client):
-    events = []
-    with patch("urllib.request.urlopen", side_effect=TimeoutError("timed out")) as urlopen:
-        with pytest.raises(TimeoutError, match="timed out"):
-            http_trace_client.complete("hello", 42, trace_callback=lambda name, data: events.append((name, data)))
-
-    assert urlopen.call_count == 1
-    assert [name for name, _ in events] == ["model_http_request", "model_http_error"]
-
-
-def test_openai_http_trace_keeps_raw_sse_body():
-    body = 'data: {"type":"response.output_text.done","text":"<final>ok</final>"}\n\ndata: [DONE]\n'
-    response = _TraceResponse(body)
-    response.headers = {"Content-Type": "text/event-stream"}
-    client = OpenAICompatibleModelClient("test-model", "https://example.test", "test-key", 0.0, 30)
-    events = []
-    with patch("urllib.request.urlopen", return_value=response):
-        result = client.complete("hello", 42, trace_callback=lambda name, data: events.append((name, data)))
-
-    assert result == "<final>ok</final>"
-    assert response.read_count == 1
-    assert events[1][1]["body"] == body
-
-
-def test_anthropic_http_trace_includes_retried_response_without_final_text():
-    empty_response = _TraceResponse('{"content": [{"type": "thinking", "thinking": "wait"}]}')
-    final_response = _TraceResponse('{"content": [{"type": "text", "text": "<final>ok</final>"}]}')
-    client = AnthropicCompatibleModelClient("test-model", "https://example.test", "test-key", 0.0, 30)
-    events = []
-    with patch("urllib.request.urlopen", side_effect=[empty_response, final_response]):
-        with patch("page.providers.clients.time.sleep"):
-            result = client.complete("hello", 42, trace_callback=lambda name, data: events.append((name, data)))
-
-    assert result == "<final>ok</final>"
-    assert [name for name, _ in events] == ["model_http_request", "model_http_response"] * 2
-    assert [data["attempt"] for _, data in events] == [1, 1, 2, 2]
-    assert empty_response.read_count == final_response.read_count == 1
````

## `tests/test_public_api_contract.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_public_api_contract.py
+++ /dev/null
@@ -1,91 +0,0 @@
-from pathlib import Path
-
-import page
-import page as page_pkg
-from page import (
-    FakeModelClient,
-    OllamaModelClient,
-    Page,
-    SessionStore,
-    WorkspaceContext,
-    build_agent,
-    build_arg_parser,
-    build_welcome,
-    main,
-)
-
-
-def test_public_api_exports_current_names_only():
-    assert Page is not None
-    assert SessionStore is not None
-    assert WorkspaceContext is not None
-    assert callable(build_agent)
-    assert callable(build_arg_parser)
-    assert callable(build_welcome)
-    assert callable(main)
-    assert not hasattr(page, "MiniAgent")
-    assert "MiniAgent" not in page.__all__
-
-
-def test_build_agent_returns_pico(tmp_path):
-    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
-    args = build_arg_parser().parse_args(["--cwd", str(tmp_path), "--approval", "auto"])
-
-    agent = build_agent(args)
-
-    assert isinstance(agent, Page)
-
-
-def test_lightweight_package_split_uses_package_paths_without_legacy_shims():
-    from page.evaluation.evaluator import BenchmarkEvaluator
-    from page.evaluation.metrics import run_context_ablation_v2
-    from page.features.memory import LayeredMemory
-    from page.providers.clients import FakeModelClient as ProviderFakeModelClient
-
-    assert BenchmarkEvaluator is not None
-    assert LayeredMemory is not None
-    assert ProviderFakeModelClient is not None
-    assert callable(run_context_ablation_v2)
-    for legacy_module in ("evaluator.py", "metrics.py", "models.py", "memory.py"):
-        assert not (Path("page") / legacy_module).exists()
-
-
-def test_packaging_discovers_pico_subpackages():
-    pyproject_text = Path("pyproject.toml").read_text(encoding="utf-8")
-
-    assert "[tool.setuptools.packages.find]" in pyproject_text
-    assert 'include = ["page*"]' in pyproject_text
-
-
-def test_public_api_exports_resolve_through_package_path():
-    assert callable(build_welcome)
-    assert FakeModelClient is not None
-    assert Page is not None
-    assert OllamaModelClient is not None
-    assert SessionStore is not None
-    assert WorkspaceContext is not None
-    assert Path(page_pkg.__file__).as_posix().endswith("/page/__init__.py")
-
-
-def test_reviewer_skeleton_docs_exist():
-    review_pack = Path("docs/review-pack/README.md")
-    architecture = Path("docs/architecture/agent-harness-v1-overview.md")
-
-    assert review_pack.exists()
-    assert architecture.exists()
-
-    review_text = review_pack.read_text(encoding="utf-8")
-    assert "Project pitch" in review_text
-    assert "Architecture map" in review_text
-    assert "Benchmark evidence" in review_text
-    assert "Sample run artifact list" in review_text
-
-    architecture_text = architecture.read_text(encoding="utf-8")
-    assert "Agent Harness v1" in architecture_text
-    assert "task state" in architecture_text.lower()
-
-
-def test_package_import_surface_includes_cli_entrypoints():
-    assert callable(page_pkg.main)
-    assert callable(page_pkg.build_agent)
-    assert callable(page_pkg.build_arg_parser)
````

## `tests/test_recovery_experiment.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_recovery_experiment.py
+++ /dev/null
@@ -1,19 +0,0 @@
-from page.evaluation.recovery_experiment import run_recovery_experiment
-
-
-def test_recovery_experiment_compares_blind_and_guarded_modes(tmp_path):
-    artifact = run_recovery_experiment(
-        artifact_path=tmp_path / "recovery.json",
-        repetitions=1,
-    )
-
-    assert artifact["task_runs"] == 6
-    assert artifact["variants"]["guarded_resume"]["verifier_pass_rate"] == 1.0
-    assert artifact["variants"]["guarded_resume"]["skipped_duplicate_actions"] == 2
-    assert artifact["variants"]["guarded_resume"]["journal_execution_count"] < artifact["variants"]["blind_resume"]["journal_execution_count"]
-    stale_row = next(
-        row
-        for row in artifact["rows"]
-        if row["variant"] == "guarded_resume" and row["task_id"] == "stale_file_drift"
-    )
-    assert stale_row["stale_summary_invalidations"] >= 1
````

## `tests/test_run_store.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_run_store.py
+++ /dev/null
@@ -1,221 +0,0 @@
-import json
-
-import pytest
-
-from page import FakeModelClient, Page, SessionStore, WorkspaceContext
-from page.providers.clients import AnthropicCompatibleModelClient
-from page.run_store import RunStore
-from page.task_state import STOP_REASON_FINAL_ANSWER_RETURNED, TaskState
-
-
-def build_workspace(tmp_path):
-    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
-    return WorkspaceContext.build(tmp_path)
-
-
-def build_agent(tmp_path, outputs, **kwargs):
-    workspace = build_workspace(tmp_path)
-    store = SessionStore(tmp_path / ".page" / "sessions")
-    approval_policy = kwargs.pop("approval_policy", "auto")
-    return Page(
-        model_client=FakeModelClient(outputs),
-        workspace=workspace,
-        session_store=store,
-        approval_policy=approval_policy,
-        **kwargs,
-    )
-
-
-def test_run_store_creates_run_directory_and_state_file(tmp_path):
-    store = RunStore(tmp_path / ".page" / "runs")
-    state = TaskState.create(run_id="run_001", task_id="task_001", user_request="Inspect the repo.")
-
-    run_dir = store.start_run(state)
-
-    assert run_dir == store.run_dir(state.run_id)
-    assert run_dir.exists()
-    persisted = json.loads((run_dir / "task_state.json").read_text(encoding="utf-8"))
-    assert persisted["task_id"] == "task_001"
-    assert persisted["run_id"] == "run_001"
-    assert persisted["user_request"] == "Inspect the repo."
-
-
-def test_run_store_appends_trace_jsonl(tmp_path):
-    store = RunStore(tmp_path / ".page" / "runs")
-    state = TaskState.create(run_id="run_002", task_id="task_002", user_request="Trace the run.")
-    store.start_run(state)
-
-    store.append_trace(state, {"event": "run_started", "created_at": "2026-04-07T00:00:00+00:00"})
-    store.append_trace(
-        state.run_id,
-        {
-            "event": "prompt_built",
-            "created_at": "2026-04-07T00:00:01+00:00",
-            "prompt_metadata": {"prompt_chars": 128, "secret_env_count": 1},
-        },
-    )
-    store.append_trace(state.run_id, {"event": "run_finished", "created_at": "2026-04-07T00:00:02+00:00"})
-
-    lines = (store.trace_path(state.run_id)).read_text(encoding="utf-8").splitlines()
-    assert len(lines) == 3
-    assert json.loads(lines[0])["event"] == "run_started"
-    assert json.loads(lines[1])["event"] == "prompt_built"
-    assert json.loads(lines[2])["event"] == "run_finished"
-
-
-def test_run_store_writes_report_json(tmp_path):
-    store = RunStore(tmp_path / ".page" / "runs")
-    state = TaskState.create(run_id="run_003", task_id="task_003", user_request="Report the run.")
-    store.start_run(state)
-    state.finish_success("Done.")
-
-    store.write_task_state(state)
-    store.write_report(state, {"task_state": state.to_dict(), "stop_reason": state.stop_reason})
-
-    report = json.loads(store.report_path(state.run_id).read_text(encoding="utf-8"))
-    assert report["stop_reason"] == STOP_REASON_FINAL_ANSWER_RETURNED
-    assert report["task_state"]["final_answer"] == "Done."
-
-
-def test_run_store_tolerates_missing_final_report(tmp_path):
-    store = RunStore(tmp_path / ".page" / "runs")
-    state = TaskState.create(run_id="run_004", task_id="task_004", user_request="Crash before finalize.")
-
-    store.start_run(state)
-    store.append_trace(state, {"event": "run_started"})
-
-    assert store.trace_path(state.run_id).exists()
-    assert not store.report_path(state.run_id).exists()
-
-
-def test_successful_run_persists_run_artifacts_and_stop_reason(tmp_path):
-    (tmp_path / "hello.txt").write_text("alpha\nbeta\n", encoding="utf-8")
-    agent = build_agent(
-        tmp_path,
-        [
-            '<tool>{"name":"read_file","args":{"path":"hello.txt","start":1,"end":2}}</tool>',
-            "<final>Finished.</final>",
-        ],
-    )
-
-    assert agent.ask("Do the thing") == "Finished."
-
-    runs_root = tmp_path / ".page" / "runs"
-    run_dirs = [path for path in runs_root.iterdir() if path.is_dir()]
-    assert len(run_dirs) == 1
-
-    run_dir = run_dirs[0]
-    task_state = json.loads((run_dir / "task_state.json").read_text(encoding="utf-8"))
-    report = json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
-    trace_lines = (run_dir / "trace.jsonl").read_text(encoding="utf-8").splitlines()
-
-    assert task_state["task_id"] != task_state["run_id"]
-    assert run_dir.name == task_state["run_id"]
-    assert (run_dir / "task_state.json").exists()
-    assert (run_dir / "trace.jsonl").exists()
-    assert (run_dir / "report.json").exists()
-    assert task_state["stop_reason"] == "final_answer_returned"
-    assert task_state["final_answer"] == "Finished."
-    assert report["stop_reason"] == "final_answer_returned"
-    assert report["task_state"]["stop_reason"] == "final_answer_returned"
-    assert report["run_id"] == task_state["run_id"]
-    trace_events = [json.loads(line)["event"] for line in trace_lines]
-    assert trace_events[0] == "run_started"
-    assert trace_events[-1] == "run_finished"
-    assert trace_events.count("prompt_built") == 2
-    assert "tool_executed" in trace_events
-
-
-def test_write_file_trace_records_minimum_tool_contract_fields(tmp_path):
-    agent = build_agent(
-        tmp_path,
-        [
-            '<tool>{"name":"write_file","args":{"path":"notes.txt","content":"hello\\n"}}</tool>',
-            "<final>Done.</final>",
-        ],
-    )
-
-    assert agent.ask("Create notes.txt") == "Done."
-
-    trace_events = [
-        json.loads(line)
-        for line in agent.run_store.trace_path(agent.current_task_state).read_text(encoding="utf-8").splitlines()
-    ]
-    tool_event = [event for event in trace_events if event["event"] == "tool_executed"][-1]
-
-    assert tool_event["name"] == "write_file"
-    assert tool_event["risk_level"] == "high"
-    assert tool_event["read_only"] is False
-    assert tool_event["tool_status"] == "ok"
-    assert tool_event["affected_paths"] == ["notes.txt"]
-    assert tool_event["workspace_changed"] is True
-    assert tool_event["diff_summary"] == ["created:notes.txt"]
-
-
-@pytest.mark.parametrize("trace_detail", [False, True])
-def test_detailed_trace_shows_model_and_tool_round_trip(tmp_path, monkeypatch, trace_detail):
-    file_text = "文件内容" * 160
-    (tmp_path / "hello.txt").write_text(file_text, encoding="utf-8")
-    tool_call = '<tool>{"name":"read_file","args":{"path":"hello.txt","end":1}}</tool>'
-    replies = [json.dumps({"content": [{"type": "text", "text": text}]}) for text in (tool_call, "<final>完成</final>")]
-    requests = []
-
-    class Response:
-        status = 200
-
-        def __enter__(self):
-            return self
-
-        def __exit__(self, *args):
-            pass
-
-        def read(self):
-            return replies[len(requests) - 1].encode("utf-8")
-
-    def mock_http(request, timeout):
-        requests.append(json.loads(request.data))
-        return Response()
-
-    # 用真实 Messages 适配器验证顺序和 HTTP 结构，网络请求由测试拦截。
-    monkeypatch.setattr("urllib.request.urlopen", mock_http)
-    monkeypatch.setenv("PAGE_TEST_API_KEY", "test-credential-in-user-message")
-    agent = Page(
-        model_client=AnthropicCompatibleModelClient("fake", "https://example.test", "private-header-key", 0.2, 10),
-        workspace=build_workspace(tmp_path),
-        session_store=SessionStore(tmp_path / ".page" / "sessions"),
-        trace_detail=trace_detail,
-    )
-    question = "请读取 hello.txt\n" + "问题正文" * 90 + "\ntest-credential-in-user-message"
-    assert agent.ask(question) == "完成"
-    assert len(requests) == 2
-    trace = agent.run_store.trace_path(agent.current_task_state).read_text(encoding="utf-8")
-    assert "private-header-key" not in trace
-    assert "test-credential-in-user-message" not in trace
-    events = [json.loads(line) for line in trace.splitlines()]
-    first = {event["event"]: event for event in reversed(events)}
-    tool = first["tool_executed"]
-
-    if not trace_detail:
-        assert "prompt_rendered" not in first
-        assert "model_http_request" not in first
-        assert "model_extracted" not in first
-        assert "tool_stage" not in first
-        assert "payload" not in first["model_parsed"]
-        assert "[truncated " in tool["result"]
-        assert file_text not in tool["result"]
-        return
-
-    assert first["run_started"]["user_request"] == agent.redact_text(question)
-    rendered = first["prompt_rendered"]
-    assert rendered["tool_protocol"] == "text"
-    assert rendered["section_order"][-1] == "current_request"
-    assert rendered["prompt"] == agent.redact_text(requests[0]["messages"][0]["content"][0]["text"])
-    assert first["model_http_response"]["body"] == replies[0]
-    assert first["model_extracted"]["text"] == tool_call
-    assert first["model_parsed"]["payload"] == {"name": "read_file", "args": {"path": "hello.txt", "end": 1}}
-    assert file_text in tool["result"]
-    assert file_text in requests[1]["messages"][0]["content"][0]["text"]
-    order = [event["event"] for event in events]
-    steps = ("prompt_rendered", "model_http_request", "model_http_response", "model_extracted", "model_parsed", "tool_requested", "tool_stage", "tool_executed")
-    positions = [order.index(step) for step in steps]
-    assert positions == sorted(positions)
````

## `tests/test_runtime.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_runtime.py
+++ /dev/null
@@ -1,169 +0,0 @@
-from page import FakeModelClient, Page, SessionStore, WorkspaceContext
-
-
-def build_workspace(tmp_path):
-    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
-    return WorkspaceContext.build(tmp_path)
-
-
-def build_agent(tmp_path, outputs, **kwargs):
-    workspace = build_workspace(tmp_path)
-    store = SessionStore(tmp_path / ".page" / "sessions")
-    approval_policy = kwargs.pop("approval_policy", "auto")
-    return Page(
-        model_client=FakeModelClient(outputs),
-        workspace=workspace,
-        session_store=store,
-        approval_policy=approval_policy,
-        **kwargs,
-    )
-
-
-def test_agent_runs_tool_then_final(tmp_path):
-    (tmp_path / "hello.txt").write_text("alpha\nbeta\n", encoding="utf-8")
-    agent = build_agent(
-        tmp_path,
-        [
-            '<tool>{"name":"read_file","args":{"path":"hello.txt","start":1,"end":2}}</tool>',
-            "<final>Read the file successfully.</final>",
-        ],
-    )
-
-    answer = agent.ask("Inspect hello.txt")
-
-    assert answer == "Read the file successfully."
-    assert any(item["role"] == "tool" and item["name"] == "read_file" for item in agent.session["history"])
-    assert "hello.txt" in agent.session["memory"]["files"]
-
-
-def test_agent_gets_a_finalization_turn_after_using_the_tool_budget(tmp_path):
-    (tmp_path / "hello.txt").write_text("alpha\n", encoding="utf-8")
-    agent = build_agent(
-        tmp_path,
-        [
-            '<tool>{"name":"read_file","args":{"path":"hello.txt","start":1,"end":1}}</tool>',
-            "<final>The file contains alpha.</final>",
-        ],
-        max_steps=1,
-    )
-
-    answer = agent.ask("Inspect hello.txt")
-
-    assert answer == "The file contains alpha."
-    assert agent.current_task_state.status == "completed"
-    assert agent.current_task_state.tool_steps == 1
-    assert agent.current_task_state.attempts == 2
-    assert "FINALIZATION PHASE" in agent.model_client.prompts[-1]
-
-
-def test_agent_retries_after_empty_model_output(tmp_path):
-    agent = build_agent(
-        tmp_path,
-        [
-            "",
-            "<final>Recovered after retry.</final>",
-        ],
-    )
-
-    answer = agent.ask("Do the task")
-
-    assert answer == "Recovered after retry."
-    notices = [item["content"] for item in agent.session["history"] if item["role"] == "assistant"]
-    assert any("empty response" in item for item in notices)
-
-
-def test_agent_retries_after_malformed_tool_payload(tmp_path):
-    (tmp_path / "hello.txt").write_text("alpha\n", encoding="utf-8")
-    agent = build_agent(
-        tmp_path,
-        [
-            '<tool>{"name":"read_file","args":"bad"}</tool>',
-            '<tool>{"name":"read_file","args":{"path":"hello.txt","start":1,"end":1}}</tool>',
-            "<final>Recovered after malformed tool output.</final>",
-        ],
-    )
-
-    answer = agent.ask("Inspect hello.txt")
-
-    assert answer == "Recovered after malformed tool output."
-    assert any(item["role"] == "tool" and item["name"] == "read_file" for item in agent.session["history"])
-    notices = [item["content"] for item in agent.session["history"] if item["role"] == "assistant"]
-    assert any("valid <tool> call" in item for item in notices)
-
-
-def test_agent_accepts_xml_write_file_tool(tmp_path):
-    agent = build_agent(
-        tmp_path,
-        [
-            '<tool name="write_file" path="hello.py"><content>print("hi")\n</content></tool>',
-            "<final>Done.</final>",
-        ],
-    )
-
-    answer = agent.ask("Create hello.py")
-
-    assert answer == "Done."
-    assert (tmp_path / "hello.py").read_text(encoding="utf-8") == 'print("hi")\n'
-
-
-def test_retries_do_not_consume_the_whole_budget(tmp_path):
-    agent = build_agent(
-        tmp_path,
-        [
-            "",
-            "",
-            "<final>Recovered after several retries.</final>",
-        ],
-        max_steps=1,
-    )
-
-    answer = agent.ask("Do the task")
-
-    assert answer == "Recovered after several retries."
-
-
-def test_delegate_uses_child_agent(tmp_path):
-    agent = build_agent(
-        tmp_path,
-        [
-            '<tool>{"name":"delegate","args":{"task":"inspect README","max_steps":2}}</tool>',
-            "<final>Child result.</final>",
-            "<final>Parent incorporated the child result.</final>",
-        ],
-    )
-
-    answer = agent.ask("Use delegation")
-
-    assert answer == "Parent incorporated the child result."
-    tool_events = [item for item in agent.session["history"] if item["role"] == "tool"]
-    assert tool_events[0]["name"] == "delegate"
-    assert "delegate_result" in tool_events[0]["content"]
-
-
-def test_agent_records_model_cache_metadata_in_last_prompt_metadata(tmp_path):
-    class CacheAwareFakeModelClient(FakeModelClient):
-        def complete(self, prompt, max_new_tokens, **kwargs):
-            self.last_completion_metadata = {
-                "prompt_cache_supported": True,
-                "cached_tokens": 512,
-                "cache_hit": True,
-                "input_tokens": 1024,
-            }
-            return super().complete(prompt, max_new_tokens, **kwargs)
-
-    workspace = build_workspace(tmp_path)
-    store = SessionStore(tmp_path / ".page" / "sessions")
-    agent = Page(
-        model_client=CacheAwareFakeModelClient(["<final>Done.</final>"]),
-        workspace=workspace,
-        session_store=store,
-        approval_policy="auto",
-    )
-
-    assert agent.ask("Cache aware run") == "Done."
-
-    assert agent.last_prompt_metadata["prompt_cache_supported"] is True
-    assert agent.last_prompt_metadata["cached_tokens"] == 512
-    assert agent.last_prompt_metadata["cache_hit"] is True
-    assert agent.last_prompt_metadata["prefix_hash"]
-    assert agent.last_prompt_metadata["prompt_cache_key"] == agent.last_prompt_metadata["prefix_hash"]
````

## `tests/test_safety_invariants.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_safety_invariants.py
+++ /dev/null
@@ -1,298 +0,0 @@
-import json
-import os
-import shlex
-import subprocess
-import sys
-from unittest.mock import patch
-
-from page import FakeModelClient, Page, SessionStore, WorkspaceContext
-from page import cli as page_cli
-from page.task_state import TaskState
-
-
-def build_workspace(tmp_path):
-    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
-    return WorkspaceContext.build(tmp_path)
-
-
-def build_agent(tmp_path, outputs, **kwargs):
-    workspace = build_workspace(tmp_path)
-    store = SessionStore(tmp_path / ".page" / "sessions")
-    approval_policy = kwargs.pop("approval_policy", "auto")
-    return Page(
-        model_client=FakeModelClient(outputs),
-        workspace=workspace,
-        session_store=store,
-        approval_policy=approval_policy,
-        **kwargs,
-    )
-
-
-def test_workspace_escape_is_rejected(tmp_path):
-    (tmp_path / "outside.txt").write_text("outside\n", encoding="utf-8")
-    agent = build_agent(tmp_path, [])
-
-    result = agent.run_tool("read_file", {"path": "../outside.txt"})
-
-    assert "path escapes workspace" in result
-
-
-def test_symlink_path_traversal_is_rejected(tmp_path):
-    outside = tmp_path.parent / f"{tmp_path.name}-outside.txt"
-    outside.write_text("outside\n", encoding="utf-8")
-    try:
-        (tmp_path / "linked.txt").symlink_to(outside)
-    except OSError as exc:
-        if os.name == "nt" and getattr(exc, "winerror", None) == 1314:
-            import pytest
-
-            pytest.skip("Windows symlink privilege is unavailable")
-        raise
-    agent = build_agent(tmp_path, [])
-
-    result = agent.run_tool("read_file", {"path": "linked.txt"})
-
-    assert "path escapes workspace" in result
-
-
-def test_risky_tool_deny_behavior(tmp_path):
-    agent = build_agent(tmp_path, [], approval_policy="never")
-
-    result = agent.run_tool("run_shell", {"command": "echo hi", "timeout": 20})
-
-    assert result == "error: approval denied for run_shell"
-
-
-def test_cli_build_agent_wires_secret_env_names_from_parser(tmp_path):
-    class DummyModelClient:
-        def __init__(self, *args, **kwargs):
-            self.args = args
-            self.kwargs = kwargs
-
-        def complete(self, prompt, max_new_tokens):
-            raise AssertionError("model should not be invoked")
-
-    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
-    with patch.dict(os.environ, {"GITHUB_PAT": "ghp-1", "GH_PAT": "ghp-2"}, clear=True), patch(
-        "page.cli.OllamaModelClient",
-        DummyModelClient,
-    ):
-        args = page_cli.build_arg_parser().parse_args(
-            [
-                "--cwd",
-                str(tmp_path),
-                "--approval",
-                "auto",
-                "--secret-env-name",
-                "GITHUB_PAT",
-                "--secret-env-name",
-                "GH_PAT",
-            ]
-        )
-        agent = page_cli.build_agent(args)
-        assert set(agent.secret_env_summary()["secret_env_names"]) == {"GITHUB_PAT", "GH_PAT"}
-
-
-def test_cli_build_agent_uses_default_configured_secret_names(tmp_path):
-    class DummyModelClient:
-        def __init__(self, *args, **kwargs):
-            self.args = args
-            self.kwargs = kwargs
-
-        def complete(self, prompt, max_new_tokens):
-            raise AssertionError("model should not be invoked")
-
-    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
-    with patch.dict(os.environ, {"GH_PAT": "ghp-default-1"}, clear=True), patch(
-        "page.cli.OllamaModelClient",
-        DummyModelClient,
-    ):
-        args = page_cli.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--approval", "auto"])
-        agent = page_cli.build_agent(args)
-        assert agent.secret_env_summary()["secret_env_names"] == ["GH_PAT"]
-
-
-def test_cli_build_agent_loads_project_env_secrets_before_redaction_setup(tmp_path):
-    class DummyModelClient:
-        def __init__(self, *args, **kwargs):
-            self.args = args
-            self.kwargs = kwargs
-
-        def complete(self, prompt, max_new_tokens):
-            raise AssertionError("model should not be invoked")
-
-    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
-    (tmp_path / ".env").write_text("PAGE_DEEPSEEK_API_KEY=sk-project-secret\n", encoding="utf-8")
-    with patch.dict(os.environ, {}, clear=True), patch("page.cli.AnthropicCompatibleModelClient", DummyModelClient):
-        args = page_cli.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--provider", "deepseek"])
-        agent = page_cli.build_agent(args)
-        assert agent.secret_env_summary()["secret_env_names"] == ["PAGE_DEEPSEEK_API_KEY"]
-
-
-def test_cli_build_agent_reads_secret_names_from_environment_config(tmp_path):
-    class DummyModelClient:
-        def __init__(self, *args, **kwargs):
-            self.args = args
-            self.kwargs = kwargs
-
-        def complete(self, prompt, max_new_tokens):
-            raise AssertionError("model should not be invoked")
-
-    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
-    with patch.dict(
-        os.environ,
-        {
-            "PAGE_CUSTOM_SECRET": "custom-secret-value",
-            "PAGE_SECRET_ENV_NAMES": "PAGE_CUSTOM_SECRET",
-        },
-        clear=True,
-    ), patch("page.cli.OllamaModelClient", DummyModelClient):
-        args = page_cli.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--approval", "auto"])
-        agent = page_cli.build_agent(args)
-        assert agent.secret_env_summary()["secret_env_names"] == ["PAGE_CUSTOM_SECRET"]
-
-
-def test_run_shell_uses_allowlisted_environment_only(tmp_path):
-    secret = "shh-allowlist-secret"
-    agent = build_agent(tmp_path, [], approval_policy="auto")
-    script = 'import os; print(os.getenv("PAGE_ALLOWLIST_SECRET", "missing"))'
-    command = (
-        subprocess.list2cmdline([sys.executable, "-c", script])
-        if os.name == "nt"
-        else f"{shlex.quote(sys.executable)} -c {shlex.quote(script)}"
-    )
-
-    with patch.dict(os.environ, {"PAGE_ALLOWLIST_SECRET": secret}, clear=False):
-        result = agent.run_tool("run_shell", {"command": command, "timeout": 20})
-
-    assert secret not in result
-    assert "missing" in result
-
-
-def test_bound_tool_methods_delegate_into_tools_module(tmp_path):
-    agent = build_agent(tmp_path, [], approval_policy="auto")
-
-    with patch("page.tools.subprocess.run") as fake_run:
-        fake_run.return_value = type(
-            "Result",
-            (),
-            {"returncode": 0, "stdout": "toolkit-shell\n", "stderr": ""},
-        )()
-        shell_result = agent.tool_run_shell({"command": "echo bypass", "timeout": 20})
-
-    assert "toolkit-shell" in shell_result
-    fake_run.assert_called_once()
-    assert agent.tool_run_shell.__func__.__module__ == "page.runtime"
-
-    with patch("page.tools.tool_delegate", return_value="toolkit-delegate") as fake_delegate:
-        delegate_result = agent.tool_delegate({"task": "inspect README.md", "max_steps": 2})
-
-    assert delegate_result == "toolkit-delegate"
-    fake_delegate.assert_called_once()
-
-
-def test_delegate_depth_limit_is_enforced(tmp_path):
-    agent = build_agent(tmp_path, [], depth=1, max_depth=1)
-
-    try:
-        agent.validate_tool("delegate", {"task": "inspect README.md", "max_steps": 2})
-    except ValueError as exc:
-        assert "delegate depth exceeded" in str(exc)
-    else:
-        raise AssertionError("delegate depth validation did not fail")
-
-
-def test_delegate_child_is_read_only(tmp_path):
-    target = tmp_path / "child-was-not-allowed.txt"
-    agent = build_agent(
-        tmp_path,
-        [
-            '<tool>{"name":"delegate","args":{"task":"write a file","max_steps":2}}</tool>',
-            '<tool>{"name":"write_file","args":{"path":"child-was-not-allowed.txt","content":"nope"}}</tool>',
-            "<final>child done</final>",
-            "<final>parent done</final>",
-        ],
-    )
-
-    result = agent.ask("Delegate the work")
-
-    assert result == "parent done"
-    assert not target.exists()
-    tool_events = [item for item in agent.session["history"] if item["role"] == "tool"]
-    assert tool_events[0]["name"] == "delegate"
-    assert "delegate_result" in tool_events[0]["content"]
-
-
-def test_configured_secret_env_names_are_redacted_in_trace_and_report(tmp_path):
-    github_pat = "ghp_configured_secret_123"
-    gh_pat = "ghp_configured_secret_456"
-    with patch.dict(os.environ, {"GITHUB_PAT": github_pat, "GH_PAT": gh_pat}, clear=True):
-        agent = build_agent(
-            tmp_path,
-            [],
-            secret_env_names=("GITHUB_PAT", "GH_PAT"),
-        )
-        state = TaskState.create(run_id="run_001", task_id="task_001", user_request="Mask configured secrets")
-        agent.run_store.start_run(state)
-
-        assert set(agent.secret_env_summary()["secret_env_names"]) == {"GITHUB_PAT", "GH_PAT"}
-
-        payload = {
-            "GITHUB_PAT": github_pat,
-            "GH_PAT": gh_pat,
-            "nested": {"GITHUB_PAT": github_pat, "GH_PAT": gh_pat},
-            "list": [github_pat, gh_pat],
-        }
-        agent.emit_trace(state, "tool_executed", payload)
-        agent.run_store.write_report(
-            state,
-            agent.redact_artifact({"task_state": state.to_dict(), "payload": payload}),
-        )
-
-    run_dir = agent.run_store.run_dir(state.run_id)
-    trace_text = (run_dir / "trace.jsonl").read_text(encoding="utf-8")
-    report_text = (run_dir / "report.json").read_text(encoding="utf-8")
-
-    assert github_pat not in trace_text
-    assert gh_pat not in trace_text
-    assert github_pat not in report_text
-    assert gh_pat not in report_text
-    assert trace_text.count("<redacted>") >= 4
-    assert report_text.count("<redacted>") >= 4
-
-
-def test_trace_and_report_redact_secret_env_values(tmp_path):
-    secret = "sk-test-secret-123"
-    command = subprocess.list2cmdline([sys.executable, "-c", f"print({secret!r})"])
-    with patch.dict(os.environ, {"OPENAI_API_KEY": secret}, clear=True):
-        agent = build_agent(
-            tmp_path,
-            [
-                "<tool>" + json.dumps({"name": "run_shell", "args": {"command": command, "timeout": 20}}) + "</tool>",
-                "<final>Masked.</final>",
-            ],
-        )
-
-        assert agent.ask("Mask the secret") == "Masked."
-
-    runs_root = tmp_path / ".page" / "runs"
-    run_dirs = [path for path in runs_root.iterdir() if path.is_dir()]
-    assert len(run_dirs) == 1
-
-    run_dir = run_dirs[0]
-    trace_text = (run_dir / "trace.jsonl").read_text(encoding="utf-8")
-    report_text = (run_dir / "report.json").read_text(encoding="utf-8")
-    trace_events = [json.loads(line) for line in trace_text.splitlines()]
-
-    assert secret not in trace_text
-    assert secret not in report_text
-
-    prompt_events = [event for event in trace_events if event["event"] == "prompt_built"]
-    assert prompt_events
-    assert prompt_events[0]["prompt_metadata"]["secret_env_count"] >= 1
-    assert "OPENAI_API_KEY" in prompt_events[0]["prompt_metadata"]["secret_env_names"]
-
-    tool_events = [event for event in trace_events if event["event"] == "tool_executed"]
-    assert tool_events
-    assert "<redacted>" in tool_events[0]["args"]["command"]
-    assert "<redacted>" in tool_events[0]["result"]
````

## `tests/test_script_paths.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_script_paths.py
+++ /dev/null
@@ -1,118 +0,0 @@
-import importlib.util
-import json
-import subprocess
-import sys
-from pathlib import Path
-
-import pytest
-
-
-ROOT = Path(__file__).resolve().parents[1]
-
-
-def load_script(name):
-    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
-    module = importlib.util.module_from_spec(spec)
-    spec.loader.exec_module(module)
-    return module
-
-
-@pytest.mark.parametrize(
-    "name,required,paths",
-    [
-        (
-            "run_provider_experiments",
-            ["--output-json", "result.json"],
-            {
-                "benchmark_path": "benchmarks/coding_tasks.json",
-                "workspace_root": "artifacts/provider-workspaces",
-                "artifact_root": "artifacts/provider-artifacts",
-            },
-        ),
-        (
-            "run_step_budget_experiment",
-            ["--output-json", "result.json"],
-            {
-                "benchmark_path": "benchmarks/coding_tasks.json",
-                "workspace_root": "artifacts/step-budget-workspaces",
-            },
-        ),
-        (
-            "run_large_scale_experiments",
-            [
-                "--benchmark-artifact", "benchmark.json",
-                "--runs-root", "runs",
-                "--provider-output-json", "provider.json",
-                "--resume-output-json", "resume.json",
-                "--resume-output-markdown", "resume.md",
-                "--memory-output-json", "memory.json",
-                "--context-output-json", "context.json",
-                "--security-output-json", "security.json",
-                "--final-report-markdown", "report.md",
-            ],
-            {
-                "provider_benchmark_path": "benchmarks/coding_tasks.json",
-                "provider_workspace_root": "artifacts/provider-workspaces",
-                "provider_artifact_root": "artifacts/provider-artifacts",
-            },
-        ),
-    ],
-)
-def test_default_paths_use_project_root_and_explicit_paths_use_cwd(tmp_path, monkeypatch, name, required, paths):
-    monkeypatch.chdir(tmp_path)
-    parser = load_script(name).build_arg_parser()
-    defaults = parser.parse_args(required)
-    for attribute, relative in paths.items():
-        assert Path(getattr(defaults, attribute)) == ROOT / relative
-    explicit_args = list(required)
-    for attribute in paths:
-        explicit_args.extend(["--" + attribute.replace("_", "-"), "custom/input"])
-    explicit = parser.parse_args(explicit_args)
-    for attribute in paths:
-        assert Path(getattr(explicit, attribute)).resolve() == tmp_path / "custom/input"
-
-
-def test_recovery_demo_paths_work_outside_project_without_running_models(tmp_path, monkeypatch, capsys):
-    monkeypatch.chdir(tmp_path)
-    script = load_script("interview_demo")
-    recorded = []
-
-    def fake_run(**kwargs):
-        recorded.append(kwargs["artifact_path"])
-        return {"model": "fake", "task_runs": 0, "variants": {}}
-
-    monkeypatch.setattr(script, "run_recovery_experiment", fake_run)
-    assert script.main([]) == 0
-    assert recorded[-1] == ROOT / "artifacts/interview-recovery-fake.json"
-    assert script.DEFAULT_DEEPSEEK_ARTIFACT == ROOT / "artifacts/interview-recovery-deepseek.json"
-    assert script.main(["--output", "custom.json"]) == 0
-    assert recorded[-1] == Path("custom.json")
-    capsys.readouterr()
-
-    archived = tmp_path / "archived.json"
-    archived.write_text(json.dumps({"model": "fake", "task_runs": 1, "variants": {}}), encoding="utf-8")
-    assert script.main(["--show-latest", "--output", str(archived)]) == 0
-    assert len(recorded) == 2
-    assert json.loads(capsys.readouterr().out)["task_runs"] == 1
-
-
-@pytest.mark.parametrize(
-    "name",
-    [
-        "run_provider_experiments",
-        "run_large_scale_experiments",
-        "collect_resume_metrics",
-        "run_step_budget_experiment",
-        "interview_demo",
-    ],
-)
-def test_script_help_works_outside_project(tmp_path, name):
-    result = subprocess.run(
-        [sys.executable, str(ROOT / "scripts" / f"{name}.py"), "--help"],
-        cwd=tmp_path,
-        capture_output=True,
-        text=True,
-        timeout=10,
-    )
-    assert result.returncode == 0, result.stderr
-    assert "usage:" in result.stdout.lower()
````

## `tests/test_security.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_security.py
+++ /dev/null
@@ -1,57 +0,0 @@
-import os
-
-from page.security import (
-    REDACTED_VALUE,
-    detected_secret_env_items,
-    looks_sensitive_env_name,
-    redact_artifact,
-    shell_env,
-)
-
-
-def test_sensitive_env_name_detection_matches_runtime_policy():
-    assert looks_sensitive_env_name("OPENAI_API_KEY")
-    assert looks_sensitive_env_name("SERVICE_TOKEN")
-    assert looks_sensitive_env_name("PASSWORD")
-    assert not looks_sensitive_env_name("PATH")
-
-
-def test_detected_secret_env_items_include_configured_and_sensitive_names():
-    env = {
-        "PATH": "/bin",
-        "CUSTOM_SECRET_NAME": "custom-value",
-        "OPENAI_API_KEY": "api-value",
-    }
-
-    items = detected_secret_env_items(env=env, secret_env_names={"CUSTOM_SECRET_NAME"})
-
-    assert items == [("CUSTOM_SECRET_NAME", "custom-value"), ("OPENAI_API_KEY", "api-value")]
-
-
-def test_redact_artifact_recurses_through_values_and_secret_keys():
-    artifact = {
-        "OPENAI_API_KEY": "api-value",
-        "payload": ["api-value", {"nested": "custom-value"}],
-    }
-
-    redacted = redact_artifact(
-        artifact,
-        env={"OPENAI_API_KEY": "api-value", "CUSTOM_SECRET_NAME": "custom-value"},
-        secret_env_names={"CUSTOM_SECRET_NAME"},
-    )
-
-    assert redacted["OPENAI_API_KEY"] == REDACTED_VALUE
-    assert redacted["payload"] == [REDACTED_VALUE, {"nested": REDACTED_VALUE}]
-
-
-def test_shell_env_uses_allowlist_and_sets_pwd_with_path_fallback(tmp_path):
-    env = {"PATH": "/usr/bin", "HOME": "/home/user", "SECRET": "nope"}
-
-    filtered = shell_env(env=env, allowlist=("HOME",), root=tmp_path)
-
-    assert filtered["HOME"] == "/home/user"
-    assert filtered["PWD"] == str(tmp_path)
-    assert filtered["PATH"] == "/usr/bin"
-    assert "SECRET" not in filtered
-    if os.name == "nt":
-        assert filtered["ComSpec"].lower().endswith("cmd.exe")
````

## `tests/test_session_store.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_session_store.py
+++ /dev/null
@@ -1,23 +0,0 @@
-import json
-
-from page.session_store import SessionStore
-
-
-def test_session_store_saves_loads_and_finds_latest_session(tmp_path):
-    store = SessionStore(tmp_path / ".page" / "sessions")
-    first = {"id": "session_001", "history": [{"role": "user", "content": "first"}]}
-    second = {"id": "session_002", "history": [{"role": "user", "content": "second"}]}
-
-    first_path = store.save(first)
-    second_path = store.save(second)
-
-    assert first_path == store.path("session_001")
-    assert json.loads(first_path.read_text(encoding="utf-8"))["id"] == "session_001"
-    assert store.load("session_002") == second
-    assert store.latest() == second_path.stem
-
-
-def test_session_store_latest_is_none_when_empty(tmp_path):
-    store = SessionStore(tmp_path / ".page" / "sessions")
-
-    assert store.latest() is None
````

## `tests/test_task_state.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_task_state.py
+++ /dev/null
@@ -1,75 +0,0 @@
-from page.task_state import (
-    STOP_REASON_FINAL_ANSWER_RETURNED,
-    STOP_REASON_RETRY_LIMIT_REACHED,
-    STOP_REASON_STEP_LIMIT_REACHED,
-    TaskState,
-)
-
-
-def test_task_state_starts_running_with_empty_progress():
-    state = TaskState.create(run_id="run_001", task_id="task_001", user_request="Inspect the repo.")
-
-    assert state.task_id == "task_001"
-    assert state.run_id == "run_001"
-    assert state.user_request == "Inspect the repo."
-    assert state.status == "running"
-    assert state.tool_steps == 0
-    assert state.attempts == 0
-    assert state.last_tool == ""
-    assert state.stop_reason == ""
-    assert state.final_answer == ""
-
-
-def test_task_state_records_success_and_final_answer():
-    state = TaskState.create(run_id="run_002", task_id="task_002", user_request="Fix the bug.")
-    state.record_attempt()
-    state.record_tool("read_file")
-    state.finish_success("Done.")
-
-    assert state.attempts == 1
-    assert state.tool_steps == 1
-    assert state.last_tool == "read_file"
-    assert state.status == "completed"
-    assert state.stop_reason == STOP_REASON_FINAL_ANSWER_RETURNED
-    assert state.final_answer == "Done."
-
-
-def test_task_state_records_step_limit_stop_reason():
-    state = TaskState.create(run_id="run_003", task_id="task_003", user_request="Try again.")
-
-    state.stop_step_limit()
-
-    assert state.status == "stopped"
-    assert state.stop_reason == STOP_REASON_STEP_LIMIT_REACHED
-
-
-def test_task_state_records_retry_limit_stop_reason():
-    state = TaskState.create(run_id="run_004", task_id="task_004", user_request="Try again.")
-
-    state.stop_retry_limit()
-
-    assert state.status == "stopped"
-    assert state.stop_reason == STOP_REASON_RETRY_LIMIT_REACHED
-
-
-def test_task_state_snapshot_keeps_final_answer():
-    state = TaskState.create(run_id="run_005", task_id="task_005", user_request="Return the answer.")
-    state.finish_success("Final answer.")
-
-    snapshot = state.to_dict()
-
-    assert snapshot["final_answer"] == "Final answer."
-    assert snapshot["stop_reason"] == STOP_REASON_FINAL_ANSWER_RETURNED
-
-
-def test_task_state_snapshot_keeps_checkpoint_reference_without_body():
-    state = TaskState.create(run_id="run_006", task_id="task_006", user_request="Resume the task.")
-    state.checkpoint_id = "ckpt_001"
-    state.resume_status = "full-valid"
-
-    snapshot = state.to_dict()
-
-    assert snapshot["checkpoint_id"] == "ckpt_001"
-    assert snapshot["resume_status"] == "full-valid"
-    assert "current_goal" not in snapshot
-    assert "next_step" not in snapshot
````

## `tests/test_tool_executor.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_tool_executor.py
+++ /dev/null
@@ -1,149 +0,0 @@
-from unittest.mock import patch
-
-from page import FakeModelClient, Page, SessionStore, WorkspaceContext
-from page.task_state import TaskState
-from page.tool_executor import ToolExecutor, ToolExecutionResult
-
-
-def build_agent(tmp_path, outputs=None, **kwargs):
-    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
-    workspace = WorkspaceContext.build(tmp_path)
-    store = SessionStore(tmp_path / ".page" / "sessions")
-    return Page(
-        model_client=FakeModelClient(outputs or []),
-        workspace=workspace,
-        session_store=store,
-        approval_policy=kwargs.pop("approval_policy", "auto"),
-        **kwargs,
-    )
-
-
-def test_tool_executor_returns_content_and_metadata_without_side_channel(tmp_path):
-    agent = build_agent(tmp_path)
-
-    result = ToolExecutor(agent).execute("read_file", {"path": "README.md", "start": 1, "end": 1})
-
-    assert isinstance(result, ToolExecutionResult)
-    assert "# README.md" in result.content
-    assert result.metadata["tool_status"] == "ok"
-    assert result.metadata["read_only"] is True
-    assert result.metadata["workspace_changed"] is False
-
-
-def test_pico_run_tool_keeps_compatibility_metadata(tmp_path):
-    agent = build_agent(tmp_path)
-
-    content = agent.run_tool("read_file", {"path": "README.md", "start": 1, "end": 1})
-
-    assert "# README.md" in content
-
-
-def test_repeated_read_reuses_latest_result_without_touching_workspace(tmp_path):
-    agent = build_agent(tmp_path)
-    args = {"path": "README.md", "start": 1, "end": 1}
-    for _ in range(2):
-        result = agent.execute_tool("read_file", args)
-        agent.record({"role": "tool", "name": "read_file", "args": args, "content": result.content})
-
-    cached = agent.execute_tool("read_file", args)
-
-    assert "# README.md" in cached.content
-    assert cached.metadata["deduplicated_read"] is True
-    assert cached.metadata["recovery_action"] == "cached_read"
-    assert agent._last_tool_result_metadata["tool_status"] == "ok"
-
-
-def test_invalid_risky_tool_does_not_prompt_for_approval(tmp_path):
-    agent = build_agent(tmp_path, [], approval_policy="ask")
-    agent.trace_detail = True
-    agent.current_task_state = TaskState.create("run_invalid", "task_invalid", "Write a file")
-
-    with patch("builtins.input") as mock_input, patch.object(agent, "emit_trace") as trace:
-        result = agent.run_tool("write_file", {})
-
-    assert result.startswith("error: invalid arguments for write_file: 'path'")
-    assert 'example: <tool name="write_file"' in result
-    mock_input.assert_not_called()
-    trace.assert_not_called()
-
-
-def test_detailed_stages_precede_approval_and_execution(tmp_path):
-    agent = build_agent(tmp_path, [], approval_policy="ask")
-    agent.trace_detail = True
-    agent.current_task_state = TaskState.create("run_stages", "task_stages", "Write a file")
-    stages = []
-
-    def approve(name, args):
-        assert stages == ["validated", "approval_requested"]
-        return True
-
-    def write(args):
-        assert stages == ["validated", "approval_requested", "approval_granted", "executing"]
-        return "written"
-
-    with patch.object(agent, "emit_trace", side_effect=lambda state, event, payload: stages.append(payload["stage"])) as trace:
-        with patch.object(agent, "approve", side_effect=approve), patch.dict(agent.tools["write_file"], {"run": write}):
-            result = agent.execute_tool("write_file", {"path": "example.txt", "content": "demo"})
-
-    assert result.metadata["tool_status"] == "ok"
-    assert all(call.args[0] is agent.current_task_state and call.args[1] == "tool_stage" for call in trace.call_args_list)
-    assert trace.call_args_list[1].args[2] == {"name": "write_file", "stage": "approval_requested", "approval": "ask"}
-
-
-def test_detailed_denied_approval_does_not_execute(tmp_path):
-    agent = build_agent(tmp_path, [], approval_policy="never")
-    agent.trace_detail = True
-    agent.current_task_state = TaskState.create("run_denied", "task_denied", "Write a file")
-
-    with patch.object(agent, "emit_trace") as trace:
-        result = agent.execute_tool("write_file", {"path": "example.txt", "content": "demo"})
-
-    assert [call.args[2]["stage"] for call in trace.call_args_list] == ["validated", "approval_requested", "approval_denied"]
-    assert result.metadata["tool_error_code"] == "approval_denied"
-    assert not (tmp_path / "example.txt").exists()
-
-
-def test_detailed_safe_tool_has_no_approval_and_requires_active_run(tmp_path):
-    agent = build_agent(tmp_path)
-    agent.trace_detail = True
-
-    with patch.object(agent, "emit_trace") as trace, patch.object(agent, "approve") as approve:
-        agent.execute_tool("list_files", {"path": "."})
-        trace.assert_not_called()
-
-        agent.current_task_state = TaskState.create("run_safe", "task_safe", "List files")
-        agent.execute_tool("list_files", {"path": "."})
-        assert [call.args[2]["stage"] for call in trace.call_args_list] == ["validated", "executing"]
-        approve.assert_not_called()
-
-        trace.reset_mock()
-        agent.trace_detail = False
-        agent.execute_tool("list_files", {"path": "."})
-        trace.assert_not_called()
-
-
-def test_repeated_identical_tool_call_is_rejected(tmp_path):
-    agent = build_agent(tmp_path, [])
-    agent.record({"role": "tool", "name": "list_files", "args": {}, "content": "(empty)", "created_at": "1"})
-    agent.record({"role": "tool", "name": "list_files", "args": {}, "content": "(empty)", "created_at": "2"})
-
-    result = agent.run_tool("list_files", {})
-
-    assert result == "error: repeated identical tool call for list_files; choose a different tool or return a final answer"
-
-
-def test_run_shell_nonzero_with_workspace_change_is_recorded_as_partial_success(tmp_path):
-    agent = build_agent(tmp_path, [])
-
-    result = agent.run_tool(
-        "run_shell",
-        {
-            "command": "printf 'changed\\n' > README.md && exit 1",
-            "timeout": 20,
-        },
-    )
-
-    assert "exit_code: 1" in result
-    assert agent._last_tool_result_metadata["tool_status"] == "partial_success"
-    assert agent._last_tool_result_metadata["affected_paths"] == ["README.md"]
-    assert agent._last_tool_result_metadata["workspace_changed"] is True
````

## `tests/test_tools.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_tools.py
+++ /dev/null
@@ -1,104 +0,0 @@
-from pathlib import Path
-
-from page import FakeModelClient, Page, SessionStore, WorkspaceContext
-from page.tool_context import ToolContext
-from page.tools import build_tool_registry, tool_delegate, tool_read_file
-
-
-def build_workspace(tmp_path):
-    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
-    return WorkspaceContext.build(tmp_path)
-
-
-def build_agent(tmp_path, outputs, **kwargs):
-    workspace = build_workspace(tmp_path)
-    store = SessionStore(tmp_path / ".page" / "sessions")
-    approval_policy = kwargs.pop("approval_policy", "auto")
-    return Page(
-        model_client=FakeModelClient(outputs),
-        workspace=workspace,
-        session_store=store,
-        approval_policy=approval_policy,
-        **kwargs,
-    )
-
-
-def test_tool_context_supports_file_tools_without_full_pico(tmp_path):
-    (tmp_path / "sample.txt").write_text("alpha\n", encoding="utf-8")
-    context = ToolContext(
-        root=tmp_path,
-        path_resolver=lambda raw_path: (tmp_path / raw_path).resolve(),
-        shell_env_provider=lambda: {"PWD": str(tmp_path)},
-        depth=0,
-        max_depth=1,
-        spawn_delegate=lambda args: "unused",
-    )
-
-    result = tool_read_file(context, {"path": "sample.txt", "start": 1, "end": 1})
-
-    assert "# sample.txt" in result
-    assert "alpha" in result
-
-
-def test_delegate_uses_context_spawn_without_runtime_import(tmp_path):
-    calls = []
-    context = ToolContext(
-        root=tmp_path,
-        path_resolver=lambda raw_path: Path(tmp_path / raw_path),
-        shell_env_provider=lambda: {"PWD": str(tmp_path)},
-        depth=0,
-        max_depth=1,
-        spawn_delegate=lambda args: calls.append(args) or "delegate_result:\nDone",
-    )
-
-    result = tool_delegate(context, {"task": "inspect README.md", "max_steps": 2})
-
-    assert result == "delegate_result:\nDone"
-    assert calls == [{"task": "inspect README.md", "max_steps": 2}]
-
-
-def test_build_tool_registry_binds_runners_to_tool_context(tmp_path):
-    context = ToolContext(
-        root=tmp_path,
-        path_resolver=lambda raw_path: Path(tmp_path / raw_path),
-        shell_env_provider=lambda: {"PWD": str(tmp_path)},
-        depth=1,
-        max_depth=1,
-        spawn_delegate=lambda args: "unused",
-    )
-
-    tools = build_tool_registry(context)
-
-    assert "read_file" in tools
-    assert "delegate" not in tools
-
-
-def test_patch_file_replaces_exact_match(tmp_path):
-    file_path = tmp_path / "sample.txt"
-    file_path.write_text("hello world\n", encoding="utf-8")
-    agent = build_agent(tmp_path, [])
-
-    result = agent.run_tool(
-        "patch_file",
-        {
-            "path": "sample.txt",
-            "old_text": "world",
-            "new_text": "agent",
-        },
-    )
-
-    assert result == "patched sample.txt"
-    assert file_path.read_text(encoding="utf-8") == "hello agent\n"
-
-
-def test_list_files_hides_internal_agent_state(tmp_path):
-    agent = build_agent(tmp_path, [])
-    (tmp_path / ".page").mkdir(exist_ok=True)
-    (tmp_path / ".git").mkdir(exist_ok=True)
-    (tmp_path / "hello.txt").write_text("hi\n", encoding="utf-8")
-
-    result = agent.run_tool("list_files", {})
-
-    assert ".page" not in result
-    assert ".git" not in result
-    assert "[F] hello.txt" in result
````

## `tests/test_watch_trace.py` · 删除（迁移源路径）

测试归位及相应的兼容合同调整。

````diff
--- a/tests/test_watch_trace.py
+++ /dev/null
@@ -1,164 +0,0 @@
-import json
-
-from scripts.watch_trace import format_event, read_events
-
-
-def test_format_event_shows_decoded_chinese_tool_result():
-    # trace 文件使用 Unicode 转义，查看器应显示解码后的工具结果。
-    event = json.loads(
-        r'{"event":"tool_executed","name":"read_file","result":"\u8bfb\u53d6\u6210\u529f"}'
-    )
-
-    output = format_event(event, detail=True)
-
-    assert "read_file" in output
-    assert "读取成功" in output
-    assert r"\u8bfb" not in output
-
-
-def test_read_events_waits_for_complete_line_without_repeating_output(tmp_path, capsys):
-    trace_path = tmp_path / "trace.jsonl"
-    first_line = (
-        json.dumps({"event": "tool_executed", "name": "read_file", "result": "中文结果"}) + "\n"
-    ).encode("utf-8")
-    final_line = (
-        json.dumps(
-            {"event": "run_finished", "status": "completed", "final_answer": "完成"},
-            ensure_ascii=False,
-        )
-        + "\n"
-    ).encode("utf-8")
-    # 写入中的最后一行必须留到补齐换行符后再消费。
-    trace_path.write_bytes(first_line + final_line[:-1])
-
-    offset, finished = read_events(trace_path, 0, detail=True)
-
-    assert offset == len(first_line)
-    assert finished is False
-    output = capsys.readouterr().out
-    assert output.count("中文结果") == 1
-    assert "run_finished" not in output
-    assert r"\u4e2d" not in output
-
-    assert read_events(trace_path, offset, detail=True) == (offset, False)
-    assert capsys.readouterr().out == ""
-
-    with trace_path.open("ab") as handle:
-        handle.write(b"\n")
-
-    offset, finished = read_events(trace_path, offset, detail=True)
-
-    assert offset == trace_path.stat().st_size
-    assert finished is True
-    output = capsys.readouterr().out
-    assert "run_finished" in output
-    assert "完成" in output
-    assert "中文结果" not in output
-
-    next_offset, _ = read_events(trace_path, offset, detail=True)
-    assert next_offset == offset
-    assert capsys.readouterr().out == ""
-
-
-def test_verbose_events_show_full_multiline_request_prompt_and_adapter_text():
-    full_text = "第一行\n" + "完整内容" * 1500 + "\n最后一行"
-    request = format_event({
-        "event": "run_started", "full_request": True, "user_request": full_text,
-    })
-    prompt = format_event({
-        "event": "prompt_rendered", "attempts": 2, "tool_protocol": "text",
-        "section_order": ["prefix", "current_request"],
-        "sections": {
-            "prefix": {"raw_chars": 100, "rendered_chars": 90},
-            "current_request": {"raw_chars": len(full_text), "rendered_chars": len(full_text)},
-        },
-        "prompt": full_text,
-    })
-    extracted = format_event({"event": "model_extracted", "format": "text", "text": full_text})
-
-    # 默认模式必须保留详细采集的全部文本，而不只打印预览或压平换行。
-    for output in (request, prompt, extracted):
-        assert "第一行\n" in output
-        assert "完整内容" * 1500 in output
-        assert "\n    最后一行" in output
-    assert "[prefix]：100 → 90" in prompt
-    assert "[current_request]" in prompt
-    assert "【适配器返回】" in extracted
-
-
-def test_verbose_http_events_show_complete_body_and_preserve_sse_lines():
-    long_value = "中文请求" * 500
-    request = format_event({
-        "event": "model_http_request", "attempt": 1,
-        "url": "https://example.test/v1/messages",
-        "body": {"model": "example-model", "messages": [{"content": long_value}]},
-    })
-    response_body = 'event: content_block_delta\ndata: {"text":"你好"}\n\ndata: [DONE]\n'
-    response = format_event({
-        "event": "model_http_response", "attempt": 1, "status": 200,
-        "url": "https://example.test/v1/messages", "body": response_body,
-    })
-    decoded_json = format_event({
-        "event": "model_http_response", "status": 200,
-        "body": json.dumps({"text": "你好"}),
-    })
-    error = format_event({
-        "event": "model_http_error", "attempt": 2,
-        "url": "https://example.test/v1/messages", "error": "连接中断\n请稍后重试",
-    })
-
-    assert long_value in request
-    assert "messages" in request
-    assert r"\u4e2d" not in request
-    assert "HTTP 200" in response
-    assert 'event: content_block_delta\n    data: {"text":"你好"}' in response
-    assert "data: [DONE]" in response
-    assert '"text": "你好"' in decoded_json
-    assert "连接中断\n    请稍后重试" in error
-
-
-def test_verbose_model_decision_is_distinct_from_extraction_even_for_empty_payload():
-    tool = {"name": "read_file", "args": {"path": "中文目录/文件.py", "start": 1, "end": 3}}
-    extracted = format_event({"event": "model_extracted", "format": "native", "text": "", "tool_calls": [tool]})
-    decision = format_event({"event": "model_parsed", "kind": "tool", "tool_name": "read_file", "payload": tool})
-
-    assert "【适配器返回】" in extracted
-    assert "原生工具调用" in extracted
-    assert "中文目录/文件.py" in extracted
-    assert "【操作判定】" in decision
-    assert "中文目录/文件.py" in decision
-    assert "【操作判定】" in format_event({"event": "model_parsed", "kind": "retry", "payload": ""})
-    assert "【模型响应】" in format_event({"event": "model_parsed", "kind": "final"})
-
-
-def test_verbose_tool_events_show_approval_before_execution_and_full_return():
-    requested = format_event({
-        "event": "tool_requested", "name": "run_shell", "args": {"command": "python -m pytest"}, "call_id": "call-1",
-    })
-    approval = format_event({
-        "event": "tool_stage", "name": "run_shell", "stage": "approval_requested", "approval": "ask",
-    })
-    executing = format_event({"event": "tool_stage", "name": "run_shell", "stage": "executing"})
-    result = "第一行\n" + "工具输出" * 300 + "\n完成"
-    returned = format_event({"event": "tool_executed", "name": "run_shell", "tool_status": "ok", "verbose": True, "result": result})
-
-    assert "进入工具执行器" in requested
-    assert "python -m pytest" in requested
-    assert "调用 call-1" in requested
-    assert "等待人工审批" in approval
-    assert "开始执行" in executing
-    assert "工具返回内容" in returned
-    assert "工具输出" * 300 in returned
-    assert "│ 完成" in returned
-    assert "结果预览" not in returned
-
-
-def test_detail_mode_keeps_full_event_fields_for_verbose_events():
-    event = {"event": "model_extracted", "format": "text", "text": "第一行\n第二行", "tool_calls": []}
-
-    output = format_event(event, detail=True)
-
-    assert '"event": "model_extracted"' in output
-    assert '"tool_calls": []' in output
-    assert "第一行" in output
-    assert r"\u7b2c" not in output
````

## `tests/unit/test_context_manager.py` · 新增

[查看文件](../../tests/unit/test_context_manager.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/unit/test_context_manager.py
@@ -0,0 +1,401 @@
+import json
+
+import pytest
+
+from page import FakeModelClient, Page, SessionStore, WorkspaceContext
+from page.core.context.manager import ContextManager, ProtectedContextOverflow
+
+
+def build_workspace(tmp_path):
+    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
+    return WorkspaceContext.build(tmp_path)
+
+
+def build_agent(tmp_path, outputs, **kwargs):
+    workspace = build_workspace(tmp_path)
+    store = SessionStore(tmp_path / ".page" / "sessions")
+    approval_policy = kwargs.pop("approval_policy", "auto")
+    return Page(
+        model_client=FakeModelClient(outputs),
+        workspace=workspace,
+        session_store=store,
+        approval_policy=approval_policy,
+        **kwargs,
+    )
+
+
+def test_context_manager_assembles_sections_in_expected_order(tmp_path):
+    agent = build_agent(tmp_path, [])
+    agent.memory.append_note("deploy key is red", tags=("deploy",), created_at="2026-04-07T10:00:00+00:00")
+    agent.record({"role": "user", "content": "old request", "created_at": "2026-04-07T09:59:00+00:00"})
+    agent.record({"role": "assistant", "content": "old answer", "created_at": "2026-04-07T10:00:30+00:00"})
+
+    prompt, metadata = ContextManager(agent).build("Where is the deploy key?")
+
+    assert prompt.index("You are page") < prompt.index("Memory:")
+    assert prompt.index("Memory:") < prompt.index("Relevant memory:")
+    assert prompt.index("Relevant memory:") < prompt.index("Transcript:")
+    assert prompt.index("Transcript:") < prompt.index("Current user request:")
+    assert prompt.rstrip().endswith("Current user request:\nWhere is the deploy key?")
+    assert metadata["section_order"] == [
+        "prefix",
+        "recovery_context",
+        "memory",
+        "relevant_memory",
+        "history",
+        "current_request",
+    ]
+
+
+def test_context_manager_reduces_relevant_memory_before_history_and_preserves_newer_context(tmp_path):
+    agent = build_agent(tmp_path, [])
+    agent.prefix = "PREFIX " + ("A" * 600)
+    agent.memory.render_memory_text = lambda: "MEMORY " + ("B" * 600)
+    agent.memory.append_note("keep episodic note one " + ("C" * 220), tags=("keep",), created_at="2026-04-07T10:00:00+00:00")
+    agent.memory.append_note("keep episodic note two " + ("D" * 220), tags=("keep",), created_at="2026-04-07T10:01:00+00:00")
+    agent.memory.append_note("keep episodic note three " + ("E" * 220), tags=("keep",), created_at="2026-04-07T10:02:00+00:00")
+    agent.record({"role": "user", "content": "OLD-CONTEXT " + ("D" * 260), "created_at": "2026-04-07T09:59:00+00:00"})
+    for minute in range(1, 8):
+        role = "assistant" if minute % 2 == 1 else "user"
+        content = "RECENT-CONTEXT " + ("E" * 260) if minute == 7 else f"recent-{minute} " + ("E" * 180)
+        agent.record({"role": role, "content": content, "created_at": f"2026-04-07T10:0{minute}:00+00:00"})
+
+    manager = ContextManager(
+        agent,
+        total_budget=700,
+        section_budgets={
+            "prefix": 120,
+            "memory": 120,
+            "relevant_memory": 120,
+            "history": 400,
+        },
+    )
+
+    prompt, metadata = manager.build("keep this request verbatim")
+
+    for section in ("prefix", "memory", "relevant_memory", "history"):
+        assert metadata["sections"][section]["rendered_chars"] <= metadata["sections"][section]["budget_chars"]
+
+    reduction_sections = [entry["section"] for entry in metadata["budget_reductions"]]
+    assert reduction_sections[0] == "relevant_memory"
+    assert reduction_sections
+    assert "RECENT-CONTEXT" in prompt
+    assert "OLD-CONTEXT" not in prompt
+    assert "keep this request verbatim" in prompt
+
+
+def test_context_manager_renders_top_three_episodic_notes_per_note_under_budget(tmp_path):
+    agent = build_agent(tmp_path, [])
+    agent.memory.append_note("alpha episodic note " + ("A" * 120), tags=("recall",), created_at="2026-04-07T10:00:00+00:00")
+    agent.memory.append_note("beta episodic recall note " + ("B" * 120), created_at="2026-04-07T10:01:00+00:00")
+    agent.memory.append_note("gamma episodic note " + ("C" * 120), tags=("recall",), created_at="2026-04-07T10:02:00+00:00")
+    agent.memory.append_note("older unmatched note", created_at="2026-04-07T09:59:00+00:00")
+    agent.memory.append_note("Unrelated note", created_at="2026-04-07T11:00:00+00:00")
+
+    prompt, metadata = ContextManager(
+        agent,
+        total_budget=250,
+        section_budgets={
+            "prefix": 60,
+            "memory": 60,
+            "relevant_memory": 80,
+            "history": 60,
+        },
+    ).build("recall")
+
+    assert metadata["relevant_memory"]["selected_count"] == 3
+    assert metadata["relevant_memory"]["limit"] == 3
+    assert metadata["relevant_memory"]["selected_notes"] == [
+        "gamma episodic note " + ("C" * 120),
+        "alpha episodic note " + ("A" * 120),
+        "beta episodic recall note " + ("B" * 120),
+    ]
+    assert len(metadata["relevant_memory"]["rendered_notes"]) == 3
+    assert metadata["relevant_memory"]["rendered_count"] == 3
+    assert metadata["relevant_memory"]["rendered_notes"][0].startswith("gamma episodi")
+    assert metadata["relevant_memory"]["rendered_notes"][1].startswith("alpha episodi")
+    assert metadata["relevant_memory"]["rendered_notes"][2].startswith("beta episodi")
+    relevant_section = prompt.split("Relevant memory:\n", 1)[1].split("\n\nTranscript:", 1)[0]
+    assert len([line for line in relevant_section.splitlines() if line.startswith("- ")]) == 3
+    assert "alpha episodi" in relevant_section
+    assert "beta episodic" in relevant_section
+    assert "gamma episodi" in relevant_section
+    assert "older unmatched note" not in relevant_section
+
+
+def test_context_manager_preserves_current_request_when_over_budget(tmp_path):
+    agent = build_agent(tmp_path, [])
+    agent.prefix = "PREFIX " + ("A" * 600)
+    agent.memory.render_memory_text = lambda: "MEMORY " + ("B" * 600)
+    agent.memory.retrieval_view = lambda query, limit=3: "Relevant memory:\n" + "\n".join(f"- {i} " + ("C" * 220) for i in range(5))
+    agent.history_text = lambda: "Transcript:\n" + "\n".join(f"[user] {i} " + ("D" * 220) for i in range(5))
+
+    request = "please preserve this request exactly"
+    prompt, metadata = ContextManager(
+        agent,
+        total_budget=250,
+        section_budgets={
+            "prefix": 80,
+            "memory": 80,
+            "relevant_memory": 80,
+            "history": 80,
+        },
+    ).build(request)
+
+    assert prompt.split("Current user request:\n", 1)[1] == request
+    assert metadata["current_request"]["text"] == request
+    assert metadata["current_request"]["rendered_chars"] == len(request)
+
+
+def test_context_manager_collapses_older_duplicate_reads_into_one_summary_line(tmp_path):
+    file_path = tmp_path / "sample.txt"
+    file_path.write_text("alpha\nbeta\n", encoding="utf-8")
+    agent = build_agent(tmp_path, [])
+    agent.memory.set_file_summary("sample.txt", "alpha | beta")
+    agent.memory.remember_file("sample.txt")
+
+    for created_at in ("2026-04-07T09:00:00+00:00", "2026-04-07T09:01:00+00:00"):
+        agent.record(
+            {
+                "role": "tool",
+                "name": "read_file",
+                "args": {"path": "sample.txt", "start": 1, "end": 2},
+                "content": "# sample.txt\nalpha\nbeta\n",
+                "created_at": created_at,
+            }
+        )
+
+    for minute in range(2, 8):
+        role = "user" if minute % 2 == 0 else "assistant"
+        agent.record(
+            {
+                "role": role,
+                "content": f"recent-{minute}",
+                "created_at": f"2026-04-07T09:0{minute}:00+00:00",
+            }
+        )
+
+    prompt, metadata = ContextManager(agent).build("check the file")
+    transcript = prompt.split("\n\nTranscript:\n", 1)[1].split("\n\nCurrent user request:", 1)[0]
+
+    assert transcript.count("[tool:read_file]") == 0
+    assert "sample.txt -> alpha | beta" in transcript
+    assert metadata["history"]["older_entries_count"] == 1
+    assert metadata["history"]["collapsed_duplicate_reads"] == 1
+    assert metadata["history"]["reused_file_summary_count"] == 1
+
+
+def test_context_manager_summarizes_older_tool_output_into_one_line(tmp_path):
+    agent = build_agent(tmp_path, [])
+    agent.record(
+        {
+            "role": "tool",
+            "name": "run_shell",
+            "args": {"command": "pytest -q"},
+            "content": "FAIL test_one\nFAIL test_two\nFAIL test_three\nFAIL test_four\n",
+            "created_at": "2026-04-07T09:00:00+00:00",
+        }
+    )
+
+    for minute in range(1, 7):
+        role = "user" if minute % 2 == 1 else "assistant"
+        agent.record(
+            {
+                "role": role,
+                "content": f"recent-{minute}",
+                "created_at": f"2026-04-07T09:0{minute}:00+00:00",
+            }
+        )
+
+    prompt, metadata = ContextManager(agent).build("check failures")
+    transcript = prompt.split("\n\nTranscript:\n", 1)[1].split("\n\nCurrent user request:", 1)[0]
+
+    assert 'pytest -q -> FAIL test_one | FAIL test_two | FAIL test_three' in transcript
+    assert "FAIL test_four" not in transcript
+    assert metadata["history"]["summarized_tool_count"] == 1
+    assert metadata["history"]["reused_file_summary_count"] == 0
+
+
+def test_context_manager_relevant_memory_can_mix_durable_notes(tmp_path):
+    memory_root = tmp_path / ".page" / "memory"
+    topics_dir = memory_root / "topics"
+    topics_dir.mkdir(parents=True)
+    (memory_root / "MEMORY.md").write_text(
+        "# Durable Memory Index\n\n"
+        "- [project-conventions](topics/project-conventions.md): Project Conventions\n"
+        "  - summary: Stable repository conventions.\n"
+        "  - tags: convention\n",
+        encoding="utf-8",
+    )
+    (topics_dir / "project-conventions.md").write_text(
+        "# Project Conventions\n\n"
+        "- topic: project-conventions\n"
+        "- summary: Stable repository conventions.\n"
+        "- tags: convention\n"
+        "- updated_at: 2026-04-12T08:14:49+00:00\n\n"
+        "## Notes\n"
+        "- Use constrained tools instead of guessing.\n",
+        encoding="utf-8",
+    )
+
+    agent = build_agent(tmp_path, [])
+
+    prompt, metadata = ContextManager(agent).build("What conventions should I follow?")
+    relevant_section = prompt.split("Relevant memory:\n", 1)[1].split("\n\nTranscript:", 1)[0]
+
+    assert "Use constrained tools instead of guessing." in relevant_section
+    assert any("Use constrained tools instead of guessing." in item for item in metadata["relevant_memory"]["selected_notes"])
+    assert metadata["relevant_memory"]["selected_durable_count"] == 1
+    assert metadata["relevant_memory"]["selected_sources"] == ["project-conventions"]
+    assert metadata["relevant_memory"]["selected_kinds"] == ["durable"]
+
+
+def test_context_blocks_explain_protection_and_reduction(tmp_path):
+    agent = build_agent(tmp_path, [])
+    agent.prefix = "PREFIX " + ("A" * 400)
+
+    prompt, metadata = ContextManager(
+        agent,
+        total_budget=300,
+        section_budgets={"prefix": 80, "memory": 60, "relevant_memory": 60, "history": 60},
+    ).build("keep this request")
+
+    blocks = {item["kind"]: item for item in metadata["context_blocks"]}
+    assert blocks["current_request"]["protected"] is True
+    assert blocks["current_request"]["decision"] == "keep"
+    assert blocks["prefix"]["decision"] == "summarize"
+    assert blocks["prefix"]["source_hash"].startswith("sha256:")
+    assert metadata["token_estimate_method"] == "chars_div_4"
+    assert prompt.endswith("Current user request:\nkeep this request")
+
+
+def test_protected_context_overflow_fails_explicitly(tmp_path):
+    agent = build_agent(tmp_path, [])
+
+    with pytest.raises(ProtectedContextOverflow, match="protected_context_overflow"):
+        ContextManager(agent, total_budget=50).build("X" * 100)
+
+
+def test_stale_file_summary_is_rejected_before_prompt(tmp_path):
+    file_path = tmp_path / "sample.txt"
+    file_path.write_text("alpha\n", encoding="utf-8")
+    agent = build_agent(tmp_path, [])
+    agent.memory.set_file_summary("sample.txt", "cached alpha")
+    agent.memory.remember_file("sample.txt")
+    agent.session["memory"] = agent.memory.to_dict()
+    agent.session_store.save(agent.session)
+    file_path.write_text("beta\n", encoding="utf-8")
+
+    prompt, metadata = agent._build_prompt_and_metadata("inspect sample")
+
+    assert "cached alpha" not in prompt
+    assert "sample.txt" in metadata["stale_rejected_paths"]
+    memory_block = next(item for item in metadata["context_blocks"] if item["kind"] == "memory")
+    assert "sample.txt" in memory_block["stale_rejected_paths"]
+
+
+def test_stale_read_tool_result_is_removed_from_history(tmp_path):
+    file_path = tmp_path / "state.txt"
+    file_path.write_text("alpha-state\n", encoding="utf-8")
+    agent = build_agent(
+        tmp_path,
+        [
+            '<tool>{"name":"read_file","args":{"path":"state.txt","start":1,"end":20}}</tool>',
+            "<final>alpha-state</final>",
+        ],
+    )
+    agent.ask("Read state.txt")
+    read_event = next(item for item in agent.session["history"] if item.get("name") == "read_file")
+    assert read_event["metadata"]["source_hash"]
+    file_path.write_text("beta-state\n", encoding="utf-8")
+
+    prompt, metadata = agent._build_prompt_and_metadata("What is the current state?")
+
+    assert "# state.txt\n   1: alpha-state" not in prompt
+    assert metadata["history"]["stale_tool_results_rejected"] == 1
+
+
+def test_prompt_budget_metadata_records_budget_decisions(tmp_path):
+    agent = build_agent(tmp_path, ["<final>Done.</final>"])
+    agent.memory.append_note("alpha episodic note " + ("A" * 120), tags=("recall",), created_at="2026-04-07T10:00:00+00:00")
+    agent.memory.append_note("beta episodic recall note " + ("B" * 120), created_at="2026-04-07T10:01:00+00:00")
+    agent.memory.append_note("gamma episodic note " + ("C" * 120), tags=("recall",), created_at="2026-04-07T10:02:00+00:00")
+
+    for index in range(4):
+        agent.record(
+            {
+                "role": "user" if index % 2 == 0 else "assistant",
+                "content": f"history-{index}-" + ("A" * 240),
+                "created_at": f"2026-04-07T10:0{index}:00+00:00",
+            }
+        )
+
+    agent.context_manager.total_budget = 1000
+    agent.context_manager.section_budgets = {
+        "prefix": 80,
+        "memory": 80,
+        "relevant_memory": 80,
+        "history": 80,
+    }
+
+    assert agent.ask("recall") == "Done."
+
+    trace_events = [
+        json.loads(line)
+        for line in (agent.run_store.trace_path(agent.current_task_state).read_text(encoding="utf-8").splitlines())
+    ]
+    prompt_events = [event for event in trace_events if event["event"] == "prompt_built"]
+    assert prompt_events
+    metadata = prompt_events[0]["prompt_metadata"]
+    relevant_section = agent.model_client.prompts[0].split("Relevant memory:\n", 1)[1].split("\n\nTranscript:", 1)[0]
+
+    assert metadata["relevant_memory"]["selected_count"] == 3
+    assert len(metadata["relevant_memory"]["rendered_notes"]) == 3
+    assert len([line for line in relevant_section.splitlines() if line.startswith("- ")]) == 3
+    assert "alpha episodic" in relevant_section
+    assert "beta episodic" in relevant_section
+    assert "gamma episodic" in relevant_section
+    assert metadata["current_request"]["text"] == "recall"
+    assert metadata["current_request"]["rendered_chars"] == len("recall")
+
+
+def test_prompt_metadata_refreshes_prefix_when_workspace_changes(tmp_path):
+    agent = build_agent(tmp_path, [])
+
+    first = agent.prompt_metadata("first", "")
+    second = agent.prompt_metadata("second", "")
+
+    assert first["prefix_hash"] == second["prefix_hash"]
+    assert second["prefix_changed"] is False
+    assert second["workspace_changed"] is False
+
+    (tmp_path / "README.md").write_text("demo changed\n", encoding="utf-8")
+
+    third = agent.prompt_metadata("third", "")
+
+    assert third["prefix_hash"] != second["prefix_hash"]
+    assert third["prefix_changed"] is True
+    assert third["workspace_changed"] is True
+    assert "demo changed" in agent.prefix
+
+
+def test_recent_transcript_entries_stay_richer_than_older_ones(tmp_path):
+    agent = build_agent(tmp_path, ["<final>Done.</final>"])
+    old_text = "OLD-" + ("A" * 320)
+    recent_text = "RECENT-" + ("B" * 320)
+
+    agent.record({"role": "user", "content": old_text, "created_at": "2026-04-07T09:00:00+00:00"})
+    agent.record({"role": "assistant", "content": old_text, "created_at": "2026-04-07T09:01:00+00:00"})
+    agent.record({"role": "user", "content": recent_text, "created_at": "2026-04-07T09:02:00+00:00"})
+    agent.record({"role": "assistant", "content": recent_text, "created_at": "2026-04-07T09:03:00+00:00"})
+    agent.record({"role": "user", "content": recent_text, "created_at": "2026-04-07T09:04:00+00:00"})
+    agent.record({"role": "assistant", "content": recent_text, "created_at": "2026-04-07T09:05:00+00:00"})
+    agent.record({"role": "user", "content": recent_text, "created_at": "2026-04-07T09:06:00+00:00"})
+    agent.record({"role": "assistant", "content": recent_text, "created_at": "2026-04-07T09:07:00+00:00"})
+
+    assert agent.ask("Check the transcript") == "Done."
+
+    prompt = agent.model_client.prompts[-1]
+
+    assert recent_text in prompt
+    assert old_text not in prompt
````

## `tests/unit/test_memory.py` · 新增

[查看文件](../../tests/unit/test_memory.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/unit/test_memory.py
@@ -0,0 +1,363 @@
+import json
+
+from page import FakeModelClient, Page, SessionStore, WorkspaceContext
+from page.core.context.memory import LayeredMemory
+
+
+def build_workspace(tmp_path):
+    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
+    return WorkspaceContext.build(tmp_path)
+
+
+def build_agent(tmp_path, outputs, **kwargs):
+    workspace = build_workspace(tmp_path)
+    store = SessionStore(tmp_path / ".page" / "sessions")
+    approval_policy = kwargs.pop("approval_policy", "auto")
+    return Page(
+        model_client=FakeModelClient(outputs),
+        workspace=workspace,
+        session_store=store,
+        approval_policy=approval_policy,
+        **kwargs,
+    )
+
+
+def test_working_memory_tracks_summary_and_recent_files():
+    memory = LayeredMemory()
+
+    memory.set_task_summary("Investigate flaky tests")
+    memory.remember_file("README.md")
+    memory.remember_file("src/app.py")
+    memory.remember_file("README.md")
+
+    snapshot = memory.to_dict()
+
+    assert snapshot["working"]["task_summary"] == "Investigate flaky tests"
+    assert snapshot["working"]["recent_files"] == ["src/app.py", "README.md"]
+    assert snapshot["task"] == "Investigate flaky tests"
+    assert snapshot["files"] == ["src/app.py", "README.md"]
+
+
+def test_episodic_notes_append_and_retrieve_deterministically():
+    memory = LayeredMemory()
+
+    memory.append_note("Exact tag note", tags=("recall",), created_at="2026-04-07T10:00:00+00:00")
+    memory.append_note("Keyword overlap note about memory", created_at="2026-04-07T10:01:00+00:00")
+    memory.append_note("Newest unrelated note", created_at="2026-04-07T10:02:00+00:00")
+    memory.append_note("Older unrelated note", created_at="2026-04-07T09:59:00+00:00")
+
+    snapshot = memory.to_dict()
+    assert [note["text"] for note in snapshot["episodic_notes"]] == [
+        "Exact tag note",
+        "Keyword overlap note about memory",
+        "Newest unrelated note",
+        "Older unrelated note",
+    ]
+    assert snapshot["notes"] == [
+        "Exact tag note",
+        "Keyword overlap note about memory",
+        "Newest unrelated note",
+        "Older unrelated note",
+    ]
+
+    lines = [line for line in memory.retrieval_view("recall memory", limit=4).splitlines() if line.startswith("- ")]
+    assert lines == [
+        "- Exact tag note",
+        "- Keyword overlap note about memory",
+    ]
+
+
+def test_file_summaries_use_canonical_paths_and_freshness(tmp_path):
+    file_path = tmp_path / "sample.txt"
+    file_path.write_text("alpha\n", encoding="utf-8")
+    memory = LayeredMemory(workspace_root=tmp_path)
+
+    memory.set_file_summary("./sample.txt", "sample.txt: alpha")
+    memory.remember_file("./sample.txt")
+    snapshot = memory.to_dict()["file_summaries"]["sample.txt"]
+
+    assert snapshot["summary"] == "sample.txt: alpha"
+    assert snapshot["freshness"]
+
+    assert "sample.txt: alpha" in memory.render_memory_text()
+    file_path.write_text("beta\n", encoding="utf-8")
+    assert "sample.txt: alpha" not in memory.render_memory_text()
+
+    memory.invalidate_file_summary("sample.txt")
+
+    assert "sample.txt" not in memory.to_dict()["file_summaries"]
+
+
+def test_process_notes_keep_kind_and_latest_duplicate_wins():
+    memory = LayeredMemory()
+
+    memory.append_note(
+        "Shell partial success on README.md; inspect diff before retry",
+        tags=("process", "partial_success"),
+        created_at="2026-04-07T10:00:00+00:00",
+        kind="process",
+    )
+    memory.append_note(
+        "Shell partial success on README.md; inspect diff before retry",
+        tags=("process", "partial_success"),
+        created_at="2026-04-07T10:01:00+00:00",
+        kind="process",
+    )
+
+    notes = memory.to_dict()["episodic_notes"]
+
+    assert len(notes) == 1
+    assert notes[0]["kind"] == "process"
+    assert notes[0]["created_at"] == "2026-04-07T10:01:00+00:00"
+
+
+def test_durable_memory_index_and_topic_notes_are_loaded_and_retrieved(tmp_path):
+    memory_root = tmp_path / ".page" / "memory"
+    topics_dir = memory_root / "topics"
+    topics_dir.mkdir(parents=True)
+    (memory_root / "MEMORY.md").write_text(
+        "# Durable Memory Index\n\n"
+        "- [project-conventions](topics/project-conventions.md): Project Conventions\n"
+        "  - summary: Stable repository conventions.\n"
+        "  - tags: convention\n",
+        encoding="utf-8",
+    )
+    (topics_dir / "project-conventions.md").write_text(
+        "# Project Conventions\n\n"
+        "- topic: project-conventions\n"
+        "- summary: Stable repository conventions.\n"
+        "- tags: convention\n"
+        "- updated_at: 2026-04-12T08:14:49+00:00\n\n"
+        "## Notes\n"
+        "- Use constrained tools instead of guessing.\n"
+        "- Preserve local agent state under .page/.\n",
+        encoding="utf-8",
+    )
+
+    memory = LayeredMemory(workspace_root=tmp_path)
+
+    snapshot = memory.to_dict()
+    assert snapshot["durable_topics"] == ["project-conventions"]
+
+    lines = [line for line in memory.retrieval_view("constrained tools", limit=4).splitlines() if line.startswith("- ")]
+    assert any("Use constrained tools instead of guessing." in line for line in lines)
+
+
+def test_agent_updates_task_summary_on_each_request(tmp_path):
+    agent = build_agent(
+        tmp_path,
+        [
+            "<final>First pass.</final>",
+            "<final>Second pass.</final>",
+        ],
+    )
+
+    assert agent.ask("First request") == "First pass."
+    assert agent.session["memory"]["working"]["task_summary"] == "First request"
+
+    assert agent.ask("Second request") == "Second pass."
+    assert agent.session["memory"]["working"]["task_summary"] == "Second request"
+
+
+def test_agent_only_stores_reusable_epistemic_notes(tmp_path):
+    (tmp_path / "facts.txt").write_text("deploy key is red\n", encoding="utf-8")
+    agent = build_agent(
+        tmp_path,
+        [
+            '<tool>{"name":"read_file","args":{"path":"facts.txt","start":1,"end":1}}</tool>',
+            "<final>Done.</final>",
+            "<final>It is red.</final>",
+        ],
+    )
+
+    assert agent.ask("Read the file and remember the fact") == "Done."
+    notes = agent.session["memory"]["episodic_notes"]
+    assert any("deploy key is red" in note["text"] for note in notes)
+    assert not any(note["text"] == "Done." for note in notes)
+    assert not any(note["text"] == "Done." for note in notes)
+
+    resumed = Page.from_session(
+        model_client=FakeModelClient(["<final>It is red.</final>"]),
+        workspace=agent.workspace,
+        session_store=agent.session_store,
+        session_id=agent.session["id"],
+        approval_policy="auto",
+    )
+
+    assert resumed.ask("What color is the deploy key?") == "It is red."
+    prompt = resumed.model_client.prompts[-1]
+    assert "Relevant memory" in prompt
+    assert "deploy key is red" in prompt
+
+
+def test_file_summary_cache_is_invalidated_on_out_of_band_edit_and_path_spelling(tmp_path):
+    file_path = tmp_path / "sample.txt"
+    file_path.write_text("alpha\n", encoding="utf-8")
+    agent = build_agent(tmp_path, [])
+
+    agent.memory.set_file_summary("./sample.txt", "sample.txt: alpha")
+    agent.memory.remember_file("./sample.txt")
+    assert agent.memory.to_dict()["file_summaries"]["sample.txt"]["freshness"]
+
+    assert "sample.txt: alpha" in agent.memory.render_memory_text()
+    file_path.write_text("beta\n", encoding="utf-8")
+
+    resumed = Page.from_session(
+        model_client=FakeModelClient([]),
+        workspace=agent.workspace,
+        session_store=agent.session_store,
+        session_id=agent.session["id"],
+        approval_policy="auto",
+    )
+
+    assert "sample.txt: alpha" not in resumed.memory_text()
+    resumed.memory.invalidate_file_summary("sample.txt")
+    assert "sample.txt" not in resumed.memory.to_dict()["file_summaries"]
+
+
+def test_partial_success_creates_process_note_for_exploration_history(tmp_path):
+    agent = build_agent(tmp_path, [])
+
+    agent.run_tool(
+        "run_shell",
+        {
+            "command": "printf 'changed\\n' > README.md && exit 1",
+            "timeout": 20,
+        },
+    )
+
+    process_notes = [
+        note
+        for note in agent.memory.to_dict()["episodic_notes"]
+        if note.get("kind") == "process"
+    ]
+
+    assert process_notes
+    assert process_notes[-1]["text"] == "run_shell partial_success on README.md; inspect diff before retry"
+    assert "partial_success" in process_notes[-1]["tags"]
+    assert "README.md" in process_notes[-1]["tags"]
+
+
+def test_explicit_memory_promotion_persists_durable_memory_topics(tmp_path):
+    agent = build_agent(
+        tmp_path,
+        [
+            "<final>Project convention: Use constrained tools instead of guessing.\n"
+            "Project convention: Preserve local agent state under .page/.\n"
+            "Decision: Keep durable memory topic-based and lightweight.</final>",
+        ],
+    )
+
+    answer = agent.ask(
+        "Capture the stable facts you already discovered as durable memory. "
+        "Respond with exactly the long-term facts."
+    )
+
+    assert "Project convention:" in answer
+
+    index_path = tmp_path / ".page" / "memory" / "MEMORY.md"
+    conventions_path = tmp_path / ".page" / "memory" / "topics" / "project-conventions.md"
+    decisions_path = tmp_path / ".page" / "memory" / "topics" / "key-decisions.md"
+    report = json.loads(agent.run_store.report_path(agent.current_task_state).read_text(encoding="utf-8"))
+
+    assert index_path.exists()
+    assert conventions_path.exists()
+    assert decisions_path.exists()
+    assert "project-conventions" in index_path.read_text(encoding="utf-8")
+    assert "Use constrained tools instead of guessing." in conventions_path.read_text(encoding="utf-8")
+    assert "Keep durable memory topic-based and lightweight." in decisions_path.read_text(encoding="utf-8")
+    assert report["durable_promotions"] == [
+        "project-conventions: Use constrained tools instead of guessing.",
+        "project-conventions: Preserve local agent state under .page/.",
+        "key-decisions: Keep durable memory topic-based and lightweight.",
+    ]
+
+
+def test_explicit_memory_promotion_supports_chinese_intent_and_labels(tmp_path):
+    agent = build_agent(
+        tmp_path,
+        [
+            "<final>项目约定：优先使用受约束工具，不要靠猜。\n"
+            "决策：持久记忆保持轻量、按 topic 管理。</final>",
+        ],
+    )
+
+    answer = agent.ask("请把下面这些稳定事实记住，作为长期记忆保存下来。")
+
+    assert "项目约定：" in answer
+
+    conventions_path = tmp_path / ".page" / "memory" / "topics" / "project-conventions.md"
+    decisions_path = tmp_path / ".page" / "memory" / "topics" / "key-decisions.md"
+
+    assert "优先使用受约束工具，不要靠猜。" in conventions_path.read_text(encoding="utf-8")
+    assert "持久记忆保持轻量、按 topic 管理。" in decisions_path.read_text(encoding="utf-8")
+
+
+def test_explicit_memory_promotion_rejects_secret_shaped_and_transient_lines(tmp_path):
+    agent = build_agent(
+        tmp_path,
+        [
+            "<final>Project convention: Use constrained tools instead of guessing.\n"
+            "Dependency: API key is sk-live-secret-abc.\n"
+            "Decision: Current goal is fix flaky tests.\n"
+            "Dependency: stdout: FAIL test_one FAIL test_two FAIL test_three.</final>",
+        ],
+    )
+
+    agent.ask("Capture these stable facts into durable memory.")
+
+    report = json.loads(agent.run_store.report_path(agent.current_task_state).read_text(encoding="utf-8"))
+    conventions_path = tmp_path / ".page" / "memory" / "topics" / "project-conventions.md"
+    dependency_path = tmp_path / ".page" / "memory" / "topics" / "dependency-facts.md"
+
+    assert report["durable_promotions"] == [
+        "project-conventions: Use constrained tools instead of guessing.",
+    ]
+    assert report["durable_rejections"] == [
+        "dependency-facts:secret_shaped",
+        "key-decisions:transient_task_state",
+        "dependency-facts:noisy_output",
+    ]
+    assert "Use constrained tools instead of guessing." in conventions_path.read_text(encoding="utf-8")
+    assert not dependency_path.exists()
+
+
+def test_explicit_memory_promotion_supersedes_matching_durable_fact(tmp_path):
+    agent = build_agent(
+        tmp_path,
+        [
+            "<final>Dependency: Python runtime is 3.11.</final>",
+            "<final>Dependency: Python runtime is 3.12.</final>",
+        ],
+    )
+
+    assert agent.ask("Capture this stable dependency fact into durable memory.") == "Dependency: Python runtime is 3.11."
+    assert agent.ask("Save the updated dependency fact into durable memory.") == "Dependency: Python runtime is 3.12."
+
+    dependency_path = tmp_path / ".page" / "memory" / "topics" / "dependency-facts.md"
+    report = json.loads(agent.run_store.report_path(agent.current_task_state).read_text(encoding="utf-8"))
+    text = dependency_path.read_text(encoding="utf-8")
+
+    assert "Python runtime is 3.12." in text
+    assert "Python runtime is 3.11." not in text
+    assert report["durable_superseded"] == [
+        "dependency-facts: Python runtime is 3.11. -> Python runtime is 3.12.",
+    ]
+
+
+def test_explicit_memory_promotion_dedupes_duplicate_durable_note(tmp_path):
+    agent = build_agent(
+        tmp_path,
+        [
+            "<final>Project convention: Use constrained tools instead of guessing.</final>",
+            "<final>Project convention: Use constrained tools instead of guessing.</final>",
+        ],
+    )
+
+    agent.ask("Capture the stable fact into durable memory.")
+    agent.ask("Capture the stable fact into durable memory again.")
+
+    conventions_path = tmp_path / ".page" / "memory" / "topics" / "project-conventions.md"
+    text = conventions_path.read_text(encoding="utf-8")
+
+    assert text.count("Use constrained tools instead of guessing.") == 1
````

## `tests/unit/test_prompt_prefix.py` · 新增

[查看文件](../../tests/unit/test_prompt_prefix.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/unit/test_prompt_prefix.py
@@ -0,0 +1,38 @@
+from page.core.context.prompt_prefix import build_prompt_prefix, tool_signature
+from page.core.tools.registry import build_tool_registry
+from page.core.workspace import WorkspaceContext
+
+
+class _Agent:
+    depth = 0
+    max_depth = 1
+
+    def __init__(self, root):
+        self.root = root
+
+
+def test_tool_signature_is_stable_across_registry_insertion_order(tmp_path):
+    tools = {
+        "b": {"schema": {"path": "str"}, "risky": False, "description": "B", "run": object()},
+        "a": {"schema": {"command": "str"}, "risky": True, "description": "A", "run": object()},
+    }
+    reordered = {"a": tools["a"], "b": tools["b"]}
+
+    assert tool_signature(tools) == tool_signature(reordered)
+
+
+def test_build_prompt_prefix_renders_tools_and_workspace_metadata(tmp_path):
+    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
+    workspace = WorkspaceContext.build(tmp_path)
+    tools = build_tool_registry(_Agent(tmp_path))
+
+    prefix = build_prompt_prefix(workspace=workspace, tools=tools, built_at="2026-06-02T00:00:00+08:00")
+
+    assert "You are page" in prefix.text
+    assert "Tools:" in prefix.text
+    assert "- read_file(" in prefix.text
+    assert "Workspace:" in prefix.text
+    assert prefix.hash
+    assert prefix.workspace_fingerprint == workspace.fingerprint()
+    assert prefix.tool_signature == tool_signature(tools)
+    assert prefix.built_at == "2026-06-02T00:00:00+08:00"
````

## `tests/unit/test_providers.py` · 新增

[查看文件](../../tests/unit/test_providers.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/unit/test_providers.py
@@ -0,0 +1,452 @@
+import io
+import json
+from unittest.mock import patch
+import urllib.error
+
+import pytest
+
+from page import AnthropicCompatibleModelClient, OllamaModelClient, OpenAICompatibleModelClient
+
+
+def test_ollama_client_posts_expected_payload():
+    captured = {}
+
+    class FakeResponse:
+        def __enter__(self):
+            return self
+
+        def __exit__(self, exc_type, exc, tb):
+            return False
+
+        def read(self):
+            return json.dumps({"response": "<final>ok</final>"}).encode("utf-8")
+
+    def fake_urlopen(request, timeout):
+        captured["url"] = request.full_url
+        captured["timeout"] = timeout
+        captured["body"] = json.loads(request.data.decode("utf-8"))
+        return FakeResponse()
+
+    client = OllamaModelClient(
+        model="qwen3.5:4b",
+        host="http://127.0.0.1:11434",
+        temperature=0.2,
+        top_p=0.9,
+        timeout=30,
+    )
+
+    with patch("urllib.request.urlopen", fake_urlopen):
+        result = client.complete("hello", 42)
+
+    assert result == "<final>ok</final>"
+    assert captured["url"] == "http://127.0.0.1:11434/api/generate"
+    assert captured["timeout"] == 30
+    assert captured["body"]["model"] == "qwen3.5:4b"
+    assert captured["body"]["prompt"] == "hello"
+    assert captured["body"]["stream"] is False
+
+
+def test_openai_compatible_client_posts_expected_responses_payload():
+    captured = {}
+
+    class FakeResponse:
+        headers = {"Content-Type": "application/json"}
+
+        def __enter__(self):
+            return self
+
+        def __exit__(self, exc_type, exc, tb):
+            return False
+
+        def read(self):
+            return json.dumps({"output_text": "<final>ok</final>"}).encode("utf-8")
+
+    def fake_urlopen(request, timeout):
+        captured["url"] = request.full_url
+        captured["timeout"] = timeout
+        captured["headers"] = dict(request.headers)
+        captured["body"] = json.loads(request.data.decode("utf-8"))
+        return FakeResponse()
+
+    client = OpenAICompatibleModelClient(
+        model="right.codes/codex-mini",
+        base_url="https://right.codes/v1",
+        api_key="sk-test",
+        temperature=0.2,
+        timeout=30,
+    )
+
+    with patch("urllib.request.urlopen", fake_urlopen):
+        result = client.complete("hello", 42)
+
+    assert result == "<final>ok</final>"
+    assert captured["url"] == "https://right.codes/v1/responses"
+    assert captured["timeout"] == 30
+    assert captured["headers"]["Authorization"] == "Bearer sk-test"
+    assert captured["headers"]["Content-type"] == "application/json"
+    assert captured["headers"]["Accept"] == "application/json"
+    assert captured["headers"]["User-agent"] == "page/0.1"
+    assert captured["body"] == {
+        "model": "right.codes/codex-mini",
+        "input": [
+            {
+                "role": "user",
+                "content": [
+                    {
+                        "type": "input_text",
+                        "text": "hello",
+                    }
+                ],
+            }
+        ],
+        "max_output_tokens": 42,
+        "stream": False,
+        "temperature": 0.2,
+    }
+
+
+def test_openai_compatible_client_sends_prompt_cache_fields_and_records_usage():
+    captured = {}
+
+    class FakeResponse:
+        headers = {"Content-Type": "application/json"}
+
+        def __enter__(self):
+            return self
+
+        def __exit__(self, exc_type, exc, tb):
+            return False
+
+        def read(self):
+            return json.dumps(
+                {
+                    "output_text": "<final>ok</final>",
+                    "usage": {
+                        "input_tokens": 2048,
+                        "input_tokens_details": {"cached_tokens": 1536},
+                        "output_tokens": 32,
+                        "total_tokens": 2080,
+                    },
+                }
+            ).encode("utf-8")
+
+    def fake_urlopen(request, timeout):
+        captured["url"] = request.full_url
+        captured["timeout"] = timeout
+        captured["headers"] = dict(request.headers)
+        captured["body"] = json.loads(request.data.decode("utf-8"))
+        return FakeResponse()
+
+    client = OpenAICompatibleModelClient(
+        model="right.codes/codex-mini",
+        base_url="https://right.codes/v1",
+        api_key="sk-test",
+        temperature=0.2,
+        timeout=30,
+    )
+
+    with patch("urllib.request.urlopen", fake_urlopen):
+        result = client.complete(
+            "hello",
+            42,
+            prompt_cache_key="prefix-hash-123",
+            prompt_cache_retention="in_memory",
+        )
+
+    assert result == "<final>ok</final>"
+    assert captured["body"]["prompt_cache_key"] == "prefix-hash-123"
+    assert captured["body"]["prompt_cache_retention"] == "in_memory"
+    assert client.last_completion_metadata["prompt_cache_supported"] is True
+    assert client.last_completion_metadata["cached_tokens"] == 1536
+    assert client.last_completion_metadata["cache_hit"] is True
+    assert client.last_completion_metadata["input_tokens"] == 2048
+
+
+def test_openai_compatible_client_extracts_text_from_event_stream():
+    class FakeResponse:
+        headers = {"Content-Type": "text/event-stream"}
+
+        def __enter__(self):
+            return self
+
+        def __exit__(self, exc_type, exc, tb):
+            return False
+
+        def read(self):
+            return (
+                'data: {"type":"response.created","response":{"id":"resp_1","output":[]}}\n'
+                'data: {"type":"response.completed","response":{"output":[{"content":[{"text":"<final>stream ok</final>"}]}]}}\n'
+                "data: [DONE]\n"
+            ).encode("utf-8")
+
+    client = OpenAICompatibleModelClient(
+        model="right.codes/codex-mini",
+        base_url="https://right.codes/v1",
+        api_key="sk-test",
+        temperature=0.2,
+        timeout=30,
+    )
+
+    with patch("urllib.request.urlopen", return_value=FakeResponse()):
+        result = client.complete("hello", 42)
+
+    assert result == "<final>stream ok</final>"
+
+
+def test_openai_compatible_client_extracts_text_from_event_stream_deltas():
+    class FakeResponse:
+        headers = {"Content-Type": "text/event-stream"}
+
+        def __enter__(self):
+            return self
+
+        def __exit__(self, exc_type, exc, tb):
+            return False
+
+        def read(self):
+            return (
+                'event: response.output_text.delta\n'
+                'data: {"type":"response.output_text.delta","delta":"<final>"}\n'
+                'event: response.output_text.delta\n'
+                'data: {"type":"response.output_text.delta","delta":"OK"}\n'
+                'event: response.output_text.done\n'
+                'data: {"type":"response.output_text.done","text":"<final>OK</final>"}\n'
+                "data: [DONE]\n"
+            ).encode("utf-8")
+
+    client = OpenAICompatibleModelClient(
+        model="right.codes/codex-mini",
+        base_url="https://right.codes/v1",
+        api_key="sk-test",
+        temperature=0.2,
+        timeout=30,
+    )
+
+    with patch("urllib.request.urlopen", return_value=FakeResponse()):
+        result = client.complete("hello", 42)
+
+    assert result == "<final>OK</final>"
+
+
+def test_anthropic_compatible_client_posts_expected_messages_payload():
+    captured = {}
+
+    class FakeResponse:
+        headers = {"Content-Type": "application/json"}
+
+        def __enter__(self):
+            return self
+
+        def __exit__(self, exc_type, exc, tb):
+            return False
+
+        def read(self):
+            return json.dumps(
+                {
+                    "content": [
+                        {
+                            "type": "text",
+                            "text": "<final>ok</final>",
+                        }
+                    ]
+                }
+            ).encode("utf-8")
+
+    def fake_urlopen(request, timeout):
+        captured["url"] = request.full_url
+        captured["timeout"] = timeout
+        captured["headers"] = dict(request.headers)
+        captured["body"] = json.loads(request.data.decode("utf-8"))
+        return FakeResponse()
+
+    client = AnthropicCompatibleModelClient(
+        model="claude-sonnet-4-5-20250929",
+        base_url="https://www.right.codes/claude-aws/v1",
+        api_key="sk-test",
+        temperature=0.2,
+        timeout=30,
+    )
+
+    with patch("urllib.request.urlopen", fake_urlopen):
+        result = client.complete("hello", 42)
+
+    assert result == "<final>ok</final>"
+    assert captured["url"] == "https://www.right.codes/claude-aws/v1/messages"
+    assert captured["timeout"] == 30
+    assert captured["headers"]["X-api-key"] == "sk-test"
+    assert captured["headers"]["Anthropic-version"] == "2023-06-01"
+    assert captured["headers"]["Content-type"] == "application/json"
+    assert captured["body"] == {
+        "model": "claude-sonnet-4-5-20250929",
+        "messages": [
+            {
+                "role": "user",
+                "content": [
+                    {
+                        "type": "text",
+                        "text": "hello",
+                    }
+                ],
+            }
+        ],
+        "max_tokens": 42,
+        "stream": False,
+        "temperature": 0.2,
+    }
+
+
+def test_anthropic_compatible_client_extracts_first_text_block():
+    class FakeResponse:
+        headers = {"Content-Type": "application/json"}
+
+        def __enter__(self):
+            return self
+
+        def __exit__(self, exc_type, exc, tb):
+            return False
+
+        def read(self):
+            return json.dumps(
+                {
+                    "content": [
+                        {"type": "thinking", "thinking": "hidden"},
+                        {"type": "text", "text": "<final>ok</final>"},
+                    ]
+                }
+            ).encode("utf-8")
+
+    client = AnthropicCompatibleModelClient(
+        model="claude-sonnet-4-5-20250929",
+        base_url="https://www.right.codes/claude-aws/v1",
+        api_key="sk-test",
+        temperature=0.2,
+        timeout=30,
+    )
+
+    with patch("urllib.request.urlopen", return_value=FakeResponse()):
+        result = client.complete("hello", 42)
+
+    assert result == "<final>ok</final>"
+
+
+@pytest.fixture(params=("ollama", "openai", "anthropic"))
+def http_trace_client(request):
+    base_url = "https://trace-user:trace-password@example.test"
+    if request.param == "ollama":
+        return OllamaModelClient("test-model", base_url, 0.0, 1.0, 30)
+    client_class = OpenAICompatibleModelClient if request.param == "openai" else AnthropicCompatibleModelClient
+    return client_class("test-model", base_url, "trace-api-key", 0.0, 30)
+
+
+class _TraceResponse(io.BytesIO):
+    status = 200
+    headers = {"Content-Type": "application/json"}
+
+    def __init__(self, body):
+        super().__init__(body.encode("utf-8"))
+        self.read_count = 0
+
+    def read(self):
+        self.read_count += 1
+        return super().read()
+
+
+def test_http_trace_records_actual_body_once_without_credentials(http_trace_client):
+    body = json.dumps(
+        {
+            "response": "<final>中文</final>",
+            "output_text": "<final>中文</final>",
+            "content": [{"type": "text", "text": "<final>中文</final>"}],
+        },
+        ensure_ascii=False,
+    )
+    response = _TraceResponse(body)
+    events = []
+    with patch("urllib.request.urlopen", return_value=response) as urlopen:
+        result = http_trace_client.complete("hello", 42, trace_callback=lambda name, data: events.append((name, data)))
+
+    assert http_trace_client.supports_http_trace is True
+    assert result == "<final>中文</final>"
+    assert response.read_count == 1
+    assert [name for name, _ in events] == ["model_http_request", "model_http_response"]
+    request_event, response_event = [data for _, data in events]
+    actual_request = urlopen.call_args.args[0]
+    assert request_event["body"] == json.loads(actual_request.data)
+    assert response_event["body"] == body
+    assert response_event["status"] == 200
+    assert all(data["attempt"] == 1 for _, data in events)
+    assert all(data["url"].startswith("https://example.test/") for _, data in events)
+    # 日志只采集正文和去掉 userinfo 的 URL，不采集认证头。
+    serialized = json.dumps(events)
+    assert "trace-user" not in serialized
+    assert "trace-password" not in serialized
+    assert "trace-api-key" not in serialized
+    assert "headers" not in serialized
+
+
+def test_http_trace_records_http_error_body_before_raising(http_trace_client):
+    body = '{"error": "rate limited"}'
+    response = _TraceResponse(body)
+    error = urllib.error.HTTPError("https://example.test", 429, "Too Many Requests", {}, response)
+    events = []
+    with patch("urllib.request.urlopen", side_effect=error):
+        with pytest.raises(RuntimeError, match="HTTP 429"):
+            http_trace_client.complete("hello", 42, trace_callback=lambda name, data: events.append((name, data)))
+
+    assert response.read_count == 1
+    assert [name for name, _ in events] == ["model_http_request", "model_http_response"]
+    assert events[1][1]["status"] == 429
+    assert events[1][1]["body"] == body
+
+
+def test_http_trace_records_each_connection_attempt_without_changing_retries(http_trace_client):
+    events = []
+    attempts = 1 if isinstance(http_trace_client, OllamaModelClient) else 3
+    with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("offline")) as urlopen:
+        with patch("page.core.providers.clients.time.sleep"):
+            with pytest.raises(RuntimeError, match="Could not reach"):
+                http_trace_client.complete("hello", 42, trace_callback=lambda name, data: events.append((name, data)))
+
+    assert urlopen.call_count == attempts
+    assert [name for name, _ in events] == ["model_http_request", "model_http_error"] * attempts
+    assert [data["attempt"] for name, data in events if name == "model_http_request"] == list(range(1, attempts + 1))
+    assert all(data["error"] == "<urlopen error offline>" for name, data in events if name == "model_http_error")
+
+
+def test_http_trace_preserves_timeout_exception_without_extra_retries(http_trace_client):
+    events = []
+    with patch("urllib.request.urlopen", side_effect=TimeoutError("timed out")) as urlopen:
+        with pytest.raises(TimeoutError, match="timed out"):
+            http_trace_client.complete("hello", 42, trace_callback=lambda name, data: events.append((name, data)))
+
+    assert urlopen.call_count == 1
+    assert [name for name, _ in events] == ["model_http_request", "model_http_error"]
+
+
+def test_openai_http_trace_keeps_raw_sse_body():
+    body = 'data: {"type":"response.output_text.done","text":"<final>ok</final>"}\n\ndata: [DONE]\n'
+    response = _TraceResponse(body)
+    response.headers = {"Content-Type": "text/event-stream"}
+    client = OpenAICompatibleModelClient("test-model", "https://example.test", "test-key", 0.0, 30)
+    events = []
+    with patch("urllib.request.urlopen", return_value=response):
+        result = client.complete("hello", 42, trace_callback=lambda name, data: events.append((name, data)))
+
+    assert result == "<final>ok</final>"
+    assert response.read_count == 1
+    assert events[1][1]["body"] == body
+
+
+def test_anthropic_http_trace_includes_retried_response_without_final_text():
+    empty_response = _TraceResponse('{"content": [{"type": "thinking", "thinking": "wait"}]}')
+    final_response = _TraceResponse('{"content": [{"type": "text", "text": "<final>ok</final>"}]}')
+    client = AnthropicCompatibleModelClient("test-model", "https://example.test", "test-key", 0.0, 30)
+    events = []
+    with patch("urllib.request.urlopen", side_effect=[empty_response, final_response]):
+        with patch("page.core.providers.clients.time.sleep"):
+            result = client.complete("hello", 42, trace_callback=lambda name, data: events.append((name, data)))
+
+    assert result == "<final>ok</final>"
+    assert [name for name, _ in events] == ["model_http_request", "model_http_response"] * 2
+    assert [data["attempt"] for _, data in events] == [1, 1, 2, 2]
+    assert empty_response.read_count == final_response.read_count == 1
````

## `tests/unit/test_security.py` · 新增

[查看文件](../../tests/unit/test_security.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/unit/test_security.py
@@ -0,0 +1,57 @@
+import os
+
+from page.core.tools.security import (
+    REDACTED_VALUE,
+    detected_secret_env_items,
+    looks_sensitive_env_name,
+    redact_artifact,
+    shell_env,
+)
+
+
+def test_sensitive_env_name_detection_matches_runtime_policy():
+    assert looks_sensitive_env_name("OPENAI_API_KEY")
+    assert looks_sensitive_env_name("SERVICE_TOKEN")
+    assert looks_sensitive_env_name("PASSWORD")
+    assert not looks_sensitive_env_name("PATH")
+
+
+def test_detected_secret_env_items_include_configured_and_sensitive_names():
+    env = {
+        "PATH": "/bin",
+        "CUSTOM_SECRET_NAME": "custom-value",
+        "OPENAI_API_KEY": "api-value",
+    }
+
+    items = detected_secret_env_items(env=env, secret_env_names={"CUSTOM_SECRET_NAME"})
+
+    assert items == [("CUSTOM_SECRET_NAME", "custom-value"), ("OPENAI_API_KEY", "api-value")]
+
+
+def test_redact_artifact_recurses_through_values_and_secret_keys():
+    artifact = {
+        "OPENAI_API_KEY": "api-value",
+        "payload": ["api-value", {"nested": "custom-value"}],
+    }
+
+    redacted = redact_artifact(
+        artifact,
+        env={"OPENAI_API_KEY": "api-value", "CUSTOM_SECRET_NAME": "custom-value"},
+        secret_env_names={"CUSTOM_SECRET_NAME"},
+    )
+
+    assert redacted["OPENAI_API_KEY"] == REDACTED_VALUE
+    assert redacted["payload"] == [REDACTED_VALUE, {"nested": REDACTED_VALUE}]
+
+
+def test_shell_env_uses_allowlist_and_sets_pwd_with_path_fallback(tmp_path):
+    env = {"PATH": "/usr/bin", "HOME": "/home/user", "SECRET": "nope"}
+
+    filtered = shell_env(env=env, allowlist=("HOME",), root=tmp_path)
+
+    assert filtered["HOME"] == "/home/user"
+    assert filtered["PWD"] == str(tmp_path)
+    assert filtered["PATH"] == "/usr/bin"
+    assert "SECRET" not in filtered
+    if os.name == "nt":
+        assert filtered["ComSpec"].lower().endswith("cmd.exe")
````

## `tests/unit/test_session_store.py` · 新增

[查看文件](../../tests/unit/test_session_store.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/unit/test_session_store.py
@@ -0,0 +1,23 @@
+import json
+
+from page.core.durability.session_store import SessionStore
+
+
+def test_session_store_saves_loads_and_finds_latest_session(tmp_path):
+    store = SessionStore(tmp_path / ".page" / "sessions")
+    first = {"id": "session_001", "history": [{"role": "user", "content": "first"}]}
+    second = {"id": "session_002", "history": [{"role": "user", "content": "second"}]}
+
+    first_path = store.save(first)
+    second_path = store.save(second)
+
+    assert first_path == store.path("session_001")
+    assert json.loads(first_path.read_text(encoding="utf-8"))["id"] == "session_001"
+    assert store.load("session_002") == second
+    assert store.latest() == second_path.stem
+
+
+def test_session_store_latest_is_none_when_empty(tmp_path):
+    store = SessionStore(tmp_path / ".page" / "sessions")
+
+    assert store.latest() is None
````

## `tests/unit/test_task_state.py` · 新增

[查看文件](../../tests/unit/test_task_state.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/unit/test_task_state.py
@@ -0,0 +1,75 @@
+from page.core.task_state import (
+    STOP_REASON_FINAL_ANSWER_RETURNED,
+    STOP_REASON_RETRY_LIMIT_REACHED,
+    STOP_REASON_STEP_LIMIT_REACHED,
+    TaskState,
+)
+
+
+def test_task_state_starts_running_with_empty_progress():
+    state = TaskState.create(run_id="run_001", task_id="task_001", user_request="Inspect the repo.")
+
+    assert state.task_id == "task_001"
+    assert state.run_id == "run_001"
+    assert state.user_request == "Inspect the repo."
+    assert state.status == "running"
+    assert state.tool_steps == 0
+    assert state.attempts == 0
+    assert state.last_tool == ""
+    assert state.stop_reason == ""
+    assert state.final_answer == ""
+
+
+def test_task_state_records_success_and_final_answer():
+    state = TaskState.create(run_id="run_002", task_id="task_002", user_request="Fix the bug.")
+    state.record_attempt()
+    state.record_tool("read_file")
+    state.finish_success("Done.")
+
+    assert state.attempts == 1
+    assert state.tool_steps == 1
+    assert state.last_tool == "read_file"
+    assert state.status == "completed"
+    assert state.stop_reason == STOP_REASON_FINAL_ANSWER_RETURNED
+    assert state.final_answer == "Done."
+
+
+def test_task_state_records_step_limit_stop_reason():
+    state = TaskState.create(run_id="run_003", task_id="task_003", user_request="Try again.")
+
+    state.stop_step_limit()
+
+    assert state.status == "stopped"
+    assert state.stop_reason == STOP_REASON_STEP_LIMIT_REACHED
+
+
+def test_task_state_records_retry_limit_stop_reason():
+    state = TaskState.create(run_id="run_004", task_id="task_004", user_request="Try again.")
+
+    state.stop_retry_limit()
+
+    assert state.status == "stopped"
+    assert state.stop_reason == STOP_REASON_RETRY_LIMIT_REACHED
+
+
+def test_task_state_snapshot_keeps_final_answer():
+    state = TaskState.create(run_id="run_005", task_id="task_005", user_request="Return the answer.")
+    state.finish_success("Final answer.")
+
+    snapshot = state.to_dict()
+
+    assert snapshot["final_answer"] == "Final answer."
+    assert snapshot["stop_reason"] == STOP_REASON_FINAL_ANSWER_RETURNED
+
+
+def test_task_state_snapshot_keeps_checkpoint_reference_without_body():
+    state = TaskState.create(run_id="run_006", task_id="task_006", user_request="Resume the task.")
+    state.checkpoint_id = "ckpt_001"
+    state.resume_status = "full-valid"
+
+    snapshot = state.to_dict()
+
+    assert snapshot["checkpoint_id"] == "ckpt_001"
+    assert snapshot["resume_status"] == "full-valid"
+    assert "current_goal" not in snapshot
+    assert "next_step" not in snapshot
````

## `tests/unit/test_tools.py` · 新增

[查看文件](../../tests/unit/test_tools.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/unit/test_tools.py
@@ -0,0 +1,104 @@
+from pathlib import Path
+
+from page import FakeModelClient, Page, SessionStore, WorkspaceContext
+from page.core.tools.registry import build_tool_registry, tool_delegate, tool_read_file
+from page.core.tools.tool_context import ToolContext
+
+
+def build_workspace(tmp_path):
+    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
+    return WorkspaceContext.build(tmp_path)
+
+
+def build_agent(tmp_path, outputs, **kwargs):
+    workspace = build_workspace(tmp_path)
+    store = SessionStore(tmp_path / ".page" / "sessions")
+    approval_policy = kwargs.pop("approval_policy", "auto")
+    return Page(
+        model_client=FakeModelClient(outputs),
+        workspace=workspace,
+        session_store=store,
+        approval_policy=approval_policy,
+        **kwargs,
+    )
+
+
+def test_tool_context_supports_file_tools_without_full_pico(tmp_path):
+    (tmp_path / "sample.txt").write_text("alpha\n", encoding="utf-8")
+    context = ToolContext(
+        root=tmp_path,
+        path_resolver=lambda raw_path: (tmp_path / raw_path).resolve(),
+        shell_env_provider=lambda: {"PWD": str(tmp_path)},
+        depth=0,
+        max_depth=1,
+        spawn_delegate=lambda args: "unused",
+    )
+
+    result = tool_read_file(context, {"path": "sample.txt", "start": 1, "end": 1})
+
+    assert "# sample.txt" in result
+    assert "alpha" in result
+
+
+def test_delegate_uses_context_spawn_without_runtime_import(tmp_path):
+    calls = []
+    context = ToolContext(
+        root=tmp_path,
+        path_resolver=lambda raw_path: Path(tmp_path / raw_path),
+        shell_env_provider=lambda: {"PWD": str(tmp_path)},
+        depth=0,
+        max_depth=1,
+        spawn_delegate=lambda args: calls.append(args) or "delegate_result:\nDone",
+    )
+
+    result = tool_delegate(context, {"task": "inspect README.md", "max_steps": 2})
+
+    assert result == "delegate_result:\nDone"
+    assert calls == [{"task": "inspect README.md", "max_steps": 2}]
+
+
+def test_build_tool_registry_binds_runners_to_tool_context(tmp_path):
+    context = ToolContext(
+        root=tmp_path,
+        path_resolver=lambda raw_path: Path(tmp_path / raw_path),
+        shell_env_provider=lambda: {"PWD": str(tmp_path)},
+        depth=1,
+        max_depth=1,
+        spawn_delegate=lambda args: "unused",
+    )
+
+    tools = build_tool_registry(context)
+
+    assert "read_file" in tools
+    assert "delegate" not in tools
+
+
+def test_patch_file_replaces_exact_match(tmp_path):
+    file_path = tmp_path / "sample.txt"
+    file_path.write_text("hello world\n", encoding="utf-8")
+    agent = build_agent(tmp_path, [])
+
+    result = agent.run_tool(
+        "patch_file",
+        {
+            "path": "sample.txt",
+            "old_text": "world",
+            "new_text": "agent",
+        },
+    )
+
+    assert result == "patched sample.txt"
+    assert file_path.read_text(encoding="utf-8") == "hello agent\n"
+
+
+def test_list_files_hides_internal_agent_state(tmp_path):
+    agent = build_agent(tmp_path, [])
+    (tmp_path / ".page").mkdir(exist_ok=True)
+    (tmp_path / ".git").mkdir(exist_ok=True)
+    (tmp_path / "hello.txt").write_text("hi\n", encoding="utf-8")
+
+    result = agent.run_tool("list_files", {})
+
+    assert ".page" not in result
+    assert ".git" not in result
+    assert "[F] hello.txt" in result
````

## `tests/unit/test_watch_trace.py` · 新增

[查看文件](../../tests/unit/test_watch_trace.py)

测试归位及相应的兼容合同调整。

````diff
--- /dev/null
+++ b/tests/unit/test_watch_trace.py
@@ -0,0 +1,164 @@
+import json
+
+from scripts.watch_trace import format_event, read_events
+
+
+def test_format_event_shows_decoded_chinese_tool_result():
+    # trace 文件使用 Unicode 转义，查看器应显示解码后的工具结果。
+    event = json.loads(
+        r'{"event":"tool_executed","name":"read_file","result":"\u8bfb\u53d6\u6210\u529f"}'
+    )
+
+    output = format_event(event, detail=True)
+
+    assert "read_file" in output
+    assert "读取成功" in output
+    assert r"\u8bfb" not in output
+
+
+def test_read_events_waits_for_complete_line_without_repeating_output(tmp_path, capsys):
+    trace_path = tmp_path / "trace.jsonl"
+    first_line = (
+        json.dumps({"event": "tool_executed", "name": "read_file", "result": "中文结果"}) + "\n"
+    ).encode("utf-8")
+    final_line = (
+        json.dumps(
+            {"event": "run_finished", "status": "completed", "final_answer": "完成"},
+            ensure_ascii=False,
+        )
+        + "\n"
+    ).encode("utf-8")
+    # 写入中的最后一行必须留到补齐换行符后再消费。
+    trace_path.write_bytes(first_line + final_line[:-1])
+
+    offset, finished = read_events(trace_path, 0, detail=True)
+
+    assert offset == len(first_line)
+    assert finished is False
+    output = capsys.readouterr().out
+    assert output.count("中文结果") == 1
+    assert "run_finished" not in output
+    assert r"\u4e2d" not in output
+
+    assert read_events(trace_path, offset, detail=True) == (offset, False)
+    assert capsys.readouterr().out == ""
+
+    with trace_path.open("ab") as handle:
+        handle.write(b"\n")
+
+    offset, finished = read_events(trace_path, offset, detail=True)
+
+    assert offset == trace_path.stat().st_size
+    assert finished is True
+    output = capsys.readouterr().out
+    assert "run_finished" in output
+    assert "完成" in output
+    assert "中文结果" not in output
+
+    next_offset, _ = read_events(trace_path, offset, detail=True)
+    assert next_offset == offset
+    assert capsys.readouterr().out == ""
+
+
+def test_verbose_events_show_full_multiline_request_prompt_and_adapter_text():
+    full_text = "第一行\n" + "完整内容" * 1500 + "\n最后一行"
+    request = format_event({
+        "event": "run_started", "full_request": True, "user_request": full_text,
+    })
+    prompt = format_event({
+        "event": "prompt_rendered", "attempts": 2, "tool_protocol": "text",
+        "section_order": ["prefix", "current_request"],
+        "sections": {
+            "prefix": {"raw_chars": 100, "rendered_chars": 90},
+            "current_request": {"raw_chars": len(full_text), "rendered_chars": len(full_text)},
+        },
+        "prompt": full_text,
+    })
+    extracted = format_event({"event": "model_extracted", "format": "text", "text": full_text})
+
+    # 默认模式必须保留详细采集的全部文本，而不只打印预览或压平换行。
+    for output in (request, prompt, extracted):
+        assert "第一行\n" in output
+        assert "完整内容" * 1500 in output
+        assert "\n    最后一行" in output
+    assert "[prefix]：100 → 90" in prompt
+    assert "[current_request]" in prompt
+    assert "【适配器返回】" in extracted
+
+
+def test_verbose_http_events_show_complete_body_and_preserve_sse_lines():
+    long_value = "中文请求" * 500
+    request = format_event({
+        "event": "model_http_request", "attempt": 1,
+        "url": "https://example.test/v1/messages",
+        "body": {"model": "example-model", "messages": [{"content": long_value}]},
+    })
+    response_body = 'event: content_block_delta\ndata: {"text":"你好"}\n\ndata: [DONE]\n'
+    response = format_event({
+        "event": "model_http_response", "attempt": 1, "status": 200,
+        "url": "https://example.test/v1/messages", "body": response_body,
+    })
+    decoded_json = format_event({
+        "event": "model_http_response", "status": 200,
+        "body": json.dumps({"text": "你好"}),
+    })
+    error = format_event({
+        "event": "model_http_error", "attempt": 2,
+        "url": "https://example.test/v1/messages", "error": "连接中断\n请稍后重试",
+    })
+
+    assert long_value in request
+    assert "messages" in request
+    assert r"\u4e2d" not in request
+    assert "HTTP 200" in response
+    assert 'event: content_block_delta\n    data: {"text":"你好"}' in response
+    assert "data: [DONE]" in response
+    assert '"text": "你好"' in decoded_json
+    assert "连接中断\n    请稍后重试" in error
+
+
+def test_verbose_model_decision_is_distinct_from_extraction_even_for_empty_payload():
+    tool = {"name": "read_file", "args": {"path": "中文目录/文件.py", "start": 1, "end": 3}}
+    extracted = format_event({"event": "model_extracted", "format": "native", "text": "", "tool_calls": [tool]})
+    decision = format_event({"event": "model_parsed", "kind": "tool", "tool_name": "read_file", "payload": tool})
+
+    assert "【适配器返回】" in extracted
+    assert "原生工具调用" in extracted
+    assert "中文目录/文件.py" in extracted
+    assert "【操作判定】" in decision
+    assert "中文目录/文件.py" in decision
+    assert "【操作判定】" in format_event({"event": "model_parsed", "kind": "retry", "payload": ""})
+    assert "【模型响应】" in format_event({"event": "model_parsed", "kind": "final"})
+
+
+def test_verbose_tool_events_show_approval_before_execution_and_full_return():
+    requested = format_event({
+        "event": "tool_requested", "name": "run_shell", "args": {"command": "python -m pytest"}, "call_id": "call-1",
+    })
+    approval = format_event({
+        "event": "tool_stage", "name": "run_shell", "stage": "approval_requested", "approval": "ask",
+    })
+    executing = format_event({"event": "tool_stage", "name": "run_shell", "stage": "executing"})
+    result = "第一行\n" + "工具输出" * 300 + "\n完成"
+    returned = format_event({"event": "tool_executed", "name": "run_shell", "tool_status": "ok", "verbose": True, "result": result})
+
+    assert "进入工具执行器" in requested
+    assert "python -m pytest" in requested
+    assert "调用 call-1" in requested
+    assert "等待人工审批" in approval
+    assert "开始执行" in executing
+    assert "工具返回内容" in returned
+    assert "工具输出" * 300 in returned
+    assert "│ 完成" in returned
+    assert "结果预览" not in returned
+
+
+def test_detail_mode_keeps_full_event_fields_for_verbose_events():
+    event = {"event": "model_extracted", "format": "text", "text": "第一行\n第二行", "tool_calls": []}
+
+    output = format_event(event, detail=True)
+
+    assert '"event": "model_extracted"' in output
+    assert '"tool_calls": []' in output
+    assert "第一行" in output
+    assert r"\u7b2c" not in output
````

## `uv.lock` · 新增

[查看文件](../../uv.lock)

更新环境、入口说明或阶段验收记录。

````diff
--- /dev/null
+++ b/uv.lock
@@ -0,0 +1,203 @@
+version = 1
+revision = 3
+requires-python = ">=3.10"
+
+[[package]]
+name = "colorama"
+version = "0.4.6"
+source = { registry = "https://pypi.org/simple" }
+sdist = { url = "https://files.pythonhosted.org/packages/d8/53/6f443c9a4a8358a93a6792e2acffb9d9d5cb0a5cfd8802644b7b1c9a02e4/colorama-0.4.6.tar.gz", hash = "sha256:08695f5cb7ed6e0531a20572697297273c47b8cae5a63ffc6d6ed5c201be6e44", size = 27697, upload-time = "2022-10-25T02:36:22.414Z" }
+wheels = [
+    { url = "https://files.pythonhosted.org/packages/d1/d6/3965ed04c63042e047cb6a3e6ed1a63a35087b6a609aa3a15ed8ac56c221/colorama-0.4.6-py2.py3-none-any.whl", hash = "sha256:4f1d9991f5acc0ca119f9d443620b77f9d6b33703e51011c16baf57afb285fc6", size = 25335, upload-time = "2022-10-25T02:36:20.889Z" },
+]
+
+[[package]]
+name = "exceptiongroup"
+version = "1.3.2"
+source = { registry = "https://pypi.org/simple" }
+dependencies = [
+    { name = "typing-extensions", marker = "python_full_version < '3.13'" },
+]
+sdist = { url = "https://files.pythonhosted.org/packages/85/ac/f882fe3234606340c8729372da0fb98c634b97a560c9d375d9afea21496b/exceptiongroup-1.3.2.tar.gz", hash = "sha256:ca82e69f0cb535fbde934885744b67669a3efddd50fe7bc00d3398839fcaddec", size = 34687, upload-time = "2026-11-19T22:10:16.815Z" }
+wheels = [
+    { url = "https://files.pythonhosted.org/packages/a0/7d/0fb19ccdf794c448141461180d5992c50402f69f8515a801bfac7ad65f45/exceptiongroup-1.3.2-py3-none-any.whl", hash = "sha256:41c6a70dfec22050d3d8b43386b059a4dc0bca3f3d40a40971cb206fff1785af", size = 16854, upload-time = "2026-11-19T22:10:15.746Z" },
+]
+
+[[package]]
+name = "iniconfig"
+version = "2.3.1"
+source = { registry = "https://pypi.org/simple" }
+sdist = { url = "https://files.pythonhosted.org/packages/01/e1/2069291243c926a2ff1cd706c7f3eeb9b62144bf60f77c9fb9ff2fb26bd3/iniconfig-2.3.1.tar.gz", hash = "sha256:67f4b9c50da0dedf52af349e7749a80a9057a5031199791b906c3bb3ae878960", size = 21209, upload-time = "2026-10-06T22:48:38.076Z" }
+wheels = [
+    { url = "https://files.pythonhosted.org/packages/56/43/4ca9e49d27a1fcf6bece6f6aec0ea46bb9112489b93d4b688fb415457bdb/iniconfig-2.3.1-py3-none-any.whl", hash = "sha256:9121e2c1fdb355232495be3194c8dfe87ccc2d5dee45947b78e68f499790d7a7", size = 7552, upload-time = "2026-10-06T22:48:36.959Z" },
+]
+
+[[package]]
+name = "packaging"
+version = "26.4"
+source = { registry = "https://pypi.org/simple" }
+sdist = { url = "https://files.pythonhosted.org/packages/c3/75/ffb1dc0ed12352139fb4ca0e3fde4325a23e3d0f3f40efe89717bc4f557b/packaging-26.4.tar.gz", hash = "sha256:c4b671c41ddb9bf26e543c37723610d28fb6bf7affc4da17cf048d419d2c062a", size = 355877, upload-time = "2026-11-23T21:44:11.152Z" }
+wheels = [
+    { url = "https://files.pythonhosted.org/packages/ba/7b/5504f91c9c2733f693d7759e50ede5d27119d4da7e5836c46d3b5ff81d56/packaging-26.4-py3-none-any.whl", hash = "sha256:81383611a09c1bc0b08b76e0fd5829d7c6824c65b27a6aee339da133f4233ea2", size = 140049, upload-time = "2026-11-23T21:44:09.531Z" },
+]
+
+[[package]]
+name = "page"
+version = "0.1.0"
+source = { editable = "." }
+
+[package.dev-dependencies]
+dev = [
+    { name = "pytest" },
+    { name = "ruff" },
+]
+
+[package.metadata]
+
+[package.metadata.requires-dev]
+dev = [
+    { name = "pytest", specifier = ">=8.3.5" },
+    { name = "ruff", specifier = ">=0.4.4" },
+]
+
+[[package]]
+name = "pluggy"
+version = "1.7.0"
+source = { registry = "https://pypi.org/simple" }
+sdist = { url = "https://files.pythonhosted.org/packages/bf/db/7fc19e6f2dc92a966727031389fc2e08b558f0f25eb7403c1119ad4713cd/pluggy-1.7.0.tar.gz", hash = "sha256:d1eaa46ebb595891b860ab086b4d09c8588af65ebd4361b8e8f4bb8920b90ba8", size = 123304, upload-time = "2026-10-15T09:50:58.343Z" }
+wheels = [
+    { url = "https://files.pythonhosted.org/packages/40/9e/2b38731e0fc536806f16490e1a12d7f0dc2a1235aa8cc07bcc75416a7daa/pluggy-1.7.0-py3-none-any.whl", hash = "sha256:7dd7b0d8832ba3cb632c306926ded123429211b83641b35dc5c41ad2d34f9bec", size = 27082, upload-time = "2026-10-15T09:50:56.808Z" },
+]
+
+[[package]]
+name = "pygments"
+version = "2.21.0"
+source = { registry = "https://pypi.org/simple" }
+sdist = { url = "https://files.pythonhosted.org/packages/49/2e/ced460408999b33da6b31b0021b0f37d329e202d4169aeb164493778f25b/pygments-2.21.0.tar.gz", hash = "sha256:610ca751c9bc2492b38eb9a38a7fbc93edbbb2d7182edaf34e66ae493dee5c8c", size = 5005329, upload-time = "2026-08-17T08:02:48.824Z" }
+wheels = [
+    { url = "https://files.pythonhosted.org/packages/71/46/17f022dd3e953bf20a04a028a21ec746d942f8d2af30fa0f124fa0e6a684/pygments-2.21.0-py3-none-any.whl", hash = "sha256:2363c69b61c4a97c838da3b130dcd6468f4848992b21a82f2a63ec34377137d9", size = 1250147, upload-time = "2026-08-17T08:02:44.912Z" },
+]
+
+[[package]]
+name = "pytest"
+version = "9.2.0"
+source = { registry = "https://pypi.org/simple" }
+dependencies = [
+    { name = "colorama", marker = "sys_platform == 'win32'" },
+    { name = "exceptiongroup", marker = "python_full_version < '3.11'" },
+    { name = "iniconfig" },
+    { name = "packaging" },
+    { name = "pluggy" },
+    { name = "pygments" },
+    { name = "tomli", marker = "python_full_version < '3.11'" },
+]
+sdist = { url = "https://files.pythonhosted.org/packages/79/42/bb4641652e58dedeac2ec51abc1f8cae4fee4ec63899a0999016229a0f2a/pytest-9.2.0.tar.gz", hash = "sha256:97c4f3b1f3c7414aa36465e09b8220f1d03627993bd51b1282e193753c80557b", size = 1797555, upload-time = "2026-10-27T21:30:20.728Z" }
+wheels = [
+    { url = "https://files.pythonhosted.org/packages/51/39/1f5d8c8877a0fa327db959c19341d4be61660de1ab6b7391f9eb805bcd67/pytest-9.2.0-py3-none-any.whl", hash = "sha256:07acdcf88ec174f907dc01af70bf52d49b014bbab03faeeade31c96b18c2e588", size = 411776, upload-time = "2026-10-27T21:30:19.131Z" },
+]
+
+[[package]]
+name = "ruff"
+version = "0.17.6"
+source = { registry = "https://pypi.org/simple" }
+sdist = { url = "https://files.pythonhosted.org/packages/df/8e/6929d337aa5380aafc7355f3149f3ccfe55cba5fdd34a045697ebaceb5a0/ruff-0.17.6.tar.gz", hash = "sha256:2b04276561331300325040bdca21460770029ec574d4c479099e39e8ad1ed43c", size = 5374388, upload-time = "2026-11-19T15:56:27.106Z" }
+wheels = [
+    { url = "https://files.pythonhosted.org/packages/12/5d/38ef6310c22cacb094e9ae0ff7964062e04ffeecb45ee296894c2b1acc54/ruff-0.17.6-py3-none-linux_armv6l.whl", hash = "sha256:084d9c8f5ec718e7eba007dba339e7cb4f7571d2f267558ae080bf428fb6a69b", size = 10174693, upload-time = "2026-11-19T15:55:52.414Z" },
+    { url = "https://files.pythonhosted.org/packages/a2/ed/fd35261049920a4888ef7c787a5c27089502077a4910f6ca8f1213157d6d/ruff-0.17.6-py3-none-macosx_10_12_x86_64.whl", hash = "sha256:9d44ef2140402043fd6f689ef541858b80883a8b0a02e38539ef0614ebe57d0c", size = 10221650, upload-time = "2026-11-19T15:55:54.962Z" },
+    { url = "https://files.pythonhosted.org/packages/ba/d4/c31391b36c729cd9fafa65b7a52a58850b99afb2b65da6be4263a53302f2/ruff-0.17.6-py3-none-macosx_11_0_arm64.whl", hash = "sha256:9fbddc08577592e283c265d865e0182de6e33db185494db7b06290d989d888e5", size = 9580986, upload-time = "2026-11-19T15:55:57.391Z" },
+    { url = "https://files.pythonhosted.org/packages/eb/11/f3032684dcb3a676d7924545153d76fb56f76753e038f2ea650b99c71bdf/ruff-0.17.6-py3-none-manylinux_2_17_aarch64.manylinux2014_aarch64.whl", hash = "sha256:435241c61af5909a022f76219d3d1bf24730dc1bf0acabb5ddf4b569ab3cbb30", size = 10271368, upload-time = "2026-11-19T15:55:59.654Z" },
+    { url = "https://files.pythonhosted.org/packages/08/30/c1e024eeb5bae99ae78c6b896ed108f64c9c845a03b56eaeff098e99b6e6/ruff-0.17.6-py3-none-manylinux_2_17_armv7l.manylinux2014_armv7l.whl", hash = "sha256:d006bbb2945edb17b0ce6a0c1b5f5a8d81ba11dbac294a0a925effa22ce34feb", size = 9981564, upload-time = "2026-11-19T15:56:01.807Z" },
+    { url = "https://files.pythonhosted.org/packages/7d/a5/da3e0c2d4bf02b3ca6c1d7fa4bb04d0081e340b1dd03c4f83b1bec3e15c1/ruff-0.17.6-py3-none-manylinux_2_17_i686.manylinux2014_i686.whl", hash = "sha256:fd661702202a89c00a4c9d0339008805fa5876bfa1c57e165495c2e62230dfbf", size = 10641991, upload-time = "2026-11-19T15:56:03.981Z" },
+    { url = "https://files.pythonhosted.org/packages/4d/c1/6d7f981e86201c9db457cca99fd2c09b77574ebab37dff3e9239b218603c/ruff-0.17.6-py3-none-manylinux_2_17_ppc64le.manylinux2014_ppc64le.whl", hash = "sha256:6a12c50a33936dc00db2be21ba25fb168a8b95c55eda2a3ac85005af69885e4b", size = 11403484, upload-time = "2026-11-19T15:56:05.778Z" },
+    { url = "https://files.pythonhosted.org/packages/c3/92/8182f07b94998541d5f8f38f53da465aa28062afce24ecc398f45bfc62f1/ruff-0.17.6-py3-none-manylinux_2_17_s390x.manylinux2014_s390x.whl", hash = "sha256:b5aba93b3db4b70c5697e4fee6e0d5b9c8452a9a3a03679611cadc25915a2173", size = 10892316, upload-time = "2026-11-19T15:56:08.016Z" },
+    { url = "https://files.pythonhosted.org/packages/be/48/3df7d81249fd69ee6a49519b149fb5d11e13118fd7d0e8d65329a237087b/ruff-0.17.6-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl", hash = "sha256:aa3b08254a732acba246891089a152c47c5733dc36b8ecb76ce8602f8326e5e4", size = 10645279, upload-time = "2026-11-19T15:56:09.785Z" },
+    { url = "https://files.pythonhosted.org/packages/71/80/4d232281544345d7beb98d1d32c24dae804ed360780a6f7753738b81225e/ruff-0.17.6-py3-none-manylinux_2_31_riscv64.whl", hash = "sha256:0692088e6b33455572fb18465e891b443f196e98dc1986825685c77ff6f4c5ac", size = 10534501, upload-time = "2026-11-19T15:56:11.718Z" },
+    { url = "https://files.pythonhosted.org/packages/98/0a/b477f075a4a94eb541bf1c759a3e72b2a3d6390af7a13a5be0887229f67c/ruff-0.17.6-py3-none-musllinux_1_2_aarch64.whl", hash = "sha256:fb589e032806bb942e4fb526f30b80a1a64112147ed9f1d38cc3de2e255b6f45", size = 10136036, upload-time = "2026-11-19T15:56:13.779Z" },
+    { url = "https://files.pythonhosted.org/packages/f1/d8/cf32fbfeb1fcda1470fb5c3bee50c69ee6bca257d487ec1eb17a0387edb4/ruff-0.17.6-py3-none-musllinux_1_2_armv7l.whl", hash = "sha256:1939b3d701c7b6981b7cf93473de5bf88b129b9ba84efaed5154cc517c44634d", size = 9969640, upload-time = "2026-11-19T15:56:15.738Z" },
+    { url = "https://files.pythonhosted.org/packages/a7/22/bb9f9752f7fcdfdc8b9c51576cc142bb377ade745290e35085173963c7be/ruff-0.17.6-py3-none-musllinux_1_2_i686.whl", hash = "sha256:1a0bea6aa1216e0ec4cd35d3dbccec0d772a7c2aad28ec9c6e82571dff2c20b0", size = 10389427, upload-time = "2026-11-19T15:56:17.617Z" },
+    { url = "https://files.pythonhosted.org/packages/81/c7/e09d220818ab146b736d62e0676dad215215d7de0884bbdad9fa075dc7d2/ruff-0.17.6-py3-none-musllinux_1_2_x86_64.whl", hash = "sha256:3db61f5015600543a581b07fa7f6f64afa0eeedefe16034cadd88c4074087582", size = 10760296, upload-time = "2026-11-19T15:56:19.463Z" },
+    { url = "https://files.pythonhosted.org/packages/2e/09/28329441dfa2c463e2d377a69d4ebbe4d51665e9dbd49fb421f3bc80d775/ruff-0.17.6-py3-none-win32.whl", hash = "sha256:c2f4af6670b7a0501904e881bb3f1f24bd0d964dec1eedbd85f0eb73786e1128", size = 9966266, upload-time = "2026-11-19T15:56:21.581Z" },
+    { url = "https://files.pythonhosted.org/packages/4b/9d/18ba9730addfc7554c70d6f171fb8dc2c08e774d9fb2b98e7946ef845c59/ruff-0.17.6-py3-none-win_amd64.whl", hash = "sha256:9cd2fd9923e9806b8b6b67a3469e2258e84bd4d21e45d5a1a690afdfb9c8e57d", size = 10365847, upload-time = "2026-11-19T15:56:23.582Z" },
+    { url = "https://files.pythonhosted.org/packages/70/8a/59c33e2a64a4f9672f7f842a0dc522915cfbbaffd13d37d0cec57d1c5c5d/ruff-0.17.6-py3-none-win_arm64.whl", hash = "sha256:d8b14e1473dc86ab9069cf7a2ba5041dc012f59110201844ed04cfddf07055a0", size = 9926224, upload-time = "2026-11-19T15:56:25.269Z" },
+]
+
+[[package]]
+name = "tomli"
+version = "2.5.0"
+source = { registry = "https://pypi.org/simple" }
+sdist = { url = "https://files.pythonhosted.org/packages/b0/78/9ad63712633ed3ab5cc1a648d863d7e7da371e9425e209555a0fe711b695/tomli-2.5.0.tar.gz", hash = "sha256:264507556cd8b8c8e7c6ee037cdf443a463f03f4c958e57195e3d369711b8ff6", size = 17662, upload-time = "2026-10-07T12:23:37.892Z" }
+wheels = [
+    { url = "https://files.pythonhosted.org/packages/22/a6/ab99b60ee52acd949684febabc3005d0045d0f66bebd9cdebd67372d26dd/tomli-2.5.0-cp311-cp311-macosx_10_9_x86_64.whl", hash = "sha256:c4dc1c1781f2f716de763d1e9a7b34c6a894e167e291c7c5d16c72f7a9538545", size = 163901, upload-time = "2026-10-07T12:22:15.601Z" },
+    { url = "https://files.pythonhosted.org/packages/bc/00/ee01b7ed4579180fff07142d290257f25ba786f23f3ec6005f620933c2f5/tomli-2.5.0-cp311-cp311-macosx_11_0_arm64.whl", hash = "sha256:eff8babca5a7999bc137acbc7482a8b7e17ffca5075ab41f5d770ab408c7bfef", size = 163756, upload-time = "2026-10-07T12:22:16.957Z" },
+    { url = "https://files.pythonhosted.org/packages/72/c2/4efebf65372f6583185f79799312109dddb61102d47e5c33dcfd1a297aca/tomli-2.5.0-cp311-cp311-manylinux2014_aarch64.manylinux_2_17_aarch64.manylinux_2_28_aarch64.whl", hash = "sha256:86665cee9c4835b7a7f1e8ec2c719b5258d4dc782887aded5a8ae7352a96843b", size = 268038, upload-time = "2026-10-07T12:22:18.135Z" },
+    { url = "https://files.pythonhosted.org/packages/53/07/5850468e925d898abb36038666f9c333a94d2a223e802a8ba5b6d319d23f/tomli-2.5.0-cp311-cp311-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl", hash = "sha256:d7e369fd63331746182360977b1892bfc215476a30d61612d732425311639f56", size = 276422, upload-time = "2026-10-07T12:22:19.567Z" },
+    { url = "https://files.pythonhosted.org/packages/b4/87/f293984cdcf83c054196d4fd3dad44fc68ae55b4b8c44bc76cef360c3150/tomli-2.5.0-cp311-cp311-musllinux_1_2_aarch64.whl", hash = "sha256:7ad1ea345759240d6463efa0ed1c704402752e49aa21476620738d74d72d8aa1", size = 272616, upload-time = "2026-10-07T12:22:20.794Z" },
+    { url = "https://files.pythonhosted.org/packages/ce/ce/db582886b3c1219d3fec93ebd669332482e5aee7a91e0f7838d84f2d1759/tomli-2.5.0-cp311-cp311-musllinux_1_2_x86_64.whl", hash = "sha256:96243987194634bd411066ce40c952e108f86af04db533ecd8ac3ff2a85b1885", size = 276593, upload-time = "2026-10-07T12:22:22.12Z" },
+    { url = "https://files.pythonhosted.org/packages/bf/72/7619b87dea4261fc27dd7b54c4461c129c1f7d9bb7ba3aec89c797a431b8/tomli-2.5.0-cp311-cp311-win32.whl", hash = "sha256:610b27d99f28ec5f191c7064a48f3ddb179a1fe6ca73d571483ae859f57b605e", size = 101830, upload-time = "2026-10-07T12:22:23.651Z" },
+    { url = "https://files.pythonhosted.org/packages/1e/74/220106da34502304b6751a2a9b8a9fbca6c3fd47e737a2e2e3da7c61c9db/tomli-2.5.0-cp311-cp311-win_amd64.whl", hash = "sha256:c804ae44fe7b4bab5da295e4f980a1ff04670bca9d23fe0a4e887e08ebd741a8", size = 112742, upload-time = "2026-10-07T12:22:24.972Z" },
+    { url = "https://files.pythonhosted.org/packages/27/99/7d9c8b41837a7773613e169504147375c157a290167aa59ad74a085f521f/tomli-2.5.0-cp311-cp311-win_arm64.whl", hash = "sha256:cfac177ebd6236003846ea339981f71457cb6eb748f23381eb257e45092e3980", size = 109332, upload-time = "2026-10-07T12:22:26.117Z" },
+    { url = "https://files.pythonhosted.org/packages/52/ed/7baa86f87493646a594de388c7c1c40a39dd0461f7e9c0359cbeefc91fe8/tomli-2.5.0-cp312-cp312-macosx_10_13_x86_64.whl", hash = "sha256:1f4a40d03fb9f63424f0979855bdeaf44dd7696b8d59501822c10ed30ba532df", size = 164854, upload-time = "2026-10-07T12:22:27.444Z" },
+    { url = "https://files.pythonhosted.org/packages/a5/b1/44c0341f2224397855723c7a8a39f718ea6fcbcc3dacc66e5aeca0f334e3/tomli-2.5.0-cp312-cp312-macosx_11_0_arm64.whl", hash = "sha256:9ebf8d19b17bd0daeb7b7dec81a946a439b753942fd0210d6e96c532249eea6b", size = 164074, upload-time = "2026-10-07T12:22:28.679Z" },
+    { url = "https://files.pythonhosted.org/packages/23/04/e2d5b7d3fba47adedb23de616c16d428ea076c79a3d8e1d95d649ffe197e/tomli-2.5.0-cp312-cp312-manylinux2014_aarch64.manylinux_2_17_aarch64.manylinux_2_28_aarch64.whl", hash = "sha256:bf0b5e8e0f68ebb494356e577c06c139161efd8d3b9050f93b39b7c26cc54ff0", size = 274274, upload-time = "2026-10-07T12:22:29.804Z" },
+    { url = "https://files.pythonhosted.org/packages/43/90/6090e706ff27a6f89f4a40578e3324b95c3cd8c4150868aabf33a8f414c3/tomli-2.5.0-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl", hash = "sha256:6cf74416bdc94ae458b14e37286c1073081850ac8459a00d0c5efef5d44294c6", size = 286435, upload-time = "2026-10-07T12:22:31.297Z" },
+    { url = "https://files.pythonhosted.org/packages/0a/9e/a2c40768df16c408f22430afb0a73e9d7e5f79c950884954649d1146b74d/tomli-2.5.0-cp312-cp312-musllinux_1_2_aarch64.whl", hash = "sha256:61ea1ebe1e55a34ea8199cc8dbff398d35027b82271c8ac4802fd3a1fd5b1bcc", size = 278119, upload-time = "2026-10-07T12:22:32.601Z" },
+    { url = "https://files.pythonhosted.org/packages/12/25/3c0cb485b98e9cfac495629b1c93c87ccf0b72fbe9d2689fd8fe62c6d5a3/tomli-2.5.0-cp312-cp312-musllinux_1_2_x86_64.whl", hash = "sha256:ed53f7e89bb04f6d9e8e7799112360b0c4d5cbff067de0814c98c37c39b920f7", size = 286177, upload-time = "2026-10-07T12:22:33.745Z" },
+    { url = "https://files.pythonhosted.org/packages/77/8b/0144c65f0e37e51c18d04ae15c21b19431c165002d0131fe9aa8b0b8b1e8/tomli-2.5.0-cp312-cp312-win32.whl", hash = "sha256:e7ad033e27a516a233bea839cdb77b80146facb3b4f40bf02cd0cac165cdd5c2", size = 102760, upload-time = "2026-10-07T12:22:34.887Z" },
+    { url = "https://files.pythonhosted.org/packages/de/32/5d6d8f42fc9a05fce69354e00ff256484192f5f2fc9a2165718fa0de61ec/tomli-2.5.0-cp312-cp312-win_amd64.whl", hash = "sha256:bd05de8c1698f8413dd7d869492693a0bf2211543b787ac78cd5e7536af1a6d7", size = 112722, upload-time = "2026-10-07T12:22:36.162Z" },
+    { url = "https://files.pythonhosted.org/packages/30/65/df18032218db0fb9b769fb23c8039a051f15c811993995ea04c350273a32/tomli-2.5.0-cp312-cp312-win_arm64.whl", hash = "sha256:069435bd5480429b98c5e5afb02ab21c219b6f0064680671c6dc0d46817346ea", size = 109534, upload-time = "2026-10-07T12:22:37.296Z" },
+    { url = "https://files.pythonhosted.org/packages/42/e5/51736d70da209350969e15aca5c5ab6e2ce1ea87a0a892a6c13aec172a86/tomli-2.5.0-cp313-cp313-macosx_10_13_x86_64.whl", hash = "sha256:943276cf269e0071948d9ff697159c1735e623c1151d88abb09b74659ef0cbea", size = 163328, upload-time = "2026-10-07T12:22:38.373Z" },
+    { url = "https://files.pythonhosted.org/packages/ec/55/086f80dab4ab497602644274e6dea7ec5dd0b4e262e443a8ad3bb7edee2d/tomli-2.5.0-cp313-cp313-macosx_11_0_arm64.whl", hash = "sha256:463b16086865b97facd8d0b3fb4cb7c544e3f58d2a69dc3113d6db9653fdb043", size = 162246, upload-time = "2026-10-07T12:22:39.673Z" },
+    { url = "https://files.pythonhosted.org/packages/aa/eb/3ecc94459f3635c92321f4e7bde571323fdb2267c50e19e3188a281eae3b/tomli-2.5.0-cp313-cp313-manylinux2014_aarch64.manylinux_2_17_aarch64.manylinux_2_28_aarch64.whl", hash = "sha256:1245a6638fc4bb0a60af38a7d45413db34a13842027c77597c712c998c62fdf0", size = 272655, upload-time = "2026-10-07T12:22:41.08Z" },
+    { url = "https://files.pythonhosted.org/packages/c0/d7/494fd1f0c37a621f1ad9975c2efadb523e8101f144ed6edb2e7fe64738f2/tomli-2.5.0-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl", hash = "sha256:5d8bac3d603c97e6854424e5b2b5b741bdbde387e09f162fb0446812b4a8362b", size = 283595, upload-time = "2026-10-07T12:22:42.222Z" },
+    { url = "https://files.pythonhosted.org/packages/70/51/bb8d62b1317e6640866f6949b2d5855e5300f2c99d46de1cd245570bba65/tomli-2.5.0-cp313-cp313-musllinux_1_2_aarch64.whl", hash = "sha256:21e4cae4114aba25aa0d4f85cdf486d290fb35c0954d7bba536248da64d43066", size = 276253, upload-time = "2026-10-07T12:22:43.625Z" },
+    { url = "https://files.pythonhosted.org/packages/66/f4/f46bd7f0763cd47de2db697dca9257c6a4adfd1a93b018cc75c8190ed5a8/tomli-2.5.0-cp313-cp313-musllinux_1_2_x86_64.whl", hash = "sha256:bbaefc84548d754be821bba7c4141c4787dda182f9e77f2f87b71213529efa7b", size = 283582, upload-time = "2026-10-07T12:22:44.983Z" },
+    { url = "https://files.pythonhosted.org/packages/ac/03/70f2bcb2923a6db37818d917e124270a7f4cfd38ea576f5aa753a91c0ef5/tomli-2.5.0-cp313-cp313-win32.whl", hash = "sha256:abdbf6313b8d9efe157edeb7ab6eae4de064b1300ad31abf73755154b30abe68", size = 102628, upload-time = "2026-10-07T12:22:46.508Z" },
+    { url = "https://files.pythonhosted.org/packages/dc/98/d52024bb5b0ff68b4f0d276d867f634c84a67319a7e9f6b7708a37742333/tomli-2.5.0-cp313-cp313-win_amd64.whl", hash = "sha256:fd4dc129784e0c5335bd4e61dfcc4487499a013419e655cf2da1d091b7e0efdc", size = 113301, upload-time = "2026-10-07T12:22:47.647Z" },
+    { url = "https://files.pythonhosted.org/packages/6f/f2/540db3a70572a8c23a28aba3e9c358ce0ffffbafc990905c1343aa265b31/tomli-2.5.0-cp313-cp313-win_arm64.whl", hash = "sha256:69491c143d2fe063046e0301e62a810bed338fa4d1ce0fd870c27dc1e09b0d84", size = 109744, upload-time = "2026-10-07T12:22:48.925Z" },
+    { url = "https://files.pythonhosted.org/packages/e4/49/caf6b307766eb9567664a8707e9d6be5fcc0e8903f18781c6677a60d80c7/tomli-2.5.0-cp314-cp314-macosx_10_15_x86_64.whl", hash = "sha256:d3182ee2d887e507bd67319a0a61105d1dd33facc111329559a233b772c1a105", size = 162899, upload-time = "2026-10-07T12:22:50.088Z" },
+    { url = "https://files.pythonhosted.org/packages/d3/c8/68cfce773a2733a49c74f99d627fb461bd990756860099eac25617889585/tomli-2.5.0-cp314-cp314-macosx_11_0_arm64.whl", hash = "sha256:521345fd1f19d45b8df87657aaa38b6f2ca3800059fadf428e7ebf479a383646", size = 162080, upload-time = "2026-10-07T12:22:51.558Z" },
+    { url = "https://files.pythonhosted.org/packages/7e/b2/e5bb8651fdad593f670501a7d718b1a7f73f064d44dea15e04c04dfef45d/tomli-2.5.0-cp314-cp314-manylinux2014_aarch64.manylinux_2_17_aarch64.manylinux_2_28_aarch64.whl", hash = "sha256:6e95c7614e705bfe2b04b27aa124adec59752d15813df37e2156747cab3a006b", size = 273380, upload-time = "2026-10-07T12:22:52.918Z" },
+    { url = "https://files.pythonhosted.org/packages/8d/d2/9e2d7f8b1dfe0e2b34c245986ebd55c4c553ea4ce6c47c443b332673253f/tomli-2.5.0-cp314-cp314-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl", hash = "sha256:7ac2027d37c3afbdf4bdd377f2676f6f1d2122a5be1f1137b49dced590b37e75", size = 283228, upload-time = "2026-10-07T12:22:54.173Z" },
+    { url = "https://files.pythonhosted.org/packages/ba/df/ec7b876b7b1a2718bd74a3743c076fff565b04029ba33e8f61fac262739f/tomli-2.5.0-cp314-cp314-musllinux_1_2_aarch64.whl", hash = "sha256:c414be4ed9d3cac80c42e348fa5a956117d1a48227f48026e31f59cb4a7671eb", size = 277189, upload-time = "2026-10-07T12:22:55.342Z" },
+    { url = "https://files.pythonhosted.org/packages/7d/7b/e192d9eed0b9cb80da799f4d77052297fb9a2c3cc9b19f571f56ea88add6/tomli-2.5.0-cp314-cp314-musllinux_1_2_x86_64.whl", hash = "sha256:9b03d7dc168353b4132965bde20feceabaa470e570c6f59660dfae59b1f9eeb3", size = 283632, upload-time = "2026-10-07T12:22:56.735Z" },
+    { url = "https://files.pythonhosted.org/packages/84/50/ff94454e75461d75623e47401ed323d65c10aab8fe9033242c20cd2fdf32/tomli-2.5.0-cp314-cp314-win32.whl", hash = "sha256:6f041843c4d3a37245c0c056fd955b186bf8b1fb85690cbe40b81230891dc34b", size = 103535, upload-time = "2026-10-07T12:22:58.084Z" },
+    { url = "https://files.pythonhosted.org/packages/54/0b/bdacf05f963bd6026ebf6eeb0beda847d1d60e03e440725c64a4e08a0afd/tomli-2.5.0-cp314-cp314-win_amd64.whl", hash = "sha256:f4b653094e18f9031102d3a1da5c729c8f222d85225b18037dac621695e46e1a", size = 114621, upload-time = "2026-10-07T12:22:59.2Z" },
+    { url = "https://files.pythonhosted.org/packages/61/99/53f438fa6ae4f9d4ed0ddde3e7242b3bdc34b48c8f9948b72b9e9b127676/tomli-2.5.0-cp314-cp314-win_arm64.whl", hash = "sha256:3f89d10c1ff6a38d992c27fc8a4816af71a909e08a40ec66934240b1e74347c3", size = 111572, upload-time = "2026-10-07T12:23:00.479Z" },
+    { url = "https://files.pythonhosted.org/packages/b9/20/1f88f19427d380a40e90a770e087489eaafe4aeee070ae88ed2bbec00acd/tomli-2.5.0-cp314-cp314t-macosx_10_15_x86_64.whl", hash = "sha256:e9e15b4a6c7dd6b85b5fbab29488a73f1f70de516942308daa266bf0e0aeb0d4", size = 171814, upload-time = "2026-10-07T12:23:01.914Z" },
+    { url = "https://files.pythonhosted.org/packages/d0/56/cbe5079c9f9a54b9b3e27fc82f08f3cb36edee75561679f53d2380c801d6/tomli-2.5.0-cp314-cp314t-macosx_11_0_arm64.whl", hash = "sha256:e12bbcd32897272fb05929110362ae9ff4c1b9bb26bd9e971e71dcd3275b4c3d", size = 171324, upload-time = "2026-10-07T12:23:03.18Z" },
+    { url = "https://files.pythonhosted.org/packages/2b/30/1d53fd3b0f1cb3ba542e345ec32c26aefdddc4e829e4f3429af8a4f27782/tomli-2.5.0-cp314-cp314t-manylinux2014_aarch64.manylinux_2_17_aarch64.manylinux_2_28_aarch64.whl", hash = "sha256:20aa36de8f2cf87237143bc1fa1aae8d6612c09118f4da21c6a684db5dd1f6f9", size = 297441, upload-time = "2026-10-07T12:23:04.345Z" },
+    { url = "https://files.pythonhosted.org/packages/66/d9/0800acb6a111686f764c1b91ef15cc42a20a66a46013bb42220f1d2c61c1/tomli-2.5.0-cp314-cp314t-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl", hash = "sha256:22185fad8a1e622f064e78008018a0dd3323550dcb479cb7a1d296888d74024f", size = 307476, upload-time = "2026-10-07T12:23:05.671Z" },
+    { url = "https://files.pythonhosted.org/packages/e8/63/30a8f3cd51b5bec37f04744bad0b0dc6160df84aad4f27b0e9283d66f221/tomli-2.5.0-cp314-cp314t-musllinux_1_2_aarch64.whl", hash = "sha256:984012f71908165449a951de2050d52f276bfe3aa5d5f570f63ddad814370374", size = 296113, upload-time = "2026-10-07T12:23:07.202Z" },
+    { url = "https://files.pythonhosted.org/packages/ab/18/0b9ffc597e69c5a1e20a7823cb60d54b39a9f54e91edcb8574f022186758/tomli-2.5.0-cp314-cp314t-musllinux_1_2_x86_64.whl", hash = "sha256:f79203b3965b4000e91808aaa7c040206093f2b8bf86f455982f2274c9ccf442", size = 307725, upload-time = "2026-10-07T12:23:08.508Z" },
+    { url = "https://files.pythonhosted.org/packages/ab/c7/18f8baae0b5607a60e8e19b4a7fedee43a8ff6458e3896dcbbadeeac9c22/tomli-2.5.0-cp314-cp314t-win32.whl", hash = "sha256:91294a9fb94a75542f6e46e4a2ae709bd8d9b51134098cae5cf3bea5478b6d03", size = 108546, upload-time = "2026-10-07T12:23:09.956Z" },
+    { url = "https://files.pythonhosted.org/packages/72/34/4cca9739254130627bde87500b3f2b512154fe2f278efa7e2a5e10ad4bcb/tomli-2.5.0-cp314-cp314t-win_amd64.whl", hash = "sha256:f15e3e0b835a6d68b10c86bf80a3149780498d6911c93c3ffd1861d19f9200f1", size = 117814, upload-time = "2026-10-07T12:23:11.486Z" },
+    { url = "https://files.pythonhosted.org/packages/7d/fb/afa530d47dd80a78fce43beac6bc6e00f84558eafcffbc6f37b21e80d056/tomli-2.5.0-cp314-cp314t-win_arm64.whl", hash = "sha256:6664b7ae7af7294256c53960a6103077f4914cec8ff98479c352f622c6f6b2f0", size = 115188, upload-time = "2026-10-07T12:23:12.728Z" },
+    { url = "https://files.pythonhosted.org/packages/66/98/316fdc00f8c0939e6fe50461dd343c162d3ad51d1286eb25b7db54361d50/tomli-2.5.0-cp315-cp315-macosx_10_15_x86_64.whl", hash = "sha256:a525685c2f97da40762b8695eb7aa0af4c8344ca1905c73e4e29cb04d34607dc", size = 162775, upload-time = "2026-10-07T12:23:13.941Z" },
+    { url = "https://files.pythonhosted.org/packages/c5/22/7b10fa5bb01c9539f53f69b619361b19350acc73657772ea7ac70ba309a8/tomli-2.5.0-cp315-cp315-macosx_11_0_arm64.whl", hash = "sha256:9dbb18c1cfb2f6517942fc9314437f66aa06d94436ffb1f06102ef3572f35276", size = 161406, upload-time = "2026-10-07T12:23:15.215Z" },
+    { url = "https://files.pythonhosted.org/packages/9c/e7/1a069d86dfd20f1f84f71c63faed9f83c1d890bc06c27d82dc7d888fb573/tomli-2.5.0-cp315-cp315-manylinux2014_aarch64.manylinux_2_17_aarch64.manylinux_2_28_aarch64.whl", hash = "sha256:752e8b1aa6a4367ef8bf6a1a1e005540f7ed055ba36d7193796812ca5404eb52", size = 273855, upload-time = "2026-10-07T12:23:16.471Z" },
+    { url = "https://files.pythonhosted.org/packages/ae/83/d1ef43d1687d092ab9c235455c76e6e709483b346b056f086095c7c263a5/tomli-2.5.0-cp315-cp315-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl", hash = "sha256:c47300f9bf791808f77d82747691c4bb09cb14bdf3060cca99b42cdc4361d5a7", size = 284910, upload-time = "2026-10-07T12:23:18.166Z" },
+    { url = "https://files.pythonhosted.org/packages/cc/05/f4d9cf7de61822ece0c3873f30d291e324911c71a378b8bfe5ced13fd9f5/tomli-2.5.0-cp315-cp315-musllinux_1_2_aarch64.whl", hash = "sha256:19b0dd8749f4ea2f112c5fcfb3c5248390c899d7e2e173f1d91abee1fa0ff391", size = 277723, upload-time = "2026-10-07T12:23:19.355Z" },
+    { url = "https://files.pythonhosted.org/packages/42/28/78262493141fa543151cf005760c3cb01d09fc28a11f993c05109902cb8c/tomli-2.5.0-cp315-cp315-musllinux_1_2_x86_64.whl", hash = "sha256:57b1c3b01fab802e2899bc3d168dca320e14165e2fd9fd584760fb4ca5826859", size = 285115, upload-time = "2026-10-07T12:23:20.698Z" },
+    { url = "https://files.pythonhosted.org/packages/1a/b9/e1dab9a30bcb677b5cc5cee810609cfd64f24306a3055767dd3fda00b1e0/tomli-2.5.0-cp315-cp315-win32.whl", hash = "sha256:667e521b37a6c5ccaa044202c235b530f90177ffe2cd4a64ecc213c7dd535feb", size = 103475, upload-time = "2026-10-07T12:23:21.941Z" },
+    { url = "https://files.pythonhosted.org/packages/4c/bd/31a3790c11d6ea95fcf5e6022ac0f8d0543c9b61120b730fc481bd43d3b4/tomli-2.5.0-cp315-cp315-win_amd64.whl", hash = "sha256:d747252933c8a65ef6bd8da0fbb7ce28a90eb6119d8cd00772cd528aa07b68d5", size = 114589, upload-time = "2026-10-07T12:23:23.098Z" },
+    { url = "https://files.pythonhosted.org/packages/47/a2/4f6310fa699364f0e3af7ee3af88dddd9af066d33e716a0265bbe2b3ea84/tomli-2.5.0-cp315-cp315-win_arm64.whl", hash = "sha256:75dbcde8751b0a960aa3de173aa5e894d590755c6d7758b7e774c06f1dc3cbdd", size = 111493, upload-time = "2026-10-07T12:23:24.233Z" },
+    { url = "https://files.pythonhosted.org/packages/68/14/00853f0b396d8971107ae1921bb5b322fdee1650d2f16bf06c20adb532e5/tomli-2.5.0-cp315-cp315t-macosx_10_15_x86_64.whl", hash = "sha256:2419c2a189551987b59d80e63ec355671283336f41c6b9b89462df679c7d0c57", size = 171380, upload-time = "2026-10-07T12:23:25.512Z" },
+    { url = "https://files.pythonhosted.org/packages/89/ad/fa6949321dadee46b27363974fb197b94c911c3b0f7a5fd26d7dc18fc2a0/tomli-2.5.0-cp315-cp315t-macosx_11_0_arm64.whl", hash = "sha256:0dc598040da8d42cf20f0be588ed7004f46db12a0ac6c32e03a59dccedaaadcd", size = 170553, upload-time = "2026-10-07T12:23:26.855Z" },
+    { url = "https://files.pythonhosted.org/packages/53/aa/3056c919eb3e084df3752b2cf5f865dcc04af0b27dba2f66d7b28af4633a/tomli-2.5.0-cp315-cp315t-manylinux2014_aarch64.manylinux_2_17_aarch64.manylinux_2_28_aarch64.whl", hash = "sha256:49096930c8d886c9bbdab62d2d0d17ce823ddeea522309a190b36245d5b49e01", size = 294428, upload-time = "2026-10-07T12:23:28.132Z" },
+    { url = "https://files.pythonhosted.org/packages/96/b2/faeeb5d8769ea3832021d73e892c8391eae7b4b4f8b55a789127bd8b18a9/tomli-2.5.0-cp315-cp315t-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl", hash = "sha256:b8ade5023067f99fe72b88accd30d0ea05a158e9e32a11f124e731ea9695313f", size = 304909, upload-time = "2026-10-07T12:23:29.381Z" },
+    { url = "https://files.pythonhosted.org/packages/f6/52/f094c09e73fb654b621716d019acb5d29bdfd1be01df80c281d552bda48d/tomli-2.5.0-cp315-cp315t-musllinux_1_2_aarch64.whl", hash = "sha256:b69564772b5c8f22ea5f498dff08cfa825045b4d4c4400529000bdf818aa3b2a", size = 293220, upload-time = "2026-10-07T12:23:30.608Z" },
+    { url = "https://files.pythonhosted.org/packages/86/f5/0c30541078ca4b505ce3bd76ed931facbfec524dd018535d691d1af0a6d2/tomli-2.5.0-cp315-cp315t-musllinux_1_2_x86_64.whl", hash = "sha256:8ff3a2ca028c7eee0c777f9a092038d0a594a9fa04e215f929a22c329e2cb142", size = 305705, upload-time = "2026-10-07T12:23:32.181Z" },
+    { url = "https://files.pythonhosted.org/packages/05/74/590e7d19d6a118fc5cc5704ff358e21d95b8573f6b9443b1519f29ca8825/tomli-2.5.0-cp315-cp315t-win32.whl", hash = "sha256:62fc1bc8eb03e3a9cadfca713d65614ed8e09d974a283295ffe3a831976b4dc5", size = 108432, upload-time = "2026-10-07T12:23:33.496Z" },
+    { url = "https://files.pythonhosted.org/packages/1c/b8/63a75cfb27a17c38550e44025d3a6e7be64516fd8608a3b75703bf37d81b/tomli-2.5.0-cp315-cp315t-win_amd64.whl", hash = "sha256:f3fcbc57b1791fa6cbe5d8434179d51de12be1a4811469529f47f6e7487a2571", size = 117281, upload-time = "2026-10-07T12:23:34.648Z" },
+    { url = "https://files.pythonhosted.org/packages/72/01/e8c1debb2173973372934c68fc8e46170ab60ef23ed4592dff4dec6e8993/tomli-2.5.0-cp315-cp315t-win_arm64.whl", hash = "sha256:d2ba24db8a9376921b5e87b4762b9adb0f3f1deaea68f2b8b0bb2c11efb9c3e7", size = 115069, upload-time = "2026-10-07T12:23:35.77Z" },
+    { url = "https://files.pythonhosted.org/packages/60/3f/3e3f8fd0919249b0200c80fbc4f9a1e70be19f9883da71dfb7f8b9ab8aca/tomli-2.5.0-py3-none-any.whl", hash = "sha256:32a7b79ac57a2e83670ce329ccf675798bc5a2094783a63676866b70503f2e2b", size = 14765, upload-time = "2026-10-07T12:23:36.875Z" },
+]
+
+[[package]]
+name = "typing-extensions"
+version = "4.16.0"
+source = { registry = "https://pypi.org/simple" }
+sdist = { url = "https://files.pythonhosted.org/packages/f6/cc/6253133b5bb138fc3306cebfbda2c520f545d36b5be2c7255cc528bb45d6/typing_extensions-4.16.0.tar.gz", hash = "sha256:dc983d19a509c94dba722ee6abd33940f7c05a89e243c47e907eb4db6f1a43e5", size = 113555, upload-time = "2026-07-02T08:40:05.92Z" }
+wheels = [
+    { url = "https://files.pythonhosted.org/packages/49/d3/b8441a820a491ddfc024b0b0cf0393375b75ea13866d9c66727e54c2fc80/typing_extensions-4.16.0-py3-none-any.whl", hash = "sha256:481caa481374e813c1b176ada14e97f1f67a4539ce9cfeb3f350d78d6370c2e8", size = 45571, upload-time = "2026-07-02T08:40:04.659Z" },
+]
````
