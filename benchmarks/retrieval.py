"""复用项目原检索评测，额外汇总每道题的标注召回率。"""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import runpy
from statistics import mean
import sys
from unittest.mock import patch

from core.rag import search_kb
from core.resources import get_collection, load_docs


if __name__ == "__main__":
    os.environ["HF_HUB_OFFLINE"] = "1"
    docs = load_docs()
    ids = {str(d["id"]) for d in docs}
    if len(docs) != 209 or len(ids) != 209 or set(get_collection().get(include=[])["ids"]) != ids:
        raise SystemExit("请使用原始 209 块示例库和对应索引")
    ranks = []

    def capture(*args, **kwargs):
        hits = search_kb(*args, **kwargs)
        ranks.append([h["id"] for h in hits])
        return hits

    with patch("core.rag.search_kb", capture), redirect_stdout(io.StringIO()):
        result = runpy.run_module("tests.eval_retrieval", run_name="__main__")
    rows = []
    for i, (case, rank, ms) in enumerate(zip(result["cases"], ranks, result["query_times_ms"],
                                              strict=True), 1):
        labels = set(case["expected_ids"])
        matched = len(labels.intersection(rank))
        rows.append(dict(n=i, top3=rank, expected=sorted(labels), hit=bool(matched),
                         recall=matched / len(labels), ms=round(ms, 3)))
    hits = sum(r["hit"] for r in rows)
    assert hits == result["hit_count"]
    print(f"Hit@3={hits}/{len(rows)} Recall@3(macro)={mean(r['recall'] for r in rows):.4f}")
    print("missed", [r["n"] for r in rows if not r["hit"]], "avg_ms", mean(result["query_times_ms"]))
    with Path(sys.argv[1]).open("x", encoding="utf8") as f:
        json.dump(rows, f, indent=2)
