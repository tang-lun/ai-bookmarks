import json

from openai import APIStatusError, APIConnectionError, OpenAI

from app.config import settings

client = OpenAI(
    api_key=settings.deepseek_api_key,
    base_url=settings.deepseek_base_url,
    timeout=60.0,
    max_retries=1,
)

SYSTEM_PROMPT = """你是一个智能书签分类助手。用户给你一个网页链接、标题和可选的描述，
你需要做两件事：

1. 为这个书签生成 2-4 个标签（用中文，每个标签 2-5 个字）
2. 写一句话概括（不超过 30 个中文字）

标签要精准，不要泛泛的"网站""资源""工具"这种。

严格按照 JSON 格式输出，不要输出其他内容：
```json
{"tags": ["标签1", "标签2"], "summary": "一句话概括"}
```"""


def classify_bookmark(url: str, title: str, description: str = "") -> dict:
    """调用 AI 为书签打标签并生成摘要。返回 {"tags": [...], "summary": "..."}。"""
    user_message = f"网址：{url}\n标题：{title}"
    if description:
        user_message += f"\n描述：{description}"

    try:
        response = client.chat.completions.create(
            model=settings.ai_model,
            max_tokens=256,
            temperature=0.5,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
        )
    except APIConnectionError:
        raise ValueError("连接 AI 服务失败，请检查网络后重试")
    except APIStatusError as e:
        raise ValueError(f"AI 服务返回错误 (HTTP {e.status_code})")

    raw = response.choices[0].message.content.strip()

    # 提取 JSON
    import re
    match = re.search(r"\{[\s\S]*\}", raw)
    if match:
        raw = match.group(0)

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        # 死马当活马医
        data = json.loads(raw.replace("'", '"'))

    return {"tags": data.get("tags", []), "summary": data.get("summary", "")}
