# S1 收尾 — 完整改动（第 0 到 4 步）

本次从 `master` 的 `d097b5fd1f17897deba28972f5aa2bcd111acac7` 开始执行。9 个实现文件按该提交与执行后的工作区比较。计划文件按执行前后的工作区内容比较，保留开始执行时已经存在的修改。

实施结果与验证见 [Build Log](2026-12-05-01-s1-real-model-closeout.md)。第 5 到 7 步等待联网计费确认。

以下 diff 使用零行上下文，逐项列出实际增加和删除的行。实施记录与本清单是本地审阅产物。

## [page/evaluation/evaluator.py](../../page/evaluation/evaluator.py)（修改）

登记新题，传递原生协议和详细采集配置，排除夹具字节码。

````diff
diff --git a/page/evaluation/evaluator.py b/page/evaluation/evaluator.py
index e09e6a8..e9ef040 100644
--- a/page/evaluation/evaluator.py
+++ b/page/evaluation/evaluator.py
@@ -47,0 +48 @@ TASK_FIXTURE_ARTIFACTS = {
+    "bench_repo_testfix": "checkout.py",
@@ -106,0 +108,5 @@ SCRIPTED_MODEL_OUTPUTS = {
+    "checkout_discount_testfix": [
+        '<tool name="patch_file" path="checkout.py"><old_text>    return subtotal - Decimal(str(discount_percent))</old_text><new_text>    discount = subtotal * Decimal(str(discount_percent)) / Decimal(100)\n    return subtotal - discount</new_text></tool>',
+        '<tool>{"name":"run_shell","args":{"command":"python -m unittest -q test_checkout","timeout":60}}</tool>',
+        "<final>Fixed. All three tests pass.</final>",
+    ],
@@ -192 +198,5 @@ def _fixture_snapshot_id(fixture_paths):
-        for path in sorted((item for item in fixture_path.rglob("*") if item.is_file()), key=lambda item: str(item.relative_to(fixture_path))):
+        for path in sorted(fixture_path.rglob("*"), key=lambda item: str(item.relative_to(fixture_path))):
+            relative = path.relative_to(fixture_path)
+            # Pytest imports the checkout fixture during collection and may leave bytecode.
+            if "__pycache__" in relative.parts or not path.is_file():
+                continue
@@ -195 +205 @@ def _fixture_snapshot_id(fixture_paths):
-            sha.update(str(path.relative_to(fixture_path)).encode("utf-8"))
+            sha.update(str(relative).encode("utf-8"))
@@ -429 +439 @@ class BenchmarkEvaluator:
-        tool_protocol="text",
+        tool_protocol="native",
@@ -431,0 +442 @@ class BenchmarkEvaluator:
+        trace_detail=False,
@@ -447,0 +459,2 @@ class BenchmarkEvaluator:
+        # Full trace payloads carry task context, so detail is opt-in.
+        self.trace_detail = bool(trace_detail)
@@ -501,0 +515 @@ class BenchmarkEvaluator:
+                "trace_detail": self.trace_detail,
@@ -529 +543 @@ class BenchmarkEvaluator:
-        shutil.copytree(fixture_source, fixture_copy_root)
+        shutil.copytree(fixture_source, fixture_copy_root, ignore=shutil.ignore_patterns("__pycache__"))
@@ -550,0 +565 @@ class BenchmarkEvaluator:
+            trace_detail=self.trace_detail,
@@ -702 +717 @@ def run_fixed_benchmark(
-    tool_protocol="text",
+    tool_protocol="native",
@@ -704,0 +720 @@ def run_fixed_benchmark(
+    trace_detail=False,
@@ -719,0 +736 @@ def run_fixed_benchmark(
+        trace_detail=trace_detail,
````

## [page/evaluation/provider_experiments.py](../../page/evaluation/provider_experiments.py)（修改）

将协议、详细采集和运行上限传给固定评测。

````diff
diff --git a/page/evaluation/provider_experiments.py b/page/evaluation/provider_experiments.py
index 7d72553..e8e9b61 100644
--- a/page/evaluation/provider_experiments.py
+++ b/page/evaluation/provider_experiments.py
@@ -10,0 +11,3 @@ from .evaluator import run_fixed_benchmark
+# The default cap fits one pass over the fixed benchmark.
+DEFAULT_MAX_TOTAL_RUNS = 13
+
@@ -141,2 +144,3 @@ def run_provider_experiments(
-    tool_protocol="text",
-    max_total_runs=12,
+    tool_protocol="native",
+    max_total_runs=DEFAULT_MAX_TOTAL_RUNS,
+    trace_detail=False,
@@ -190,0 +195 @@ def run_provider_experiments(
+                trace_detail=trace_detail,
@@ -215,0 +221 @@ def run_provider_experiments(
+            "trace_detail": bool(trace_detail),
````

## [scripts/run_provider_experiments.py](../../scripts/run_provider_experiments.py)（修改）

调整命令行默认值并提供详细采集开关。

````diff
diff --git a/scripts/run_provider_experiments.py b/scripts/run_provider_experiments.py
index 6987b16..d8492df 100644
--- a/scripts/run_provider_experiments.py
+++ b/scripts/run_provider_experiments.py
@@ -11 +11,4 @@ if str(ROOT) not in sys.path:
-from page.evaluation.provider_experiments import run_provider_experiments  # noqa: E402
+from page.evaluation.provider_experiments import (
+    DEFAULT_MAX_TOTAL_RUNS,
+    run_provider_experiments,
+)
@@ -20 +23 @@ def build_arg_parser():
-    parser.add_argument("--max-new-tokens", type=int, default=64, help="Max output tokens per provider run.")
+    parser.add_argument("--max-new-tokens", type=int, default=1024, help="Max output tokens per provider run.")
@@ -24,2 +27,8 @@ def build_arg_parser():
-    parser.add_argument("--tool-protocol", choices=("text", "native"), default="text")
-    parser.add_argument("--max-total-runs", type=int, default=12, help="Hard cap across all providers.")
+    parser.add_argument("--tool-protocol", choices=("text", "native"), default="native")
+    parser.add_argument(
+        "--trace-detail", action="store_true",
+        help="Record full prompts, model bodies and tool results in the trace.",
+    )
+    parser.add_argument(
+        "--max-total-runs", type=int, default=DEFAULT_MAX_TOTAL_RUNS, help="Hard cap across all providers.",
+    )
@@ -39,0 +49 @@ def main(argv=None):
+        trace_detail=args.trace_detail,
````

## [benchmarks/coding_tasks.json](../../benchmarks/coding_tasks.json)（修改）

加入订单折扣修复题及其验收命令。

````diff
diff --git a/benchmarks/coding_tasks.json b/benchmarks/coding_tasks.json
index ec929bd..a96f1e7 100644
--- a/benchmarks/coding_tasks.json
+++ b/benchmarks/coding_tasks.json
@@ -145,0 +146,10 @@
+    },
+    {
+      "id": "checkout_discount_testfix",
+      "prompt": "checkout.py calculates the order total incorrectly: it subtracts the discount amount instead of applying the discount as a percentage. Read README.md for the rule, fix checkout.py only, then run the tests with: python -m unittest -q test_checkout. All three tests must pass before you answer.",
+      "fixture_repo": "tests/fixtures/bench_repo_testfix",
+      "allowed_tools": ["read_file", "patch_file", "run_shell"],
+      "step_budget": 8,
+      "expected_artifact": "checkout.py applies the discount as a percentage and all three unit tests pass",
+      "verifier": "python3 -c \"import test_checkout, unittest; suite = unittest.defaultTestLoader.loadTestsFromModule(test_checkout); result = unittest.TextTestRunner(verbosity=0).run(suite); assert result.wasSuccessful(), 'checkout tests must pass'\"",
+      "category": "bugfix"
````

## [tests/fixtures/bench_repo_testfix/checkout.py](../../tests/fixtures/bench_repo_testfix/checkout.py)（新增）

保存带折扣计算缺陷的题目种子。

````diff
diff --git a/tests/fixtures/bench_repo_testfix/checkout.py b/tests/fixtures/bench_repo_testfix/checkout.py
new file mode 100644
--- /dev/null
+++ b/tests/fixtures/bench_repo_testfix/checkout.py
@@ -0,0 +1,11 @@
+from decimal import Decimal
+
+
+def calculate_total(unit_price, quantity, discount_percent):
+    subtotal = Decimal(str(unit_price)) * quantity
+    return subtotal - Decimal(str(discount_percent))
+
+
+if __name__ == "__main__":
+    total = calculate_total("100.00", 2, 10)
+    print(f"订单总额: {total:.2f} 元")
````

## [tests/fixtures/bench_repo_testfix/test_checkout.py](../../tests/fixtures/bench_repo_testfix/test_checkout.py)（新增）

提供题内的三个 unittest 用例。

````diff
diff --git a/tests/fixtures/bench_repo_testfix/test_checkout.py b/tests/fixtures/bench_repo_testfix/test_checkout.py
new file mode 100644
--- /dev/null
+++ b/tests/fixtures/bench_repo_testfix/test_checkout.py
@@ -0,0 +1,22 @@
+import unittest
+from decimal import Decimal
+
+from checkout import calculate_total
+
+# The benchmark runs this deliberately red seed with unittest.
+__test__ = False
+
+
+class CheckoutTests(unittest.TestCase):
+    def test_ten_percent_discount(self):
+        self.assertEqual(calculate_total("100.00", 2, 10), Decimal("180.00"))
+
+    def test_no_discount(self):
+        self.assertEqual(calculate_total("100.00", 1, 0), Decimal("100.00"))
+
+    def test_fifty_percent_discount(self):
+        self.assertEqual(calculate_total("49.90", 2, 50), Decimal("49.90"))
+
+
+if __name__ == "__main__":
+    unittest.main()
````

## [tests/fixtures/bench_repo_testfix/README.md](../../tests/fixtures/bench_repo_testfix/README.md)（新增）

说明折扣计算规则和人工复验方法。

````diff
diff --git a/tests/fixtures/bench_repo_testfix/README.md b/tests/fixtures/bench_repo_testfix/README.md
new file mode 100644
--- /dev/null
+++ b/tests/fixtures/bench_repo_testfix/README.md
@@ -0,0 +1,25 @@
+# 修复订单折扣计算
+
+`checkout.py` 用来计算订单总额，但现在算错了。
+
+计算规则：
+
+- `unit_price`：商品单价；
+- `quantity`：购买数量；
+- `discount_percent`：折扣百分比。例如 `10` 表示打九折，也就是少收 10%，不是直接减 10 元。
+
+当单价为 100 元、数量为 2、优惠 10% 时，正确结果应该是：
+
+```text
+订单总额: 180.00 元
+```
+
+当前程序输出 `190.00 元`。请只修改 `checkout.py`。
+
+`test_checkout.py` 里有三个测试，现在有两个失败。修完后运行：
+
+```text
+python -m unittest -q test_checkout
+```
+
+三个测试全部通过，并且 `python checkout.py` 输出 `180.00 元`，才算修好。
````

## [tests/regression/test_evaluator.py](../../tests/regression/test_evaluator.py)（修改）

校验增加后的类别分布和 13 道题的汇总。

````diff
diff --git a/tests/regression/test_evaluator.py b/tests/regression/test_evaluator.py
index b11678c..120f3b5 100644
--- a/tests/regression/test_evaluator.py
+++ b/tests/regression/test_evaluator.py
@@ -21 +21 @@ def test_load_benchmark_validates_fixed_schema():
-    assert len(benchmark["tasks"]) == 12
+    assert len(benchmark["tasks"]) == 13
@@ -27,0 +28 @@ def test_load_benchmark_validates_fixed_schema():
+        "bugfix": 1,
@@ -97,2 +98,2 @@ def test_run_fixed_benchmark_reports_metadata_and_success_definition(tmp_path):
-        "total_tasks": 12,
-        "passed": 12,
+        "total_tasks": 13,
+        "passed": 13,
@@ -101,2 +102,2 @@ def test_run_fixed_benchmark_reports_metadata_and_success_definition(tmp_path):
-        "within_budget": 12,
-        "verifier_passes": 12,
+        "within_budget": 13,
+        "verifier_passes": 13,
@@ -181 +182 @@ def test_run_harness_regression_v2_writes_named_artifact(tmp_path):
-    assert artifact["summary"]["total_tasks"] == 12
+    assert artifact["summary"]["total_tasks"] == 13
````

## [tests/regression/test_testfix_task.py](../../tests/regression/test_testfix_task.py)（新增）

自检起始种子、参考修法及 FakeModel 实跑。

````diff
diff --git a/tests/regression/test_testfix_task.py b/tests/regression/test_testfix_task.py
new file mode 100644
--- /dev/null
+++ b/tests/regression/test_testfix_task.py
@@ -0,0 +1,76 @@
+"""新任务 checkout_discount_testfix 的验收脚本自检。
+
+验证三件事，证明验收脚本本身是对的，不是永远通过：
+- 带 bug 的种子：测试失败，验收脚本退出码非零；
+- 修好的版本：测试通过，验收脚本退出码为零；
+- 假模型按剧本走完：任务通过，且改后的文件测试通过。
+"""
+
+import shutil
+import subprocess
+import sys
+from pathlib import Path
+
+from page.evaluation.evaluator import BenchmarkEvaluator, _run_verifier, load_benchmark
+
+FIXTURE = Path("tests/fixtures/bench_repo_testfix")
+TASK_ID = "checkout_discount_testfix"
+FIXED_RETURN = (
+    "    discount = subtotal * Decimal(str(discount_percent)) / Decimal(100)\n"
+    "    return subtotal - discount\n"
+)
+
+
+def _task():
+    return next(task for task in load_benchmark(Path("benchmarks/coding_tasks.json"))["tasks"] if task["id"] == TASK_ID)
+
+
+def test_seed_fails_before_the_fix(tmp_path):
+    # 在副本里执行已知会失败的测试，避免把 unittest 的字节码写入种子。
+    copy = tmp_path / "repo"
+    shutil.copytree(FIXTURE, copy)
+    result = _run_verifier(_task()["verifier"], cwd=copy)
+
+    assert result.returncode != 0
+    assert "FAILED (failures=2)" in result.stderr
+
+
+def test_verifier_passes_after_the_reference_fix(tmp_path):
+    # 在副本上套用参考修法，验收脚本必须通过。副本不会写回种子目录。
+    copy = tmp_path / "repo"
+    shutil.copytree(FIXTURE, copy)
+    checkout = copy / "checkout.py"
+    checkout.write_text(checkout.read_text(encoding="utf-8").replace(
+        "    return subtotal - Decimal(str(discount_percent))\n", FIXED_RETURN
+    ), encoding="utf-8")
+
+    assert _run_verifier(_task()["verifier"], cwd=copy).returncode == 0
+
+
+def test_scripted_run_passes_the_task_and_leaves_tests_green(tmp_path):
+    # 假模型按剧本改文件、跑测试：任务判定通过，且评测副本里的测试真的通过。
+    evaluator = BenchmarkEvaluator(
+        benchmark_path="benchmarks/coding_tasks.json",
+        artifact_path=tmp_path / "artifact.json",
+        workspace_root=tmp_path / "workspaces",
+        task_ids=[TASK_ID],
+        max_total_runs=1,
+    )
+    artifact = evaluator.run()
+
+    row = artifact["rows"][0]
+    fixture_copy = (tmp_path / "workspaces" / row["fixture_copy_relpath"]).resolve()
+    assert row["passed"] is True
+    assert row["stop_reason"] == "final_answer_returned"
+    assert _run_verifier(_task()["verifier"], cwd=fixture_copy).returncode == 0
+    # 程序输出里有中文（"元"）。显式指定 UTF-8，否则 Windows 用 GBK 解码会在后台线程报错。
+    run_program = subprocess.run(
+        [sys.executable, "checkout.py"],
+        cwd=fixture_copy,
+        capture_output=True,
+        encoding="utf-8",
+        errors="replace",
+        check=False,
+    )
+    assert run_program.returncode == 0
+    assert "180.00" in run_program.stdout
````

## [docs/plans/2026-12-05-01-s1-real-model-closeout.md](../plans/2026-12-05-01-s1-real-model-closeout.md)（状态更新）

标记离线步骤完成和第 5 步的确认条件。

````diff
--- a/docs/plans/2026-12-05-01-s1-real-model-closeout.md
+++ b/docs/plans/2026-12-05-01-s1-real-model-closeout.md
@@ -4 +4 @@
-status: draft
+status: partial
@@ -12 +12 @@
-> 状态：待人工审查。**生成本文档不会自动修改代码。**
+> **状态** 部分完成。第 0 到 4 步已通过离线验证。第 5 步等待联网计费确认。 [实施记录](../build-logs/2026-12-05-01-s1-real-model-closeout.md)
````

## [docs/build-logs/2026-12-05-01-s1-real-model-closeout.md](2026-12-05-01-s1-real-model-closeout.md)（新增）

记录本次验收数据、执行偏差、资源状态和待完成的步骤。以上链接是该文档的全文。
