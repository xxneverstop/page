# Page 文档索引

正式资料从下面几个入口阅读：

| 内容 | 入口 |
| --- | --- |
| 开发方向、各阶段验收标准、参考 Pi 的范围 | [Page Roadmap v2](roadmap/roadmap-v2.md) |
| 参考哪些项目、哪个阶段看谁、Page 与它们的已知差异 | [参考项目规范](references.md) |
| 项目安装、模型配置和 CLI 使用 | [根 README](../README.md) |
| 目标架构、上下文与运行边界 | [Roadmap v2 首轮目标](roadmap/roadmap-v2.md#项目定位与首轮目标) |
| 当前模块职责、调用顺序和状态流转 | [Page 源码导览](architecture.md) |
| 代码规整的基线、迁移与回归 | [代码规整与回归记录](plans/2026-12-06-01-code-organization.md) |
| S1 初期的执行链路与 Viewer 阅读路线 | [S1 代码阅读指南](plans/2026-11-25-01-s1-code-reading-guide.md) |
| S0A–S0B 的环境基线与结构迁移 | [实施计划](plans/2026-11-24-01-roadmap-s0a-s0b.md)、[S0A 离线基线](../benchmarks/results/s0a-baseline-2026-11-24/README.md) |
| 本机安装、启动、观测与测试 | [本机开发运行指南（Windows）](develop/本机开发运行指南-Windows.md) |
| 五分钟演示、实验报告与面试问答 | [面试评审包](review-pack/README.md) |
| 实际解决过的问题的完整故事（来龙去脉、成熟解法、方案取舍、证据） | `narrative/`，一题一个文件，用 `my-interview-story` 生成 |
| 固定回归与模块消融的历史口径 | [核心实验来源说明](../benchmarks/results/main-resume-repro-2026-06-07/DATA_PROVENANCE.md) |
| 历史恢复演示的原始结果与限制 | [Recovery 演示归档](../benchmarks/results/recovery-demo-archive/DATA_PROVENANCE.md) |
| Trace 字段、关联规则和采集边界 | [Page Trace Format](../TRACE_FORMAT.md) |

`plans/` 保存计划，`develop/` 保存开发指南，`my-docs/` 保存个人学习资料，`narrative/` 保存已解决问题的面试故事档案。`build-logs/` 保存逐批验证的详细记录，只留在本机，不随仓库分发；需要长期引用的结论写进对应的 Plan 或 `benchmarks/results/`。除明确放行的文件外，这些目录中的本地资料默认不进入 Git（放行清单见根目录 `.gitignore`）；正式资料不依赖它们。放行的 [外部文章阅读笔记](my-docs/fable5_prompt_leak_cl4_summary.md) 保留原文内容和来源说明，不属于项目实现证据。

`scripts/` 中命令的默认任务、fixture 与输出路径以项目根目录为基准；命令行显式提供的相对路径仍以启动目录为基准。为便于复现，文档中的相对路径命令统一从项目根目录运行。新的本地运行输出写入 `artifacts/` 或 `.page/`，需要长期引用的结果另行归档到 `benchmarks/results/`，并记录数据来源。
