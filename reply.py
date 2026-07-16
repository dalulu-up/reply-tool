#!/usr/bin/env python3
"""
reply - 一键回消息工具
用法：直接运行，先复制聊天上下文，再跑这个脚本
"""

import subprocess
import sys
import os
import json
import urllib.request
import urllib.error

API_KEY_FILE = os.path.expanduser("~/.reply_api_key")
STYLE_FILE = os.path.expanduser("~/.reply_style.txt")


def get_api_key():
    key = os.environ.get("ANTHROPIC_API_KEY")
    if key:
        return key
    if os.path.exists(API_KEY_FILE):
        with open(API_KEY_FILE) as f:
            return f.read().strip()
    print("首次使用，需要设置 Claude API Key")
    print("获取地址：https://console.anthropic.com/")
    key = input("请粘贴你的 API Key：").strip()
    if key:
        with open(API_KEY_FILE, "w") as f:
            f.write(key)
        print("已保存，下次不用再填\n")
    return key


def get_clipboard():
    result = subprocess.run(["pbpaste"], capture_output=True, text=True)
    return result.stdout.strip()


def set_clipboard(text):
    subprocess.run(["pbcopy"], input=text, text=True)


def get_style():
    if os.path.exists(STYLE_FILE):
        with open(STYLE_FILE) as f:
            return f.read().strip()
    return ""


def save_style(style):
    with open(STYLE_FILE, "w") as f:
        f.write(style)


def call_claude(api_key, context, intent, style):
    style_block = f"\n\n我的回复风格：{style}" if style else ""

    system_prompt = f"""你是一个帮助用户回消息的助手。用户有拖延回消息的困难（ADHD倾向），需要你快速生成3条候选回复。

要求：
- 每条回复单独一行，前面加序号 1. 2. 3.
- 语气自然，像真人发的，不要太正式
- 长度适中，不超过100字
- 根据上下文判断是中文还是英文回复{style_block}"""

    intent_block = f"\n\n我想表达的意思：{intent}" if intent else ""

    user_prompt = f"""聊天上下文（这是我需要回复的对话）：

{context}{intent_block}

请给我3条候选回复："""

    payload = json.dumps({
        "model": "claude-haiku-4-5-20251001",
        "max_tokens": 500,
        "system": system_prompt,
        "messages": [{"role": "user", "content": user_prompt}]
    }).encode()

    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=payload,
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        }
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read())
            return data["content"][0]["text"]
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        print(f"API 错误 {e.code}：{body}")
        return None
    except Exception as e:
        print(f"请求失败：{e}")
        return None


def parse_replies(text):
    lines = text.strip().split("\n")
    replies = []
    for line in lines:
        line = line.strip()
        if line and (line[0].isdigit() or line.startswith("-")):
            # 去掉序号前缀
            for prefix in ["1. ", "2. ", "3. ", "1、", "2、", "3、", "- "]:
                if line.startswith(prefix):
                    line = line[len(prefix):]
                    break
            if line:
                replies.append(line)
    return replies if replies else [text]


def main():
    print("=" * 50)
    print("  reply - 一键回消息")
    print("=" * 50)

    api_key = get_api_key()
    if not api_key:
        print("没有 API Key，退出")
        sys.exit(1)

    # 读剪贴板
    context = get_clipboard()
    if not context:
        print("\n剪贴板是空的！")
        print("请先在聊天窗口选中对话内容，Cmd+C 复制，再重新运行")
        sys.exit(1)

    print(f"\n读到上下文（{len(context)} 字）：")
    preview = context[:200] + "..." if len(context) > 200 else context
    print(f"  {preview}\n")

    # 可选：说出想表达什么
    print("想表达什么意思？（直接回车=让AI自动判断）")
    intent = input("> ").strip()

    print("\n生成中...\n")
    result = call_claude(api_key, context, intent, get_style())

    if not result:
        print("生成失败，请检查网络或 API Key")
        sys.exit(1)

    replies = parse_replies(result)

    print("候选回复：")
    print("-" * 40)
    for i, r in enumerate(replies, 1):
        print(f"{i}. {r}")
    print("-" * 40)

    print("\n选哪条？（输入 1/2/3，回车确认；输入 0 退出；输入 s 设置风格）")
    choice = input("> ").strip()

    if choice == "0" or not choice:
        print("已退出")
        return

    if choice == "s":
        print("描述你的回复风格（例如：简短直接、喜欢用表情、偏正式）：")
        style = input("> ").strip()
        if style:
            save_style(style)
            print(f"风格已保存：{style}")
        return

    try:
        idx = int(choice) - 1
        if 0 <= idx < len(replies):
            chosen = replies[idx]
            set_clipboard(chosen)
            print(f"\n已复制到剪贴板：\n  {chosen}")
            print("\n直接 Cmd+V 粘贴就行")
        else:
            print("超出范围")
    except ValueError:
        print("直接复制你输入的内容到剪贴板")
        set_clipboard(choice)


if __name__ == "__main__":
    main()
