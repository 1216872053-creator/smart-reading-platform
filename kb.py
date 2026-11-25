import json,os,datetime

DATA = os.path.join("data", "docs.json")

def load_docs():
    try:
        with open(DATA, "r", encoding="utf-8") as f:
            return json.load(f) #读
    except FileNotFoundError: #处理读不到
        return []

def save_docs(docs):
    os.makedirs(os.path.dirname(DATA), exist_ok=True)#目录创建
    with open(DATA, "w", encoding="utf-8") as f:
        json.dump(docs, f, ensure_ascii=False, indent=2) 
        #写 ensure_ascii=False和encoding="utf-8"要搭配使用 indent=2解决格式问题
        


def add_doc():
    while True:
        title = input("标题: ").strip()
        if not title:
            print("标题不能为空")
            continue
        text = input("正文: ").strip()
        if not text:
            print("正文不能为空")
            continue

        docs = load_docs()
        docs.append({
            "id": max((d["id"] for d in docs), default=0) + 1,
            #用到生成器表达式 + default
            "title": title,
            "content": text,
            "created": str(datetime.date.today()),
        })
        save_docs(docs)
        print(f"已保存：{title}")
        break
def search_docs():
    while True:
        keyword = input("关键词: ").strip()
        if not keyword:
            print("关键词不能为空")
            continue
        break

    kw = keyword.lower()
    docs = load_docs()
    results = []
    for d in docs:
        if kw in d["title"].lower() or kw in d["content"].lower():
            results.append(d)
    
    if len(results) == 0:
            print(f'没有找到包含"{keyword}"的文档')
            return
    count = 1
    for d in results:
        if count > 3:
            break
        summary = d["content"]
        if len(summary) > 50:
            summary = summary[:50] + "…"
        print(f"{count}. {d['title']} | {summary}")
        count += 1

    """for i, d in enumerate(results[:3], 1): #enumerate+切片
        print(f"{i}. {d['title']}") #一句话解决
    """

    rest = len(results) - 3
    if rest > 0:
        print(f"还有 {rest} 条未显示")

def main():
    while True:
        print("===== 我的知识库 =====")
        print("1. 添加文档")
        print("2. 搜索文档")
        print("3. 退出")
        choice = input("请选择：").strip()

        if choice == "1":
            add_doc()
        elif choice == "2":
            search_docs()
        elif choice == "3":
            print("再见")
            break
        else:
            print("请输入 1-3")

if __name__ == "__main__":
    main()
