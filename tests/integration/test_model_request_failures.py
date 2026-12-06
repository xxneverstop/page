"""模型请求失败时，Agent 循环怎么停。

验证的是：不同类别的请求失败，对应不同的停止原因，而且最终回答里写明原因。
- 401（密钥错误）和 402（余额不足）：请求一次就停，停止原因是 auth_or_balance_error；
- 其余 4xx（请求被拒）：请求一次就停，停止原因是 request_rejected；
- 429（限流）：适配器内重试，重试耗尽才停，仍归入“模型出错”。

用真实的 Anthropic 适配器走完整的 agent.ask()，网络请求由测试拦截。
"""

import io
import json
import urllib.error
from unittest.mock import patch

import pytest

from page import Page, SessionStore, WorkspaceContext
from page.core.providers.clients import AnthropicCompatibleModelClient


class _Body(io.BytesIO):
    status = 200
    headers = {"Content-Type": "application/json"}


def http_error(status, body='{"error": "x"}', headers=None):
    # 每次调用都新建一个响应体：适配器会把它读掉，不能复用同一个对象。
    return urllib.error.HTTPError("https://example.test", status, "err", headers or {}, _Body(body.encode()))


def build_agent(tmp_path):
    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
    return Page(
        AnthropicCompatibleModelClient("fake", "https://example.test", "key", 0.0, 10),
        WorkspaceContext.build(tmp_path),
        SessionStore(tmp_path / ".page" / "sessions"),
        approval_policy="auto",
        tool_protocol="native",
    )


@pytest.mark.parametrize(
    ("status", "expected_detail"),
    [
        (401, "the API key was rejected (HTTP 401)"),
        (402, "the model account ran out of credits (HTTP 402)"),
    ],
)
def test_auth_or_balance_error_stops_after_one_request(tmp_path, status, expected_detail):
    agent = build_agent(tmp_path)

    with patch("page.core.providers.clients.time.sleep") as sleep:
        with patch("urllib.request.urlopen", side_effect=http_error(status)) as urlopen:
            answer = agent.ask("hello")

    assert urlopen.call_count == 1
    sleep.assert_not_called()
    assert expected_detail in answer
    report = agent.run_store.load_report(agent.current_task_state.run_id)
    assert report["status"] == "failed"
    assert report["stop_reason"] == "auth_or_balance_error"
    assert report["final_answer"] == answer


def test_rejected_request_stops_with_request_rejected_reason(tmp_path):
    agent = build_agent(tmp_path)

    with patch("urllib.request.urlopen", side_effect=http_error(400)) as urlopen:
        answer = agent.ask("hello")

    assert urlopen.call_count == 1
    assert "rejected the request (HTTP 400)" in answer
    report = agent.run_store.load_report(agent.current_task_state.run_id)
    assert report["stop_reason"] == "request_rejected"
    assert report["status"] == "failed"


def test_persistent_rate_limit_ends_as_model_error_after_retries(tmp_path):
    # 429 会重试，但三次都被限流：最后停下。transient 类没有专门的停止原因，
    # 归入“模型出错”，和 Plan 的分类表一致。
    agent = build_agent(tmp_path)

    with patch("page.core.providers.clients.time.sleep"):
        with patch("urllib.request.urlopen", side_effect=http_error(429)) as urlopen:
            answer = agent.ask("hello")

    assert urlopen.call_count == 3
    assert answer == "Stopped because the model request failed: ModelRequestError."
    report = agent.run_store.load_report(agent.current_task_state.run_id)
    assert report["stop_reason"] == "model_error"


def test_model_failure_records_stop_reason_on_checkpoint_trigger(tmp_path):
    # 检查点的触发名用实际的停止原因，运行记录里能直接看出是哪一类失败。
    agent = build_agent(tmp_path)

    with patch("urllib.request.urlopen", side_effect=http_error(401)):
        agent.ask("hello")

    trace_lines = agent.run_store.trace_path(agent.current_task_state).read_text(encoding="utf-8").splitlines()
    triggers = [
        json.loads(line)["trigger"]
        for line in trace_lines
        if json.loads(line)["event"] == "checkpoint_created"
    ]
    assert triggers == ["auth_or_balance_error"]
    assert agent.current_checkpoint()["current_blocker"] == "auth_or_balance_error"
