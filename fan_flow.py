#!/usr/bin/env python3
"""
粉丝流程模式：读对话上下文，判断步骤，输出对应固定话术
"""
import os
import json
import urllib.request
import urllib.error

CONTEXT_FILE = "/tmp/reply_context.txt"
RESULT_FILE = "/tmp/reply_r1.txt"

OMLX_URL = "http://127.0.0.1:8000/v1/chat/completions"
OMLX_KEY = "Dalulu912"
MODEL = "Qwen3.5-9B-MLX-4bit"

BASE = os.path.expanduser("~/reply-tool")
STAGES = {
    "1": open(f"{BASE}/fan_stage1.txt").read().strip(),
    "2": open(f"{BASE}/fan_stage2.txt").read().strip(),
    "3": open(f"{BASE}/fan_stage3.txt").read().strip(),
}


def detect_stage(context):
    prompt = f"""你是助手，帮我判断下面这段微信对话走到了哪一步。

步骤定义：
- 步骤1：对方刚加好友还没说话，或只是打了招呼/问你是谁/说从哪里来关注的
- 步骤2：对方回复了我的问候，聊了一些内容，但还没有被邀请进社群
- 步骤3：对方对社群感兴趣，说了"好"/"好的"/"可以"/"想进"等同意的话

对话内容：
{context}

只输出数字 1、2 或 3，不要说任何其他内容。/no_think"""

    payload = json.dumps({
        "model": MODEL,
        "max_tokens": 10,
        "temperature": 0.1,
        "chat_template_kwargs": {"enable_thinking": False},
        "messages": [{"role": "user", "content": prompt}]
    }).encode()

    req = urllib.request.Request(
        OMLX_URL, data=payload,
        headers={"Authorization": f"Bearer {OMLX_KEY}", "Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read())
    text = data["choices"][0]["message"]["content"].strip()
    if "</think>" in text:
        text = text.split("</think>")[-1].strip()
    for c in ["1", "2", "3"]:
        if c in text:
            return c
    return "1"


def main():
    if not os.path.exists(CONTEXT_FILE):
        open(RESULT_FILE, "w").write("ERROR: 没有上下文")
        return

    context = open(CONTEXT_FILE).read().strip()
    if not context:
        open(RESULT_FILE, "w").write("ERROR: 上下文为空")
        return

    try:
        stage = detect_stage(context)
    except Exception as e:
        open(RESULT_FILE, "w").write(f"ERROR: {e}")
        return

    message = STAGES.get(stage, STAGES["1"])
    open(RESULT_FILE, "w").write(message)
    # 同时写 r2 r3 为空，避免残留
    open("/tmp/reply_r2.txt", "w").write("")
    open("/tmp/reply_r3.txt", "w").write("")


if __name__ == "__main__":
    main()
