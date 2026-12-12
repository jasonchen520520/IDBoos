#!/bin/sh
# 只读取证：把车机 VIWI 服务树拉一遍，验证转向灯/相机/媒体歌词是否在树上。
# 用法：sh viwi_probe.sh   （在车机 root shell 里跑，不写任何东西）
OUT=/data/local/hud/viwi-$(date +%Y%m%d-%H%M%S).log
{
echo "== 1. 监听端口 =="
netstat -tlnp 2>/dev/null | grep -i listen
echo "== 2. 寄存器根（::1:80 / 127.0.0.1:80） =="
curl -s --max-time 5 "http://[::1]:80/" | head -c 4000; echo
curl -s --max-time 5 "http://127.0.0.1:80/" | head -c 4000; echo
echo "== 3. 车辆状态（转向灯/挡位/车速） =="
for p in 80 49600; do
 echo "-- port $p"
 curl -s --max-time 5 "http://127.0.0.1:$p/car/drivingstates/" | head -c 2000; echo
 curl -s --max-time 5 "http://127.0.0.1:$p/car/gearboxes/" | head -c 1000; echo
done
echo "== 4. 相机/全景资源 =="
for p in 80 49600 49712 49715 49666 49533; do
 echo "-- port $p root"
 curl -s --max-time 3 "http://127.0.0.1:$p/" | head -c 800; echo
done
echo "== 5. 媒体播放项（歌词来源） =="
curl -s --max-time 5 "http://[::1]:49533/smartphoneintegration/playbackItems/" | head -c 3000; echo
echo "== 6. displaymanagement 面清单 =="
curl -s --max-time 5 "http://[::1]:49600/displaymanagement/renderingSurfaces" | head -c 3000; echo
} 2>&1 | tee "$OUT"
echo "已存 $OUT"
