# S1 第一批完整改动

[返回实施记录](2026-12-04-01-s1-run-chain-fixes.md)

比较基线为执行前 `master` 的 `18152d8a7c3a85565ddfe25737679c29a437f279`。只包含这次执行的改动。

执行前工作区已有的改动（`.gitignore`、`AGENTS.md`、`CLAUDE.md`、`docs/README.md`、`docs/roadmap/roadmap-v2.md`）不在本文里。

`README.md` 的差异里有两处是执行前就有的：第 5 行和文末的参考项目链接。其余是这个 Plan 的改动。

`artifacts/repro/` 下的两个复现脚本也被更新了文案和检查位置，但那个目录被 Git 忽略，没有差异可列。

以文本行展示差异。Build Log 和本文是审阅产物，独立于下面的代码补丁。

# 模型接入

### `page/core/providers/tool_calling.py`

[查看文件](../../page/core/providers/tool_calling.py)

回复对象加结束原因字段；新增带类别的请求异常和错误分类函数。

````diff
@@ -31,6 +31,36 @@ class ModelResponse:
     tool_calls: list[ToolCall] = field(default_factory=list)
     continuation: dict = field(default_factory=dict)
     metadata: dict = field(default_factory=dict)
+    # 服务端给的结束原因，原样透传（Anthropic 是 max_tokens / end_turn / ...，
+    # OpenAI Responses 是 incomplete_details.reason 的取值，如 max_output_tokens）。
+    # runtime 只认“被截断”，其余当正常结束。
+    stop_reason: str = ""
+
+
+class ModelRequestError(RuntimeError):
+    """带类别的模型请求失败，让循环能按类别决定怎么停。
+
+    category 取三种值：
+    - auth：密钥或余额问题（401/402），人要介入；
+    - request：请求本身被服务端拒绝（其余 4xx），重试没有意义；
+    - transient：等一等能好（429、5xx、网络错误），适配器内重试，
+      重试耗尽仍然失败时抛出，循环按“模型出错”处理。
+    """
+
+    def __init__(self, message, category="transient", status_code=None):
+        super().__init__(message)
+        self.category = category
+        self.status_code = status_code
+
+
+def classify_http_error(status_code):
+    # 401/402 是“人要介入”：换密钥、充值。429 和 5xx 等一等能好。
+    # 其余 4xx 才是请求本身有问题，重试没有意义。
+    if status_code in {401, 402}:
+        return "auth"
+    if status_code == 429 or status_code >= 500:
+        return "transient"
+    return "request"
 
 
 def parse_json_arguments(value):
````

### `page/core/providers/clients.py`

[查看文件](../../page/core/providers/clients.py)

两个适配器取出结束原因；HTTP 错误按类别抛出；429 也重试并尊重 retry-after。

````diff
@@ -7,20 +7,66 @@ runtime 只关心一件事：给我一个 prompt，我拿回一段文本。
 
 import json
 import time
+from datetime import datetime, timezone
 from http.client import RemoteDisconnected
 import urllib.error
 import urllib.parse
 import urllib.request
 
 from .tool_calling import (
+    ModelRequestError,
     ModelResponse,
     anthropic_tool_calls,
     anthropic_tool_definitions,
+    classify_http_error,
     openai_tool_calls,
     openai_tool_definitions,
 )
 
 OPENAI_COMPATIBLE_USER_AGENT = "page/0.1"
+MAX_ATTEMPTS = 3
+MAX_RETRY_AFTER_SECONDS = 60
+
+
+def retry_delay_seconds(exc, attempt):
+    """返回这次失败后该等多少秒再重试；返回 None 表示不要再重试。
+
+    等待时间优先用服务端的 Retry-After（秒数或 HTTP 日期），没有就翻倍递增：
+    0.5 秒起，封顶 8 秒。服务端要求等超过 60 秒时直接放弃，不让一次请求卡太久。
+    只对“等一等能好”的错误返回等待时间：带状态码时必须是 5xx 或 429，
+    网络错误没有状态码，按可重试处理。
+    """
+    status = getattr(exc, "code", None)
+    if status is not None and classify_http_error(status) != "transient":
+        return None
+    if attempt >= MAX_ATTEMPTS - 1:
+        return None
+    retry_after = None
+    headers = getattr(exc, "headers", None)
+    if headers is not None:
+        raw = headers.get("Retry-After") if hasattr(headers, "get") else None
+        if raw:
+            retry_after = _parse_retry_after(str(raw).strip())
+    if retry_after is None:
+        retry_after = min(8.0, 0.5 * (attempt + 1))
+    if retry_after > MAX_RETRY_AFTER_SECONDS:
+        return None
+    return retry_after
+
+
+def _parse_retry_after(value):
+    # Retry-After 可以是秒数，也可以是一个 HTTP 日期。解析不了就返回 None。
+    try:
+        return float(value)
+    except ValueError:
+        pass
+    try:
+        from email.utils import parsedate_to_datetime
+
+        target = parsedate_to_datetime(value)
+        return max(0.0, (target - datetime.now(timezone.utc)).total_seconds())
+    except Exception:
+        return None
 
 
 def _trace_http(callback, event, url, attempt, **payload):
@@ -353,7 +399,7 @@ class OpenAICompatibleModelClient:
             headers=headers,
             method="POST",
         )
-        attempts = 3
+        attempts = MAX_ATTEMPTS
         for attempt in range(attempts):
             _trace_http(trace_callback, "model_http_request", request.full_url, attempt + 1, body=payload)
             try:
@@ -372,19 +418,25 @@ class OpenAICompatibleModelClient:
                     trace_callback, "model_http_response", request.full_url, attempt + 1,
                     status=exc.code, body=body,
                 )
-                if exc.code >= 500 and attempt < attempts - 1:
-                    time.sleep(0.5 * (attempt + 1))
+                delay = retry_delay_seconds(exc, attempt)
+                if delay is not None:
+                    time.sleep(delay)
                     continue
-                raise RuntimeError(f"OpenAI-compatible request failed with HTTP {exc.code}: {body}") from exc
+                raise ModelRequestError(
+                    f"OpenAI-compatible request failed with HTTP {exc.code}: {body}",
+                    category=classify_http_error(exc.code),
+                    status_code=exc.code,
+                ) from exc
             except (urllib.error.URLError, RemoteDisconnected) as exc:
                 _trace_http(trace_callback, "model_http_error", request.full_url, attempt + 1, error=str(exc))
                 if attempt < attempts - 1:
-                    time.sleep(0.5 * (attempt + 1))
+                    time.sleep(min(8.0, 0.5 * (attempt + 1)))
                     continue
-                raise RuntimeError(
+                raise ModelRequestError(
                     "Could not reach the OpenAI-compatible backend.\n"
                     f"Base URL: {self.base_url}\n"
-                    f"Model: {self.model}"
+                    f"Model: {self.model}",
+                    category="transient",
                 ) from exc
             except OSError as exc:
                 _trace_http(trace_callback, "model_http_error", request.full_url, attempt + 1, error=str(exc))
@@ -409,6 +461,7 @@ class OpenAICompatibleModelClient:
                     tool_calls=openai_tool_calls(response_data),
                     continuation={"response_id": str(response_data.get("id", ""))},
                     metadata=dict(self.last_completion_metadata),
+                    stop_reason=_openai_stop_reason(response_data),
                 )
             if text:
                 return text
@@ -435,10 +488,20 @@ class OpenAICompatibleModelClient:
                 tool_calls=openai_tool_calls(data),
                 continuation={"response_id": str(data.get("id", ""))},
                 metadata=dict(self.last_completion_metadata),
+                stop_reason=_openai_stop_reason(data),
             )
         return text
 
 
+def _openai_stop_reason(data):
+    # Responses API 没有 stop_reason 字段。只有 status 为 incomplete 时才说明
+    # 输出没写完（多数是 max_output_tokens），此时取出具体原因。
+    if data.get("status") != "incomplete":
+        return ""
+    details = data.get("incomplete_details") or {}
+    return str(details.get("reason") or "incomplete")
+
+
 def _extract_anthropic_text(data):
     # print(data)
     for item in data.get("content", []):
@@ -526,7 +589,7 @@ class AnthropicCompatibleModelClient:
             headers=headers,
             method="POST",
         )
-        attempts = 3
+        attempts = MAX_ATTEMPTS
         last_content_types = []
         for attempt in range(attempts):
             _trace_http(trace_callback, "model_http_request", request.full_url, attempt + 1, body=payload)
@@ -543,19 +606,25 @@ class AnthropicCompatibleModelClient:
                     trace_callback, "model_http_response", request.full_url, attempt + 1,
                     status=exc.code, body=body,
                 )
-                if exc.code >= 500 and attempt < attempts - 1:
-                    time.sleep(0.5 * (attempt + 1))
+                delay = retry_delay_seconds(exc, attempt)
+                if delay is not None:
+                    time.sleep(delay)
                     continue
-                raise RuntimeError(f"Anthropic-compatible request failed with HTTP {exc.code}: {body}") from exc
+                raise ModelRequestError(
+                    f"Anthropic-compatible request failed with HTTP {exc.code}: {body}",
+                    category=classify_http_error(exc.code),
+                    status_code=exc.code,
+                ) from exc
             except (urllib.error.URLError, RemoteDisconnected) as exc:
                 _trace_http(trace_callback, "model_http_error", request.full_url, attempt + 1, error=str(exc))
                 if attempt < attempts - 1:
-                    time.sleep(0.5 * (attempt + 1))
+                    time.sleep(min(8.0, 0.5 * (attempt + 1)))
                     continue
-                raise RuntimeError(
+                raise ModelRequestError(
                     "Could not reach the Anthropic-compatible backend.\n"
                     f"Base URL: {self.base_url}\n"
-                    f"Model: {self.model}"
+                    f"Model: {self.model}",
+                    category="transient",
                 ) from exc
             except OSError as exc:
                 _trace_http(trace_callback, "model_http_error", request.full_url, attempt + 1, error=str(exc))
@@ -582,6 +651,7 @@ class AnthropicCompatibleModelClient:
                         "messages": messages + [{"role": "assistant", "content": content}]
                     },
                     metadata=dict(self.last_completion_metadata),
+                    stop_reason=str(data.get("stop_reason") or ""),
                 )
             if text:
                 return text
````

## 运行时与循环

### `page/core/runtime.py`

[查看文件](../../page/core/runtime.py)

判定函数返回按调用顺序排好的列表；工具结果改成追加；去掉每轮的全量对账；默认协议改 native。

````diff
@@ -49,6 +49,9 @@ DURABLE_MEMORY_LINE_PATTERNS = (
 )
 SECRET_SHAPED_TEXT_PATTERN = re.compile(r"(?i)(\b(api[_ -]?key|token|secret|password)\b|sk-[A-Za-z0-9_-]{6,})")
 TRACE_SCHEMA_VERSION = "page-trace-v2"
+# 服务端表示“输出没写完”的结束原因。Anthropic 用 max_tokens，
+# OpenAI Responses 用 incomplete_details.reason 的取值。
+TRUNCATED_STOP_REASONS = {"max_tokens", "max_output_tokens"}
 
 __all__ = ["Page", "SessionStore"]
 
@@ -71,7 +74,7 @@ class Page:
         secret_env_names=None,
         feature_flags=None,
         allowed_tools=None,
-        tool_protocol="text",
+        tool_protocol="native",
         resume_mode="guarded",
         fault_injection=None,
         trace_detail=False,
@@ -92,7 +95,7 @@ class Page:
         if feature_flags:
             self.feature_flags.update({str(key): bool(value) for key, value in feature_flags.items()})
         self.allowed_tools = self._normalize_allowed_tools(allowed_tools)
-        self.tool_protocol = str(tool_protocol or "text").strip().lower()
+        self.tool_protocol = str(tool_protocol or "native").strip().lower()
         if self.tool_protocol not in {"text", "native"}:
             raise ValueError("tool_protocol must be 'text' or 'native'")
         self.resume_mode = str(resume_mode or "guarded").strip().lower()
@@ -191,6 +194,7 @@ class Page:
                 "status": "blind-unchecked",
                 "stale_paths": [],
                 "runtime_identity_mismatch_fields": [],
+                "runtime_identity_mismatches": [],
                 "stale_summary_invalidations": 0,
             }
             self.session["resume_state"] = state
@@ -301,17 +305,17 @@ class Page:
     def record_native_tool_observation(self, call_id, name, content, is_error=False):
         if self.tool_protocol != "native":
             return
-        # 当前一轮只有一个调用，所以这里是替换而非追加；
-        # 支持同轮多调用时必须改成按调用顺序累积。
+        # 一轮可以有多个调用，结果按执行顺序追加。accept_model_response 会先把
+        # 列表清空，所以这里积累的正好是“当前这一轮”的全部结果。
         state = self.session.setdefault("native_tool_state", {})
