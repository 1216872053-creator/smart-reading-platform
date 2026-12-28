def build_history(turns, limit=5):
    messages = []
    recent = turns[-limit:]

    for turn in recent:
        messages.append({
            "role": "user",
            "content": turn["question"]
        })

        messages.append({
            "role": "assistant",
            "content": turn["answer"]
        })

    return messages

if __name__ == "__main__":
    turns = [
        {"question": "你好", "answer": "你好呀"},
        {"question": "我叫小明", "answer": "很高兴认识你"},
        {"question": "我喜欢Python", "answer": "很不错"}
    ]

    result = build_history(turns, limit=2)

    for message in result:
        print(message)