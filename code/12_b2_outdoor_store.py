#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""文生图生成 B2 户外用品店全景（购物动线+实拍布局，末日灾难大片）。"""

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

PROMPT_FILE = resolve_path("../data/关键场景/prompts/B2_户外用品店.txt", HERE)
OUT_PATH = resolve_path("../data/关键场景/场景图/B2_户外用品店.png", HERE)

STORE_PREFIX = (
    "【购物实拍布局·最高优先级】宽主通道2米+推车通行；右装备区睡袋、卡式炉气罐、"
    "手套密封胶消防斧、帐篷发电机太阳能板各货架由近及远；中景1-1.5米可及层；"
    "空购物车停睡袋货架前；右前景收银台；门口装货区待搬物资。左服装区半空。"
    "【超大超满超亮】3000-5000㎡，20排货架纵深，灯火通明。"
    "【女主采购15项全须有】+帐篷防潮垫彩盒摞放（不吊空中）。"
    "【末日氛围】门外暴雪车灯、结霜玻璃、门口雪水脚印、收银台暖光。高清8K。\n\n"
)

LIGHT_PREFIX = (
    "【打光】冷白顶灯照亮装备主采区中景，方便实拍；收银台暖黄台灯；门外暴雪车灯。"
    "【画面】14-18mm中轴通道：分区清晰购物动线+震撼大店+明亮冷白灯+门外暴雪。\n\n"
)


def build_prompt():
    style = load_sections(PROMPT_FILE, "整体风格")
    body = load_sections(PROMPT_FILE, "主提示词")
    return strip_prompt_spaces(STORE_PREFIX + LIGHT_PREFIX + style + body)


def main():
    client = get_client()
    prompt = build_prompt()
    size = fix_size("1824x1024")
    print(f"文生图：户外用品店（{size}）→ {OUT_PATH}")
    print(f"提示词长度：{len(prompt)} 字符")
    b64 = with_retry(lambda: text_to_image(client, prompt, size))
    save_png(b64, OUT_PATH)
    print(f"✓ 已保存：{OUT_PATH}")


if __name__ == "__main__":
    main()
