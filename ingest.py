#PDF → 提取文字 → 切成小块 → 每块带 id/标题/来源/页码 → 追加进 data/docs.json
from pypdf import PdfReader
import json

PDF = "data/uploads/RAG_NeurIPS2020_Lewis_et_al.pdf"
CHUNK_SIZE = 400
OVERLAP = 50
STEP = CHUNK_SIZE - OVERLAP


# ---- 1. 打开 PDF ----
reader = PdfReader(PDF)
print("页数:", len(reader.pages))
# ---- 2. 读旧数据，算出下一个 id ----
old = json.load(open("data/docs.json", encoding="utf-8"))
next_id = max((d["id"] for d in old), default=0) + 1
print("原有条数:", len(old), "下一个 id:", next_id)

# ---- 3. 按页切块 ----      (滑动窗口的边界控制)
new_chunks = []
for pno, page in enumerate(reader.pages, 1):     # 页码从 1 开始
    text = page.extract_text() or ""             # 防 None
    start = 0
    num = 1                                      # 这一页的第几块
    while start < len(text):                     #注意不要丢掉低于400字的块
        chunk = text[start:start + CHUNK_SIZE]
        new_chunks.append({
            "id": next_id,
            "title": f"RAG_NeurIPS2020 第{pno}页 第{num}块",
            "content": chunk,
            "created": "2026-11-28",
            "source": "RAG_NeurIPS2020_Lewis_et_al.pdf",
            "page": pno,
        })
        next_id += 1
            
        if len(chunk) < CHUNK_SIZE:      # ← 已经是最后一截了
            break
        
        num += 1
        start += STEP                            # 前进 350，不是 400

print("新增块数:", len(new_chunks))


# ---- 4. 追加并写回 ----
old.extend(new_chunks)              #extend是“把另一个列表的元素逐个加入”。
json.dump(old, open("data/docs.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)
print("总条数:", len(old))