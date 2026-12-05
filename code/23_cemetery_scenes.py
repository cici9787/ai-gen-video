#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
重新生成 EP3 墓园终章所需墓地场景图（图生图）。
墓园与墓碑必须属于同一短剧、同一纪念园视觉，默认先出墓园，再双参考生成墓碑。

运行：
    export MODEL_API_KEY=sk-你的key
    cd code

    # 默认：先墓园 → 再墓碑（双参考锁定一致）
    python 23_cemetery_scenes.py

    # 只生成某一类
    python 23_cemetery_scenes.py --scene cemetery
    python 23_cemetery_scenes.py --scene tombstone
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from utils.image_gen import fix_size, get_client, image_to_image, save_png

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "../data/定妆照/pic2")
SIZE = "1024x1824"

CEMETERY_FILE = "墓园.png"
TOMBSTONE_FILE = "墓碑.png"

# 同一短剧视觉锁定（墓园 + 墓碑共用）
VISUAL_LOCK = (
    "同一短剧、同一高端纪念园、同一套视觉必须严格一致："
    "同款浅灰/浅米石材、同款浅色步道、同款修剪松柏与冬青、"
    "同款冬日金色暖光、同款色温与胶片颗粒、同款高级秩序感。"
)

RELIGION_NEGATIVE = (
    "墓园和墓碑必须是现代中式纪念园视觉，禁止任何天主教/基督教标志："
    "禁止十字架、十字墓碑、教堂、尖顶教堂、圣母像、耶稣像、神父、修女、"
    "天使雕像、圣经、玫瑰窗、宗教符号、宗教浮雕。"
)

STYLE_PREFIX = (
    "【场景道具参考】在照片级写实主义前提下重新生成，用于 Vidu 锁定场景造型。\n\n"
    "9:16 竖屏，高端纪实摄影，IMAX 电影级画面，中国一线城市近郊高端纪念园，"
    "冬日午后金色暖光，柔和侧逆光，色温偏暖，层次丰富，轻微胶片颗粒。"
    f"{VISUAL_LOCK}"
    f"{RELIGION_NEGATIVE}"
    "温情治愈大结局，绝不阴森、绝不廉价、无卡通、无人物、无水印。"
)

MULTI_REF_PREFIX = (
    "【场景参考】严格参照附件参考图。"
    "第一张是墓园环境与光影主参考，必须锁定同款石材、步道、植被、天空、色温；"
    "第二张只辅助墓碑构图与景别，不得改变第一张的环境风格。"
    f"{VISUAL_LOCK}\n\n"
    f"{RELIGION_NEGATIVE}\n\n"
)

SCENES = {
    "cemetery": {
        "name": "墓园外景",
        "output": CEMETERY_FILE,
        "prompt": (
            STYLE_PREFIX +
            "高端纪念园远景空镜：开阔整洁、秩序感强，浅色石材步道与半融薄雪，"
            "两侧修剪整齐的松柏与冬青，灰白与浅米色高级墓碑疏朗排列，空间留白高级。"
            "墓碑必须是现代中式纪念园简洁石碑，顶部平直或圆角，不得生成十字架造型。"
            "冬日金色暖阳斜照，天空干净明亮，适合大结局人物缓步离开的温情回望。"
            "这是本短剧墓园场景的主设定图，后续墓碑必须与此图完全同一视觉。"
            "禁止可读文字、墓碑铭文、路牌、横幅或数字标识。"
        ),
    },
    "tombstone": {
        "name": "墓碑近景",
        "output": TOMBSTONE_FILE,
        "prompt": (
            MULTI_REF_PREFIX +
            STYLE_PREFIX +
            "单块高端墓碑中近景：墓碑居中，石材必须与第一张墓园参考图同款浅灰/浅米高级花岗岩，"
            "表面精细打磨，边缘简洁现代，顶部平直或圆角，不得是十字架造型，被同款金色暖光照亮。"
            "墓前为同款浅色石材地面与少量半融薄雪，背景虚化为第一张参考图同款纪念园远景。"
            "这是 903 玉兰老太太墓前的墓碑，就位于第一张墓园图所展示的同一片纪念园中，"
            "高级、安静、有尊严，与墓园图必须像同一镜头体系下的近景与远景。"
            "墓碑表面可有模糊凹刻，但铭文不可读；禁止人物、花圈标语、可读文字。"
        ),
    },
}


def gen_cemetery(client, size: str, out_dir: str):
    cfg = SCENES["cemetery"]
    ref_path = os.path.join(out_dir, CEMETERY_FILE)
    out_path = os.path.join(out_dir, cfg["output"])

    if not os.path.isfile(ref_path):
        raise SystemExit(f"参考图不存在：{ref_path}")

    print(f"\n生成 {cfg['name']}……")
    print(f"  参考图：{ref_path}")
    print(f"  输出：{out_path}")

    b64 = image_to_image(client, cfg["prompt"], size, ref_path)
    save_png(b64, out_path)
    print(f"✓ 已保存：{out_path}")
    return out_path


def gen_tombstone(client, size: str, out_dir: str, cemetery_path: str):
    cfg = SCENES["tombstone"]
    tomb_ref = os.path.join(out_dir, TOMBSTONE_FILE)
    out_path = os.path.join(out_dir, cfg["output"])

    if not os.path.isfile(cemetery_path):
        raise SystemExit(f"墓园参考图不存在，请先生成墓园：{cemetery_path}")
    if not os.path.isfile(tomb_ref):
        raise SystemExit(f"墓碑参考图不存在：{tomb_ref}")

    ref_paths = [cemetery_path, tomb_ref]

    print(f"\n生成 {cfg['name']}（双参考锁定与墓园一致）……")
    for i, p in enumerate(ref_paths, 1):
        print(f"  参考图{i}：{p}")
    print(f"  输出：{out_path}")

    b64 = image_to_image(client, cfg["prompt"], size, ref_paths)
    save_png(b64, out_path)
    print(f"✓ 已保存：{out_path}")


def main():
    parser = argparse.ArgumentParser(description="重新生成墓园终章场景图（墓园与墓碑视觉一致）")
    parser.add_argument(
        "--scene",
        nargs="+",
        choices=list(SCENES.keys()),
        default=list(SCENES.keys()),
        help="要生成的场景，默认先 cemetery 再 tombstone",
    )
    parser.add_argument("--size", default=SIZE, help=f"图片尺寸，默认 {SIZE}")
    parser.add_argument("--out-dir", default=OUT_DIR, help=f"输出目录，默认 {OUT_DIR}")
    args = parser.parse_args()

    client = get_client()
    size = fix_size(args.size)
    out_dir = args.out_dir

    cemetery_path = os.path.join(out_dir, CEMETERY_FILE)

    if "cemetery" in args.scene:
        cemetery_path = gen_cemetery(client, size, out_dir)

    if "tombstone" in args.scene:
        gen_tombstone(client, size, out_dir, cemetery_path)

    print("\n全部完成。")


if __name__ == "__main__":
    main()
