import json
from core.rag import search_kb
from core.resources import load_docs,get_model,get_collection
from datetime import datetime
from zoneinfo import ZoneInfo

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": "对两个数字做加减乘除。",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "number"},
                    "b":{"type": "number"},
                    "operator": {"type": "string", "enum": ["add", "subtract", "multiply", "divide"]},
                },
                "required": ["a", "b", "operator"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_kb",
            "description": "从本地知识库查找与问题相关的资料和来源",
            "parameters": {
                            "type": "object",
                            "properties": {
                                "question": {"type": "string"},
                            },
                            "required": ["question"],
                        },
        }
    },
     {
            "type": "function",
            "function": {
                "name": "get_time",
                "description": "获取当前上海时间",
                "parameters": {
                        "type": "object",
                        "properties": {},
                        "required": [],
                    },
                            },
            },

]

def calculator(a, b, operator):
    if type(a) not in (int, float):
        raise ValueError("a 必须是数字")
    if type(b) not in (int, float):
        raise ValueError("b 必须是数字")
    if operator == "add":
        return a + b
    elif operator == "subtract":
        return a - b
    elif operator == "multiply":
        return a * b
    elif operator == "divide":
        if b == 0:
            raise ValueError("不能除以 0")
        return a / b
    raise ValueError("不支持的运算")

def run_tool_call(tool_call, *, search=None):
    function = tool_call["function"]
    args = json.loads(function["arguments"])
    if function["name"] == "calculator":
        result = calculator(**args)
    elif function["name"] == "search_kb":
        result = (search_kb_tool if search is None else search)(**args)
    elif function["name"] == "get_time":
        result = get_time(**args)
    else:
        raise ValueError("未知工具")


    return {
        "role": "tool",
        "tool_call_id": tool_call["id"],
        "content": json.dumps(result, ensure_ascii=False),
    }

def search_kb_tool(question):
    if not isinstance(question,str):
        raise ValueError("输入的不是字符串")
    if  question.strip() == "":
        raise ValueError("输入为空")
    docs = load_docs()
    model = get_model()
    collection = get_collection()
    return search_kb(question,docs,model,collection)

def get_time():     #获取上海时间
    now = datetime.now(ZoneInfo("Asia/Shanghai"))
    return now.isoformat(timespec="seconds")
