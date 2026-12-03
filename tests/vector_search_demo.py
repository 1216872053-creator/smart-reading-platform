import numpy as np
import json
import time
from sentence_transformers import SentenceTransformer
from rag import build_prompt, search

with open("data/docs.json", encoding="utf-8") as f:
    docs = json.load(f)
model = SentenceTransformer(
    "BAAI/bge-small-zh-v1.5",
    device="cpu",
    local_files_only=True,
)

print("资料条数：", len(docs))
print("第一条标题：", docs[0]["title"])
texts = []
for d in docs:
    texts.append(d["title"] + "\n" + d["content"])

encode_start = time.perf_counter()
doc_vectors = model.encode(texts)       #把标题和正文编码
encode_seconds = time.perf_counter() - encode_start

print("资料向量形状：", doc_vectors.shape)
print(f"209 条资料编码耗时：{encode_seconds:.4f} 秒")
def vector_search(question, model, docs, doc_vectors, top=3):   #检索行为打包
    instruction = "为这个句子生成表示以用于检索相关文章："
    question_vector = model.encode(instruction + question)

    print("问题向量形状：", question_vector.shape)
    scores = []
    for doc_vector in doc_vectors:      #余弦相似度存储
        score = np.dot(doc_vector,question_vector) / (
            np.linalg.norm(doc_vector)*np.linalg.norm(question_vector)
            )
        scores.append(score)
    print("分数数量：", len(scores))
    print("前 5 条资料的分数：", scores[:5])    

    scored_docs = []        #按分数排序
    for i in range(len(docs)):
        scored_docs.append((scores[i], docs[i]))

    scored_docs.sort(key=lambda item: item[0], reverse=True)
    return scored_docs[:top]

test_cases = [
    {"question": "什么是检索增强生成？", "expected_ids": [3]},
    {"question": "向量数据库是什么?", "expected_ids": [2]},
    {"question": "什么是 Streamlit？", "expected_ids": [4]},
    {"question": "什么是 FastAPI？", "expected_ids": [5]},
    {"question": "向量检索原理是什么？", "expected_ids": [1]},
    {"question": "我只会 Python，怎么做一个能上传文件的网页？", "expected_ids": [4]},
]

#问题循环
keyword_count = 0
vector_count = 0
for case in test_cases:
    question = case["question"]
    expected_ids = case["expected_ids"]
    keyword_start = time.perf_counter()
    keyword_hits = search(question, docs, top=3)
    keyword_ms = (time.perf_counter() - keyword_start) * 1000
    keyword_ids = []
    for doc in keyword_hits:
        keyword_ids.append(doc["id"])

    print("问题", question)
    print("预期文档 ID", expected_ids)
    print("关键词前三个 ID", keyword_ids)

    query_start = time.perf_counter()
    hits = vector_search(question, model, docs, doc_vectors)
    vector_ms = (time.perf_counter() - query_start) * 1000

    documents = []
    for score,doc in hits :
        documents.append(doc)   
    prompt = build_prompt(question, documents)

    query_ms = (time.perf_counter() - query_start) * 1000
    vector_ids = []
    for doc in documents:
        vector_ids.append(doc["id"])

    print("向量前三个 ID", vector_ids)
    keyword_hit = False
    vector_hit = False

    for expected_id in expected_ids:
        if expected_id in keyword_ids:
            keyword_hit = True
        if expected_id in vector_ids:
            vector_hit = True

    print("关键词 Hit@3", keyword_hit)
    print("向量 Hit@3", vector_hit)
    print(f"关键词检索耗时：{keyword_ms:.3f} 毫秒")
    print(f"向量检索耗时：{vector_ms:.3f} 毫秒")
    if keyword_hit:
        keyword_count += 1
    if vector_hit:
        vector_count += 1
    for score, d in hits:
        print(f"相似度：{score:.4f} | ID：{d['id']} | {d['title']}")
        print(d["content"][:200])
        print() 
    print(f"检索到提示词耗时：{query_ms:.2f} 毫秒")
    print(prompt) 

test_count = len(test_cases)
print(f"关键词命中 {keyword_count}/{test_count}，命中率 {keyword_count / test_count:.1%}")
print(f"向量命中 {vector_count}/{test_count}，命中率 {vector_count / test_count:.1%}")
