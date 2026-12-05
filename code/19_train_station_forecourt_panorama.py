#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""图生图生成 B1 火车站站前过街全景（对面高楼 + 大马路 + 过街天桥 + 进站楼）。

机位朝南朝：近景=对面高楼+马路+天桥，画面深处背面=进站楼。
参考图：B1_火车站全景.png（锁定同一进站楼形制与配色）。
"""

import os

from utils.image_gen import (
    fix_size,
    get_client,
    image_to_image,
    load_sections,
    resolve_path,
    save_png,
    strip_prompt_spaces,
    with_retry,
)

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = resolve_path("../data", HERE)
SCENES = os.path.join(DATA, "关键场景/场景图")

PROMPT_FILE = resolve_path(
    "../data/关键场景/prompts/B1_火车站站前过街全景.txt", HERE
)
REF_PANORAMA = os.path.join(SCENES, "B1_火车站全景.png")
REF_FORECOURT = os.path.join(SCENES, "B1_火车站站前过街全景.png")
OUT_PATH = os.path.join(SCENES, "B1_火车站站前过街全景.png")

REF_PREFIX = (
    "【图生图·双参考】附件1定进站楼；附件2定密集繁华构图气质。"
    "东西向中景超宽大马路横向远超站房宽度，两座对称间距拉开天桥，"
    "高密度不对称商业楼，深处背面进站楼。阴雪昼光。禁止南北向边缘竖直马路。禁止松树。无人物，禁止文字。\n\n"
)


def build_prompt():
    style = load_sections(PROMPT_FILE, "整体风格")
    body = load_sections(PROMPT_FILE, "主提示词")
    return strip_prompt_spaces(REF_PREFIX + style + body)


def main():
    refs = [REF_FORECOURT, REF_PANORAMA]
    for path in refs:
        if not os.path.isfile(path):
            raise SystemExit(f"缺少参考图：{path}")

    client = get_client()
    prompt = build_prompt()
    size = fix_size("1824x1024")
    print(f"图生图：火车站站前过街全景（{size}）")
    for i, p in enumerate(refs, 1):
        print(f"  参考图{i}：{p}")
    print(f"  输出：{OUT_PATH}")
    print(f"  提示词长度：{len(prompt)} 字符")
    b64 = with_retry(
        lambda: image_to_image(client, prompt, size, refs)
    )
    save_png(b64, OUT_PATH)
    print(f"✓ 已保存：{OUT_PATH}")


if __name__ == "__main__":
    main()
