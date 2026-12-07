# PDF 或 TXT 解析切块后，将新资料追加进 data/docs.json。
import argparse
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from core.ingest import chunks_to_add

DEFAULT_FILE = "data/uploads/RAG_NeurIPS2020_Lewis_et_al.pdf"
DOCS_PATH = Path("data/docs.json")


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


def main():
    parser = argparse.ArgumentParser(description="将 PDF 或 UTF-8 TXT 导入 JSON 知识库。")
    parser.add_argument("file", nargs="?", default=DEFAULT_FILE, help="要导入的 PDF 或 TXT 路径")
    args = parser.parse_args()
    try:
        docs = load_docs()
        new_chunks = chunks_to_add(args.file, docs)
        if new_chunks:
            docs.extend(new_chunks)  # 把新块逐个加入原有资料列表。
            save_docs(docs)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"导入失败：{exc}\n")
    print("新增块数:", len(new_chunks))
    print("总条数:", len(docs))


if __name__ == "__main__":
    main()
