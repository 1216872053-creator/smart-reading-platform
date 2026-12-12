import json
from unittest.mock import patch

from core.agent import run_agent

call = {
    "id": "call_search",
    "type": "function",
    "function": {
        "name": "search_kb",
        "arguments": '{"question":"test question"}',
    },
}
first = {"role": "assistant", "content": None, "tool_calls": [call]}
second = {"role": "assistant", "content": "56"}
expected_docs = [{"id": 194, "source": "sample.pdf", "page": 4}]
with patch("core.tools.search_kb_tool", return_value=expected_docs):
    with patch("core.agent.chat", side_effect=[first, second]) as chat:
        run_agent("What is 7 times 8?")
        tool_message = chat.call_args.args[0][-1]
        passed = (
            chat.call_count == 2
            and tool_message["role"] == "tool"
            and tool_message["tool_call_id"] == call["id"]
            and json.loads(tool_message["content"]) == expected_docs
        )


print("search_kb:", passed)

calc_call = {
    "id": "call_calc",
    "type": "function",
    "function": {
        "name": "calculator",
        "arguments": '{"a":7,"b":8,"operator":"multiply"}',
    },
}
calc_first = {"role": "assistant", "content": None, "tool_calls": [calc_call]}
calc_second = {"role": "assistant", "content": "56"}

with patch("core.agent.chat", side_effect=[calc_first, calc_second]) as calc_chat:
    run_agent("What is 7 times 8?")
    calc_message = calc_chat.call_args.args[0][-1]
    calc_passed = (
        calc_chat.call_count == 2
        and calc_message["role"] == "tool"
        and calc_message["tool_call_id"] == calc_call["id"]
        and json.loads(calc_message["content"]) == 56
    )

print("calculator:", calc_passed)

calc_call = {
    "id": "call_time",
    "type": "function",
    "function": {
        "name": "get_time",
        "arguments": "{}",
    },
}
calc_first = {"role": "assistant", "content": None, "tool_calls": [calc_call]}
calc_second = {"role": "assistant", "content": "Shanghai time is 12:00:00."}
expected_time = "2026-12-10T12:00:00+08:00"
with patch("core.tools.get_time", return_value=expected_time):
    with patch("core.agent.chat", side_effect=[calc_first, calc_second]) as calc_chat:
        run_agent("What time is it in Shanghai?")
        calc_message = calc_chat.call_args.args[0][-1]
        calc_passed = (
            calc_chat.call_count == 2
            and calc_message["role"] == "tool"
            and calc_message["tool_call_id"] == calc_call["id"]
            and json.loads(calc_message["content"]) == expected_time
        )

print("get_time:", calc_passed)

zero_call = {
    "id": "call_zero",
    "type": "function",
    "function": {
        "name": "calculator",
        "arguments": '{"a":8,"b":0,"operator":"divide"}',
    },
}
zero_first = {"role": "assistant", "content": None, "tool_calls": [zero_call]}
zero_second = {"role": "assistant", "content": "Cannot divide by zero."}

with patch("core.agent.chat", side_effect=[zero_first, zero_second]) as zero_chat:
    run_agent("What is 8 divided by 0?")
    zero_message = zero_chat.call_args.args[0][-1]
    zero_passed = (
        zero_chat.call_count == 2
        and zero_message["role"] == "tool"
        and zero_message["tool_call_id"] == zero_call["id"]
        and "不能除以 0" in zero_message["content"]
    )
print("divide_by_zero:", zero_passed)

with patch("core.agent.chat", side_effect=[zero_first, zero_first]) as limit_chat:
    answer = run_agent("Test the step limit.", max_steps=2)
    limit_passed = (
        limit_chat.call_count == 2
        and answer == "已达到最大步数"
    )

print("max_steps:", limit_passed)

plain_reply = {"role": "assistant", "content": "Hello!"}

with patch("core.agent.chat", return_value=plain_reply) as plain_chat:
    answer = run_agent("Hello")
    plain_passed = (
        plain_chat.call_count == 1
        and answer == "Hello!"
    )

print("plain_answer:", plain_passed)
