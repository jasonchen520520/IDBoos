# -*- coding: utf-8 -*-
"""
lyric_core —— 三种连接方式共用的歌词上 HUD 引擎
数据源：CarPlay / 蓝牙 / CarLife，各走一个适配器；找不到就 --discover 打印
输出：  /dev/shm/hud_rect.bin（HUDR 帧，实车注入库 hud_inject.so 认这个）

用法：
  python3 lyric_core.py --src cp            # CarPlay
  python3 lyric_core.py --src bt            # 蓝牙
  python3 lyric_core.py --src cl            # CarLife
  python3 lyric_core.py --src bt --discover 15   # 只读扫 15 秒，看哪个字段在变
  python3 lyric_core.py --src test          # 本机自测（造两句假歌词）
"""
from __future__ import print_function
import json
import os
import re
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hud_render as R

try:
    from urllib.request import urlopen
except ImportError:
    from urllib2 import urlopen

FRAME = "/dev/shm/hud_rect.bin"
SEQ_FILE = "/tmp/lyric_core.seq"

# 数据源候选端点：上车不改代码，哪个返回歌词就用哪个
SOURCES = {
    "cp": {
        "label": "CarPlay",
        "urls": ["http://[::1]:49533/smartphoneintegration/playbackItems/"],
    },
    "bt": {
        "label": "蓝牙",
        "urls": [
            "http://[::1]:49252/audiomanagement/globals/",
            "http://[::1]:49533/smartphoneintegration/playbackItems/",
            "http://127.0.0.1:8100/state",
        ],
    },
    "cl": {
        "label": "CarLife",
        "urls": [
            "http://[::1]:49252/audiomanagement/globals/",
            "http://[::1]:49533/smartphoneintegration/playbackItems/",
            "http://[::1]:43600/",
            "http://[::1]:43610/",
        ],
    },
}

TITLE_KEYS = ("title", "lyric", "lyrics", "text", "line", "currentline",
              "displaytext", "caption", "subtitle", "song", "track")
BAD_HINTS = ("km/h", "http", "Ent", "ENT_", "volume", "Volume", "%", "id=")

# 布局（上到下坐标，出帧时统一翻成左下原点）
MAIN_Y, MAIN_SIZE = 396, 42
SUB_Y, SUB_SIZE = 340, 32
X_MARGIN = 40
MAX_CHARS = 26


def _seq():
    try:
        n = int(open(SEQ_FILE).read().strip())
    except Exception:
        n = 0
    n = (n + 1) & 0xFFFFFFFF
    try:
        open(SEQ_FILE, "w").write(str(n))
    except Exception:
        pass
    return n


def _has_cjk(s):
    return any("\u4e00" <= ch <= "\u9fff" for ch in s)


def _score(key, val):
    """给字段打分，越大越像歌词"""
    if not isinstance(val, str):
        return 0
    v = val.strip()
    if len(v) < 3 or len(v) > 60:
        return 0
    for b in BAD_HINTS:
        if b in v:
            return 0
    s = 0
    if _has_cjk(v):
        s += 6
    if any(k in key.lower() for k in TITLE_KEYS):
        s += 8
    if 5 <= len(v) <= 30:
        s += 3
    if re.search(r"[，。？！、…]", v):
        s += 4      # 歌词通常带标点
    if re.match(r"^[\d.]+$", v):
        return 0
    return s


def _walk(obj, path="", out=None):
    if out is None:
        out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            _walk(v, path + "/" + str(k), out)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _walk(v, path + "[%d]" % i, out)
    else:
        out.append((path, obj))
    return out


def fetch_json(url):
    try:
        with urlopen(url, timeout=1.5) as r:
            body = r.read()
        return json.loads(body.decode("utf-8", "ignore"))
    except Exception:
        return None


def pick_lyric(urls, verbose=False):
    """在候选端点里挑最像歌词的一句"""
    best = None
    for u in urls:
        data = fetch_json(u)
        if data is None:
            continue
        pairs = _walk(data)
        for path, val in pairs:
            sc = _score(path, val)
            if sc <= 0:
                continue
            if best is None or sc > best[0]:
                best = (sc, val.strip(), path, u)
                if verbose:
                    print("  候选 %d %-40s %s" % (sc, path, val))
    if best:
        return best[1]
    return None


