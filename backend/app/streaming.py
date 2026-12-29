"""个人库问答的 SSE 输出。检索在创建响应之前完成。"""
import json
import sqlite3

import requests
from fastapi import HTTPException
from fastapi.responses import StreamingResponse

from ask import ask_stream
from .usage import QuestionRun


def event(kind, **fields):
    payload = json.dumps({"type": kind, **fields}, ensure_ascii=False)
    return f"data: {payload}\n\n"


def answer_events(prompt, hits, on_complete=None, *, history=None, run=None):
    run = run or QuestionRun()
    run.status = "interrupted"
    parts = []
    if not hits:
        parts.append("资料中没有相关信息。")
        yield event("text", content=parts[0])
    else:
        try:
            chunks = ask_stream(prompt, history=history) if history else ask_stream(prompt)
            for text in chunks:
                if text.strip():
                    run.first_text()
                if on_complete:
                    parts.append(text)
                yield event("text", content=text)
        except requests.Timeout:
            run.status = "error"
            yield event("error", message="模型响应超时，请稍后重试。")
            return
        except requests.HTTPError as exc:
            run.status = "error"
            status = exc.response.status_code if exc.response is not None else None
            yield event("error", message="模型认证失败，请检查后端配置。" if status == 401
                        else "模型服务请求失败，请稍后重试。")
            return
        except (requests.RequestException, ValueError, KeyError, TypeError,
                AttributeError, IndexError, RuntimeError):
            run.status = "error"
            yield event("error", message="未收到完整的模型回答，请重试。")
            return
    if on_complete:
        try:
            on_complete("".join(parts))
        except (HTTPException, sqlite3.Error):
            run.status = "error"
            yield event("error", message="会话已删除或保存失败，本次回答未保存。")
            return
    run.status = "ok" if hits else "empty"
    yield event("done", sources=hits)


def stream_answer(prompt, hits, on_complete=None, *, history=None, run=None):
    return StreamingResponse(
        answer_events(prompt, hits, on_complete, history=history, run=run),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
