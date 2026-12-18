from unittest.mock import patch
from core.agent import run_agent

call = {
    "id": "call_weather",
    "type": "function",
    "function": {
        "name": "weather",
        "arguments": "{}"
    }
}
first = {"role": "assistant", "content": None, "tool_calls": [call]}
second = {"role": "assistant", "content": "暂时无法查询天气"}

with patch("core.agent.chat", side_effect=[first, second]) as chat:
    answer = run_agent("今天天气怎么样？")
    tool_message = chat.call_args.args[0][-1]

    passed = (
        chat.call_count == 2
        and tool_message["role"] == "tool"
        and tool_message["tool_call_id"] == call["id"]
        and "未知工具" in tool_message["content"]
    )

print("unknown_tool:", passed)

call = {
    "id": "call_missing",
    "type": "function",
    "function": {
        "name": "calculator",
        "arguments": '{"a":7,"operator":"multiply"}'
    }
}
first = {"role": "assistant", "content": None, "tool_calls": [call]}
second = {"role": "assistant", "content": "请提供第二个数字"}

with patch("core.agent.chat", side_effect=[first, second]) as chat:
    answer = run_agent("请帮我计算7乘以多少")
    tool_message = chat.call_args.args[0][-1]

    passed = (
        chat.call_count == 2
        and tool_message["role"] == "tool"
        and tool_message["tool_call_id"] == call["id"]
        and "missing" in tool_message["content"]
    )

print("missing_argument:", passed)
call = {
    "id": "call_type",
    "type": "function",
    "function": {
        "name": "calculator",
        "arguments": '{"a":"7","b":8,"operator":"multiply"}'
    }
}
first = {"role": "assistant", "content": None, "tool_calls": [call]}
second = {"role": "assistant", "content": 	"请输入正确的数字"}

with patch("core.agent.chat", side_effect=[first, second]) as chat:
    answer = run_agent(	"计算7乘8")
    tool_message = chat.call_args.args[0][-1]

    passed = (
        chat.call_count == 2
        and tool_message["role"] == "tool"
        and tool_message["tool_call_id"] == call["id"]
        and "a 必须是数字" in tool_message["content"]
    )

print("invalid_type:", passed)

call = {
    "id": 	"call_json",
    "type": "function",
    "function": {
        "name": "calculator",
        "arguments": '{"a":7,"b":8,"operator":"multiply"'
    }
}
first = {"role": "assistant", "content": None, "tool_calls": [call]}
second = {"role": "assistant", "content": "参数格式错误"}

with patch("core.agent.chat", side_effect=[first, second]) as chat:
    answer = run_agent("计算7乘8")
    tool_message = chat.call_args.args[0][-1]

    passed = (
        chat.call_count == 2
        and tool_message["role"] == "tool"
        and tool_message["tool_call_id"] == call["id"]
        and "Expecting" in tool_message["content"]
    )

print("invalid_json:", passed)

call = {
    "id": 	"call_empty",
    "type": "function",
    "function": {
        "name": "search_kb",
        "arguments": '{"question":"   "}'
    }
}
first = {"role": "assistant", "content": None, "tool_calls": [call]}
second = {"role": "assistant", "content": "请输入有效的问题"}

with patch("core.agent.chat", side_effect=[first, second]) as chat:
    answer = run_agent("帮我查询知识库")
    tool_message = chat.call_args.args[0][-1]

    passed = (
        chat.call_count == 2
        and tool_message["role"] == "tool"
        and tool_message["tool_call_id"] == call["id"]
        and "输入为空" in tool_message["content"]
    )

print("empty_question:", passed)

with patch("core.agent.chat", return_value=None) as chat:
    answer = run_agent("你好")

    passed = (
        answer is None
        and chat.call_count == 1
    )

print("request_failed:", passed)
