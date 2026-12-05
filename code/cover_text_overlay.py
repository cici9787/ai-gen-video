#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""在主封面底图上叠加文字，输出最终封面。"""

import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
IN   = os.path.join(ROOT, "data/封面/cover_bg_main.png")
OUT  = os.path.join(ROOT, "data/封面/cover_main_final.png")

FONTS = [
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/Helvetica.ttc",
]


def find_font(size):
    for p in FONTS:
        if os.path.isfile(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def text(draw, xy, s, size, fill, stroke=(10, 40, 100, 230), sw=4):
    draw.text(xy, s, font=find_font(size), fill=fill,
              anchor="mm", stroke_fill=stroke, stroke_width=sw)


def gradient_text(base, xy, s, size, top, bottom, stroke, glow,
                  stroke_width=5, glow_radius=14):
    """Draw poster title text with glow, stroke, and vertical gradient fill."""
    font = find_font(size)
    x, y = xy
    mask = Image.new("L", base.size, 0)
    md = ImageDraw.Draw(mask)
    md.text((x, y), s, font=font, fill=255, anchor="mm")

    # Glow behind the title.
    glow_layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    glow_mask = mask.filter(ImageFilter.GaussianBlur(glow_radius))
    glow_layer.putalpha(glow_mask)
    solid_glow = Image.new("RGBA", base.size, glow)
    base.alpha_composite(Image.composite(solid_glow, glow_layer, glow_mask))

    # Stroke.
    sd = ImageDraw.Draw(base)
    sd.text((x, y), s, font=font, fill=(0, 0, 0, 0), anchor="mm",
            stroke_width=stroke_width, stroke_fill=stroke)

    # Gradient fill.
    bbox = md.textbbox((x, y), s, font=font, anchor="mm")
    grad = Image.new("RGBA", base.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    top_y, bot_y = bbox[1], bbox[3]
    height = max(1, bot_y - top_y)
    for yy in range(top_y, bot_y + 1):
        t = (yy - top_y) / height
        col = tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(4))
        gd.line([(bbox[0] - 20, yy), (bbox[2] + 20, yy)], fill=col)
    base.alpha_composite(Image.composite(grad, Image.new("RGBA", base.size, (0, 0, 0, 0)), mask))

    # Small crystalline highlights for the ice title.
    if bottom[2] > bottom[0]:
        hd = ImageDraw.Draw(base)
        for px in (bbox[0] + 16, bbox[0] + 64, bbox[2] - 48, bbox[2] - 12):
            hd.line([(px, bbox[1] + 10), (px + 13, bbox[1] + 2)],
                    fill=(230, 255, 255, 180), width=2)


if not os.path.isfile(IN):
    raise SystemExit(f"底图不存在：{IN}\n请先运行 cover_bg_generate.py 生成 cover_bg_main.png")

img = Image.open(IN).convert("RGBA")
W, H = img.size

ov   = Image.new("RGBA", (W, H), (0, 0, 0, 0))
draw = ImageDraw.Draw(ov)

# ── 顶部渐变黑（只服务合规小字）──────────────────
for y in range(int(H * 0.16)):
    a = int(135 * (1 - y / (H * 0.16)) ** 1.4)
    draw.line([(0, y), (W, y)], fill=(0, 0, 0, a))

# 顶部小字：原著信息
text(draw, (W // 2, int(H * 0.045)),
     "基于盐言故事《末日极寒：地球之盐》（原著：我数学不好）改编",
     max(24, W // 36), fill=(200, 200, 200, 220), stroke=(0, 0, 0, 160), sw=2)

# ── 底部渐变黑（文字区，避开女主脸）──────────────
bot_start = int(H * 0.72)
for y in range(bot_start, H):
    a = int(215 * ((y - bot_start) / (H - bot_start)) ** 1.45)
    draw.line([(0, y), (W, y)], fill=(0, 0, 0, a))

# 主标题：电影海报式，放在脸下方
f_title_big = max(86, W // 10)
title_y = int(H * 0.755)
gradient_text(
    ov, (W // 2, title_y), "末日极寒", f_title_big,
    top=(255, 255, 255, 255), bottom=(92, 206, 255, 255),
    stroke=(0, 24, 66, 255), glow=(72, 186, 255, 115),
    stroke_width=6, glow_radius=18,
)
gradient_text(
    ov, (W // 2, title_y + int(f_title_big * 1.06)), "地球之盐", f_title_big,
    top=(255, 251, 216, 255), bottom=(238, 154, 52, 255),
    stroke=(74, 34, 0, 245), glow=(255, 156, 50, 130),
    stroke_width=6, glow_radius=16,
)

# 冰蓝分割线
lw = W // 4
ly = title_y + int(f_title_big * 2.45)
draw.line([(W // 2 - lw, ly), (W // 2 + lw, ly)], fill=(235, 240, 232, 150), width=1)

# 副标题：克制、有主旨
f_sub = max(34, W // 29)
text(draw, (W // 2, ly + int(f_sub * 1.45)),
     "不是英雄，也要把人间守住",
     f_sub, fill=(235, 238, 232, 238), stroke=(0, 0, 0, 180), sw=2)

# 底部角标
text(draw, (W // 2, H - int(H * 0.03)),
     "无界  出品", max(28, W // 30), fill=(150, 160, 170, 200), stroke=(0, 0, 0, 120), sw=2)

out = Image.alpha_composite(img, ov).convert("RGB")
os.makedirs(os.path.dirname(OUT), exist_ok=True)
out.save(OUT)
print(f"✓ {OUT}")
