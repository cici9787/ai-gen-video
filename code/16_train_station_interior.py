#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""图生图生成 B1 火车站候车大厅内景（对应分镜3-01 镜头02-07）。"""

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

PROMPT_FILE = resolve_path("../data/关键场景/prompts/B1_火车站候车大厅.txt", HERE)
REF_EXTERIOR = resolve_path("../data/关键场景/场景图/B1_火车站全景.png", HERE)
REF_GATES = resolve_path("../data/关键场景/参考图/候车大厅检票口参考.png", HERE)
REF_GATE_UNIT = resolve_path("../data/关键场景/参考图/候车大厅单检票口参考.png", HERE)
OUT_PATH = resolve_path("../data/关键场景/场景图/B1_火车站候车大厅.png", HERE)

REF_PREFIX = (
    "【图生图·三参考】第一张定红墙绿瓦色调；第二张定多检票口成排布局；"
    "第三张定单组检票口模块：LED屏+闸机+前方排队区。"
    "每个检票口前方都要密集蓝色候车椅，椅子要多。无主角，禁止文字。\n\n"
)

SCENE_PREFIX = (
    "【室内·最高优先级】左右各8组以上检票口；每一组检票口前大片密集蓝色候车椅，"
    "椅子铺满通道两侧，中央只留宽通道。椅子要多。无主角。\n\n"
)


def build_prompt():
    style = load_sections(PROMPT_FILE, "整体风格")
    body = load_sections(PROMPT_FILE, "主提示词")
    return strip_prompt_spaces(REF_PREFIX + SCENE_PREFIX + style + body)


def main():
    refs = [REF_EXTERIOR, REF_GATES, REF_GATE_UNIT]
    for path in refs:
        if not os.path.isfile(path):
            raise SystemExit(f"缺少参考图：{path}")

    client = get_client()
    prompt = build_prompt()
    size = fix_size("1824x1024")
    print(f"图生图：火车站候车大厅")
    for i, ref in enumerate(refs, 1):
        print(f"  参考图{i}：{ref}")
    print(f"  输出：{OUT_PATH}")
    print(f"  提示词长度：{len(prompt)} 字符")
    b64 = with_retry(lambda: image_to_image(client, prompt, size, refs))
    save_png(b64, OUT_PATH)
    print(f"✓ 已保存：{OUT_PATH}")


if __name__ == "__main__":
    main()
