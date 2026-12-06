"""新任务 checkout_discount_testfix 的验收脚本自检。

验证三件事，证明验收脚本本身是对的，不是永远通过：
- 带 bug 的种子：测试失败，验收脚本退出码非零；
- 修好的版本：测试通过，验收脚本退出码为零；
- 假模型按剧本走完：任务通过，且改后的文件测试通过。
"""

import shutil
import subprocess
import sys
from pathlib import Path

from page.evaluation.evaluator import BenchmarkEvaluator, _run_verifier, load_benchmark

FIXTURE = Path("tests/fixtures/bench_repo_testfix")
TASK_ID = "checkout_discount_testfix"
FIXED_RETURN = (
    "    discount = subtotal * Decimal(str(discount_percent)) / Decimal(100)\n"
    "    return subtotal - discount\n"
)


def _task():
    return next(task for task in load_benchmark(Path("benchmarks/coding_tasks.json"))["tasks"] if task["id"] == TASK_ID)


def test_seed_fails_before_the_fix(tmp_path):
    # 在副本里执行已知会失败的测试，避免把 unittest 的字节码写入种子。
    copy = tmp_path / "repo"
    shutil.copytree(FIXTURE, copy)
    result = _run_verifier(_task()["verifier"], cwd=copy)

    assert result.returncode != 0
    assert "FAILED (failures=2)" in result.stderr


def test_verifier_passes_after_the_reference_fix(tmp_path):
    # 在副本上套用参考修法，验收脚本必须通过。副本不会写回种子目录。
    copy = tmp_path / "repo"
    shutil.copytree(FIXTURE, copy)
    checkout = copy / "checkout.py"
    checkout.write_text(checkout.read_text(encoding="utf-8").replace(
        "    return subtotal - Decimal(str(discount_percent))\n", FIXED_RETURN
    ), encoding="utf-8")

    assert _run_verifier(_task()["verifier"], cwd=copy).returncode == 0


def test_scripted_run_passes_the_task_and_leaves_tests_green(tmp_path):
    # 假模型按剧本改文件、跑测试：任务判定通过，且评测副本里的测试真的通过。
    evaluator = BenchmarkEvaluator(
        benchmark_path="benchmarks/coding_tasks.json",
        artifact_path=tmp_path / "artifact.json",
        workspace_root=tmp_path / "workspaces",
        task_ids=[TASK_ID],
        max_total_runs=1,
    )
    artifact = evaluator.run()

    row = artifact["rows"][0]
    fixture_copy = (tmp_path / "workspaces" / row["fixture_copy_relpath"]).resolve()
    assert row["passed"] is True
    assert row["stop_reason"] == "final_answer_returned"
    assert _run_verifier(_task()["verifier"], cwd=fixture_copy).returncode == 0
    # 程序输出里有中文（"元"）。显式指定 UTF-8，否则 Windows 用 GBK 解码会在后台线程报错。
    run_program = subprocess.run(
        [sys.executable, "checkout.py"],
        cwd=fixture_copy,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    assert run_program.returncode == 0
    assert "180.00" in run_program.stdout
