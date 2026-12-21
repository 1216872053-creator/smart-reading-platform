"""校验个人上传，原件与文档信息在同一个 SQLite 事务中保存。"""

from hashlib import sha256
from io import BytesIO
from pathlib import PureWindowsPath
import sqlite3

from fastapi import HTTPException, UploadFile
from pypdf import PdfReader

from .documents import add_document

MAX_BYTES = 20 * 1024 * 1024


def read_upload(file: UploadFile) -> tuple[str, bytes]:
    name = file.filename or ""
    path = PureWindowsPath(name)
    if (not name.strip() or path.name != name or path.is_reserved() or len(name) > 255
            or any(ord(c) < 32 or c in '<>:"|?*' for c in name)):
        raise HTTPException(400, "文件名无效")
    suffix = path.suffix.lower()
    if suffix not in {".txt", ".pdf"}:
        raise HTTPException(415, "仅支持 TXT 和 PDF")
    content = file.file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise HTTPException(413, "文件不能超过 20 MiB")
    if not content:
        raise HTTPException(400, "文件为空")
    if suffix == ".txt":
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise HTTPException(400, "TXT 需要使用 UTF-8 编码") from None
        if not text.strip() or "\x00" in text or content.startswith(b"%PDF-"):
            raise HTTPException(400, "请上传有效的 TXT 正文")
    else:
        validate_pdf(content)
    return name, content


def validate_pdf(content: bytes):
    if not content.startswith(b"%PDF-"):
        raise HTTPException(400, "PDF 文件头无效")
    try:
        reader = PdfReader(BytesIO(content))
        if reader.is_encrypted:
            raise HTTPException(400, "暂不支持加密 PDF")
        if not any((page.extract_text() or "").strip() for page in reader.pages):
            raise HTTPException(400, "PDF 中没有可提取的正文")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(400, "PDF 解析失败") from None


def save_upload(db: sqlite3.Connection, *, user_id: int, filename: str, content: bytes):
    document_id = add_document(db, user_id=user_id, filename=filename,
                               content_hash=sha256(content).hexdigest())
    if document_id is None:
        raise HTTPException(409, "你已上传过相同内容")
    db.execute("INSERT INTO document_files(document_id, content) VALUES (?, ?)",
               (document_id, content))
    row = db.execute("SELECT id, filename, created_at FROM documents WHERE id=? AND user_id=?",
                     (document_id, user_id)).fetchone()
    return dict(row)
