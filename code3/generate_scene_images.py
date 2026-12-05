#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""批量生成《十万人汤泉》EP01 场景概念图。提示词全部写在本文件，与人物图脚本一致。"""

import argparse
import os
import sys
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "code"))

from utils.image_gen import fix_size, get_client, save_png, strip_prompt_spaces, text_to_image, with_retry


OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "场景图")
SIZE = "1024x1824"
SKIP_FILES = {
    "S01_超级水上世界总览.png",
    "S03_智能手牌复制控制中心.png",
    "S04_果盘领取休息大厅.png",
    "S05_A001专属漂流艇码头.png",
    "S06_单客节能模式水上世界.png",
    "S07_AI重新编号指挥台.png",
    "S08_十万人排队等候大厅.png",
}

STYLE = (
    "8K超高清，场景概念图，超写实电影感，抖音停滑级梦幻奢华中国汤泉水世界。"
    "【绝对空镜】画面中必须是0个人：没有顾客、没有员工、没有人群、没有人影、没有剪影、"
    "没有人体局部、没有倒影中的人；所有设施空置待客。"
    "【十万人规模铁则】每个主空间都必须达到巨型机场航站楼、体育场与室内主题乐园结合的尺度，"
    "宽度数百米、挑高几十米、多层立体空间、设施延伸至消失点，肉眼相信能够同时容纳十万人；"
    "禁止普通酒店大堂尺度，禁止普通洗浴中心尺度，禁止狭小走廊。"
    "【时代】当代2020s未来东方风现代豪华汤泉会所，不要古风宫殿，不要廉价塑料澡堂。"
    "【统一建筑语言】浅米色洞石、胡桃木格栅、香槟金金属、巨型玻璃穹顶、室内松树与热带植物、"
    "梦幻暖金灯光、蓝绿色发光水体、云雾、瀑布、水波纹光影，奢华、洁净、梦幻。"
    "【用途】竖屏短剧《十万人汤泉》场景参考图，用于后续图生视频锁定空间。"
    "9:16竖屏，招牌与屏幕文字全部模糊不可读，无水印，无字幕。"
    "【安全】公共休闲与水上娱乐设施空镜，无更衣室，无脱衣，无裸露，无洗浴动作。"
)

SCENES = [
    {
        "file": "S01_超级水上世界总览.png",
        "prompt": (
            "用于倒叙后建立十万人汤泉世界观的超级全景空镜。巨型玻璃穹顶下是一座室内水上城市："
            "中央造浪池如湖泊，梦幻温泉群岛铺向远方，六车道环馆漂流河穿过人工山体、"
            "发光水晶洞与多层瀑布，左右分布巨型螺旋水滑道、透明高空水道和多座景观桥。"
            "蓝绿色水体、暖金灯光、极光星云穹顶和薄雾共同营造顶奢梦幻感。"
            "航空摄影般超高位广角，完整设施延伸到地平线，肉眼相信能容纳十万人，完全无人。"
        ),
    },
    {
        "file": "S02_十万人迎宾发牌大厅.png",
        "prompt": (
            "用于孙总拿合同施压、经理承诺三十秒入场和十万只手牌高速发放的超级迎宾大厅空镜。"
            "空间像国际机场主航站楼与顶奢度假村结合，百米宽、六层通高玻璃穹顶，"
            "数百个胡桃木智能手牌柜台、金色手牌传送带和数百道香槟金闸机延伸至消失点。"
            "中央有可供经理直播讲话的黑金圆形指挥台，后方巨型计时屏模糊不可读。"
            "两侧多层廊桥、室内瀑布和迎客松岛强化宏大尺度，完全无人。"
        ),
    },
    {
        "file": "S03_智能手牌复制控制中心.png",
        "prompt": (
            "用于小汤警告风险、老周复制经理主手牌的超级智能运营控制中心空镜。"
            "半圆形多层控制大厅像航天指挥中心，数百个空置控制台呈阶梯状排列，"
            "中央黑金操作台上整齐放着一只经理黑金手牌和成排金色空白手牌，"
            "后方整墙巨型数据屏呈现模糊的手牌复制流程与十万级数字矩阵。"
            "透过落地玻璃能看见迎宾大厅、闸机和远处水上世界，洞石与香槟金材质高级梦幻，完全无人。"
        ),
    },
    {
        "file": "S04_果盘领取休息大厅.png",
        "prompt": (
            "用于广播呼叫8888号领取果盘、老张认领后万人举牌的超级公共休息大厅空镜。"
            "成千上万张深绿色智能休闲椅和胡桃木边桌像城市街区一样延伸至消失点，"
            "中央是一座孤立的香槟金果盘领取台，台上只放一份极其豪华醒目的水果拼盘。"
            "领取台上方悬挂巨型广播灯与模糊号码屏，四周有室内松林、浅水景观、瀑布幕墙和多层挑台。"
            "高位纵深构图，空间可容纳十万人，完全无人。"
        ),
    },
    {
        "file": "S05_A001专属漂流艇码头.png",
        "prompt": (
            "用于刘姐寻找A001漂流艇、十万条导航全部汇向同一艘艇的漂流码头空镜。"
            "画面正中央只停着一艘精致香槟金双人漂流艇，停靠在黑金石材智能码头，"
            "周围数百条空置上艇通道、闸口和六条并行漂流河道延伸到远方。"
            "地面、扶手和空中有成千上万条柔和金色导航光带，从四面八方全部汇向这一艘艇。"
            "背景是巨型环馆漂流河、瀑布、人工峡谷和发光水晶洞，完全无人。"
        ),
    },
    {
        "file": "S06_单客节能模式水上世界.png",
        "prompt": (
            "用于AI把十万张同号手牌识别成一名顾客、启动单客模式的超级水上世界空镜。"
            "巨型玻璃穹顶下灯光始终暖金全亮，不要熄灯、不要大面积变黑。"
            "原本能容纳十万人的水上城市有百分之九十九的设施瞬间关闭："
            "远处成片漂流河闸门落下、水滑道入口拉上香槟金护栏、温泉群岛和瀑布停止对客，水面平静，"
            "大面积空间仍灯光明亮但空置停运。只有画面正中央一座极小的VIP温泉岛保持开放，"
            "岛上仅保留一张休闲椅、一份毛巾和一个果盘，形成十万人规模与单客服务的强烈反差。"
            "高位超广角对称构图，便于图生视频表现闸门与护栏快速关闭，完全无人。"
        ),
    },
    {
        "file": "S07_AI重新编号指挥台.png",
        "prompt": (
            "用于汤经理命令系统给十万人重新编号、AI计算等待时间的中央智能叫号指挥台空镜。"
            "黑金圆形高台悬浮在体育场尺度公共中庭中央，高台上有金色智能麦克风、"
            "手牌批量登记器和环形操作屏，为经理、孙总、老周预留完整表演区域。"
            "后方整墙巨型屏幕由十万枚密集金色号码方块组成，号码从起点连续排向极远处，"
            "屏幕侧面有一条夸张到几乎没有尽头的等待进度条和时间图标，但所有文字模糊不可读。"
            "穹顶悬挂数百组广播扬声器与叫号灯，空间连接远处水上世界，暖金与深蓝电影光，完全无人。"
        ),
    },
    {
        "file": "S08_十万人排队等候大厅.png",
        "prompt": (
            "用于十万人重新拿号后发现需要等待999小时的终极反转空镜。"
            "巨型玻璃穹顶下是连接水上世界入口的超级等候大厅，尺度像国际机场与体育场结合，"
            "大厅内使用中国机场、主题乐园常见的可移动伸缩带排队栏杆：大量独立香槟金立柱，"
            "立柱之间只连接深绿色织物伸缩带，严格排列成连续、规则、可实际行走的S形蛇形队列。"
            "每条通道宽约一米，队伍从前景入口开始，横向走到尽头后180度折返，再反向横穿大厅，"
            "如此左右往返数十次并延伸到消失点；每个转弯处必须连通，不得出现死路或封闭区域。"
            "前景明确设置一个队列入口，远处只设置一个队列出口，出口连接唯一亮绿的水上世界VIP闸门。"
            "号码牌领取机只放在队列入口外侧，不要在每条通道内重复摆放。"
            "正前方悬挂占满整墙的巨型叫号屏与几乎静止的超长等待进度条，文字和数字模糊不可读，"
            "侧面保留宽阔消防通道，中央为小李、汤经理和孙总预留表演区域。"
            "禁止固定金属护栏，禁止栅栏、围墙、铁艺花纹挡板、检票闸机、平行直线迷宫和一排排机器；"
            "画面中只能出现细立柱与柔性伸缩带组成的真实蛇形排队系统。"
            "没有结账机、消费屏、账单或打印纸，完全无人。"
        ),
    },
]


