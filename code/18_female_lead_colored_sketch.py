#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""图生图：将女主角.png 转为高清高还原彩色素描定妆照。

彩色素描版作为视频参考身份锚点，后续须能据此还原写实女主角.png，
故强调构图、比例、五官与服装结构的逐像素对齐。
"""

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
PROMPT_FILE = resolve_path("../data/定妆照/prompts/女主角彩色素描.txt", HERE)
OUT_PATH = resolve_path("../data/定妆照/pic/女主素描版.png", HERE)
SIZE = "2048x3072"  # 9:16 高清，便于视频侧还原写实细节

REF_PREFIX = (
    "【角色参考·彩色素描身份锚点】严格参照附件写实参考图，输出高清彩色素描定妆照。"
    "本图须作为视频参考生图的身份锚点，后续可逆还原为同一写实人物，"
    "因此必须百分百保持：同一张脸、同一五官比例、同一发型走向、"
    "同一浅蓝灰长款羽绒服（半开拉链/毛领/绗缝）、米白围巾（对称垂落/流苏）、"
    "深藏青冬裤、黑色系带雪地靴、正面全身站姿与人物占画比例。"
    "手绘彩铅质感，可见笔触与纸本纹理，细节精细生动、结构准确、高还原度；"
    "仅转画风为彩色素描，禁止换脸换衣改姿势改比例，非照片写实、非3D、非动漫。\n\n"
)


def build_prompt():
    body = load_prompt_file(PROMPT_FILE)
    return strip_prompt_spaces(REF_PREFIX + body)


def main():
    if not os.path.isfile(REF_IMG):
        raise SystemExit(f"缺少参考图：{REF_IMG}")

    client = get_client()
    prompt = build_prompt()
    size = fix_size(SIZE)

    print("生成女主角彩色素描版（高清身份锚点）……")
    print(f"  参考图：{REF_IMG}")
    print(f"  输出：{OUT_PATH}")
    b64 = with_retry(lambda: image_to_image(client, prompt, size, REF_IMG))
    save_png(b64, OUT_PATH)
    print(f"✓ 已保存：{OUT_PATH}")


if __name__ == "__main__":
    main()
