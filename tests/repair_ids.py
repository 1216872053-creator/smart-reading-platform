from rag import load_docs

docs = load_docs()
seen_ids = []
duplicate_ids = []

for doc in docs:
    doc_id = doc["id"]
    if doc_id in seen_ids:
        duplicate_ids.append(doc_id)
          # 把重复出现的 ID 加入 duplicate_ids
    else:
        seen_ids.append(doc_id)  # 把第一次看到的 ID 加入 seen_ids

print("资料条数", len(docs))
print("不同 ID 数", len(seen_ids))
print("重复记录数", len(duplicate_ids))
print("重复的 ID", duplicate_ids)

next_id = max(seen_ids, default=0) + 1
seen_ids = []

for doc in docs:
    old_id = doc["id"]

    if old_id in seen_ids:
        print("旧 ID", old_id, "新 ID", next_id, "标题", doc["title"])
        doc["id"] = next_id
        next_id += 1
          # 补两行：修改当前文档的 ID，然后推进 next_id
    else:
        seen_ids.append(old_id)