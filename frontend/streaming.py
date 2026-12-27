"""只在收到 done 后展示引用。时间从发出问答请求前算起。"""
import json
from time import perf_counter

import requests
import streamlit as st


def read_answer(response, sources):
    for line in response.iter_lines(chunk_size=1):
        if not line.startswith(b"data:"):
            continue
        item = json.loads(line[5:])
        if item["type"] == "text":
            yield item["content"]
        elif item["type"] == "done":
            sources.extend(item["sources"])
            return
        elif item["type"] == "error":
            raise RuntimeError(item["message"])
        else:
            raise ValueError("未知事件")
    raise ValueError("回答中断")


def show_stream(response, started):
    sources = []
    try:
        chunks = read_answer(response, sources)
        first = next(chunks)
        first_ms = (perf_counter() - started) * 1000

        def display():
            yield first
            yield from chunks

        st.write_stream(display())
    except RuntimeError as exc:
        st.error(str(exc))
        st.stop()
    except (requests.RequestException, StopIteration, ValueError, TypeError, KeyError):
        st.error("连接中断或响应格式异常，已显示的内容可能不完整，请重试。")
        st.stop()
    if sources:
        elapsed = (perf_counter() - started) * 1000
        st.caption(f"首段到达 {first_ms:.0f} ms · 接收及展示共 {elapsed:.0f} ms")
    return sources
