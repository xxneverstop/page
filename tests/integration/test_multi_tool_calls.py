"""原生协议「一轮多个工具调用」的回归测试。

验证的是：Page 按模型给出的顺序检查并处理工具调用，每个调用都有结果。
覆盖顺序、结构不合格、整轮截断、预算不足、收尾与结果配对。

这些测试都用原生工具协议（tool_protocol="native"）。“调用数 = 结果数”
那条通过真实的 Anthropic 适配器验证，网络请求由测试拦截。
"""

import json
from unittest.mock import patch

from page import FakeModelClient, Page, SessionStore, WorkspaceContext
from page.core.providers.clients import AnthropicCompatibleModelClient
from page.core.providers.tool_calling import ModelResponse, ToolCall


def build_native_agent(tmp_path, outputs, **kwargs):
    (tmp_path / "a.txt").write_text("alpha\n", encoding="utf-8")
    (tmp_path / "b.txt").write_text("beta\n", encoding="utf-8")
    return Page(
        FakeModelClient(list(outputs)),
        WorkspaceContext.build(tmp_path),
        SessionStore(tmp_path / ".page" / "sessions"),
        approval_policy="auto",
        tool_protocol="native",
        **kwargs,
    )


def read(path, call_id):
    return ToolCall(call_id, "read_file", {"path": path})


def test_two_read_only_calls_are_both_executed_in_order(tmp_path):
    agent = build_native_agent(
        tmp_path,
        [
            ModelResponse(tool_calls=[read("a.txt", "call_1"), read("b.txt", "call_2")]),
            ModelResponse(text="done"),
        ],
    )

    agent.ask("read both")

    tool_events = [item for item in agent.session["history"] if item["role"] == "tool"]
    assert [item["call_id"] for item in tool_events] == ["call_1", "call_2"]
    assert [item["args"]["path"] for item in tool_events] == ["a.txt", "b.txt"]
    assert all(item["metadata"]["tool_status"] == "ok" for item in tool_events)
    # 结果按调用顺序追加，而不是只留最后一个。
    assert agent.session["native_tool_state"] == {}


def test_invalid_second_call_gets_an_error_result_without_blocking_the_first(tmp_path):
    # 第二个调用缺工具名：不执行，但要有自己的结果。第一个照常执行。
    agent = build_native_agent(
        tmp_path,
        [
            ModelResponse(tool_calls=[read("a.txt", "call_1"), ToolCall("call_2", "", {"path": "b.txt"})]),
            ModelResponse(text="done"),
        ],
    )

    agent.ask("read with a broken call")

    tool_events = [item for item in agent.session["history"] if item["role"] == "tool"]
    assert len(tool_events) == 2
    assert tool_events[0]["metadata"]["tool_status"] == "ok"
    assert tool_events[1]["call_id"] == "call_2"
    assert tool_events[1]["metadata"]["tool_error_code"] == "invalid_tool_call"
    assert tool_events[1]["content"].startswith('Tool call "unknown" was not executed: the tool name is missing.')
    # 不合格的调用没有执行，不占步数预算。
    assert agent.current_task_state.tool_steps == 1


def test_truncated_response_executes_nothing_and_answers_every_call(tmp_path):
    # 回复被输出上限截断：里面的调用一个都不执行，但每个都回一条错误结果。
    agent = build_native_agent(
        tmp_path,
        [
            ModelResponse(
                tool_calls=[read("a.txt", "call_1"), read("b.txt", "call_2")],
                stop_reason="max_tokens",
            ),
            ModelResponse(text="done"),
        ],
    )

    agent.ask("read under truncation")

    tool_events = [item for item in agent.session["history"] if item["role"] == "tool"]
    assert len(tool_events) == 2
    assert [item["call_id"] for item in tool_events] == ["call_1", "call_2"]
    assert all(item["metadata"]["tool_error_code"] == "invalid_tool_call" for item in tool_events)
    assert all("was not executed: the model response was truncated" in item["content"] for item in tool_events)
    assert agent.current_task_state.tool_steps == 0


def test_two_calls_in_one_turn_consume_two_steps_of_budget(tmp_path):
    agent = build_native_agent(
        tmp_path,
        [
            ModelResponse(tool_calls=[read("a.txt", "call_1"), read("b.txt", "call_2")]),
            ModelResponse(text="done"),
        ],
    )

    agent.ask("read both")

    assert agent.current_task_state.attempts == 2
    assert agent.current_task_state.tool_steps == 2


