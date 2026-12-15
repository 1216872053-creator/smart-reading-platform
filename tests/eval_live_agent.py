import json
from pathlib import Path
from core.llm import chat
from core.tools import TOOLS
from time import perf_counter

def evaluate_case(case):
    messages = [
        {"role": "user", "content": case["question"]}
    ]
    start = perf_counter()
    reply = chat(messages, tools= TOOLS)
    elapsed_ms = (perf_counter() - start) * 1000

    if reply is None:
        return {
            "question": case["question"],
            "expected_tool": case["expected_tool"],
            "actual_tool": None,
            "passed": False,
            "elapsed_ms": elapsed_ms,
        }
    calls = reply.get("tool_calls")

    if calls:
        actual_tool = calls[0]["function"]["name"]
    else:
        actual_tool = None

    passed = actual_tool == case["expected_tool"]
    return {
        "question": case["question"],
        "expected_tool": case["expected_tool"],
        "actual_tool": actual_tool,
        "passed": passed,
        "elapsed_ms": elapsed_ms,
    }

DOC_path = Path("tests/live_agent_cases.json")
with open(DOC_path,"r",encoding="utf-8") as f:
    doc = json.load(f)
print(len(doc))
print(doc[0])

results = []

for case in doc:
    result = evaluate_case(case)
    results.append(result)
    print(result)

print("总题数:", len(results))
print("通过数:", sum(r["passed"] for r in results))
total_ms = sum(r["elapsed_ms"] for r in results)
average_ms = total_ms / len(results)

print(f"总耗时: {total_ms:.2f} 毫秒")
print(f"平均耗时: {average_ms:.2f} 毫秒")

result_path = Path("tests/live_agent_results.json")

with open(result_path, "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

stats = {
    "calculator": {"total": 0, "correct": 0},
    "search_kb": {"total": 0, "correct": 0},
    "get_time": {"total": 0, "correct": 0},
    None: {"total": 0, "correct": 0}
}
for r in results:
    tool = r["expected_tool"]
    stats[tool]["total"] += 1

    if r["passed"]:
        stats[tool]["correct"] += 1

for tool, data in stats.items():
    total = data["total"]
    correct = data["correct"]

    if total > 0:
        rate = correct / total * 100
        print(f"{tool}: {correct}/{total}，准确率 {rate:.1f}%")
