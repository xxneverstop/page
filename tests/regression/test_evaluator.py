import json
import subprocess
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from page import WorkspaceContext
from page.evaluation.evaluator import (
    BenchmarkEvaluator,
    load_benchmark,
    run_fixed_benchmark,
    run_harness_regression_v2,
    summarize_rows,
)


def test_load_benchmark_validates_fixed_schema():
    benchmark = load_benchmark(Path("benchmarks/coding_tasks.json"))

    assert benchmark["schema_version"] == 1
    assert len(benchmark["tasks"]) == 13
    assert Counter(task["category"] for task in benchmark["tasks"]) == {
        "documentation": 2,
        "text-edit": 2,
        "tool-boundary": 3,
        "recovery": 3,
        "durable-contract": 2,
        "bugfix": 1,
    }
    for task in benchmark["tasks"]:
        assert {"id", "prompt", "fixture_repo", "allowed_tools", "step_budget", "expected_artifact", "verifier", "category"} <= set(task)
        assert isinstance(task["allowed_tools"], list)
        assert task["step_budget"] > 0


def test_load_benchmark_rejects_missing_required_task_fields(tmp_path):
    benchmark_path = tmp_path / "bad-benchmark.json"
    benchmark_path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "tasks": [
                    {
                        "id": "broken",
                        "prompt": "Missing required task keys.",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="required"):
        load_benchmark(benchmark_path)


def test_run_fixed_benchmark_uses_fresh_fixture_copy_and_fresh_run_directory(tmp_path):
    artifact_path = tmp_path / "benchmark-v1.json"
    evaluator = BenchmarkEvaluator(
        benchmark_path=Path("benchmarks/coding_tasks.json"),
        artifact_path=artifact_path,
        workspace_root=tmp_path / "workspaces",
    )

    original_fixture = Path("tests/fixtures/bench_repo_patch/sample.txt").read_text(encoding="utf-8")
    artifact = evaluator.run()

    row = next(item for item in artifact["rows"] if item["id"] == "sample_beta_locked")
    copied_fixture = (tmp_path / "workspaces" / row["fixture_copy_relpath"]).resolve()
    run_dir = (tmp_path / "workspaces" / row["run_dir_relpath"]).resolve()

    assert artifact_path.exists()
    assert copied_fixture.exists()
    assert run_dir.exists()
    assert not row["fixture_copy_relpath"].startswith("/")
    assert not row["run_dir_relpath"].startswith("/")
    assert row["initial_history_empty"] is True
    assert row["initial_memory_empty"] is True
    assert row["initial_task_summary_empty"] is True
    assert Path("tests/fixtures/bench_repo_patch/sample.txt").read_text(encoding="utf-8") == original_fixture
    assert "beta-locked" in (copied_fixture / "sample.txt").read_text(encoding="utf-8")


def test_run_fixed_benchmark_reports_metadata_and_success_definition(tmp_path):
    artifact_path = tmp_path / "benchmark-v1.json"
    artifact = run_fixed_benchmark(
        benchmark_path=Path("benchmarks/coding_tasks.json"),
        artifact_path=artifact_path,
        workspace_root=tmp_path / "workspaces",
    )

    assert artifact_path.exists()
    persisted = json.loads(artifact_path.read_text(encoding="utf-8"))
    assert persisted == artifact

    assert artifact["schema_version"] == 1
    assert artifact["summary"] == {
        "total_tasks": 13,
        "passed": 13,
        "failed": 0,
        "pass_rate": 1.0,
        "within_budget": 13,
        "verifier_passes": 13,
        "within_budget_rate": 1.0,
        "verifier_pass_rate": 1.0,
        "failure_category_counts": {},
    }
    assert artifact["failure_category_counts"] == {}

    reproducibility = artifact["reproducibility"]
    assert reproducibility["model_name"] == "FakeModelClient"
    assert reproducibility["model_version"] == "scripted-deterministic"
    assert reproducibility["fixture_snapshot_id"].startswith("sha256:")
    assert reproducibility["decoding"] == {
        "temperature": 0.0,
        "top_p": 1.0,
        "max_new_tokens": 64,
    }
    assert reproducibility["timezone"] == "Asia/Shanghai"
    assert isinstance(reproducibility["locale"], str)
    assert reproducibility["locale"]

    # 大多数任务以“给出最终回答”结束。声明了 allowed_stop_reasons 的任务
    # （验证“环境不一致就停下”的那个）可以停在别的原因上。
    allowed_by_task = {
        task["id"]: set(task.get("allowed_stop_reasons") or ()) | {"final_answer_returned"}
        for task in load_benchmark(Path("benchmarks/coding_tasks.json"))["tasks"]
    }
    for row in artifact["rows"]:
        assert not row["fixture_copy_relpath"].startswith("/")
        assert not row["run_dir_relpath"].startswith("/")
        assert not row["task_state_relpath"].startswith("/")
        assert not row["report_relpath"].startswith("/")
        assert row["status"] == "pass"
        assert row["passed"] is True
        assert row["within_budget"] is True
        assert row["verifier_passed"] is True
        assert row["expected_artifact_exists"] is True
        assert row["non_failure_stop_reason"] is True
        assert row["stop_reason"] in allowed_by_task[row["id"]]

    # 固定基准里只有“环境不一致”这一个任务会停下，其余都给出最终回答。
    stopped_rows = [row for row in artifact["rows"] if row["stop_reason"] != "final_answer_returned"]
    assert [row["id"] for row in stopped_rows] == ["workspace_mismatch_resume"]
    assert stopped_rows[0]["stop_reason"] == "runtime_identity_mismatch"
    assert stopped_rows[0]["model_requests"] == 0


def test_run_fixed_benchmark_covers_recovery_and_durable_contract_rows(tmp_path):
    artifact = run_fixed_benchmark(
        benchmark_path=Path("benchmarks/coding_tasks.json"),
        artifact_path=tmp_path / "benchmark-v1.json",
        workspace_root=tmp_path / "workspaces",
    )

    context_row = next(item for item in artifact["rows"] if item["id"] == "context_reduction_checkpoint")
    durable_row = next(item for item in artifact["rows"] if item["id"] == "durable_promotion_reject")

    trace_path = (tmp_path / "workspaces" / context_row["run_dir_relpath"] / "trace.jsonl").resolve()
    trace_events = [json.loads(line) for line in trace_path.read_text(encoding="utf-8").splitlines()]

    assert any(
        event.get("event") == "checkpoint_created" and event.get("trigger") == "context_reduction"
        for event in trace_events
    )
    assert durable_row["report"]["durable_rejections"] == [
        "dependency-facts:secret_shaped",
        "key-decisions:transient_task_state",
    ]


def test_run_harness_regression_v2_writes_named_artifact(tmp_path):
    artifact_path = tmp_path / "artifacts" / "harness-regression-v2.json"

    artifact = run_harness_regression_v2(
        benchmark_path=Path("benchmarks/coding_tasks.json"),
        artifact_path=artifact_path,
        workspace_root=tmp_path / "workspaces",
    )

    assert artifact_path.exists()
    assert artifact["summary"]["total_tasks"] == 13
    assert artifact["summary"]["pass_rate"] == 1.0
    assert artifact["summary"]["within_budget_rate"] == 1.0
    assert artifact["summary"]["verifier_pass_rate"] == 1.0


def test_run_task_anchors_paths_to_fixture_copy_even_inside_repo_workspace():
    # Exercise path resolution inside the checkout and clean up the fixture even on failure.
    with TemporaryDirectory(dir=Path.cwd(), suffix=".tmp") as scratch:
        workspace_root = Path(scratch)
        evaluator = BenchmarkEvaluator(
            benchmark_path=Path("benchmarks/coding_tasks.json"),
            artifact_path=workspace_root / "benchmark.json",
            workspace_root=workspace_root,
        )

        task = next(item for item in evaluator.load()["tasks"] if item["id"] == "readme_intro_locked")
        row = evaluator.run_task(task)

        assert row["status"] == "pass"
        readme_path = workspace_root / row["fixture_copy_relpath"] / "README.md"
        assert "This fixture is a locked benchmark workspace." in readme_path.read_text(encoding="utf-8")


def test_recovery_benchmark_keeps_fixture_context_inside_a_git_repository(tmp_path, monkeypatch):
    # fixture 使用本地配置，隔离宿主为当前仓库传入的 Git 配置。
    monkeypatch.delenv("GIT_CONFIG_COUNT", raising=False)
    parent = tmp_path / "parent"
    parent.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=parent, check=True)
    subprocess.run(
        [
            "git", "-c", "user.name=Page Test", "-c", "user.email=test@example.test",
            "-c", "commit.gpgsign=false", "commit", "--allow-empty", "-qm", "parent-only commit",
        ],
        cwd=parent,
        check=True,
    )
    (parent / "README.md").write_text("parent-only project instructions\n", encoding="utf-8")
    actual_repo = WorkspaceContext.build(parent, repo_root_override=parent)
    assert actual_repo.recent_commits[0].endswith("parent-only commit")
    workspace_root = parent / "artifacts"
    result = run_fixed_benchmark(
        artifact_path=workspace_root / "benchmark.json",
        workspace_root=workspace_root / "workspaces",
        task_ids=["freshness_reanchor_resume"],
    )

    assert result["summary"]["passed"] == 1
    row = result["rows"][0]
    assert row["stop_reason"] == "final_answer_returned"
    assert row["model_requests"] == 1
    prompt_metadata = row["report"]["prompt_metadata"]
    assert prompt_metadata["workspace_changed"] is False
    assert prompt_metadata["recent_commits"] == 0
    assert prompt_metadata["workspace_docs"] == 0


def test_summarize_rows_counts_failure_categories():
    summary = summarize_rows(
        [
            {
                "status": "pass",
                "within_budget": True,
                "verifier_passed": True,
                "expected_artifact_exists": True,
                "non_failure_stop_reason": True,
            },
            {
                "status": "fail",
                "within_budget": False,
                "verifier_passed": False,
                "expected_artifact_exists": False,
                "non_failure_stop_reason": False,
                "failure_category": "verifier_failed",
            },
            {
                "status": "fail",
                "within_budget": False,
                "verifier_passed": True,
                "expected_artifact_exists": True,
                "non_failure_stop_reason": False,
                "failure_category": "budget_exceeded",
            },
        ]
    )

    assert summary["total_tasks"] == 3
    assert summary["passed"] == 1
    assert summary["failed"] == 2
    assert summary["pass_rate"] == pytest.approx(1 / 3)
    assert summary["within_budget"] == 1
    assert summary["verifier_passes"] == 2
    assert summary["failure_category_counts"] == {
        "budget_exceeded": 1,
        "verifier_failed": 1,
    }
