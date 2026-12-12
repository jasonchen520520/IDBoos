# -*- coding: utf-8 -*-
"""
HUD 歌词条（两行）· 车机端
--------------------------------
手机把"正在播放"的当前句 + 下一句推过来，车机画到 AR-HUD 底部。
主行（当前句）亮、副行（下一句）暗，纯字块叠加，不铺底衬，不挡原厂车速/导航。

帧格式（资料包第 37 节实证，注入库按矩形重涂）：
  HUDR(4B) + seq(uint32) + count(uint32)
  + 每条矩形：x,y,w,h (int32 ×4) + r,g,b,a (uint8 ×4)

用法：
  python3 hud_lyric.py preview "当前句" "下一句" out.png
  python3 hud_lyric.py frame   "当前句" "下一句" out.bin
  python3 hud_lyric.py serve                       # 车机模式，8099
推送：POST http://<车机IP>:8099/lyric  {"text":"当前","next":"下一句"}
"""

from __future__ import print_function
import json
import os
import struct
import sys
import threading

W, H = 1120, 780              # HUD 画布
BAND_Y = 632                  # 两行区域的顶
BAND_H = 148                  # 两行总高
MAIN_SIZE = 42                # 当前句字号
SUB_SIZE = 32                 # 下一句字号
MAX_CHARS = 28                # 每行最多字
FRAME = "/dev/shm/hud_rect.bin"
SEQ_FILE = "/tmp/hud_lyric.seq"

BACK_ALPHA = 0                # 0 = 不铺底衬（车友实拍那种"只画字"的观感）

_seq_lock = threading.Lock()


def _next_seq():
    with _seq_lock:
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


def _font(size):
    from PIL import ImageFont
    for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc",
              "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
              "/usr/share/fonts/truetype/arphic/uming.ttc"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    from PIL import ImageFont as F
    return F.load_default()


def _mask(text, size, band_h):
    """一行文字的灰度位图；白字 + 1px 暗边，亮路面上也读得清"""
    from PIL import Image, ImageDraw
    font = _font(size)
    img = Image.new("L", (W, band_h), 0)
    d = ImageDraw.Draw(img)
    t = (text or "")[:MAX_CHARS]
    try:
        tw = d.textlength(t, font=font)
    except Exception:
        tw = len(t) * size
    x = max(8, int((W - tw) / 2))
    ty = int((band_h - size) / 2) - 4
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        d.text((x + dx, ty + dy), t, font=font, fill=45)
    d.text((x, ty), t, font=font, fill=255)
    return img


def _scanline_rects(mask, y0, color, alpha):
    """逐行扫描 + 相邻同段纵向合并，把位图压成少量矩形"""
    px = mask.load()
    w, h = mask.size
    rows = []
    for y in range(h):
        segs = []
        x = 0
        while x < w:
            if px[x, y] > 40:
                s = x
                while x < w and px[x, y] > 40:
                    x += 1
                segs.append((s, x - s))
            else:
                x += 1
        rows.append(segs)

    open_rects = {}
    out = []
    for y in range(h):
        cur = set(rows[y])
        for k in list(open_rects.keys()):
            if k not in cur:
                sy, hh = open_rects.pop(k)
                out.append((k[0], y0 + sy, k[1], hh))
        for k in cur:
            if k in open_rects:
                open_rects[k][1] += 1
            else:
                open_rects[k] = [y, 1]
    for k, v in open_rects.items():
        out.append((k[0], y0 + v[0], k[1], v[1]))
    return [(r[0], r[1], r[2], r[3], color[0], color[1], color[2], alpha)
            for r in out if r[2] > 0 and r[3] > 0]


