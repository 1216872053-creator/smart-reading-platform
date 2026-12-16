# Streamlit 前端入口，后续补充页面。
import json
import sys
from pathlib import Path, PureWindowsPath
from tempfile import TemporaryDirectory

import streamlit as st

# 把项目根目录加进 sys.path，这样才能 import 上一层的 rag.py
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.agent import run_agent
from ingest import import_document, load_docs
from rag import answer_question


def answer_with_agent(question):
    sources = {}

    def collect_sources(call, result):
        # 只把知识库工具实际返回的文档用于页面出处。
        if call["function"]["name"] == "search_kb":
            for doc in json.loads(result["content"]):
                sources.setdefault(doc["id"], doc)

    answer = run_agent(question, on_tool_result=collect_sources)
    return answer, list(sources.values())


def import_upload(upload):
    name = upload.name
    if (not name or PureWindowsPath(name).name != name or ":" in name
            or PureWindowsPath(name).is_reserved()
            or Path(name).suffix.lower() not in {".pdf", ".txt"}):
        st.error("请使用有效的 PDF 或 TXT 文件名。")
        return
    if not upload.size:
        st.warning("文件为空，请选择有正文的文件。")
        return
    try:
        # 在独立目录中解析，保留来源文件名，避免覆盖同名原件。
        folder = Path("data/uploads")
        folder.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=folder) as temp:
            path = Path(temp) / name
            path.write_bytes(upload.getvalue())
            added, total, indexed, status = import_document(path)
    except UnicodeDecodeError:
        st.error("请将 TXT 另存为 UTF-8 编码后再上传。")
        return
    except RuntimeError as exc:
        st.error(str(exc))
        return
    except Exception:
        st.error("导入失败，请检查文件是否可读、是否加密，或稍后重试。")
        return
    if added:
        st.success(f"新增 {added} 个文档块，知识库共有 {total} 块。")
    elif indexed:
        st.success(f"已补齐 {indexed} 个向量，知识库共有 {total} 块。")
    elif status == "empty":
        st.warning("未提取到有效正文，请选择可复制文字的文件。")
    else:
        st.info("未新增文档。请检查文件是否同名或缺少可提取的正文。")


st.set_page_config(page_title="智能阅读平台", page_icon="📚")
st.title("📚 智能阅读与知识管理平台")
st.caption("知识库问答与工具助手")

with st.sidebar:
    st.header("知识库")
    upload = st.file_uploader("上传 PDF 或 UTF-8 TXT", type=["pdf", "txt"])
    if st.button("加入知识库", disabled=upload is None, key="import_file"):
        with st.spinner("正在解析文档并同步索引…"):
            import_upload(upload)
    docs = load_docs()
    st.metric("文档块数", len(docs))
    st.caption("同名文件只导入一次。更新内容请先改名。")

mode = st.radio("问答模式", ["纯 RAG", "Agent"], horizontal=True)
question = st.text_input(
    "输入你的问题",
    placeholder="例如：什么是检索增强生成？",
)

if st.button("提问", type="primary") and question.strip():
    with st.spinner("正在回答…"):
        if mode == "Agent":
            answer, hits = answer_with_agent(question)
        else:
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
