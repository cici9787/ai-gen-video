#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""图生图生成 S2 小区楼下全景（参考 S2 小区航拍全景）。

图生图（edit）接口不可用时自动降级为文生图；也可用 --text-only 强制文生图。
"""

import argparse
import os

from utils.image_gen import (
    fix_size,
    generate_with_fallback,
    get_client,
    load_sections,
    resolve_path,
    save_png,
    strip_prompt_spaces,
)

HERE = os.path.dirname(os.path.abspath(__file__))

PROMPT_FILE = resolve_path("../data/关键场景/prompts/S2_小区楼下全景.txt", HERE)
REF_AERIAL = resolve_path("../data/关键场景/场景图/S2_小区航拍全景.png", HERE)
OUT_PATH = resolve_path("../data/关键场景/场景图/S2_小区楼下全景.png", HERE)

REF_PREFIX = (
    "【图生图·同一小区】严格参照附件航拍全景，保持同一北京住宅小区、"
    "同一浅暖灰米黄及淡粉砖浅灰蓝配色体系、同一至少10层板式楼、"
    "同一暴雪末日氛围与柯达胶片质感；仅将机位从高空航拍改为地面平视楼下全景，"
    "展现小区内部主路、两侧楼体立面、深绿单元门、积雪道路近景尺度。"
    "不要仍画成航拍俯视，不要换小区风格，不要换画风，不要楼号数字。\n\n"
)

SCENE_PREFIX = (
    "【地面楼下全景】18-24mm地面平视超广角，小区内部主路积雪，两侧10层以上楼体立面，"
    "深绿单元门，路边临停区，高清可读。"
    "【配色统一】浅暖灰米黄为主，全画面米黄浅暖灰淡粉砖浅灰蓝协调。"
    "【末日氛围】铅灰天空暴雪，空寂停滞。8K超清。\n\n"
)

# 文生图兜底前缀：把航拍参考图里的小区特征用文字详细描述出来，不提“附件”
TEXT_PREFIX = (
    "【纯文生图·小区楼下全景】中国北方一个普通城市居民小区内部，地面平视超广角全景，"
    "18-24mm。小区由密集的板式多层住宅楼组成，每栋10-12层带电梯，平行行列式排列，"
    "楼体细长、立面规整，外墙以浅暖灰、米黄、淡粉砖、浅灰蓝为主，深绿色单元门，"
    "2000年代建成、维护尚可、不破败。画面中央是小区内部主路，被厚积雪覆盖只压出窄窄车辙，"
    "两侧住宅楼立面沿透视纵深排列，楼前有路边临停车位、绿化带和电动车棚，均被厚雪覆盖，"
    "路灯在雪雾中发出冷白微光。铅灰天空暴雪纷飞，低饱和冷蓝灰色调，柯达胶片末日灾难片质感，"
    "暴雪明显但楼体轮廓、单元门、道路边界清晰可辨，不要一片白雾。"
    "不要航拍俯视，不要低层步梯楼、无电梯老破小、破败危房，不要楼号数字，不要可读文字，无人物。\n\n"
)


def build_edit_prompt():
    style = load_sections(PROMPT_FILE, "整体风格")
    body = load_sections(PROMPT_FILE, "主提示词")
    return strip_prompt_spaces(REF_PREFIX + SCENE_PREFIX + style + body)


def build_text_prompt():
    style = load_sections(PROMPT_FILE, "整体风格")
    body = load_sections(PROMPT_FILE, "主提示词")
    return strip_prompt_spaces(TEXT_PREFIX + style + body)


def main():
    parser = argparse.ArgumentParser(description="生成 S2 小区楼下全景（图生图，失败自动降级文生图）")
    parser.add_argument(
        "--text-only", action="store_true",
        help="跳过图生图，直接用文生图（图生图接口不可用时建议开启）",
    )
    args = parser.parse_args()

    if not args.text_only and not os.path.isfile(REF_AERIAL):
        raise SystemExit(f"缺少航拍参考图：{REF_AERIAL}\n请先运行：python 13_community_panorama.py")

    client = get_client()
    size = fix_size("1824x1024")
    edit_prompt = build_edit_prompt()
    text_prompt = build_text_prompt()

    if args.text_only:
        print(f"文生图：小区楼下全景 → {OUT_PATH}")
        print(f"提示词长度：{len(text_prompt)} 字符")
    else:
        print(f"图生图：小区楼下全景（参考 {REF_AERIAL}）→ {OUT_PATH}")
        print(f"提示词长度：图生图 {len(edit_prompt)} / 文生图兜底 {len(text_prompt)} 字符")

    b64, mode = generate_with_fallback(
        client, size,
        edit_prompt=edit_prompt,
        ref_paths=REF_AERIAL,
        text_prompt=text_prompt,
        text_only=args.text_only,
    )
    save_png(b64, OUT_PATH)
    print(f"✓ 已保存（{mode}）：{OUT_PATH}")


if __name__ == "__main__":
    main()
