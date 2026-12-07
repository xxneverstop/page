"""Agent control loop extracted from the runtime facade."""

from functools import partial
import time

from .recovery.checkpoint import CHECKPOINT_NONE_STATUS, CHECKPOINT_PARTIAL_STALE_STATUS, CHECKPOINT_WORKSPACE_MISMATCH_STATUS
from .context.manager import ProtectedContextOverflow
from .providers.tool_calling import ModelRequestError, ModelResponse
from .task_state import (
    STOP_REASON_AUTH_OR_BALANCE_ERROR,
    STOP_REASON_REQUEST_REJECTED,
    STOP_REASON_RUNTIME_IDENTITY_MISMATCH,
    TaskState,
)
from .workspace import clip, now


def _describe_model_failure(exc):
    """把模型请求的异常翻译成（停止原因, 给人看的说明）。

    只处理有明确类别的两种：auth（密钥或余额）和 request（请求被拒）。
    其余情况（包括重试耗尽的 transient 和普通异常）返回空停止原因，
    调用方按“模型出错”处理。
    """
    if not isinstance(exc, ModelRequestError):
        return "", ""
    if exc.category == "auth":
        if exc.status_code == 402:
            return STOP_REASON_AUTH_OR_BALANCE_ERROR, "the model account ran out of credits (HTTP 402)"
        return STOP_REASON_AUTH_OR_BALANCE_ERROR, "the API key was rejected (HTTP 401)"
    if exc.category == "request":
        return STOP_REASON_REQUEST_REJECTED, f"the model provider rejected the request (HTTP {exc.status_code})"
    return "", ""


