#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""批量生成扫雪老人角色图（纯白背景，人物+道具，无场景）。

用法示例：
    # 全量生成
    python 8_snow_character_images.py

    # 只生成单张
    python 8_snow_character_images.py --file 01_扫雪老人.md

    # 设置重试次数
    python 8_snow_character_images.py --retries 2
"""

import argparse
import os
import re
import time

from utils.image_gen import (
    clean_prompt,
    fix_size,
    get_client,
    save_png,
    text_to_image,
    BASE_URL,
    get_api_key,
)
from openai import OpenAI

HERE = os.path.dirname(os.path.abspath(__file__))

PROMPTS_DIR = os.path.join(HERE, "../data/扫雪老人_角色图提示词")
OUT_DIR = os.path.join(HERE, "../data/扫雪老人_角色图")

SIZE = "1024x1536"   # 2:3 竖屏（API 支持的最接近 9:16 尺寸）
RETRY_DELAY = 10
REQUEST_TIMEOUT = 180

# 统一前缀：强调白背景 + 人物道具单独呈现
CHAR_PREFIX = (
    "【纯白背景·人物道具单独】画面背景为纯白，人物与手持道具完整呈现，"
    "不绘制任何场景、建筑、地面或环境；人物全身照，头发眉毛衣物上可有残雪霜花体现极寒感。"
    "【画风】诺兰式末日灾难片写实质感，柯达胶片细腻颗粒，低饱和冷蓝灰色调。\n\n"
)


def extract_first_text_block(md_path):
    """提取 md 文件第一个 ```text 代码块内容。"""
    with open(md_path, encoding="utf-8") as f:
        content = f.read()
    blocks = re.findall(r"```text\s*\n(.*?)```", content, re.DOTALL)
    return blocks[0].strip() if blocks else ""


def build_prompt(md_path):
    main = extract_first_text_block(md_path)
    return clean_prompt(CHAR_PREFIX + main)


def _retry(fn, retries):
    for attempt in range(1, retries + 2):
        try:
            return fn()
        except Exception as exc:
            if attempt > retries:
                raise
            print(f"    ! 失败，{RETRY_DELAY}s 后重试（{attempt}/{retries}）：{exc}")
            time.sleep(RETRY_DELAY)


def generate_one(client, md_path, size, retries):
    prompt = build_prompt(md_path)
    name = os.path.splitext(os.path.basename(md_path))[0]
    out_path = os.path.join(OUT_DIR, name + ".png")
    print(f"  [文生图] {name}")
    b64 = _retry(lambda: text_to_image(client, prompt, size), retries)
    save_png(b64, out_path)
    print(f"  ✓ 已保存：{out_path}")


def main():
    parser = argparse.ArgumentParser(description="批量生成扫雪老人角色图（纯白背景）")
    parser.add_argument("--file", help="只生成指定文件（文件名，如 01_扫雪老人.md）")
    parser.add_argument("--retries", type=int, default=3, help="每张图重试次数（默认3）")
    args = parser.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)

    if args.file:
        md_files = [os.path.join(PROMPTS_DIR, args.file)]
    else:
        md_files = sorted(
            os.path.join(PROMPTS_DIR, f)
            for f in os.listdir(PROMPTS_DIR)
            if f.endswith(".md")
        )

    client = OpenAI(
        base_url=BASE_URL,
        api_key=get_api_key(),
        timeout=REQUEST_TIMEOUT,
    )

    size = fix_size(SIZE)
    print(f"尺寸：{size}，共 {len(md_files)} 张待生成\n")

    for md_path in md_files:
        if not os.path.isfile(md_path):
            print(f"  ✗ 找不到文件：{md_path}")
            continue
        generate_one(client, md_path, size, args.retries)

    print("\n全部完成。")


if __name__ == "__main__":
    main()
