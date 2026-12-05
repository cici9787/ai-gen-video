#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""镜号 07 链式空镜成帧：@图2–@图6 对应镜头 01–05 无人物场景图。

五张空镜（仅空间/机位，无女主）：
  图2 站内侧后方出口 → 图3 门口门洞内外 → 图4 北广场开阔处
  → 图5 登天桥台阶 → 图6 天桥桥面栏杆

视频生成时（单条 07，7 张参考）：
  - @图1女主 + @图2(行李箱) + @图3(镜头1) + @图4(镜头2) + @图5(镜头3) + @图6(镜头4) + @图7(镜头5)
  - 禁止上传镜号06尾帧、彩绘/素描版
  - 本脚本生成全部空镜 1集07号_镜头1–5.png

每步图生图：链式承接空镜 + 场景母图（无人物定妆照）。
"""

import argparse
import os

from utils.image_gen import (
    fix_size,
    get_client,
    image_to_image,
    resolve_path,
    save_png,
    strip_prompt_spaces,
    with_retry,
)

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = resolve_path("../data", HERE)
SCENES = os.path.join(DATA, "关键场景/场景图")
FRAMES = resolve_path("../video_promt/frames_compare", HERE)

REF_HALL = os.path.join(SCENES, "B1_火车站候车大厅.png")
REF_FORECOURT_LOOK = os.path.join(SCENES, "B1_站前望向马路对岸.png")
REF_STAIRS = os.path.join(SCENES, "B1_站前登上过街天桥.png")
REF_BRIDGE = os.path.join(SCENES, "B1_站前过街天桥桥面.png")

PREFIX = (
    "【多参考图生图·真实高清空镜】输出必须为电影级实拍照片写实，9:16竖屏，4K超高清，"
    "诺兰式末日极寒灾难大片质感，浅景深电影镜头。"
    "禁止手绘、禁止素描、禁止插画、禁止动漫、禁止分镜稿笔触。"
    "**无人物空镜**：画面中不得出现任何清晰可辨的人脸、全身人形或主角轮廓；"
    "允许远处极小虚焦人影或模糊人群背影视作环境，但不得有清晰个体。"
    "第一张为链式承接图（机位、空间连贯）；后续为场景母图，锁定空间布局与光影。"
    "不要可读文字，不要字幕，不要水印。\n\n"
)

NO_STATION = (
    "**禁止进站楼、禁止红墙绿瓦、禁止传统中式站房、禁止钟楼、禁止站房立面出现在画面中**。"
)

STEPS = [
    {
        "out": "1集07号_镜头1.png",
        "chain": REF_HALL,
        "scene_refs": [],
        "prompt": (
            "9:16竖屏电影实拍空镜，无人物，35mm中景，浅景深。"
            "严格参照附件候车大厅场景母图的空间与出发大屏方位。"
            "【机位·站内侧后方出口】侧前方视角望向侧后方出口门洞与门框——"
            "拥挤候车大厅纵深，惨白荧光灯，虚焦出发大屏与人潮环境（人群仅作模糊背景块，无清晰人脸）；"
            "近景可见出口门框/门边，通道通向侧后方出口。"
            "室内无吐白气。不要人物不要站牌文字。"
        ),
    },
    {
        "out": "1集07号_镜头2.png",
        "chain": os.path.join(FRAMES, "1集07号_镜头1.png"),
        "scene_refs": [REF_FORECOURT_LOOK],
        "prompt": (
            "9:16竖屏电影实拍空镜，无人物，门洞侧方机位，35mm浅景深。"
            "承接第一张空镜（门内一侧）；门外空间**严格对齐附件站前望向马路对岸母图**。"
            "【机位·门口跑过·已出站房】玻璃门洞半开——"
            "门内一侧：模糊候车大厅暖光与惨白灯（无清晰人脸）；"
            "门外一侧：**北广场积雪地面、铅灰暴雪**，远处东西向横向大马路与对岸商业玻璃幕墙楼群；"
            "女主视角已跑出进站楼，**门外不得出现任何站房建筑**。"
            + NO_STATION
            + "门洞内外冷暖硬切。无人物。"
        ),
    },
    {
        "out": "1集07号_镜头3.png",
        "chain": REF_FORECOURT_LOOK,
        "scene_refs": [],
        "prompt": (
            "9:16竖屏电影实拍空镜，无人物，低角度贴地北望，35mm浅景深。"
            "**严格复刻附件站前望向马路对岸母图**，仅改机位为略低侧后方。"
            "【机位·北广场望对岸】层次固定：脚下积雪北广场 → 东西向横向大马路（车流）"
            "→ 对岸商业玻璃幕墙楼群；铅灰暴雪天幕，风雪扑面。"
            + NO_STATION
            + "不要人物，不要天桥。"
        ),
    },
    {
        "out": "1集07号_镜头4.png",
        "chain": os.path.join(FRAMES, "1集07号_镜头3.png"),
        "scene_refs": [REF_STAIRS],
        "prompt": (
            "9:16竖屏电影实拍空镜，无人物，侧前方略俯，35mm浅景深。"
            "严格参照附件登上过街天桥场景：积雪台阶、金属侧栏、站前天桥引桥。"
            "【机位·天桥台阶】台阶自上向下延伸，**机位在侧前方略俯**——"
            "可见台阶纵深向下、金属栏杆在侧，风雪横扫；**空间暗示人物将面朝台阶下方正面跑下**，"
            "无人物，仅台阶、栏杆与下方站前方向。"
        ),
    },
    {
        "out": "1集07号_镜头5.png",
        "chain": os.path.join(FRAMES, "1集07号_镜头4.png"),
        "scene_refs": [REF_BRIDGE],
        "prompt": (
            "9:16竖屏电影实拍空镜，无人物，侧面中景，50mm浅景深。"
            "严格参照附件过街天桥桥面场景：两侧钢栏、桥面积雪、俯瞰站前下方。"
            "【机位·天桥桥面栏杆】人行天桥桥面与**钢栏**——"
            "桥面积雪薄覆，两侧栏杆，下方站前广场/道路虚焦；"
            "铅灰暴雪天幕，横风。无人物，仅桥面、栏杆与下方远景。"
        ),
    },
]


def refs_for_step(chain_path: str, scene_refs: list[str]) -> list[str]:
    paths = [chain_path] + list(scene_refs)
    # 去重且保持顺序
    seen = set()
    out = []
    for p in paths:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out


def main():
    parser = argparse.ArgumentParser(description="生成镜号07空镜成帧")
    parser.add_argument(
        "--only",
        type=int,
        nargs="+",
        choices=range(1, len(STEPS) + 1),
        metavar="N",
        help="只生成指定镜头，例如 --only 2 3",
    )
    args = parser.parse_args()
    indices = args.only if args.only else list(range(1, len(STEPS) + 1))

    required = [REF_HALL, REF_FORECOURT_LOOK, REF_STAIRS, REF_BRIDGE]
    for path in required:
        if not os.path.isfile(path):
            raise SystemExit(f"缺少场景参考图：{path}")

    client = get_client()
    size = fix_size("1024x1824")

    for i in indices:
        step = STEPS[i - 1]
        out = os.path.join(FRAMES, step["out"])
        if not os.path.isfile(step["chain"]):
            raise SystemExit(f"缺少链式参考图：{step['chain']}")
        refs = refs_for_step(step["chain"], step["scene_refs"])
        prompt = strip_prompt_spaces(PREFIX + step["prompt"])
        ref_labels = " + ".join(os.path.basename(p) for p in refs)
        print(f"镜头 {i:02d} → {step['out']}  （空镜）参考: {ref_labels}")
        b64 = with_retry(
            lambda p=prompt, r=refs: image_to_image(client, p, size, r)
        )
        save_png(b64, out)
        print(f"  ✓ 已保存：{out}")

    print("完成：镜号07 实拍空镜已生成")
    print("视频生成：@图1女主 + @图2(行李箱.png) + @图3–@图7(镜头1–5)")
    print("  动作链：站内→门口→站外→登天桥台阶→扶栏喘气（尾帧承接镜号08）")
    print("  禁止上传镜号06尾帧、彩绘/素描版")


if __name__ == "__main__":
    main()