def test_batch_respects_remaining_budget_and_returns_all_results(tmp_path):
    agent = build_native_agent(
        tmp_path,
        [
            ModelResponse(tool_calls=[read("a.txt", "first_read")]),
            ModelResponse(tool_calls=[
                ToolCall("invalid", "", {"path": "b.txt"}),
                read("b.txt", "second_read"),
                ToolCall("over_budget", "write_file", {"path": "extra.txt", "content": "extra"}),
            ]),
            ModelResponse(text="done"),
        ],
        max_steps=2,
    )

    with patch.object(agent.model_client, "complete", wraps=agent.model_client.complete) as complete:
        assert agent.ask("Read both files within the budget") == "done"

    assert agent.current_task_state.tool_steps == 2
    assert agent.current_task_state.attempts == 3
    assert not (tmp_path / "extra.txt").exists()
    assert agent.action_journal.summary()["items"] == []
    assert "FINALIZATION PHASE" in agent.model_client.prompts[-1]

    observations = complete.call_args.kwargs["observations"]
    assert [item["call_id"] for item in observations] == ["invalid", "second_read", "over_budget"]
    assert [item["is_error"] for item in observations] == [True, False, True]
    assert "beta" in observations[1]["content"]
    assert "tool-call budget is exhausted" in observations[2]["content"]

    events = [
        json.loads(line)
        for line in agent.run_store.trace_path(agent.current_task_state).read_text(encoding="utf-8").splitlines()
    ]
    requested = [event["tool_call_id"] for event in events if event["event"] == "tool_requested"]
    results = [event for event in events if event["event"] == "tool_executed"]
    assert requested == [event["tool_call_id"] for event in results]
    assert [event["tool_status"] for event in results] == ["ok", "rejected", "ok", "rejected"]
    assert results[1]["tool_error_code"] == "invalid_tool_call"
    assert results[-1]["tool_error_code"] == "tool_step_limit"


def test_finalization_rejects_new_native_calls_with_results(tmp_path):
    agent = build_native_agent(
        tmp_path,
        [
            ModelResponse(tool_calls=[read("a.txt", "first_read")]),
            ModelResponse(tool_calls=[
                ToolCall("late_write", "write_file", {"path": "extra.txt", "content": "extra"}),
            ]),
        ],
        max_steps=1,
    )

    agent.ask("Read a file and summarize")

    assert agent.current_task_state.stop_reason == "step_limit_reached"
    assert agent.current_task_state.tool_steps == 1
    assert agent.current_task_state.attempts == 2
    assert not (tmp_path / "extra.txt").exists()
    observations = agent.model_request_kwargs()["observations"]
    assert [item["call_id"] for item in observations] == ["late_write"]
    assert observations[0]["is_error"] is True
    assert "tool-call budget is exhausted" in observations[0]["content"]


def test_finalization_does_not_send_results_for_text_only_native_response(tmp_path):
    agent = build_native_agent(
        tmp_path,
        [
            ModelResponse(tool_calls=[read("a.txt", "first_read")]),
            ModelResponse(text='<tool>{"name":"write_file","args":{"path":"extra.txt","content":"extra"}}</tool>'),
        ],
        max_steps=1,
    )

    agent.ask("Read a file and summarize")

    assert agent.current_task_state.stop_reason == "step_limit_reached"
    assert agent.current_task_state.tool_steps == 1
    assert not (tmp_path / "extra.txt").exists()
    assert agent.model_request_kwargs()["observations"] == []


def test_next_request_carries_one_result_per_call_in_call_order(tmp_path):
    # 用真实适配器验证配对：第二次请求里，工具结果的数量和顺序要和调用一致。
    (tmp_path / "a.txt").write_text("alpha\n", encoding="utf-8")
    (tmp_path / "b.txt").write_text("beta\n", encoding="utf-8")
    replies = [
        {
            "content": [
                {"type": "tool_use", "id": "toolu_a", "name": "read_file", "input": {"path": "a.txt"}},
                {"type": "tool_use", "id": "toolu_b", "name": "read_file", "input": {"path": "b.txt"}},
            ],
            "stop_reason": "tool_use",
        },
        {"content": [{"type": "text", "text": "both read"}]},
    ]
    requests = []

    class Response:
        status = 200
        headers = {"Content-Type": "application/json"}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps(replies[len(requests) - 1]).encode("utf-8")

    def mock_http(request, timeout):
        requests.append(json.loads(request.data))
        return Response()

    agent = Page(
        AnthropicCompatibleModelClient("fake", "https://example.test", "key", 0.0, 10),
        WorkspaceContext.build(tmp_path),
        SessionStore(tmp_path / ".page" / "sessions"),
        approval_policy="auto",
        tool_protocol="native",
    )

    with patch("urllib.request.urlopen", mock_http):
        assert agent.ask("read both") == "both read"

    assert len(requests) == 2
    tool_results = [item for item in requests[1]["messages"][-1]["content"] if item["type"] == "tool_result"]
    assert [item["tool_use_id"] for item in tool_results] == ["toolu_a", "toolu_b"]
    assert "alpha" in tool_results[0]["content"]
    assert "beta" in tool_results[1]["content"]


