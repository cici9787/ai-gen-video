#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成 pic2 九楼楼道开灯版（文生图）。
参考：定妆照/pic2/9楼楼道斜对角版.png 的空间布局与门位。

运行：
    export MODEL_API_KEY=sk-你的key
    cd code
    python 24_hallway_lit.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from utils.image_gen import fix_size, get_client, save_png, text_to_image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_PATH = os.path.join(HERE, "../data/定妆照/pic2/9楼楼道斜对角版_开灯.png")
SIZE = "1024x1824"

PROMPT = (
    "9:16 竖屏，照片级写实主义，中国2000年代老式居民楼九楼内部楼道，斜对角纵深构图。"
    "画面左侧近处是深棕色防盗门，门上方金属门牌清晰写着黑色数字'902'；"
    "画面右侧远处是同款深棕色防盗门，门牌清晰写着'903'。两扇门款式、颜色、位置与间距保持一致。"
    "墙面下半部为旧青绿色护墙板，上半部为斑驳灰白色，有真实剥落痕迹；"
    "地面瓷砖覆有薄冰霜，门边和踢脚线有结冰痕迹；楼道尽头是向上楼梯，楼梯上方有小窗。"
    "核心变化：楼道顶灯已通电并稳定亮起，暖白色吸顶灯照亮墙面、门框、地面冰霜和楼梯纵深，"
    "光线自然衰减，有真实阴影；窗外仍是极寒冷蓝灰天光，形成室内暖灯与室外冰霜的冷暖对比。"
    "无人物、无物资、无水印、无卡通、无CG感、无豪华装修、无过曝光晕。"
    "同一短剧、同一栋楼、同一九楼楼道，只是从断电暗楼道变为通电亮灯版本。"
)


def main():
    client = get_client()
    size = fix_size(SIZE)
    print("文生图生成开灯版九楼楼道……")
    print(f"  输出：{OUT_PATH}")
    b64 = text_to_image(client, PROMPT, size)
    save_png(b64, OUT_PATH)
    print(f"✓ 已保存：{OUT_PATH}")


if __name__ == "__main__":
    main()
