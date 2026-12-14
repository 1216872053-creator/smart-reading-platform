# Agent 首次工具选择评测（2026-12-14）

模型 deepseek-flash，关闭思考模式，每题独立请求一次。将首个工具名与预标注比较，无调用按 null 处理。共 20 次有效请求，0 次请求失败，匹配 19/20（95%）。计算、时间和知识库各 5/5，普通聊天 4/5。

第 19 题「鼓励我」预期直接回答，实际请求 get_time。多余调用的原因尚未验证。只测首轮选择，未执行工具或评价最终答案。

本次临时计时覆盖每次 chat 调用，按毫秒取整后合计 13925 ms，均值 696.25 ms，中位数 666.5 ms。原脚本只输出判分和计数。重跑命令为 python -m tests.eval_live_agent，会产生真实请求。

| 序号 | 问题 | 预期 | 首选 | 耗时（ms） |
|---|---|---|---|---:|
| 1 | 帮我计算1234乘以5678 | calculator | calculator | 659 |
| 2 | 帮我计算1111乘以2222 | calculator | calculator | 598 |
| 3 | 帮我计算2222除以1111 | calculator | calculator | 620 |
| 4 | 帮我计算1111加2222 | calculator | calculator | 685 |
| 5 | 帮我计算1111减2222 | calculator | calculator | 745 |
| 6 | 现在上海几点了？ | get_time | get_time | 568 |
| 7 | 今天几月几日？ | get_time | get_time | 593 |
| 8 | 现在北京时间是多少？ | get_time | get_time | 607 |
| 9 | 今天星期几？ | get_time | get_time | 618 |
| 10 | 请告诉我当前的年月日和具体时间？ | get_time | get_time | 578 |
| 11 | 根据知识库，向量数据库有哪些主流产品？ | search_kb | search_kb | 830 |
| 12 | 请查阅本地资料，Streamlit 支持哪些功能？ | search_kb | search_kb | 640 |
| 13 | 知识库中介绍的 FastAPI 有哪些特点？ | search_kb | search_kb | 674 |
| 14 | 根据 RAG 论文，参数化记忆和非参数化记忆分别是什么？ | search_kb | search_kb | 738 |
| 15 | 查阅 RAG 论文，BART-large 生成器有多少参数？ | search_kb | search_kb | 690 |
| 16 | 你好，很高兴认识你 | 无 | 无 | 863 |
| 17 | 我的星座是狮子座 | 无 | 无 | 1060 |
| 18 | 我今年22 | 无 | 无 | 702 |
| 19 | 鼓励我 | 无 | get_time | 620 |
| 20 | 谢谢你的参与 | 无 | 无 | 837 |
