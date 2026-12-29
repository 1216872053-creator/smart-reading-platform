"""SQLite 保存原件和正文，Chroma 保存可从正文重建的索引。"""

from contextlib import closing
from functools import cache
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal

import chromadb
from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field

from ask import ask
from .conversations import load_history, save_turn
from .streaming import stream_answer
from .usage import track_questions
from core.agent import run_agent
from core.ingest import find_missing_chunks, parse_pdf, parse_txt, upsert_chunks
from core.rag import search_kb
from core.resources import get_model
from rag import build_prompt


@cache
def private_collection(path):
    client = chromadb.PersistentClient(path=str(path))
    return client.get_or_create_collection(
        "personal_chunks", embedding_function=None,
        configuration={"hnsw": {"space": "cosine"}},
    )


def parse_chunks(filename, content, db_dir):
    with TemporaryDirectory(dir=db_dir) as folder:
        path = Path(folder) / filename
        path.write_bytes(content)
        parser = parse_pdf if path.suffix.lower() == ".pdf" else parse_txt
        chunks = [chunk for chunk in parser(path) if chunk["content"].strip()]
    if not chunks:
        raise HTTPException(400, "文件中没有可提取的正文")
    return chunks


def store_chunks(db, document_id, chunks):
    db.execute("INSERT INTO document_chunks VALUES (?, ?)",
               (document_id, json.dumps(chunks, ensure_ascii=False)))


def owned_chunks(db, user_id, directory):
    rows = db.execute("""
        SELECT d.id, d.filename, d.content_hash, c.chunks_json
        FROM documents AS d
        JOIN document_files AS f ON f.document_id = d.id
        LEFT JOIN document_chunks AS c ON c.document_id = d.id
        WHERE d.user_id = ?
    """, (user_id,)).fetchall()
    docs = []
    for row in rows:
        if row["chunks_json"] is None:
            original = db.execute(
                "SELECT content FROM document_files WHERE document_id = ?", (row["id"],)
            ).fetchone()[0]
            chunks = parse_chunks(row["filename"], original, directory)
            store_chunks(db, row["id"], chunks)
        else:
            chunks = json.loads(row["chunks_json"])
        for chunk in chunks:
            chunk["id"] = f"{row['id']}_{row['content_hash']}_{chunk['id']}"
            chunk["user_id"] = user_id
            chunk["document_id"] = row["id"]
            docs.append(chunk)
    return docs


def sync_private_index(db, user_id, directory):
    docs = owned_chunks(db, user_id, directory)
    try:
        collection = private_collection(directory / "private_index")
        wanted = {f"{user_id}_{doc['id']}" for doc in docs}
        existing = collection.get(where={"user_id": user_id}, include=[])["ids"]
        stale = [chunk_id for chunk_id in existing if chunk_id not in wanted]
        for offset in range(0, len(stale), 256):
            collection.delete(ids=stale[offset:offset + 256], where={"user_id": user_id})
        missing = find_missing_chunks(docs, collection, user_id=user_id)
        if missing:
            model = get_model()
            for offset in range(0, len(missing), 256):
                upsert_chunks(missing[offset:offset + 256], model, collection, user_id=user_id)
    except Exception as exc:
        raise HTTPException(503, "个人知识库索引暂不可用，请重试") from exc
    return docs, collection


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    mode: Literal["rag", "agent"] = "rag"
    stream: bool = False
    conversation_id: int | None = Field(default=None, ge=1, le=2**63-1)


def register_qa(app, current_user, connect, db_dir):
    @app.post("/questions", summary="使用个人知识库问答")
    def question_route(data: Question, user=Depends(current_user),
                       run=Depends(track_questions(connect), scope="request")):
        if not data.question.strip():
            raise HTTPException(422, "问题不能为空")
        user_id = user["id"]
        sources = {}
        cid = data.conversation_id
        history = []
        if cid is not None:
            with closing(connect()) as db:
                history = load_history(db, user_id, cid)

        def remember(answer):
            if cid is not None:
                save_turn(connect, user_id, cid, data.mode, data.question, answer)

        def retrieve(question):
            with closing(connect()) as db, db:
                db.execute("BEGIN IMMEDIATE")
                docs, collection = sync_private_index(db, user_id, db_dir())
                hits = search_kb(question, docs, get_model(), collection, user_id) if docs else []
            for hit in hits:
                sources[hit["id"]] = hit
            return hits

        if data.mode == "agent" and data.stream:
            raise HTTPException(422, "当前仅纯 RAG 支持流式输出")
        run.user_id, run.mode, run.streaming = user_id, data.mode, data.stream
        if data.mode == "agent":
            answer = run_agent(data.question, search=retrieve, history=history)
        else:
            hits = retrieve(data.question)
            prompt = build_prompt(data.question, hits) if hits else None
            if data.stream:
                return stream_answer(prompt, hits, remember if cid is not None else None,
                                     history=history, run=run)
            answer = ask(prompt, history=history) if hits else "资料中没有相关信息。"
        if not answer or not answer.strip():
            raise HTTPException(502, "模型未返回回答")
        if answer != "已达到最大步数":
            remember(answer)
            run.status = "empty" if data.mode == "rag" and not sources else "ok"
        else:
            run.status = "limit"
        return {"answer": answer, "sources": list(sources.values())}
