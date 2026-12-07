"""通过统一的 complete 接口请求各模型后端。

适配器负责 HTTP、重试与响应解析。文本模式返回字符串，原生工具模式
还返回调用、续接状态和用量。AgentLoop 据此决定下一步。
"""

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from http.client import RemoteDisconnected

from .tool_calling import (
    ModelRequestError,
    ModelResponse,
    anthropic_tool_calls,
    anthropic_tool_definitions,
    classify_http_error,
    openai_tool_calls,
    openai_tool_definitions,
)

OPENAI_COMPATIBLE_USER_AGENT = "page/0.1"
MAX_ATTEMPTS = 3
MAX_RETRY_AFTER_SECONDS = 60


def retry_delay_seconds(exc, attempt):
    """返回这次失败后该等多少秒再重试；返回 None 表示不要再重试。

    优先采用 Retry-After 给出的秒数或 HTTP 日期，缺失时每次增加 0.5 秒，
    上界为 8 秒。服务端要求等待超过 60 秒时停止重试。
    HTTP 429、5xx 和没有状态码的网络错误可重试。
    """
    status = getattr(exc, "code", None)
    if status is not None and classify_http_error(status) != "transient":
        return None
    if attempt >= MAX_ATTEMPTS - 1:
        return None
    retry_after = None
    headers = getattr(exc, "headers", None)
    if headers is not None:
        raw = headers.get("Retry-After") if hasattr(headers, "get") else None
        if raw:
            retry_after = _parse_retry_after(str(raw).strip())
    if retry_after is None:
        retry_after = min(8.0, 0.5 * (attempt + 1))
    if retry_after > MAX_RETRY_AFTER_SECONDS:
        return None
    return retry_after


def _parse_retry_after(value):
    # Retry-After 可以是秒数，也可以是一个 HTTP 日期。解析不了就返回 None。
    try:
        return float(value)
    except ValueError:
        pass
    try:
        from email.utils import parsedate_to_datetime

        target = parsedate_to_datetime(value)
        return max(0.0, (target - datetime.now(timezone.utc)).total_seconds())
    except Exception:
        return None


def _trace_http(callback, event, url, attempt, **payload):
    if callback is None:
        return
    # 认证请求头不采集；URL 里的用户信息也不能进入日志。
    parsed = urllib.parse.urlsplit(url)
    safe_url = parsed._replace(netloc=parsed.netloc.rsplit("@", 1)[-1]).geturl()
    callback(event, {"url": safe_url, "attempt": attempt, **payload})


class FakeModelClient:
    """依次返回预设结果，并留存收到的 Prompt，供离线验证使用。"""

    def __init__(self, outputs):
        self.outputs = list(outputs)
        self.prompts = []
        self.supports_prompt_cache = False
        self.last_completion_metadata = {}

    def complete(self, prompt, max_new_tokens, **kwargs):
        self.prompts.append(prompt)
        if not getattr(self, "last_completion_metadata", None):
            self.last_completion_metadata = {}
        if not self.outputs:
            raise RuntimeError("fake model ran out of outputs")
        return self.outputs.pop(0)


