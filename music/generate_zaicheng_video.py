#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 Vidu Q4 生成《再撑一年》分镜视频。

Token 读环境变量 VIDU_TOKEN；没设时用 ~/.cursor/mcp.json 里的 vidu-domestic。
成片静音，只铺原曲，所以 with_audio=False。

先看报价，不提交：
    python music/generate_zaicheng_video.py --quote-only

生成第一镜（默认）：
    python music/generate_zaicheng_video.py

生成第 2 到第 5 镜：
    python music/generate_zaicheng_video.py --shot 02-05

已提交过会接着等任务，不重复扣积分。要重做：
    python music/generate_zaicheng_video.py --force

后面的分镜加进 SHOTS，再用 --shot 02 这样指定。
一张参考图走图生视频，锁住场景首帧；多张参考图走参考生视频。
"""

import argparse
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "music" / "output" / "再撑一年"
SCENE = BASE / "场景"
CAST = BASE / "人物"
OUT = BASE / "视频"

MODEL_VERSION = "3.4"  # Vidu Q4
RESOLUTION = "1080p"
ASPECT_RATIO = "9:16"
MOVEMENT = "medium"

SILENT = (
    "9:16竖屏，真人电影级写实，像纪实电影。镜头运动平稳连续。"
    "画面里不出现字幕、歌词、可读文字和水印，招牌和灯箱模糊不可读。"
    "人物不唱歌、不对口型。无台词、无旁白、无配音。"
)

SHOTS = [
    {
        "id": "01",
        "duration": 7,
        "images": [SCENE / "01_城中村夜景.png"],
        "prompt": (
            "首帧从参考图的城中村夜景开始，镜头从三四层楼高的位置继续平稳下降，"
            "穿过几乎贴在一起的握手楼，黑色电线把夜空切成碎块，落到楼下夜市巷子。"
            "炒粉摊的铁锅猛地蹿起一团火苗，几个食客挤在塑料凳上低头吃宵夜，摊主擦汗。"
            "路人自然，各忙各的，不看镜头。镜头最后停在夜市上方。"
        ),
    },
    {
        "id": "02",
        "duration": 7,
        "images": [CAST / "阿川.png", SCENE / "01_城中村夜景.png"],
        "prompt": (
            "镜头从夜市灯光里沿着斑驳的楼体外墙往上爬，经过一扇扇亮着或黑着的窗，"
            "停在一扇很窄的窗前。窗里是阿川，白衬衫，和衣躺在单人床上，睁眼看天花板，"
            "疲惫但睡不着，只有眨眼。窗外楼下的暖光在他脸上晃。镜头隔着玻璃缓慢推近到半身，"
            "停在他睁着的眼睛上。外貌、短发和白衬衫以阿川参考图为准，不锁姿势。"
            "楼和窄窗以城中村夜景参考图为准。"
        ),
    },
    {
        "id": "03",
        "duration": 4,
        "images": [CAST / "青年阿川.png", SCENE / "03_火车站出站口.png"],
        "prompt": (
            "阴天白天的火车站出站口。闸机已经打开，人潮往外涌，拉杆箱滚过地面。"
            "青年阿川背着崭新的深灰双肩包，单肩一甩背好，从人群里挤出闸机，抬头张望，"
            "青涩、紧张又兴奋，眼睛到处看。头顶指示牌被穿堂风吹得直晃，牌上没有文字。"
            "旁边有人举着空白接站牌踮脚找人。镜头在他前方手持后退跟拍。"
            "外貌和格子衬衫、新双肩包以青年阿川参考图为准，不锁姿势。出站闸机和广场以场景参考图为准。"
        ),
    },
    {
        "id": "04",
        "duration": 10,
        "images": [CAST / "青年阿川.png", CAST / "父亲背影.png", SCENE / "03_火车站出站口.png"],
        "prompt": (
            "阴天白天的站外广场。青年阿川回头望向出站闸机。闸机栏杆后面，父亲只有背影，"
            "旧藏青夹克，站在人流里一动不动，不挥手，不转身，始终不露正脸。"
            "阿川看了几秒，眼神不舍但倔，不哭。他转回身，抬头看广场对面比人还密的高楼，咬了下嘴唇。"
            "一个黄牛凑上来拉他的胳膊，他摆摆手，紧了紧双肩包带，迈步走进人群，背影越来越小。"
            "镜头先在阿川肩后看父亲，再转到阿川正面，最后拉开成大全景。动作舒缓，把十秒走满。"
            "青年阿川的外貌以青年阿川参考图为准。父亲的背影、夹克和花白短发以父亲背影参考图为准。"
            "广场、栏杆和远处高楼以火车站场景参考图为准。"
        ),
    },
    {
        "id": "05",
        "duration": 7,
        "images": [CAST / "青年阿川.png", SCENE / "03_火车站出站口.png"],
        "prompt": (
            "阴天白天，站外广场的栏杆边起风。青年阿川把崭新双肩包往栏杆上一放，风把包带吹得直甩。"
            "他拉开拉链，包里只有两件叠好的衣服和一本旧笔记本。他愣了一下，低头自己笑了，"
            "把拉链拉上，重新背好，然后抬头。身后旅客拖着行李来来往往。"
            "镜头从包的近景拉到他的半身。笑容带点自嘲和少年气的倔。"
            "外貌和服装以青年阿川参考图为准，不锁姿势。栏杆、车站和高楼以场景参考图为准。"
        ),
    },
    {
        "id": "06",
        "duration": 7,
        "images": [CAST / "阿川.png", SCENE / "02_阿川小屋.png"],
        "prompt": (
            "深夜，阿川小屋里只开一盏床头暖黄小灯。阿川坐在床沿，手机贴在耳边，低头听着，眼睛垂着。"
            "听完，他把手机拿到身前，拇指在屏幕上点了一下，停住很久，最后轻轻按下去，把手机扣在腿上，然后抬头看向窗外。"
            "手机屏幕始终背对镜头，只是一片反光。镜头固定在他侧前方，中近景。"
            "他压着情绪，喉结动一下，嘴唇抿紧，不流泪。"
            "外貌和白衬衫以阿川参考图为准，不锁姿势。单人床、窄窗和暖黄台灯以小屋场景参考图为准。"
        ),
    },
    {
        "id": "07",
        "duration": 7,
        "images": [CAST / "阿川.png", SCENE / "02_阿川小屋.png"],
        "prompt": (
            "深夜，从阿川肩后看出小屋的窄窗。对面楼近得几乎伸手可及，一扇窗里亮着暖灯，"
            "一家三口围着小桌吃饭，孩子在笑，父母给孩子夹菜。镜头慢慢转到阿川侧脸，"
            "他看了很久，抬起手，用指尖在玻璃上轻轻碰了一下那盏灯的倒影，指尖停在玻璃上。"
            "羡慕但不酸，眼里有一点光。对面那扇窗是画面里最亮的光，映在他脸上。"
            "外貌和白衬衫以阿川参考图为准，不锁姿势。窄窗和小屋以场景参考图为准。"
        ),
    },
    {
        "id": "08",
        "duration": 7,
        "images": [
            CAST / "阿川.png",
            CAST / "王姐.png",
            SCENE / "09_隔断房走廊.png",
            SCENE / "02_阿川小屋.png",
        ],
        "prompt": (
            "更深的夜里，王姐打着手电走在窄走廊里，挨个推一推门确认锁好，腰上的钥匙串一晃一晃。"
            "走到阿川门口，她顺手把一袋橘子挂在门把上，面无表情，动作利落，然后继续往前走。"
            "镜头穿过门到屋里，阿川躺在床上睁着眼。墙那边床板吱呀一响，他眼珠往墙那边转了一下，"
            "然后用手指在床单上一下一下轻点。走廊只有手电光束，屋里很暗，窗外微光照着他的脸。"
            "王姐的外貌、碎花上衣和钥匙以王姐参考图为准。阿川的外貌和白衬衫以阿川参考图为准，都不锁姿势。"
            "窄走廊和房门以走廊场景参考图为准，床和小屋以小屋场景参考图为准。"
        ),
    },
    {
        "id": "09",
        "duration": 7,
        "images": [
            CAST / "阿川.png",
            CAST / "老周.png",
            SCENE / "02_阿川小屋.png",
            SCENE / "07_老周小屋.png",
        ],
        "prompt": (
            "深夜。阿川侧身把耳朵贴在薄墙上，屏住呼吸，眼睛看着前方。镜头沿着墙面平移，像穿过这面墙。"
            "墙那边老周穿着黄色骑手服，刚跑完夜单，黄色头盔挂在床头挂钩上，头盔侧面贴着孩子画的小太阳。"
            "他必须在前五秒内露脸。他盘腿坐在床上，举着手机视频，对着屏幕里的女儿笑，满脸疲惫一下子化开，眼角皱纹挤在一起。"
            "手机屏幕背对镜头。两边都只有一点暖光。"
            "阿川的外貌以阿川参考图为准。老周的脸、黄色骑手服和头盔以老周参考图为准，不锁姿势。"
            "阿川这边的墙以阿川小屋参考图为准，老周这边的床和头盔挂钩以老周小屋参考图为准。"
        ),
    },
    {
        "id": "10",
        "duration": 8,
        "images": [
            CAST / "阿川.png",
            CAST / "老周.png",
            SCENE / "07_老周小屋.png",
            SCENE / "02_阿川小屋.png",
        ],
        "prompt": (
            "深夜，一墙之隔。老周凑近手机，压低声音对女儿说话，嘴在动，表情温柔又认真，说完对着屏幕点头。"
            "手机屏幕背对镜头。镜头横移穿过墙面回到阿川这边：阿川背靠着同一面墙坐在床上，嘴唇无声地动了一下，"
            "像跟着说了同一句话，然后闭上眼睛。最后一面薄墙把画面左右分开，两人背靠墙的同一位置，左右对称。"
            "两边各一点暖光。老周像在哄孩子，也像在给自己打气。阿川平静，不唱歌，只是嘴唇轻动。"
            "老周的外貌和黄色骑手服以老周参考图为准。阿川的外貌和白衬衫以阿川参考图为准，不锁姿势。"
            "老周这边以老周小屋参考图为准，阿川这边以阿川小屋参考图为准。"
        ),
    },
    {
        "id": "11",
        "duration": 5,
        "images": [CAST / "老周.png", SCENE / "08_雨夜十字路口.png"],
        "prompt": (
            "深夜下雨的十字路口，低机位在路口正前方。十几个骑手停成一排等红灯，雨衣往下滴水，"
            "老周在排头，黄色头盔上的小太阳贴纸在雨里发亮。开场一秒多红灯就变绿，所有人同时拧动车把冲出去，"
            "冲出去的动作在三秒内完成。车灯连成一条光河，溅起水花，从镜头两侧掠过。"
            "等灯时疲惫，绿灯一亮干脆利落。老周的脸、黄色骑手服和头盔以老周参考图为准，不锁姿势。"
            "路口、红绿灯和湿路面以场景参考图为准。路牌没有可读文字。"
        ),
    },
    {
        "id": "12",
        "duration": 5,
        "images": [
            CAST / "阿川.png",
            CAST / "老周.png",
            CAST / "小雅.png",
            CAST / "王姐.png",
            SCENE / "09_隔断房走廊.png",
        ],
        "prompt": (
            "夜里，镜头在窄走廊一端正对三扇门。三扇门几乎同时打开：阿川叼着牙刷探出头，"
            "老周拎着刚取的外卖袋，小雅双手端着一碗冒热气的泡面。三人一愣，随即互相短短笑一下，点了下头。"
            "开门、对视、点头必须在前两秒内完成。之后楼梯口的王姐伸手把走廊灯往亮里拧了一格，整条走廊暖起来。"
            "阿川、老周、小雅、王姐的外貌和服装分别以各自参考图为准，不锁姿势。窄走廊、三扇门和楼梯口以走廊场景参考图为准。"
        ),
    },
    {
        "id": "13",
        "duration": 4,
        "images": [CAST / "阿川.png", SCENE / "04_地铁车厢.png"],
        "prompt": (
            "早上八点的早高峰地铁，车厢冷白顶灯。车门刚开，人潮立刻往里涌，把站在门口的阿川整个推进车厢，"
            "他的脸被挤得贴在对面车门玻璃上，双肩包被挤到胸前，皱眉憋气，又习以为常。"
            "旁边一个上班族边站边啃包子，另一个闭着眼补觉。镜头在车厢里正对车门。"
            "阿川的外貌、白衬衫和深灰双肩包以阿川参考图为准，不锁姿势。车厢、车门和扶手以地铁场景参考图为准。"
        ),
    },
    {
        "id": "14",
        "duration": 10,
        "images": [CAST / "阿川.png", SCENE / "05_开放办公区.png"],
        "prompt": (
            "白天上午的开放办公区，冷白顶灯照得人脸发灰。阿川坐在工位上。手机一震，他低头看，"
            "手指按着手机边缘按得发白，屏幕只是一片反光，没有可读内容。他抬头，看见邻座同事抱着一个纸箱站起来，"
            "纸箱里放着一盆小绿植，同事体面地笑着跟大家点点头，转身往外走。远处同事刷卡走出门禁闸机，闸机门在他身后合上。"
            "阿川收回目光，不敢多看，强装镇定，手心全是汗，在裤子上擦了擦。镜头从他的近景摇到远处闸机，再回到他。"
            "动作把十秒走满。阿川的外貌和白衬衫以阿川参考图为准，不锁姿势。成排工位和门禁闸机以办公区场景参考图为准。"
        ),
    },
    {
        "id": "15",
        "duration": 7,
        "images": [CAST / "阿川.png", SCENE / "06_楼梯间.png"],
        "prompt": (
            "白天午休，阿川一个人坐在消防楼梯台阶上。他从双肩包里摸出一张折得很旧的纸，打开看了一会儿，眉头紧。"
            "纸背对镜头，只看得见折痕，没有字。他沿着旧折痕把纸一下一下折好，拉开双肩包最贴身的内侧夹层，"
            "把纸塞进去，按了按，拉上拉链，然后对着小窗深吸一口气，眼神变硬。镜头在他侧前方，中近景。"
            "小窗透进一束侧光。阿川的外貌、白衬衫和双肩包以阿川参考图为准，不锁姿势。楼梯、栏杆和小窗以楼梯间场景参考图为准。"
        ),
    },
    {
        "id": "16",
        "duration": 7,
        "images": [CAST / "阿川.png", SCENE / "05_开放办公区.png"],
        "prompt": (
            "深夜十一点，偌大的办公区一片漆黑，只有远处一个工位亮着灯，阿川坐在那里。镜头慢慢推近。"
            "他一手敲键盘，一手拿着半块冷面包咬了一口，用力嚼，盯着屏幕，喉结动了一下，硬是咽下去，没出声，接着敲。"
            "下颌绷紧，眼眶微红但不掉泪。显示器内容模糊不可读。只有他头顶一盏灯和屏幕冷光。"
            "阿川的外貌和白衬衫以阿川参考图为准，不锁姿势。工位布局以办公区场景参考图为准，但其他工位全黑。"
        ),
    },
    {
        "id": "17",
        "duration": 7,
        "images": [CAST / "阿川.png", SCENE / "02_阿川小屋.png"],
        "prompt": (
            "深夜，床头小灯暖黄。阿川把衣柜里的衣服一件件扯出来，胡乱塞进旧双肩包，动作又快又急，像赌气。"
            "拉链拉到一半，他的手停住，整个人泄了气。他慢慢直起身，环顾这间窄屋：一张单人床、一个塑料衣柜、"
            "墙上贴满便利贴但字不可读，屋里只有一把椅子。眼神扫过时有愧疚。镜头跟着他的视线缓慢环摇一圈，回到他的脸。"
            "他最后低头看着半开的包。阿川的外貌和白衬衫以阿川参考图为准，不锁姿势。小屋陈设以场景参考图为准。"
        ),
    },
    {
        "id": "18",
        "duration": 7,
        "images": [CAST / "阿川.png", SCENE / "02_阿川小屋.png"],
        "prompt": (
            "深夜，床头灯关了，只剩窗口斜进来的一道冷白月光，正好落在床底。阿川一脚把半开的双肩包踹进床底，"
            "包滑进那道月光里，月光照在包的一角。他坐到床沿，拿起手机贴到嘴边，深吸一口气，挤出一个很用力的笑，"
            "嘴轻轻动，像在给家里发语音。说完把手机扣在胸口，仰面倒在床上，眼睛红了。镜头先低机位看床底的包，再升到他的脸。"
            "手机屏幕背对镜头。不出现声音，他不唱歌。阿川的外貌和白衬衫以阿川参考图为准，不锁姿势。小屋以场景参考图为准。"
        ),
    },
    {
        "id": "19",
        "duration": 6,
        "images": [
            CAST / "阿川.png",
            CAST / "王姐.png",
            SCENE / "02_阿川小屋.png",
            SCENE / "09_隔断房走廊.png",
        ],
        "prompt": (
            "临近春节的夜里。阿川站在墙上的挂历前，用指甲在其中一格上用力划了一道，挂历只看得见格子，没有数字和文字。"
            "有人敲门，他转身开门。王姐站在更亮的走廊灯光里，把一盒冒热气的饺子往他手里一塞，摆摆手转身就走，钥匙串响，不多看他一眼。"
            "阿川捧着饺子愣了一下，低头看着，露出全片第一个真正放松的笑。镜头从挂历近景转到门口的双人中景。"
            "屋里暖黄。阿川的外貌和白衬衫以阿川参考图为准，王姐的外貌、碎花上衣和钥匙以王姐参考图为准，都不锁姿势。"
            "挂历、床和房门以小屋场景参考图为准，门外走廊以走廊场景参考图为准。"
        ),
    },
    {
        "id": "20",
        "duration": 4,
        "images": [SCENE / "11_城中村黎明.png"],
        "prompt": (
            "首帧贴着城中村黎明参考图里阿川那扇窄窗，随即匀速向后、向上拉开，整栋握手楼慢慢露出来。"
            "一扇扇小窗里还亮着灯：有人在洗漱，有人刚进门放下包，有人抱着孩子来回走，都不看镜头。"
            "天空从头顶的深蓝转到远处的灰白，天边刚泛白，窗里的暖灯还亮着。最后拉成整栋楼的大全景。"
        ),
    },
    {
        "id": "21",
        "duration": 7,
        "images": [
            CAST / "阿川.png",
            CAST / "老周.png",
            CAST / "小雅.png",
            SCENE / "10_清晨早餐摊.png",
        ],
        "prompt": (
            "清晨，淡金色阳光从巷口照进来。早餐摊蒸笼掀开，热气被照亮。阿川、老周、小雅必须在前三点五秒内挤在同一张折叠桌边，"
            "各自低头吃早饭，老周的黄色头盔放在桌角。三人几乎同时喝完最后一口豆浆，互相看一眼，很累但轻松。"
            "随后阿川背起旧双肩包起身，走进巷口晨光里赶早班的人群，背影融进人潮。镜头先是桌边三人中景，再跟着阿川的背影拉远。"
            "三人外貌和服装分别以阿川、老周、小雅参考图为准，不锁姿势。蒸笼、折叠桌和巷子以早餐摊场景参考图为准。招牌不可读。"
        ),
    },
]


def parse_shots(text: str) -> list[str]:
    wanted = []
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start, end = part.split("-", 1)
            for number in range(int(start), int(end) + 1):
                wanted.append(f"{number:02d}")
        else:
            wanted.append(f"{int(part):02d}")
    return wanted


def load_vidu():
    path = ROOT / "vidu" / "6_generate_videos.py"
    spec = importlib.util.spec_from_file_location("vidu_videos", path)
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    spec.loader.exec_module(module)
    return module


def portrait_ref(path: Path) -> Path:
    """图生视频会跟着参考图的画幅走，横图先居中裁成 9:16 再上传。"""
    if ASPECT_RATIO != "9:16":
        return path
    from PIL import Image

    image = Image.open(path).convert("RGB")
    width, height = image.size
    target_width = height * 9 // 16
    if abs(width * 16 - height * 9) < 32:
        return path
    if target_width > width:
        raise SystemExit(f"参考图太窄，裁不成 9:16：{path}")
    left = (width - target_width) // 2
    cropped = image.crop((left, 0, left + target_width, height))
    dest = OUT / "参考图" / f"{path.stem}_9x16.png"
    dest.parent.mkdir(parents=True, exist_ok=True)
    cropped.save(dest)
    return dest


def request_args(shot: dict, uris: list[str]) -> dict:
    kind = "img2video" if len(uris) == 1 else "character2video"
    return {
        "type": kind,
        "model_version": MODEL_VERSION,
        "text": f"{shot['prompt']}{SILENT}",
        "images": uris,
        "duration": shot["duration"],
        "resolution": RESOLUTION,
        "aspect_ratio": ASPECT_RATIO,
        "movement_amplitude": MOVEMENT,
        "with_audio": False,
        "schedule_mode": "normal",
    }


def quote_or_exit(client, args: dict, shot_id: str) -> int:
    result = client.call("quote_generation", args)
    if not result.get("can_submit") or result.get("cost_credits") is None:
        raise SystemExit(f"{shot_id} 报价不可提交：{result}")
    return int(result["cost_credits"])


def generate_one(vidu, shot: dict, *, quote_only: bool, force: bool) -> None:
    missing = [str(path) for path in shot["images"] if not path.is_file()]
    if missing:
        raise SystemExit("缺少参考图：\n" + "\n".join(missing))

    out = OUT / f"{shot['id']}.mp4"
    receipt = OUT / f"{shot['id']}.json"
    if out.is_file() and out.stat().st_size > 0 and not force:
        print(f"已有视频，跳过：{out}")
        return

    client = vidu.Vidu(vidu.vidu_token())
    vidu.retry_call(client.connect, "连接 Vidu")
    images = [portrait_ref(path) for path in shot["images"]] if len(shot["images"]) == 1 else list(shot["images"])
    print("上传参考图：" + "、".join(path.name for path in images))
    uris = [vidu.upload_image(client, path) for path in images]
    args = request_args(shot, uris)
    cost = quote_or_exit(client, args, shot["id"])
    print(f"{shot['id']} 预计消耗 {cost} 积分（{args['type']}，{shot['duration']}秒）")
    if quote_only:
        return

    OUT.mkdir(parents=True, exist_ok=True)
    task_id = ""
    if receipt.is_file() and not force:
        task_id = json.loads(receipt.read_text(encoding="utf-8")).get("id") or ""
        if task_id:
            print(f"继续等待已提交任务：{task_id}")
    if not task_id:
        receipt.write_text('{"id": null}', encoding="utf-8")
        try:
            task = client.call("generate", args)
        except vidu.ViduError as exc:
            if not exc.retryable and (400 <= exc.status < 500 or exc.code == "AuditSubmitIllegal"):
                receipt.unlink(missing_ok=True)
            raise
        task_id = task["id"]
        receipt.write_text(
            json.dumps({"id": task_id, "cost_credits": cost}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"已提交：{task_id}")

    uri = vidu.retry_call(lambda: vidu.wait_task(client, task_id), f"查询视频 {task_id}")
    vidu.download_video(uri, out)
    print(f"已写入 {out}")


def main() -> None:
    parser = argparse.ArgumentParser(description="用 Vidu 生成《再撑一年》分镜视频")
    parser.add_argument("--shot", default="01", help="分镜编号，可用逗号或区间，如 02,03 或 02-05")
    parser.add_argument("--quote-only", action="store_true", help="只报价，不提交生成")
    parser.add_argument("--force", action="store_true", help="忽略已有视频和任务回执，重新提交")
    args = parser.parse_args()

    wanted = parse_shots(args.shot)
    known = {item["id"]: item for item in SHOTS}
    missing = [shot_id for shot_id in wanted if shot_id not in known]
    if missing:
        raise SystemExit(f"没有分镜 {', '.join(missing)}。目前有：{'、'.join(known)}")

    vidu = load_vidu()
    for shot_id in wanted:
        generate_one(vidu, known[shot_id], quote_only=args.quote_only, force=args.force)


if __name__ == "__main__":
    main()
