"""定义原生工具调用与反馈，转换各 Provider 的工具签名和返回值。"""

import json
from dataclasses import asdict, dataclass, field


@dataclass(frozen=True)
class ToolCall:
    call_id: str
    name: str
    arguments: dict

    def to_dict(self):
        return asdict(self)


@dataclass(frozen=True)
class ToolObservation:
    """使用模型给出的调用 ID 回传工具结果，包含失败结果。"""

    call_id: str
    name: str
    content: str
    is_error: bool = False

    def to_dict(self):
        return asdict(self)


@dataclass
class ModelResponse:
    """模型回复及其后续请求所需的续接信息。"""

    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    continuation: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)
    # 服务端给的结束原因，原样透传（Anthropic 是 max_tokens / end_turn / ...，
    # OpenAI Responses 是 incomplete_details.reason 的取值，如 max_output_tokens）。
    # runtime 只认“被截断”，其余当正常结束。
    stop_reason: str = ""


class ModelRequestError(RuntimeError):
    """带类别的模型请求失败，让循环能按类别决定怎么停。

    category 取三种值：
    - auth：密钥或余额问题（401/402），人要介入；
    - request：请求本身被服务端拒绝（其余 4xx），重试没有意义；
    - transient：等一等能好（429、5xx、网络错误），适配器内重试，
      重试耗尽仍然失败时抛出，循环按“模型出错”处理。
    """

    def __init__(self, message, category="transient", status_code=None):
        super().__init__(message)
        self.category = category
        self.status_code = status_code


def classify_http_error(status_code):
    # 401/402 是“人要介入”：换密钥、充值。429 和 5xx 等一等能好。
    # 其余 4xx 才是请求本身有问题，重试没有意义。
    if status_code in {401, 402}:
        return "auth"
    if status_code == 429 or status_code >= 500:
        return "transient"
    return "request"


def parse_json_arguments(value):
    """将 Provider 参数转为字典，拒绝其他 JSON 值。"""
    if isinstance(value, dict):
        return dict(value)
    if not isinstance(value, str):
        raise ValueError("tool arguments must be a JSON object")
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValueError("tool arguments contain malformed JSON") from exc
    if not isinstance(parsed, dict):
        raise ValueError("tool arguments must be a JSON object")
    return parsed


def neutral_tool_definitions(tools):
    return [
        {
            "name": name,
            "description": str(tool.get("description", "")),
            "input_schema": dict(tool["input_schema"]),
        }
        for name, tool in tools.items()
    ]


def openai_tool_definitions(tools):
    return [
        {
            "type": "function",
            "name": tool["name"],
            "description": tool["description"],
            "parameters": tool["input_schema"],
            "strict": False,
        }
        for tool in tools
    ]


def anthropic_tool_definitions(tools):
    return [
        {
            "name": tool["name"],
            "description": tool["description"],
            "input_schema": tool["input_schema"],
        }
        for tool in tools
    ]


def openai_tool_calls(data):
    calls = []
    for item in data.get("output", []):
        if not isinstance(item, dict) or item.get("type") != "function_call":
            continue
        calls.append(
            ToolCall(
                call_id=str(item.get("call_id") or item.get("id") or ""),
                name=str(item.get("name") or ""),
                arguments=parse_json_arguments(item.get("arguments", {})),
            )
        )
    return calls


def anthropic_tool_calls(data):
    calls = []
    for item in data.get("content", []):
        if not isinstance(item, dict) or item.get("type") != "tool_use":
            continue
        calls.append(
            ToolCall(
                call_id=str(item.get("id") or ""),
                name=str(item.get("name") or ""),
                arguments=parse_json_arguments(item.get("input", {})),
            )
        )
    return calls
