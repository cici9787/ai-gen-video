#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""文生图生成 B1 火车站无人机高空航拍（落地气派红墙绿瓦站房，统一绿皮车，末日极寒）。"""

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

PROMPT_FILE = resolve_path("../data/关键场景/prompts/B1_火车站全景.txt", HERE)
OUT_PATH = resolve_path("../data/关键场景/场景图/B1_火车站全景.png", HERE)

SCENE_PREFIX = (
    "【南北·最高优先级】画面上方北侧：城市楼群+北广场+进站楼大门。"
    "画面下方南侧：股道+横向绿皮车。城市高楼在火车站北侧，禁止南北颠倒。"
    "火车只在站房南侧后面。画面禁止地名文字。不要北京二字。\n\n"
)

LIGHT_PREFIX = (
    "【打光】冷蓝灰天空；上方北侧城市楼群广场、下方南侧火车股道；末日暴雪。\n\n"
)


def build_prompt():
    style = load_sections(PROMPT_FILE, "整体风格")
    body = load_sections(PROMPT_FILE, "主提示词")
    return strip_prompt_spaces(SCENE_PREFIX + LIGHT_PREFIX + style + body)


def main():
    client = get_client()
    prompt = build_prompt()
    size = fix_size("1824x1024")
    print(f"文生图：火车站航拍全景（{size}）→ {OUT_PATH}")
    print(f"提示词长度：{len(prompt)} 字符")
    b64 = with_retry(lambda: text_to_image(client, prompt, size))
    save_png(b64, OUT_PATH)
    print(f"✓ 已保存：{OUT_PATH}")


if __name__ == "__main__":
    main()
