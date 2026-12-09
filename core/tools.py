import json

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

def run_tool_call(tool_call):
    function = tool_call["function"]
    if function["name"] != "calculator":
        raise ValueError("未知工具")

    args = json.loads(function["arguments"])
    result = calculator(**args)

    return {
        "role": "tool",
        "tool_call_id": tool_call["id"],
        "content": str(result),
    }
