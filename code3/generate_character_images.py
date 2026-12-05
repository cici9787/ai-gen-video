#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""批量生成《十万人汤泉》EP01 单角色定妆图。"""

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
    image_to_image,
    save_png,
    strip_prompt_spaces,
    text_to_image,
    with_retry,
)


OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "人物图")
SIZE = "1024x1024"
SKIP_FILES = {
    "01_汤经理_角色三视图.png",
    "02_孙总_顾客代表_角色三视图.png",
    "03_小汤_新员工_角色三视图.png",
    "04_老周_技术主管_角色三视图.png",
    "05_老张_普通顾客_角色三视图.png",
    "06_刘姐_普通顾客_角色三视图.png",
    "07_小李_普通顾客_角色三视图.png",
}

STYLE = (
    "8K超高清，方形角色设定图，超写实真人电影感，吸睛高端中国汤泉会所风。"
    "【用途】竖屏短剧《十万人汤泉》角色圣经，用于后续图生视频锁定同一演员。"
    "【固定版式·严格参考商业影视角色三视图】单张方形设定板，多区域专业排版："
    "左侧约40%为角色半身主肖像；右上为同一角色正面、侧面、背面三个完整全身视图；"
    "右侧或中下区域为同一角色喜、怒、哀、乐四组面部表情特写；"
    "底部为制服面料、领口袖口、鞋、智能手牌和角色专属道具的局部细节特写；"
    "最右下放5格无文字配色表。所有分区必须是同一张脸、同一发型、同一年龄、同一服装和同一体型。"
    "【背景与光影】深炭黑到深棕灰摄影棚背景，暖金电影顶光和轮廓光，黑金高级视觉，"
    "仅用极淡的水波纹光影暗示汤泉，不画完整场景，不出现其他人物。"
    "【汤泉识别】黑金智能消费手牌、白色厚毛巾、休息区座位卡或消费机等元素出现在服装与道具细节区，"
    "让人一眼认出中国高端汤泉，而不是餐厅、酒店或公司。"
    "【顾客与员工服装必须严格区分】员工穿硬挺制服、工牌、耳麦；"
    "顾客只穿中国洗浴中心常见的软质睡衣式会服：柔软棉质或莫代尔上衣，"
    "搭配同色及膝短裤，厚底防滑拖鞋；短裤长度到膝盖上下，面料厚实不透肤，松紧腰。"
    "男客与女客会服颜色必须明显不同：男客用冷色偏蓝灰系，女客用暖色偏粉藕系，"
    "一眼能区分性别配色，绝不要男女同色。"
    "顾客服装禁止长裤、禁止立领工作服、禁止双排扣、禁止胸章工牌、禁止金线制服绣边、禁止西裤皮鞋。"
    "【安全】全部为成年人；上衣完整不透肤，短裤厚实不透肤，仅露出脸、手和小腿；"
    "禁止敞开浴袍、禁止浴衣系带松垮、禁止泳装、禁止超短裤、禁止裸露、禁止湿衣、禁止洗浴动作和身体接触。"
    "不要卡通、不要插画、不要3D、不要塑料皮肤、不要网红脸、不要水印、不要可读文字。"
)

