# 真实踩坑记录

项目为智能阅读与知识管理平台。以下条目来自实际开发、运行输出及已有验收记录，2026-12-06 核对。

## 1. 短尾块退出循环时漏掉 ID 递增

- 现象：209 条资料只有 191 个不同 ID，18 个 ID 各出现两次，跨页首尾块同号。
- 根因：追加短尾块后先执行 break，跳过位于后面的 next_id 递增。
- 修复：在 ingest.py 每次追加文档块后立即递增，再判断是否结束当前页。
- 回归证据：tests/id_repair_cases.md。历史备份核对为 209/191/18，修复后 tests.check_ids 输出 209/209/0。提交 9963a01。
- 面试一句话：我把编号推进绑定到实际追加事件，并对旧数据单独备份、修复和校验来源。

## 2. 连续查询共用文档列表，旧资料混进下一题

- 现象：初始化放在问题循环外时，后续问题累积前面的问题资料，空结果题也会留下旧资料。
- 根因：列表只创建一次，各轮继续向同一个列表追加，for 本身没有创建独立作用域。
- 修复：每道题开始时重新创建 documents 列表，再填入当前题的结果。
- 回归证据：2026-12-02 三题练习。临时复现的列表长度为 2、3、3，逐题初始化后为 2、1、0。当前 tests/vector_search_demo.py 在每题内初始化。
- 面试一句话：我依据数据的生命周期确定初始化位置，防止查询状态串到下一次请求。

## 3. 查询不到资料时直接取第一条，触发 IndexError

- 现象：对不存在的引用 ID 9999，documents[0] 抛出 IndexError: list index out of range。
- 根因：查询成功返回空列表，也需要在读取首项之前处理。
- 修复：tests/chroma_reference_practice.py 先判断 record["ids"] 是否有记录，再读取原文和来源。
- 回归证据：2026-12-06 隔离复现了上述异常，当前练习中 ID 194 返回 PDF 第4页，ID 9999 输出“没有找到这条资料”。
- 面试一句话：我按实际返回结果处理空记录，使引用失效时得到明确反馈。

## 4. 把返回字典当文档列表遍历

- 现象：原练习中 for doc in record 得到字段名，再执行 seen in doc，隔离复现 TypeError: 'in <string>' requires string as left operand, not list。
- 根因：record 是字典，直接遍历取键名；seen 是列表，doc 此时是字符串。
- 修复：按 record["ids"] 判断是否找到记录，再访问 documents 与 metadatas 的对应项，分别打印原文和来源。
- 回归证据：2026-12-06 用相同错误表达式复现。当前 tests/chroma_reference_practice.py 的正常和缺失记录用例已通过，见 tests/chroma_cases.md。
- 面试一句话：我先确认返回值每一层的数据类型，再决定遍历或索引哪一层。

## 5. 检索结果带分数元组，直接交给提示词函数报错

- 现象：向 build_prompt 传入 (分数, 文档) 元组列表，抛出 TypeError: tuple indices must be integers or slices, not str。
- 根因：函数按 d["title"] 访问文档字典，而实际接收的是元组。
- 修复：提取元组中的文档，按原排名组成文档列表后调用 build_prompt。
- 回归证据：D11 对照记录见 tests/retrieval_cases.md，2026-12-06 用单条元组输入复现相同异常。
- 面试一句话：我检查模块之间的输入输出约定，在边界完成数据格式转换。

## 6. 安装 Chroma 依赖时下载超时

- 现象：2026-12-05 下载 onnxruntime 时，files.pythonhosted.org 连接抛出 ReadTimeoutError。
- 根因：安装包下载连接读取超时。
- 修复：使用现有缓存，提高 pip 下载等待时间并重试，安装 chromadb 1.5.9。
- 回归证据：tests/chroma_cases.md 记录安装命令。安装后 pip check 通过，209 条向量写入和跨进程查询通过。提交 7606937。
- 面试一句话：我先从错误所在阶段区分环境问题与业务代码问题，再采用可复现的重试方式。

## 7. PowerShell 管道改变了中文测试输入

- 现象：同一中文定义题通过页面与脚本返回 ID 3，通过提供的 PowerShell 管道测试却返回 ID 157。
- 根因：管道向 Python 传输源码时的字符编码损坏中文输入。隔离复现中，正确中文返回 3，将问题替换成十个问号后返回 157。Windows PowerShell 5.1 的 OutputEncoding 默认 ASCII。
- 修复：在管道测试前设置 `$OutputEncoding = [System.Text.UTF8Encoding]::new($false)`，打印 `repr(question)` 确认实际输入。
- 回归证据：2026-12-06 用户运行修正版后打印“收到的问题 '什么是检索增强生成？'”，top=1 返回“3 RAG”。核心检索代码保持同一版本完成两种输入对照。
- 面试一句话：我核对程序实际收到的输入，区分命令传输问题与检索逻辑问题，并保存了可复现的对照。

## 待继续定位：同义英文问题未召回定义

- 现象：2026-11-30 英文 RAG 定义题在既有向量实验中未命中；增加检索指令后仍未命中，同义中文题命中。
- 已有证据：tests/retrieval_cases.md 中英文与检索指令对照，保留当时的数据 ID 和原文判断。
- 根因：待验证。现有样例只能支持该题语言表达影响结果的观察。
- 后续验证：在相同模型、索引和固定标注题下增加语言对照，复核原文后再提出改进结论。

## 当前复跑入口

从项目根目录运行，核对现有修复结果。

```powershell
& './.venv/Scripts/python.exe' -X utf8 -m tests.check_ids
& './.venv/Scripts/python.exe' -X utf8 tests/first_hit_practice.py
& './.venv/Scripts/python.exe' -X utf8 -m tests.chroma_reference_practice
```
