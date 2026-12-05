#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成 902 / 903 防盗门道具图（图生图）。
参考图：9楼楼道斜对角版.png，提取楼道防盗门造型，生成单独的门道具定妆照。

运行：
    export MODEL_API_KEY=sk-你的key
    cd code

    # 默认同时生成 902、903 两扇门
    python 22_door_props.py

    # 只生成某一扇（可选）
    python 22_door_props.py --door 902
    python 22_door_props.py --door 903
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from utils.image_gen import fix_size, get_client, image_to_image, save_png

HERE = os.path.dirname(os.path.abspath(__file__))
REF_IMG = os.path.join(HERE, "../data/定妆照/pic2/9楼楼道斜对角版.png")
OUT_DIR = os.path.join(HERE, "../data/定妆照/pic2")
SIZE = "1024x1824"

# 两扇门共用同一套描述，仅门牌数字不同
BASE_PROMPT = (
    "【场景道具参考】严格参照附件参考图中的楼道防盗门造型，提取门板款式、颜色、把手位置、门框结构和表面纹理，"
    "生成该防盗门的独立道具定妆照，用于 AI 视频生成时锁定门的视觉样式。\n\n"
    "写实主义风格，纪实摄影质感，冷青灰色调，轻微胶片颗粒，真实可信，无卡通、无艺术滤镜。"
    "白色或中性灰纯色背景，正面平视视角，仅展示一扇防盗门，门板完整居中，无人物、无多余道具。"
    "902 与 903 两扇门必须完全一致：同款深棕色防盗门、同款金属把手、同款门框、同款薄冰霜覆盖程度、"
    "同款磨损痕迹与结冰状态，两图之间除门牌数字外不得有任何视觉差异。"
    "门板表面覆盖均匀薄冰霜，金属把手微结冰，门缝边缘有薄冰痕迹，体现极寒断电环境。"
    "门框四周略有结冰墙面，参照参考图楼道墙面风格。"
    "门牌号规则：仅在门板正上方安装一块金属门牌，上面清晰可读地写着大号黑色数字；"
    "门牌必须固定在门上，字体端正、对比度高、一眼可辨；"
    "禁止在墙面、门框、背景或画面任何其他位置出现门牌号、数字、文字或标识。"
)

DOOR_NUMBERS = {
    "902": "902",
    "903": "903",
}


def build_prompt(door_num: str) -> str:
    return (
        BASE_PROMPT +
        f"本图门牌数字必须是'{DOOR_NUMBERS[door_num]}'，只出现在门板上方那一块金属门牌上，其他地方不得出现任何数字。"
    )


def gen_door(client, door_num: str, size: str, out_dir: str):
    prompt = build_prompt(door_num)
    out_path = os.path.join(out_dir, f"{door_num}大门.png")
    print(f"\n生成 {door_num} 大门……")
    print(f"  参考图：{REF_IMG}")
    print(f"  输出：{out_path}")
    b64 = image_to_image(client, prompt, size, REF_IMG)
    save_png(b64, out_path)
    print(f"✓ 已保存：{out_path}")


def main():
    parser = argparse.ArgumentParser(description="生成 902/903 防盗门道具图")
    parser.add_argument(
        "--door", nargs="+", choices=["902", "903"], default=["902", "903"],
        help="要生成的门号，可传 902、903 或两者（默认同时生成）",
    )
    parser.add_argument("--size", default=SIZE, help=f"图片尺寸，默认 {SIZE}")
    parser.add_argument("--out-dir", default=OUT_DIR, help=f"输出目录，默认 {OUT_DIR}")
    args = parser.parse_args()

    if not os.path.isfile(REF_IMG):
        raise SystemExit(f"参考图不存在：{REF_IMG}")

    client = get_client()
    size = fix_size(args.size)

    for door in args.door:
        gen_door(client, door, size, args.out_dir)

    print("\n全部完成。")


if __name__ == "__main__":
    main()
