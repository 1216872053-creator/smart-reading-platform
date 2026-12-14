import json
from pathlib import Path
from core.llm import chat
from core.tools import TOOLS

DOC_path = Path("tests/live_agent_cases.json")
with open(DOC_path,"r",encoding="utf-8") as f:
    doc = json.load(f)
print(len(doc))
print(doc[0])

results = []

for case in doc:

    messages = [
        {"role": "user", "content": case["question"]}
    ]

    reply = chat(messages, tools=TOOLS)

    print(reply)

    if reply is None:
        print("请求失败:", case["question"])
        results.append(False)
        continue

    calls = reply.get("tool_calls")

    if calls:
        actual_tool = calls[0]["function"]["name"]
    else:
        actual_tool = None

    print("实际工具:", actual_tool)
    print("预期工具:", case["expected_tool"])
    passed = actual_tool == case["expected_tool"]
    results.append(passed)  # 补这一行
    print("是否选对:", passed)
print("总题数:", len(results))
print("通过数:", sum(results))
