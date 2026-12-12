#!/bin/sh
# CarLife 清晰度线索只读探测（不改任何东西）
# 车机 root shell：sh probe.sh
OUT=/data/local/carlife-res/probe-$(date +%Y%m%d-%H%M%S).log
mkdir -p /data/local/carlife-res
{
echo "== 1. 服务单元 =="
for u in /lib/systemd/system/carlife* /etc/systemd/system/carlife*; do [ -f "$u" ] && { echo "-- $u"; cat "$u"; }; done
systemctl list-units 2>/dev/null | grep -i carlife

echo "== 2. ep-setup.sh 全文 =="
cat /lge/app_rw/smartlink/carlife/ep-setup.sh 2>/dev/null

echo "== 3. smartlink/etc 目录 =="
ls -l /lge/app_rw/smartlink/etc/ 2>/dev/null
for f in /lge/app_rw/smartlink/etc/*; do [ -f "$f" ] && { echo "-- $f"; head -c 1500 "$f"; echo; }; done

echo "== 4. 二进制里的分辨率字符串 =="
strings /lge/app_rw/smartlink/carlife/carlife 2>/dev/null | grep -iE "resolution|width|height|[0-9]{3,4}x[0-9]{3,4}|1920|1280|1024|800|720|480|600" | sort -u | head -60

echo "== 5. 运行中进程与环变量 =="
P=$(pidof carlife 2>/dev/null | cut -d" " -f1)
echo "pid=$P"
[ -n "$P" ] && tr "\000" "\n" < /proc/$P/environ 2>/dev/null | grep -iE "resol|width|height|display|surface"

echo "== 6. weston 配置与输出 =="
cat /usr/lib/weston.ini 2>/dev/null | head -40
ls /run/platform/weston 2>/dev/null

echo "== 7. 显示面尺寸（CarLife 出图时看哪个面在变） =="
curl -s -m 3 "http://[::1]:49600/displaymanagement/renderingSurfaces/"

echo "== 8. DLT 里的分辨率（连手机出图时跑才有值，等 6 秒） =="
if command -v dlt-receive >/dev/null; then
  timeout 6 dlt-receive -a -t - 2>/dev/null | grep -iE "resolution|carLife.*[0-9]{3,4}x[0-9]{3,4}" | head -30
else echo "无 dlt-receive"; fi
} 2>&1 | tee "$OUT"
echo "已存 $OUT"
