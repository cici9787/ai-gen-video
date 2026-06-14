#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""文生图生成 S2 整个小区航拍全景（末日极寒灾难片，与902/903同楼群）。"""

import os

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

PROMPT_FILE = resolve_path("../data/关键场景/prompts/S2_小区航拍全景.txt", HERE)
OUT_PATH = resolve_path("../data/关键场景/场景图/S2_小区航拍全景.png", HERE)

SCENE_PREFIX = (
    "【北京四方块小区·最高优先级】围合式方正布局：围墙内楼沿四边围合、中心方院，"
    "2-3个紧邻四方块组团，东西南北板正北京街区，不要行列式长条排开。"
    "【楼体】每栋至少9层，塔楼+板楼混合，米黄浅暖灰外墙瓷砖整洁耐看，55号楼为其中一栋。"
    "【整个小区航拍】高空150-250米斜俯视，完整占地入画，不是楼下近景。"
    "【末日极寒灾难片】铅灰天空、白毛风、暴雪吞没远处北京楼群、文明停滞。高清8K。\n\n"
)

LIGHT_PREFIX = (
    "【打光】铅灰暴雪天空冷蓝灰；米黄浅灰楼体覆薄雪；路灯雪雾微光；远处北京楼群消失在白雾里；"
    "禁止晴天、禁止房产宣传明亮感。"
    "【画面】北京四方块围合小区高空航拍+暴雪吞城。\n\n"
)


def build_prompt():
    style = load_sections(PROMPT_FILE, "整体风格")
    body = load_sections(PROMPT_FILE, "主提示词")
    return strip_prompt_spaces(SCENE_PREFIX + LIGHT_PREFIX + style + body)


def main():
    client = get_client()
    prompt = build_prompt()
    size = fix_size("1824x1024")
    print(f"文生图：小区航拍全景（{size}）→ {OUT_PATH}")
    print(f"提示词长度：{len(prompt)} 字符")
    b64 = with_retry(lambda: text_to_image(client, prompt, size))
    save_png(b64, OUT_PATH)
    print(f"✓ 已保存：{OUT_PATH}")


if __name__ == "__main__":
    main()
