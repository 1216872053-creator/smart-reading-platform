from contextlib import asynccontextmanager, closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
from dotenv import dotenv_values
from fastapi import Depends, FastAPI, HTTPException, Path as PathParam, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
import jwt
from pwdlib import PasswordHash
from pydantic import BaseModel, ConfigDict, Field, SecretStr

from .admin import register_admin
from .documents import DocumentSummary, create_documents_table, delete_document, list_documents
from .personal import parse_chunks, register_qa, store_chunks, sync_private_index
from .uploads import read_upload, save_upload

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "data/database/users.db"
passwords = PasswordHash.recommended()
bearer = OAuth2PasswordBearer(tokenUrl="auth/login")


def connect():
    db = sqlite3.connect(DB)
    db.execute("PRAGMA foreign_keys = ON")
    db.row_factory = sqlite3.Row
    return db


@asynccontextmanager
async def lifespan(app):
    secret = dotenv_values(ROOT / ".env", interpolate=False).get("JWT_SECRET")
    if not secret or len(secret.encode()) < 32:
        raise RuntimeError("请在项目 .env 中配置独立的 JWT_SECRET，至少 32 字节")
    app.state.secret = secret
    app.state.dummy_hash = passwords.hash("dummy verification")
    DB.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect()) as db, db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user' CHECK(role IN ('user','admin'))
            )
        """)
        create_documents_table(db)
    yield


app = FastAPI(title="智能阅读平台 · 账号服务", lifespan=lifespan)


class Registration(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=3, max_length=32, pattern=r"^[\p{L}0-9_-]+$")
    password: SecretStr = Field(min_length=8, max_length=128)


class Profile(BaseModel):
    id: int
    username: str
    role: str


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    # 校验失败时避免把输入的密码带回响应。
    return JSONResponse(status_code=422, content={"detail": "请检查必填字段、用户名和密码长度"})


@app.post("/auth/register", status_code=201, response_model=Profile, summary="注册普通用户")
def register(data: Registration):
    digest = passwords.hash(data.password.get_secret_value())
    with closing(connect()) as db, db:
        try:
            cursor = db.execute("INSERT INTO users(username,password_hash) VALUES (?,?)",
                                (data.username, digest))
        except sqlite3.IntegrityError:
            raise HTTPException(409, "用户名已存在") from None
        return {"id": cursor.lastrowid, "username": data.username, "role": "user"}


def unauthorized():
    return HTTPException(401, "登录信息无效或已过期", headers={"WWW-Authenticate": "Bearer"})


@app.post("/auth/login", summary="登录并签发 30 分钟凭证")
def login(form: OAuth2PasswordRequestForm = Depends()):
    with closing(connect()) as db:
        row = db.execute("SELECT id,password_hash FROM users WHERE username=?",
                         (form.username,)).fetchone()
    digest = row["password_hash"] if row else app.state.dummy_hash
    if not passwords.verify(form.password, digest) or not row:
        raise unauthorized()
    now = datetime.now(timezone.utc)
    claims = {"sub": str(row["id"]), "iat": now, "exp": now + timedelta(minutes=30)}
    token = jwt.encode(claims, app.state.secret, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer"}


@app.get("/auth/me", response_model=Profile, summary="查看当前账号")
def current_user(token: str = Depends(bearer)):
    try:
        claims = jwt.decode(token, app.state.secret, algorithms=["HS256"],
                            options={"require": ["sub", "exp", "iat"]})
    except jwt.InvalidTokenError:
        raise unauthorized() from None
    with closing(connect()) as db:
        row = db.execute("SELECT id,username,role FROM users WHERE id=?",
                         (claims["sub"],)).fetchone()
    if row is None:
        raise unauthorized()
    return dict(row)


@app.post("/documents", status_code=201, response_model=DocumentSummary, summary="上传个人文档")
def upload_document(file: UploadFile, user=Depends(current_user)):
    filename, content = read_upload(file)
    chunks = parse_chunks(filename, content, DB.parent)
    with closing(connect()) as db, db:
        document = save_upload(db, user_id=user["id"], filename=filename, content=content)
        store_chunks(db, document["id"], chunks)
        sync_private_index(db, user["id"], DB.parent)
        return document


@app.get("/documents", response_model=list[DocumentSummary], summary="查询自己的文档")
def get_documents(user=Depends(current_user)):
    with closing(connect()) as db:
        documents = list_documents(db, user_id=user["id"])
        return [dict(row) for row in documents]


@app.delete("/documents/{document_id}", status_code=204, summary="删除自己的文档")
def remove_document(
    document_id: int = PathParam(ge=1, le=2**63 - 1), user=Depends(current_user)
):
    with closing(connect()) as db, db:
        deleted = delete_document(db, document_id=document_id, user_id=user["id"])
        if not deleted:
            raise HTTPException(404, "文档不存在")
        sync_private_index(db, user["id"], DB.parent)
    return Response(status_code=204)


register_admin(app, current_user, connect)
register_qa(app, current_user, connect, lambda: DB.parent)
