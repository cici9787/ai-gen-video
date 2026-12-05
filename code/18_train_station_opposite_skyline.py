#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""文生图生成 B1 火车站对面高楼街景（过街天桥视角，背对站房望向马路对面楼群）。"""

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

PROMPT_FILE = resolve_path(
    "../data/关键场景/prompts/B1_火车站对面高楼街景.txt", HERE
)
OUT_PATH = resolve_path(
    "../data/关键场景/场景图/B1_火车站对面高楼街景.png", HERE
)

SCENE_PREFIX = (
    "【方位·最高优先级】机位在火车站前人行过街天桥上，背对火车站，"
    "望向马路对面高楼大厦。画面禁止火车站、红墙绿瓦、钟楼、进站口。\n\n"
)


def build_prompt():
    style = load_sections(PROMPT_FILE, "整体风格")
    body = load_sections(PROMPT_FILE, "主提示词")
    return strip_prompt_spaces(SCENE_PREFIX + style + body)


def main():
    client = get_client()
    prompt = build_prompt()
    size = fix_size("1824x1024")
    print(f"文生图：火车站对面高楼街景（{size}）→ {OUT_PATH}")
    print(f"提示词长度：{len(prompt)} 字符")
    b64 = with_retry(lambda: text_to_image(client, prompt, size))
    save_png(b64, OUT_PATH)
    print(f"✓ 已保存：{OUT_PATH}")


if __name__ == "__main__":
    main()
