#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 55号楼2单元9楼平面空间关系图。

默认用 PIL 绘制精确示意图（无需 API）；
加 --ai 时调用 gpt-image-2 生成美术风格示意图。
"""

import argparse
import os

from PIL import Image, ImageDraw, ImageFont

from utils.image_gen import (
    fix_size,
    get_client,
    load_sections,
    resolve_path,
    save_png,
    strip_prompt_spaces,
    text_to_image,
    with_retry,
)

HERE = os.path.dirname(os.path.abspath(__file__))
PROMPT_FILE = resolve_path("../data/关键场景/prompts/S2_9楼平面关系图.txt", HERE)
OUT_PATH = resolve_path("../data/关键场景/参考图/S2_9楼平面关系图.png", HERE)

# 画布 16:9，便于放入文档与分镜对照
W, H = 1920, 1080
BG = (248, 248, 245)
LINE = (40, 40, 40)
WALL = (90, 90, 90)
DOOR = (180, 60, 50)
DOOR_FILL = (255, 230, 220)
ACCENT = (30, 90, 160)
NOTE = (100, 100, 100)


def _font(size: int, bold: bool = False):
    candidates = [
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size=size, index=1 if bold else 0)
            except Exception:
                try:
                    return ImageFont.truetype(path, size=size)
                except Exception:
                    continue
    return ImageFont.load_default()


def draw_vector_diagram(out_path: str) -> None:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    title_f = _font(42, bold=True)
    label_f = _font(28, bold=True)
    small_f = _font(22)
    note_f = _font(18)

    draw.text((W // 2, 40), "55号楼 · 2单元 · 9楼平面空间关系图", fill=LINE, font=title_f, anchor="mm")
    draw.text((W // 2, 85), "（小说定稿：902与903对门；楼长巡查顺序 902 → 901 → 903）", fill=NOTE, font=note_f, anchor="mm")

    # 外框建筑轮廓
    bx1, by1, bx2, by2 = 120, 140, W - 120, H - 120
    draw.rectangle([bx1, by1, bx2, by2], outline=WALL, width=4)
    draw.text((bx1 + 20, by1 - 8), "北", fill=NOTE, font=small_f)
    draw.text((bx1 + 20, by2 + 5), "南", fill=NOTE, font=small_f)

    # 电梯+楼梯间（西端）
    core_x1, core_y1 = bx1 + 30, by1 + 80
    core_x2, core_y2 = bx1 + 260, by2 - 80
    draw.rectangle([core_x1, core_y1, core_x2, core_y2], fill=(235, 235, 235), outline=WALL, width=3)
    draw.line([core_x1 + 115, core_y1, core_x1 + 115, core_y2], fill=WALL, width=2)
    draw.text(((core_x1 + core_x1 + 115) // 2, (core_y1 + core_y2) // 2), "电梯", fill=LINE, font=label_f, anchor="mm")
    draw.text(((core_x1 + 115 + core_x2) // 2, (core_y1 + core_y2) // 2), "楼梯", fill=LINE, font=label_f, anchor="mm")
    draw.text((core_x1 + 115, core_y2 + 25), "电梯井+楼梯间", fill=NOTE, font=note_f, anchor="mm")

    # 走廊
    hall_x1 = core_x2 + 40
    hall_y1 = by1 + 180
    hall_x2 = bx2 - 60
    hall_y2 = by2 - 180
    draw.rectangle([hall_x1, hall_y1, hall_x2, hall_y2], fill=(255, 255, 255), outline=ACCENT, width=3)
    draw.text(((hall_x1 + hall_x2) // 2, (hall_y1 + hall_y2) // 2), "九楼走廊\n（漏风 · 应急灯 · 薄冰）", fill=ACCENT, font=label_f, anchor="mm")

    # 门参数
    door_w, door_h = 90, 28

    def door(cx, cy, num, sub, outward="up"):
        x1, x2 = cx - door_w // 2, cx + door_w // 2
        y1, y2 = cy - door_h // 2, cy + door_h // 2
        draw.rectangle([x1, y1, x2, y2], fill=DOOR_FILL, outline=DOOR, width=3)
        draw.text((cx, cy), num, fill=DOOR, font=label_f, anchor="mm")
        if outward == "up":
            draw.text((cx, y1 - 22), sub, fill=NOTE, font=note_f, anchor="mm")
        elif outward == "down":
            draw.text((cx, y2 + 22), sub, fill=NOTE, font=note_f, anchor="mm")
        elif outward == "left":
            draw.text((x1 - 10, cy), sub, fill=NOTE, font=note_f, anchor="rm")
        return (cx, cy)

    # 902 近电梯，北墙
    p902 = door(hall_x1 + 120, hall_y1 - 2, "902", "女主家", "up")
    # 901 北墙更远端
    p901 = door(hall_x2 - 140, hall_y1 - 2, "901", "", "up")
    # 903 南墙，与902对门
    p903 = door(p902[0], hall_y2 + 2, "903", "老太家", "down")

    # 对门虚线
    draw.line([p902[0], hall_y1, p903[0], hall_y2], fill=(200, 80, 80), width=2)
    draw.text(((p902[0] + p903[0]) // 2 + 50, (hall_y1 + hall_y2) // 2), "对门", fill=(200, 80, 80), font=small_f, anchor="mm")
    draw.line([p901[0], hall_y1, p903[0], hall_y2], fill=(180, 180, 180), width=1)
    draw.text(((p901[0] + p903[0]) // 2, (hall_y1 + hall_y2) // 2 - 40), "901对门903", fill=NOTE, font=note_f, anchor="mm")

    # 巡查箭头
    arrow_y = hall_y1 + 55
    draw.line([hall_x1 + 60, arrow_y, hall_x2 - 40, arrow_y], fill=ACCENT, width=4)
    for ax in (hall_x1 + 120, hall_x2 - 140, p903[0]):
        draw.polygon([(ax - 8, arrow_y - 12), (ax + 8, arrow_y - 12), (ax, arrow_y)], fill=ACCENT)
    draw.text((hall_x1 + 200, arrow_y - 35), "楼长巡查顺序：902 → 901 → 903", fill=ACCENT, font=small_f)

    # 从电梯进入走廊
    draw.line([core_x2, (hall_y1 + hall_y2) // 2, hall_x1, (hall_y1 + hall_y2) // 2], fill=LINE, width=3)
    draw.polygon([(hall_x1 - 15, (hall_y1 + hall_y2) // 2 - 10), (hall_x1 - 15, (hall_y1 + hall_y2) // 2 + 10), (hall_x1, (hall_y1 + hall_y2) // 2)], fill=LINE)
    draw.text((core_x2 + 80, (hall_y1 + hall_y2) // 2 - 30), "出电梯/楼梯\n进入走廊", fill=LINE, font=note_f)

    # 图例
    ly = by2 + 15
    draw.rectangle([bx1, ly, bx1 + 24, ly + 16], fill=DOOR_FILL, outline=DOOR, width=2)
    draw.text((bx1 + 35, ly + 8), "防盗门", fill=NOTE, font=note_f, anchor="lm")
    draw.line([bx1 + 150, ly + 8, bx1 + 190, ly + 8], fill=ACCENT, width=4)
    draw.text((bx1 + 200, ly + 8), "巡查动线", fill=NOTE, font=note_f, anchor="lm")

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    img.save(out_path)
    print(f"✓ 已保存矢量示意图：{out_path}")


def draw_ai_diagram(out_path: str) -> None:
    client = get_client()
    style = load_sections(PROMPT_FILE, "整体风格")
    body = load_sections(PROMPT_FILE, "主提示词")
    prompt = strip_prompt_spaces(style + body)
    size = fix_size("1824x1024")
    print(f"AI 生成平面关系图（{size}）→ {out_path}")
    b64 = with_retry(lambda: text_to_image(client, prompt, size))
    save_png(b64, out_path)
    print(f"✓ 已保存 AI 示意图：{out_path}")


def main():
    parser = argparse.ArgumentParser(description="生成9楼平面空间关系图")
    parser.add_argument("--ai", action="store_true", help="使用 gpt-image-2 文生图（需 MODEL_API_KEY）")
    parser.add_argument("--output", default=OUT_PATH, help="输出路径")
    args = parser.parse_args()

    out_path = args.output if os.path.isabs(args.output) else resolve_path(args.output, HERE)
    if args.ai:
        draw_ai_diagram(out_path)
    else:
        draw_vector_diagram(out_path)


if __name__ == "__main__":
    main()
