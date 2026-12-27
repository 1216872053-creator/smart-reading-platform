import json
from dotenv import dotenv_values
import requests


API_URL = "https://api.deepseek.com/chat/completions"

def load_key():
    key = dotenv_values(".env", interpolate=False).get("DEEPSEEK_API_KEY")
    if not key or not key.strip():
        raise RuntimeError("未配置 DeepSeek API 密钥")
    return key.strip()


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
    return None


def parse_stream(lines):
    """读取 DeepSeek 的 data 行。只输出正文，保留空格和换行。"""
    has_text = False
    for line in lines:
        if not line.startswith("data:"):
            continue
        text = line.removeprefix("data:").strip()
        if not text:
            continue
        if text == "[DONE]":
            if not has_text:
                raise ValueError("没有收到正文")
            return
        data = json.loads(text)
        if "error" in data:
            raise ValueError("模型返回错误")
        choices = data["choices"]
        if choices == []:  # 仅含用量统计的事件
            continue
        choice = choices[0]
        if choice.get("finish_reason") not in (None, "stop"):
            raise ValueError("生成提前终止")
        content = choice["delta"].get("content")
        if content is None or content == "":
            continue
        if not isinstance(content, str):
            raise ValueError("正文格式异常")
        has_text = has_text or bool(content.strip())
        yield content
    raise ValueError("缺少结束标志")


def chat_stream(messages):
    headers = {
        "Authorization": "Bearer " + load_key(),
        "Content-Type": "application/json",
    }
    body = {"model": "deepseek-flash", "messages": messages, "stream": True}
    with requests.post(API_URL, headers=headers, json=body, timeout=(10, 60),
                       stream=True, allow_redirects=False) as r:
        r.raise_for_status()
        if r.status_code != 200:
            raise ValueError("上游响应状态异常")
        r.encoding = "utf-8"
        yield from parse_stream(r.iter_lines(decode_unicode=True, chunk_size=1))