class OllamaModelClient:
    """通过本地 Ollama 的生成接口发送文本 Prompt。"""

    supports_http_trace = True

    def __init__(self, model, host, temperature, top_p, timeout):
        self.model = model
        self.host = host.rstrip("/")
        self.temperature = temperature
        self.top_p = top_p
        self.timeout = timeout
        self.supports_prompt_cache = False
        self.last_completion_metadata = {}
        self.provider_name = "ollama"

    def complete(self, prompt, max_new_tokens, *, trace_callback=None, **kwargs):
        # Ollama 当前不支持我们这里接入的 prompt cache 语义，
        # 所以 runtime 传下来的缓存参数会被忽略。
        self.last_completion_metadata = {}
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "raw": False,
            "think": False,
            "options": {
                "num_predict": max_new_tokens,
                "temperature": self.temperature,
                "top_p": self.top_p,
            },
        }
        request = urllib.request.Request(
            self.host + "/api/generate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        _trace_http(trace_callback, "model_http_request", request.full_url, 1, body=payload)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body_text = response.read().decode("utf-8")
                _trace_http(
                    trace_callback, "model_http_response", request.full_url, 1,
                    status=getattr(response, "status", None), body=body_text,
                )
                data = json.loads(body_text)
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            _trace_http(trace_callback, "model_http_response", request.full_url, 1, status=exc.code, body=body)
            raise RuntimeError(f"Ollama request failed with HTTP {exc.code}: {body}") from exc
        except urllib.error.URLError as exc:
            _trace_http(trace_callback, "model_http_error", request.full_url, 1, error=str(exc))
            raise RuntimeError(
                "Could not reach Ollama.\n"
                "Make sure `ollama serve` is running and the model is available.\n"
                f"Host: {self.host}\n"
                f"Model: {self.model}"
            ) from exc
        except OSError as exc:
            _trace_http(trace_callback, "model_http_error", request.full_url, 1, error=str(exc))
            raise

        if data.get("error"):
            raise RuntimeError(f"Ollama error: {data['error']}")
        return data.get("response", "")


def _normalize_versioned_base_url(base_url):
    base = str(base_url).rstrip("/")
    if not base.endswith("/v1"):
        base += "/v1"
    return base


def _extract_openai_text(data):
    if data.get("output_text"):
        return data["output_text"]

    for item in data.get("output", []):
        for content in item.get("content", []):
            if isinstance(content, dict):
                text = content.get("text")
                if text:
                    return text

    choices = data.get("choices", [])
    if choices:
        message = choices[0].get("message", {})
        content = message.get("content")
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            for item in content:
                if isinstance(item, dict):
                    text = item.get("text")
                    if text:
                        return text

    return ""


def _iter_sse_events(body_text):
    # 部分兼容后端会在非流式请求中返回 SSE，提取逻辑沿用其 JSON 事件。
    for line in body_text.splitlines():
        line = line.strip()
        if not line.startswith("data:"):
            continue
        payload = line[len("data:"):].strip()
        if not payload or payload == "[DONE]":
            continue
        try:
            yield json.loads(payload)
        except json.JSONDecodeError:
            continue


def _extract_openai_text_from_sse(body_text):
    last_response = None
    deltas = []
    for event in _iter_sse_events(body_text):
        event_type = event.get("type", "")
        if event_type == "response.output_text.delta":
            delta = event.get("delta")
            if isinstance(delta, str):
                deltas.append(delta)
            continue
        if event_type == "response.output_text.done":
            text = event.get("text")
            if isinstance(text, str) and text:
                return text
        part = event.get("part")
        if isinstance(part, dict):
            text = part.get("text")
            if isinstance(text, str) and text:
                return text
        item = event.get("item")
        if isinstance(item, dict):
            text = _extract_openai_text({"output": [item]})
            if text:
                return text
        response = event.get("response")
        if isinstance(response, dict):
            last_response = response
            text = _extract_openai_text(response)
            if text:
                return text
        text = _extract_openai_text(event)
        if text:
            return text
    if deltas:
        return "".join(deltas)
    if isinstance(last_response, dict):
        return _extract_openai_text(last_response)
    return ""


def _extract_openai_response_from_sse(body_text):
    """提取 SSE 文本以及能提供工具调用和用量的响应对象。"""
    last_response = None
    deltas = []
    for event in _iter_sse_events(body_text):
        response = event.get("response")
        if isinstance(response, dict):
            last_response = response
            if event.get("type") == "response.completed":
                text = _extract_openai_text(response)
                if text:
                    return text, response
        event_type = event.get("type", "")
        if event_type == "response.output_text.delta":
            delta = event.get("delta")
            if isinstance(delta, str):
                deltas.append(delta)
        elif event_type == "response.output_text.done":
            text = event.get("text")
            if isinstance(text, str) and text:
                return text, last_response or {}
        else:
            text = _extract_openai_text(event)
            if text:
                return text, event
    if deltas:
        return "".join(deltas), last_response or {}
    if isinstance(last_response, dict):
        return _extract_openai_text(last_response), last_response
    return "", {}


def _extract_usage_cache_details(data):
    # 把不同 OpenAI-compatible 返回里的 usage 字段整理成统一结构，
    # 让 runtime/trace/report 不需要关心 provider 细节。
    usage = data.get("usage") or {}
    input_tokens = usage.get("input_tokens", usage.get("prompt_tokens"))
    output_tokens = usage.get("output_tokens", usage.get("completion_tokens"))
    input_details = usage.get("input_tokens_details") or usage.get("prompt_tokens_details") or {}
    cached_tokens = int(input_details.get("cached_tokens") or 0)
    total_tokens = usage.get("total_tokens")
    if total_tokens is None and isinstance(input_tokens, int) and isinstance(output_tokens, int):
        total_tokens = input_tokens + output_tokens
    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens,
        "cached_tokens": cached_tokens,
        "cache_hit": cached_tokens > 0,
    }


