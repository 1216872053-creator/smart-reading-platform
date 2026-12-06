import chromadb
import time
from sentence_transformers import SentenceTransformer
from rag import load_docs, build_prompt

client = chromadb.PersistentClient(path="data/chroma/d14")

#打开已存在的集合，名称和路径要与写入脚本一致
collection = client.get_collection(
    name="reading_chunks",
    embedding_function=None,
)
print("读到的资料条数", collection.count())

model = SentenceTransformer(
    "BAAI/bge-small-zh-v1.5",
    device="cpu",
    local_files_only=True,
)

question = "什么是检索增强生成？"
instruction = "为这个句子生成表示以用于检索相关文章："
query_start = time.perf_counter()
question_vector = model.encode(instruction + question)

result = collection.query(
    query_embeddings=[question_vector.tolist()],    #传入一批问题向量
    n_results=3,
)
query_ms = (time.perf_counter() - query_start) * 1000

print(f"问题编码及检索耗时：{query_ms:.3f} 毫秒")
print("检索到的 ID", result["ids"][0])
print("第一条原文", result["documents"][0][0])
print("前三条来源", result["metadatas"][0])

docs_by_id = {}

for doc in load_docs():
    docs_by_id[str(doc["id"])] = doc

print(docs_by_id["194"]["title"])

hits = []

for doc_id in result["ids"][0]:
    if doc_id in docs_by_id:
        hits.append(docs_by_id[doc_id])

for doc in hits:
    print(doc["id"], doc["title"])

prompt = build_prompt(question, hits)
print(prompt)