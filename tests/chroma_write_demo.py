import chromadb
import time
from rag import load_docs
from sentence_transformers import SentenceTransformer

client = chromadb.PersistentClient(path="data/chroma/d14") #返回客户端用于操作数据库

collection = client.get_or_create_collection(
    name="reading_chunks",
    embedding_function=None,
    configuration={"hnsw": {"space": "cosine"}},
)

print("集合里的资料条数", collection.count())

docs = load_docs()
ids = []
texts = []
metadatas = []

for doc in docs:
    ids.append(str(doc["id"]))
    texts.append(doc["title"] + "\n" + doc["content"])
    metadatas.append({
        "title": doc["title"],
        "source": doc.get("source", "手工录入"),
        "page": doc.get("page", 0),
    })

print("准备写入的 ID", ids)
print("准备写入的文本条数", len(texts))

model = SentenceTransformer(
    "BAAI/bge-small-zh-v1.5",
    device="cpu",
    local_files_only=True,
)

encode_start = time.perf_counter()
doc_vectors = model.encode(texts)
encode_seconds = time.perf_counter() - encode_start
print("资料向量形状", doc_vectors.shape)
print(f"资料编码耗时：{encode_seconds:.4f} 秒")

#按 ID 写入记录 ID 首次出现就新增，已经存在就更新
write_start = time.perf_counter()
collection.upsert(
    ids=ids,
    documents=texts,
    embeddings=doc_vectors.tolist(),        #把 NumPy 数组转换成普通 Python 列表。
    metadatas=metadatas,
)
write_seconds = time.perf_counter() - write_start

print(f"Chroma 写入耗时：{write_seconds:.4f} 秒")
print("写入后的资料条数", collection.count())
