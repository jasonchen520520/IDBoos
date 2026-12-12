#!/bin/sh
# 转向灯 -> 盲区窗（车机端）
# 用法： ./trigger_blind.sh [auto|manual|can|viwi]
#   auto   = 依次试 manual -> viwi -> can
#   manual = 读 /dev/shm/turnlight（本地模拟/手机/按钮写进去的）
#   can    = candump 抓转向灯帧（要先用一次 candump 确认 CAN ID）
#   viwi   = 问 VIWI 信号服务
#
# 触发规则：转向灯亮 -> 推 /blind（ttl=8s，自己会消失）；灯灭 -> 立刻 /off 里的 blind。
# 只发盲区，不动歌词和红绿灯（hudd 是分开字段）。

HUDD=${HUDD:-127.0.0.1:8100}
SRC=${1:-auto}
TURN_FILE=${TURN_FILE:-/dev/shm/turnlight}
LAST=""

post() { curl -s -m 1 -X POST "http://$HUDD$1" -d "$2" >/dev/null 2>&1; }

read_src() {
  case "$SRC" in
    manual) [ -f "$TURN_FILE" ] && cat "$TURN_FILE" ;;
    can)    timeout 1 candump -n 1 can0 2>/dev/null | grep -o "left\|right" ;;
    viwi)   curl -s -m 1 "http://127.0.0.1:49666/viwi/turn" 2>/dev/null | grep -o "left\|right\|none" ;;
    auto)
      if [ -f "$TURN_FILE" ]; then cat "$TURN_FILE";
      else timeout 1 candump -n 1 can0 2>/dev/null | grep -o "left\|right"; fi ;;
  esac
}

echo "trigger_blind 起：src=$SRC  hud=$HUDD"
while :; do
  CUR=$(read_src | head -1)
  case "$CUR" in left|right)
      if [ "$CUR" != "$LAST" ]; then
        post /blind "{\"side\":\"$CUR\",\"dist\":0.8,\"ttl\":8}"
        echo "$(date '+%H:%M:%S') $CUR -> HUD"
        LAST="$CUR"
      fi ;;
    *)
      if [ "$LAST" != "" ]; then
        post /blind '{"ttl":0}'
        echo "$(date '+%H:%M:%S') off"
        LAST=""
      fi ;;
  esac
  sleep 0.2
done
