# 智能阅读与知识管理平台

上传可提取文字的 PDF 或 UTF-8 TXT，用中文提问，在回答下方查看检索到的原文、文件名和 PDF 页码。当前版本为单机 Streamlit 应用。

| 模式 | 运行方式 | 可以试试 |
| --- | --- | --- |
| 纯 RAG | 每次先查本地知识库，再让 DeepSeek 根据前三条资料回答 | 什么是检索增强生成？ |
| Agent | 模型可以直接回答，也可以查知识库、做四则运算或查询上海时间 | 请用计算器算 1234 × 5678，并查询上海时间。 |

## 数据流

```mermaid
flowchart TD
    UI[Streamlit] -->|Bearer JWT| API[FastAPI 获取当前用户]
    API -->|上传| Parse[提取正文并切块]
    Parse --> Docs[(SQLite 原件与文档块)]
    Docs -->|缺失 ID 对应的文档| BGE[BGE 文档编码]
    BGE --> Index[(Chroma 向量索引)]
    API -->|纯 RAG| Search[search_kb]
    Search -->|BGE 问题向量和用户过滤| Index
    Index -->|按相似度返回 ID| Lookup[按 ID 取原文]
    Docs --> Lookup
    Lookup -->|纯 RAG| Prompt[组装资料与问题]
    Prompt --> Model[DeepSeek]
    API -->|Agent| Agent[run_agent]
    Agent -->|消息与工具声明| Model
    Model -->|工具请求| Agent
    Agent -->|查询知识库| Search
    Lookup -->|检索工具结果| Agent
    Agent --> Local[计算器或上海时间]
    Local -->|工具结果| Agent
    Model -->|最终回答| UI
```

[个人库入口](backend/app/main.py) 从登录身份获取用户 ID。PDF 按页切块，每块最多 400 个字符，相邻块重叠 50 个字符。两个模式共用 [检索函数](core/rag.py)。[Agent 循环](core/agent.py) 默认最多请求模型 3 次，每个工具结果通过调用 ID 与请求配对。

## 在 Windows 上运行

使用 Python 3.12、Git 和 PowerShell。以下命令从克隆仓库开始。已有仓库可直接进入项目根目录，已有虚拟环境可跳过创建步骤。

```powershell
git clone https://github.com/1216872053-creator/smart-reading-platform.git
Set-Location smart-reading-platform
python -m venv .venv
& './.venv/Scripts/python.exe' -m pip install -r requirements.txt
```

### 准备本地检索

首次使用需要联网下载 BGE。后续运行通过本地缓存加载模型，请使用同一用户和缓存目录。

```powershell
@'
from sentence_transformers import SentenceTransformer
SentenceTransformer("BAAI/bge-small-zh-v1.5", device="cpu")
'@ | & './.venv/Scripts/python.exe' -X utf8 -
& './.venv/Scripts/python.exe' -X utf8 -c 'from ingest import load_docs, sync_index; print(sync_index(load_docs()))'
```

仓库包含 `data/docs.json` 示例数据。第二条命令从这些原文重建 `data/chroma/d14` 下的索引，无需原始 PDF。使用随仓库提供的 209 条数据和空索引时，预期首次补写 209 条，再运行输出 0。

### 配置问答并启动

在项目根目录创建本地 `.env`，第一行按 `DEEPSEEK_API_KEY=你的密钥` 格式填写自己的 DeepSeek API 密钥，不加引号。另起一行配置 `JWT_SECRET`，使用至少 32 字节的独立随机值。请勿提交该文件。真实问答会发送问题和相关资料到 DeepSeek 并消耗 API 额度。

从项目根目录打开两个 PowerShell 窗口，各运行一条命令。

```powershell
& './.venv/Scripts/python.exe' -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
& './.venv/Scripts/python.exe' -m streamlit run frontend/app.py
```

打开终端显示的地址，通常为 http://localhost:8501。注册并登录后，在侧栏上传包含「星桥阅读室的预约口令是松果七号」的 TXT，再用纯 RAG 提问并检查出处。切换 Agent 可验证知识库工具和上表的计算示例。退出后换另一个账号，可独立上传同一文件。侧栏删除会移除当前账号的原件、正文和索引。

个人知识库使用 SQLite 和独立的 Chroma 集合。旧版 CLI 与评测继续使用仓库的示例数据和原有索引。将示例添加到个人库时，请用该账号上传原始文件。

## 复跑评测

在导入自定义资料前运行，便于与历史基线比较。下面两条命令使用本地检索或模拟模型回复。

```powershell
& './.venv/Scripts/python.exe' -X utf8 -m tests.eval_retrieval
& './.venv/Scripts/python.exe' -X utf8 -m tests.eval_agent
```

真实工具选择评测会独立发送 20 次 DeepSeek 请求，结果写入并覆盖 `tests/live_agent_results.json`。

```powershell
& './.venv/Scripts/python.exe' -X utf8 -m tests.eval_live_agent
```

| 历史基线 | 结果 | 判定方式 |
| --- | --- | --- |
| [检索 Hit@3](tests/retrieval_cases.md) | 13/20（65%），平均 14.0 ms | 前三条至少包含一个预标注文档 ID。计时含问题编码和检索 |
| [真实模型首次工具选择](tests/live_agent_results.md) | 19/20（95%），平均 696.25 ms | 每题只比对首个工具名，含 5 道无需工具的题。请求失败计为未通过 |
| [离线 Agent 回归](tests/eval_agent.py) | 12/12 | 用预设模型回复检查工具回传、普通问答、异常和步数限制 |

以上结果仅代表这批题目。首次选择正确后，参数、实际工具执行和最终回答仍可能出错。真实评测中「鼓励我」曾多余调用时间工具。

## 已知限制

- 目前为共享本地知识库，用户登录和数据隔离尚未接入。扫描件需先做 OCR。
- 按文件名忽略大小写去重。同名新内容会跳过，需改名导入。网页上传的原文件仅用于临时解析，请自行保留原件。
- `data/docs.json` 在版本控制中，导入个人文档会修改该文件。提交前检查差异，避免发布私人资料。
- 页面展示实际检索片段，可能包含不相关资料。英文论文细节题曾漏检，详见[排错记录](docs/pitfalls.md)。
