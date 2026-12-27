"""个人库问答的 SSE 输出。检索在创建响应之前完成。"""
import json

import requests
from fastapi.responses import StreamingResponse

from ask import ask_stream


def event(kind, **fields):
    payload = json.dumps({"type": kind, **fields}, ensure_ascii=False)
    return f"data: {payload}\n\n"


def answer_events(prompt, hits):
    if not hits:
        yield event("text", content="资料中没有相关信息。")
    else:
        try:
            for text in ask_stream(prompt):
                yield event("text", content=text)
        except requests.Timeout:
            yield event("error", message="模型响应超时，请稍后重试。")
            return
        except requests.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else None
            yield event("error", message="模型认证失败，请检查后端配置。" if status == 401
                        else "模型服务请求失败，请稍后重试。")
            return
        except (requests.RequestException, ValueError, KeyError, TypeError,
                AttributeError, IndexError, RuntimeError):
            yield event("error", message="未收到完整的模型回答，请重试。")
            return
    yield event("done", sources=hits)


def stream_answer(prompt, hits):
    return StreamingResponse(
        answer_events(prompt, hits),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