class OpenAICompatibleModelClient:
    """适配 Responses API，并保留服务端响应 ID 用于工具续接。"""

    supports_http_trace = True

    def __init__(self, model, base_url, api_key, temperature, timeout):
        self.model = model
        self.base_url = _normalize_versioned_base_url(base_url)
        self.api_key = api_key
        self.temperature = temperature
        self.timeout = timeout
        # 当前只在明确支持 prompt cache 语义的后端上启用这条链路，
        # 避免对不支持的后端传一个"看起来统一、其实没意义"的伪参数。
        self.supports_prompt_cache = any(host in self.base_url for host in ("openai.com", "right.codes"))
        self.last_completion_metadata = {}
        self.provider_name = "openai"

    def complete(
        self,
        prompt,
        max_new_tokens,
        prompt_cache_key=None,
        prompt_cache_retention=None,
        tools=None,
        observations=None,
        continuation=None,
        trace_callback=None,
    ):
        """发送 Prompt 或待续接的工具结果，保存返回的用量和缓存数据。"""
        self.last_completion_metadata = {}
        native = tools is not None
        observations = list(observations or [])
        continuation = dict(continuation or {})
        request_input = [
            {
                "role": "user",
                "content": [{"type": "input_text", "text": prompt}],
            }
        ]
        if native and observations:
            # 后端根据 previous_response_id 恢复对话，本次 input 只携带工具结果。
            request_input = [
                {
                    "type": "function_call_output",
                    "call_id": item["call_id"],
                    "output": item["content"],
                }
                for item in observations
            ]
        payload = {
            "model": self.model,
            "input": request_input,
            "max_output_tokens": max_new_tokens,
            "stream": False,
        }
        if self.temperature is not None:
            payload["temperature"] = self.temperature
        if native:
            payload["tools"] = openai_tool_definitions(tools)
            previous_response_id = str(continuation.get("response_id", ""))
            if previous_response_id:
                payload["previous_response_id"] = previous_response_id
        # runtime 传入的是"稳定前缀"的签名，而不是整段 prompt 的签名。
        # 这样缓存复用针对的是稳定段，不会因为动态 history 每轮变化而失效。
        if self.supports_prompt_cache and prompt_cache_key:
            payload["prompt_cache_key"] = prompt_cache_key
        if self.supports_prompt_cache and prompt_cache_retention:
            payload["prompt_cache_retention"] = prompt_cache_retention

        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": OPENAI_COMPATIBLE_USER_AGENT,
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        request = urllib.request.Request(
            self.base_url + "/responses",
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        attempts = MAX_ATTEMPTS
        for attempt in range(attempts):
            _trace_http(trace_callback, "model_http_request", request.full_url, attempt + 1, body=payload)
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    body_text = response.read().decode("utf-8")
                    _trace_http(
                        trace_callback, "model_http_response", request.full_url, attempt + 1,
                        status=getattr(response, "status", None), body=body_text,
                    )
                    headers = getattr(response, "headers", {}) or {}
                    content_type = headers.get("Content-Type", "")
                break
            except urllib.error.HTTPError as exc:
                body = exc.read().decode("utf-8", errors="replace")
                _trace_http(
                    trace_callback, "model_http_response", request.full_url, attempt + 1,
                    status=exc.code, body=body,
                )
                delay = retry_delay_seconds(exc, attempt)
                if delay is not None:
                    time.sleep(delay)
                    continue
                raise ModelRequestError(
                    f"OpenAI-compatible request failed with HTTP {exc.code}: {body}",
                    category=classify_http_error(exc.code),
                    status_code=exc.code,
                ) from exc
            except (urllib.error.URLError, RemoteDisconnected) as exc:
                _trace_http(trace_callback, "model_http_error", request.full_url, attempt + 1, error=str(exc))
                if attempt < attempts - 1:
                    time.sleep(min(8.0, 0.5 * (attempt + 1)))
                    continue
                raise ModelRequestError(
                    "Could not reach the OpenAI-compatible backend.\n"
                    f"Base URL: {self.base_url}\n"
                    f"Model: {self.model}",
                    category="transient",
                ) from exc
            except OSError as exc:
                _trace_http(trace_callback, "model_http_error", request.full_url, attempt + 1, error=str(exc))
                raise

        # 有些兼容后端返回普通 JSON，有些返回 SSE。
        # 这里两种都接住，并尽量统一抽取文本和 usage/cache 元数据。
        if content_type.startswith("text/event-stream") or body_text.lstrip().startswith("data:"):
            text, response_data = _extract_openai_response_from_sse(body_text)
            if isinstance(response_data, dict) and response_data:
                # 这些元数据会一路传回 runtime，进入 trace 和 report，
                # 用来观察 prompt cache 是否真的命中。
                self.last_completion_metadata = {
                    "prompt_cache_supported": self.supports_prompt_cache,
                    "prompt_cache_key": prompt_cache_key,
                    "prompt_cache_retention": prompt_cache_retention,
                    **_extract_usage_cache_details(response_data),
                }
            if native and isinstance(response_data, dict) and response_data:
                return ModelResponse(
                    text=text,
                    tool_calls=openai_tool_calls(response_data),
                    continuation={"response_id": str(response_data.get("id", ""))},
                    metadata=dict(self.last_completion_metadata),
                    stop_reason=_openai_stop_reason(response_data),
                )
            if text:
                return text
            raise RuntimeError("OpenAI-compatible error: could not extract text from event stream response")

        try:
            data = json.loads(body_text)
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                "OpenAI-compatible error: backend returned non-JSON content that could not be parsed"
            ) from exc
        if data.get("error"):
            raise RuntimeError(f"OpenAI-compatible error: {data['error']}")
        self.last_completion_metadata = {
            "prompt_cache_supported": self.supports_prompt_cache,
            "prompt_cache_key": prompt_cache_key,
            "prompt_cache_retention": prompt_cache_retention,
            **_extract_usage_cache_details(data),
        }
        text = _extract_openai_text(data)
        if native:
            return ModelResponse(
                text=text,
                tool_calls=openai_tool_calls(data),
                continuation={"response_id": str(data.get("id", ""))},
                metadata=dict(self.last_completion_metadata),
                stop_reason=_openai_stop_reason(data),
            )
        return text


