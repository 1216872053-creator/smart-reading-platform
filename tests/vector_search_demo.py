import numpy as np
import json
import time
from rag import build_prompt
from sentence_transformers import SentenceTransformer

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

questions = [
    "什么是检索增强生成？",
    "向量数据库是什么?",
]

for question in questions:
    query_start = time.perf_counter()
    hits = vector_search(question, model, docs, doc_vectors)


    documents = []
    for score,doc in hits :
        documents.append(doc)   
    prompt = build_prompt(question, documents)

    query_ms = (time.perf_counter() - query_start) * 1000
    for score, d in hits:
        print(f"相似度：{score:.4f} | ID：{d['id']} | {d['title']}")
        print(d["content"][:200])
        print() 
    print(f"检索到提示词耗时：{query_ms:.2f} 毫秒")
    print(prompt)    