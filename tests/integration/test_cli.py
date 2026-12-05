import os
import subprocess
import sys
from unittest.mock import patch

import page as page_pkg
from page import FakeModelClient, Page, SessionStore, WorkspaceContext, build_welcome


def build_workspace(tmp_path):
    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
    return WorkspaceContext.build(tmp_path)


def build_agent(tmp_path, outputs, **kwargs):
    workspace = build_workspace(tmp_path)
    store = SessionStore(tmp_path / ".page" / "sessions")
    approval_policy = kwargs.pop("approval_policy", "auto")
    return Page(
        model_client=FakeModelClient(outputs),
        workspace=workspace,
        session_store=store,
        approval_policy=approval_policy,
        **kwargs,
    )


def test_welcome_screen_keeps_box_shape_for_long_paths(tmp_path):
    deep = tmp_path / "very" / "long" / "path" / "for" / "the" / "pico" / "agent" / "welcome" / "screen"
    deep.mkdir(parents=True)
    agent = build_agent(deep, [])

    welcome = build_welcome(agent, model="qwen3.5:4b", host="http://127.0.0.1:11434")
    lines = welcome.splitlines()

    assert len(lines) >= 5
    assert len({len(line) for line in lines}) == 1
    assert "..." in welcome
    assert "(  o o  )" in welcome
    assert "MINI-CODING-AGENT" not in welcome
    assert "MINI CODING AGENT" not in welcome
    assert "page" in welcome
    assert "local coding agent" in welcome
    assert "// READY" not in welcome
    assert "SLASH" not in welcome
    assert "READY      " not in welcome
    assert "commands: Commands:" not in welcome


def test_build_agent_uses_openai_provider_and_model_override(tmp_path):
    args = type(
        "Args",
        (),
        {
            "cwd": str(tmp_path),
            "provider": "openai",
            "model": "override-model",
            "base_url": None,
            "host": "http://127.0.0.1:11434",
            "ollama_timeout": 300,
            "temperature": 0.2,
            "top_p": 0.9,
            "resume": None,
            "approval": "ask",
            "secret_env_names": [],
            "max_steps": 6,
            "max_new_tokens": 512,
        },
    )()

    with patch.dict(
        os.environ,
        {
            "OPENAI_API_BASE": "https://www.right.codes/codex/v1",
            "OPENAI_API_KEY": "sk-test",
            "OPENAI_MODEL": "env-model",
        },
        clear=False,
    ):
        with patch(
            "page.cli.OllamaModelClient",
            side_effect=AssertionError("ollama client should not be used"),
        ), patch("page.cli.OpenAICompatibleModelClient") as mock_openai:
            fake_client = mock_openai.return_value
            agent = page_pkg.build_agent(args)

    mock_openai.assert_called_once()
    assert mock_openai.call_args.kwargs["model"] == "override-model"
    assert mock_openai.call_args.kwargs["base_url"] == "https://www.right.codes/codex/v1"
    assert mock_openai.call_args.kwargs["api_key"] == "sk-test"
    assert agent.model_client is fake_client


def test_build_agent_uses_right_codes_shared_key_for_openai_provider(tmp_path):
    args = type(
        "Args",
        (),
        {
            "cwd": str(tmp_path),
            "provider": "openai",
            "model": None,
            "base_url": None,
            "host": "http://127.0.0.1:11434",
            "ollama_timeout": 300,
            "openai_timeout": 300,
            "temperature": 0.2,
            "top_p": 0.9,
            "resume": None,
            "approval": "ask",
            "secret_env_names": [],
            "max_steps": 6,
            "max_new_tokens": 512,
        },
    )()

    with patch.dict(os.environ, {"PAGE_RIGHT_CODES_API_KEY": "sk-right-codes"}, clear=True):
        with patch(
            "page.cli.OllamaModelClient",
            side_effect=AssertionError("ollama client should not be used"),
        ), patch("page.cli.OpenAICompatibleModelClient") as mock_openai:
            fake_client = mock_openai.return_value
            agent = page_pkg.build_agent(args)

    mock_openai.assert_called_once()
    assert mock_openai.call_args.kwargs["api_key"] == "sk-right-codes"
    assert agent.model_client is fake_client


def test_build_arg_parser_leaves_provider_unset_for_runtime_resolution(tmp_path):
    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path)])

    assert args.provider is None


