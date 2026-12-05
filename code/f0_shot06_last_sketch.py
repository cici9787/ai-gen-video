#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""镜号 06 尾帧：将视频抽帧写实图转为高清彩色素描成帧。

输入：1集06号_last.png（写实尾帧，保留不覆盖）
输出：1集06号_last_彩色素描.png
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
DATA = resolve_path("../data", HERE)
FRAMES = resolve_path("../video_promt/frames_compare", HERE)

SRC = os.path.join(FRAMES, "1集06号_last.png")
OUT = os.path.join(FRAMES, "1集06号_last_彩色素描.png")
REF_HEROINE = os.path.join(DATA, "定妆照/pic/女主素描版.png")
PROMPT_FILE = os.path.join(DATA, "关键场景/prompts/1集06号_last_彩色素描.txt")
SIZE = "2048x3072"

PREFIX = (
    "【双参考图生图·彩色素描身份锚点】输出必须为高清彩色素描分镜稿：手绘彩铅质感，"
    "可见笔触与纸本纹理，低饱和冷蓝灰雪景色调，单画面不分格，非照片写实、非3D。"
    "第一张为构图与动作主参考，严格锁定机位、景别、人物站位、扶人动作与背景空间；"
    "第二张为女主角彩铅定妆照，严格锁定同一五官脸型、浅蓝灰长款羽绒服、米色/白色围巾、"
    "服装款式与颜色必须与定妆照完全一致。"
    "女主全程携带同一只黑色拉杆箱，本帧须停在膝侧脚边可见，禁止丢箱。"
    "室内禁止吐白气。仅转画风为彩色素描，禁止换脸换衣换轴。\n\n"
)


def build_prompt():
    body = load_prompt_file(PROMPT_FILE)
    return strip_prompt_spaces(PREFIX + body)


def main():
    if not os.path.isfile(SRC):
        raise SystemExit(f"缺少源图：{SRC}")
    if not os.path.isfile(REF_HEROINE):
        raise SystemExit(f"缺少彩铅定妆照：{REF_HEROINE}")

    client = get_client()
    size = fix_size(SIZE)
    refs = [SRC, REF_HEROINE]
    prompt = build_prompt()

    print("镜号06尾帧 → 高清彩色素描")
    print(f"  输入: {SRC}")
    print(f"  参考: {os.path.basename(REF_HEROINE)}")
    print(f"  输出: {OUT}")
    b64 = with_retry(lambda: image_to_image(client, prompt, size, refs))
    save_png(b64, OUT)
    print(f"✓ 已保存：{OUT}")


if __name__ == "__main__":
    main()
