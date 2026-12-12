#!/bin/sh
# 回滚到最近一次备份
BK=$(cat /data/local/carlife-res/last-backup 2>/dev/null)
[ -z "$BK" ] && { echo "没有备份记录"; exit 1; }
echo "回滚自 $BK"
[ -d "$BK/etc" ] && cp -a "$BK/etc/." /lge/app_rw/smartlink/etc/ 2>/dev/null
[ -f "$BK/ep-setup.sh" ] && cp -a "$BK/ep-setup.sh" /lge/app_rw/smartlink/carlife/ep-setup.sh 2>/dev/null
systemctl restart carlife 2>/dev/null || { killall carlife 2>/dev/null; sleep 2; }
sleep 4
echo "已回滚，carlife pid=$(pidof carlife 2>/dev/null)"
