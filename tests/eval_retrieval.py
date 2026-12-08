import json
from pathlib import Path
from rag import load_docs
from core.rag import search_kb
from core.resources import get_model, get_collection
from time import perf_counter

path = Path("tests/retrieval_eval_cases.json")
cases = json.loads(path.read_text(encoding="utf-8"))
docs = load_docs()
model = get_model()
collection = get_collection()

hit_count = 0
print("题数:", len(cases))
query_times_ms = []
for case in cases:
    start = perf_counter()
    hits = search_kb(case["question"], docs, model, collection, top=3)
    query_times_ms.append((perf_counter() - start) * 1000)
    actual_ids = [doc["id"] for doc in hits]
    hit = any(doc_id in actual_ids for doc_id in case["expected_ids"])
    if hit:
        hit_count += 1
    print(case["question"])
    print("预期 ID:", case["expected_ids"])
    print("实际前三:", actual_ids)
    print("命中:", hit)
print(f"Hit@3: {hit_count}/{len(cases)}")
time = sum(query_times_ms) / len(query_times_ms)
print(f"平均耗时{time:.1f}毫秒")
