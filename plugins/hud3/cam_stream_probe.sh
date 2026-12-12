#!/bin/sh
# 只读取证：找 ICAS3 上的环视相机流（为"随时出画面"找数据源）
# 用法：在车机 root shell：sh cam_stream_probe.sh
OUT=/data/local/hud/cam-$(date +%Y%m%d-%H%M%S).log
{
echo "== 0. 工具与设备 =="
for b in tcpdump ss netstat v4l2-ctl gst-launch-1.0 ffmpeg; do printf "%s: " $b; command -v $b || echo 无; done
ls -l /dev/video* /dev/dri/* /dev/mali* 2>&1 | head
echo "== 1. UDP 监听（相机/SOMEIP/视频端口） =="
cat /proc/net/udp | awk 'NR>1{print $2}' | sort -u | head -40
echo "== 2. TCP 监听 =="
cat /proc/net/tcp | awk 'NR>1{print $2}' | sort -u | head -40
echo "== 3. 进程打开的 socket（筛 camera/avm/pano/video/rtp/stream） =="
for p in /proc/[0-9]*; do
  n=$(cat $p/comm 2>/dev/null) || continue
  case "$n" in *cam*|*pano*|*avm*|*video*|*rtp*|*stream*|*surround*|*park*) echo "$n $(basename $p)";; esac
done
echo "== 4. SOME/IP 服务发现（若 tcpdump 在，抓 6 秒） =="
if command -v tcpdump >/dev/null; then
  tcpdump -i eth0.3 -n -c 200 -q udp port 30490 2>&1 | head -40
else
  echo "无 tcpdump，跳过"
fi
echo "== 5. VLAN3 上出现的地址（相机模块 IP 线索） =="
cat /proc/net/arp
echo "== 6. 复制的 dmesg 相机/解串器关键词 =="
dmesg 2>/dev/null | grep -iE "camera|max9|ds9|serdes|mipi|csi|gmsl|fpd" | tail -20
} 2>&1 | tee "$OUT"
echo "已存 $OUT"
