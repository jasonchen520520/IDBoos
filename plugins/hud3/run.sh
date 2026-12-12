#!/bin/sh
# 插件启动脚本：hudd 服务 + 转向灯监听
PLUGIN_DIR=$(cd "$(dirname "$0")" && pwd)
STATE=/data/idboss/state
LOG=$STATE/hud3.log
mkdir -p "$STATE"

pkill -f "hudd.py" 2>/dev/null
pkill -f "trigger_blind.sh" 2>/dev/null
sleep 1

cd "$PLUGIN_DIR" || exit 1
nohup python3 hudd.py serve 8100 >>"$LOG" 2>&1 &
echo $! > "$STATE/hud3.pid"
sleep 1

# 转向灯监听（取源不通就先不管，不影响歌词/红绿灯）
nohup sh trigger_blind.sh auto >>"$LOG" 2>&1 &
echo $! > "$STATE/hud3_blind.pid"

echo "hudd 8100 已起，日志 $LOG"
