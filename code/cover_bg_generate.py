#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
调用 gpt-image-2 生成统一封面背景图（9:16）。

用法：
    export MODEL_API_KEY=sk-你的key
    cd code
    python cover_bg_generate.py
"""

import os

from PIL import Image

from utils.image_gen import (
    fix_size,
    get_client,
    image_to_image,
    load_prompt_file,
    resolve_path,
    save_png,
    text_to_image,
    with_retry,
)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))

PROMPT_FILE = resolve_path("../data/封面/bg_prompts/cover_main_prompt.txt", HERE)
SWAP_PROMPT_FILE = resolve_path("../data/封面/bg_prompts/cover_swap_lead_prompt.txt", HERE)
SCENE_REF = resolve_path("../data/关键场景/场景图/室外暴雪城市.jpeg", HERE)
BASE_COVER = resolve_path("../data/封面/cover_bg_main.png", HERE)
LEAD_REF = resolve_path("../data/定妆照/pic/女主角.png", HERE)
LEAD_REF_JPG = resolve_path("../data/封面/cover_lead_ref.jpg", HERE)
OUT_PATH = resolve_path("../data/封面/cover_bg_main.png", HERE)
SIZE = "1024x1824"

CHAR_PREFIX = (
    "【角色参考】严格参照附件女主角定妆照：同一张脸、同一长发、同一浅蓝羽绒服、同一米色围巾。"
    "按提示词调整构图、表情和场景，不要换脸。\n\n"
)


def ensure_lead_jpg():
    """把女主 PNG 转成 JPEG 参考图，避免部分接口对 PNG 参考图不稳定。"""
    Image.open(LEAD_REF).convert("RGB").save(LEAD_REF_JPG, quality=94)
    return LEAD_REF_JPG


def generate(swap_lead=False):
    client = get_client()
    size = fix_size(SIZE)

    if swap_lead:
        prompt = load_prompt_file(SWAP_PROMPT_FILE)
        refs = [BASE_COVER, LEAD_REF]
        label = "换女主（其余不动）"
    else:
        lead_ref = ensure_lead_jpg()
        prompt = CHAR_PREFIX + load_prompt_file(PROMPT_FILE)
        refs = lead_ref
        label = "统一主封面（重新生成）"

    print(f"\n── {label} ──")
    for i, p in enumerate(refs if isinstance(refs, list) else [refs], 1):
        print(f"  参考图{i}：{p}")
    print(f"  输出：{OUT_PATH}")
    print(f"  提示词长度：{len(prompt)} 字符")

    def _call():
        try:
            return image_to_image(client, prompt, size, refs)
        except Exception as exc:
            if swap_lead:
                print(f"  ! 双图失败，改用单图（封面底图）重试：{type(exc).__name__}")
                return image_to_image(client, prompt, size, BASE_COVER)
            print(f"  ! 女主参考图失败，改用场景参考图：{type(exc).__name__}")
            try:
                return image_to_image(client, prompt, size, SCENE_REF)
            except Exception as exc2:
                print(f"  ! 降级文生图：{type(exc2).__name__}")
                return text_to_image(client, prompt, size)

    b64 = with_retry(_call, retries=3, delay=3)
    save_png(b64, OUT_PATH)
    print(f"✓ 已保存：{OUT_PATH}")


def main():
    import argparse
    parser = argparse.ArgumentParser(description="生成统一封面背景图")
    parser.add_argument("--swap-lead", action="store_true",
                        help="只把封面中间人物换成女主角.png，其余不动")
    args = parser.parse_args()

    if args.swap_lead:
        for p in (SWAP_PROMPT_FILE, BASE_COVER, LEAD_REF):
            if not os.path.isfile(p):
                raise SystemExit(f"文件不存在：{p}")
    else:
        for p in (PROMPT_FILE, LEAD_REF):
            if not os.path.isfile(p):
                raise SystemExit(f"文件不存在：{p}")
    generate(swap_lead=args.swap_lead)


if __name__ == "__main__":
    main()
