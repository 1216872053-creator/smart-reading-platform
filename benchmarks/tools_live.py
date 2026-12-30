"""复用首轮选择题及真实工具分发，单次最多 20 个模型请求。"""
import hashlib
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from time import perf_counter

from core import llm, tools

CASE_HASH = "8736ca8db67ea1fd391b74dc99be5b7adde29d6f6dce39f4f15053043489acb7"
EXPECTED = [7006652, 2468642, 2, 3333, -1111]


def check_result(i, call, message):
    if message["role"] != "tool" or message["tool_call_id"] != call["id"]:
        return False
    val = json.loads(message["content"])
    if i < 5:
        return val == EXPECTED[i]
    if i < 10:
        stamp = datetime.fromisoformat(val)
        return (stamp.utcoffset() == timedelta(hours=8)
                and abs((datetime.now(stamp.tzinfo) - stamp).total_seconds()) < 60)
    return bool(val) and all(d["content"].strip() and "id" in d for d in val)


def run():
    if len(sys.argv) != 3 or sys.argv[1] != "--live":
        raise SystemExit("用法：python -m benchmarks.tools_live --live 新文件.jsonl")
    raw = Path("tests/live_agent_cases.json").read_bytes()
    if hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest() != CASE_HASH:
        raise SystemExit("题集有变化，需先复核题目与评分规则")
    cases = json.loads(raw)
    llm.load_key()
    os.environ["HF_HUB_OFFLINE"] = "1"
    # 先验证本地资源，避免缺少索引时浪费 API 额度。
    collection = tools.get_collection()
    if collection.count() != 209 or len(tools.load_docs()) != 209:
        raise SystemExit("请使用 209 块示例库")
    tools.get_model()
    with Path(sys.argv[2]).open("x", encoding="utf8") as out:
        for i, case in enumerate(cases):
            row = dict(n=i+1, expected=case["expected_tool"], selected=False,
                       executed=False, actual=None, calls=0)
            start = perf_counter()
            try:
                reply = llm.chat([{"role":"user","content":case["question"]}], tools=tools.TOOLS)
                row["model_ms"] = round((perf_counter() - start)*1000, 2)
                if not reply:
                    raise ValueError("no reply")
                calls = reply.get("tool_calls") or []
                row["calls"] = len(calls)
                if calls:
                    name = calls[0]["function"]["name"]
                    row["actual"] = name if name in {"calculator","get_time","search_kb"} else "other"
                row["selected"] = row["expected"] == row["actual"]
                if row["selected"] and len(calls) == 1 and row["expected"]:
                    message = tools.run_tool_call(calls[0])
                    row["executed"] = check_result(i, calls[0], message)
            except Exception as exc:
                row["error"] = type(exc).__name__
            row["elapsed_ms"] = round((perf_counter() - start)*1000, 2)
            print(json.dumps(row), file=out, flush=True)
            print(row["n"], row["actual"], row["selected"], row["executed"], flush=True)


if __name__ == "__main__":
    run()
