#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""文生图生成 903 老太太家全景（独立脚本，暖黄室内打光）。

注：剧本修改3当前版本暂不使用此场景，需要时再运行。
"""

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

PROMPT_FILE = resolve_path("../data/关键场景/prompts/S1_903老太太家全景.txt", HERE)
OUT_PATH = resolve_path("../data/关键场景/场景图/S1_903老太太家全景.png", HERE)

# 户型、极寒窗外、物资与全家福置顶
PROPS_PREFIX = (
    "【户型·必遵守】两室一厅约92㎡，比902大约一倍、空间开阔；客厅与餐厅分开独立；"
    "左=玄关门厨房入口，中左=客厅全家福，中右=独立餐厅方桌，右=卧室两扇门。"
    "【窗外·极寒必现】客厅主卧次卧结霜窗外均须猛烈暴雪、极寒雪夜、深蓝灰天空，零下五十度灾难感。"
    "【极寒物资·整齐】暖宝宝、电热毯、储水、方便面罐头药品齐全；厨房玄关客厅主卧均有，贴墙整齐码放。"
    "【客厅·必有电视】木质电视柜+老式液晶电视，对面或侧对沙发；柜旁可放1-2盒暖宝宝。"
    "【全家福·5人】前排老太太(左)老爷爷(右)孙女(中)，后排儿子(左)儿媳妇(右)。"
    "禁止客餐厅一体、禁止小米、禁止毛衣。高清写实8K。\n\n"
)

# 打光单独写在脚本里，只拼主提示词，避免与 txt 里多层光影描述叠加出怪光
LIGHT_PREFIX = (
    "【打光】8K超清写实室内摄影，暴雪极寒夜，电力暖气正常。"
    "室内暖黄吸顶灯均匀照明；结霜窗外猛烈暴雪与深蓝灰极寒夜空，窗边青白冷反光；"
    "室内外冷暖对照强烈，不要普通冬夜窗外。"
    "【画面】16:9超广角：客厅老电视、极寒物资整齐、窗外暴雪，全家福5人。\n\n"
)


def build_prompt():
    style = load_sections(PROMPT_FILE, "整体风格")
    body = load_sections(PROMPT_FILE, "主提示词")
    return strip_prompt_spaces(PROPS_PREFIX + LIGHT_PREFIX + style + body)


def main():
    client = get_client()
    prompt = build_prompt()
    size = fix_size("1824x1024")
    print(f"文生图：老太太家全景（{size}）→ {OUT_PATH}")
    print(f"提示词长度：{len(prompt)} 字符")
    b64 = with_retry(lambda: text_to_image(client, prompt, size))
    save_png(b64, OUT_PATH)
    print(f"✓ 已保存：{OUT_PATH}")


if __name__ == "__main__":
    main()