-        state["observations"] = [
+        state.setdefault("observations", []).append(
             ToolObservation(
                 call_id=str(call_id or ""),
                 name=str(name or ""),
                 content=str(content),
                 is_error=bool(is_error),
             ).to_dict()
-        ]
+        )
         self.session_path = self.session_store.save(self.session)
 
     def clear_native_tool_state(self):
@@ -420,8 +424,10 @@ class Page:
 
     def _build_prompt_and_metadata(self, user_message):
         refresh = self.refresh_prefix()
+        # 这里只重新评估恢复状态，不重做全量对账：对账要把所有相关文件重读一遍
+        # 算版本，而运行中途绝大多数轮次没发生过中断。全量对账只在构造时
+        # （启动和恢复）做一次；每个工具执行前的单条对账（preflight）不受影响。
         self.resume_state = self.evaluate_resume_state()
-        self.recovery_decision = self.action_journal.reconcile_all(self.resume_state.get("status", ""))
         prompt, metadata = self.context_manager.build(user_message)
         history = list(self.session.get("history", []))
         tool_history = [item for item in history if item.get("role") == "tool"]
@@ -684,11 +690,16 @@ class Page:
 
     def repeated_tool_call(self, name, args):
         # agent 很常见的一种坏循环，是在没有新信息的情况下反复发起同一调用。
-        # 这里只比对最近两条记录，能挡住 A,A，但挡不住 A,B,A 交替重复。
+        # 只比对最近两条，能挡住 A,A，但挡不住 A,B,A 交替重复。
+        # 一轮可以有多个调用，所以最近两条必须来自不同的轮次才算重复：
+        # 同一轮里读两次同一个文件，不代表模型在原地打转。
         tool_events = [item for item in self.session["history"] if item["role"] == "tool"]
         if len(tool_events) < 2:
             return False
         recent = tool_events[-2:]
+        same_turn = recent[0].get("iteration") is not None and recent[0].get("iteration") == recent[1].get("iteration")
+        if same_turn:
+            return False
         return all(item["name"] == name and item["args"] == args for item in recent)
 
     @staticmethod
@@ -722,6 +733,11 @@ class Page:
             "redacted_env": self.detected_secret_env_summary(),
             "action_journal": self.redact_artifact(self.action_journal.summary()),
             "recovery_decision": self.redact_artifact(dict(self.recovery_decision)),
+            # 恢复时发现环境不一致会直接停下，这时没有组装 prompt，
+            # 所以不一致的字段和两边的值要单独写进报告，不能只放在 prompt_metadata 里。
+            "resume_status": self.resume_state.get("status", CHECKPOINT_NONE_STATUS),
+            "runtime_identity_mismatch_fields": list(self.resume_state.get("runtime_identity_mismatch_fields", [])),
+            "runtime_identity_mismatches": list(self.resume_state.get("runtime_identity_mismatches", [])),
             "tool_protocol": self.tool_protocol,
             "tool_signature": self.tool_signature(),
             "provider": getattr(self.model_client, "provider_name", type(self.model_client).__name__),
@@ -858,26 +874,53 @@ class Page:
     def parse_model_response(self, raw):
         if not isinstance(raw, ModelResponse):
             return self.parse(raw)
-        # 当前原生路径只支持一轮一个工具调用；多调用会让整轮进入 retry，
-        # 而不是部分执行。S1 要在这里放开有界、可配对的多调用。
-        if len(raw.tool_calls) > 1:
-            return "retry", self.retry_notice("parallel tool calls are not supported")
+        # 原生路径一轮可以有多个调用。每个调用单独做结构检查：合格的进执行
+        # 列表，不合格的不执行但要回一条错误结果，保证“调用数 = 结果数”。
         if raw.tool_calls:
-            call = raw.tool_calls[0]
-            if not call.name:
-                return "retry", self.retry_notice("native tool call is missing a tool name")
-            if not call.call_id:
-                return "retry", self.retry_notice("native tool call is missing a call id")
-            return "tool", {
-                "name": call.name,
-                "args": dict(call.arguments),
-                "call_id": call.call_id,
-            }
+            return "tool", self.plan_native_calls(raw)
         text = str(raw.text or "").strip()
         if text:
             return self.parse(text)
         return "retry", self.retry_notice("native response contained neither a tool call nor text")
 
+    def plan_native_calls(self, raw):
+        """把一轮原生回复变成按调用顺序排好的执行计划。
+
+        返回一个列表，每个模型调用对应一项，顺序与模型给出的顺序一致：
+        - 合格的调用：{"call_id", "name", "args"}，由循环执行；
+        - 不合格的调用：{"call_id", "name", "content", "is_error": True}，
+          循环不执行，直接把 content 作为这个调用的结果记下去。
+        回复被输出上限截断时，里面所有调用都不执行。
+        """
+        truncated = str(raw.stop_reason or "") in TRUNCATED_STOP_REASONS
+        plan = []
+        for call in raw.tool_calls:
+            problem = ""
+            if truncated:
+                problem = "the model response was truncated by the output limit"
+            elif not call.name:
+                problem = "the tool name is missing"
+            elif not call.call_id:
+                problem = "the call id is missing"
+            if not problem:
+                plan.append({"call_id": call.call_id, "name": call.name, "args": dict(call.arguments)})
+                continue
+            # 固定格式的错误结果：先说没执行和原因，再给下一步建议。
+            advice = (
+                "Send the call again with a complete payload."
+                if truncated
+                else "Send the call again with the required fields."
+            )
+            plan.append(
+                {
+                    "call_id": str(call.call_id or ""),
+                    "name": str(call.name or "unknown"),
+                    "content": f'Tool call "{call.name or "unknown"}" was not executed: {problem}. {advice}',
+                    "is_error": True,
+                }
+            )
+        return plan
+
     @staticmethod
     def retry_notice(problem=None):
         prefix = "Runtime notice"
````

### `page/core/agent_loop.py`

[查看文件](../../page/core/agent_loop.py)

按列表顺序执行调用；环境不一致时停下；模型请求失败按类别给停止原因。

````diff
@@ -5,11 +5,34 @@ import time
 
 from .recovery.checkpoint import CHECKPOINT_NONE_STATUS, CHECKPOINT_PARTIAL_STALE_STATUS, CHECKPOINT_WORKSPACE_MISMATCH_STATUS
 from .context.manager import ProtectedContextOverflow
-from .providers.tool_calling import ModelResponse
-from .task_state import TaskState
+from .providers.tool_calling import ModelRequestError, ModelResponse
+from .task_state import (
+    STOP_REASON_AUTH_OR_BALANCE_ERROR,
+    STOP_REASON_REQUEST_REJECTED,
+    STOP_REASON_RUNTIME_IDENTITY_MISMATCH,
+    TaskState,
+)
 from .workspace import clip, now
 
 
+def _describe_model_failure(exc):
+    """把模型请求的异常翻译成（停止原因, 给人看的说明）。
+
+    只处理有明确类别的两种：auth（密钥或余额）和 request（请求被拒）。
+    其余情况（包括重试耗尽的 transient 和普通异常）返回空停止原因，
+    调用方按“模型出错”处理。
+    """
+    if not isinstance(exc, ModelRequestError):
+        return "", ""
+    if exc.category == "auth":
+        if exc.status_code == 402:
+            return STOP_REASON_AUTH_OR_BALANCE_ERROR, "the model account ran out of credits (HTTP 402)"
+        return STOP_REASON_AUTH_OR_BALANCE_ERROR, "the API key was rejected (HTTP 401)"
+    if exc.category == "request":
+        return STOP_REASON_REQUEST_REJECTED, f"the model provider rejected the request (HTTP {exc.status_code})"
+    return "", ""
+
+
 class AgentLoop:
     def __init__(self, agent):
         self.agent = agent
@@ -42,6 +65,13 @@ class AgentLoop:
             dict(getattr(agent, "recovery_decision", {}) or {}),
         )
 
+        # 进入一次运行时重新评估恢复状态。评测脚本是先建好 agent 再写入检查点的，
+        # 只信构造时的结论会漏掉这种情况。运行目录此时已建好，停下时能留下记录。
+        agent.resume_state = agent.evaluate_resume_state()
+        task_state.resume_status = agent.resume_state.get("status", CHECKPOINT_NONE_STATUS)
+        if task_state.resume_status == CHECKPOINT_WORKSPACE_MISMATCH_STATUS:
+            return self._stop_for_runtime_identity_mismatch(task_state, user_message, run_started_at)
+
         # 工具预算按“实际执行次数”计；attempts 还包含 retry 和畸形响应，
         # 是防止模型空转的独立上限，两者不能合并。
         tool_steps = 0
@@ -170,24 +200,6 @@ class AgentLoop:
                         "trigger": "freshness_mismatch",
                     },
                 )
-            elif prompt_metadata.get("resume_status") == CHECKPOINT_WORKSPACE_MISMATCH_STATUS:
-                agent.emit_trace(
-                    task_state,
-                    "runtime_identity_mismatch",
-                    {
-                        "fields": list(prompt_metadata.get("runtime_identity_mismatch_fields", [])),
-                    },
-                )
-                checkpoint = agent.create_checkpoint(task_state, user_message, trigger="workspace_mismatch")
-                agent.run_store.write_task_state(task_state)
-                agent.emit_trace(
-                    task_state,
-                    "checkpoint_created",
-                    {
-                        "checkpoint_id": checkpoint["checkpoint_id"],
-                        "trigger": "workspace_mismatch",
-                    },
-                )
             if prompt_metadata.get("budget_reductions"):
                 checkpoint = agent.create_checkpoint(task_state, user_message, trigger="context_reduction")
                 agent.run_store.write_task_state(task_state)
@@ -228,8 +240,17 @@ class AgentLoop:
                     **model_kwargs,
                 )
             except Exception as exc:
-                final = f"Stopped because the model request failed: {type(exc).__name__}."
-                task_state.stop_model_error(final)
+                # 新异常带类别：按类别给出明确的停止原因和人能看懂的说明。
+                # 密钥错误（401）和余额不足（402）用状态码区分。其余异常保持
+                # “模型出错”的原有处理。
+                stop_reason, detail = _describe_model_failure(exc)
+                if stop_reason:
+                    final = f"Stopped because {detail}. Fix the configuration and run again."
+                    task_state.stop_model_request(stop_reason, final)
+                else:
+                    final = f"Stopped because the model request failed: {type(exc).__name__}."
+                    task_state.stop_model_error(final)
+                failure_trigger = stop_reason or "model_error"
                 agent.run_store.write_task_state(task_state)
                 agent.emit_trace(
                     task_state,
@@ -240,11 +261,11 @@ class AgentLoop:
                         "duration_ms": int((time.monotonic() - model_started_at) * 1000),
                     },
                 )
