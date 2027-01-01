# 智能阅读与知识管理平台

在本机运行 Streamlit 前端和 FastAPI 后端。注册登录后，可在个人知识库上传、查看和删除文档。用中文提问后，可在回答下方核对检索到的原文、文件名和 PDF 页码。

| 模式 | 运行方式 | 可以试试 |
| --- | --- | --- |
| 纯 RAG | 先查个人知识库，最多取 3 个文本块交给 DeepSeek。没有命中时直接提示资料不足 | 星桥阅读室的预约口令是什么？ |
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
    Model -->|生成回答| API
    API -->|回答和检索出处| UI
```

[个人库入口](backend/app/main.py) 从登录身份获取用户 ID。PDF 按页切块，每块最多 400 个字符，相邻块重叠 50 个字符。两个模式共用 [检索函数](core/rag.py)。[Agent 循环](core/agent.py) 默认最多请求模型 3 次，每个工具结果通过调用 ID 与请求配对。

## 在 Windows 上运行

完整的双终端启动、五模块演示和常见问题见 [交付演示指南](docs/D38-demo.md)。

使用 Python 3.12、Git 和 PowerShell。以下命令从克隆仓库开始。已有仓库可直接进入项目根目录，已有虚拟环境可跳过创建步骤。

```powershell
git clone https://github.com/1216872053-creator/smart-reading-platform.git
Set-Location smart-reading-platform
Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue
python -m venv .venv
& './.venv/Scripts/python.exe' -m pip install -r requirements.txt
& './.venv/Scripts/python.exe' -m pip check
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

### 文档存储与账号隔离

- **网页版**通过 JWT 确认当前用户。SQLite 在 `data/database/users.db` 中保存账号、文档原件和文本块。各账号共用 `data/database/private_index/` 下的 Chroma 集合，文档查询和向量检索均按 `user_id` 过滤。
- **上传去重**按账号和文件内容判断。同一账号改名后重复上传相同内容会被拒绝，同名但内容不同的文件可以分别保存。
- **命令行与评测**使用 `data/docs.json` 和 `data/chroma/d14`。网页上传不会修改这份示例数据。若要在网页中查询示例资料，请登录后上传对应原件。

## 纯 RAG 流式问答

网页选择「纯 RAG」后会逐段显示正文，正常结束后展示引用。空库直接提示资料不足。若中途断流，已显示的文字可能不完整，请以错误提示为准。

`POST /questions` 继续使用登录凭证。请求体加入 `"stream": true` 且使用 `"mode": "rag"` 时，后端返回 SSE。每个 `data:` 行包含一个 JSON 对象，`text` 事件携带正文片段，`done` 携带 `sources`，`error` 表示生成失败。未传 `stream` 时保留原来的 JSON 返回格式。Agent 仍使用普通请求。

```powershell
& './.venv/Scripts/python.exe' -X utf8 -m unittest tests.test_stream
& './.venv/Scripts/python.exe' -X utf8 -m tests.stream_smoke
```

第二条命令使用本地 BGE 缓存、临时账号、SQLite 和 Chroma，模拟两段之间的生成延迟。
需要真实测试时，在第二条命令末尾加 `--live`。这会把虚构测试资料和问题发送给 DeepSeek，消耗一次模型请求的额度。
`first` 从发出问答请求前计时，到客户端收到第一段正文为止，包含检索与模型等待时间。`total` 计至收到结束事件和引用。两项均不含上传、首次建库和浏览器渲染时间。

## 复跑评测

[D37 四项指标与复跑命令](docs/D37-benchmarks.md) 包含文档解析、Hit@3 与宏平均 Recall@3、真实工具执行校验及四账号并发结果。下表保留早期基线，便于区分不同批次。

为便于与历史基线比较，请保留原有的 209 条示例数据和对应索引。以下命令分别测试本地检索和使用模拟模型回复的 Agent 流程。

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

- 网页单个文件上限为 20 MiB。TXT 需使用 UTF-8 编码，PDF 需有可提取的文字，扫描件请先做 OCR。
- 命令行入库会修改已纳入版本控制的 `data/docs.json`。提交前请检查差异，避免发布私人资料。
- 个人库检索前会读取当前用户的文档块并同步索引。大规模文档下的性能尚未压测。
- 检索未设置最低相似度阈值，返回的片段可能与问题无关。请核对原文。英文论文细节题曾漏检，详见[排错记录](docs/pitfalls.md)。
