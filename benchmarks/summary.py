"""只读汇总 D37 的原始计时和评分，不调用模型。"""
import json
from collections import Counter
from math import ceil
from pathlib import Path
from statistics import mean
import sys


def read_lines(path, n):
    rows = [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]
    if len(rows) != n:
        raise ValueError(f"{path.name} 行数不符，期望 {n}，实际 {len(rows)}")
    return rows


def latency(rows, key):
    values = sorted(r[key] for r in rows if r["ok"])
    if not values:
        return None
    return {"avg": round(mean(values), 2), "p95": values[ceil(.95*len(values))-1]}


def summarize(folder):
    result = {}
    if (folder/"parsing.json").exists():
        result["parsing"] = json.loads((folder/"parsing.json").read_text(encoding="utf8"))
    if (folder/"retrieval.json").exists():
        rows = json.loads((folder/"retrieval.json").read_text(encoding="utf8"))
        if [r["n"] for r in rows] != list(range(1, 21)):
            raise ValueError("检索题目不完整")
        result["retrieval"] = {
            "hits": sum(r["hit"] for r in rows),
            "cases": len(rows),
            "misses": [r["n"] for r in rows if not r["hit"]],
            "macro_recall": round(mean(r["recall"] for r in rows), 6),
            "mean_ms": round(mean(r["ms"] for r in rows), 3)}
    if (folder/"tools.jsonl").exists():
        rows = read_lines(folder/"tools.jsonl", 20)
        if [r["n"] for r in rows] != list(range(1, 21)):
            raise ValueError("工具题号不完整")
        need = [r for r in rows if r["expected"]]
        attempted = [r for r in need if r["selected"] and r["calls"] == 1]
        result["tools"] = {
            "first_correct": sum(r["selected"] for r in rows),
            "required": len(need), "attempted": len(attempted),
            "successful": sum(r["executed"] for r in attempted),
            "by_tool": dict(Counter(r["expected"] for r in attempted if r["executed"])),
            "multiple": [r["n"] for r in rows if r["calls"] > 1],
            "errors": [r["n"] for r in rows if "error" in r]}
    for name in ["mock", "live"]:
        if not (folder/f"{name}.jsonl").exists():
            continue
        rows = read_lines(folder/f"{name}.jsonl", 20)
        result[name] = {}
        for width in [1, 4]:
            subset = [r for r in rows if r["concurrency"] == width]
            if len(subset) != 4*width or any(r["live"] != (name=="live") for r in subset):
                raise ValueError("样本分组错误")
            result[name][width] = {"passed": sum(r["ok"] for r in subset),
                                   "n": len(subset), "first_ms": latency(subset, "first_ms"),
                                   "total_ms": latency(subset, "total_ms")}
    if not result:
        raise ValueError("未找到评测文件")
    return result


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])), indent=2))
