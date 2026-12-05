#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""文生图：站前路边「家长 + 小孩」彩色素描定妆（镜号 08–09 用）。

一人一张，纯白底彩铅素描风格，与女主素描版画风统一。

用法：
  python 19_station_parent_child_sketch.py           # 全部
  python 19_station_parent_child_sketch.py --only 家长  # 仅家长
  python 19_station_parent_child_sketch.py --only 小孩  # 仅小孩
"""

import argparse
import os
import shutil

from utils.image_gen import (
    fix_size,
    get_client,
    load_prompt_file,
    resolve_path,
    save_png,
    strip_prompt_spaces,
    text_to_image,
    with_retry,
)

HERE = os.path.dirname(os.path.abspath(__file__))
PROMPTS = os.path.join(resolve_path("../data/定妆照/prompts", HERE))
OUT_DIR = resolve_path("../data/定妆照/pic", HERE)
FRAMES_DIR = resolve_path("../video_promt/frames_compare", HERE)
SIZE = "2048x3072"

PREFIX = (
    "【站前母女定妆·统一彩铅画风】母亲与女儿须为同一画师、同一套彩铅素描技法："
    "手绘彩铅+薄水彩淡染，可见笔触与纸本纤维纹理，交叉排线塑体积，"
    "低饱和暖灰色调，线条与留白比例一致；纯白干净背景；"
    "非照片写实、非3D、非动漫、非蜡笔卡通。\n\n"
)

STEPS = [
    {
        "prompt_file": "13_站前家长彩色素描.txt",
        "out": "站前家长彩色素描.png",
        "label": "站前家长",
    },
    {
        "prompt_file": "14_站前小孩彩色素描.txt",
        "out": "站前小孩彩色素描.png",
        "label": "站前小孩",
    },
]


def main():
    parser = argparse.ArgumentParser(description="生成站前家长/小孩彩色素描定妆")
    parser.add_argument(
        "--only",
        choices=["家长", "小孩"],
        help="仅生成指定角色",
    )
    args = parser.parse_args()

    client = get_client()
    size = fix_size(SIZE)
    steps = STEPS
    if args.only:
        steps = [s for s in STEPS if args.only in s["label"]]
        if not steps:
            raise SystemExit(f"未找到角色：{args.only}")

    for step in steps:
        prompt_path = os.path.join(PROMPTS, step["prompt_file"])
        out_path = os.path.join(OUT_DIR, step["out"])
        body = load_prompt_file(prompt_path)
        prompt = strip_prompt_spaces(PREFIX + body)
        print(f"生成 {step['label']} 彩色素描……")
        print(f"  提示词：{prompt_path}")
        print(f"  输出：{out_path}")
        b64 = with_retry(lambda p=prompt: text_to_image(client, p, size))
        save_png(b64, out_path)
        frames_path = os.path.join(FRAMES_DIR, step["out"])
        shutil.copy2(out_path, frames_path)
        print(f"  ✓ 已保存：{out_path}")
        print(f"  ✓ 已同步：{frames_path}")

    done = "、".join(s["label"] for s in steps)
    print(f"完成：{done} 彩色素描定妆")


if __name__ == "__main__":
    main()
