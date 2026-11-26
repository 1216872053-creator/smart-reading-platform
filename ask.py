import sys
import requests

API_URL = "https://api.deepseek.com/chat/completions"


def load_key():
    try:
        with open(".env", "r", encoding="utf-8") as f:
            data = f.readline()
            key = data.split("=")[1].strip()
            if not key:
                print("key 是空的，检查 .env")
                sys.exit()
            return key          # ← 这一行必须有
    except FileNotFoundError:
        print(".env 文件不存在")
        sys.exit()
    
    


def ask(question):
    
    headers = {
        "Authorization": "Bearer " + load_key(),
        "Content-Type": "application/json",
    }

    body = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "user", "content": question}
        ],
        
    }

    r = requests.post(API_URL, headers=headers, json=body, timeout=30)

    data = r.json()
    return data["choices"][0]["message"]["content"]


def main():
    if len(sys.argv) < 2:            # 没传参数
        print("用法：python ask.py \"你的问题\"")
        sys.exit(1)
    question = sys.argv[1]
    print(ask(question))

main()