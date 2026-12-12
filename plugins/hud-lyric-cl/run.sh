#!/bin/sh
PLUGIN_DIR=$(cd "$(dirname "$0")" && pwd)
STATE=/data/idboss/state
LOG=$STATE/hud-lyric-cl.log
mkdir -p "$STATE"
pkill -f "lyric_core.py --src cl" 2>/dev/null
sleep 1
cd "$PLUGIN_DIR" || exit 1
nohup python3 lyric_core.py --src cl >>"$LOG" 2>&1 &
echo $! > "$STATE/hud-lyric-cl.pid"
echo "hud-lyric-cl 已起，日志 $LOG"
