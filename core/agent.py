from core.llm import chat
from core.tools import TOOLS, run_tool_call


def run_agent(question, max_steps=3, *, on_tool_result=None, search=None, history=None):
    messages = [
        *(history or []),
        {"role": "user", "content": question}
    ]
    for _ in range(max_steps):
        reply = chat(messages, tools=TOOLS)
        if reply is None:
            return None
        calls = reply.get("tool_calls")
        if not calls:
            return reply["content"]

        messages.append(reply)
        for call in calls:
            try:
                tool_message = run_tool_call(call) if search is None else run_tool_call(call, search=search)
            except (ValueError, TypeError, KeyError) as error:
                tool_message = {
                    "role": "tool",
                    "tool_call_id": call["id"],
                    "content": f"工具执行失败：{error}",
                }
            else:
                if on_tool_result is not None:
                    on_tool_result(call, tool_message)
            messages.append(tool_message)
    return "已达到最大步数"
