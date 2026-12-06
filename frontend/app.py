# Streamlit 前端入口，后续补充页面。
import sys
from pathlib import Path

import streamlit as st

# 把项目根目录加进 sys.path，这样才能 import 上一层的 rag.py
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rag import answer_question, load_docs


st.set_page_config(page_title="智能阅读平台", page_icon="📚")
st.title("📚 智能阅读与知识管理平台")
st.caption("基于 RAG 的文档问答系统")

with st.sidebar:
    st.header("知识库")
    docs = load_docs()
    st.metric("文档块数", len(docs))
    st.caption("来源：RAG 论文（NeurIPS 2020，19 页）")

question = st.text_input(
    "输入你的问题",
    placeholder="例如：What is retrieval-augmented generation?",
)

if st.button("提问", type="primary") and question.strip():
    with st.spinner("检索并生成回答中…"):
        answer, hits = answer_question(question)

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
        st.caption("参考来源：" + "、".join(source_labels))
    else:
        st.caption("当前未检索到参考资料")

    with st.expander("查看检索到的原文片段"):
        for i, d in enumerate(hits, 1):
            st.markdown(f"**{i}. {source_labels[i - 1]}**")
            st.text(d["content"][:300] + "…")