CHARACTERS = [
    {
        "file": "01_汤经理_角色三视图.png",
        "prompt": (
            "【角色】汤经理，42岁中国男性，高端汤泉会所总经理。身高约180厘米，身材挺拔偏精干，"
            "方中带长的脸型，轮廓利落，浓眉，眼神自信甚至略显自负，短黑发向后梳理整齐，无胡须。"
            "不穿普通商务西装。穿具有强烈高端汤泉行政识别度的深炭灰偏墨绿色双排扣经理制服："
            "中式立领、暗金水波纹滚边、左胸水滴形金属经理徽章、同色西裤、深色高级软底鞋，内搭米白色立领衬衫，"
            "右耳佩戴小型金色工作耳麦，右腕佩戴统一黑金智能消费手牌。"
            "主肖像左手拿一块摆放六只金色备用手牌的胡桃木托盘，右手自然垂落，站姿挺直、下巴微抬。"
            "底部细节区重点展示黑金手牌、金色耳麦、水滴经理徽章、水波纹滚边、白色厚毛巾与胡桃木托盘，"
            "让人第一眼确认他是高端汤泉经理，而不是公司高管。"
        ),
    },
    {
        "file": "02_孙总_顾客代表_角色三视图.png",
        "prompt": (
            "【角色】孙总，50岁中国男性，客户公司的团建总负责人，也是十万名顾客的代表，"
            "属于已经提前办理入场的顾客，绝对不是汤泉员工、经理或服务人员。身高约176厘米，中等身材，"
            "国字脸，鬓角有少量灰发，眼神沉稳锐利，表情礼貌但极有压迫感，无胡须。"
            "已经换上男客会服：完整不透肤的浅灰蓝色软质睡衣式会服，"
            "柔软棉质圆领暗门襟长袖上衣，同色及膝短裤，米白厚底防滑拖鞋，"
            "右腕佩戴统一黑金智能消费手牌，肩上随意搭一条白色厚毛巾。"
            "绝不要女客粉色系、绝不要长裤、绝不要工作制服、绝不要立领工装、绝不要胸章、工牌或耳麦。"
            "虽然穿顾客会服，但神态和姿态要像代表十万人进行交涉的甲方负责人，不要像普通散客。"
            "主肖像左手夹深棕色防水团建合同文件夹，右手指向合同条款，姿态从容而有决策权。"
            "底部细节区展示灰蓝睡衣面料、及膝短裤、黑金手牌、白色毛巾、防滑拖鞋与合同夹。"
            "男客会服必须与老张、小李为完全同一套款式和颜色。"
        ),
    },
    {
        "file": "03_小汤_新员工_角色三视图.png",
        "prompt": (
            "【角色】小汤，26岁中国女性，高端汤泉前台新员工。身高约165厘米，清瘦利落，"
            "鹅蛋脸，清晰自然的五官，黑色齐耳短发，眼神聪明警觉，表情像刚发现系统风险。"
            "穿完整不透肤的深墨绿色高端汤泉前台制服，上衣为中式立领长袖，领口与袖口有暗金水波纹滚边，"
            "下装为同色直筒长裤、深色高级软底鞋，左胸佩戴水滴形金色工牌，右腕佩戴统一黑金智能消费手牌。"
            "主肖像双手拿汤泉手牌登记平板，身体微微前倾，准备提醒经理。"
            "底部细节区展示登记平板、三只备用金色手牌、水滴工牌、制服水波纹滚边与软底工作鞋。"
        ),
    },
    {
        "file": "04_老周_技术主管_角色三视图.png",
        "prompt": (
            "【角色】老周，46岁中国男性，汤泉智能系统技术主管。身高约172厘米，微胖，"
            "圆方脸，细框眼镜，短黑发略显凌乱，表情严谨木讷，像只负责执行命令而不评价后果。"
            "穿深灰色高端汤泉工程主管制服夹克，肩部与袖口带低调金色水波纹识别带，黑色立领内搭、"
            "深色长裤和深色防滑软底鞋，右腕佩戴统一黑金智能消费手牌，服装干净专业。"
            "主肖像左手拿显示手牌绑定图标但无文字的系统平板，右手提着一串完全相同的金色智能手牌，"
            "腰侧挂小型防水工具包，站姿平稳。底部细节区展示系统平板、手牌串、防水工具包、"
            "防滑软底鞋和工程制服识别带。"
        ),
    },
    {
        "file": "05_老张_普通顾客_角色三视图.png",
        "prompt": (
            "【角色】老张，48岁中国男性，普通团建顾客。身高约173厘米，体型微胖，"
            "圆脸，短黑发，笑容亲切又带一点精明，像特别会研究免费项目的普通中年上班族。"
            "穿中国洗浴中心典型男客会服：完整不透肤的浅灰蓝色软质睡衣式会服，"
            "柔软棉质圆领暗门襟长袖上衣，同色及膝短裤，米白厚底防滑拖鞋，"
            "右腕佩戴统一黑金智能消费手牌，肩上随意搭白色厚毛巾。"
            "绝不要女客粉色系、绝不要长裤、绝不要工作制服、绝不要立领工装、绝不要胸章、绝不要金线制服绣边。"
            "男客会服必须与孙总、小李为完全同一套款式和颜色。"
            "主肖像双手端着高端汤泉自助区精致豪华水果拼盘，神情满足但不猥琐。"
            "底部细节区展示灰蓝睡衣面料、及膝短裤、黑金手牌、水果拼盘、白色毛巾与防滑拖鞋。"
        ),
    },
    {
        "file": "06_刘姐_普通顾客_角色三视图.png",
        "prompt": (
            "【角色】刘姐，55岁中国女性，普通团建顾客。身高约163厘米，体态端正，"
            "圆中带方的脸型，利落短卷发，神情认真讲规矩，气质干练优雅。"
            "穿中国洗浴中心典型女客会服：完整不透肤的浅藕粉色软质睡衣式会服，"
            "柔软莫代尔棉质小翻领暗门襟长袖上衣，同色及膝短裤，米白厚底防滑拖鞋，"
            "右腕佩戴统一黑金智能消费手牌，手臂上搭一条白色厚毛巾。"
            "绝不要男客蓝灰系、绝不要长裤、绝不要工作制服、绝不要立领工装、绝不要胸章、绝不要金线制服绣边。"
            "女客会服即万人女装标准，后续所有女客群演必须与此完全同一套。"
            "主肖像左手拿带有漂流艇图标但没有可读文字的金色导航卡，右手指向前方，"
            "像在认真确认系统分配的唯一一艘A001专属漂流艇。"
            "底部细节区展示藕粉睡衣面料、及膝短裤、漂流艇导航卡、黑金手牌、白色毛巾与防滑拖鞋。"
        ),
    },
    {
        "file": "07_小李_普通顾客_角色三视图.png",
        "prompt": (
            "【角色】小李，24岁中国男性，第一次来高端汤泉的年轻打工人。身高约178厘米，身材瘦高，"
            "清爽短黑发，年轻自然的脸，眼神真诚又兴奋，不油滑。"
            "穿中国洗浴中心典型男客会服：完整不透肤的浅灰蓝色软质睡衣式会服，"
            "柔软棉质圆领暗门襟长袖上衣，同色及膝短裤，米白厚底防滑拖鞋，"
            "右腕佩戴统一黑金智能消费手牌，肩上随意搭白色厚毛巾。"
            "绝不要女客粉色系、绝不要长裤、绝不要工作制服、绝不要立领工装、绝不要胸章、绝不要金线制服绣边。"
            "男客会服必须与孙总、老张为完全同一套款式和颜色。"
            "主肖像左手拿一张带有巨大号码视觉但不生成可读文字的金色排队号码牌，"
            "右手举起智能手牌，神情由期待转为困惑，像刚发现自己排在十万人最后一位。"
            "底部细节区展示灰蓝睡衣面料、及膝短裤、金色排队号码牌、黑金智能手牌、"
            "叫号屏图标、白色毛巾与防滑拖鞋；不要菜单、食物、茶饮或消费机。"
        ),
    },
]

