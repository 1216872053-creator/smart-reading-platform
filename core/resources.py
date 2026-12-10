import json
from functools import cache


def load_docs():
    with open("data/docs.json", encoding="utf-8") as f:
        return json.load(f)


@cache
def get_model():
    # 首次检索时加载模型，后续提问复用同一对象。
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(
        "BAAI/bge-small-zh-v1.5",
        device="cpu",
        local_files_only=True,
    )


@cache
def get_collection(create=False):
    # 复用数据库连接，记录仍由 Chroma 从持久化目录读取。
    import chromadb

    client = chromadb.PersistentClient(path="data/chroma/d14")
    if create:
        return client.get_or_create_collection(
            name="reading_chunks",
            embedding_function=None,
            configuration={"hnsw": {"space": "cosine"}},
        )
    return client.get_collection(name="reading_chunks", embedding_function=None)