def render(cur, prev):
    """主行当前句，副行上一句（淡）。只动这一块，原厂车速/导航不受影响"""
    rects = []
    if prev:
        for (x, y, w, h) in _scan_line(prev, SUB_SIZE):
            rects.append((x, SUB_Y + y, w, h, (255, 255, 255), 150))
    for (x, y, w, h) in _scan_line(cur, MAIN_SIZE):
        rects.append((x, MAIN_Y + y, w, h, (255, 255, 255), 255))
    return rects


def _scan_line(text, size):
    from PIL import Image, ImageDraw
    f = R._font(size)
    band_h = size + 18
    img = Image.new("L", (R.W, band_h), 0)
    d = ImageDraw.Draw(img)
    t = text[:MAX_CHARS]
    tw = d.textlength(t, font=f)
    x = max(X_MARGIN, int((R.W - tw) / 2))
    y = max(0, int((band_h - size) / 2) - 4)
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        d.text((x + dx, y + dy), t, font=f, fill=50)
    d.text((x, y), t, font=f, fill=255)
    return R._scan(img, 0)


def write_frame(rects):
    data = R.pack_rects(rects, _seq())
    tmp = FRAME + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.rename(tmp, FRAME)
    return len(rects), len(data)


def discover(src, secs=15):
    """只读：每 1 秒抓一次，打印所有含中文且会变的字段"""
    cfg = SOURCES[src]
    print("扫描 %s 的 %d 个端点，%d 秒。请在手机上放歌并让车机显示歌词……"
          % (cfg["label"], len(cfg["urls"]), secs))
    seen = {}
    t0 = time.time()
    while time.time() - t0 < secs:
        for u in cfg["urls"]:
            data = fetch_json(u)
            if data is None:
                print("  [无响应] " + u)
                continue
            for path, val in _walk(data):
                if not isinstance(val, str):
                    continue
                v = val.strip()
                if not (2 < len(v) < 60) or not _has_cjk(v):
                    continue
                key = u + path
                if seen.get(key) != v:
                    seen[key] = v
                    print("  %-44s %s" % (path[-44:], v))
        time.sleep(1)
    print("扫描结束。上面变化的那一行，就是歌词字段。")


def run(src, two_line=True):
    cfg = SOURCES[src]
    urls = cfg["urls"]
    print("lyric_hud[%s] 起，候选端点 %d 个 -> %s" % (cfg["label"], len(urls), FRAME))
    cur, prev = "", ""
    last_change = time.time()
    while True:
        t = pick_lyric(urls)
        if t and t != cur:
            prev = cur
            cur = t
            last_change = time.time()
            try:
                n, size = write_frame(render(cur, prev if two_line else ""))
                print("%s -> %s (%d rects, %dB)" % (cfg["label"], cur, n, size))
            except Exception as e:
                print("写帧失败: %s" % e)
        elif cur and time.time() - last_change > 25:
            # 25 秒不动 = 静态歌名，不是歌词，清掉
            cur, prev = "", ""
            try:
                write_frame([])
                print("静态 25 秒，清屏")
            except Exception:
                pass
        time.sleep(0.8)


def selftest():
    """本机自测：不连车，直接画两句，出图 + 出帧"""
    import hud_render as RR
    cur = "是要问一个明白 还是要装作糊涂"
    prev = "曾几何时 我们都忘了"
    rects = render(cur, prev)
    n, size = write_frame(rects)
    print("test rects=%d bytes=%d" % (n, size))
    from PIL import Image, ImageDraw
    bg = Image.new("RGBA", (RR.W, RR.H), (0, 0, 0, 255))
    d = ImageDraw.Draw(bg)
    d.line([(60, 470), (520, 470)], fill=(150, 210, 255, 255), width=3)
    d.line([(600, 470), (1060, 470)], fill=(150, 210, 255, 255), width=3)
    d.text((392, 470), "104", font=RR._font(54), fill=(255, 255, 255, 255))
    layer = Image.new("RGBA", (RR.W, RR.H), (0, 0, 0, 0))
    dl = ImageDraw.Draw(layer)
    for (x, y, w, h, col, a) in rects:
        dl.rectangle([x, y, x + w - 1, y + h - 1], fill=(col[0], col[1], col[2], a))
    Image.alpha_composite(bg, layer).convert("RGB").save("lyric_test.png")
    print("出图 lyric_test.png")


if __name__ == "__main__":
    args = sys.argv[1:]
    src = "cp"
    disc = None
    for i, a in enumerate(args):
        if a == "--src" and i + 1 < len(args):
            src = args[i + 1]
        if a == "--discover":
            disc = int(args[i + 1]) if i + 1 < len(args) else 15
    if src == "test":
        selftest()
    elif disc:
        discover(src, disc)
    else:
        run(src)
