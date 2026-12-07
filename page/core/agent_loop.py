"""编排一次 ask 的模型与工具循环，并在各阶段记录可恢复的运行状态。"""

import time
from functools import partial

from .context.manager import ProtectedContextOverflow
from .providers.tool_calling import ModelRequestError, ModelResponse
from .recovery.checkpoint import (
    CHECKPOINT_NONE_STATUS,
    CHECKPOINT_PARTIAL_STALE_STATUS,
    CHECKPOINT_WORKSPACE_MISMATCH_STATUS,
)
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
        """执行一次用户请求，直到得到最终回答或触发停止条件。"""
        agent = self.agent
        trace_detail = agent.trace_detail
        run_started_at = time.monotonic()
        task_state = self._start_run(user_message, trace_detail)

        # 调用方可能在构造 Page 后才写入检查点。开好运行目录再重新校验，
        # 即使不能继续，也有本次运行的停止记录。
        agent.resume_state = agent.evaluate_resume_state()
        task_state.resume_status = agent.resume_state.get("status", CHECKPOINT_NONE_STATUS)
        if task_state.resume_status == CHECKPOINT_WORKSPACE_MISMATCH_STATUS:
            return self._stop_for_runtime_identity_mismatch(task_state, run_started_at)

        # 调用进入工具闸口才消耗工具预算。轮次预算还覆盖 retry 和畸形响应。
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

        while attempts < max_attempts and (tool_steps < agent.max_steps or not finalization_attempted):
            # 工具槽耗尽后允许一次总结，保留已经得到的证据。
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
                prompt, prompt_metadata = self._prepare_prompt(task_state, user_message, finalizing)
            except ProtectedContextOverflow as exc:
                final = "Stopped because protected context exceeds the configured prompt budget."
                task_state.stop_context_overflow(final)
                agent.run_store.write_task_state(task_state)
                agent.emit_trace(
                    task_state,
                    "context_failed",
                    {"error_code": "protected_context_overflow", "error": str(exc)},
                )
                self._save_checkpoint(task_state, user_message, "protected_context_overflow")
                finish_iteration("context_failed", reason="protected_context_overflow")
                return self._finish_run(task_state, final, run_started_at)

            self._trace_prompt(task_state, prompt, prompt_metadata, finalizing, prompt_started_at, trace_detail)
            # 在发请求前留下此次文件版本变化或上下文裁剪的恢复依据。
            if prompt_metadata.get("resume_status") == CHECKPOINT_PARTIAL_STALE_STATUS:
                self._save_checkpoint(task_state, user_message, "freshness_mismatch", write_task_state=True)
            if prompt_metadata.get("budget_reductions"):
                self._save_checkpoint(task_state, user_message, "context_reduction", write_task_state=True)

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
                raw = self._complete_model(task_state, prompt, prompt_cache_key, prompt_cache_retention, trace_detail)
            except Exception as exc:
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
                self._save_checkpoint(task_state, user_message, failure_trigger)
                finish_iteration("model_failed", reason=type(exc).__name__)
                return self._finish_run(task_state, final, run_started_at)

            kind, payload, calls = self._parse_response(task_state, raw, prompt_metadata, model_started_at, trace_detail)
            if kind == "tool":
                if finalizing:
                    # 原生续接可能跨 ask 保留。这一轮也要给每个调用配对拒绝结果。
                    if agent.tool_protocol == "native" and isinstance(raw, ModelResponse) and raw.tool_calls:
                        self._execute_tool_batch(task_state, calls, trace_detail)
                    finish_iteration("finalization_tool_rejected", next_step="stop")
                    break
                tool_steps += self._execute_tool_batch(task_state, calls, trace_detail)

                # 一轮结果全部回填后才更新 Checkpoint。Journal 仍逐个记录副作用。
                agent.run_store.write_task_state(task_state)
                self._save_checkpoint(task_state, user_message, "tool_executed", write_task_state=True)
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
            self._save_checkpoint(task_state, user_message, "run_finished", write_task_state=True)
            agent.maybe_inject_fault("after_checkpoint_before_final")
            return self._finish_run(task_state, final, run_started_at)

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
        self._save_checkpoint(task_state, user_message, task_state.stop_reason or "run_stopped")
        return self._finish_run(task_state, final, run_started_at)

    def _start_run(self, user_message, trace_detail):
        agent = self.agent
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
        return task_state

    def _prepare_prompt(self, task_state, user_message, finalizing):
        agent = self.agent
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
        return prompt, prompt_metadata

    def _trace_prompt(self, task_state, prompt, prompt_metadata, finalizing, prompt_started_at, trace_detail):
        agent = self.agent
        agent.emit_trace(
            task_state,
            "prompt_built",
            {
                "prompt_metadata": prompt_metadata,
                "duration_ms": int((time.monotonic() - prompt_started_at) * 1000),
            },
        )
        if trace_detail:
            agent.emit_trace(task_state, "prompt_rendered", {
                "attempts": task_state.attempts,
                "tool_protocol": agent.tool_protocol,
                # 原生续接可能只发工具结果，实际请求体另见 HTTP Trace。
                "prompt_source": "local_render",
                "section_order": prompt_metadata.get("section_order", []),
                "sections": prompt_metadata.get("sections", {}),
                "prompt": prompt,
                "finalization_only": finalizing,
            })

    def _complete_model(self, task_state, prompt, prompt_cache_key, prompt_cache_retention, trace_detail):
        agent = self.agent
        model_kwargs = agent.model_request_kwargs()
        # 按调用绑定 run，子 Agent 共享客户端时也不会写错日志文件。
        if trace_detail and getattr(agent.model_client, "supports_http_trace", False):
            model_kwargs["trace_callback"] = partial(agent.emit_trace, task_state)
        return agent.model_client.complete(
            prompt,
            agent.max_new_tokens,
            prompt_cache_key=prompt_cache_key,
            prompt_cache_retention=prompt_cache_retention,
            **model_kwargs,
        )

    def _parse_response(self, task_state, raw, prompt_metadata, model_started_at, trace_detail):
        agent = self.agent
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
        return kind, payload, calls

    def _execute_tool_batch(self, task_state, calls, trace_detail):
        """按模型给出的顺序执行调用，并把每个结果回填到历史和原生续接状态。"""
        agent = self.agent
        tool_steps = 0
        for position, call in enumerate(calls, start=1):
            # 核对本次 ask 的累计步数。结构无效或超额的调用仍配对返回结果。
            valid = "args" in call
            executed = valid and task_state.tool_steps < agent.max_steps
            if executed:
                tool_steps += 1
                task_state.record_tool(call["name"])
            name = call.get("name", "")
            args = call.get("args", {})
            # 有服务端 ID 时沿用它。否则按本轮位置生成本地关联 ID。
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
        return tool_steps

    def _save_checkpoint(self, task_state, user_message, trigger, *, write_task_state=False):
        agent = self.agent
        checkpoint = agent.create_checkpoint(task_state, user_message, trigger=trigger)
        if write_task_state:
            agent.run_store.write_task_state(task_state)
        agent.emit_trace(
            task_state,
            "checkpoint_created",
            {"checkpoint_id": checkpoint["checkpoint_id"], "trigger": trigger},
        )

    def _finish_run(self, task_state, final, run_started_at):
        agent = self.agent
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

    def _stop_for_runtime_identity_mismatch(self, task_state, run_started_at):
        """运行环境（后端、模型、协议、步数预算等）和检查点不一致时停下。

        仍保存 TaskState、Trace 和报告。保留原检查点，让后续运行
        继续对照中断时的环境，直到用户恢复原配置。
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
        return self._finish_run(task_state, final, run_started_at)
