#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""图生图生成女主角正面侧面背面三面定妆照（单张图并列）。"""

import os

from utils.image_gen import (
    fix_size,
    get_client,
    image_to_image,
    load_prompt_file,
    resolve_path,
    save_png,
    strip_prompt_spaces,
    with_retry,
)

HERE = os.path.dirname(os.path.abspath(__file__))

REF_IMG = resolve_path("../data/定妆照/pic/女主角.png", HERE)
PROMPT_FILE = resolve_path("../data/定妆照/prompts/定妆照正反两面.txt", HERE)
OUT_PATH = resolve_path("../data/定妆照/pic/女主_三面.png", HERE)

REF_PREFIX = (
    "【角色参考】严格参照附件参考图，保持同一张脸、同一发型、同一浅蓝灰羽绒服、"
    "米白围巾、深色裤靴，人物形象百分百不变。在同一张图内生成正面、侧面、背面三面，不要换脸。\n\n"
)


def build_prompt():
    body = load_prompt_file(PROMPT_FILE)
    return strip_prompt_spaces(REF_PREFIX + body)


def main():
    if not os.path.isfile(REF_IMG):
        raise SystemExit(f"缺少参考图：{REF_IMG}")

    client = get_client()
    prompt = build_prompt()
    size = fix_size("1824x1024")

    print("生成女主角三面定妆照……")
    print(f"  参考图：{REF_IMG}")
    print(f"  输出：{OUT_PATH}")
    b64 = with_retry(lambda: image_to_image(client, prompt, size, REF_IMG))
    save_png(b64, OUT_PATH)
    print(f"✓ 已保存：{OUT_PATH}")


if __name__ == "__main__":
    main()
