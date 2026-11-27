import json
import sys
from ask import ask
def load_docs():
    with open("data/docs.json", encoding="utf-8") as f:
        return json.load(f)

#print(len(load_docs()))

def search(question,docs,top=3):    #挑出最相关的3篇
    results = []
    for d in docs:
        text = d["title"] + d["content"]
        score = 0
        for ch in question:
            if ch in text:
                score += 1
        results.append((score,d))   #存成(分数,文档)
    results.sort(key=lambda x: x[0], reverse=True)  #排序
    top_items = results[:top]   #取前三个

    hits = []
    for item in top_items:
        hits.append(item[1])       # 取元组的第 1 个元素（后面那个）
    return hits

def build_prompt(question, hits):
    text = "【参考资料】\n"


    num = 1
    for d in hits:
        text += f"{num}.《{d['title']}》\n{d['content']}\n\n"        # 用 num 拼编号
        num += 1

    text += "\n【问题】\n" + question + "\n"
    text += "\n【要求】\n只使用【参考资料】的内容，不要使用你自己的知识。\n"
    text += '"资料中没有相关信息"'
    text += "，不要编造。"
    return text

def main():
    if len(sys.argv) > 1:
        question = sys.argv[1]
    else:
        question = "向量数据库是什么"

    hits = search(question, load_docs())
    p = build_prompt(question, hits)
    #print(p)                      # 调试用，最后可以注释掉
    print("=" * 30)

    answer = ask(
    p,
    system=(
        "你是一个只根据【参考资料】回答的助手。"
        "如果参考资料不足以回答，只输出这一句：资料中没有相关信息。"
        "不要解释判断过程，不要复述任何要求。"
    ),
)
    print(answer)


if __name__ == "__main__":
    main()    