def _openai_stop_reason(data):
    # Responses API 没有 stop_reason 字段。只有 status 为 incomplete 时才说明
    # 输出没写完（多数是 max_output_tokens），此时取出具体原因。
    if data.get("status") != "incomplete":
        return ""
    details = data.get("incomplete_details") or {}
    return str(details.get("reason") or "incomplete")


def _extract_anthropic_text(data):
    # print(data)
    for item in data.get("content", []):
        if isinstance(item, dict) and item.get("type") == "text":
            text = item.get("text")
            if isinstance(text, str) and text:
                return text
    return ""


class AnthropicCompatibleModelClient:
    """适配 Messages API，包括使用该接口的 DeepSeek 配置。"""

    supports_http_trace = True

    def __init__(self, model, base_url, api_key, temperature, timeout):
        self.model = model
        self.base_url = _normalize_versioned_base_url(base_url)
        self.api_key = api_key
        self.temperature = temperature
        self.timeout = timeout
        self.supports_prompt_cache = False
        self.last_completion_metadata = {}
        self.provider_name = "anthropic"

    def complete(
        self,
        prompt,
        max_new_tokens,
        prompt_cache_key=None,
        prompt_cache_retention=None,
        tools=None,
        observations=None,
        continuation=None,
        trace_callback=None,
    ):
        """发送消息并保留原生工具续接需要的消息列表。"""
        # 为了保持统一接口，runtime 仍然会传缓存参数进来；
        # 这里只是显式丢弃，因为当前 Anthropic-compatible 路径没有接缓存复用。
        del prompt_cache_key, prompt_cache_retention
        self.last_completion_metadata = {}
        native = tools is not None
        observations = list(observations or [])
        continuation = dict(continuation or {})
        messages = list(continuation.get("messages", []) or [])
        if not messages:
            messages = [
                {
                    "role": "user",
                    "content": [{"type": "text", "text": prompt}],
                }
            ]
        if native and observations:
            # Messages API 需要前轮的 assistant 消息与本轮 tool_result 一起回传。
            messages.append(
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": item["call_id"],
                            "content": item["content"],
                            "is_error": bool(item.get("is_error", False)),
                        }
                        for item in observations
                    ],
                }
            )
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_new_tokens,
            "stream": False,
        }
        if self.temperature is not None:
            payload["temperature"] = self.temperature
        if native:
            payload["tools"] = anthropic_tool_definitions(tools)

        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
        }

        request = urllib.request.Request(
            self.base_url + "/messages",
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        attempts = MAX_ATTEMPTS
        last_content_types = []
        for attempt in range(attempts):
            _trace_http(trace_callback, "model_http_request", request.full_url, attempt + 1, body=payload)
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    body_text = response.read().decode("utf-8")
                    _trace_http(
                        trace_callback, "model_http_response", request.full_url, attempt + 1,
                        status=getattr(response, "status", None), body=body_text,
                    )
            except urllib.error.HTTPError as exc:
                body = exc.read().decode("utf-8", errors="replace")
                _trace_http(
                    trace_callback, "model_http_response", request.full_url, attempt + 1,
                    status=exc.code, body=body,
                )
                delay = retry_delay_seconds(exc, attempt)
                if delay is not None:
                    time.sleep(delay)
                    continue
                raise ModelRequestError(
                    f"Anthropic-compatible request failed with HTTP {exc.code}: {body}",
                    category=classify_http_error(exc.code),
                    status_code=exc.code,
                ) from exc
            except (urllib.error.URLError, RemoteDisconnected) as exc:
                _trace_http(trace_callback, "model_http_error", request.full_url, attempt + 1, error=str(exc))
                if attempt < attempts - 1:
                    time.sleep(min(8.0, 0.5 * (attempt + 1)))
                    continue
                raise ModelRequestError(
                    "Could not reach the Anthropic-compatible backend.\n"
                    f"Base URL: {self.base_url}\n"
                    f"Model: {self.model}",
                    category="transient",
                ) from exc
            except OSError as exc:
                _trace_http(trace_callback, "model_http_error", request.full_url, attempt + 1, error=str(exc))
                raise
            try:
                data = json.loads(body_text)
            except json.JSONDecodeError as exc:
                raise RuntimeError(
                    "Anthropic-compatible error: backend returned non-JSON content that could not be parsed"
                ) from exc
            if data.get("error"):
                raise RuntimeError(f"Anthropic-compatible error: {data['error']}")
            self.last_completion_metadata = {
                "prompt_cache_supported": False,
                **_extract_usage_cache_details(data),
            }
            text = _extract_anthropic_text(data)
            if native:
                content = list(data.get("content", []) or [])
                return ModelResponse(
                    text=text,
                    tool_calls=anthropic_tool_calls(data),
                    continuation={
                        "messages": messages + [{"role": "assistant", "content": content}]
                    },
                    metadata=dict(self.last_completion_metadata),
                    stop_reason=str(data.get("stop_reason") or ""),
                )
            if text:
                return text
            last_content_types = [
                str(item.get("type", "unknown"))
                for item in data.get("content", [])
                if isinstance(item, dict)
            ]
            if attempt < attempts - 1:
                time.sleep(0.5 * (attempt + 1))
                continue
        types = ",".join(last_content_types) or "none"
        raise RuntimeError(
            "Anthropic-compatible error: response contained no final text "
            f"after {attempts} attempts (content types: {types})"
        )
