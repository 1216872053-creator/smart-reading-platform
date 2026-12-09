messages = [
    {"role": "system", "content": "用中文简短回答。"},
    {"role": "user", "content": "我最喜欢蓝色。"},
]

messages.append({"role": "assistant", "content": "记住了。"})
messages.append({"role": "user", "content": "我最喜欢什么颜色?"})

print([message["role"] for message in messages])
print(messages[-1]["content"])
