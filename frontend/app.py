# Streamlit 前端入口，后续补充页面。
import sys
from pathlib import Path
import requests

import streamlit as st

# 把项目根目录加进 sys.path，这样才能 import 上一层的 rag.py
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

API_URL = "http://127.0.0.1:8000"


def api(method, path, **kwargs):
    token = st.session_state.get("access_token")
    try:
        with requests.Session() as session:
            session.trust_env = False
            res = session.request(method, API_URL + path, timeout=150,
                                  headers={"Authorization": f"Bearer {token}"} if token else {},
                                  **kwargs)
    except requests.RequestException:
        st.error("无法连接 FastAPI，请检查本机后端是否已启动。")
        st.stop()
    if res.status_code == 401 and token:
        st.session_state.pop("access_token", None)
        st.session_state["expired"] = True
        st.rerun()
    if not res.ok:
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
        st.rerun()
    st.stop()

with st.sidebar:
    profile = api("GET", "/auth/me")
    st.write(profile["username"])
    if st.button("退出登录"):
        st.session_state.clear()
        st.rerun()
    st.header("个人知识库")
    upload = st.file_uploader("上传 PDF 或 UTF-8 TXT", type=["pdf", "txt"])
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

mode = st.radio("问答模式", ["纯 RAG", "Agent"], horizontal=True)
question = st.text_input("输入你的问题", placeholder="例如：什么是检索增强生成？")

if st.button("提问", type="primary") and question.strip():
    with st.spinner("正在回答…"):
        result = api("POST", "/questions", json={
            "question": question, "mode": "agent" if mode == "Agent" else "rag"
        })
        answer, hits = result["answer"], result["sources"]

    st.markdown("### 回答")
    if answer:
        st.write(answer)
    else:
        st.error("调用失败，请检查网络或 .env 里的 key")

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
