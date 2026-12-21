from pypdf import PdfReader
import json
from pathlib import Path
from datetime import date
def parse_pdf(pdf_path, start_id=1):

    reader = PdfReader(pdf_path)

    new_chunks = []
    next_id = start_id
    source = Path(pdf_path).name
    title = Path(pdf_path).stem
    created = date.today().isoformat()
    for pno, page in enumerate(reader.pages, 1):     # 页码从 1 开始
        text = page.extract_text() or ""             # 防 None
        for num, chunk in enumerate(split_text(text), 1):              #注意不要丢掉低于400字的块
            new_chunks.append({
                "id": next_id,
                "content": chunk,
                "page": pno,
                "title": f"{title} 第{pno}页 第{num}块",
                "source": source,
                "created": created
            })
            next_id += 1

    return new_chunks

def split_text(text):
    CHUNK_SIZE = 400
    OVERLAP = 50
    STEP = CHUNK_SIZE - OVERLAP

    new_text = []

    start = 0

    while start < len(text):                     #注意不要丢掉低于400字的块
                chunk = text[start:start + CHUNK_SIZE]
                new_text.append(chunk)
                if len(chunk) < CHUNK_SIZE:      # ← 已经是最后一截了
                    break
                start += STEP                            # 前进 350，不是 40
    return new_text

def parse_txt(txt_path, start_id=1):
    text = Path(txt_path).read_text(encoding="utf-8-sig")

    new_chunks = []
    next_id = start_id
    source = Path(txt_path).name
    title = Path(txt_path).stem
    created = date.today().isoformat()
    for num, chunk in enumerate(split_text(text), 1):              #注意不要丢掉低于400字的块
            new_chunks.append({
                "id": next_id,
                "content": chunk,
                "page": 0,
                "title": f"{title}  第{num}块",
                "source": source,
                "created": created
            })
            next_id += 1

    return new_chunks

def has_source(docs, source):
    record = []
    for doc in docs :
       record = doc.get("source") or ""
       if record.casefold() == source.casefold():
                return True
    return False

def chunks_to_add(file_path, docs):
    path = Path(file_path)
    source = path.name
    suffix = path.suffix.lower()
    if suffix not in {".pdf", ".txt"}:
        raise ValueError(f"Unsupported file extension: {suffix or '(none)'}")
    if has_source(docs, source):
        return []
    next_id = max((d["id"] for d in docs), default=0) + 1
    if suffix == ".pdf":
        return parse_pdf(path, start_id=next_id)
    return parse_txt(path, start_id=next_id)

def upsert_chunks(docs, model, collection, user_id=None):
    if not docs:
          return 0
    ids = []
    texts = []
    metadatas = []
    for doc in docs:
        ids.append(str(doc["id"]) if user_id is None else f"{user_id}_{doc['id']}")
        texts.append(doc["title"] + "\n" + doc["content"])
        metadatas.append({
            "title": doc["title"],
            "source": doc.get("source", "手工录入"),
            "page": doc.get("page", 0),
        })
        if user_id is not None:
            metadatas[-1]["user_id"] = user_id
    doc_vectors = model.encode(texts).tolist()
    collection.upsert(
        ids=ids,
        documents=texts,
        embeddings=doc_vectors,
        metadatas=metadatas,
    )
    return len(docs)

def find_missing_chunks(docs, collection, user_id=None):
    where = {"user_id": user_id} if user_id is not None else None
    existing_ids = set(collection.get(include=[], where=where)["ids"])
    missing_docs = []
    for doc in docs:
         chunk_id = str(doc["id"]) if user_id is None else f"{user_id}_{doc['id']}"
         if chunk_id not in existing_ids:
              missing_docs.append(doc)
    return missing_docs
