"""文档元数据。调用方管理事务，user_id 取自认证后的当前用户。"""

import sqlite3
from pydantic import BaseModel


class DocumentSummary(BaseModel):
    id: int
    filename: str
    created_at: str


def create_documents_table(db: sqlite3.Connection):
    db.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id),
            filename TEXT NOT NULL CHECK(length(trim(filename)) > 0),
            content_hash TEXT NOT NULL CHECK(length(content_hash) > 0),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, content_hash)
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS document_files (
            document_id INTEGER PRIMARY KEY REFERENCES documents(id) ON DELETE CASCADE,
            content BLOB NOT NULL
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS document_chunks (
            document_id INTEGER PRIMARY KEY REFERENCES documents(id) ON DELETE CASCADE,
            chunks_json TEXT NOT NULL
        )
    """)


def add_document(db: sqlite3.Connection, *, user_id: int, filename: str, content_hash: str):
    """同一用户重复上传相同内容时返回 None。"""
    cursor = db.execute("""
        INSERT INTO documents(user_id, filename, content_hash) VALUES (?, ?, ?)
        ON CONFLICT(user_id, content_hash) DO NOTHING
    """, (user_id, filename, content_hash))
    return cursor.lastrowid if cursor.rowcount else None


def list_documents(db: sqlite3.Connection, *, user_id: int):
    return db.execute("""
        SELECT id, filename, created_at FROM documents WHERE user_id = ? ORDER BY id
    """, (user_id,)).fetchall()


def delete_document(db: sqlite3.Connection, *, document_id: int, user_id: int) -> bool:
    """只删除当前用户拥有的文档记录。"""
    cursor = db.execute(
        "DELETE FROM documents WHERE id = ? AND user_id = ?", (document_id, user_id)
    )
    return cursor.rowcount == 1
