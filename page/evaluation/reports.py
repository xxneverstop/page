"""把固定基准和三类消融工件渲染成一份 Markdown 报告。"""

import json
from pathlib import Path

from .metrics import (
    DEFAULT_CONTEXT_ABLATION_V2_PATH,
    DEFAULT_MEMORY_ABLATION_V2_PATH,
    DEFAULT_RECOVERY_ABLATION_V2_PATH,
)

DEFAULT_HARNESS_REGRESSION_V2_PATH = Path("artifacts/harness-regression-v2.json")
DEFAULT_CORE_REPORT_PATH = Path("artifacts/page-benchmark-core-report.md")


def write_benchmark_core_report(
    report_path=DEFAULT_CORE_REPORT_PATH,
    harness_artifact_path=DEFAULT_HARNESS_REGRESSION_V2_PATH,
    context_artifact_path=DEFAULT_CONTEXT_ABLATION_V2_PATH,
    memory_artifact_path=DEFAULT_MEMORY_ABLATION_V2_PATH,
    recovery_artifact_path=DEFAULT_RECOVERY_ABLATION_V2_PATH,
):
    harness = json.loads(Path(harness_artifact_path).read_text(encoding="utf-8"))
    context = json.loads(Path(context_artifact_path).read_text(encoding="utf-8"))
    memory = json.loads(Path(memory_artifact_path).read_text(encoding="utf-8"))
    recovery = json.loads(Path(recovery_artifact_path).read_text(encoding="utf-8"))

    enabled_recovery = recovery["variants"]["resume_enabled"]["summary"]
    lines = [
        "# Page Benchmark Core Report",
        "",
        "这轮 benchmark 只收缩到 Harness regression、context ablation、working memory ablation 和 recovery ablation 四层，不把 provider、run aggregation 或 durable memory 的别的结论揉进来。",
        "",
        "## Harness Regression",
        f"- 固定 regression 任务数：{harness['summary']['total_tasks']}",
        f"- pass_rate：{harness['summary']['pass_rate']:.2%}",
        f"- within_budget_rate：{harness['summary']['within_budget_rate']:.2%}",
        f"- verifier_pass_rate：{harness['summary']['verifier_pass_rate']:.2%}",
        "",
        "## Context Ablation",
        f"- 配置数：{context['config_count']}",
        f"- avg_full_prompt_chars：{context['summary']['avg_full_prompt_chars']:.2f}",
        f"- avg_raw_prompt_chars：{context['summary']['avg_raw_prompt_chars']:.2f}",
        f"- avg_prompt_compression_ratio：{context['summary']['avg_prompt_compression_ratio']:.2%}",
        f"- max_prompt_compression_ratio：{context['summary']['max_prompt_compression_ratio']:.2%}",
        f"- current_request_preserved_rate：{context['summary']['current_request_preserved_rate']:.2%}",
        "",
        "## Working Memory Ablation",
        f"- memory_on repeated_reads：{memory['variants']['memory_on']['repeated_reads']}",
        f"- memory_off repeated_reads：{memory['variants']['memory_off']['repeated_reads']}",
        f"- memory_on avg_tool_steps：{memory['variants']['memory_on']['avg_tool_steps']:.2f}",
        f"- memory_on correct_rate：{memory['variants']['memory_on']['correct_rate']:.2%}",
        f"- memory_hit_rate：{memory['variants']['memory_on']['memory_hit_rate']:.2%}",
        "",
        "## Recovery / Resume Ablation",
        f"- resume_success_rate：{enabled_recovery['resume_success_rate']:.2%}",
        f"- stale_reanchor_rate：{enabled_recovery['stale_reanchor_rate']:.2%}",
        f"- workspace_drift_detection_rate：{enabled_recovery['workspace_drift_detection_rate']:.2%}",
        f"- resume_false_accept_rate：{enabled_recovery['resume_false_accept_rate']:.2%}",
        "",
        "## 可以安全写进简历的指标",
        "- avg_full_prompt_chars",
        "- avg_raw_prompt_chars",
        "- avg_prompt_compression_ratio",
        "- max_prompt_compression_ratio",
        "- repeated_reads",
        "- avg_tool_steps",
        "- correct_rate",
        "- resume_success_rate",
        "- workspace_drift_detection_rate",
        "- resume_false_accept_rate",
        "",
        "## 只适合放文档/面试展开的指标",
        "- current_request_preserved_rate",
        "- memory_hit_rate",
        "- stale_reanchor_rate",
        "- failure_category_counts",
        "",
        "## 口径边界",
        "- Harness regression 只证明 runtime 合同稳定，不证明 provider 上限。",
        "- Context、memory、recovery 这三层只证明模块收益，不和 provider benchmark 混写。",
    ]
    report_text = "\n".join(lines) + "\n"
    report_path = Path(report_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report_text, encoding="utf-8")
    return report_text
