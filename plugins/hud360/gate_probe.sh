#!/bin/sh
# 只读取证：找出"360 打不开"的门限到底在谁身上
# 车机 root shell 跑：sh gate_probe.sh
OUT=/data/local/hud/gate-$(date +%Y%m%d-%H%M%S).log
{
echo "== A. HMI jar 里的泊车/相机类名 =="
for j in /vw/hmi/jar/*.jar /lge/hmi/jar/*.jar; do
  echo "-- $j"
  unzip -l "$j" 2>/dev/null | grep -iE "park|rvc|camera|areaview|surround|pano|360|avm" | head -40
done

echo "== B. carifservice 二进制里的相关字符串 =="
strings /lge/app_ro/carif/carifservice 2>/dev/null | grep -iE "park|cam|rvc|speed|velocity|blink|gear" | head -40
strings /lge/app_ro/carif/carservice_app 2>/dev/null | grep -iE "park|cam|rvc|speed|velocity|blink|gear" | head -40

echo "== C. carif 暴露的车况端点（试几个常见根） =="
for u in "http://[::1]:80/car/drivingstates/" "http://127.0.0.1:49666/car/drivingstates/" "http://[::1]:49666/" "http://[::1]:80/"; do
  echo "-- $u"; curl -s --max-time 4 "$u" | head -c 600; echo
done

echo "== D. 谁在听 80 / 49666 / 相机相关端口 =="
cat /proc/net/tcp | awk 'NR>1{split($2,a,":");print strtonum("0x" a[2])}' 2>/dev/null | sort -un | head -30
cat /proc/net/udp | awk 'NR>1{print $2,$4}' | head -30

echo "== E. HMI 进程加载的泊车相关 so/jar =="
ls -l /proc/2924/map_files 2>/dev/null | grep -iE "park|cam|rvc" | head -10
cat /proc/2924/maps 2>/dev/null | grep -iE "park|cam|rvc" | head -10
} 2>&1 | tee "$OUT"
echo "已存 $OUT"
