from unittest.mock import patch
from core.agent import run_agent

call1 = {
    "id": "call_mul",
    "type": "function",
    "function": {
        "name": "calculator",
        "arguments": '{"a":7,"b":8,"operator":"multiply"}'
    }
}

call2 = {
    "id": "call_add",
    "type": "function",
    "function": {
        "name": "calculator",
        "arguments": '{"a":7,"b":8,"operator":"add"}'
    }
}
first = {
    "role": "assistant",
    "content": None,
    "tool_calls": [call1,call2]
}

second = {
    "role": "assistant",
    "content": "乘法结果是56，加法结果是15"
}

with patch("core.agent.chat", side_effect=[first, second]) as chat:
    answer = run_agent("同时计算7乘8和7加8")

    messages = chat.call_args.args[0]

    print("请求次数:", chat.call_count)
    print("消息列表:", messages)


passed = (
    chat.call_count == 2
    and len(messages) == 4
    and messages[2]["role"] == "tool"
    and messages[2]["tool_call_id"] == "call_mul"
    and messages[2]["content"] == "56"
    and messages[3]["tool_call_id"] == "call_add"
    and messages[3]["content"] == "15"
)

print("multiple_tools:", passed)

empty_reply = {
    "role": "assistant",
    "content": "你好！",
    "tool_calls": []
}

with patch("core.agent.chat", return_value=empty_reply) as chat:
    answer = run_agent("你好")

    passed = (
        answer == "你好！"
        and chat.call_count == 1
    )

print("empty_tool_calls:", passed)
