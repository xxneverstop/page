from pathlib import Path

import page
import page as page_pkg
from page import (
    FakeModelClient,
    OllamaModelClient,
    Page,
    SessionStore,
    WorkspaceContext,
    build_agent,
    build_arg_parser,
    build_welcome,
    main,
)


def test_public_api_exports_current_names_only():
    assert Page is not None
    assert SessionStore is not None
    assert WorkspaceContext is not None
    assert callable(build_agent)
    assert callable(build_arg_parser)
    assert callable(build_welcome)
    assert callable(main)
    assert not hasattr(page, "MiniAgent")
    assert page.__all__ == [
        "AnthropicCompatibleModelClient",
        "FakeModelClient",
        "Page",
        "build_agent",
        "build_arg_parser",
        "build_welcome",
        "main",
        "OllamaModelClient",
        "OpenAICompatibleModelClient",
        "SessionStore",
        "WorkspaceContext",
    ]


def test_build_agent_returns_page(tmp_path):
    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
    args = build_arg_parser().parse_args(["--cwd", str(tmp_path), "--approval", "auto"])

    agent = build_agent(args)

    assert isinstance(agent, Page)


def test_lightweight_package_split_uses_package_paths_without_legacy_shims():
    from page.core.context.memory import LayeredMemory
    from page.core.providers.clients import FakeModelClient as ProviderFakeModelClient
    from page.evaluation.evaluator import BenchmarkEvaluator
    from page.evaluation.metrics import run_context_ablation_v2

    assert BenchmarkEvaluator is not None
    assert LayeredMemory is not None
    assert ProviderFakeModelClient is not None
    assert callable(run_context_ablation_v2)
    package_root = Path(page_pkg.__file__).parent
    # Keep implementations in subpackages so flat compatibility modules do not return.
    assert {path.name for path in package_root.glob("*.py")} == {
        "__init__.py", "__main__.py", "cli.py", "config.py",
    }
    for legacy_package in ("features", "providers"):
        assert not (package_root / legacy_package).exists()


def test_packaging_discovers_page_subpackages():
    pyproject_text = Path("pyproject.toml").read_text(encoding="utf-8")

    assert "[tool.setuptools.packages.find]" in pyproject_text
    assert 'include = ["page*"]' in pyproject_text


def test_public_api_exports_resolve_through_package_path():
    assert callable(build_welcome)
    assert FakeModelClient is not None
    assert Page is not None
    assert OllamaModelClient is not None
    assert SessionStore is not None
    assert WorkspaceContext is not None
    assert Path(page_pkg.__file__).as_posix().endswith("/page/__init__.py")


def test_readme_links_current_entrypoints():
    root = Path(__file__).resolve().parents[2]
    readme = (root / "README.md").read_text(encoding="utf-8")

    # 两个标题给归档文档保留入口。实现和运行路径以当前项目文件为准。
    for heading in ("核心流程", "会话恢复与验证"):
        assert f"## {heading}\n" in readme
    for entrypoint in ("page/core/agent_loop.py", "viewer/server.py", "scripts/run_benchmark.py"):
        assert entrypoint in readme
        assert (root / entrypoint).is_file()


def test_package_import_surface_includes_cli_entrypoints():
    assert callable(page_pkg.main)
    assert callable(page_pkg.build_agent)
    assert callable(page_pkg.build_arg_parser)