def test_build_arg_parser_accepts_anthropic_provider(tmp_path):
    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--provider", "anthropic"])

    assert args.provider == "anthropic"


def test_build_arg_parser_accepts_deepseek_provider(tmp_path):
    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--provider", "deepseek"])

    assert args.provider == "deepseek"


def test_build_agent_uses_project_env_provider_when_cli_omitted(tmp_path):
    (tmp_path / ".env").write_text(
        "\n".join(
            [
                "PAGE_PROVIDER=openai",
                "PAGE_OPENAI_API_BASE=https://www.right.codes/codex/v1",
                "PAGE_OPENAI_API_KEY=sk-project-openai",
                "PAGE_OPENAI_MODEL=gpt-5.4",
                "PAGE_DEEPSEEK_API_KEY=sk-project-deepseek",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path)])

    with patch.dict(os.environ, {}, clear=True):
        with patch(
            "page.cli.OllamaModelClient",
            side_effect=AssertionError("ollama client should not be used"),
        ), patch(
            "page.cli.AnthropicCompatibleModelClient",
            side_effect=AssertionError("deepseek client should not be used"),
        ), patch("page.cli.OpenAICompatibleModelClient") as mock_openai:
            fake_client = mock_openai.return_value
            agent = page_pkg.build_agent(args)

    mock_openai.assert_called_once()
    assert mock_openai.call_args.kwargs["model"] == "gpt-5.4"
    assert mock_openai.call_args.kwargs["base_url"] == "https://www.right.codes/codex/v1"
    assert mock_openai.call_args.kwargs["api_key"] == "sk-project-openai"
    assert agent.model_client is fake_client