# 万人群像专用服装锁：以顾客定妆图为参考，保证会服与老张/刘姐/小李/孙总完全同一套。
COSTUME_BOARDS = [
    {
        "file": "00_万人会服标准板.png",
        "refs": [
            "05_老张_普通顾客_角色三视图.png",
            "06_刘姐_普通顾客_角色三视图.png",
        ],
        "style": (
            "8K超高清，方形服装标准设定板，超写实真人电影感，与项目顾客定妆图同一视觉体系。"
            "【用途】竖屏短剧《十万人汤泉》万人群像服装锁；只锁定男女客会服，不锁定任何具体演员脸。"
            "【背景】与顾客定妆图相同的深炭黑到深棕灰摄影棚背景，暖金轮廓光，"
            "无大厅、无水池、无建筑、无文字、无水印。"
            "【安全】全部成年人；上衣完整不透肤，短裤厚实不透肤到膝盖上下；"
            "禁止浴袍、泳装、超短裤、裸露、湿衣。"
            "不要卡通、不要插画、不要3D、不要网红脸、不要可读文字。"
        ),
        "prompt": (
            "根据参考图中的顾客会服，生成一张万人群演会服标准板。"
            "左半边男客会服必须与参考图里的男客会服完全同一套，不允许改款："
            "浅灰蓝色软质棉质睡衣式会服，圆领、短排暗扣/暗门襟长袖上衣，同色及膝短裤，"
            "米白厚底防滑拖鞋，白色厚毛巾搭在肩上，右腕黑金智能手牌；"
            "展示正面全身、侧面全身、背面全身，以及领口、短裤腰头、拖鞋、毛巾局部特写。"
            "右半边女客会服必须与参考图里的女客会服完全同一套，不允许改款："
            "浅藕粉色软质莫代尔棉质睡衣式会服，小翻领暗门襟长袖上衣，同色及膝短裤，"
            "米白厚底防滑拖鞋，白色厚毛巾搭在手臂上，右腕黑金智能手牌；"
            "展示正面全身、侧面全身、背面全身，以及领口、短裤、拖鞋、毛巾局部特写。"
            "关键要求：颜色、领型、面料质感、短裤长度、拖鞋造型必须与参考图顾客会服一致，"
            "不要换成更粉、更蓝、更短、更像家居服或瑜伽服；不要拉链外露成运动衫。"
            "【颜值与身材铁则】男女样板都必须高颜值、精神干净、像短剧群演优选："
            "男模特约28到35岁中国男性，五官端正立体，短发清爽，肩背挺拔，腰腹平坦，"
            "身材匀称偏精干，绝不要大肚子、啤酒肚、臃肿、驼背、油腻脸。"
            "女模特约25到32岁中国女性，五官精致自然，发型利落，体态纤长挺拔，腰线清晰，"
            "绝不要臃肿、大肚腩、垮肩、过度网红整容脸。"
            "模特只是匿名高颜值成年人样板，表情自然平静，不做夸张表情墙；"
            "不要复制参考图里老张或刘姐的脸、年龄、发型和体型。"
            "底部放与参考图一致的男女会服配色条。"
        ),
    },
]


