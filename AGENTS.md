# AGENTS.md

## 项目定位

Page 是一个用 Python 实现的本地 Coding Agent Harness，零第三方运行时依赖。它是一个**学习型简历项目**，目标是把 Agent 的基础能力做扎实并留下可复跑的证据，不追求做通用产品。开发与验收的依据是 [Roadmap v2](docs/roadmap/roadmap-v2.md)，动手前先看对应阶段。

三个核心方向和两个亮点：

- **Context & Skill Engineering**：有限上下文里保留重要约束、过滤过期内容、按需注入任务知识。
- **Reliable Agent Runtime**：模型根据工具反馈继续修复；进程中断后沿用已有结果安全恢复。
- **Agent Evaluation & Optimization**：用固定任务、独立 Verifier 和配对实验衡量收益、成本和限制。

两个亮点方向都要做：**可靠执行与恢复**（动作日志、前后状态对账、崩溃循环的出口）和**上下文 / Skill 工程**（摘要式压缩、Skill 的按需加载）。每条能力都要能链接到源码、测试和可复跑的工件。

## 项目实施原则

- **简洁、稳定、可靠。** 所有具体实施方案都遵循这项原则，避免过度设计。优先复用项目已有实现，选择能完整满足需求的最小方案，保留必要的校验和错误处理。
- **代码遵循 Ponytail。** 优先复用现有代码和标准库，避免不必要的抽象、依赖和预留功能。新增或修改的所有关键代码都要添加简洁易懂的注释，说明设计意图、边界条件或容易误解的地方，避免复述代码。

## 协作习惯

- **先回答，再动手。** 被问到问题时先回答；被要求分析时只分析，等明确要求再修改。
- **收到反馈先表态。** 用户对分析或方案提出意见时，先说同意还是不同意，再说改了什么。
- **改之前先看同类实现。** 提出修复或新设计前，先看本项目里同类模块（其他 Provider、工具、命令）怎么处理同一个问题，并沿用那套做法；要偏离时说明原因。
- **读全再改。** 大范围修改、或编辑没有完整看过的文件之前，把文件读完。不要只凭搜索到的片段做决定。
- **不做没人要求的向后兼容。** 发现无用代码可以删除，不加兼容垫层、不保留“以后可能用到”的选项和参数。删除看起来是有意为之的功能前先问。
- **用事实说话。** 每个数字和结论都要能指到源码、测试或运行工件。FakeModel 的合同测试不等于真实模型的成功率；字符数不等于 Token；估算用量和实际用量分开记录。

## 参考实现：Pi

本项目参考 [Pi](https://github.com/earendil-works/pi) 的实现来学习 Agent Harness 的设计。约定如下：

- **固定版本。** 所有引用基于 Pi `v1.7.0`（`fb0fe823539f6d04850f6e34748c01f01f212e1f`）。不跟随它的 `main`，其中的 `durable` 包仍标注为实验性。
- **只借鉴规则和取舍。** Page 用 Python 按自己的结构实现，不复制 Pi 的代码，不跟随它的接口。Pi 的文档用来在动手前弄清规则，不作为 Page 行为的证据。
- **参考范围。** 借鉴什么、不借鉴什么，以及各阶段对应 Pi 的哪份文档，见 Roadmap 的[参考 Pi 的范围](docs/roadmap/roadmap-v2.md#参考-pi-的范围)。
- **动手前先读对应小节。** 做 S1（多调用配对）读 Agent Core 的工具执行；做 S2（压缩）读 Compaction Reference；做 S3 读 Skills；做 S4（恢复）读 Durable 的 Persist and Resume 和 Failures and Recovery；做 S5 读 evals。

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