def test_build_agent_prefers_cli_provider_over_project_env_provider(tmp_path):
    (tmp_path / ".env").write_text(
        "\n".join(
            [
                "PAGE_PROVIDER=openai",
                "PAGE_OPENAI_API_KEY=sk-project-openai",
                "PAGE_DEEPSEEK_API_BASE=https://api.deepseek.com/anthropic",
                "PAGE_DEEPSEEK_API_KEY=sk-project-deepseek",
                "PAGE_DEEPSEEK_MODEL=deepseek-v4-pro",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    args = page_pkg.build_arg_parser().parse_args(
        ["--cwd", str(tmp_path), "--provider", "deepseek"]
    )

    with patch.dict(os.environ, {}, clear=True):
        with patch(
            "page.cli.OllamaModelClient",
            side_effect=AssertionError("ollama client should not be used"),
        ), patch(
            "page.cli.OpenAICompatibleModelClient",
            side_effect=AssertionError("openai client should not be used"),
        ), patch("page.cli.AnthropicCompatibleModelClient") as mock_anthropic:
            fake_client = mock_anthropic.return_value
            agent = page_pkg.build_agent(args)

    mock_anthropic.assert_called_once()
    assert mock_anthropic.call_args.kwargs["model"] == "deepseek-v4-pro"
    assert mock_anthropic.call_args.kwargs["base_url"] == "https://api.deepseek.com/anthropic"
    assert mock_anthropic.call_args.kwargs["api_key"] == "sk-project-deepseek"
    assert agent.model_client is fake_client


def test_build_agent_uses_anthropic_provider_and_openai_key_fallback(tmp_path):
    args = type(
        "Args",
        (),
        {
            "cwd": str(tmp_path),
            "provider": "anthropic",
            "model": "claude-sonnet-4-5-20250929",
            "base_url": None,
            "host": "http://127.0.0.1:11434",
            "ollama_timeout": 300,
            "openai_timeout": 300,
            "temperature": 0.2,
            "top_p": 0.9,
            "resume": None,
            "approval": "ask",
            "secret_env_names": [],
            "max_steps": 6,
            "max_new_tokens": 512,
        },
    )()

    with patch.dict(
        os.environ,
        {
            "OPENAI_API_KEY": "sk-openai-fallback",
        },
        clear=True,
    ):
        with patch(
            "page.cli.OllamaModelClient",
            side_effect=AssertionError("ollama client should not be used"),
        ), patch(
            "page.cli.OpenAICompatibleModelClient",
            side_effect=AssertionError("openai client should not be used"),
        ), patch("page.cli.AnthropicCompatibleModelClient") as mock_anthropic:
            fake_client = mock_anthropic.return_value
            agent = page_pkg.build_agent(args)

    mock_anthropic.assert_called_once()
    assert mock_anthropic.call_args.kwargs["model"] == "claude-sonnet-4-5-20250929"
    assert mock_anthropic.call_args.kwargs["base_url"] == "https://www.right.codes/claude/v1"
    assert mock_anthropic.call_args.kwargs["api_key"] == "sk-openai-fallback"
    assert agent.model_client is fake_client


def test_build_agent_uses_anthropic_default_model_when_env_is_missing(tmp_path):
    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--provider", "anthropic"])

    with patch.dict(
        os.environ,
        {},
        clear=False,
    ):
        os.environ.pop("ANTHROPIC_MODEL", None)
        with patch("page.cli.AnthropicCompatibleModelClient") as mock_anthropic:
            page_pkg.build_agent(args)

    assert mock_anthropic.call_args.kwargs["model"] == "claude-sonnet-4-6"


def test_build_agent_uses_deepseek_provider_and_env_configuration(tmp_path):
    (tmp_path / ".env").write_text(
        "\n".join(
            [
                "PAGE_DEEPSEEK_API_BASE=https://api.deepseek.com/anthropic",
                "PAGE_DEEPSEEK_API_KEY=sk-project-deepseek",
                "PAGE_DEEPSEEK_MODEL=deepseek-v4-pro",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    args = type(
        "Args",
        (),
        {
            "cwd": str(tmp_path),
            "provider": "deepseek",
            "model": None,
            "base_url": None,
            "host": "http://127.0.0.1:11434",
            "ollama_timeout": 300,
            "openai_timeout": 300,
            "temperature": 0.2,
            "top_p": 0.9,
            "resume": None,
            "approval": "ask",
            "secret_env_names": [],
            "max_steps": 6,
            "max_new_tokens": 512,
        },
    )()

    with patch.dict(
        os.environ,
        {
            "DEEPSEEK_API_BASE": "https://legacy.deepseek.example/anthropic",
            "DEEPSEEK_API_KEY": "sk-legacy-deepseek",
            "DEEPSEEK_MODEL": "legacy-deepseek-model",
            "ANTHROPIC_API_KEY": "sk-anthropic",
            "OPENAI_API_KEY": "sk-openai",
        },
        clear=True,
    ):
        with patch(
            "page.cli.OllamaModelClient",
            side_effect=AssertionError("ollama client should not be used"),
        ), patch(
            "page.cli.OpenAICompatibleModelClient",
            side_effect=AssertionError("openai client should not be used"),
        ), patch("page.cli.AnthropicCompatibleModelClient") as mock_anthropic:
            fake_client = mock_anthropic.return_value
            agent = page_pkg.build_agent(args)

    mock_anthropic.assert_called_once()
    assert mock_anthropic.call_args.kwargs["model"] == "deepseek-v4-pro"
    assert mock_anthropic.call_args.kwargs["base_url"] == "https://api.deepseek.com/anthropic"
    assert mock_anthropic.call_args.kwargs["api_key"] == "sk-project-deepseek"
    assert agent.model_client is fake_client


def test_build_agent_uses_deepseek_default_model_when_env_is_missing(tmp_path):
    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--provider", "deepseek"])

    with patch.dict(os.environ, {"DEEPSEEK_API_KEY": "sk-deepseek"}, clear=True):
        with patch("page.cli.AnthropicCompatibleModelClient") as mock_anthropic:
            page_pkg.build_agent(args)

    assert mock_anthropic.call_args.kwargs["model"] == "deepseek-v4-pro"
    assert mock_anthropic.call_args.kwargs["base_url"] == "https://api.deepseek.com/anthropic"


def test_build_agent_uses_deepseek_provider_by_default(tmp_path):
    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path)])

    with patch.dict(
        os.environ,
        {
            "DEEPSEEK_API_BASE": "https://api.deepseek.com/anthropic",
            "DEEPSEEK_API_KEY": "sk-test",
        },
        clear=False,
    ):
        with patch(
            "page.cli.OllamaModelClient",
            side_effect=AssertionError("ollama client should not be used"),
        ), patch(
            "page.cli.OpenAICompatibleModelClient",
            side_effect=AssertionError("openai client should not be used"),
        ), patch("page.cli.AnthropicCompatibleModelClient") as mock_anthropic:
            fake_client = mock_anthropic.return_value
            agent = page_pkg.build_agent(args)

    mock_anthropic.assert_called_once()
    assert mock_anthropic.call_args.kwargs["model"] == "deepseek-v4-pro"
    assert mock_anthropic.call_args.kwargs["base_url"] == "https://api.deepseek.com/anthropic"
    assert mock_anthropic.call_args.kwargs["api_key"] == "sk-test"
    assert agent.model_client is fake_client


def test_build_arg_parser_defaults_to_native_tool_protocol():
    # 默认协议是 native：支持原生工具调用的后端不用额外传参。
    args = page_pkg.build_arg_parser().parse_args(["--cwd", "."])

    assert args.tool_protocol == "native"


def test_build_agent_falls_back_to_text_for_ollama(tmp_path):
    # Ollama 不支持原生工具调用。默认值是 native，用默认参数跑 Ollama
    # 要自动退回 text，不能报错。
    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--provider", "ollama"])

    with patch("page.cli.OllamaModelClient") as mock_ollama:
        mock_ollama.return_value.provider_name = "ollama"
        agent = page_pkg.build_agent(args)

    mock_ollama.assert_called_once()
    assert agent.tool_protocol == "text"


def test_build_agent_keeps_native_for_compatible_providers(tmp_path):
    # 退回只针对 Ollama。支持原生调用的后端显式选 native 时必须真的是 native。
    for provider in ("deepseek", "anthropic", "openai"):
        args = page_pkg.build_arg_parser().parse_args(
            ["--cwd", str(tmp_path), "--provider", provider, "--tool-protocol", "native"]
        )
        client_name = {"deepseek": "AnthropicCompatibleModelClient", "anthropic": "AnthropicCompatibleModelClient", "openai": "OpenAICompatibleModelClient"}[provider]
        with patch.dict(os.environ, {}, clear=True), patch(f"page.cli.{client_name}") as mock_client:
            mock_client.return_value.provider_name = provider
            agent = page_pkg.build_agent(args)

        assert agent.tool_protocol == "native", provider


def test_build_agent_honors_explicit_text_protocol(tmp_path):
    # text 协议保留可用：显式选它时不被默认值覆盖。
    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--provider", "ollama", "--tool-protocol", "text"])

    with patch("page.cli.OllamaModelClient") as mock_ollama:
        mock_ollama.return_value.provider_name = "ollama"
        agent = page_pkg.build_agent(args)

    assert agent.tool_protocol == "text"


def test_resuming_a_text_session_needs_the_explicit_text_flag(tmp_path):
    # 默认协议改成 native 之后，旧的 text 会话受影响：
    # 不指定协议去恢复会被判成“运行环境不一致”而停下；显式传 text 才能继续。
    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--provider", "ollama", "--tool-protocol", "text"])
    with patch("page.cli.OllamaModelClient", return_value=FakeModelClient(["<final>ready.</final>"])):
        old = page_pkg.build_agent(args)
    old.ask("finish")

    default_args = page_pkg.build_arg_parser().parse_args(
        ["--cwd", str(tmp_path), "--provider", "deepseek", "--resume", old.session["id"]]
    )
    with patch("page.cli.AnthropicCompatibleModelClient", return_value=FakeModelClient(["<final>SHOULD NOT RUN.</final>"])):
        stopped = page_pkg.build_agent(default_args)

    answer = stopped.ask("Continue")
    assert stopped.model_client.prompts == []
    assert answer.startswith("Stopped because the runtime identity differs from the checkpoint")
    assert "tool_protocol: checkpoint='text' current='native'" in answer

    text_args = page_pkg.build_arg_parser().parse_args(
        ["--cwd", str(tmp_path), "--provider", "deepseek", "--resume", old.session["id"], "--tool-protocol", "text"]
    )
    with patch("page.cli.AnthropicCompatibleModelClient", return_value=FakeModelClient(["<final>Resumed.</final>"])):
        resumed = page_pkg.build_agent(text_args)

    assert resumed.ask("Continue") == "Resumed."


def test_module_execution_help_works():
    result = subprocess.run(
        [sys.executable, "-m", "page", "--help"],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert "usage:" in result.stdout.lower()
