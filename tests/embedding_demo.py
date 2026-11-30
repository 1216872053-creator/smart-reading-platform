import time
import numpy as np
from sentence_transformers import SentenceTransformer

load_start = time.perf_counter() 
model = SentenceTransformer(
    "BAAI/bge-small-zh-v1.5",
    device="cpu",
    local_files_only=True,
)

load_seconds = time.perf_counter() - load_start
print(f"模型加载耗时{load_seconds:.4f}秒")
print("模型加载成功")


texts = [
    "怎么把 PDF 里的文字读出来？",
    "如何提取 PDF 文档中的文本？",
    "今天晚饭吃番茄炒蛋。",
]

encode_start = time.perf_counter()
vectors = model.encode(texts)       #每句话转换成一组数字-向量组
encode_seconds = time.perf_counter() - encode_start

print(f"三句话编码耗时：{encode_seconds:.4f} 秒")

print("向量形状：", vectors.shape)
print("第一句话的前 5 个数字：", vectors[0][:5])

similarity_12 = np.dot(vectors[0], vectors[1]) / (
    np.linalg.norm(vectors[0]) * np.linalg.norm(vectors[1])
)

similarity_13 = np.dot(vectors[0], vectors[2]) / (
    np.linalg.norm(vectors[0]) * np.linalg.norm(vectors[2])
)
similarity_23 = np.dot(vectors[1],vectors[2]) / (
    np.linalg.norm(vectors[1])*np.linalg.norm(vectors[2])
    )

print("第一句与第二句：", similarity_12)
print("第一句与第三句：", similarity_13)
print("第二句与第三句：", similarity_23)