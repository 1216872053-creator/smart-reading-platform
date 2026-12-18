from core.llm import chat
from core.tools import TOOLS, run_tool_call


def run_agent(question, max_steps=3):
    messages = [{"role": "user", "content": question}]
    for _ in range(max_steps):
        reply = chat(messages,tools=TOOLS)
        if reply is None:
            return None

        calls = reply.get("tool_calls")

        if not calls:
            return reply["content"]
        messages.append(reply)

        for call in calls:
            tool_message = run_tool_call(call)
            messages.append(tool_message)
    return "已达到最大步数"
