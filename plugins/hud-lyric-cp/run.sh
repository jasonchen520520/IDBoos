#!/bin/sh
PLUGIN_DIR=$(cd "$(dirname "$0")" && pwd)
STATE=/data/idboss/state
LOG=$STATE/hud-lyric-cp.log
mkdir -p "$STATE"
pkill -f "lyric_core.py --src cp" 2>/dev/null
sleep 1
cd "$PLUGIN_DIR" || exit 1
nohup python3 lyric_core.py --src cp >>"$LOG" 2>&1 &
echo $! > "$STATE/hud-lyric-cp.pid"
echo "hud-lyric-cp 已起，日志 $LOG"