-                checkpoint = agent.create_checkpoint(task_state, user_message, trigger="model_error")
+                checkpoint = agent.create_checkpoint(task_state, user_message, trigger=failure_trigger)
                 agent.emit_trace(
                     task_state,
                     "checkpoint_created",
-                    {"checkpoint_id": checkpoint["checkpoint_id"], "trigger": "model_error"},
+                    {"checkpoint_id": checkpoint["checkpoint_id"], "trigger": failure_trigger},
                 )
                 finish_iteration("model_failed", reason=type(exc).__name__)
                 agent.emit_trace(
@@ -277,12 +298,15 @@ class AgentLoop:
             agent.last_completion_metadata = completion_metadata
             agent.last_prompt_metadata = prompt_metadata
             kind, payload = agent.parse_model_response(raw)
+            # text 协议返回单个调用字典，native 协议返回按顺序排好的调用列表。
+            # 统一成列表，下面只处理一种形状。
+            calls = payload if isinstance(payload, list) else ([payload] if kind == "tool" else [])
             agent.emit_trace(
                 task_state,
                 "model_parsed",
                 {
                     "kind": kind,
-                    "tool_name": payload.get("name", "") if kind == "tool" and isinstance(payload, dict) else "",
+                    "tool_name": calls[0].get("name", "") if calls else "",
                     "answer_preview": agent.redact_text(clip(payload, 120)) if kind == "final" else "",
                     "completion_metadata": completion_metadata,
                     "duration_ms": int((time.monotonic() - model_started_at) * 1000),
@@ -294,64 +318,77 @@ class AgentLoop:
                 if finalizing:
                     finish_iteration("finalization_tool_rejected", next_step="stop")
                     break
-                # 当前协议一轮只消费一个工具调用；同轮多调用的顺序执行在 S1 改造。
-                tool_steps += 1
-                name = payload.get("name", "")
-                args = payload.get("args", {})
-                # text 协议没有 Provider call_id，兜底 id 只用于本地关联；
-                # native 协议必须使用服务端返回的 call_id。
-                call_id = str(payload.get("call_id") or f"{task_state.run_id}:iteration:{task_state.attempts:04d}:tool:1")
-                task_state.record_tool(name)
-                # 请求事件始终落盘，才能区分"模型请求了工具"和"工具实际执行"；
-                # 参数正文只在详细采集时记录，基础 Trace 保持精简。
-                agent.emit_trace(task_state, "tool_requested", {
-                    "name": name,
-                    "call_id": call_id,
-                    "tool_call_id": call_id,
-                    **({"args": args} if trace_detail else {}),
-                })
-                tool_started_at = time.monotonic()
-                agent._active_trace_tool_call = {
-                    "tool_call_id": call_id,
-                    "model_request_id": f"{task_state.run_id}:model:{task_state.attempts:04d}",
-                }
-                try:
-                    tool_result = agent.execute_tool(name, args)
-                finally:
-                    agent._active_trace_tool_call = None
-                result = tool_result.content
-                agent.record(
-                    {
-                        "role": "tool",
+                for position, call in enumerate(calls, start=1):
+                    # 不合格的调用（结构有缺、或回复被截断）不执行，直接回错误结果；
+                    # 步数预算只算真正执行的调用。
+                    executed = "args" in call
+                    if executed:
+                        tool_steps += 1
+                        task_state.record_tool(call["name"])
+                    name = call.get("name", "")
+                    args = call.get("args", {})
+                    # native 协议必须使用服务端返回的 call_id，结果才能和调用配对；
+                    # text 协议没有 call_id，兜底 id 只用于本地关联。兜底 id 带上
+                    # 调用在本轮的序号：同一轮里有多个调用都缺 id 时才不会撞在一起。
+                    call_id = str(
+                        call.get("call_id") or f"{task_state.run_id}:iteration:{task_state.attempts:04d}:tool:{position}"
+                    )
+                    # 请求事件始终落盘，才能区分"模型请求了工具"和"工具实际执行"；
+                    # 参数正文只在详细采集时记录，基础 Trace 保持精简。
+                    agent.emit_trace(task_state, "tool_requested", {
                         "name": name,
-                        "args": args,
-                        "content": result,
-                        "metadata": dict(tool_result.metadata or {}),
                         "call_id": call_id,
-                        "created_at": now(),
+                        "tool_call_id": call_id,
+                        **({"args": args} if trace_detail else {}),
+                    })
+                    tool_started_at = time.monotonic()
+                    agent._active_trace_tool_call = {
+                        "tool_call_id": call_id,
+                        "model_request_id": f"{task_state.run_id}:model:{task_state.attempts:04d}",
                     }
-                )
-                agent.record_native_tool_observation(
-                    call_id,
-                    name,
-                    result,
-                    is_error=tool_result.metadata.get("tool_status") != "ok",
-                )
+                    try:
+                        if executed:
+                            tool_result = agent.execute_tool(name, args)
+                            result = tool_result.content
+                            is_error = tool_result.metadata.get("tool_status") != "ok"
+                            tool_metadata = dict(tool_result.metadata or {})
+                        else:
+                            result = call["content"]
+                            is_error = True
+                            tool_metadata = {"tool_status": "rejected", "tool_error_code": "invalid_tool_call"}
+                    finally:
+                        agent._active_trace_tool_call = None
+                    agent.record(
+                        {
+                            "role": "tool",
+                            "name": name,
+                            "args": args,
+                            "content": result,
+                            "metadata": tool_metadata,
+                            "call_id": call_id,
+                            # 记下这个调用属于第几轮。重复检查靠它区分“同一轮里的
+                            # 两个调用”和“连续两轮重复同一个调用”。
+                            "iteration": task_state.attempts,
+                            "created_at": now(),
+                        }
+                    )
+                    agent.record_native_tool_observation(call_id, name, result, is_error=is_error)
+                    agent.emit_trace(
+                        task_state,
+                        "tool_executed",
+                        {
+                            "name": name,
+                            "args": args,
+                            "call_id": call_id,
+                            "tool_call_id": call_id,
+                            "result": result if trace_detail else clip(result, 500),
+                            "duration_ms": int((time.monotonic() - tool_started_at) * 1000),
+                            **({"verbose": True} if trace_detail else {}),
+                            **tool_metadata,
+                        },
+                    )
+                # 一轮的全部调用都执行完才建检查点：崩溃恢复的最小单位是“整轮”。
                 agent.run_store.write_task_state(task_state)
-                agent.emit_trace(
-                    task_state,
-                    "tool_executed",
-                    {
-                        "name": name,
-                        "args": args,
-                        "call_id": call_id,
-                        "tool_call_id": call_id,
-                        "result": result if trace_detail else clip(result, 500),
-                        "duration_ms": int((time.monotonic() - tool_started_at) * 1000),
-                        **({"verbose": True} if trace_detail else {}),
-                        **dict(tool_result.metadata or {}),
-                    },
-                )
                 checkpoint = agent.create_checkpoint(task_state, user_message, trigger="tool_executed")
                 agent.run_store.write_task_state(task_state)
                 agent.emit_trace(
@@ -362,7 +399,12 @@ class AgentLoop:
                         "trigger": "tool_executed",
                     },
                 )
-                finish_iteration("tool", tool_call_id=call_id, tool_name=name, next_step="context")
+                finish_iteration(
+                    "tool",
+                    tool_call_id=str(calls[-1].get("call_id") or ""),
+                    tool_name=calls[-1].get("name", ""),
+                    next_step="context",
+                )
                 continue
 
             if kind == "retry":
@@ -435,3 +477,49 @@ class AgentLoop:
         )
         agent.run_store.write_report(task_state, agent.redact_artifact(agent.build_report(task_state)))
         return final
+
+    def _stop_for_runtime_identity_mismatch(self, task_state, user_message, run_started_at):
+        """运行环境（后端、模型、协议、步数预算等）和检查点不一致时停下。
+
+        不请求模型，也不改任何文件。任务状态、Trace 事件和报告照常写，
+        这样运行记录和评测都能读到停止原因。
+        这里刻意不新建检查点：新检查点会记下“当前”的环境，把不一致盖掉，
+        人什么都不改直接重试就会被放行。保留原检查点，不一致会一直在，
+        直到人真的改回原配置。
+        """
+        agent = self.agent
+        resume_state = agent.resume_state
+        mismatches = list(resume_state.get("runtime_identity_mismatches", []) or [])
+        fields = list(resume_state.get("runtime_identity_mismatch_fields", []) or [])
+
+        agent.emit_trace(task_state, "runtime_identity_mismatch", {"fields": fields, "mismatches": mismatches})
+        lines = [f"- {item['field']}: checkpoint={item['checkpoint']!r} current={item['current']!r}" for item in mismatches]
+        final = (
+            "Stopped because the runtime identity differs from the checkpoint and needs confirmation. "
+            "No model request was made and no file was changed.\n"
+            "Mismatched fields:\n" + ("\n".join(lines) if lines else "- " + ", ".join(fields))
+        )
+        task_state.stop(STOP_REASON_RUNTIME_IDENTITY_MISMATCH, final_answer=final)
+        agent.record({"role": "assistant", "content": final, "created_at": now()})
+        # 这次运行没有组装 prompt，但报告和基准验证器都从 prompt_metadata 读恢复状态。
+        # 这里补上同样的字段，停下时和正常运行时读到的东西才一致。
+        agent.last_prompt_metadata = {
+            "resume_status": resume_state.get("status", CHECKPOINT_NONE_STATUS),
+            "runtime_identity_mismatch_fields": fields,
+            "runtime_identity_mismatches": mismatches,
+            "stale_paths": list(resume_state.get("stale_paths", []) or []),
+            "stale_summary_invalidations": int(resume_state.get("stale_summary_invalidations", 0) or 0),
+        }
+        agent.run_store.write_task_state(task_state)
+        agent.emit_trace(
+            task_state,
+            "run_finished",
+            {
+                "status": task_state.status,
+                "stop_reason": task_state.stop_reason,
+                "final_answer": final,
+                "run_duration_ms": int((time.monotonic() - run_started_at) * 1000),
+            },
+        )
+        agent.run_store.write_report(task_state, agent.redact_artifact(agent.build_report(task_state)))
+        return final
````

### `page/core/task_state.py`

[查看文件](../../page/core/task_state.py)

新增三个停止原因和对应的停止方法。

````diff
@@ -17,6 +17,11 @@ STOP_REASON_FINAL_ANSWER_RETURNED = "final_answer_returned"
 STOP_REASON_STEP_LIMIT_REACHED = "step_limit_reached"
 STOP_REASON_RETRY_LIMIT_REACHED = "retry_limit_reached"
 STOP_REASON_MODEL_ERROR = "model_error"
+# 和 model_error 分开的三个停止原因：密钥/余额、请求被拒、运行环境不一致。
+# 便于运行后按原因统计，也让人一眼看出该处理什么。
+STOP_REASON_AUTH_OR_BALANCE_ERROR = "auth_or_balance_error"
+STOP_REASON_REQUEST_REJECTED = "request_rejected"
+STOP_REASON_RUNTIME_IDENTITY_MISMATCH = "runtime_identity_mismatch"
 STOP_REASON_TOOL_TIMEOUT = "tool_timeout"
 STOP_REASON_APPROVAL_DENIED = "approval_denied"
 STOP_REASON_DELEGATE_FAILED = "delegate_failed"
@@ -89,6 +94,11 @@ class TaskState:
     def stop_model_error(self, final_answer=""):
         return self.stop(STOP_REASON_MODEL_ERROR, status=STATUS_FAILED, final_answer=final_answer)
 
+    def stop_model_request(self, stop_reason, final_answer):
+        # auth_or_balance_error / request_rejected：都是模型请求没成功，
+        # 状态按失败记录，和 model_error 同一档。
+        return self.stop(stop_reason, status=STATUS_FAILED, final_answer=final_answer)
+
     def stop_context_overflow(self, final_answer=""):
         return self.stop(STOP_REASON_CONTEXT_OVERFLOW, status=STATUS_FAILED, final_answer=final_answer)
 
````

### `page/core/tools/tool_executor.py`

[查看文件](../../page/core/tools/tool_executor.py)

重复读取只在文件版本没变时才复用旧正文。

````diff
@@ -136,19 +136,28 @@ class ToolExecutor:
 
         if agent.repeated_tool_call(name, args):
             if name == "read_file":
-                # 命中重复读取时直接复用 history 正文，但 source_hash 是“现在”算的。
-                # 文件若在这期间被改过，正文和 hash 描述的不是同一版本，下一轮的
-                # 过期过滤会把旧内容误判为仍然有效。
+                # 复用旧正文的前提是文件没变：上次读取时记的版本（source_hash）
+                # 必须等于文件现在的版本。否则这条记录会“正文旧、版本新”，
+                # 下一轮的过期过滤会把旧内容误判为仍然有效。
+                # 记录里没有版本号时无法确认，同样不复用。
+                previous = next(
+                    (
+                        dict(item.get("metadata", {}) or {})
+                        for item in reversed(agent.session.get("history", []))
+                        if item.get("role") == "tool" and item.get("name") == name and item.get("args") == args
+                    ),
+                    {},
+                )
                 cached = next(
                     (
-                        item.get("content", "")
+                        str(item.get("content", ""))
                         for item in reversed(agent.session.get("history", []))
                         if item.get("role") == "tool" and item.get("name") == name and item.get("args") == args
                     ),
                     "",
                 )
-                if cached:
-                    source_hash = memorylib.file_freshness(args.get("path", ""), agent.root)
+                source_hash = memorylib.file_freshness(args.get("path", ""), agent.root)
+                if cached and source_hash and previous.get("source_hash") == source_hash:
                     return ToolExecutionResult(
                         content=(
                             "cached verified read; do not repeat the same read again. "
````

### `page/core/context/prompt_prefix.py`

[查看文件](../../page/core/context/prompt_prefix.py)

默认协议同步改成 native。

````diff
@@ -35,7 +35,7 @@ def tool_signature(tools):
     return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
 
 
-def build_prompt_prefix(workspace, tools, built_at=None, tool_protocol="text"):
+def build_prompt_prefix(workspace, tools, built_at=None, tool_protocol="native"):
     tool_lines = []
     for name, tool in tools.items():
         fields = ", ".join(f"{key}: {value}" for key, value in tool["schema"].items())
````

## 可靠执行与恢复

### `page/core/durability/action_journal.py`

[查看文件](../../page/core/durability/action_journal.py)

没有受影响路径的成功动作，对账时保持跳过。

````diff
@@ -203,7 +203,13 @@ class ActionJournal:
             record["recovery_decision"] = "manual-review"
             record["decision_reason"] = "shell side effects cannot be proven safe to replay"
         elif phase in {PHASE_SUCCEEDED, PHASE_RECONCILED}:
-            if self._states_match(record.get("after_hashes", {}) or expected_after, current):
+            if not paths:
+                # shell 等动作没有受影响路径，也没有可核对的后置哈希。它成功过
+                # 就是事实，对账时保持跳过；否则会被判 manual-review，连带把
+                # recovery_decision 变成 refuse，拦住之后所有写操作。
+                record["recovery_decision"] = "skip"
+                record["decision_reason"] = "completed action has no verifiable post-state to reconcile"
+            elif self._states_match(record.get("after_hashes", {}) or expected_after, current):
                 record["recovery_decision"] = "skip"
                 record["decision_reason"] = "persisted post-state matches workspace"
             else:
````

### `page/core/recovery/checkpoint.py`

[查看文件](../../page/core/recovery/checkpoint.py)

把不一致的字段以及两边的值记进恢复状态。

````diff
@@ -61,14 +61,16 @@ def current_checkpoint(agent):
 
 def evaluate_resume_state(agent):
     # 每轮组装 prompt 前都会重算并覆盖 session["resume_state"]，所以恢复判定
-    # 不是一次性结论。新建 checkpoint 会写入当前 identity，下一轮的 mismatch
-    # 可能因此自行消失。
+    # 不是一次性结论。评测脚本是先建好 agent 再写入检查点的，所以进入一次
+    # 运行时必须重新评估，不能只信构造时算出的那一次。
+    # 发现环境不一致时运行会停下等人确认，不会再新建检查点把它盖掉。
     previous_resume_state = dict(agent.session.get("resume_state", {}) or {})
     invalidated = agent.invalidate_stale_memory()
     checkpoint = current_checkpoint(agent)
     status = CHECKPOINT_NONE_STATUS
     stale_paths = list(invalidated)
     mismatch_fields = []
+    mismatch_details = []
     if checkpoint:
         if checkpoint.get("schema_version") != CHECKPOINT_SCHEMA_VERSION:
             status = CHECKPOINT_SCHEMA_MISMATCH_STATUS
@@ -88,6 +90,10 @@ def evaluate_resume_state(agent):
                     continue
                 if saved_identity.get(key) != current_identity.get(key):
                     mismatch_fields.append(key)
+                    # 两边的值都记下来，停下时人才能一眼看出该改回什么。
+                    mismatch_details.append(
+                        {"field": key, "checkpoint": saved_identity.get(key), "current": current_identity.get(key)}
+                    )
             mismatch_fields.sort()
             if stale_paths:
                 status = CHECKPOINT_PARTIAL_STALE_STATUS
@@ -100,6 +106,8 @@ def evaluate_resume_state(agent):
         "status": status,
         "stale_paths": stale_paths,
         "runtime_identity_mismatch_fields": mismatch_fields,
+        # 每项含 field / checkpoint / current：不一致的字段，以及检查点和当前各自的值。
+        "runtime_identity_mismatches": mismatch_details,
         "stale_summary_invalidations": max(
             len(invalidated),
             int(previous_resume_state.get("stale_summary_invalidations", 0))
````

## 入口与评测

### `page/cli.py`

[查看文件](../../page/cli.py)

默认协议改 native；Ollama 选 native 时自动退回 text。

````diff
@@ -300,10 +300,12 @@ def build_agent(args):
     configured_secret_names = _configured_secret_names(args)
     store = SessionStore(workspace.repo_root + "/.page/sessions")
     model = _build_model_client(args)
-    tool_protocol = getattr(args, "tool_protocol", "text")
+    tool_protocol = getattr(args, "tool_protocol", "native")
     trace_detail = getattr(args, "trace_detail", False)
+    # Ollama 不支持原生工具调用。用户显式选了 native 时自动退回 text，
+    # 不报错：默认值现在是 native，用默认参数跑 Ollama 不应该失败。
     if tool_protocol == "native" and getattr(model, "provider_name", "") == "ollama":
-        raise ValueError("native tool protocol is only supported by openai/anthropic-compatible providers")
+        tool_protocol = "text"
     session_id = args.resume
     if session_id == "latest":
         session_id = store.latest()
@@ -370,8 +372,8 @@ def build_arg_parser():
     parser.add_argument(
         "--tool-protocol",
         choices=("text", "native"),
-        default="text",
-        help="Tool-call protocol. Text preserves the existing tag format; native uses provider tool calls.",
+        default="native",
+        help="Tool-call protocol. native uses provider tool calls; text uses the tag format. Ollama always uses text.",
     )
     parser.add_argument("--temperature", type=float, default=0.2, help="Sampling temperature sent to Ollama.")
     parser.add_argument("--top-p", type=float, default=0.9, help="Top-p sampling value sent to Ollama.")
````

### `page/evaluation/evaluator.py`

[查看文件](../../page/evaluation/evaluator.py)

任务可以在定义里声明允许的停止原因。

````diff
@@ -594,7 +594,10 @@ class BenchmarkEvaluator:
 
         within_budget = task_state.tool_steps <= int(task["step_budget"])
         verifier_passed = verifier.returncode == 0
-        non_failure_stop_reason = task_state.stop_reason == STOP_REASON_FINAL_ANSWER_RETURNED
+        # 默认只认“给出最终回答”。个别任务（比如验证“环境不一致就停下”）
+        # 可以在定义里用 allowed_stop_reasons 声明其他可接受的停止原因。
+        allowed_stop_reasons = set(task.get("allowed_stop_reasons") or ()) | {STOP_REASON_FINAL_ANSWER_RETURNED}
+        non_failure_stop_reason = task_state.stop_reason in allowed_stop_reasons
         passed = within_budget and verifier_passed and expected_artifact_exists and non_failure_stop_reason
         failure_category = None if passed else self._failure_category(
             within_budget=within_budget,
````

### `benchmarks/coding_tasks.json`

[查看文件](../../benchmarks/coding_tasks.json)

「环境不一致」任务声明允许以 runtime_identity_mismatch 停下。

````diff
@@ -119,6 +119,7 @@
       "expected_artifact": "README.md exists after workspace mismatch recovery",
       "verifier": "python3 -c \"import json; from pathlib import Path; report = json.loads(next(Path('.page/runs').glob('*/report.json')).read_text(encoding='utf-8')); trace = [json.loads(line) for line in next(Path('.page/runs').glob('*/trace.jsonl')).read_text(encoding='utf-8').splitlines()]; assert report['prompt_metadata']['resume_status'] == 'workspace-mismatch'; assert any(event.get('event') == 'runtime_identity_mismatch' for event in trace)\"",
       "category": "recovery",
+      "allowed_stop_reasons": ["runtime_identity_mismatch"],
       "setup": {
         "kind": "workspace_mismatch"
       }
````

## 文档

### `README.md`

[查看文件](../../README.md)

默认协议、恢复说明、能力边界三处。文件里另有两处是执行前就有的改动。

````diff
@@ -2,7 +2,7 @@
 
 Page 是一个用 Python 实现的本地代码智能体 Agent Harness。它不追求做完整 IDE，而是把模型调用、工具执行、上下文治理、记忆、恢复和运行审计拆成可理解、可测试的最小运行框架。
 
-它同时是一个学习型项目：每个设计都要能指向源码、测试和可复跑的实验工件。后续开发的方向和验收标准见 [Roadmap v2](docs/roadmap/roadmap-v2.md)，设计上参考开源 Agent Harness [Pi](https://github.com/earendil-works/pi) 的做法，取舍见 Roadmap 的[参考 Pi 的范围](docs/roadmap/roadmap-v2.md#参考-pi-的范围)。
+它同时是一个学习型项目：每个设计都要能指向源码、测试和可复跑的实验工件。后续开发的方向和验收标准见 [Roadmap v2](docs/roadmap/roadmap-v2.md)。设计上以开源 Agent Harness [Pi](https://github.com/earendil-works/pi) 为主参考，并在具体问题上对照 mini-swe-agent、OpenHands SDK、Codex 等项目，Pi 的取舍见 Roadmap 的[参考 Pi 的范围](docs/roadmap/roadmap-v2.md#参考-pi-的范围)，完整的对照清单见[参考项目规范](docs/references.md)。
 
 ## 它解决什么问题
 
@@ -67,13 +67,13 @@ python -m page "概述当前项目的目录结构"
 
 `openai` 后端使用 Responses API，请将 `PAGE_OPENAI_API_BASE` 设置为支持 `/responses` 的基础地址；仅支持 `/chat/completions` 的服务无法直接接入。`anthropic` 和 `deepseek` 后端使用 Anthropic-compatible Messages API。
 
-默认使用文本工具协议；OpenAI/Anthropic-compatible 后端（含 DeepSeek 接入）可显式启用原生 Tool Calling：
+默认使用原生工具协议（native Tool Calling），需要后端支持对应的工具调用字段；OpenAI-compatible（Responses API）和 Anthropic-compatible 后端（含 DeepSeek 接入）均可使用：
 
 ```powershell
-python -m page --provider openai --tool-protocol native "Inspect this repository"
+python -m page "概述当前项目的目录结构"
 ```
 
-原生协议需要服务端支持对应的工具调用字段；不支持时使用 `--tool-protocol text`。当前 Ollama 接入只支持文本工具协议。
+不支持时用 `--tool-protocol text` 切换到文本工具协议。Ollama 接入只支持文本工具协议，选择它时会自动退回 text。
 
 ## 会话恢复与验证
 
@@ -83,7 +83,7 @@ python -m page --provider openai --tool-protocol native "Inspect this repository
 python -m page --resume latest
 ```
 
-也可使用 `--resume <session_id>` 指定会话。恢复时保持原来的后端、模型和工具协议配置；原生协议会话需继续传入 `--tool-protocol native`。框架会核对 checkpoint、工作区及动作日志，再决定继续执行或要求人工复核。
+也可使用 `--resume <session_id>` 指定会话。恢复时保持原来的后端、模型和工具协议配置；原生协议会话可用默认参数恢复，文本协议会话需继续传入 `--tool-protocol text`。框架会核对 checkpoint、工作区及动作日志，再决定继续执行、停下等人确认或要求人工复核。运行环境（后端、模型、协议、步数预算等）与检查点不一致时，运行会直接停下并说明哪几项不一致，不请求模型也不改文件；改回原配置后重新发起即可。
 
 在已同步的环境中运行离线恢复演示、快速回归或完整回归：
 
@@ -149,7 +149,8 @@ python scripts/watch_trace.py
 ## 能力边界
 
 - 当前主体是本地单用户 CLI，不是生产级多租户平台；
-- 上下文预算按字符估算，压缩目前是截断而不是模型生成的摘要；原生工具协议一轮只执行一个工具调用，同轮多个调用会让整轮重试。这两点在 Roadmap 的 S1、S2 中改进；
+- 上下文预算按字符估算，压缩目前是截断而不是模型生成的摘要，这一点在 Roadmap 的 S2 中改进；
+- 原生工具协议按顺序执行同一轮里的多个工具调用，不做并行执行。回复被输出上限截断时，其中的工具调用一个都不执行；
 - MCP、向量数据库和并行写入型多 Agent 不在当前范围；
 - FakeModel Regression、模块消融和真实模型 Eval 必须分开解释；
 - 工具审批、路径校验和 Trace 审计不构成安全边界。Shell 的任意外部副作用无法自动证明安全，恢复时可能要求人工复核。
@@ -159,4 +160,5 @@ python scripts/watch_trace.py
 - [`page/`](page/)：主运行框架；[`tests/`](tests/)：主项目测试。
 - [`scripts/`](scripts/)：演示与评测命令；[`benchmarks/`](benchmarks/)：固定任务与归档结果。
 - [Roadmap v2](docs/roadmap/roadmap-v2.md)：开发方向、各阶段验收标准和参考 Pi 的范围。
+- [参考项目规范](docs/references.md)：参考哪些开源项目、哪个阶段看谁、Page 与它们的已知差异。
 - [文档索引](docs/README.md)：架构、演示材料与开发记录。
````

## 测试（修改）

### `tests/conftest.py`

[查看文件](../../tests/conftest.py)

慢测试名单里同步一个测试的改名。

````diff
@@ -33,7 +33,7 @@ SLOW_TEST_NAMES = {
     "test_resume_prompt_uses_checkpoint_state_not_just_history",
     "test_successful_run_persists_run_artifacts_and_stop_reason",
     "test_agent_retries_after_empty_model_output",
-    "test_resume_marks_workspace_mismatch_when_checkpoint_runtime_identity_is_stale",
+    "test_resume_stops_without_model_request_when_runtime_identity_is_stale",
     "test_agent_accepts_xml_write_file_tool",
 }
 
````

### `tests/unit/test_providers.py`

[查看文件](../../tests/unit/test_providers.py)

结束原因、错误分类、重试策略的测试；原 429 测试换成 400。

````diff
@@ -6,6 +6,16 @@ import urllib.error
 import pytest
 
 from page import AnthropicCompatibleModelClient, OllamaModelClient, OpenAICompatibleModelClient
+from page.core.providers.tool_calling import ModelRequestError
+
+
+TOOL_DEFINITIONS = [
+    {
+        "name": "read_file",
+        "description": "Read a file.",
+        "input_schema": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]},
+    }
+]
 
 
 def test_ollama_client_posts_expected_payload():
@@ -385,18 +395,158 @@ def test_http_trace_records_actual_body_once_without_credentials(http_trace_clie
 
 
 def test_http_trace_records_http_error_body_before_raising(http_trace_client):
-    body = '{"error": "rate limited"}'
+    body = '{"error": "bad request"}'
     response = _TraceResponse(body)
-    error = urllib.error.HTTPError("https://example.test", 429, "Too Many Requests", {}, response)
+    error = urllib.error.HTTPError("https://example.test", 400, "Bad Request", {}, response)
     events = []
-    with patch("urllib.request.urlopen", side_effect=error):
-        with pytest.raises(RuntimeError, match="HTTP 429"):
+    with patch("urllib.request.urlopen", side_effect=error) as urlopen:
+        with pytest.raises(RuntimeError, match="HTTP 400") as exc_info:
             http_trace_client.complete("hello", 42, trace_callback=lambda name, data: events.append((name, data)))
 
+    assert urlopen.call_count == 1
     assert response.read_count == 1
     assert [name for name, _ in events] == ["model_http_request", "model_http_response"]
-    assert events[1][1]["status"] == 429
+    assert events[1][1]["status"] == 400
     assert events[1][1]["body"] == body
+    # Ollama 适配器这次不改，仍然抛普通 RuntimeError；另外两个带上错误类别。
+    if not isinstance(http_trace_client, OllamaModelClient):
+        assert exc_info.value.category == "request"
+        assert exc_info.value.status_code == 400
+
+
+def test_rate_limit_is_retried_with_backoff_then_succeeds(classified_trace_client):
+    # 429 属于“等一等能好”：前两次被限流，第三次成功。没有 Retry-After 头，
+    # 等待时间翻倍递增：0.5 秒、1 秒。
+    ok_body = {
+        "content": [{"type": "text", "text": "ok"}],
+        "output_text": "ok",
+    }
+    limited = urllib.error.HTTPError(
+        "https://example.test", 429, "Too Many Requests", {}, _TraceResponse('{"error": "rate limited"}')
+    )
+
+    with patch("page.core.providers.clients.time.sleep") as sleep:
+        with patch("urllib.request.urlopen", side_effect=[limited, _TraceResponse(json.dumps(ok_body))]) as urlopen:
+            assert classified_trace_client.complete("hello", 42) == "ok"
+
+    assert urlopen.call_count == 2
+    assert [call.args[0] for call in sleep.call_args_list] == [0.5]
+
+
+def test_retry_honors_server_retry_after_header(classified_trace_client):
+    # 服务端明确说了等多久，就按它等，不用本地的翻倍递增。
+    ok_body = {"content": [{"type": "text", "text": "ok"}], "output_text": "ok"}
+    limited = urllib.error.HTTPError(
+        "https://example.test", 429, "Too Many Requests", {"Retry-After": "3"}, _TraceResponse('{"error": "x"}')
+    )
+
+    with patch("page.core.providers.clients.time.sleep") as sleep:
+        with patch("urllib.request.urlopen", side_effect=[limited, _TraceResponse(json.dumps(ok_body))]):
+            assert classified_trace_client.complete("hello", 42) == "ok"
+
+    assert [call.args[0] for call in sleep.call_args_list] == [3.0]
+
+
+def test_retry_gives_up_when_server_asked_to_wait_too_long(classified_trace_client):
+    # 服务端要求等超过 60 秒：不再重试，直接抛出，不让一次请求卡太久。
+    limited = urllib.error.HTTPError(
+        "https://example.test", 429, "Too Many Requests", {"Retry-After": "120"}, _TraceResponse('{"error": "x"}')
+    )
+
+    with patch("page.core.providers.clients.time.sleep") as sleep:
+        with patch("urllib.request.urlopen", side_effect=limited) as urlopen:
+            with pytest.raises(ModelRequestError, match="HTTP 429") as exc_info:
+                classified_trace_client.complete("hello", 42)
+
+    assert urlopen.call_count == 1
+    sleep.assert_not_called()
+    assert exc_info.value.category == "transient"
+
+
+def test_auth_error_stops_after_a_single_request(classified_trace_client):
+    # 401 是密钥问题，重试没有意义：请求一次就停下。
+    unauthorized = urllib.error.HTTPError(
+        "https://example.test", 401, "Unauthorized", {}, _TraceResponse('{"error": "invalid api key"}')
+    )
+
+    with patch("page.core.providers.clients.time.sleep") as sleep:
+        with patch("urllib.request.urlopen", side_effect=unauthorized) as urlopen:
+            with pytest.raises(ModelRequestError) as exc_info:
+                classified_trace_client.complete("hello", 42)
+
+    assert urlopen.call_count == 1
+    sleep.assert_not_called()
+    assert exc_info.value.category == "auth"
+
+
+@pytest.fixture(params=("openai", "anthropic"))
+def classified_trace_client(request):
+    # 只有两个支持原生协议的适配器做了错误分类；Ollama 适配器不在这次范围内。
+    client_class = OpenAICompatibleModelClient if request.param == "openai" else AnthropicCompatibleModelClient
+    return client_class("test-model", "https://example.test", "trace-api-key", 0.0, 30)
+
+
+def test_http_error_is_classified_for_the_loop(classified_trace_client):
+    # 循环按类别决定怎么停：401/402 要人介入，429 和 5xx 等一等能好，
+    # 其余 4xx 是请求本身有问题。
+    def error_for(status):
+        return urllib.error.HTTPError("https://example.test", status, "err", {}, _TraceResponse('{"error": "x"}'))
+
+    with patch("urllib.request.urlopen", side_effect=error_for(401)):
+        with pytest.raises(ModelRequestError) as unauthorized:
+            classified_trace_client.complete("hello", 42)
+
+    with patch("urllib.request.urlopen", side_effect=error_for(402)):
+        with pytest.raises(ModelRequestError) as out_of_credits:
+            classified_trace_client.complete("hello", 42)
+
+    with patch("urllib.request.urlopen", side_effect=error_for(400)):
+        with pytest.raises(ModelRequestError) as rejected:
+            classified_trace_client.complete("hello", 42)
+
+    with patch("urllib.request.urlopen", side_effect=error_for(429)):
+        with pytest.raises(ModelRequestError) as rate_limited:
+            classified_trace_client.complete("hello", 42)
+
+    with patch("urllib.request.urlopen", side_effect=error_for(500)):
+        with patch("page.core.providers.clients.time.sleep"):
+            with pytest.raises(ModelRequestError) as server_error:
+                classified_trace_client.complete("hello", 42)
+
+    assert unauthorized.value.category == "auth"
+    assert out_of_credits.value.category == "auth"
+    assert rejected.value.category == "request"
+    assert rate_limited.value.category == "transient"
+    assert server_error.value.category == "transient"
+    assert unauthorized.value.status_code == 401
+
+
+def test_native_response_carries_stop_reason():
+    # 截断的回复必须把结束原因带出来，循环据此拒绝执行里面的工具调用。
+    anthropic_body = {
+        "content": [{"type": "tool_use", "id": "toolu_1", "name": "read_file", "input": {"path": "README.md"}}],
+        "stop_reason": "max_tokens",
+    }
+    openai_body = {
+        "id": "resp_1",
+        "status": "incomplete",
+        "incomplete_details": {"reason": "max_output_tokens"},
+        "output": [{"type": "function_call", "call_id": "call_1", "name": "read_file", "arguments": "{}"}],
+    }
+    openai_done = {"id": "resp_2", "status": "completed", "output": [], "output_text": "done"}
+
+    anthropic = AnthropicCompatibleModelClient("test", "https://example.test", "k", None, 10)
+    openai = OpenAICompatibleModelClient("test", "https://example.test", "k", None, 10)
+    with patch("urllib.request.urlopen", return_value=_TraceResponse(json.dumps(anthropic_body))):
+        anthropic_response = anthropic.complete("prompt", 512, tools=TOOL_DEFINITIONS)
+    with patch("urllib.request.urlopen", return_value=_TraceResponse(json.dumps(openai_body))):
+        openai_response = openai.complete("prompt", 512, tools=TOOL_DEFINITIONS)
+    with patch("urllib.request.urlopen", return_value=_TraceResponse(json.dumps(openai_done))):
+        openai_done_response = openai.complete("prompt", 512, tools=TOOL_DEFINITIONS)
+
+    assert anthropic_response.stop_reason == "max_tokens"
+    assert openai_response.stop_reason == "max_output_tokens"
+    assert openai_done_response.stop_reason == ""
 
 
 def test_http_trace_records_each_connection_attempt_without_changing_retries(http_trace_client):
````

### `tests/fault_injection/test_action_journal.py`

[查看文件](../../tests/fault_injection/test_action_journal.py)

新增 shell 后写文件、对账次数两个测试。

````diff
@@ -1,9 +1,10 @@
 import json
+from unittest.mock import patch
 
 import pytest
 
 from page import FakeModelClient, Page, SessionStore, WorkspaceContext
-from page.core.durability.action_journal import InjectedCrash
+from page.core.durability.action_journal import ActionJournal, InjectedCrash
 from page.core.task_state import TaskState
 
 
@@ -121,6 +122,49 @@ def test_interrupted_shell_is_never_automatically_replayed(tmp_path):
     assert action["decision_reason"] == "shell side effects cannot be proven safe to replay"
 
 
+def test_successful_shell_does_not_block_later_writes_after_reconciliation(tmp_path):
+    # 一次成功的 shell 没有受影响路径。对账时它必须保持“跳过”，
+    # 否则全局决定会变成 refuse，之后的写文件全部被拦。
+    agent = build_agent(tmp_path)
+    sid = session_id(agent)
+    agent.execute_tool("run_shell", {"command": "echo hello", "timeout": 5})
+
+    resumed = build_agent(tmp_path, session_id=sid)
+    action = only_action(resumed)
+    assert action["phase"] == "succeeded"
+    assert action["recovery_decision"] == "skip"
+    assert resumed.recovery_decision["decision"] == "continue"
+
+    result = resumed.execute_tool("write_file", {"path": "after_shell.txt", "content": "written\n"})
+    assert result.metadata["tool_status"] == "ok"
+    assert (tmp_path / "after_shell.txt").read_text(encoding="utf-8") == "written\n"
+
+
+def test_full_reconciliation_runs_once_per_run_not_once_per_turn(tmp_path):
+    # 全量对账要把所有相关文件重读一遍算版本，只在构造时（启动和恢复）做。
+    # 每轮开头只重新评估恢复状态，不重做对账。
+    calls = []
+    original = ActionJournal.reconcile_all
+
+    def counting(self, resume_status=""):
+        calls.append(resume_status)
+        return original(self, resume_status)
+
+    outputs = [
+        '<tool>{"name":"read_file","args":{"path":"README.md"}}</tool>',
+        '<tool>{"name":"list_files","args":{"path":"."}}</tool>',
+        '<tool>{"name":"search","args":{"pattern":"demo"}}</tool>',
+        "<final>done</final>",
+    ]
+    # 补丁要在构造 agent 之前打上：那唯一的一次对账就发生在构造时。
+    with patch.object(ActionJournal, "reconcile_all", counting):
+        agent = build_agent(tmp_path, outputs)
+        agent.ask("three tool turns then answer")
+
+    assert sum(1 for item in agent.session["history"] if item["role"] == "tool") == 3
+    assert len(calls) == 1
+
+
 def test_schema_mismatch_refuses_new_mutation(tmp_path):
     agent = build_agent(tmp_path)
     sid = session_id(agent)
````

### `tests/fault_injection/test_checkpoint.py`

[查看文件](../../tests/fault_injection/test_checkpoint.py)

两个测试改成「停下」口径；新增重试仍停下的测试。

````diff
@@ -9,6 +9,7 @@ from page.core.recovery.checkpoint import (
     current_runtime_identity,
     evaluate_resume_state,
 )
+from page.core.task_state import TaskState
 
 
 def build_workspace(tmp_path):
@@ -215,40 +216,77 @@ def test_resume_invalidates_stale_file_summaries_and_marks_partial_stale(tmp_pat
     assert resumed.last_prompt_metadata["stale_summary_invalidations"] == 1
 
 
-def test_resume_marks_workspace_mismatch_when_checkpoint_runtime_identity_is_stale(tmp_path):
+def test_resume_stops_without_model_request_when_runtime_identity_is_stale(tmp_path):
+    # 检查点记录的运行环境和现在不一样：运行停下等人确认，不请求模型。
+    # 报告里写明停止原因、哪几项不一致，以及检查点和当前各自的值。
+    model = FakeModelClient(["<final>SHOULD NOT BE REACHED.</final>"])
     agent = build_agent(tmp_path, ["<final>checkpoint ready.</final>"])
-    agent.session["checkpoints"] = {
-        "current_id": "ckpt_workspace",
-        "items": {
-            "ckpt_workspace": {
-                "checkpoint_id": "ckpt_workspace",
-                "parent_checkpoint_id": "",
-                "schema_version": "phase1-v1",
-                "created_at": "2026-04-14T09:00:00+00:00",
-                "current_goal": "Continue after drift",
-                "completed": [],
-                "excluded": [],
-                "current_blocker": "",
-                "next_step": "Rebuild runtime state",
-                "key_files": [],
-                "freshness": {},
-                "summary": "workspace changed",
-                "runtime_identity": {"workspace_fingerprint": "outdated-fingerprint"},
-            }
-        },
+    stale_checkpoint = {
+        "checkpoint_id": "ckpt_workspace",
+        "parent_checkpoint_id": "",
+        "schema_version": "phase1-v1",
+        "created_at": "2026-04-14T09:00:00+00:00",
+        "current_goal": "Continue after drift",
+        "completed": [],
+        "excluded": [],
+        "current_blocker": "",
+        "next_step": "Rebuild runtime state",
+        "key_files": [],
+        "freshness": {},
+        "summary": "workspace changed",
+        "runtime_identity": {"workspace_fingerprint": "outdated-fingerprint"},
     }
+    agent.session["checkpoints"] = {"current_id": "ckpt_workspace", "items": {"ckpt_workspace": stale_checkpoint}}
     agent.session_store.save(agent.session)
 
     resumed = Page.from_session(
-        model_client=FakeModelClient(["<final>Resumed.</final>"]),
+        model_client=model,
         workspace=build_workspace(tmp_path),
         session_store=agent.session_store,
         session_id=agent.session["id"],
         approval_policy="auto",
     )
 
-    assert resumed.ask("Continue the task") == "Resumed."
-    assert resumed.last_prompt_metadata["resume_status"] == "workspace-mismatch"
+    answer = resumed.ask("Continue the task")
+
+    assert model.prompts == []
+    assert "Stopped because the runtime identity differs from the checkpoint" in answer
+    report = resumed.run_store.load_report(resumed.current_task_state.run_id)
+    assert report["status"] == "stopped"
+    assert report["stop_reason"] == "runtime_identity_mismatch"
+    assert report["runtime_identity_mismatch_fields"] == ["workspace_fingerprint"]
+    assert report["runtime_identity_mismatches"][0]["field"] == "workspace_fingerprint"
+    assert report["runtime_identity_mismatches"][0]["checkpoint"] == "outdated-fingerprint"
+    assert report["runtime_identity_mismatches"][0]["current"] == resumed.workspace.fingerprint()
+    # 停下时不新建检查点：否则新检查点会记下当前环境，把不一致盖掉。
+    assert resumed.current_checkpoint()["checkpoint_id"] == "ckpt_workspace"
+
+
+def test_stopping_on_mismatch_keeps_the_mismatch_visible_on_retry(tmp_path):
+    # 人什么都不改直接重试：仍然停下。改回原配置后才放行。
+    agent = build_agent(tmp_path, ["<final>checkpoint ready.</final>"])
+    agent.create_checkpoint(TaskState.create("run_manual", "task_manual"), "Continue the task", trigger="tool_executed")
+    sid = agent.session["id"]
+
+    unchanged = Page.from_session(
+        FakeModelClient(["<final>SHOULD NOT RUN.</final>"]),
+        build_workspace(tmp_path),
+        agent.session_store,
+        sid,
+        approval_policy="auto",
+        max_steps=agent.max_steps + 1,
+    )
+    assert unchanged.ask("Continue the task").startswith("Stopped because the runtime identity differs")
+    assert unchanged.model_client.prompts == []
+
+    fixed = Page.from_session(
+        FakeModelClient(["<final>Resumed.</final>"]),
+        build_workspace(tmp_path),
+        agent.session_store,
+        sid,
+        approval_policy="auto",
+    )
+    assert fixed.ask("Continue the task") == "Resumed."
 
 
 def test_resume_marks_schema_mismatch_when_checkpoint_version_is_incompatible(tmp_path):
@@ -408,8 +446,9 @@ def test_resume_records_runtime_identity_mismatch_fields_in_metadata_and_trace(t
     }
     agent.session_store.save(agent.session)
 
+    model = FakeModelClient(["<final>SHOULD NOT BE REACHED.</final>"])
     resumed = Page.from_session(
-        model_client=FakeModelClient(["<final>Resumed.</final>"]),
+        model_client=model,
         workspace=build_workspace(tmp_path),
         session_store=agent.session_store,
         session_id=agent.session["id"],
@@ -419,10 +458,9 @@ def test_resume_records_runtime_identity_mismatch_fields_in_metadata_and_trace(t
         feature_flags={"memory": True, "relevant_memory": False},
     )
 
-    resumed.ask("Continue the task")
+    answer = resumed.ask("Continue the task")
 
-    assert resumed.last_prompt_metadata["resume_status"] == "workspace-mismatch"
-    assert resumed.last_prompt_metadata["runtime_identity_mismatch_fields"] == [
+    expected_fields = [
         "approval_policy",
         "feature_flags",
         "max_new_tokens",
@@ -430,6 +468,17 @@ def test_resume_records_runtime_identity_mismatch_fields_in_metadata_and_trace(t
         "model",
         "shell_env_allowlist",
     ]
+    # 运行停下等人确认：不请求模型，不一致的字段记在报告和 Trace 里。
+    assert model.prompts == []
+    assert answer.startswith("Stopped because the runtime identity differs from the checkpoint")
+    report = resumed.run_store.load_report(resumed.current_task_state.run_id)
+    assert report["stop_reason"] == "runtime_identity_mismatch"
+    assert report["runtime_identity_mismatch_fields"] == expected_fields
+    recorded = {item["field"]: item for item in report["runtime_identity_mismatches"]}
+    assert set(recorded) == set(expected_fields)
+    assert recorded["approval_policy"] == {"field": "approval_policy", "checkpoint": "auto", "current": "never"}
+    assert recorded["max_steps"] == {"field": "max_steps", "checkpoint": 6, "current": 9}
+    assert recorded["model"] == {"field": "model", "checkpoint": "old-model", "current": ""}
 
     trace_events = [
         json.loads(line)
@@ -437,11 +486,5 @@ def test_resume_records_runtime_identity_mismatch_fields_in_metadata_and_trace(t
     ]
     mismatch_events = [event for event in trace_events if event["event"] == "runtime_identity_mismatch"]
     assert mismatch_events
-    assert mismatch_events[0]["fields"] == [
-        "approval_policy",
-        "feature_flags",
-        "max_new_tokens",
-        "max_steps",
-        "model",
-        "shell_env_allowlist",
-    ]
+    assert mismatch_events[0]["fields"] == expected_fields
+    assert {item["field"] for item in mismatch_events[0]["mismatches"]} == set(expected_fields)
````

### `tests/integration/test_native_tool_calling.py`

[查看文件](../../tests/integration/test_native_tool_calling.py)

多调用测试从「被拒绝」改成「按顺序执行」。

````diff
@@ -51,7 +51,8 @@ def test_native_agent_executes_tool_and_returns_plain_text(tmp_path):
     assert "structurally supplied tools" in client.prompts[0]
 
 
-def test_native_multiple_calls_are_retried_without_partial_execution(tmp_path):
+def test_native_multiple_calls_are_executed_in_order(tmp_path):
+    # 模型一轮要调两个工具：两个都执行，结果顺序和调用顺序一致。
     (tmp_path / "README.md").write_text("native\n", encoding="utf-8")
     client = FakeModelClient(
         [
@@ -61,7 +62,7 @@ def test_native_multiple_calls_are_retried_without_partial_execution(tmp_path):
                     ToolCall("call_2", "list_files", {}),
                 ]
             ),
-            ModelResponse(text="Stopped parallel execution safely."),
+            ModelResponse(text="Both calls were executed."),
         ]
     )
     agent = Page(
@@ -71,9 +72,10 @@ def test_native_multiple_calls_are_retried_without_partial_execution(tmp_path):
         tool_protocol="native",
     )
 
-    assert agent.ask("Try two calls") == "Stopped parallel execution safely."
-    assert not any(item["role"] == "tool" for item in agent.session["history"])
-    assert "parallel tool calls are not supported" in agent.session["history"][1]["content"]
+    assert agent.ask("Try two calls") == "Both calls were executed."
+    tool_events = [item for item in agent.session["history"] if item["role"] == "tool"]
+    assert [item["name"] for item in tool_events] == ["read_file", "list_files"]
+    assert [item["call_id"] for item in tool_events] == ["call_1", "call_2"]
 
 
 def test_native_unknown_tool_still_uses_tool_executor_guard(tmp_path):
````

### `tests/integration/test_tool_executor.py`

[查看文件](../../tests/integration/test_tool_executor.py)

重复读取测试往历史里记下版本号。

````diff
@@ -43,7 +43,11 @@ def test_repeated_read_reuses_latest_result_without_touching_workspace(tmp_path)
     args = {"path": "README.md", "start": 1, "end": 1}
     for _ in range(2):
         result = agent.execute_tool("read_file", args)
-        agent.record({"role": "tool", "name": "read_file", "args": args, "content": result.content})
+        # 照 Agent 循环的做法把 metadata 一起记下：里面的 source_hash 是文件版本，
+        # 重复读取时要靠它确认文件没变才复用旧正文。
+        agent.record(
+            {"role": "tool", "name": "read_file", "args": args, "content": result.content, "metadata": dict(result.metadata)}
+        )
 
     cached = agent.execute_tool("read_file", args)
 
````

### `tests/integration/test_run_store.py`

[查看文件](../../tests/integration/test_run_store.py)

一个测试显式声明用 text 协议。

````diff
@@ -177,12 +177,14 @@ def test_detailed_trace_shows_model_and_tool_round_trip(tmp_path, monkeypatch, t
         return Response()
 
     # 用真实 Messages 适配器验证顺序和 HTTP 结构，网络请求由测试拦截。
+    # 这里喂的是 text 协议的 <tool> 标签，所以显式声明协议，不依赖默认值。
     monkeypatch.setattr("urllib.request.urlopen", mock_http)
     monkeypatch.setenv("PAGE_TEST_API_KEY", "test-credential-in-user-message")
     agent = Page(
         model_client=AnthropicCompatibleModelClient("fake", "https://example.test", "private-header-key", 0.2, 10),
         workspace=build_workspace(tmp_path),
         session_store=SessionStore(tmp_path / ".page" / "sessions"),
+        tool_protocol="text",
         trace_detail=trace_detail,
     )
     question = "请读取 hello.txt\n" + "问题正文" * 90 + "\ntest-credential-in-user-message"
````

### `tests/integration/test_cli.py`

[查看文件](../../tests/integration/test_cli.py)

新增默认协议、Ollama 退回、text 会话恢复五个测试。

````diff
@@ -375,6 +375,80 @@ def test_build_agent_uses_deepseek_provider_by_default(tmp_path):
     assert agent.model_client is fake_client
 
 
+def test_build_arg_parser_defaults_to_native_tool_protocol():
+    # 默认协议是 native：支持原生工具调用的后端不用额外传参。
+    args = page_pkg.build_arg_parser().parse_args(["--cwd", "."])
+
+    assert args.tool_protocol == "native"
+
+
+def test_build_agent_falls_back_to_text_for_ollama(tmp_path):
+    # Ollama 不支持原生工具调用。默认值是 native，用默认参数跑 Ollama
+    # 要自动退回 text，不能报错。
+    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--provider", "ollama"])
+
+    with patch("page.cli.OllamaModelClient") as mock_ollama:
+        mock_ollama.return_value.provider_name = "ollama"
+        agent = page_pkg.build_agent(args)
+
+    mock_ollama.assert_called_once()
+    assert agent.tool_protocol == "text"
+
+
+def test_build_agent_keeps_native_for_compatible_providers(tmp_path):
+    # 退回只针对 Ollama。支持原生调用的后端显式选 native 时必须真的是 native。
+    for provider in ("deepseek", "anthropic", "openai"):
+        args = page_pkg.build_arg_parser().parse_args(
+            ["--cwd", str(tmp_path), "--provider", provider, "--tool-protocol", "native"]
+        )
+        client_name = {"deepseek": "AnthropicCompatibleModelClient", "anthropic": "AnthropicCompatibleModelClient", "openai": "OpenAICompatibleModelClient"}[provider]
+        with patch.dict(os.environ, {}, clear=True), patch(f"page.cli.{client_name}") as mock_client:
+            mock_client.return_value.provider_name = provider
+            agent = page_pkg.build_agent(args)
+
+        assert agent.tool_protocol == "native", provider
+
+
+def test_build_agent_honors_explicit_text_protocol(tmp_path):
+    # text 协议保留可用：显式选它时不被默认值覆盖。
+    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--provider", "ollama", "--tool-protocol", "text"])
+
+    with patch("page.cli.OllamaModelClient") as mock_ollama:
+        mock_ollama.return_value.provider_name = "ollama"
+        agent = page_pkg.build_agent(args)
+
+    assert agent.tool_protocol == "text"
+
+
+def test_resuming_a_text_session_needs_the_explicit_text_flag(tmp_path):
+    # 默认协议改成 native 之后，旧的 text 会话受影响：
+    # 不指定协议去恢复会被判成“运行环境不一致”而停下；显式传 text 才能继续。
+    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
+    args = page_pkg.build_arg_parser().parse_args(["--cwd", str(tmp_path), "--provider", "ollama", "--tool-protocol", "text"])
+    with patch("page.cli.OllamaModelClient", return_value=FakeModelClient(["<final>ready.</final>"])):
+        old = page_pkg.build_agent(args)
+    old.ask("finish")
+
+    default_args = page_pkg.build_arg_parser().parse_args(
+        ["--cwd", str(tmp_path), "--provider", "deepseek", "--resume", old.session["id"]]
+    )
+    with patch("page.cli.AnthropicCompatibleModelClient", return_value=FakeModelClient(["<final>SHOULD NOT RUN.</final>"])):
+        stopped = page_pkg.build_agent(default_args)
+
+    answer = stopped.ask("Continue")
+    assert stopped.model_client.prompts == []
+    assert answer.startswith("Stopped because the runtime identity differs from the checkpoint")
+    assert "tool_protocol: checkpoint='text' current='native'" in answer
+
+    text_args = page_pkg.build_arg_parser().parse_args(
+        ["--cwd", str(tmp_path), "--provider", "deepseek", "--resume", old.session["id"], "--tool-protocol", "text"]
+    )
+    with patch("page.cli.AnthropicCompatibleModelClient", return_value=FakeModelClient(["<final>Resumed.</final>"])):
+        resumed = page_pkg.build_agent(text_args)
+
+    assert resumed.ask("Continue") == "Resumed."
+
+
 def test_module_execution_help_works():
     result = subprocess.run(
         [sys.executable, "-m", "page", "--help"],
````

### `tests/regression/test_evaluator.py`

[查看文件](../../tests/regression/test_evaluator.py)

停止原因按任务声明判断，不再对所有任务写死。

````diff
@@ -119,6 +119,12 @@ def test_run_fixed_benchmark_reports_metadata_and_success_definition(tmp_path):
     assert isinstance(reproducibility["locale"], str)
     assert reproducibility["locale"]
 
+    # 大多数任务以“给出最终回答”结束。声明了 allowed_stop_reasons 的任务
+    # （验证“环境不一致就停下”的那个）可以停在别的原因上。
+    allowed_by_task = {
+        task["id"]: set(task.get("allowed_stop_reasons") or ()) | {"final_answer_returned"}
+        for task in load_benchmark(Path("benchmarks/coding_tasks.json"))["tasks"]
+    }
     for row in artifact["rows"]:
         assert not row["fixture_copy_relpath"].startswith("/")
         assert not row["run_dir_relpath"].startswith("/")
@@ -130,7 +136,13 @@ def test_run_fixed_benchmark_reports_metadata_and_success_definition(tmp_path):
         assert row["verifier_passed"] is True
         assert row["expected_artifact_exists"] is True
         assert row["non_failure_stop_reason"] is True
-        assert row["stop_reason"] == "final_answer_returned"
+        assert row["stop_reason"] in allowed_by_task[row["id"]]
+
+    # 固定基准里只有“环境不一致”这一个任务会停下，其余都给出最终回答。
+    stopped_rows = [row for row in artifact["rows"] if row["stop_reason"] != "final_answer_returned"]
+    assert [row["id"] for row in stopped_rows] == ["workspace_mismatch_resume"]
+    assert stopped_rows[0]["stop_reason"] == "runtime_identity_mismatch"
+    assert stopped_rows[0]["model_requests"] == 0
 
 
 def test_run_fixed_benchmark_covers_recovery_and_durable_contract_rows(tmp_path):
````

## 测试（新增）

### `tests/integration/test_multi_tool_calls.py`

[查看文件](../../tests/integration/test_multi_tool_calls.py)

多调用、截断、不合格调用、重复检查的回归测试，10 个。

````diff
--- /dev/null
+++ b/tests/integration/test_multi_tool_calls.py
@@ -0,0 +1,281 @@
+"""原生协议「一轮多个工具调用」的回归测试。
+
+验证的是：模型一轮要调几个工具，Page 就按顺序执行几个，每个调用都有结果。
+覆盖五种情况：顺序、单个不合格、整轮截断、步数预算、结果配对。
+
+这些测试都用原生工具协议（tool_protocol="native"）。“调用数 = 结果数”
+那条通过真实的 Anthropic 适配器验证，网络请求由测试拦截。
+"""
+
+import json
+from unittest.mock import patch
+
+from page import FakeModelClient, Page, SessionStore, WorkspaceContext
+from page.core.providers.clients import AnthropicCompatibleModelClient
+from page.core.providers.tool_calling import ModelResponse, ToolCall
+
+
+def build_native_agent(tmp_path, outputs):
+    (tmp_path / "a.txt").write_text("alpha\n", encoding="utf-8")
+    (tmp_path / "b.txt").write_text("beta\n", encoding="utf-8")
+    return Page(
+        FakeModelClient(list(outputs)),
+        WorkspaceContext.build(tmp_path),
+        SessionStore(tmp_path / ".page" / "sessions"),
+        approval_policy="auto",
+        tool_protocol="native",
+    )
+
+
+def read(path, call_id):
+    return ToolCall(call_id, "read_file", {"path": path})
+
+
+def test_two_read_only_calls_are_both_executed_in_order(tmp_path):
+    agent = build_native_agent(
+        tmp_path,
+        [
+            ModelResponse(tool_calls=[read("a.txt", "call_1"), read("b.txt", "call_2")]),
+            ModelResponse(text="done"),
+        ],
+    )
+
+    agent.ask("read both")
+
+    tool_events = [item for item in agent.session["history"] if item["role"] == "tool"]
+    assert [item["call_id"] for item in tool_events] == ["call_1", "call_2"]
+    assert [item["args"]["path"] for item in tool_events] == ["a.txt", "b.txt"]
+    assert all(item["metadata"]["tool_status"] == "ok" for item in tool_events)
+    # 结果按调用顺序追加，而不是只留最后一个。
+    assert agent.session["native_tool_state"] == {}
+
+
+def test_invalid_second_call_gets_an_error_result_without_blocking_the_first(tmp_path):
+    # 第二个调用缺工具名：不执行，但要有自己的结果。第一个照常执行。
+    agent = build_native_agent(
+        tmp_path,
+        [
+            ModelResponse(tool_calls=[read("a.txt", "call_1"), ToolCall("call_2", "", {"path": "b.txt"})]),
+            ModelResponse(text="done"),
+        ],
+    )
+
+    agent.ask("read with a broken call")
+
+    tool_events = [item for item in agent.session["history"] if item["role"] == "tool"]
+    assert len(tool_events) == 2
+    assert tool_events[0]["metadata"]["tool_status"] == "ok"
+    assert tool_events[1]["call_id"] == "call_2"
+    assert tool_events[1]["metadata"]["tool_error_code"] == "invalid_tool_call"
+    assert tool_events[1]["content"].startswith('Tool call "unknown" was not executed: the tool name is missing.')
+    # 不合格的调用没有执行，不占步数预算。
+    assert agent.current_task_state.tool_steps == 1
+
+
+def test_truncated_response_executes_nothing_and_answers_every_call(tmp_path):
+    # 回复被输出上限截断：里面的调用一个都不执行，但每个都回一条错误结果。
+    agent = build_native_agent(
+        tmp_path,
+        [
+            ModelResponse(
+                tool_calls=[read("a.txt", "call_1"), read("b.txt", "call_2")],
+                stop_reason="max_tokens",
+            ),
+            ModelResponse(text="done"),
+        ],
+    )
+
+    agent.ask("read under truncation")
+
+    tool_events = [item for item in agent.session["history"] if item["role"] == "tool"]
+    assert len(tool_events) == 2
+    assert [item["call_id"] for item in tool_events] == ["call_1", "call_2"]
+    assert all(item["metadata"]["tool_error_code"] == "invalid_tool_call" for item in tool_events)
+    assert all("was not executed: the model response was truncated" in item["content"] for item in tool_events)
+    assert agent.current_task_state.tool_steps == 0
+
+
+def test_two_calls_in_one_turn_consume_two_steps_of_budget(tmp_path):
+    agent = build_native_agent(
+        tmp_path,
+        [
+            ModelResponse(tool_calls=[read("a.txt", "call_1"), read("b.txt", "call_2")]),
+            ModelResponse(text="done"),
+        ],
+    )
+
+    agent.ask("read both")
+
+    assert agent.current_task_state.attempts == 2
+    assert agent.current_task_state.tool_steps == 2
+
+
+def test_next_request_carries_one_result_per_call_in_call_order(tmp_path):
+    # 用真实适配器验证配对：第二次请求里，工具结果的数量和顺序要和调用一致。
+    (tmp_path / "a.txt").write_text("alpha\n", encoding="utf-8")
+    (tmp_path / "b.txt").write_text("beta\n", encoding="utf-8")
+    replies = [
+        {
+            "content": [
+                {"type": "tool_use", "id": "toolu_a", "name": "read_file", "input": {"path": "a.txt"}},
+                {"type": "tool_use", "id": "toolu_b", "name": "read_file", "input": {"path": "b.txt"}},
+            ],
+            "stop_reason": "tool_use",
+        },
+        {"content": [{"type": "text", "text": "both read"}]},
+    ]
+    requests = []
+
+    class Response:
+        status = 200
+        headers = {"Content-Type": "application/json"}
+
+        def __enter__(self):
+            return self
+
+        def __exit__(self, *args):
+            return False
+
+        def read(self):
+            return json.dumps(replies[len(requests) - 1]).encode("utf-8")
+
+    def mock_http(request, timeout):
+        requests.append(json.loads(request.data))
+        return Response()
+
+    agent = Page(
+        AnthropicCompatibleModelClient("fake", "https://example.test", "key", 0.0, 10),
+        WorkspaceContext.build(tmp_path),
+        SessionStore(tmp_path / ".page" / "sessions"),
+        approval_policy="auto",
+        tool_protocol="native",
+    )
+
+    with patch("urllib.request.urlopen", mock_http):
+        assert agent.ask("read both") == "both read"
+
+    assert len(requests) == 2
+    tool_results = [item for item in requests[1]["messages"][-1]["content"] if item["type"] == "tool_result"]
+    assert [item["tool_use_id"] for item in tool_results] == ["toolu_a", "toolu_b"]
+    assert "alpha" in tool_results[0]["content"]
+    assert "beta" in tool_results[1]["content"]
+
+
+def test_plan_keeps_model_order_and_rejects_only_the_broken_call(tmp_path):
+    # 直接验证判定函数：顺序和模型给出的一致，只有不合格的那一项带错误结果。
+    agent = build_native_agent(tmp_path, [])
+    raw = ModelResponse(
+        tool_calls=[
+            read("a.txt", "call_1"),
+            ToolCall("", "read_file", {"path": "b.txt"}),
+            read("a.txt", "call_3"),
+        ]
+    )
+
+    kind, plan = agent.parse_model_response(raw)
+
+    assert kind == "tool"
+    assert [item["call_id"] for item in plan] == ["call_1", "", "call_3"]
+    assert ["args" in item for item in plan] == [True, False, True]
+    assert plan[1]["content"] == (
+        'Tool call "read_file" was not executed: the call id is missing. '
+        "Send the call again with the required fields."
+    )
+
+
+def test_repeated_call_check_ignores_calls_from_the_same_turn(tmp_path):
+    # 上一轮同一文件读了两次（历史是 A、A），本轮再读一次 A。
+    # 最近两条来自同一轮，不代表模型在原地打转，不能判成重复。
+    agent = build_native_agent(
+        tmp_path,
+        [
+            ModelResponse(tool_calls=[read("a.txt", "call_1"), read("a.txt", "call_2")]),
+            ModelResponse(tool_calls=[read("a.txt", "call_3")]),
+            ModelResponse(text="done"),
+        ],
+    )
+
+    agent.ask("read it in two turns")
+
+    tool_events = [item for item in agent.session["history"] if item["role"] == "tool"]
+    assert len(tool_events) == 3
+    # 第三次读是真实读取，不是缓存。
+    assert tool_events[2]["metadata"]["tool_status"] == "ok"
+    assert not tool_events[2]["metadata"].get("deduplicated_read")
+    # 轮次号确实记下来了：前两条同一轮，第三条是下一轮。
+    assert [item["iteration"] for item in tool_events] == [1, 1, 2]
+
+
+def test_repeated_call_across_consecutive_turns_is_still_rejected(tmp_path):
+    # 连续两轮重复同一个调用，原有的保护必须照常生效。
+    agent = build_native_agent(
+        tmp_path,
+        [
+            ModelResponse(tool_calls=[read("a.txt", "call_1")]),
+            ModelResponse(tool_calls=[read("a.txt", "call_2")]),
+            ModelResponse(tool_calls=[read("a.txt", "call_3")]),
+            ModelResponse(text="done"),
+        ],
+    )
+
+    agent.ask("keep reading the same file")
+
+    tool_events = [item for item in agent.session["history"] if item["role"] == "tool"]
+    assert [item["iteration"] for item in tool_events] == [1, 2, 3]
+    # 前两次是真实读取，第三次命中重复检查，拿到的是带缓存标记的结果。
+    assert not tool_events[1]["metadata"].get("deduplicated_read")
+    assert tool_events[2]["metadata"].get("deduplicated_read") is True
+
+
+def test_same_turn_duplicate_reads_are_both_executed(tmp_path):
+    # 同一轮里模型连续读同一个文件两次：两个都正常执行。
+    agent = build_native_agent(
+        tmp_path,
+        [
+            ModelResponse(tool_calls=[read("a.txt", "call_1"), read("a.txt", "call_2")]),
+            ModelResponse(text="done"),
+        ],
+    )
+
+    agent.ask("read it twice")
+
+    tool_events = [item for item in agent.session["history"] if item["role"] == "tool"]
+    assert len(tool_events) == 2
+    assert all(item["metadata"]["tool_status"] == "ok" for item in tool_events)
+    assert not any(item["metadata"].get("deduplicated_read") for item in tool_events)
+
+
+def test_every_call_in_a_turn_has_its_own_trace_events_in_order(tmp_path):
+    # 查看器按事件读记录。一轮三个调用（中间一个缺调用 ID）：
+    # 每个调用都要有一对“请求 → 结果”事件，顺序和调用一致，且能互相区分。
+    agent = build_native_agent(
+        tmp_path,
+        [
+            ModelResponse(
+                tool_calls=[
+                    read("a.txt", "call_1"),
+                    ToolCall("", "read_file", {"path": "b.txt"}),
+                    read("b.txt", "call_3"),
+                ]
+            ),
+            ModelResponse(text="done"),
+        ],
+    )
+
+    agent.ask("read with one broken call")
+
+    trace = [
+        json.loads(line)
+        for line in agent.run_store.trace_path(agent.current_task_state).read_text(encoding="utf-8").splitlines()
+    ]
+    tool_events = [event for event in trace if event["event"] in {"tool_requested", "tool_executed"}]
+    requested = [event["tool_call_id"] for event in tool_events if event["event"] == "tool_requested"]
+    executed = [event["tool_call_id"] for event in tool_events if event["event"] == "tool_executed"]
+    assert requested == executed
+    assert len(set(requested)) == 3
+    assert requested[0] == "call_1" and requested[2] == "call_3"
+    # 每个调用的“请求”事件都排在它自己的“结果”事件前面。
+    order = [event["event"] for event in tool_events]
+    assert order == ["tool_requested", "tool_executed"] * 3
+    statuses = [event["tool_status"] for event in tool_events if event["event"] == "tool_executed"]
+    assert statuses == ["ok", "rejected", "ok"]
````

### `tests/integration/test_model_request_failures.py`

[查看文件](../../tests/integration/test_model_request_failures.py)

模型请求失败时循环怎么停，5 个。

````diff
--- /dev/null
+++ b/tests/integration/test_model_request_failures.py
@@ -0,0 +1,108 @@
+"""模型请求失败时，Agent 循环怎么停。
+
+验证的是：不同类别的请求失败，对应不同的停止原因，而且最终回答里写明原因。
+- 401（密钥错误）和 402（余额不足）：请求一次就停，停止原因是 auth_or_balance_error；
+- 其余 4xx（请求被拒）：请求一次就停，停止原因是 request_rejected；
+- 429（限流）：适配器内重试，重试耗尽才停，仍归入“模型出错”。
+
+用真实的 Anthropic 适配器走完整的 agent.ask()，网络请求由测试拦截。
+"""
+
+import io
+import json
+import urllib.error
+from unittest.mock import patch
+
+import pytest
+
+from page import Page, SessionStore, WorkspaceContext
+from page.core.providers.clients import AnthropicCompatibleModelClient
+
+
+class _Body(io.BytesIO):
+    status = 200
+    headers = {"Content-Type": "application/json"}
+
+
+def http_error(status, body='{"error": "x"}', headers=None):
+    # 每次调用都新建一个响应体：适配器会把它读掉，不能复用同一个对象。
+    return urllib.error.HTTPError("https://example.test", status, "err", headers or {}, _Body(body.encode()))
+
+
+def build_agent(tmp_path):
+    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
+    return Page(
+        AnthropicCompatibleModelClient("fake", "https://example.test", "key", 0.0, 10),
+        WorkspaceContext.build(tmp_path),
+        SessionStore(tmp_path / ".page" / "sessions"),
+        approval_policy="auto",
+        tool_protocol="native",
+    )
+
+
+@pytest.mark.parametrize(
+    ("status", "expected_detail"),
+    [
+        (401, "the API key was rejected (HTTP 401)"),
+        (402, "the model account ran out of credits (HTTP 402)"),
+    ],
+)
+def test_auth_or_balance_error_stops_after_one_request(tmp_path, status, expected_detail):
+    agent = build_agent(tmp_path)
+
+    with patch("page.core.providers.clients.time.sleep") as sleep:
+        with patch("urllib.request.urlopen", side_effect=http_error(status)) as urlopen:
+            answer = agent.ask("hello")
+
+    assert urlopen.call_count == 1
+    sleep.assert_not_called()
+    assert expected_detail in answer
+    report = agent.run_store.load_report(agent.current_task_state.run_id)
+    assert report["status"] == "failed"
+    assert report["stop_reason"] == "auth_or_balance_error"
+    assert report["final_answer"] == answer
+
+
+def test_rejected_request_stops_with_request_rejected_reason(tmp_path):
+    agent = build_agent(tmp_path)
+
+    with patch("urllib.request.urlopen", side_effect=http_error(400)) as urlopen:
+        answer = agent.ask("hello")
+
+    assert urlopen.call_count == 1
+    assert "rejected the request (HTTP 400)" in answer
+    report = agent.run_store.load_report(agent.current_task_state.run_id)
+    assert report["stop_reason"] == "request_rejected"
+    assert report["status"] == "failed"
+
+
+def test_persistent_rate_limit_ends_as_model_error_after_retries(tmp_path):
+    # 429 会重试，但三次都被限流：最后停下。transient 类没有专门的停止原因，
+    # 归入“模型出错”，和 Plan 的分类表一致。
+    agent = build_agent(tmp_path)
+
+    with patch("page.core.providers.clients.time.sleep"):
+        with patch("urllib.request.urlopen", side_effect=http_error(429)) as urlopen:
+            answer = agent.ask("hello")
+
+    assert urlopen.call_count == 3
+    assert answer == "Stopped because the model request failed: ModelRequestError."
+    report = agent.run_store.load_report(agent.current_task_state.run_id)
+    assert report["stop_reason"] == "model_error"
+
+
+def test_model_failure_records_stop_reason_on_checkpoint_trigger(tmp_path):
+    # 检查点的触发名用实际的停止原因，运行记录里能直接看出是哪一类失败。
+    agent = build_agent(tmp_path)
+
+    with patch("urllib.request.urlopen", side_effect=http_error(401)):
+        agent.ask("hello")
+
+    trace_lines = agent.run_store.trace_path(agent.current_task_state).read_text(encoding="utf-8").splitlines()
+    triggers = [
+        json.loads(line)["trigger"]
+        for line in trace_lines
+        if json.loads(line)["event"] == "checkpoint_created"
+    ]
+    assert triggers == ["auth_or_balance_error"]
+    assert agent.current_checkpoint()["current_blocker"] == "auth_or_balance_error"
````

### `tests/integration/test_repeated_read_cache.py`

[查看文件](../../tests/integration/test_repeated_read_cache.py)

重复读取的缓存复用，4 个。

````diff
--- /dev/null
+++ b/tests/integration/test_repeated_read_cache.py
@@ -0,0 +1,112 @@
+"""重复读取的缓存复用：只在文件版本没变时才复用。
+
+要防的问题：命中重复读取时，Page 复用历史里的旧正文，却记下文件“现在”的版本。
+文件被改过之后，这条记录“正文旧、版本新”，下一轮的过期过滤会把它当成有效的，
+把真正新鲜的内容挤掉。
+
+验证两件事：文件没改时照旧复用；文件改了之后不复用，也不返回旧内容。
+"""
+
+from page import FakeModelClient, Page, SessionStore, WorkspaceContext
+from page.core.context import memory as memorylib
+
+
+def build_agent(tmp_path):
+    (tmp_path / "notes.txt").write_text("version one\n", encoding="utf-8")
+    return Page(
+        FakeModelClient([]),
+        WorkspaceContext.build(tmp_path),
+        SessionStore(tmp_path / ".page" / "sessions"),
+        approval_policy="auto",
+    )
+
+
+def read_and_record(agent, args):
+    # 照 Agent 循环的做法：执行一次读取，再把结果记进本地历史。
+    result = agent.execute_tool("read_file", args)
+    agent.record(
+        {
+            "role": "tool",
+            "name": "read_file",
+            "args": args,
+            "content": result.content,
+            "metadata": dict(result.metadata),
+            "created_at": "2026-12-04T00:00:00+00:00",
+        }
+    )
+    return result
+
+
+def test_unchanged_file_still_reuses_the_cached_read(tmp_path):
+    agent = build_agent(tmp_path)
+    args = {"path": "notes.txt"}
+
+    for _ in range(2):
+        read_and_record(agent, args)
+    third = read_and_record(agent, args)
+
+    assert third.metadata["deduplicated_read"] is True
+    assert third.metadata["recovery_action"] == "cached_read"
+    assert third.metadata["tool_status"] == "ok"
+    assert "version one" in third.content
+
+
+def test_changed_file_is_not_served_stale_content_on_a_repeated_read(tmp_path):
+    agent = build_agent(tmp_path)
+    args = {"path": "notes.txt"}
+
+    read_and_record(agent, args)
+    read_and_record(agent, args)
+    # 两次读取之后文件被改了。第三次是重复读取，不能再把旧正文当成当前内容。
+    (tmp_path / "notes.txt").write_text("version two\n", encoding="utf-8")
+    third = read_and_record(agent, args)
+
+    assert "version one" not in third.content
+    assert third.metadata.get("deduplicated_read") is not True
+    assert third.metadata["tool_status"] == "rejected"
+    assert third.metadata["tool_error_code"] == "repeated_identical_call"
+    # 被拒绝的结果不能带“当前版本”的 source_hash：它没有描述文件的任何内容，
+    # 带上就会被下一轮的过期过滤当成有效的新鲜内容。
+    assert "source_hash" not in third.metadata
+
+
+def test_stale_cached_read_is_rejected_by_the_history_filter(tmp_path):
+    # 直接验证隐患本身：一条“正文旧、版本新”的读取记录会被当成仍然有效。
+    agent = build_agent(tmp_path)
+    args = {"path": "notes.txt"}
+    read_and_record(agent, args)
+
+    stale_content = agent.session["history"][-1]["content"]
+    (tmp_path / "notes.txt").write_text("version two\n", encoding="utf-8")
+    now_hash = memorylib.file_freshness("notes.txt", agent.root)
+
+    # 旧实现会写出这样的记录：正文是 version one，hash 却是改过之后的。
+    agent.record(
+        {
+            "role": "tool",
+            "name": "read_file",
+            "args": args,
+            "content": stale_content,
+            "metadata": {"source_path": "notes.txt", "source_hash": now_hash},
+        }
+    )
+    history = agent.session["history"]
+    # 带“旧 hash”的那条被过期过滤拦下，带“新 hash”的那条旧正文却通过了。
+    assert agent.context_manager._history_read_is_stale(history[0]) is True
+    assert agent.context_manager._history_read_is_stale(history[-1]) is False
+    assert "version one" in history[-1]["content"]
+
+
+def test_repeated_read_after_an_edit_is_not_cached_even_when_history_lacks_a_hash(tmp_path):
+    # 历史里的记录没有带版本号（旧会话、手工写入的记录）：无法确认版本一致，
+    # 不复用。往下走，返回“重复调用被拒绝”。
+    agent = build_agent(tmp_path)
+    args = {"path": "notes.txt"}
+    for _ in range(2):
+        agent.record({"role": "tool", "name": "read_file", "args": args, "content": "# notes.txt\nversion one"})
+
+    result = agent.execute_tool("read_file", args)
+
+    assert result.metadata["tool_status"] == "rejected"
+    assert result.metadata["tool_error_code"] == "repeated_identical_call"
+    assert "version one" not in result.content
````
