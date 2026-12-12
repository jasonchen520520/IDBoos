#!/bin/sh
# 改 CarLife 上报分辨率（带备份/自动回滚）。停车、P 挡时执行。
# 用法：sh set-res.sh 1280x720        （先探 probe.sh，再按结果选）
#       sh set-res.sh rollback        （等同于 rollback.sh）
W=$1
BK=/data/local/carlife-res/backup-$(date +%Y%m%d-%H%M%S)
if [ "$W" = "rollback" ]; then exec sh "$(dirname "$0")/rollback.sh"; fi
case "$W" in
  [0-9]*x[0-9]*) ;;
  *) echo "用法：sh set-res.sh 1280x720"; exit 1;;
esac
NEWW=${W%x*}; NEWH=${W#*x}
echo "目标分辨率：${NEWW}x${NEWH}"
mkdir -p "$BK"
echo "== 备份到 $BK =="
cp -a /lge/app_rw/smartlink/etc "$BK"/etc 2>/dev/null
cp -a /lge/app_rw/smartlink/carlife/ep-setup.sh "$BK"/ep-setup.sh 2>/dev/null
echo "$BK" > /data/local/carlife-res/last-backup

echo "== 找配置里的分辨率字段 =="
FILES=$(grep -rilE "resolution|width|height|[0-9]{3,4}x[0-9]{3,4}" /lge/app_rw/smartlink/etc /lge/app_rw/smartlink/carlife/ep-setup.sh 2>/dev/null)
echo "命中文件：$FILES"
[ -z "$FILES" ] && { echo "配置里没有分辨率字段，改不了——把 probe.sh 的日志发回来再定"; exit 2; }

for f in $FILES; do
  echo "-- 改 $f"
  cp -a "$f" "$BK/$(basename "$f").before" 2>/dev/null
  # 1) 形如 800x480 / 1024X600
  sed -i -E "s/[0-9]{3,4}[xX][0-9]{3,4}/${NEWW}x${NEWH}/g" "$f"
  # 2) 独立的 width= / height= 键
  sed -i -E "s/(width[^0-9]{0,6})[0-9]{3,4}/\1${NEWW}/gI" "$f"
  sed -i -E "s/(height[^0-9]{0,6})[0-9]{3,4}/\1${NEWH}/gI" "$f"
done

echo "== 重启 carlife =="
systemctl restart carlife 2>/dev/null || systemctl restart carlife.service 2>/dev/null || { killall carlife 2>/dev/null; sleep 2; }
sleep 5
P2=$(pidof carlife 2>/dev/null)
if [ -z "$P2" ]; then
  echo "!! carlife 没起来，自动回滚"
  sh "$(dirname "$0")/rollback.sh"
  exit 3
fi
echo "carlife 已在跑 pid=$P2"
echo "== 验证面尺寸 =="
curl -s -m 3 "http://[::1]:49600/displaymanagement/renderingSurfaces/" | head -c 2000
echo
echo "完成。连手机开 CarLife 看清晰度；不满意就 sh rollback.sh"
