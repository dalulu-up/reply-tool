#!/bin/bash
# Reply Service - 任意 APP 按快捷键触发的核心逻辑

export PATH="/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:$HOME/Library/Python/3.9/bin:$HOME/bin"

R1_FILE="/tmp/reply_r1.txt"
R2_FILE="/tmp/reply_r2.txt"
R3_FILE="/tmp/reply_r3.txt"
CONTEXT_FILE="/tmp/reply_context.txt"
RESULT_FILE="/tmp/reply_results.txt"
SCRIPT="$HOME/reply-tool/reply_mlx.py"

# 清理上次残留
rm -f "$R1_FILE" "$R2_FILE" "$R3_FILE" "$RESULT_FILE"

# 保存当前剪贴板内容
OLD_CLIP=$(pbpaste)

# 模拟 Cmd+C 复制选中文字
osascript -e 'tell application "System Events" to keystroke "c" using command down'
sleep 0.25

# 读取选中的内容
CONTEXT=$(pbpaste)

# 没有选中内容
if [ -z "$CONTEXT" ] || [ "$CONTEXT" = "$OLD_CLIP" ]; then
    osascript -e 'display alert "没有选中内容" message "请先在聊天窗口选中对话文字，再按快捷键" as warning'
    exit 0
fi

# 写入上下文临时文件
printf '%s' "$CONTEXT" > "$CONTEXT_FILE"


# 调用本地模型
python3 "$SCRIPT" 2>/tmp/reply_error.log

# 检查是否成功
if [ ! -f "$RESULT_FILE" ]; then
    ERR=$(cat /tmp/reply_error.log 2>/dev/null | tail -3)
    osascript -e "display alert \"生成失败\" message \"$ERR\""
    exit 0
fi

RESULT=$(cat "$RESULT_FILE")

if echo "$RESULT" | grep -q "^ERROR:"; then
    MSG=$(echo "$RESULT" | sed 's/ERROR: //')
    osascript -e "display alert \"失败\" message \"$MSG\""
    exit 0
fi

# 三条回复由 Python 直接写入 /tmp/reply_r1~3.txt
# 如果缺失则用第一条兜底
[ ! -s "$R2_FILE" ] && cp "$R1_FILE" "$R2_FILE"
[ ! -s "$R3_FILE" ] && cp "$R1_FILE" "$R3_FILE"

# 用 AppleScript 显示选择框（回复文本从文件读，避免引号污染）
CHOSEN=$(osascript << 'APPLESCRIPT'
set r1 to do shell script "cat /tmp/reply_r1.txt"
set r2 to do shell script "cat /tmp/reply_r2.txt"
set r3 to do shell script "cat /tmp/reply_r3.txt"
set opts to {r1, r2, r3}
set ch to choose from list opts ¬
    with title "Reply - 选一条" ¬
    with prompt "选好后自动粘贴到输入框：" ¬
    default items {r1} ¬
    without multiple selections allowed and empty selection allowed
if ch is false then return ""
return item 1 of ch
APPLESCRIPT
)

# 用户选了一条就粘贴
if [ -n "$CHOSEN" ]; then
    printf '%s' "$CHOSEN" | pbcopy
    sleep 0.15
    osascript -e 'tell application "System Events" to keystroke "v" using command down'
fi

# 清理
rm -f "$R1_FILE" "$R2_FILE" "$R3_FILE" "$CONTEXT_FILE" "$RESULT_FILE"