class AgentLoop:
    def __init__(self, agent):
        self.agent = agent

    def run(self, user_message):
        agent = self.agent
        trace_detail = agent.trace_detail
        run_started_at = time.monotonic()
        agent.memory.set_task_summary(user_message)
        agent.record({"role": "user", "content": user_message, "created_at": now()})

        task_state = TaskState.create(run_id=agent.new_run_id(), task_id=agent.new_task_id(), user_request=user_message)
        task_state.resume_status = agent.resume_state.get("status", CHECKPOINT_NONE_STATUS)
        agent.current_task_state = task_state
        agent._trace_sequence = 0
        agent._active_trace_tool_call = None
        agent.current_run_dir = agent.run_store.start_run(task_state)
        agent.emit_trace(
            task_state,
            "run_started",
            {
                "task_id": task_state.task_id,
                "user_request": user_message if trace_detail else clip(user_message, 300),
                **({"full_request": True} if trace_detail else {}),
            },
        )
        agent.emit_trace(
            task_state,
            "recovery_reconciled",
            dict(getattr(agent, "recovery_decision", {}) or {}),
        )

        # 进入一次运行时重新评估恢复状态。评测脚本是先建好 agent 再写入检查点的，
        # 只信构造时的结论会漏掉这种情况。运行目录此时已建好，停下时能留下记录。
        agent.resume_state = agent.evaluate_resume_state()
        task_state.resume_status = agent.resume_state.get("status", CHECKPOINT_NONE_STATUS)
        if task_state.resume_status == CHECKPOINT_WORKSPACE_MISMATCH_STATUS:
            return self._stop_for_runtime_identity_mismatch(task_state, user_message, run_started_at)

        # 工具预算按“实际执行次数”计；attempts 还包含 retry 和畸形响应，
        # 是防止模型空转的独立上限，两者不能合并。
        tool_steps = 0
        attempts = 0
        max_attempts = max(agent.max_steps * 3, agent.max_steps + 4)
        finalization_attempted = False
        iteration_closed = False

        def finish_iteration(outcome, **details):
            nonlocal iteration_closed
            if iteration_closed:
                return
            iteration_closed = True
            agent.emit_trace(
                task_state,
                "iteration_finished",
                {"outcome": outcome, "tool_steps": task_state.tool_steps, **details},
            )

        # 这是 agent 的主循环，可以按“感知 -> 决策 -> 行动 -> 记录”来理解：
        # 1. 感知：重新组 prompt，把当前状态整理给模型看
        # 2. 决策：让模型返回一个工具调用，或一个最终答案
        # 3. 行动：如果是工具调用，就执行工具
        # 4. 记录：把结果写回 history / task_state / trace / memory
        # 然后进入下一轮，直到停机条件满足
        # max_steps is the tool budget, not the answer budget.  After the last
        # tool result, give the model one synthesis-only turn so useful evidence
        # is not discarded just because every tool slot was used.
        while attempts < max_attempts and (tool_steps < agent.max_steps or not finalization_attempted):
            # 收尾轮只给一次，且本轮再请求工具会被拒绝；它不是第二轮工具预算。
            finalizing = tool_steps >= agent.max_steps
            if finalizing:
                finalization_attempted = True
            attempts += 1
            task_state.record_attempt()
            iteration_closed = False
            agent.run_store.write_task_state(task_state)
            agent.emit_trace(
                task_state,
                "iteration_started",
                {"attempt": task_state.attempts, "tool_steps": task_state.tool_steps},
            )
            prompt_started_at = time.monotonic()
            try:
                prompt, prompt_metadata = agent._build_prompt_and_metadata(user_message)
                if finalizing:
                    final_format = (
                        "as normal text"
                        if agent.tool_protocol == "native"
                        else "wrapped in <final>...</final>"
                    )
                    prompt += (
                        "\n\nFINALIZATION PHASE:\n"
                        "The tool-call budget is exhausted. Do not request or call another tool. "
                        "Return the best answer supported by the evidence already collected, "
                        f"{final_format}. If something is missing, state the blocking fact and "
                        "the next concrete action instead of attempting another tool call."
                    )
                    prompt_metadata["finalization_only"] = True
                    agent.emit_trace(
                        task_state,
                        "finalization_requested",
                        {
                            "attempts": task_state.attempts,
                            "tool_steps": task_state.tool_steps,
                        },
                    )
            except ProtectedContextOverflow as exc:
                final = "Stopped because protected context exceeds the configured prompt budget."
                task_state.stop_context_overflow(final)
                agent.run_store.write_task_state(task_state)
                agent.emit_trace(
                    task_state,
                    "context_failed",
                    {"error_code": "protected_context_overflow", "error": str(exc)},
                )
                checkpoint = agent.create_checkpoint(task_state, user_message, trigger="protected_context_overflow")
                agent.emit_trace(
                    task_state,
                    "checkpoint_created",
                    {"checkpoint_id": checkpoint["checkpoint_id"], "trigger": "protected_context_overflow"},
                )
                finish_iteration("context_failed", reason="protected_context_overflow")
                agent.emit_trace(
                    task_state,
                    "run_finished",
                    {
                        "status": task_state.status,
                        "stop_reason": task_state.stop_reason,
                        "final_answer": final,
                        "run_duration_ms": int((time.monotonic() - run_started_at) * 1000),
                    },
                )
                agent.run_store.write_report(task_state, agent.redact_artifact(agent.build_report(task_state)))
                return final
            agent.emit_trace(
                task_state,
                "prompt_built",
                {
                    "prompt_metadata": prompt_metadata,
                    "duration_ms": int((time.monotonic() - prompt_started_at) * 1000),
                },
            )
            if trace_detail:
                # 原生工具续接可能只发送工具结果，本地拼接文本与实际请求体分开记录。
                agent.emit_trace(task_state, "prompt_rendered", {
                    "attempts": task_state.attempts,
                    "tool_protocol": agent.tool_protocol,
                    # 这是本地渲染文本；原生工具续接时 Provider 实际入参以 HTTP 请求体为准。
                    "prompt_source": "local_render",
                    "section_order": prompt_metadata.get("section_order", []),
                    "sections": prompt_metadata.get("sections", {}),
                    "prompt": prompt,
                    "finalization_only": finalizing,
                })
            # 恢复状态异常时先落 checkpoint。注意 create_checkpoint 会写入当前
            # runtime_identity，下一轮重新评估时可能不再 mismatch。
            if prompt_metadata.get("resume_status") == CHECKPOINT_PARTIAL_STALE_STATUS:
                checkpoint = agent.create_checkpoint(task_state, user_message, trigger="freshness_mismatch")
                agent.run_store.write_task_state(task_state)
                agent.emit_trace(
                    task_state,
                    "checkpoint_created",
                    {
                        "checkpoint_id": checkpoint["checkpoint_id"],
                        "trigger": "freshness_mismatch",
                    },
                )
            if prompt_metadata.get("budget_reductions"):
                checkpoint = agent.create_checkpoint(task_state, user_message, trigger="context_reduction")
                agent.run_store.write_task_state(task_state)
                agent.emit_trace(
                    task_state,
                    "checkpoint_created",
                    {
                        "checkpoint_id": checkpoint["checkpoint_id"],
                        "trigger": "context_reduction",
                    },
                )
            agent.emit_trace(
                task_state,
                "model_requested",
                {
                    "attempts": task_state.attempts,
                    "tool_steps": task_state.tool_steps,
                    "prompt_cache_key": prompt_metadata.get("prompt_cache_key"),
                },
            )
            prompt_cache_key = None
            prompt_cache_retention = None
            if getattr(agent.model_client, "supports_prompt_cache", False):
                # 只有后端明确支持时，才把稳定前缀的 hash 作为 cache key 发出去。
                prompt_cache_key = prompt_metadata.get("prompt_cache_key")
                prompt_cache_retention = "in_memory"
            model_started_at = time.monotonic()
            try:
                model_kwargs = agent.model_request_kwargs()
                # 按调用绑定 run，子 Agent 共享客户端时也不会写错日志文件。
                if trace_detail and getattr(agent.model_client, "supports_http_trace", False):
                    model_kwargs["trace_callback"] = partial(agent.emit_trace, task_state)
                raw = agent.model_client.complete(
                    prompt,
                    agent.max_new_tokens,
                    prompt_cache_key=prompt_cache_key,
                    prompt_cache_retention=prompt_cache_retention,
                    **model_kwargs,
                )
            except Exception as exc:
                # 新异常带类别：按类别给出明确的停止原因和人能看懂的说明。
                # 密钥错误（401）和余额不足（402）用状态码区分。其余异常保持
                # “模型出错”的原有处理。
                stop_reason, detail = _describe_model_failure(exc)
                if stop_reason:
                    final = f"Stopped because {detail}. Fix the configuration and run again."
                    task_state.stop_model_request(stop_reason, final)
                else:
                    final = f"Stopped because the model request failed: {type(exc).__name__}."
                    task_state.stop_model_error(final)
                failure_trigger = stop_reason or "model_error"
                agent.run_store.write_task_state(task_state)
                agent.emit_trace(
                    task_state,
                    "model_failed",
                    {
                        "error_type": type(exc).__name__,
                        "error": agent.redact_text(str(exc)),
                        "duration_ms": int((time.monotonic() - model_started_at) * 1000),
                    },
                )
                checkpoint = agent.create_checkpoint(task_state, user_message, trigger=failure_trigger)
                agent.emit_trace(
                    task_state,
                    "checkpoint_created",
                    {"checkpoint_id": checkpoint["checkpoint_id"], "trigger": failure_trigger},
                )
                finish_iteration("model_failed", reason=type(exc).__name__)
                agent.emit_trace(
                    task_state,
                    "run_finished",
                    {
                        "status": task_state.status,
                        "stop_reason": task_state.stop_reason,
                        "final_answer": final,
                        "run_duration_ms": int((time.monotonic() - run_started_at) * 1000),
                    },
                )
                agent.run_store.write_report(task_state, agent.redact_artifact(agent.build_report(task_state)))
                return final
            if trace_detail:
                native_response = isinstance(raw, ModelResponse)
                agent.emit_trace(task_state, "model_extracted", {
                    "format": "native" if native_response else "text",
                    "text": raw.text if native_response else str(raw),
                    "tool_calls": [call.to_dict() for call in raw.tool_calls] if native_response else [],
                })
            agent.accept_model_response(raw)
            completion_metadata = dict(getattr(agent.model_client, "last_completion_metadata", {}) or {})
            response_metadata = dict(getattr(raw, "metadata", {}) or {})
            completion_metadata.update(response_metadata)
            if completion_metadata:
                # 把后端返回的 usage/cache 统计并回 prompt_metadata，
                # 方便统一写入 report 和 trace。
                prompt_metadata.update(completion_metadata)
            agent.last_completion_metadata = completion_metadata
            agent.last_prompt_metadata = prompt_metadata
            kind, payload = agent.parse_model_response(raw)
            # text 协议返回单个调用字典，native 协议返回按顺序排好的调用列表。
            # 统一成列表，下面只处理一种形状。
            calls = payload if isinstance(payload, list) else ([payload] if kind == "tool" else [])
            agent.emit_trace(
                task_state,
                "model_parsed",
                {
                    "kind": kind,
                    "tool_name": calls[0].get("name", "") if calls else "",
                    "answer_preview": agent.redact_text(clip(payload, 120)) if kind == "final" else "",
                    "completion_metadata": completion_metadata,
                    "duration_ms": int((time.monotonic() - model_started_at) * 1000),
                    **({"payload": payload} if trace_detail else {}),
                },
            )

            if kind == "tool":
                if finalizing and not (agent.tool_protocol == "native" and isinstance(raw, ModelResponse) and raw.tool_calls):
                    finish_iteration("finalization_tool_rejected", next_step="stop")
                    break
                for position, call in enumerate(calls, start=1):
                    # 核对本次 ask 的累计步数。结构无效或超额的调用仍配对返回结果。
                    valid = "args" in call
                    executed = valid and task_state.tool_steps < agent.max_steps
                    if executed:
                        tool_steps += 1
                        task_state.record_tool(call["name"])
                    name = call.get("name", "")
                    args = call.get("args", {})
                    # native 协议必须使用服务端返回的 call_id，结果才能和调用配对；
                    # text 协议没有 call_id，兜底 id 只用于本地关联。兜底 id 带上
                    # 调用在本轮的序号：同一轮里有多个调用都缺 id 时才不会撞在一起。
                    call_id = str(
                        call.get("call_id") or f"{task_state.run_id}:iteration:{task_state.attempts:04d}:tool:{position}"
                    )
                    # 请求事件始终落盘，才能区分"模型请求了工具"和"工具实际执行"；
                    # 参数正文只在详细采集时记录，基础 Trace 保持精简。
                    agent.emit_trace(task_state, "tool_requested", {
                        "name": name,
                        "call_id": call_id,
                        "tool_call_id": call_id,
                        **({"args": args} if trace_detail else {}),
                    })
                    tool_started_at = time.monotonic()
                    agent._active_trace_tool_call = {
                        "tool_call_id": call_id,
                        "model_request_id": f"{task_state.run_id}:model:{task_state.attempts:04d}",
                    }
                    try:
                        if executed:
                            tool_result = agent.execute_tool(name, args)
                            result = tool_result.content
                            is_error = tool_result.metadata.get("tool_status") != "ok"
                            tool_metadata = dict(tool_result.metadata or {})
                        elif valid:
                            result = f'Tool call "{name}" was not executed: the tool-call budget is exhausted.'
                            is_error = True
                            tool_metadata = {"tool_status": "rejected", "tool_error_code": "tool_step_limit"}
                        else:
                            result = call["content"]
                            is_error = True
                            tool_metadata = {"tool_status": "rejected", "tool_error_code": "invalid_tool_call"}
                    finally:
                        agent._active_trace_tool_call = None
                    agent.record(
                        {
                            "role": "tool",
                            "name": name,
                            "args": args,
                            "content": result,
                            "metadata": tool_metadata,
                            "call_id": call_id,
                            # 记下这个调用属于第几轮。重复检查靠它区分“同一轮里的
                            # 两个调用”和“连续两轮重复同一个调用”。
                            "iteration": task_state.attempts,
                            "created_at": now(),
                        }
                    )
                    agent.record_native_tool_observation(call_id, name, result, is_error=is_error)
                    agent.emit_trace(
                        task_state,
                        "tool_executed",
                        {
                            "name": name,
                            "args": args,
                            "call_id": call_id,
                            "tool_call_id": call_id,
                            "result": result if trace_detail else clip(result, 500),
                            "duration_ms": int((time.monotonic() - tool_started_at) * 1000),
                            **({"verbose": True} if trace_detail else {}),
                            **tool_metadata,
                        },
                    )
                # 原生续接可能跨 ask 保留。收尾轮补齐拒绝结果后再停止。
                if finalizing:
                    finish_iteration("finalization_tool_rejected", next_step="stop")
                    break
                # 一轮的全部调用都执行完才建检查点：崩溃恢复的最小单位是“整轮”。
                agent.run_store.write_task_state(task_state)
                checkpoint = agent.create_checkpoint(task_state, user_message, trigger="tool_executed")
                agent.run_store.write_task_state(task_state)
                agent.emit_trace(
                    task_state,
                    "checkpoint_created",
                    {
                        "checkpoint_id": checkpoint["checkpoint_id"],
                        "trigger": "tool_executed",
                    },
                )
                finish_iteration(
                    "tool",
                    tool_call_id=str(calls[-1].get("call_id") or ""),
                    tool_name=calls[-1].get("name", ""),
                    next_step="context",
                )
                continue

            if kind == "retry":
                agent.record({"role": "assistant", "content": payload, "created_at": now()})
                agent.run_store.write_task_state(task_state)
                finish_iteration("retry", next_step="model")
                if finalizing:
                    break
                continue

            final = str(payload or "").strip()
            agent.record({"role": "assistant", "content": final, "created_at": now()})
            agent.clear_native_tool_state()
            task_state.finish_success(final)
            agent.promote_durable_memory(user_message, final)
            # 普通 CLI 运行没有独立 Verifier，不能把最终回答写成验收通过。
            finish_iteration("final", next_step="run_finished", answer_preview=agent.redact_text(clip(final, 120)))
            checkpoint = agent.create_checkpoint(task_state, user_message, trigger="run_finished")
            agent.run_store.write_task_state(task_state)
            agent.emit_trace(
                task_state,
                "checkpoint_created",
                {
                    "checkpoint_id": checkpoint["checkpoint_id"],
                    "trigger": "run_finished",
                },
            )
            agent.maybe_inject_fault("after_checkpoint_before_final")
            agent.emit_trace(
                task_state,
                "run_finished",
                {
                    "status": task_state.status,
                    "stop_reason": task_state.stop_reason,
                    "final_answer": final,
                    "run_duration_ms": int((time.monotonic() - run_started_at) * 1000),
                },
            )
            agent.run_store.write_report(task_state, agent.redact_artifact(agent.build_report(task_state)))
            return final

        if attempts >= max_attempts and tool_steps < agent.max_steps:
            final = "Stopped after too many malformed model responses without a valid tool call or final answer."
            task_state.stop_retry_limit(final)
        else:
            final = "Stopped after reaching the step limit without a final answer."
            task_state.stop_step_limit(final)
        agent.record({"role": "assistant", "content": final, "created_at": now()})
        agent.promote_durable_memory(user_message, final)
        finish_iteration("stopped", reason=task_state.stop_reason)
        agent.run_store.write_task_state(task_state)
        checkpoint = agent.create_checkpoint(task_state, user_message, trigger=task_state.stop_reason or "run_stopped")
        agent.emit_trace(
            task_state,
            "checkpoint_created",
            {
                "checkpoint_id": checkpoint["checkpoint_id"],
                "trigger": task_state.stop_reason or "run_stopped",
            },
        )
        agent.emit_trace(
            task_state,
            "run_finished",
            {
                "status": task_state.status,
                "stop_reason": task_state.stop_reason,
                "final_answer": final,
                "run_duration_ms": int((time.monotonic() - run_started_at) * 1000),
            },
        )
        agent.run_store.write_report(task_state, agent.redact_artifact(agent.build_report(task_state)))
        return final

    def _stop_for_runtime_identity_mismatch(self, task_state, user_message, run_started_at):
        """运行环境（后端、模型、协议、步数预算等）和检查点不一致时停下。

        不请求模型，也不改任何文件。任务状态、Trace 事件和报告照常写，
        这样运行记录和评测都能读到停止原因。
        这里刻意不新建检查点：新检查点会记下“当前”的环境，把不一致盖掉，
        人什么都不改直接重试就会被放行。保留原检查点，不一致会一直在，
        直到人真的改回原配置。
        """
        agent = self.agent
        resume_state = agent.resume_state
        mismatches = list(resume_state.get("runtime_identity_mismatches", []) or [])
        fields = list(resume_state.get("runtime_identity_mismatch_fields", []) or [])

        agent.emit_trace(task_state, "runtime_identity_mismatch", {"fields": fields, "mismatches": mismatches})
        lines = [f"- {item['field']}: checkpoint={item['checkpoint']!r} current={item['current']!r}" for item in mismatches]
        final = (
            "Stopped because the runtime identity differs from the checkpoint and needs confirmation. "
            "No model request was made and no file was changed.\n"
            "Mismatched fields:\n" + ("\n".join(lines) if lines else "- " + ", ".join(fields))
        )
        task_state.stop(STOP_REASON_RUNTIME_IDENTITY_MISMATCH, final_answer=final)
        agent.record({"role": "assistant", "content": final, "created_at": now()})
        # 这次运行没有组装 prompt，但报告和基准验证器都从 prompt_metadata 读恢复状态。
        # 这里补上同样的字段，停下时和正常运行时读到的东西才一致。
        agent.last_prompt_metadata = {
            "resume_status": resume_state.get("status", CHECKPOINT_NONE_STATUS),
            "runtime_identity_mismatch_fields": fields,
            "runtime_identity_mismatches": mismatches,
            "stale_paths": list(resume_state.get("stale_paths", []) or []),
            "stale_summary_invalidations": int(resume_state.get("stale_summary_invalidations", 0) or 0),
        }
        agent.run_store.write_task_state(task_state)
        agent.emit_trace(
            task_state,
            "run_finished",
            {
                "status": task_state.status,
                "stop_reason": task_state.stop_reason,
                "final_answer": final,
                "run_duration_ms": int((time.monotonic() - run_started_at) * 1000),
            },
        )
        agent.run_store.write_report(task_state, agent.redact_artifact(agent.build_report(task_state)))
        return final
