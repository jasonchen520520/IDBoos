# -*- coding: utf-8 -*-
"""
hudd —— HUD 三件套统一服务（车机端）
歌词 / 红绿灯读秒 / 盲区示意，全部合成一帧写给注入库。

  POST /lyric  {"text":"当前","next":"下一句"}
  POST /light  {"color":"red|green|yellow","sec":16}
  POST /blind  {"side":"left|right","dist":0.8,"ttl":8}
  POST /off    {}                     清空全部
  GET  /state                         当前状态
  GET  /preview.png                   本地看效果（车机上也方便排查）

写帧：/dev/shm/hud_rect.bin（.tmp 写完再 mv，注入库不会读到半帧）
"""
from __future__ import print_function
import json
import os
import struct
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hud_render as R

FRAME = "/dev/shm/hud_rect.bin"
SEQ_FILE = "/tmp/hudd.seq"
lock = threading.Lock()

state = {
    "lyric": None,          # {"text":..,"next":..}
    "light": None,          # {"color":..,"sec":..,"ts":..}
    "blind": None,          # {"side":..,"dist":..,"until":..}
}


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


def _text_block(text, size, box_w, box_h):
    from PIL import Image, ImageDraw
    img = Image.new("L", (box_w, box_h), 0)
    d = ImageDraw.Draw(img)
    f = R._font(size)
    tw = d.textlength(text, font=f)
    x = max(2, int((box_w - tw) / 2))
    y = max(0, int((box_h - size) / 2) - 2)
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        d.text((x + dx, y + dy), text, font=f, fill=45)
    d.text((x, y), text, font=f, fill=255)
    return img


def _blind_rects(side, dist, bars=9):
    """盲区窗口全部用矩形拼（不用位图，帧小、稳定）"""
    x0, y0, x1, y1 = R.BLIND_BOX
    w, h = x1 - x0, y1 - y0
    blue = (120, 200, 255)
    out = [(x0, y0, w, h, (8, 10, 14), 220),
           (x0, y0, w, 2, blue, 200), (x0, y1 - 2, w, 2, blue, 200),
           (x0, y0, 2, h, blue, 200), (x1 - 2, y0, 2, h, blue, 200)]

    title = _text_block(("LEFT" if side == "left" else "RIGHT") + " BLIND", 16, 200, 28)
    for (x, y, ww, hh) in R._scan(title, y0 + 8):
        out.append((x0 + 10 + x, y, ww, hh, (180, 220, 255), 255))

    lit = min(bars, max(0, int(bars - dist * bars / 5.0)))
    bw = int((w - 24) / bars) - 4
    for i in range(bars):
        c = (60, 200, 90) if i < 5 else ((240, 190, 40) if i < 7 else (230, 60, 60))
        a = 235 if i >= lit else 55
        out.append((x0 + 12 + i * (bw + 4), y1 - 42, bw, 24, c, a))

    dist_t = _text_block("%.1fm" % dist, 24, 120, 34)
    for (x, y, ww, hh) in R._scan(dist_t, y1 - 76):
        out.append((x0 + 12 + x, y, ww, hh, (255, 255, 255), 255))

    # 一辆车的剪影
    out.append((x1 - 120, y0 + 40, 90, 90, (90, 96, 110), 255))
    out.append((x1 - 112, y0 + 52, 28, 66, (140, 150, 170), 235))
    return out


_CACHE = {}


def _cached(kind, key, fn):
    if _CACHE.get(kind, (None, None))[0] == key:
        return _CACHE[kind][1]
    v = fn()
    _CACHE[kind] = (key, v)
    return v


def compose():
    rects = []
    now = time.time()
    with lock:
        if state["blind"] and state["blind"].get("until", 0) < now:
            state["blind"] = None
        ly = state["lyric"]
        lt = state["light"]
        bl = state["blind"]
    if ly and (ly.get("text") or ly.get("next")):
        rects += _cached("lyric", (ly.get("text"), ly.get("next")),
                         lambda: R.lyric(ly.get("text", ""), ly.get("next", "")))
    if lt:
        rects += _cached("light", (lt.get("color"), lt.get("sec")),
                         lambda: R.traffic_light(lt.get("color", "red"), lt.get("sec", 0)))
    if bl:
        rects += _cached("blind", (bl.get("side"), bl.get("dist")),
                         lambda: _blind_rects(bl.get("side", "left"), float(bl.get("dist", 0))))
    return rects


FRAME_BMP = "/dev/shm/hud_frame.bin"


def write_bitmap(img, path=FRAME_BMP):
    """整帧位图通道（HUD1），给 360/地图真画面用；注入库认这条就贴图，不认就忽略。"""
    data = R.pack_bitmap(img, _seq())
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.rename(tmp, path)
    return len(data)


def write_frame(rects, path=FRAME):
    data = R.pack_rects(rects, _seq())
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.rename(tmp, path)
    return len(rects), len(data)


