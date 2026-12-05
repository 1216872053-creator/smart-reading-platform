# Chroma 持久化实验（2026-12-05）

## 环境与安装

- Windows，项目 Python 3.12.10。
- Chroma 1.5.9，sentence-transformers 6.3.0，本地 BGE 使用 CPU 离线加载。
- 使用官方 Chroma 包及其 PersistentClient 接口。安装后的 `pip check` 通过。
- 首次下载 onnxruntime 超时，提高等待时间并重试后完成安装。

```powershell
& './.venv/Scripts/python.exe' -m pip install --only-binary=:all: --timeout 120 --retries 3 'chromadb==1.5.9'
```

## 数据与方法

数据源为修复 ID 后的 `data/docs.json`，共 209 条，ID 唯一。

- 数据库目录为 `data/chroma/d14`，集合名为 `reading_chunks`。
- 使用余弦距离，显式传入 BGE 向量。
- 编码文本由标题、换行和正文组成。字符串 ID、文本、向量和元数据按相同位置对应。
- 元数据保存 title、source、page。手工资料的 source 为“手工录入”，page 为 0。
- 写入使用 upsert。查询脚本重新打开磁盘集合，只编码当前问题，资料向量从库中读取。

## 用户实操结果

| 阶段 | 观察结果 |
| --- | --- |
| 空集合连续打开两次 | 两次均为 0 条 |
| 三条资料第一次写入 | 0 条变为 3 条，向量形状为 (3, 512) |
| 相同三个 ID 再次写入 | 写入前 3 条，写入后 3 条 |
| 独立进程查询三条资料 | 读到 3 条，RAG 定义题返回 3、1、2 |
| 全量写入 | 写入后 209 条 |
| 独立进程全量查询 | 读到 209 条，RAG 定义题返回 3、194、1 |
| 来源读取 | ID 194 对应原 PDF 第4页第1块，手工条目页码为 0 |

## 助手复验与计时

核对了全部 209 条已存文本和元数据，与 JSON 逐条一致。再次 upsert 后仍为 209 条。

| 操作 | 本次单次耗时 | 计时范围 |
| --- | --- | --- |
| 209 条资料编码 | 3.6235 秒 | model.encode(texts) |
| Chroma 写入 | 0.2080 秒 | 将已有向量转为列表并 upsert，包含本次更新已有 ID |
| 独立进程问题编码与查询 | 25.344 毫秒 | 当前问题 encode 加 collection.query |

以上均在模型加载后计时。数字来自助手本机本次运行。

## 六题回归

复用 `tests/vector_search_demo.py` 中预先标注的六道题，保留相同检索指令。Chroma Hit@3 为 6/6。

| 问题 | 预期 ID | Chroma 前三条 ID |
| --- | --- | --- |
| 什么是检索增强生成？ | 3 | 3、194、1 |
| 向量数据库是什么? | 2 | 2、1、194 |
| 什么是 Streamlit？ | 4 | 4、3、5 |
| 什么是 FastAPI？ | 5 | 5、3、4 |
| 向量检索原理是什么？ | 1 | 1、2、3 |
| 我只会 Python，怎么做一个能上传文件的网页？ | 4 | 4、175、92 |

ID 9999 的精确读取返回空列表。运行前后源 JSON 的 SHA256 一致。

## 引用读取练习

用户编写 `tests/chroma_reference_practice.py`，用 `collection.get()` 按 ID 读取原文和来源。ID 194 能读到原 PDF 第4页第1块，ID 9999 输出“没有找到这条资料”。

练习中澄清了返回结构。`record` 为字典，直接遍历会取到字段名。`record["ids"]`、`record["documents"]` 和 `record["metadatas"]` 分别为记录列表。原文字符串和来源字典分别打印。

用户在学习检查中判断，改用 `if doc_id` 会让非空字符串 "9999" 进入分支，随后对空的原文列表取首项产生 `IndexError`。按查询结果列表判断后再取值，正常与缺失记录用例均通过。

## 运行入口

从项目根目录依次执行写入与独立查询。

```powershell
& './.venv/Scripts/python.exe' -X utf8 -m tests.chroma_write_demo
& './.venv/Scripts/python.exe' -X utf8 -m tests.chroma_query_demo
& './.venv/Scripts/python.exe' -X utf8 -m tests.chroma_reference_practice
```
