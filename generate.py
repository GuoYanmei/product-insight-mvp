# api/generate.py
import os
import json
from http import HTTPStatus
import dashscope
from dashscope import Generation

# 从环境变量读取 DashScope API Key
dashscope.api_key = os.environ.get("DASHSCOPE_API_KEY")

PROMPT_TEMPLATE = """
你是一位资深产品策略顾问。请基于以下产品名称，直接输出三部分内容：

✅ 使用场景
列出3个具体、生动的使用场景。每个场景需包含：人物身份 + 时间/地点 + 行为/困境。
示例：深夜加班的程序员，凌晨1点想喝热水但怕烫。

💡 用户需求与痛点
为每个场景写出：
- 隐性需求（用第一人称引号表达，如“我需要被照顾”）
- 表层痛点（具体问题，如“水太烫不敢喝”）

🌟 营销卖点
分三类，每类2条：
- 功能型：解决什么实际问题？
- 情感型：带来什么感受或关系价值？
- 社交型：如何彰显身份或引发分享？
最后提供1条广告语（≤15字，有温度）。

产品：{product}

要求：直接输出内容，不要解释。用 • 列出条目。
"""

def handler(event, context):
    # 解析请求
    try:
        body = json.loads(event.get("body", "{}"))
        product = body.get("product_name", "").strip()
    except Exception:
        return {
            "statusCode": HTTPStatus.BAD_REQUEST,
            "headers": get_cors_headers(),
            "body": json.dumps({"error": "无效的请求格式"})
        }
    
    if not product:
        return {
            "statusCode": HTTPStatus.BAD_REQUEST,
            "headers": get_cors_headers(),
            "body": json.dumps({"error": "产品名称不能为空"})
        }

    # 调用 Qwen
    try:
        prompt = PROMPT_TEMPLATE.format(product=product)
        response = Generation.call(
            model="qwen-max",
            prompt=prompt,
            max_tokens=1200,
            temperature=0.7,
            top_p=0.9
        )
        
        if response.status_code != HTTPStatus.OK:
            return {
                "statusCode": HTTPStatus.INTERNAL_SERVER_ERROR,
                "headers": get_cors_headers(),
                "body": json.dumps({"error": f"模型调用失败: {response.code}"})
            }
        
        result_text = response.output.text.strip()
        
        return {
            "statusCode": HTTPStatus.OK,
            "headers": get_cors_headers(),
            "body": json.dumps({"result": result_text}, ensure_ascii=False)
        }
    
    except Exception as e:
        return {
            "statusCode": HTTPStatus.INTERNAL_SERVER_ERROR,
            "headers": get_cors_headers(),
            "body": json.dumps({"error": str(e)})
        }

def get_cors_headers():
    return {
        "Content-Type": "application/json",
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type"
    }

# Vercel 入口函数
def generate(req, res):
    if req.method == "OPTIONS":
        return {"statusCode": 200, "headers": get_cors_headers()}
    elif req.method == "POST":
        return handler(req, None)
    else:
        return {
            "statusCode": 405,
            "headers": get_cors_headers(),
            "body": json.dumps({"error": "Method not allowed"})
        }
