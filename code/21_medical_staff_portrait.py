#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成 EP3 医护人员定妆照（文生图）。
用途：参考图清单 @医护，用于镜头 25 担架撤离场景。

运行：
    export MODEL_API_KEY=sk-你的key
    cd code
    python 21_medical_staff_portrait.py

可选参数：
    --output   输出路径（默认 ../data/定妆照/pic2/医护人员.png）
    --size     图片尺寸（默认 1024x1824，9:16 竖屏）
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from utils.image_gen import fix_size, get_client, save_png, text_to_image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_PATH = os.path.join(HERE, "../data/定妆照/pic2/医护人员.png")
SIZE = "1024x1824"

PROMPT = (
    "写实纪实风格人物定妆照，9:16 竖屏，纯白背景，全身站姿，正面视角，冷白均匀光线，无强阴影，无艺术滤镜。"
    "中国北京急救中心（120）女性医护人员，年龄 28–38 岁，亚洲女性面孔，扎马尾或低丸子头，面容沉稳干练，略显疲惫，职业感极强，无夸张表情。"
    "服装严格参照中国 120 急救人员冬季制服，职业特征突出："
    "身穿藏青色（深蓝近黑）加厚棉服外套，合身版型，胸口左侧印有'急救'两字和红十字标志，背后印'北京急救'字样；"
    "内穿浅蓝色医疗制服上衣，领口微露；"
    "下穿藏青色加厚工装裤，宽松耐磨；"
    "头戴藏青色棉质工作帽，帽檐前方有红十字徽标，发髻从帽后露出；"
    "颈部挂听诊器，听诊器清晰可见，是最重要的职业标识；"
    "佩戴白色医用口罩，口罩拉至下巴，露出面部；"
    "颈部另挂工作证（字迹模糊，不可读）；"
    "手戴深色薄手套，一手自然垂落，一手持急救医疗箱；"
    "脚穿黑色厚底防滑靴，靴筒略高，适合冰雪地面行走。"
    "整体色调冷蓝灰，服装有真实磨损感和布料厚重感，纪实质感强，无卡通化，无品牌 logo，无可读中文文字。"
    "人物清晰可辨，适合作为 Vidu 视频生成的角色参考图。"
)


def main():
    parser = argparse.ArgumentParser(description="生成医护人员定妆照")
    parser.add_argument("--output", default=OUT_PATH, help=f"输出路径，默认 {OUT_PATH}")
    parser.add_argument("--size", default=SIZE, help="图片尺寸，默认 1024x1824")
    args = parser.parse_args()

    client = get_client()
    size = fix_size(args.size)
    out_path = args.output

    print("文生图生成中……")
    print(f"  尺寸：{size}")
    print(f"  输出：{out_path}")

    b64 = text_to_image(client, PROMPT, size)
    save_png(b64, out_path)
    print(f"✓ 已保存：{out_path}")


if __name__ == "__main__":
    main()
