# 导入 PDF 或 TXT，保存正文并补齐 Chroma 向量。
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from core.ingest import chunks_to_add, find_missing_chunks, upsert_chunks
from core.resources import get_collection, get_model

DEFAULT_FILE = "data/uploads/RAG_NeurIPS2020_Lewis_et_al.pdf"
DOCS_PATH = Path("data/docs.json")
LOCK_PATH = Path("data/chroma/.ingest.lock")
INDEX_BATCH_SIZE = 256


def load_docs():
    try:
        with DOCS_PATH.open(encoding="utf-8") as file:
            docs = json.load(file)
    except FileNotFoundError:
        return []
    if not isinstance(docs, list):
        raise ValueError(f"{DOCS_PATH.as_posix()} 必须包含资料列表")
    return docs


def save_docs(docs):
    DOCS_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp_path = None
    try:
        # 完整写好临时文件，再替换原文件，避免写到一半破坏已有资料。
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=DOCS_PATH.parent, delete=False
        ) as file:
            temp_path = Path(file.name)
            json.dump(docs, file, ensure_ascii=False, indent=2)
        temp_path.replace(DOCS_PATH)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


@contextmanager
def lock_ingest():
    # 保证两次导入不会同时分配 ID。关闭文件后系统会释放锁。
    LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LOCK_PATH.open("ab") as file:
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise OSError("无法取得导入锁，请确认其他导入已结束后重试。") from exc
        yield


def sync_index(docs):
    if not docs:
        return 0
    collection = get_collection(create=True)
    missing = find_missing_chunks(docs, collection)
    if not missing:
        return 0
    model = get_model()
    indexed = 0
    for start in range(0, len(missing), INDEX_BATCH_SIZE):
        batch = missing[start:start + INDEX_BATCH_SIZE]
        indexed += upsert_chunks(batch, model, collection)
    return indexed


def import_document(path):
    with lock_ingest():
        docs = load_docs()
        chunks = chunks_to_add(path, docs)
        if chunks:
            if not any(doc["content"].strip() for doc in chunks):
                return 0, len(docs), 0, "empty"
            docs.extend(chunks)
            save_docs(docs)
        # 同名文件也重试上次未完成的向量同步。
        try:
            indexed = sync_index(docs)
        except Exception as exc:
            raise RuntimeError("正文已保存，索引同步失败，请重试导入。") from exc
        return len(chunks), len(docs), indexed, "added" if chunks else "unchanged"


def main():
    parser = argparse.ArgumentParser(description="导入 PDF 或 UTF-8 TXT 并同步检索索引。")
    parser.add_argument("file", nargs="?", default=DEFAULT_FILE, help="要导入的 PDF 或 TXT 路径")
    args = parser.parse_args()
    try:
        added, total, indexed, _ = import_document(args.file)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"导入失败：{exc}\n")
    print("新增块数:", added)
    print("总条数:", total)
    print("同步向量数:", indexed)


if __name__ == "__main__":
    main()
