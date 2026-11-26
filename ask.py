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
    #写headers,写要的body
    headers = {
        "Authorization" : "Bearer " + load_key(),
        "Content-Type"  :  "application/json" , 
    }
    body = {
        "model": "deepseek-flash",
        "messages":[{"role": "user", "content": question}
                    ],
    }
    try:
        r = requests.post(API_URL,headers=headers,json=body,timeout=30)
    except requests.exceptions.RequestException:
        print("网络请求失败，检查网络或代理")
        return None
    if r.status_code == 200:    
        data = r.json()
        return data["choices"][0]["message"]['content']
    if r.status_code == 401:
        print("认证错误(401),检查.env里的key")
        return None
    print(f"请求失败:{r.status_code}")
    print(r.text[:300])
    return None


def main():
    if len(sys.argv) < 2:            # 没传参数
        print("用法：python ask.py \"你的问题\"")
        sys.exit(1)
    question = sys.argv[1]

    answer = ask(question)
    if answer:
        print(answer)
    

main()