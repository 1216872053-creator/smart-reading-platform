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

def chat(messages, tools=None):
    headers = {
        "Authorization" : "Bearer " + load_key(),
        "Content-Type"  :  "application/json" ,
    }
    body = {
        "model": "deepseek-flash",
        "messages": messages ,
                    #规则写进system,资料写进user
    }
    if tools:
        body["tools"] = tools
        body["thinking"] = {"type": "disabled"}
    try:
        r = requests.post(API_URL, headers=headers, json=body, timeout=30)
    except requests.exceptions.RequestException:
        print("网络请求失败，检查网络或代理")  #网络检查
        return None


    if r.status_code == 200:    #请求成功
        data = r.json()
        return data["choices"][0]["message"]

    if r.status_code == 401:     #key错误处理
        print("认证失败（401），检查 .env 里的 key")
        return None

    print(f"请求失败：{r.status_code}")   #路径出错
    print(r.text[:300])
    return None
