import sys
from core.llm import chat, chat_stream


SYSTEM = "你是一个只根据【参考资料】回答的助手。用中文回答，专有名词保留英文原文。如果参考资料不足以回答，只输出这一句：资料中没有相关信息。"


def messages_for(prompt, system):
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": prompt},
    ]


def ask_stream(prompt, system=SYSTEM):
    yield from chat_stream(messages_for(prompt, system))


def ask(prompt, system=SYSTEM):
    reply = chat(messages_for(prompt, system))
    if not reply :
        return None
    else:
        return reply["content"]


def main():
    if len(sys.argv) < 2:            # 没传参数
        print("用法：python ask.py \"你的问题\"")
        sys.exit(1)
    question = sys.argv[1]

    answer = ask(question)
    if answer:
        print(answer)


if __name__ == "__main__":
    main()
