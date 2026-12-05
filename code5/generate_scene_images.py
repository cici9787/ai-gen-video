#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""批量生成《看山出山》45秒宣传片三张纯场景图。"""

import argparse
import os
import sys
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "code"))

from utils.image_gen import (
    fix_size,
    get_client,
    save_png,
    strip_prompt_spaces,
    text_to_image,
    with_retry,
)


OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "场景图")
SIZE = "1824x1024"
SKIP_FILES = set()

STYLE = (
    "16:9横版，8K超高清，中国东方神话古风仙侠3D动画电影纯场景概念图，"
    "参考电影级八仙过海东方群仙世界的宏大云海美学，只参考高级画风，不复制具体电影场景。"
    "盛唐至宋式古风建筑语言，天然山石、古木、玉石、鎏金铜件、传统榫卯、祥云纹与云海仙山。"
    "高品质3D动画电影渲染，真实PBR材质，体积云，暖金天光，青蓝云海，电影级景深，丰富空气透视。"
    "【绝对纯场景】画面中必须是0个人、0动物、0角色：没有看山、没有创作者、没有人影、没有剪影、"
    "没有人体局部、没有倒影中的人物、没有飞鸟、没有仙鹤、没有坐骑。"
    "【禁用元素】没有独立剧情光球、引路光点、灵珠、人物法器、现代科技、赛博朋克、电子屏、机械装置；"
    "只有单个场景明确要求时，才允许出现作为环境纹理的模糊信息碎片与细小粒子，"
    "未来城市、现代建筑、现代道路、霓虹灯、科幻飞船。"
    "所有牌匾、卷轴、石碑与建筑表面均无可读文字；无字幕、无Logo、无水印、无界面按钮。"
    "【用途】作为Vidu图生视频固定场景参考图，构图清晰，前中后景分层明确，"
    "保留足够完整、平坦、无遮挡的人物表演区域，但场景图本身绝对无人。"
)

SCENES = [
    {
        "file": "S01_对话框山门.png",
        "prompt": (
            "对应剧本场景一“对话框山门”。漆黑的巨大山门前悬浮着一个狭小的发光方形对话框，"
            "画面中不出现任何人物、动物、角色或看山。"
            "山门极其高大、古老，使用暗金色天然石材，表面有细密风化纹理、古老抽象刻纹和厚重门扉，"
            "隐没在深蓝黑色云雾中，占据画面上方和后方的大部分空间，形成强烈压迫感和神秘感。"
            "对话框位于画面中央偏下，体量明显小于山门，像一个漂浮在黑暗空间中的狭小发光方盒；"
            "它只是一圈简洁白玉发光边框，没有手机外壳、屏幕按钮或现代电子UI。"
            "方盒内部是封闭、幽暗、压缩的答案空间，漂浮大量完全模糊、失焦、不可辨认的信息粒子和"
            "文字碎片状微光，形成密集、嘈杂、向内挤压的答案碎片环境，但绝不出现任何可读文字。"
            "山门紧闭，门缝中只透出极淡蓝金色微光，暗示门后存在尚未开启的浩瀚内容世界。"
            "前景有少量失焦信息碎片和云雾粒子掠过，中景是狭小对话框和密集答案碎片，远景是巨大山门。"
            "电影级24mm广角，低机位仰视，强调山门巨大尺度与对话框狭小空间之间的强烈反差。"
            "整体色彩深蓝黑、暗金、微弱青蓝，体积雾、漂浮粒子、柔和光晕、丰富空气透视，"
            "高品质3D动画电影渲染，电影级景深，宏大空间尺度，庄严、神秘、压迫但不恐怖。"
            "无任何真实文字，无字幕、无Logo、无水印、无界面按钮、无人物、无动物、无角色。"
        ),
    },
    {
        "file": "S02_知乎内容星河.png",
        "prompt": (
            "对应剧本场景二“知乎内容星河”。高速飞行宏大空间。巨大古风山门位于画面左侧后方，"
            "山门处于开启状态，门内涌出蓝金色光芒与流动云雾。向外延伸出浩瀚云海内容星河，"
            "星河是由金色与少量蓝色光流组成的发光河流，向画面右远方绵延。"
            "沿途严格分布四座轮廓各不相同的内容山峰：第一座陡峭高耸并有松树与瀑布，"
            "第二座宽阔层叠并建有古风亭台，第三座半掩在云雾中并有天然石桥，"
            "第四座如孤岛悬浮并有一座无字藏书阁；四座山峰层次清楚、互不重叠。"
            "远景有大量层叠悬浮仙山与连绵群山，还原东方幻想仙侠地貌。"
            "云海中央远方隐约矗立巨大天然山石论道台，论道台是下一场景的明确视觉目的地，无科技感。"
            "镜头低机位超广角跟拍构图，强烈由左向右的空间纵深；前景云雾与山体轮廓掠过画面，"
            "中景是星河光流与四座内容山峰，远景是连绵悬浮群山与论道台。"
            "整体氛围是破框出山的冒险辽阔感，体积云、金色内容星河、青蓝云海、暖金天光，"
            "高品质3D动画电影渲染，电影级景深，丰富空气透视。"
            "无任何真实文字，无人物，无动物，无角色、无看山、无独立发光光球或光点。"
        ),
    },
    {
        "file": "S03_云海论道台.png",
        "prompt": (
            "对应剧本场景三“云海论道台”。清晨暖金天光下，一座由天然巨型山石形成的圆形论道台，"
            "悬于万丈青蓝云海中央，四周是层叠仙山、飞瀑、古松和少量远景古风楼阁。"
            "论道台不是人工科技舞台，而是被岁月打磨的浅灰青石山巅平台；地面有极淡的圆形祥云石纹与"
            "四条从外圈通向中央的天然石纹路径，不能像电子电路或发光法阵。"
            "平台中央保留一块圆形平整区域，用于后续放置蓝金问题灵珠；中央区域本身为空，不生成灵珠或光点。"
            "外圈设计五个高低错落但彼此连通的天然站位：前景偏左一个主角位置，中景左、中、右三个位置，"
            "后景稍高石台一个位置；五个站位只通过山石高度、台阶和构图暗示，不放座椅、标牌或人物模型。"
            "论道台左右两侧各有古松与白玉栏杆局部作为框景，后方保持开阔，能够看到内容星河从远处汇入云海；"
            "画面边缘预留四位看山退到外圈、四位真人走向中央的宽阔通道。"
            "24mm电影超广角，略低机位，稳定环绕镜头的首帧构图；前景山石和云雾，中景完整论道台，"
            "远景悬浮仙山与金色知识星河。画面宏大、神圣、通透，具有八仙聚首、群贤论道的仪式感，"
            "但场景中绝对没有人物、动物、角色、看山、光球、光点、法器或可读文字。"
        ),
    },
]


