"""管理员问答统计，只使用后端提供的汇总数据。"""
import streamlit as st


def show_dashboard(api):
    title, refresh = st.columns([4, 1])
    title.subheader("全站问答看板")
    refresh.button("刷新统计")
    st.caption("从启用运行日志起累计，包含单次问答和已保存会话。关闭侧栏开关可返回问答。")
    stats = api("GET", "/admin/usage", optional=True, timeout=5)
    if stats is None:
        st.warning("统计暂不可用，请稍后刷新或检查管理员权限。")
        return
    if st.toggle("查看每日提问趋势和文档数量"):
        left, right = st.columns(2)
        with left:
            st.markdown("**近七日提问次数**")
            daily = stats["daily"]
            st.line_chart({"日期": list(daily), "次数": list(daily.values())},
                          x="日期", y="次数", height=245, color="#087F79")
            st.caption(f"北京时间 · 近七日共 {sum(daily.values())} 次，含今天")
        with right:
            st.markdown("**知识库文档数量**")
            docs = stats["documents"]
            st.bar_chart({"格式": list(docs), "文档数": list(docs.values())},
                         x="格式", y="文档数", height=245, color="#3868AE")
            st.caption("全站当前文档 · " + " · ".join(f"{k} {v}" for k, v in docs.items()))
    if not stats["total"]:
        st.info("尚无问答记录。完成一次提问后，刷新即可查看。")
        return

    a, b, c, d = st.columns(4)
    a.metric("问答请求", stats["total"])
    b.metric("异常占比", f'{stats["failure_pct"]:.1f}%')
    c.metric("平均处理耗时", milliseconds(stats["avg_ms"]), help="仅统计正常完成的问答")
    d.metric("平均首段耗时", milliseconds(stats["avg_first_ms"]),
             help=f'正常完成的流式请求，共 {stats["first_samples"]} 条。后端收到首段正文时计时。')

    left, right = st.columns(2)
    with left:
        chart("问答模式", stats["modes"], {"rag": "纯 RAG", "agent": "Agent"}, "#087F79")
    with right:
        chart("处理结果", stats["statuses"], {
            "ok": "正常完成", "empty": "检索为空", "limit": "步数上限",
            "error": "处理失败", "interrupted": "流式中断",
        }, "#3868AE")
    st.caption("异常占比包含处理失败、步数上限和流式中断。检索为空单列。正常完成不代表答案正确。")


def milliseconds(value):
    return "—" if value is None else f"{value:.1f} ms"


def chart(title, counts, labels, color):
    st.markdown(f"**{title}**")
    data = {"分类": list(labels.values()), "次数": [counts[key] for key in labels]}
    st.bar_chart(data, x="分类", y="次数", color=color, height=245, sort=False)
    st.caption(" · ".join(f"{label} {counts[key]}" for key, label in labels.items()))
