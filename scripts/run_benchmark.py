#!/usr/bin/env python3
"""用 FakeModel 离线执行固定任务，并保留每次运行的验收工件。"""

import argparse
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from page.evaluation.evaluator import DEFAULT_BENCHMARK_PATH, run_fixed_benchmark  # noqa: E402

ARTIFACTS_ROOT = ROOT / "artifacts"


def build_arg_parser():
    parser = argparse.ArgumentParser(description="Run the fixed Page benchmark offline with FakeModel.")
    parser.add_argument("--task", action="append", help="Task id to run. Repeat to select multiple tasks.")
    parser.add_argument("--repetitions", type=int, default=1, help="Runs per task.")
    parser.add_argument("--output", type=Path, help="Override the path of the benchmark summary JSON.")
    return parser


def main(argv=None):
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    if args.repetitions < 1:
        parser.error("--repetitions must be at least 1")

    # 每次分配独立工作区，避免评测器替换同名的任务副本和 Trace。
    ARTIFACTS_ROOT.mkdir(parents=True, exist_ok=True)
    run_root = Path(tempfile.mkdtemp(prefix="benchmark-", dir=ARTIFACTS_ROOT))
    output = args.output or run_root / "benchmark.json"
    payload = run_fixed_benchmark(
        benchmark_path=ROOT / DEFAULT_BENCHMARK_PATH,
        artifact_path=output,
        workspace_root=run_root / "workspaces",
        task_ids=args.task,
        repetitions=args.repetitions,
    )
    summary = payload["summary"]
    print(f"Passed {summary['passed']}/{summary['total_tasks']} runs")
    print(f"Benchmark report: {output.resolve()}")
    print(f"Workspaces: {run_root / 'workspaces'}")
    return int(bool(summary["failed"]))


if __name__ == "__main__":
    raise SystemExit(main())
