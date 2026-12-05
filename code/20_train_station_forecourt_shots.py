#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""基于 B1_火车站站前过街全景 生成镜号07相关三视角空镜场景图（无人物）。

输出：
  1. B1_站前望向马路对岸.png  — 出进站楼人眼视角望远方马路对岸
  2. B1_站前登上过街天桥.png  — 已定稿，默认跳过不重生成
  3. B1_站前过街天桥桥面.png  — 已定稿，默认跳过不重生成

每步图生图：仅上传站前过街全景场景参考。
"""

import argparse
import os

from utils.image_gen import (
    fix_size,
    get_client,
    image_to_image,
    load_sections,
    resolve_path,
    save_png,
    strip_prompt_spaces,
    with_retry,
)

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = resolve_path("../data", HERE)
SCENES = os.path.join(DATA, "关键场景/场景图")

PROMPT_FILE = resolve_path(
    "../data/关键场景/prompts/B1_火车站站前三视角.txt", HERE
)
REF_FORECOURT = os.path.join(SCENES, "B1_火车站站前过街全景.png")

# 镜头02、03已定稿，默认不覆盖
FROZEN = {2, 3}

REF_PREFIX_SHOT1 = (
    "【图生图·严格还原参考图】附件站前过街全景为母图。女主站地上贴地人眼约1.6米。"
    "纯望马路对岸空镜：积雪广场、东西向横向大马路、对岸商业楼群。"
    "不要天桥、不要楼梯、不要跨街步行桥。不要进站楼。"
    "9:16空镜，禁止航拍。无人物。禁止可读文字。\n\n"
)

REF_PREFIX_BRIDGE = (
    "【图生图·严格还原参考图】附件站前过街全景为母图。"
    "9:16空镜，禁止航拍。无人物。禁止可读文字。\n\n"
)

STEPS = [
    {
        "out": "B1_站前望向马路对岸.png",
        "section": "视角一·望向马路对岸",
    },
    {
        "out": "B1_站前登上过街天桥.png",
        "section": "视角二·登上过街天桥·上行",
    },
    {
        "out": "B1_站前过街天桥桥面.png",
        "section": "视角三·站在过街天桥桥面",
    },
]


def build_prompt(section: str) -> str:
    if section == "视角一·望向马路对岸":
        shared = load_sections(
            PROMPT_FILE,
            "共用·严格还原参考图·最高优先级",
            "共用·道路形态·必守·只有横向马路",
            "视角一·不要天桥·纯望对岸·必守",
            "共用·人眼视角·必守·贴地",
            "共用·大马路车流·必守",
            "共用·空镜",
            "共用·风格",
        )
        return strip_prompt_spaces(REF_PREFIX_SHOT1 + shared + load_sections(PROMPT_FILE, section))

    shared = load_sections(
        PROMPT_FILE,
        "共用·严格还原参考图·最高优先级",
        "共用·道路形态·必守·只有横向马路",
        "共用·楼梯上桥·天桥横跨对岸·最高优先级·必守",
        "共用·楼梯与天桥走向·最高优先级·必守",
        "共用·画面里怎么画·必守·人向北望时",
        "共用·过街天桥结构·必守",
        "共用·过街天桥走向与形态·必守",
        "共用·人眼视角·必守·贴地",
        "共用·大马路车流·必守",
        "共用·过街天桥宽度·必守",
        "共用·空镜",
        "共用·风格",
    )
    body = load_sections(PROMPT_FILE, section)
    return strip_prompt_spaces(REF_PREFIX_BRIDGE + shared + body)


def main():
    parser = argparse.ArgumentParser(description="生成站前三视角空镜")
    parser.add_argument(
        "--only",
        type=int,
        nargs="+",
        choices=range(1, len(STEPS) + 1),
        metavar="N",
        help="只生成指定镜头编号，例如 --only 1 3",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="包含已定稿的镜头02/03（默认跳过）",
    )
    args = parser.parse_args()

    if args.only:
        indices = args.only
    elif args.all:
        indices = list(range(1, len(STEPS) + 1))
    else:
        indices = [i for i in range(1, len(STEPS) + 1) if i not in FROZEN]

    if not os.path.isfile(REF_FORECOURT):
        raise SystemExit(f"缺少参考图：{REF_FORECOURT}")

    client = get_client()
    size = fix_size("1024x1824")

    for i in indices:
        step = STEPS[i - 1]
        if i in FROZEN and not args.all and not args.only:
            print(f"镜头 {i:02d} → {step['out']}  （已定稿，跳过）")
            continue
        out = os.path.join(SCENES, step["out"])
        prompt = build_prompt(step["section"])
        print(f"镜头 {i:02d} → {step['out']}")
        print(f"  参考: {os.path.basename(REF_FORECOURT)}")
        print(f"  提示词长度：{len(prompt)} 字符")
        b64 = with_retry(
            lambda p=prompt: image_to_image(client, p, size, REF_FORECOURT)
        )
        save_png(b64, out)
        print(f"  ✓ 已保存：{out}")

    print("完成：站前三视角空镜场景图已生成")


if __name__ == "__main__":
    main()