def build_frame(text, next_text=""):
    """两行帧：上一行暗（下一句预告），下一行亮（当前句）"""
    rects = []
    if BACK_ALPHA > 0:
        rects.append((0, BAND_Y, W, BAND_H, 0, 0, 0, BACK_ALPHA))

    if next_text:
        m_sub = _mask(next_text, SUB_SIZE, 48)
        rects += _scanline_rects(m_sub, BAND_Y + 6, (255, 255, 255), 165)
        main_y = BAND_Y + 58
    else:
        main_y = BAND_Y + 40

    m_main = _mask(text, MAIN_SIZE, 60)
    rects += _scanline_rects(m_main, main_y, (255, 255, 255), 255)

    payload = b"HUDR" + struct.pack("<II", _next_seq(), len(rects))
    for r in rects:
        payload += struct.pack("<iiii", r[0], r[1], r[2], r[3])
        payload += struct.pack("<BBBB", r[4], r[5], r[6], r[7])
    return payload, len(rects)


def write_frame(text, next_text="", path=FRAME):
    data, n = build_frame(text, next_text)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.rename(tmp, path)
    return n, len(data)


def _draw_preview(bg, data):
    from PIL import Image, ImageDraw
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dl = ImageDraw.Draw(layer)
    off = 12
    cnt = struct.unpack("<I", data[8:12])[0]
    for i in range(cnt):
        x, y, ww, hh = struct.unpack("<iiii", data[off:off + 16]); off += 16
        r, g, b, a = struct.unpack("<BBBB", data[off:off + 4]); off += 4
        if ww <= 0 or hh <= 0:
            continue
        dl.rectangle([x, y, x + ww - 1, y + hh - 1], fill=(r, g, b, a))
    return Image.alpha_composite(bg, layer).convert("RGB")


def _bg():
    from PIL import Image, ImageDraw
    bg = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d0 = ImageDraw.Draw(bg)
    for y in range(H):
        k = y * 1.0 / H
        d0.line([(0, y), (W, y)], fill=(int(10 + 16 * k), int(13 + 19 * k), int(20 + 34 * k), 255))
    d0.polygon([(430, 780), (520, 470), (600, 470), (760, 780)], fill=(44, 46, 52, 255))
    d0.line([(60, 470), (520, 470)], fill=(150, 210, 255, 255), width=4)
    d0.line([(600, 470), (1060, 470)], fill=(150, 210, 255, 255), width=4)
    d0.text((80, 495), "104", fill=(255, 255, 255, 255))
    return bg


def preview(text, next_text, out_png):
    data, n = build_frame(text, next_text)
    _draw_preview(_bg(), data).save(out_png)
    return n, len(data)


def serve(port=8099):
    try:
        from http.server import BaseHTTPRequestHandler, HTTPServer
    except ImportError:
        from BaseHTTPServer import BaseHTTPRequestHandler, HTTPServer

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            ln = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(ln)
            text = ""
            nxt = ""
            try:
                d = json.loads(raw.decode("utf-8", "ignore"))
                if isinstance(d, dict):
                    text = d.get("text") or d.get("lyric") or ""
                    nxt = d.get("next") or ""
            except Exception:
                text = raw.decode("utf-8", "ignore").strip()
            if not text:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"empty")
                return
            try:
                n, size = write_frame(text, nxt)
                body = ("ok %d rects %d bytes" % (n, size)).encode()
                code = 200
            except Exception as e:
                body = ("err %s" % e).encode()
                code = 500
            self.send_response(code)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            body = b'hud lyric 2 lines: POST /lyric {"text":"now","next":"next line"}'
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    print("hud_lyric serve :%d -> %s" % (port, FRAME))
    HTTPServer(("0.0.0.0", port), H).serve_forever()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "serve"
    if cmd == "preview":
        n, size = preview(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "preview.png")
        print("rects=%d bytes=%d" % (n, size))
    elif cmd == "frame":
        n, size = write_frame(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "hud_rect.bin")
        print("rects=%d bytes=%d" % (n, size))
    else:
        serve(int(sys.argv[2]) if len(sys.argv) > 2 else 8099)
