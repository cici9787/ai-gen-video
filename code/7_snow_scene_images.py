#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""批量生成扫雪老人场景图。

优先图生图（参考 S2_小区楼下全景.png），
图生图接口不可用时自动降级为文生图；也可用 --text-only 强制文生图。

用法示例：
    # 全量生成
    python 7_snow_scene_images.py

    # 只生成单张
    python 7_snow_scene_images.py --file 01_暴雪小区楼下全景.md

    # 强制文生图（图生图接口不稳定时）
    python 7_snow_scene_images.py --text-only

    # 关闭自动降级
    python 7_snow_scene_images.py --no-fallback

    # 设置重试次数
    python 7_snow_scene_images.py --retries 2
"""

import argparse
import os
import re
import time

from utils.image_gen import (
    clean_prompt,
    fix_size,
    get_client,
    image_to_image,
    save_png,
    text_to_image,
)

HERE = os.path.dirname(os.path.abspath(__file__))

PROMPTS_DIR = os.path.join(HERE, "../data/扫雪老人_场景图提示词")
OUT_DIR = os.path.join(HERE, "../data/扫雪老人_场景图")
BASE_REF_IMAGE = os.path.join(HERE, "../data/关键场景/场景图/S2_小区楼下全景.png")

SIZE = "1824x1024"
RETRY_DELAY = 10
REQUEST_TIMEOUT = 180

# 图生图提示词前缀：告知模型参考图的用途
SCENE_REF_PREFIX = (
    "【图生图参考】严格参照附件中的S2小区楼下全景参考图，"
    "保持相同的小区环境、楼体特征、外墙配色体系（浅暖灰米黄淡粉砖浅灰蓝）、"
    "诺兰式末日灾难片质感，在此基础上生成以下场景：\n\n"
)

# 文生图兜底前缀：将参考图特征用文字详细描述
TEXT_STYLE_PREFIX = (
    "【环境底色】中国北方城市普通居民小区，10层以上带电梯板式住宅楼，"
    "2000年代建成维护尚可，外墙浅暖灰米黄淡粉砖浅灰蓝，深绿色单元入口，"
    "2030年极寒暴雪封城，零下50度，低饱和冷蓝灰色调，柯达胶片末日灾难质感，"
    "暴雪明显但楼体轮廓清晰可辨，不要一片白雾，不要破败危房，无人物无文字。"
    "在此环境基础上生成以下场景：\n\n"
)


def extract_text_blocks(md_path):
    """从 md 文件提取 ```text 代码块，返回列表。"""
    with open(md_path, encoding="utf-8") as f:
        content = f.read()
    return re.findall(r"```text\s*\n(.*?)```", content, re.DOTALL)


def build_prompts(md_path):
    """返回 (edit_prompt, text_prompt)。"""
    blocks = extract_text_blocks(md_path)
    main = blocks[0].strip() if blocks else ""
    edit_prompt = clean_prompt(SCENE_REF_PREFIX + main)
    text_prompt = clean_prompt(TEXT_STYLE_PREFIX + main)
    return edit_prompt, text_prompt


def call_edit(client, edit_prompt, size):
    return image_to_image(client, edit_prompt, size, BASE_REF_IMAGE)


def call_generate(client, text_prompt, size):
    return text_to_image(client, text_prompt, size)


def generate_one(client, md_path, size, retries, text_only, no_fallback):
    edit_prompt, text_prompt = build_prompts(md_path)
    name = os.path.splitext(os.path.basename(md_path))[0]
    out_path = os.path.join(OUT_DIR, name + ".png")

    if text_only:
        print(f"  [文生图] {name}")
        b64 = _retry(lambda: call_generate(client, text_prompt, size), retries)
        mode = "文生图"
    else:
        print(f"  [图生图] {name}")
        b64 = None
        for attempt in range(1, retries + 2):
            try:
                b64 = call_edit(client, edit_prompt, size)
                break
            except Exception as exc:
                if attempt > retries:
                    if no_fallback:
                        raise
                    print(f"    ↳ 图生图失败，切换文生图兜底（{exc}）")
                    b64 = _retry(lambda: call_generate(client, text_prompt, size), retries)
                    mode = "文生图(兜底)"
                    break
                print(f"    ! 失败，{RETRY_DELAY}s 后重试（{attempt}/{retries}）：{exc}")
                time.sleep(RETRY_DELAY)
        else:
            mode = "图生图"
        if b64 is not None and "mode" not in dir():
            mode = "图生图"

    save_png(b64, out_path)
    print(f"  ✓ 已保存（{mode}）：{out_path}")


def _retry(fn, retries):
    for attempt in range(1, retries + 2):
        try:
            return fn()
        except Exception as exc:
            if attempt > retries:
                raise
            print(f"    ! 失败，{RETRY_DELAY}s 后重试（{attempt}/{retries}）：{exc}")
            time.sleep(RETRY_DELAY)


def main():
    parser = argparse.ArgumentParser(description="批量生成扫雪老人场景图")
    parser.add_argument("--file", help="只生成指定文件（文件名，如 01_暴雪小区楼下全景.md）")
    parser.add_argument("--retries", type=int, default=3, help="每张图重试次数（默认3）")
    parser.add_argument("--text-only", action="store_true", help="强制文生图，跳过图生图")
    parser.add_argument("--no-fallback", action="store_true", help="图生图失败时不自动降级文生图")
    args = parser.parse_args()

    if not args.text_only and not os.path.isfile(BASE_REF_IMAGE):
        print(f"⚠ 未找到参考图 {BASE_REF_IMAGE}，自动切换文生图模式")
        args.text_only = True

    os.makedirs(OUT_DIR, exist_ok=True)

    if args.file:
        md_files = [os.path.join(PROMPTS_DIR, args.file)]
    else:
        md_files = sorted(
            os.path.join(PROMPTS_DIR, f)
            for f in os.listdir(PROMPTS_DIR)
            if f.endswith(".md")
        )

    from openai import OpenAI
    from utils.image_gen import BASE_URL, get_api_key
    client = OpenAI(
        base_url=BASE_URL,
        api_key=get_api_key(),
        timeout=REQUEST_TIMEOUT,
    )

    size = fix_size(SIZE)
    print(f"尺寸：{size}，参考图：{'无（文生图）' if args.text_only else BASE_REF_IMAGE}")
    print(f"共 {len(md_files)} 张待生成\n")

    for md_path in md_files:
        if not os.path.isfile(md_path):
            print(f"  ✗ 找不到文件：{md_path}")
            continue
        generate_one(client, md_path, size, args.retries, args.text_only, args.no_fallback)

    print("\n全部完成。")


if __name__ == "__main__":
    main()
