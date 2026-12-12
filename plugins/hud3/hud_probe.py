#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
上车前只读自检：不碰车、不改配置，只回答"还差什么才能出画面"。
用法： python3 hud_probe.py [车机IP]        默认本机
输出：逐条 PASS / MISS，最后给一句结论。
"""
from __future__ import print_function
import glob
import json
import os
import subprocess
import sys

R = {"items": [], "score": 0, "total": 0}


def add(name, ok, detail, fix=""):
    R["total"] += 1
    if ok:
        R["score"] += 1
    R["items"].append({"name": name, "ok": bool(ok), "detail": detail, "fix": fix})
    print(("[PASS] " if ok else "[MISS] ") + name + " — " + detail)
    if not ok and fix:
        print("       修法: " + fix)


def sh(cmd, t=4):
    try:
        return subprocess.check_output(cmd, shell=True, stderr=subprocess.STDOUT, timeout=t).decode("utf-8", "ignore")
    except Exception as e:
        return "ERR:%s" % e


def main():
    print("== HUD 三件套上车自检 ==")
    # 1 运行环境
    add("python3", bool(sh("python3 -V").startswith("Python")), sh("python3 -V").strip())
    pil = sh('python3 -c "import PIL;print(PIL.__version__)"')
    add("PIL 图像库", not pil.startswith("ERR") and pil.strip() != "", pil.strip(),
        "opkg install python3-imaging 或拷 PIL 到 /data/idboss/pylib")

    # 2 字体
    fonts = [p for p in glob.glob("/usr/share/fonts/**/*CJK*", recursive=True)] + \
            glob.glob("/usr/share/fonts/**/*.tt*", recursive=True)
    add("中文/西文字体", len(fonts) > 0, "%d 个字体文件" % len(fonts), "拷 NotoSansCJK 到 /usr/share/fonts")

    # 3 AR 渲染进程（注入目标）
    # 用 /proc 自己找，避免 pgrep -f 把执行命令的 shell 也匹配进去（会假 PASS）
    pid = ""
    for d in os.listdir("/proc"):
        if not d.isdigit() or int(d) == os.getpid():
            continue
        try:
            cl = open("/proc/%s/cmdline" % d, "rb").read().decode("utf-8", "ignore")
        except Exception:
            continue
        low = cl.lower()
        if "ar_creator" in low and ("pgrep" not in low and "grep" not in low and "hud_probe" not in low):
            pid = d
            break
    add("AR 渲染进程 AR_Creator", bool(pid) and pid.isdigit(), "pid=%s" % (pid or "无"),
        "确认 HMI 已起，否则 HUD 不出东西")

    # 4 注入库是否已挂上
    maps = ""
    if pid and pid.isdigit():
        try:
            maps = open("/proc/%s/maps" % pid).read()
        except Exception as e:
            maps = "ERR:%s" % e
    add("注入库 hud_inject.so 已加载", "hud_inject" in maps,
        "maps 中%s命中" % ("已" if "hud_inject" in maps else "未"),
        "把 hud_inject.so 放进 /data/idboss/hud/ 并按 doc 的 LD_PRELOAD 方式挂载")
    # 5 GLES 后端（决定能不能走位图纹理通道）
    gles = [k for k in ("libGLESv2", "libEGL", "libmisc", "libgbm") if k in maps]
    add("GLES/EGL 后端可见", bool(gles), "命中: %s" % (", ".join(gles) if gles else "无"),
        "没有就只能走矩形通道；有则可加 HUDF 位图分支画 360/地图")

    # 6 帧文件权限
    frame = "/dev/shm/hud_rect.bin"
    add("帧文件可写", os.access("/dev/shm", os.W_OK), frame,
        "确认 /dev/shm 挂载且 root 可写")
    try:
        st = os.statvfs("/dev/shm")
        mb = st.f_blocks * st.f_frsize / 1048576.0
        add("/dev/shm 容量", mb > 20, "%.1f MB" % mb, "位图帧 3.5MB/帧，30fps 需 >105MB/s 写带宽；不足就降到 15fps")
    except Exception as e:
        add("/dev/shm 容量", False, str(e))

    # 7 端口
    port = sh("netstat -ltn 2>/dev/null | grep ':8100' || ss -ltn 2>/dev/null | grep ':8100' || true").strip()
    add("8100 端口空闲", not port, port or "空闲", "占用则改 hudd.py 的端口并同步手机脚本")

    # 8 播出声音 / 媒体（歌词来源）
    mpid = ""
    for d in os.listdir("/proc"):
        if not d.isdigit():
            continue
        try:
            cl = open("/proc/%s/cmdline" % d, "rb").read().decode("utf-8", "ignore")
        except Exception:
            continue
        if "media-mgr" in cl.lower() and "grep" not in cl:
            mpid = d
            break
    add("蓝牙媒体源 media-mgr", bool(mpid), mpid or "无")

    # 9 相机帧（360 真画面）
    vids = glob.glob("/dev/video*")
    add("摄像头节点 /dev/video*", len(vids) > 0, str(vids) or "无",
        "没有 /dev/video* 说明 360 画面不在这台车机里出，只能做示意或走 360 控制器")

    # 10 转向灯数据源
    turns = None
    for p in ("/sys/class/leds/turn_left", "/sys/class/leds/turn_right"):
        if os.path.exists(p):
            turns = p
            break
    add("转向灯信号可读", bool(turns), turns or "未发现 sysfs，需抓一次 CAN 报文确认", "见 trigger_blind.sh 的三条取源方案")

    print("\n== 结论：%d/%d 项就绪 ==" % (R["score"], R["total"]))
    miss = [i["name"] for i in R["items"] if not i["ok"]]
    if miss:
        print("必须先补：" + "、".join(miss))
    else:
        print("全部就绪，可以直接起 hudd 服务。")
    open("/tmp/hud_probe.json", "w").write(json.dumps(R, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
