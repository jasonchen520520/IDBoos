#!/bin/sh
# 360 打转向 → HUD 实时画面：只读探测（不改任何配置，只往 /tmp 写一份报告）
# 车机上跑： sh 360_capture_probe.sh
# 目的：回答三个问题 —— 1) 画面在哪 2) 能不能截到 3) 转向灯信号从哪读

O=/tmp/360cap
mkdir -p "$O"
T="$O/360cap.txt"
: > "$T"
say() { echo "$*" >> "$T"; }

say "==== 360 画面链路探测 $(date) ===="

say ""
say "== A 有没有独立的 360/泊车进程（有=画面在车机里，没有=画面在外部ECU）=="
for p in /proc/[0-9]*; do
  [ -r "$p/cmdline" ] || continue
  c=$(tr '\000' ' ' < "$p/cmdline" 2>/dev/null)
  case "$c" in
    *pano*|*Pano*|*avm*|*AVM*|*SURROUND*|*surround*|*park*|*Park*|*rvc*|*RVC*|*camera*|*Camera*)
      say "  PID ${p#/proc/}: $c" ;;
  esac
done

say ""
say "== B 摄像头节点（有 /dev/video*=车机自己能取原始帧）=="
for v in /dev/video*; do
  [ -e "$v" ] || continue
  say "  $v  $(cat /sys/class/video4linux/$(basename "$v")/name 2>/dev/null)"
done
[ -e /dev/video0 ] || say "  没有任何 /dev/video*（原始帧不在车机）"

say ""
say "== C 能不能截屏（拿到中控上已经画好的 360 画面）=="
for fb in /dev/fb*; do
  [ -e "$fb" ] || continue
  say "  $fb 大小=$(wc -c < "$fb" 2>/dev/null)B  $(cat /sys/class/graphics/$(basename "$fb")/virtual_size 2>/dev/null)  $(cat /sys/class/graphics/$(basename "$fb")/bits_per_pixel 2>/dev/null)bpp"
done
say "  weston 截图工具: $(command -v weston-screenshooter 2>/dev/null || echo 无)"
say "  gst 截图: $(command -v gst-launch-1.0 2>/dev/null || echo 无)"
say "  screencopy 协议库: $(ls /usr/lib/libweston* /usr/lib/weston/*screencopy* 2>/dev/null | tr '\n' ' ')"
say "  显示面接口（displaymanagement）:"
curl -g --noproxy '*' --connect-timeout 1 --max-time 2 -fsS "http://[::1]:49600/" 2>/dev/null | head -c 400 | sed 's/^/    /' >> "$T"
echo >> "$T"

say ""
say "== D 转向灯 / 方向盘角度信号 =="
say "  CAN 设备: $(ls /dev/can* /dev/*can* 2>/dev/null | tr '\n' ' ')"
ip -d link 2>/dev/null | grep -iE 'can[0-9]|vcan' | sed 's/^/  /' >> "$T"
for p in /proc/[0-9]*; do
  [ -r "$p/maps" ] || continue
  m=$(grep -ioE '/[^ ]*(vehicle|carinfo|someip|signal|sas)[^ ]*\.so' "$p/maps" 2>/dev/null | sort -u | head -2)
  [ -n "$m" ] && say "  ${p#/proc/}: $m"
done

say ""
say "== E 原始 AR 渲染进程（确认注入库挂没挂）=="
for p in /proc/[0-9]*; do
  [ -r "$p/cmdline" ] || continue
  c=$(tr '\000' ' ' < "$p/cmdline" 2>/dev/null)
  case "$c" in *AR_Creator*|*ar_creator*)
    say "  PID ${p#/proc/}: $c"
    grep -q "hud_inject" "$p/maps" 2>/dev/null && say "    已挂 hud_inject.so" || say "    未挂 hud_inject.so"
    ;;
  esac
done

say ""
say "== F 已有帧文件（看现在是谁在写）=="
for f in /dev/shm/hud_rect.bin /dev/shm/hud_frame.bin /dev/shm/hud_mode /dev/shm/hud_off; do
  [ -e "$f" ] && say "  $f $(wc -c < "$f" 2>/dev/null)B mtime=$(ls -l "$f" 2>/dev/null | awk '{print $6,$7,$8}')"
done

say ""
say "==== 完 ===="
echo "结果：$T"
echo
tail -30 "$T"
