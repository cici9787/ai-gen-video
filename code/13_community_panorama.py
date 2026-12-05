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
    "【高清可读·最高优先级】8K超清细节锐利，小区楼群主体清晰可辨，每栋楼轮廓外墙窗户可读；"
    "暴雪氛围在天空和远处，雨雪雾不遮挡主体，不要一片白茫茫看不清楼。"
    "【楼群密度】2-3个紧邻小区，6-8排每排4-6栋，合计至少30栋以上住宅楼入画；"
    "围墙外更多楼群连绵，密集饱满，不要稀疏空荡。"
    "【正常楼间距排列】平行行列式，楼间正常间距清晰独栋，不要回字形不要空心方阵。"
    "【配色统一】中心浅暖灰米黄；围墙外及远处楼群同样有米黄浅暖灰淡粉砖浅灰蓝外墙，"
    "全画面低饱和协调，不要只有中心有颜色周边全灰。"
    "【楼体】每栋至少10层，墙面无楼号无数字。禁止红色55数字。"
    "【周边建成区】围墙外紧邻其他楼群，不是空地。"
    "【末日极寒灾难片】铅灰天空暴雪氛围，远处白雾渐隐，主体清晰。高清8K。\n\n"
)

LIGHT_PREFIX = (
    "【打光】全画面楼体暖色瓷砖系可辨；铅灰天空冷蓝灰；暴雪氛围不遮挡楼体。"
    "【画面】配色统一北京小区航拍+末日暴雪氛围。\n\n"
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
