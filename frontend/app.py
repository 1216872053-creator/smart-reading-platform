import secrets
import sys
from time import perf_counter
from pathlib import Path
import requests

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from frontend.streaming import show_stream

API_URL = "http://127.0.0.1:8000"


def api(method, path, *, optional=False, timeout=150, **kwargs):
    token = st.session_state.get("access_token")
    try:
        with requests.Session() as session:
            session.trust_env = False
            started = perf_counter()
            res = session.request(method, API_URL + path, timeout=timeout,
                                  headers={"Authorization": f"Bearer {token}"} if token else {},
                                  **kwargs)
            if kwargs.get("stream"):
                with res:
                    if res.ok:
                        return show_stream(res, started)
                    _ = res.content
    except requests.RequestException:
        if optional:
            return None
        st.error("无法连接 FastAPI，请检查本机后端是否已启动。")
        st.stop()
    if res.status_code == 401 and token:
        st.session_state.clear()
        st.session_state["expired"] = True
        st.rerun()
    if not res.ok:
        if optional:
            return None
        detail = res.json().get("detail") if res.headers.get("Content-Type", "").startswith("application/json") else None
        st.error(detail if isinstance(detail, str) else f"请求失败（{res.status_code}）")
        st.stop()
    return res.json() if res.status_code != 204 else None


st.set_page_config(page_title="智能阅读平台", page_icon="📚")
st.title("📚 智能阅读与知识管理平台")
st.caption("知识库问答与工具助手")

if not st.session_state.get("access_token"):
    if st.session_state.pop("expired", False):
        st.warning("登录已过期，请重新登录。")
    with st.form("account"):
        username = st.text_input("用户名")
        password = st.text_input("密码", type="password")
        login = st.form_submit_button("登录")
        register = st.form_submit_button("注册")
    if register:
        api("POST", "/auth/register", json={"username": username, "password": password})
        st.success("注册成功，请登录。")
    if login:
        result = api("POST", "/auth/login", data={"username": username, "password": password})
        st.session_state["access_token"] = result["access_token"]
        st.session_state["input_id"] = secrets.token_hex(8)
        st.rerun()
    st.stop()

# 每次登录使用新的输入控件，避免切换账号后复用文件和问题。
if "input_id" not in st.session_state:
    st.session_state["input_id"] = secrets.token_hex(8)
input_id = st.session_state["input_id"]
with st.sidebar:
    profile = api("GET", "/auth/me")
    st.write(profile["username"])
    if st.button("退出登录"):
        st.session_state.clear()
        st.rerun()
    st.header("个人知识库")
    upload = st.file_uploader("上传 PDF 或 UTF-8 TXT", type=["pdf", "txt"], key=f"upload_{input_id}")
    if st.button("加入知识库", disabled=upload is None, key="import_file"):
        with st.spinner("正在解析文档并同步索引…"):
            api("POST", "/documents", files={"file": (upload.name, upload.getvalue())})
        st.success("文档已上传并建立索引。")
    docs = api("GET", "/documents")
    st.metric("文档数", len(docs))
    for doc in docs:
        label, action = st.columns([3, 1])
        label.text(doc["filename"])
        if action.button("删除", key=f"delete-{doc['id']}"):
            api("DELETE", f"/documents/{doc['id']}")
            st.rerun()

    # 前端按角色显示入口，后端对每次统计请求独立鉴权。
    if profile["role"] == "admin":
        st.divider()
        st.subheader("管理员统计")
        if st.toggle("显示全站统计"):
            stats = api("GET", "/admin/stats", optional=True, timeout=5)
            if stats is None:
                st.warning("暂时无法读取统计，请刷新页面确认权限或稍后重试。")
            else:
                users, documents = st.columns(2)
                users.metric("账号总数", stats["user_count"])
                documents.metric("文档总数", stats["document_count"])

mode = st.radio("问答模式", ["纯 RAG", "Agent"], horizontal=True)
question = st.text_input("输入你的问题", placeholder="例如：什么是检索增强生成？", key=f"question_{input_id}")

if st.button("提问", type="primary") and question.strip():
    st.markdown("### 回答")
    if mode == "纯 RAG":
        hits = api("POST", "/questions", stream=True, json={
            "question": question, "mode": "rag", "stream": True
        })
    else:
        with st.spinner("正在回答…"):
            result = api("POST", "/questions", json={"question": question, "mode": "agent"})
        hits = result["sources"]
        st.write(result["answer"])

    st.divider()
    source_labels = []
    for d in hits:
        label = d.get("source") or d["title"]
        page = d.get("page", 0)
        if page:
            label += f"（第 {page} 页）"
        source_labels.append(label)

    if source_labels:
        st.caption("参考来源：" + "、".join(dict.fromkeys(source_labels)))
    elif mode == "Agent":
        st.caption("本次无知识库出处")
    else:
        st.caption("当前未检索到参考资料")

    if hits:
        with st.expander("查看检索到的原文片段"):
            for i, d in enumerate(hits, 1):
                st.markdown(f"**{i}. {source_labels[i - 1]}**")
                st.text(d["content"][:300] + "…")