def preview_png(path):
    from PIL import Image, ImageDraw
    rects = compose()
    bg = Image.new("RGBA", (R.W, R.H), (0, 0, 0, 255))
    d0 = ImageDraw.Draw(bg)
    for y in range(R.H):
        k = y / float(R.H)
        d0.line([(0, y), (R.W, y)], fill=(int(10 + 16 * k), int(13 + 19 * k), int(20 + 34 * k), 255))
    d0.polygon([(430, 780), (520, 470), (600, 470), (760, 780)], fill=(46, 48, 54, 255))
    d0.line([(60, 470), (520, 470)], fill=(150, 210, 255, 255), width=4)
    d0.line([(600, 470), (1060, 470)], fill=(150, 210, 255, 255), width=4)
    d0.text((392, 470), "104", font=R._font(54), fill=(255, 255, 255, 255))
    d0.text((490, 500), "km/h", font=R._font(20), fill=(255, 255, 255, 215))
    d0.line([(600, 505), (640, 505)], fill=(120, 230, 150, 255), width=5)
    d0.line([(640, 470), (640, 505)], fill=(120, 230, 150, 255), width=5)
    d0.text((660, 480), "264m", font=R._font(34), fill=(255, 255, 255, 255))

    layer = Image.new("RGBA", (R.W, R.H), (0, 0, 0, 0))
    dl = ImageDraw.Draw(layer)
    for (x, y, w, h, col, a) in rects:
        if w > 0 and h > 0:
            dl.rectangle([x, y, x + w - 1, y + h - 1], fill=(col[0], col[1], col[2], a))
    Image.alpha_composite(bg, layer).convert("RGB").save(path)
    return len(rects)


def serve(port=8100):
    try:
        from http.server import BaseHTTPRequestHandler, HTTPServer
    except ImportError:
        from BaseHTTPServer import BaseHTTPRequestHandler, HTTPServer

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype="text/plain; charset=utf-8"):
            if not isinstance(body, bytes):
                body = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            p = self.path.split("?")[0]
            if p == "/state":
                with lock:
                    s = json.dumps(state, ensure_ascii=False)
                return self._send(200, s, "application/json; charset=utf-8")
            if p == "/preview.png":
                try:
                    preview_png("/tmp/hudd_preview.png")
                    data = open("/tmp/hudd_preview.png", "rb").read()
                    return self._send(200, data, "image/png")
                except Exception as e:
                    return self._send(500, "err %s" % e)
            return self._send(200, "hudd: POST /lyric /light /blind /off")

        def do_POST(self):
            p = self.path.split("?")[0]
            ln = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(ln) if ln else b""
            try:
                d = json.loads(raw.decode("utf-8", "ignore")) if raw.strip() else {}
                if not isinstance(d, dict):
                    d = {"text": str(d)}
            except Exception:
                d = {"text": raw.decode("utf-8", "ignore").strip()}

            with lock:
                if p == "/lyric":
                    state["lyric"] = {"text": d.get("text", ""), "next": d.get("next", "")}
                elif p == "/light":
                    state["light"] = {"color": d.get("color", "red"),
                                      "sec": d.get("sec", 0), "ts": time.time()}
                elif p == "/blind":
                    ttl = float(d.get("ttl", 8))
                    state["blind"] = {"side": d.get("side", "left"),
                                      "dist": float(d.get("dist", 0)),
                                      "until": time.time() + ttl}
                elif p == "/off":
                    state["lyric"] = None
                    state["light"] = None
                    state["blind"] = None
                else:
                    return self._send(404, "no such endpoint")

            try:
                n, size = write_frame(compose())
                return self._send(200, "ok %d rects %d bytes" % (n, size))
            except Exception as e:
                return self._send(500, "write err %s" % e)

    print("hudd serve :%d -> %s" % (port, FRAME))
    HTTPServer(("0.0.0.0", port), H).serve_forever()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "serve"
    if cmd == "preview":
        with lock:
            state["lyric"] = {"text": "是要问一个明白 还是要装作糊涂", "next": "曾几何时 我们都忘了"}
            state["light"] = {"color": "red", "sec": 16}
            state["blind"] = {"side": "left", "dist": 0.8, "until": time.time() + 999}
        n = preview_png(sys.argv[2] if len(sys.argv) > 2 else "hud3_preview.png")
        print("preview rects=%d" % n)
    elif cmd == "bmp":
        # 造一张 1120×780 的测试整帧，验证 HUD1 通道写得进去
        from PIL import Image, ImageDraw
        im = Image.new("RGBA", (R.W, R.H), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        d.rectangle([200, 200, 920, 580], fill=(30, 60, 120, 255))
        d.text((400, 360), "CAM 360", font=R._font(72), fill=(255, 255, 255, 255))
        n = write_bitmap(im, sys.argv[2] if len(sys.argv) > 2 else FRAME_BMP)
        print("bmp bytes=%d" % n)
    elif cmd == "frame":
        n, size = write_frame(compose(), sys.argv[2] if len(sys.argv) > 2 else "hud3_frame.bin")
        print("rects=%d bytes=%d" % (n, size))
    else:
        serve(int(sys.argv[2]) if len(sys.argv) > 2 else 8100)