def main():
    parser = argparse.ArgumentParser(description="生成《看山出山》宣传片三张场景图")
    parser.add_argument("--file", action="append", help="只生成指定文件，可重复传入")
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--workers", type=int, default=3, help="并发生成数量，默认3")
    args = parser.parse_args()
    if args.workers < 1:
        raise SystemExit("--workers 不能小于1")

    selected = []
    known_files = {item["file"] for item in SCENES}
    if args.file:
        unknown = set(args.file) - known_files
        if unknown:
            raise SystemExit(f"未知场景文件：{', '.join(sorted(unknown))}")
    for item in SCENES:
        if item["file"] in SKIP_FILES:
            continue
        if args.file and item["file"] not in args.file:
            continue
        selected.append(item)
    if not selected:
        raise SystemExit("未找到待生成场景")

    os.makedirs(OUT_DIR, exist_ok=True)
    size = fix_size(SIZE)
    started_at = time.monotonic()
    workers = min(args.workers, len(selected))

    print("模型：gpt-image-2")
    print(f"尺寸：{size}")
    print(f"输出：{OUT_DIR}")
    print(f"待生成：{len(selected)} 张")
    print(f"并发数：{workers}", flush=True)

    def generate_one(item):
        scene_started_at = time.monotonic()
        print(f"  → 开始：{item['file']}", flush=True)
        client = get_client()
        output = os.path.join(OUT_DIR, item["file"])
        prompt = strip_prompt_spaces(STYLE + item["prompt"])
        image_b64 = with_retry(
            lambda p=prompt: text_to_image(client, p, size),
            retries=args.retries,
        )
        save_png(image_b64, output)
        return output, time.monotonic() - scene_started_at

    failures = []
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(generate_one, item): item for item in selected}
        pending = set(futures)
        completed = 0
        while pending:
            done, pending = wait(pending, timeout=10, return_when=FIRST_COMPLETED)
            if not done:
                elapsed = int(time.monotonic() - started_at)
                print(
                    f"  … 已等待 {elapsed}s｜生成中 {min(workers, len(pending))} 张｜"
                    f"已完成 {completed} 张",
                    flush=True,
                )
                continue
            for future in done:
                item = futures[future]
                completed += 1
                try:
                    output, elapsed = future.result()
                    print(
                        f"[{completed}/{len(selected)}] 已保存（{elapsed:.1f}s）：{output}",
                        flush=True,
                    )
                except Exception as exc:
                    failures.append(item["file"])
                    print(
                        f"[{completed}/{len(selected)}] 生成失败：{item['file']}：{exc}",
                        flush=True,
                    )

    if failures:
        raise SystemExit(f"场景生成失败 {len(failures)} 张：{', '.join(failures)}")
    print(f"三张场景图生成完成，总耗时 {time.monotonic() - started_at:.1f}s。")


if __name__ == "__main__":
    main()
