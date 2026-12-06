import json
import sys
from ask import ask
from core.rag import search_kb
from core.resources import get_model, get_collection

STOP = {"what","is","the","a","an","of","to","in","on","and","or",
        "for","with","that","this","it","as","by","be","are","was",
        "does","how","were","what's"}
def load_docs():
    with open("data/docs.json", encoding="utf-8") as f:
        return json.load(f)

#print(len(load_docs()))

def search(question,docs,top=3):    #检索函数-挑出最相关的3篇
    results = []
    for d in docs:
        text = (d["title"] + d["content"]).lower()
        score = 0
        if has_chinese(question):
        # 走原来的按字逻辑
            for ch in question:
                if ch in text:
                    score += 1
        else:
            # 走新的按词逻辑
            for w in question.lower().split():
                if w in STOP:
                    continue
                if w in text:
                    score += 1
        results.append((score,d))   #存成(分数,文档)
    results.sort(key=lambda x: x[0], reverse=True)  #排序
    top_items = results[:top]   #取前三个

    hits = []
    for item in top_items:
        hits.append(item[1])       # 取元组的第 1 个元素（后面那个）
    return hits

def has_chinese(question):
    for ch in question:
        if '\u4e00' <= ch <= '\u9fff':
            return True
    return False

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
def answer_question(question):
    hits = search_kb(question, load_docs(), get_model(), get_collection())
    p = build_prompt(question, hits)
    return ask(p), hits
def main():
    if len(sys.argv) > 1:
        question = sys.argv[1]
    else:
        question = "向量数据库是什么"

    answer, hits = answer_question(question)
    print("=" * 30)
    print(answer)
    print("-" * 30)
    for d in hits:
        print("·", d["title"])

if __name__ == "__main__":
    main()    

