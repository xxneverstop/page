"""构建供 Trace 和 Viewer 关联的运行事件。"""

from ..workspace import now

TRACE_SCHEMA_VERSION = "page-trace-v2"


def build_trace_event(task_state, event_name, payload, *, event_seq, session_id, active_tool):
    """为已脱敏的事件补齐运行、轮次、模型请求和工具调用的标识。"""
    run_id = str(getattr(task_state, "run_id", "") or "")
    task_id = str(getattr(task_state, "task_id", "") or "")
    attempts = int(getattr(task_state, "attempts", 0) or 0)
    iteration_id = f"{run_id}:iteration:{attempts:04d}" if run_id and attempts else ""
    model_event = event_name.startswith("model_") or event_name in {"prompt_built", "prompt_rendered"}
    model_request_id = f"{run_id}:model:{attempts:04d}" if run_id and attempts and model_event else ""
    enriched = {
        "trace_schema": TRACE_SCHEMA_VERSION,
        "trace_version": 2,
        "event_id": f"{run_id}:event:{event_seq}" if run_id else f"event:{event_seq}",
        "event_seq": event_seq,
        "run_id": run_id,
        "task_id": task_id,
        "session_id": str(session_id or ""),
        "event": event_name,
        "created_at": now(),
    }
    if iteration_id:
        enriched["iteration"] = attempts
        enriched["iteration_id"] = iteration_id
    if model_request_id:
        enriched["model_request_id"] = model_request_id
    if active_tool:
        enriched["tool_call_id"] = str(active_tool.get("tool_call_id", ""))
        enriched.setdefault("model_request_id", str(active_tool.get("model_request_id", "")))
    # 调用方提供的关联字段优先，例如解析工具请求时已从 Provider 取得 call_id。
    enriched.update(payload)
    return enriched
