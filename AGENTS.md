# AGENTS.md

## 项目定位

Page 是一个以 Python 标准库实现的本地 Coding Agent Harness。当前执行链路由 CLI、Agent Loop、上下文与记忆、Provider、工具审批、会话恢复和运行工件组成。改动前先看 README 的实际入口，再按需要阅读源码和对应的 Roadmap 阶段。

- 运行能力以 `page/core/` 和对应回归测试为依据。Viewer 的只读检查格式见 [Trace 说明](TRACE_FORMAT.md)。
- 固定评测使用 `benchmarks/coding_tasks.json` 和测试 fixture。通过 `scripts/run_benchmark.py` 生成本次工件，报告放在 `artifacts/`。
- 归档资料位于 `docs/`。历史命令和数字以记录时的版本和工件为准。计划能力见 [Roadmap v2](docs/roadmap/roadmap-v2.md)。

## 项目实施原则

- **简洁、稳定、可靠。** 所有具体实施方案都遵循这项原则，避免过度设计。优先复用项目已有实现，选择能完整满足需求的最小方案，保留必要的校验和错误处理。
- **代码遵循 Ponytail。** 优先复用现有代码和标准库，避免不必要的抽象、依赖和预留功能。新增或修改的所有关键代码都要添加简洁易懂的注释，说明设计意图、边界条件或容易误解的地方，避免复述代码。

## 协作习惯

- **按职责组织代码。** `AgentLoop.run` 集中保留控制顺序，协议、工具、持久化和观测细节放在对应模块。按职责拆分，优先沿用已有边界。
- **注释解释设计约束。** 关键模块用简洁中文说明职责。关键流程说明状态何时变化、为何保存，以及异常后的处理。名称清楚的简单代码可直接阅读。
- **先回答，再动手。** 被问到问题时先回答；被要求分析时只分析，等明确要求再修改。
- **收到反馈先表态。** 用户对分析或方案提出意见时，先说同意还是不同意，再说改了什么。
- **改之前先看同类实现。** 提出修复或新设计前，先看本项目里同类模块（其他 Provider、工具、命令）怎么处理同一个问题，并沿用那套做法；要偏离时说明原因。
- **读全再改。** 大范围修改、或编辑没有完整看过的文件之前，把文件读完。不要只凭搜索到的片段做决定。
- **不做没人要求的向后兼容。** 发现无用代码可以删除，不加兼容垫层、不保留“以后可能用到”的选项和参数。删除看起来是有意为之的功能前先问。
- **先看证据，再决定查多深。** 排查缺陷或反常行为时，按 `my-value-context` 判断是直接修复并验证、先补证据，还是深入研究。项目示例见 Roadmap 的[问题的价值分级](docs/roadmap/roadmap-v2.md#问题的价值分级)。
- **用事实说话。** 每个数字和结论都要能指到源码、测试或运行工件。FakeModel 的合同测试不等于真实模型的成功率；字符数不等于 Token；估算用量和实际用量分开记录。

## 参考实现

本项目参考开源 Agent Harness 的实现来学习设计。Pi 是主参考，另外几个项目只在具体问题上做对照。清单、引用版本和 Page 与它们的已知差异见[参考项目规范](docs/references.md)，约定如下：

- **Pi 是主参考，固定版本。** 所有 Pi 的引用基于 `v1.7.0`（`fb0fe823539f6d04850f6e34748c01f01f212e1f`）。不跟随它的 `main`，其中的 `durable` 包仍标注为实验性。
- **只借鉴规则和取舍。** Page 用 Python 按自己的结构实现，不复制任何参考项目的代码，不跟随它们的接口。外部项目的文档用来在动手前弄清规则，不作为 Page 行为的证据。
- **对照要写明三件事。** 提出一个借鉴自参考项目的设计时，写清别人怎么做、Page 怎么做、为什么不照抄。Page 的做法更细就保留并说明理由。
- **外部项目是设计参考，不是功能需求清单。** 看到别人有而 Page 没有的能力，先判断它对两个亮点方向有没有帮助；没有就不做，确有需要也先记入 Roadmap，不直接实现。
- **参考范围。** 借鉴什么、不借鉴什么，以及各阶段对应 Pi 的哪份文档，见 Roadmap 的[参考 Pi 的范围](docs/roadmap/roadmap-v2.md#参考-pi-的范围)。
- **动手前先读对应小节。** 做 S1（多调用配对）读 Agent Core 的工具执行；做 S2（压缩）读 Compaction Reference；做 S3 读 Skills；做 S4（恢复）读 Durable 的 Persist and Resume 和 Failures and Recovery；做 S5 读 evals。各阶段另有一个对照项目，链接在该阶段开头，每个阶段最多读两个。

<!-- codebase-memory-mcp:start -->
# Codebase Knowledge Graph (codebase-memory-mcp)

This project uses codebase-memory-mcp to maintain a knowledge graph of the codebase.
ALWAYS prefer MCP graph tools over grep/glob/file-search for code discovery.

## Priority Order
1. `search_graph` — find functions, classes, routes, variables by pattern
2. `trace_path` — trace who calls a function or what it calls
3. `get_code_snippet` — read specific function/class source code
4. `query_graph` — run Cypher queries for complex patterns
5. `get_architecture` — high-level project summary

## When to fall back to grep/glob
- Searching for string literals, error messages, config values
- Searching non-code files (Dockerfiles, shell scripts, configs)
- When MCP tools return insufficient results

## Examples
- Find a handler: `search_graph(name_pattern=".*OrderHandler.*")`
- Who calls it: `trace_path(function_name="OrderHandler", direction="inbound")`
- Read source: `get_code_snippet(qualified_name="pkg/orders.OrderHandler")`
<!-- codebase-memory-mcp:end -->
