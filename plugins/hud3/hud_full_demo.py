# -*- coding: utf-8 -*-
"""整帧合成 demo：360 打转向时把 HUD 整屏接管（HUD1 通道）
为什么必须整帧：实车注入库 draw_rects 优先，只要 hud_rect.bin 里有矩形，整帧就不会画。
所以"真画面"只能走整帧，代价是原厂车速/导航被盖住，要自己重画。
"""
import struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hud_render as R
from PIL import Image, ImageDraw

W, H = R.W, R.H


def make_360(im, box):
    """360 画面位（这里是示意，上车时换成截屏裁出来的真实像素）"""
    x0, y0, x1, y1 = box
    stage = Image.new("RGBA", (x1 - x0, y1 - y0), (10, 12, 16, 255))
    d = ImageDraw.Draw(stage)
    # 地下车库地面渐变
    for y in range(y1 - y0):
        k = y / float(y1 - y0)
        d.line([(0, y), (x1 - x0, y)], fill=(int(38 + 20 * k), int(40 + 22 * k), int(46 + 26 * k), 255))
    # 车道线
    d.line([(60, 0), (30, y1 - y0)], fill=(210, 210, 210, 220), width=8)
    d.line([(x1 - x0 - 60, 0), (x1 - x0 - 30, y1 - y0)], fill=(210, 210, 210, 220), width=8)
    # 自车
    cx = (x1 - x0) // 2
    d.rectangle([cx - 34, y1 - y0 - 90, cx + 34, y1 - y0 - 10], fill=(120, 130, 150, 255))
    d.rectangle([cx - 26, y1 - y0 - 80, cx + 26, y1 - y0 - 40], fill=(170, 180, 200, 255))
    # 后方车（盲区）
    d.rectangle([cx + 60, y1 - y0 - 70, cx + 250, y1 - y0 - 20], fill=(190, 60, 60, 255))
    d.ellipse([cx + 60, y1 - y0 - 62, cx + 84, y1 - y0 - 38], fill=(240, 240, 240, 255))
    d.text((10, 8), "360  LEFT", font=R._font(20), fill=(160, 220, 255, 255))
    im.paste(stage, (x0, y0))


def main(out="hud_full_360.png", bin_path="/dev/shm/hud_frame.bin"):
    im = Image.new("RGBA", (W, H), (4, 6, 10, 255))
    d = ImageDraw.Draw(im)
    # 原厂风格底（被接管后自己画）
    for y in range(0, 470):
        d.line([(0, y), (W, y)], fill=(6 + y // 90, 8 + y // 80, 12 + y // 60, 255))
    # 车道与地平线
    d.line([(60, 470), (520, 470)], fill=(140, 205, 255, 255), width=4)
    d.line([(600, 470), (1060, 470)], fill=(140, 205, 255, 255), width=4)
    # 车速
    d.text((378, 468), "104", font=R._font(54), fill=(255, 255, 255, 255))
    d.text((486, 496), "km/h", font=R._font(20), fill=(230, 230, 230, 230))
    # 导航箭头 + 距离
    d.line([(596, 508), (646, 508)], fill=(110, 230, 150, 255), width=5)
    d.line([(646, 470), (646, 508)], fill=(110, 230, 150, 255), width=5)
    d.text((662, 478), "264m", font=R._font(34), fill=(255, 255, 255, 255))
    # 360 画面：右下窗
    make_360(im, (770, 505, 1088, 715))
    # 歌词两行（整帧里也画上，跟矩形模式位置一致）
    for t, size, y, a in (("曾几何时 我们都忘了", 32, 340, 165),
                          ("是要问一个明白 还是要装作糊涂", 42, 396, 255)):
        surf = Image.new("RGBA", (W, size + 18), (0, 0, 0, 0))
        dd = ImageDraw.Draw(surf)
        f = R._font(size)
        tw = dd.textlength(t, font=f)
        x = max(40, int((W - tw) / 2))
        dd.text((x, 2), t, font=f, fill=(255, 255, 255, a))
        im.alpha_composite(surf, (0, y))
    im.convert("RGB").save(out)
    rgba = im.convert("RGBA")
    raw = rgba.tobytes()
    data = b"HUD1" + struct.pack("<IIII", 99, W, H, W * 4) + raw
    tmp = bin_path + ".tmp"
    open(tmp, "wb").write(data)
    os.rename(tmp, bin_path)
    print("出图 %s  帧 %dB (%dx%d)" % (out, len(data), W, H))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "hud_full_360.png",
         sys.argv[2] if len(sys.argv) > 2 else "/dev/shm/hud_frame.bin")
