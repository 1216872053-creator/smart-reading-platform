# 正式 RAG 接入验收（2026-12-06）

## 实现与分工

- 用户手写 core/rag.py 的 search_kb，接收问题、文档列表、模型、集合与 top，返回按检索排名排列的完整文档字典。
- 复用现有 build_prompt 和 ask，正式 rag.answer_question 调用新的 Chroma 检索。
- 助手编写 core/resources.py，按需创建并缓存 BGE 模型与 Chroma 集合对象。
- 页面展示文件名与页码，手工资料用标题表示来源，空引用有明确提示。
- core 包入口文件名由 _init_.py 修正为 __init__.py。

## 核心函数验收

| 用例 | 实际结果 |
| --- | --- |
| 默认 Top 3，RAG 定义题 | ID 3、194、1 |
| top=1 | 仅返回 ID 3 |
| 空集合 | 返回空列表 |
| 文档返回结构 | 与 JSON 中完整文档逐条一致，原始字段可继续用于提示词及页面 |

## 正式入口六题回归

调用正式 rag.answer_question，生成端使用固定返回值验证接口、完整原文、问题与提示词顺序。真实 DeepSeek 回答另由用户命令行运行及页面截图验证。

| 问题 | 预期 ID | 实际前三条 ID |
| --- | --- | --- |
| 什么是检索增强生成？ | 3 | 3、194、1 |
| 向量数据库是什么? | 2 | 2、1、194 |
| 什么是 Streamlit？ | 4 | 4、3、5 |
| 什么是 FastAPI？ | 5 | 5、3、4 |
| 向量检索原理是什么？ | 1 | 1、2、3 |
| 我只会 Python，怎么做一个能上传文件的网页？ | 4 | 4、175、92 |

六题 Hit@3 为 6/6。该进程的模型和集合工厂各初始化一次，资料条数为 209，源 JSON 的 SHA256 在测试前后一致。

## 页面与真实生成验收

- Streamlit AppTest 使用固定回答验证调用正式入口、引用顺序、文件名与第4页、空引用分支。
- 用户实际运行命令行并提供 RAG 定义回答，来源依次为 RAG、第4页第1块、向量检索原理。
- 用户提供页面截图，确认真实回答及“RAG_NeurIPS2020_Lewis_et_al.pdf（第 4 页）”显示正确。

## 本次失败与学习复盘

Top 1 管道测试曾返回 ID 157。隔离对照发现，正确中文返回 ID 3，十个问号返回 ID 157。设置 PowerShell UTF-8 OutputEncoding 后，用户打印实际输入并复验为“3 RAG”。详见 docs/pitfalls.md 第7条。

用户完成页面三问和 Top 1 调用变式。口述第一步编码正确，检索相似度、文档 ID 映射和返回文档字典的区别经提示后澄清，后续继续复测。

## 运行入口

```powershell
Set-Location 'D:/01-code/smart-reading-platform'
& './.venv/Scripts/python.exe' -X utf8 rag.py '什么是检索增强生成？'
& './.venv/Scripts/python.exe' -m streamlit run frontend/app.py
```
