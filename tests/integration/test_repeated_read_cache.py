"""重复读取的缓存复用：只在文件版本没变时才复用。

要防的问题：命中重复读取时，Page 复用历史里的旧正文，却记下文件“现在”的版本。
文件被改过之后，这条记录“正文旧、版本新”，下一轮的过期过滤会把它当成有效的，
把真正新鲜的内容挤掉。

验证两件事：文件没改时照旧复用；文件改了之后不复用，也不返回旧内容。
"""

from page import FakeModelClient, Page, SessionStore, WorkspaceContext
from page.core.context import memory as memorylib


def build_agent(tmp_path):
    (tmp_path / "notes.txt").write_text("version one\n", encoding="utf-8")
    return Page(
        FakeModelClient([]),
        WorkspaceContext.build(tmp_path),
        SessionStore(tmp_path / ".page" / "sessions"),
        approval_policy="auto",
    )


def read_and_record(agent, args):
    # 照 Agent 循环的做法：执行一次读取，再把结果记进本地历史。
    result = agent.execute_tool("read_file", args)
    agent.record(
        {
            "role": "tool",
            "name": "read_file",
            "args": args,
            "content": result.content,
            "metadata": dict(result.metadata),
            "created_at": "2026-12-04T00:00:00+00:00",
        }
    )
    return result


def test_unchanged_file_still_reuses_the_cached_read(tmp_path):
    agent = build_agent(tmp_path)
    args = {"path": "notes.txt"}

    for _ in range(2):
        read_and_record(agent, args)
    third = read_and_record(agent, args)

    assert third.metadata["deduplicated_read"] is True
    assert third.metadata["recovery_action"] == "cached_read"
    assert third.metadata["tool_status"] == "ok"
    assert "version one" in third.content


def test_changed_file_is_not_served_stale_content_on_a_repeated_read(tmp_path):
    agent = build_agent(tmp_path)
    args = {"path": "notes.txt"}

    read_and_record(agent, args)
    read_and_record(agent, args)
    # 两次读取之后文件被改了。第三次是重复读取，不能再把旧正文当成当前内容。
    (tmp_path / "notes.txt").write_text("version two\n", encoding="utf-8")
    third = read_and_record(agent, args)

    assert "version one" not in third.content
    assert third.metadata.get("deduplicated_read") is not True
    assert third.metadata["tool_status"] == "rejected"
    assert third.metadata["tool_error_code"] == "repeated_identical_call"
    # 被拒绝的结果不能带“当前版本”的 source_hash：它没有描述文件的任何内容，
    # 带上就会被下一轮的过期过滤当成有效的新鲜内容。
    assert "source_hash" not in third.metadata


def test_stale_cached_read_is_rejected_by_the_history_filter(tmp_path):
    # 直接验证隐患本身：一条“正文旧、版本新”的读取记录会被当成仍然有效。
    agent = build_agent(tmp_path)
    args = {"path": "notes.txt"}
    read_and_record(agent, args)

    stale_content = agent.session["history"][-1]["content"]
    (tmp_path / "notes.txt").write_text("version two\n", encoding="utf-8")
    now_hash = memorylib.file_freshness("notes.txt", agent.root)

    # 旧实现会写出这样的记录：正文是 version one，hash 却是改过之后的。
    agent.record(
        {
            "role": "tool",
            "name": "read_file",
            "args": args,
            "content": stale_content,
            "metadata": {"source_path": "notes.txt", "source_hash": now_hash},
        }
    )
    history = agent.session["history"]
    # 带“旧 hash”的那条被过期过滤拦下，带“新 hash”的那条旧正文却通过了。
    assert agent.context_manager._history_read_is_stale(history[0]) is True
    assert agent.context_manager._history_read_is_stale(history[-1]) is False
    assert "version one" in history[-1]["content"]


def test_repeated_read_after_an_edit_is_not_cached_even_when_history_lacks_a_hash(tmp_path):
    # 历史里的记录没有带版本号（旧会话、手工写入的记录）：无法确认版本一致，
    # 不复用。往下走，返回“重复调用被拒绝”。
    agent = build_agent(tmp_path)
    args = {"path": "notes.txt"}
    for _ in range(2):
        agent.record({"role": "tool", "name": "read_file", "args": args, "content": "# notes.txt\nversion one"})

    result = agent.execute_tool("read_file", args)

    assert result.metadata["tool_status"] == "rejected"
    assert result.metadata["tool_error_code"] == "repeated_identical_call"
    assert "version one" not in result.content
