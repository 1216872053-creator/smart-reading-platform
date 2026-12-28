"""侧栏选择会话，正文按时间顺序展示完整问答。"""
import streamlit as st


def select_conversation(api, input_id):
    st.subheader("我的会话")
    key = f"chat_{input_id}"
    with st.expander("新建会话"):
        with st.form(f"new_{input_id}", clear_on_submit=True):
            title = st.text_input("会话名称", max_chars=80)
            if st.form_submit_button("创建并进入"):
                if title.strip():
                    created = api("POST", "/conversations", json={"title": title.strip()})
                    st.session_state[key] = created["id"]
                else:
                    st.warning("请输入会话名称。")

    chats = api("GET", "/conversations")
    labels = {0: "单次问答（不保存）"}
    labels.update({c["id"]: f'{c["title"]} · #{c["id"]}' for c in chats})
    if st.session_state.get(key) not in labels:
        st.session_state[key] = 0
    cid = st.selectbox("当前会话", list(labels), format_func=labels.get, key=key)
    if not cid:
        return None

    chat = api("GET", f"/conversations/{cid}")
    with st.expander("删除当前会话"):
        st.warning("将删除本会话的全部问答，知识库文档不受影响。")
        if st.button("确认删除会话", key=f"remove_chat_{cid}"):
            api("DELETE", f"/conversations/{cid}")
            st.rerun()
    return chat


def show_history(chat):
    if not chat:
        return
    st.subheader(chat["title"])
    st.caption("已保存的问答会在这里显示。模型最多参考最近 5 轮，删除文档不会删除会话。")
    if chat["turns"]:
        with st.container(height=320):
            for turn in chat["turns"]:
                with st.chat_message("user"):
                    st.text(turn["question"])
                with st.chat_message("assistant"):
                    st.caption("Agent" if turn["mode"] == "agent" else "纯 RAG")
                    st.write(turn["answer"])



def show_sources(hits, mode):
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