def test_plan_keeps_model_order_and_rejects_only_the_broken_call(tmp_path):
    # 直接验证判定函数：顺序和模型给出的一致，只有不合格的那一项带错误结果。
    agent = build_native_agent(tmp_path, [])
    raw = ModelResponse(
        tool_calls=[
            read("a.txt", "call_1"),
            ToolCall("", "read_file", {"path": "b.txt"}),
            read("a.txt", "call_3"),
        ]
    )

    kind, plan = agent.parse_model_response(raw)

    assert kind == "tool"
    assert [item["call_id"] for item in plan] == ["call_1", "", "call_3"]
    assert ["args" in item for item in plan] == [True, False, True]
    assert plan[1]["content"] == (
        'Tool call "read_file" was not executed: the call id is missing. '
        "Send the call again with the required fields."
    )


def test_repeated_call_check_ignores_calls_from_the_same_turn(tmp_path):
    # 上一轮同一文件读了两次（历史是 A、A），本轮再读一次 A。
    # 最近两条来自同一轮，不代表模型在原地打转，不能判成重复。
    agent = build_native_agent(
        tmp_path,
        [
            ModelResponse(tool_calls=[read("a.txt", "call_1"), read("a.txt", "call_2")]),
            ModelResponse(tool_calls=[read("a.txt", "call_3")]),
            ModelResponse(text="done"),
        ],
    )

    agent.ask("read it in two turns")

    tool_events = [item for item in agent.session["history"] if item["role"] == "tool"]
    assert len(tool_events) == 3
    # 第三次读是真实读取，不是缓存。
    assert tool_events[2]["metadata"]["tool_status"] == "ok"
    assert not tool_events[2]["metadata"].get("deduplicated_read")
    # 轮次号确实记下来了：前两条同一轮，第三条是下一轮。
    assert [item["iteration"] for item in tool_events] == [1, 1, 2]


def test_repeated_call_across_consecutive_turns_is_still_rejected(tmp_path):
    # 连续两轮重复同一个调用，原有的保护必须照常生效。
    agent = build_native_agent(
        tmp_path,
        [
            ModelResponse(tool_calls=[read("a.txt", "call_1")]),
            ModelResponse(tool_calls=[read("a.txt", "call_2")]),
            ModelResponse(tool_calls=[read("a.txt", "call_3")]),
            ModelResponse(text="done"),
        ],
    )

    agent.ask("keep reading the same file")

    tool_events = [item for item in agent.session["history"] if item["role"] == "tool"]
    assert [item["iteration"] for item in tool_events] == [1, 2, 3]
    # 前两次是真实读取，第三次命中重复检查，拿到的是带缓存标记的结果。
    assert not tool_events[1]["metadata"].get("deduplicated_read")
    assert tool_events[2]["metadata"].get("deduplicated_read") is True


def test_same_turn_duplicate_reads_are_both_executed(tmp_path):
    # 同一轮里模型连续读同一个文件两次：两个都正常执行。
    agent = build_native_agent(
        tmp_path,
        [
            ModelResponse(tool_calls=[read("a.txt", "call_1"), read("a.txt", "call_2")]),
            ModelResponse(text="done"),
        ],
    )

    agent.ask("read it twice")

    tool_events = [item for item in agent.session["history"] if item["role"] == "tool"]
    assert len(tool_events) == 2
    assert all(item["metadata"]["tool_status"] == "ok" for item in tool_events)
    assert not any(item["metadata"].get("deduplicated_read") for item in tool_events)


def test_every_call_in_a_turn_has_its_own_trace_events_in_order(tmp_path):
    # 查看器按事件读记录。一轮三个调用（中间一个缺调用 ID）：
    # 每个调用都要有一对“请求 → 结果”事件，顺序和调用一致，且能互相区分。
    agent = build_native_agent(
        tmp_path,
        [
            ModelResponse(
                tool_calls=[
                    read("a.txt", "call_1"),
                    ToolCall("", "read_file", {"path": "b.txt"}),
                    read("b.txt", "call_3"),
                ]
            ),
            ModelResponse(text="done"),
        ],
    )

    agent.ask("read with one broken call")

    trace = [
        json.loads(line)
        for line in agent.run_store.trace_path(agent.current_task_state).read_text(encoding="utf-8").splitlines()
    ]
    tool_events = [event for event in trace if event["event"] in {"tool_requested", "tool_executed"}]
    requested = [event["tool_call_id"] for event in tool_events if event["event"] == "tool_requested"]
    executed = [event["tool_call_id"] for event in tool_events if event["event"] == "tool_executed"]
    assert requested == executed
    assert len(set(requested)) == 3
    assert requested[0] == "call_1" and requested[2] == "call_3"
    # 每个调用的“请求”事件都排在它自己的“结果”事件前面。
    order = [event["event"] for event in tool_events]
    assert order == ["tool_requested", "tool_executed"] * 3
    statuses = [event["tool_status"] for event in tool_events if event["event"] == "tool_executed"]
    assert statuses == ["ok", "rejected", "ok"]
