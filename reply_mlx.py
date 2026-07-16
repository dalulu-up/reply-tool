#!/usr/bin/env python3
"""
本地回消息引擎 - 调用 oMLX 本地服务器（127.0.0.1:8000）
读 /tmp/reply_context.txt，写 /tmp/reply_r1~3.txt 和 /tmp/reply_results.txt
"""
import os
import json
import urllib.request
import urllib.error

CONTEXT_FILE = "/tmp/reply_context.txt"
RESULT_FILE = "/tmp/reply_results.txt"
STYLE_FILE = os.path.expanduser("~/.reply_style.txt")

OMLX_URL = "http://127.0.0.1:8000/v1/chat/completions"
OMLX_KEY = "Dalulu912"
MODEL = "Qwen3.5-9B-MLX-4bit"


def get_style():
    if os.path.exists(STYLE_FILE):
        with open(STYLE_FILE) as f:
            return f.read().strip()
    return ""


def write_error(msg):
    with open(RESULT_FILE, "w") as f:
        f.write(f"ERROR: {msg}")


def generate_replies(context):
    style = get_style()
    style_block = f"\n我的回复风格：{style}" if style else ""

    prompt = f"""帮我回消息。以下是聊天上下文，最后一条是对方发给我的、我需要回复的：

{context}

给3条候选回复，格式严格为：回复1|||回复2|||回复3（三条竖线分隔，不要序号、不要解释、不要其他内容）。
要求：语气自然真实像真人发的，每条不超过80字，根据上下文语言决定用中文还是英文。{style_block}/no_think"""

    payload = json.dumps({
        "model": MODEL,
        "max_tokens": 400,
        "temperature": 0.8,
        "chat_template_kwargs": {"enable_thinking": False},
        "messages": [{"role": "user", "content": prompt}]
    }).encode()

    req = urllib.request.Request(
        OMLX_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {OMLX_KEY}",
            "Content-Type": "application/json"
        }
    )

    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read())
    text = data["choices"][0]["message"]["content"].strip()

    # 去掉可能残留的思考标签
    if "</think>" in text:
        text = text.split("</think>")[-1].strip()

    if "|||" in text:
        parts = [p.strip() for p in text.split("|||") if p.strip()][:3]
    else:
        lines = [l.strip().lstrip("123.、-） )").strip() for l in text.split("\n")]
        parts = [l for l in lines if l][:3]

    if not parts:
        parts = ["（生成为空，请重试）"]
    while len(parts) < 3:
        parts.append(parts[-1])
    return parts


def main():
    if not os.path.exists(CONTEXT_FILE):
        write_error("没有读到上下文文件")
        return

    with open(CONTEXT_FILE) as f:
        context = f.read().strip()

    if not context:
        write_error("上下文为空")
        return

    try:
        replies = generate_replies(context)
    except urllib.error.URLError:
        write_error("oMLX 服务器没有运行，请先打开 oMLX 应用")
        return
    except Exception as e:
        write_error(f"生成失败：{e}")
        return

    with open(RESULT_FILE, "w") as f:
        f.write("\n|||SEP|||\n".join(replies))

    for i, r in enumerate(replies[:3], 1):
        with open(f"/tmp/reply_r{i}.txt", "w") as f:
            f.write(r.replace("\n", " ").strip())


if __name__ == "__main__":
    main()
