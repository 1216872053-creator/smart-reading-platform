"""个人会话。只保存完整问答，用户身份始终来自后端。"""
from contextlib import closing

from fastapi import Depends, HTTPException, Path, Response
from pydantic import BaseModel, ConfigDict, Field
from core.history import build_history


class NewConversation(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=80)


def create_conversation_tables(db):
    db.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            title TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)
    db.execute("CREATE INDEX IF NOT EXISTS conversations_owner ON conversations(user_id, id)")
    db.execute("""
        CREATE TABLE IF NOT EXISTS conversation_turns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
            mode TEXT NOT NULL CHECK(mode IN ('rag','agent')),
            question TEXT NOT NULL CHECK(length(trim(question)) > 0),
            answer TEXT NOT NULL CHECK(length(trim(answer)) > 0),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)
    db.execute("CREATE INDEX IF NOT EXISTS turns_by_chat ON conversation_turns(conversation_id, id)")


def require_conversation(db, user_id, conversation_id):
    row = db.execute(
        "SELECT id,title,created_at FROM conversations WHERE id=? AND user_id=?",
        (conversation_id, user_id),
    ).fetchone()
    if row is None:
        raise HTTPException(404, "会话不存在")
    return dict(row)


def load_history(db, user_id, conversation_id):
    require_conversation(db, user_id, conversation_id)
    # 先按倒序取最近 5 轮，再恢复成从旧到新的顺序。
    rows = db.execute("""
        SELECT t.question, t.answer FROM conversation_turns t
        JOIN conversations c ON c.id=t.conversation_id
        WHERE c.user_id=? AND t.conversation_id=?
        ORDER BY t.id DESC LIMIT 5
    """, (user_id, conversation_id)).fetchall()
    return build_history(rows[::-1])


def save_turn(connect, user_id, conversation_id, mode, question, answer):
    # 生成期间不持有数据库锁。写入时重新检查归属，防止会话已被删除。
    with closing(connect()) as db, db:
        cursor = db.execute("""
            INSERT INTO conversation_turns(conversation_id,mode,question,answer)
            SELECT id,?,?,? FROM conversations WHERE id=? AND user_id=?
        """, (mode, question, answer, conversation_id, user_id))
        if not cursor.rowcount:
            raise HTTPException(404, "会话不存在")


def register_conversations(app, current_user, connect):
    @app.post("/conversations", status_code=201, summary="新建个人会话")
    def create(data: NewConversation, user=Depends(current_user)):
        with closing(connect()) as db, db:
            cursor = db.execute("INSERT INTO conversations(user_id,title) VALUES (?,?)",
                                (user["id"], data.title))
            return require_conversation(db, user["id"], cursor.lastrowid)

    @app.get("/conversations", summary="列出自己的会话")
    def list_mine(user=Depends(current_user)):
        with closing(connect()) as db:
            rows = db.execute("""
                SELECT id,title,created_at FROM conversations WHERE user_id=? ORDER BY id DESC
            """, (user["id"],))
            return [dict(row) for row in rows]

    @app.get("/conversations/{conversation_id}", summary="查看个人会话与问答历史")
    def detail(conversation_id: int = Path(ge=1, le=2**63-1), user=Depends(current_user)):
        with closing(connect()) as db, db:
            db.execute("BEGIN")
            chat = require_conversation(db, user["id"], conversation_id)
            rows = db.execute("""
                SELECT id,mode,question,answer,created_at FROM conversation_turns
                WHERE conversation_id=? ORDER BY id
            """, (conversation_id,))
            return {**chat, "turns": [dict(row) for row in rows]}

    @app.delete("/conversations/{conversation_id}", status_code=204, summary="删除自己的会话及历史")
    def remove(conversation_id: int = Path(ge=1, le=2**63-1), user=Depends(current_user)):
        with closing(connect()) as db, db:
            cursor = db.execute("DELETE FROM conversations WHERE id=? AND user_id=?",
                                (conversation_id, user["id"]))
            if not cursor.rowcount:
                raise HTTPException(404, "会话不存在")
        return Response(status_code=204)