def main():
    parser = argparse.ArgumentParser(description="生成《十万人汤泉》EP01 人物定妆图")
    parser.add_argument("--file", action="append", help="只生成指定文件，可重复传入")
    parser.add_argument(
        "--customers",
        action="store_true",
        help="只生成顾客角色：孙总、老张、刘姐、小李",
    )
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--workers", type=int, default=4, help="并发生成数量，默认4")
    args = parser.parse_args()
    if args.workers < 1:
        raise SystemExit("--workers 不能小于1")
    if args.file and args.customers:
        raise SystemExit("--file 与 --customers 不能同时使用")

    customer_files = {
        "02_孙总_顾客代表_角色三视图.png",
        "05_老张_普通顾客_角色三视图.png",
        "06_刘姐_普通顾客_角色三视图.png",
        "07_小李_普通顾客_角色三视图.png",
    }
    catalog = CHARACTERS + COSTUME_BOARDS
    selected = []
    for item in catalog:
        if item["file"] in SKIP_FILES:
            continue
        if args.file and item["file"] not in args.file:
            continue
        if args.customers and item["file"] not in customer_files:
            continue
        selected.append(item)
    if not selected:
        raise SystemExit("未找到待生成角色")
    if SKIP_FILES:
        print(f"已跳过：{', '.join(sorted(SKIP_FILES))}", flush=True)

    os.makedirs(OUT_DIR, exist_ok=True)
    size = fix_size(SIZE)
    started_at = time.monotonic()

    print(f"模型：gpt-image-2")
    print(f"尺寸：{size}")
    print(f"待生成：{len(selected)} 张")
    workers = min(args.workers, len(selected))
    print(f"并发数：{workers}", flush=True)

    def generate_one(item):
        role_started_at = time.monotonic()
        print(f"  → 开始：{item['file']}", flush=True)
        client = get_client()
        output = os.path.join(OUT_DIR, item["file"])
        prompt = strip_prompt_spaces(item.get("style", STYLE) + item["prompt"])
        ref_names = item.get("refs") or []
        if ref_names:
            ref_paths = [os.path.join(OUT_DIR, name) for name in ref_names]
            missing = [path for path in ref_paths if not os.path.isfile(path)]
            if missing:
                raise FileNotFoundError(f"缺少参考图：{', '.join(missing)}")
            image_b64 = with_retry(
                lambda p=prompt, r=ref_paths: image_to_image(client, p, size, r),
                retries=args.retries,
            )
        else:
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
    print(f"人物图并发生成完成，总耗时 {time.monotonic() - started_at:.1f}s。")


if __name__ == "__main__":
    main()