def main():
    parser = argparse.ArgumentParser(description="生成《十万人汤泉》EP01 场景概念图")
    parser.add_argument("--file", action="append", help="只生成指定文件，可重复传入")
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--workers", type=int, default=4, help="并发生成数量，默认4")
    args = parser.parse_args()
    if args.workers < 1:
        raise SystemExit("--workers 不能小于1")

    selected = []
    for item in SCENES:
        if item["file"] in SKIP_FILES:
            continue
        if args.file and item["file"] not in args.file:
            continue
        selected.append(item)
    if not selected:
        raise SystemExit("未找到待生成场景")
    if SKIP_FILES:
        print(f"已跳过：{', '.join(sorted(SKIP_FILES))}", flush=True)

    os.makedirs(OUT_DIR, exist_ok=True)
    size = fix_size(SIZE)
    started_at = time.monotonic()

    print("模型：gpt-image-2")
    print(f"尺寸：{size}")
    print(f"待生成：{len(selected)} 张")
    workers = min(args.workers, len(selected))
    print(f"并发数：{workers}", flush=True)

    def generate_one(item):
        role_started_at = time.monotonic()
        print(f"  → 开始：{item['file']}", flush=True)
        client = get_client()
        output = os.path.join(OUT_DIR, item["file"])
        prompt = strip_prompt_spaces(STYLE + item["prompt"])
        image_b64 = with_retry(lambda p=prompt: text_to_image(client, p, size), retries=args.retries)
        save_png(image_b64, output)
        return output, time.monotonic() - role_started_at

    failures = []
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(generate_one, item): item for item in selected}
        pending = set(futures)
        completed = 0
        while pending:
            done, pending = wait(pending, timeout=10, return_when=FIRST_COMPLETED)
            if not done:
                elapsed = int(time.monotonic() - started_at)
                active = min(workers, len(pending))
                queued = max(0, len(pending) - active)
                print(
                    f"  … 已等待 {elapsed}s｜生成中 {active} 张｜排队 {queued} 张｜已完成 {completed} 张",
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
        raise SystemExit(f"生成结束，失败 {len(failures)} 张：{', '.join(failures)}")
    print(f"场景图并发生成完成，总耗时 {time.monotonic() - started_at:.1f}s。")


if __name__ == "__main__":
    main()
