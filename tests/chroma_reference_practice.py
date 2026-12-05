import chromadb

client = chromadb.PersistentClient(path="data/chroma/d14")
collection = client.get_collection(
    name="reading_chunks",
    embedding_function=None,
)

doc_id = "9999"
record = collection.get(
    ids=[doc_id],
    include=["documents", "metadatas"],
)

# 在这里写判断和输出
if record["ids"]:
    print(record["documents"][0])
    print(record["metadatas"][0])
else:
    print("没有找到这条资料")