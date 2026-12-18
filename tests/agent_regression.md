# Agent 离线回归（2026-12-18）

本轮逐项核对三个脚本输出，20/20 通过。测试预设模型回复，不发出真实 API 请求。验证对象为 core.agent.run_agent，闭卷练习文件单独验收。

| 脚本 | 通过数 | 场景 |
|---|---:|---|
| eval_agent.py | 12/12 | 三个工具、除零、步数上限、普通问答及六组算术数据 |
| eval_agent_errors.py | 6/6 | 未知工具、缺参、类型错误、非法 JSON、空白问题、模型请求失败 |
| eval_agent_multi.py | 2/2 | 同一回复两次计算、空调用列表 |

两次计算分别回传 call_mul 对应 56、call_add 对应 15，模型请求共两次。空调用列表时只请求一次并返回正文。除零等预设错误能按调用编号回传，模型请求失败时直接返回 None。

本轮无失败项。脚本以打印布尔值判分，复跑时需要逐项检查 True/False。首轮真实选工具的独立基线见 [20 道真实请求](live_agent_results.md)。

从项目根目录运行：

~~~powershell
& './.venv/Scripts/python.exe' -X utf8 -m tests.eval_agent
& './.venv/Scripts/python.exe' -X utf8 -m tests.eval_agent_errors
& './.venv/Scripts/python.exe' -X utf8 -m tests.eval_agent_multi
~~~