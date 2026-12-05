#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""文生图/图生图生成 S2 九楼楼道场景参考图（gpt-image-2）。

默认文生图；可用 --ref 传入参考图做图生图（如窥视构图参考）。
"""

import argparse
import os

from utils.image_gen import (
    fix_size,
    get_client,
    image_to_image,
    load_sections,
    resolve_path,
    save_png,
    strip_prompt_spaces,
    text_to_image,
    with_retry,
)

HERE = os.path.dirname(os.path.abspath(__file__))

PROMPT_FILE = resolve_path("../data/关键场景/prompts/S2_9楼楼道.txt", HERE)
OUT_PATH = resolve_path("../data/关键场景/场景图/S2_9楼楼道.png", HERE)
DEFAULT_REF = resolve_path("../data/关键场景/场景图/S2_小区楼下全景.png", HERE)

SCENE_PREFIX = (
    "【九楼楼道·透视精确·必遵守】北京55号楼2单元9楼，中档商品房居民楼，米黄暖白墙面，9:16竖屏。"
    "★门的透视位置（核心）：镜头在走廊西端朝东拍摄，走廊是直廊有左墙右墙。"
    "近景：左墙(北)贴902门（大，门面朝右开，只见右侧立面），右墙(南)仅白色暖气片。"
    "深处约5米：左墙(北)贴901门（小，门面朝右开），右墙(南)贴903门（小，门面朝左开）——"
    "901在画面深处左侧，903在画面深处右侧，两门贴各自侧墙，隔走廊正对，绝非并排在端墙上正对镜头。"
    "三扇深棕色防盗门；浅灰小方砖地面薄冰；断电应急灯极弱暖黄光；门缝结霜；淡薄冷雾；空无一人。"
    "8K超清写实电影空镜。\n\n"
)

REF_PREFIX = (
    "【图生图·楼道空间】参照附件小区外景参考图的米黄色建筑色调，迁移到楼道内墙风格；"
    "墙面应为米黄暖白色（warm beige），与米黄砖墙外观配套，非冷灰白；"
    "保持中档商品房居民楼九楼走廊质感，无人物空镜，不要酒店或医院走廊。\n\n"
)


def build_prompt(text_only: bool) -> str:
    style = load_sections(PROMPT_FILE, "整体风格")
    body = load_sections(PROMPT_FILE, "主提示词")
    neg = load_sections(PROMPT_FILE, "负面提示词")
    core = strip_prompt_spaces(SCENE_PREFIX + style + body)
    if neg:
        core += strip_prompt_spaces(neg)
    return core


def main() -> None:
    parser = argparse.ArgumentParser(description="生成 S2 九楼楼道场景参考图")
    parser.add_argument("--text-only", action="store_true", help="强制文生图，不使用参考图")
    parser.add_argument("--ref", default=None, help=f"图生图参考图，默认 {DEFAULT_REF}")
    parser.add_argument("--output", default=OUT_PATH, help="输出路径")
    parser.add_argument("--size", default="1024x1824", help="默认 9:16 竖屏")
    parser.add_argument("--retries", type=int, default=3, help="失败重试次数")
    args = parser.parse_args()

    client = get_client()
    size = fix_size(args.size)
    out_path = args.output if os.path.isabs(args.output) else resolve_path(args.output, HERE)

    ref_path = None
    if not args.text_only:
        ref_path = args.ref or DEFAULT_REF
        if not os.path.isfile(ref_path):
            print(f"! 参考图不存在，降级文生图：{ref_path}")
            ref_path = None

    prompt = build_prompt(text_only=ref_path is None)
    prefix = REF_PREFIX if ref_path else ""

    print(f"生成九楼楼道场景（{size}）→ {out_path}")
    print(f"模式：{'文生图' if ref_path is None else '图生图'}")
    if ref_path:
        print(f"参考图：{ref_path}")
    print(f"提示词长度：{len(prefix + prompt)} 字符")

    full_prompt = prefix + prompt

    def _generate():
        if ref_path:
            try:
                return image_to_image(client, full_prompt, size, ref_path)
            except Exception as exc:
                print(f"  ! 图生图失败，降级文生图：{exc}")
        return text_to_image(client, full_prompt, size)

    b64 = with_retry(_generate, retries=args.retries)
    save_png(b64, out_path)
    mode = "图生图" if ref_path else "文生图"
    print(f"✓ 已保存（{mode}）：{out_path}")


if __name__ == "__main__":
    main()
