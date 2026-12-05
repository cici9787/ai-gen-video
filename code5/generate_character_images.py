#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""批量生成《看山出山》宣传片人物设定图，供 Vidu 图生视频锁定角色。"""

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
SKIP_FILES = set()

STYLE = (
    "8K超高清，方形商业影视角色设定图，参考电影级八仙过海东方群仙美学："
    "顶级中国古风仙侠电影质感，盛唐至宋式东方审美，云海仙山、金色灵气、玉石法器、"
    "传统织锦与群仙各显神通的英雄式构图结合；只参考高级画风与群像气韵，不复制具体电影角色。"
    "【项目】知乎AI黑客松《看山出山》45秒宣传片，用于Vidu图生视频锁定同一角色。"
    "【固定版式】左侧约40%为角色半身主肖像；右上为同一角色正面、左侧面、背面三个完整全身视图；"
    "右侧中部为平静、好奇、坚定、惊喜四组表情特写；底部为耳朵、爪部、服装材质、能量纹路与专属法器细节；"
    "右下角放5格无文字配色板。所有分区必须保持同一张脸、同一头身比、同一毛色、同一服装和同一体型。"
    "【最高优先级·严格锁定参考图】角色造型必须严格参考basic.png：白色短绒毛覆盖的圆润豆形身体，"
    "头部与身体自然连成一体，没有明显脖颈；两只白色直立三角耳；脸中央是一只极大、圆润饱满、"
    "占据面部主要面积的黑色椭圆鼻子；鼻子左右是两只很小、间距很宽的黑色椭圆眼睛；没有明显嘴巴。"
    "四肢为细短黑色胶质感手臂和双腿，手脚简化圆润。basic.png中的主角佩戴厚实红色针织围巾；"
    "四位创作者看山化身必须移除红围巾，但不得改变脸、鼻子、眼睛、耳朵、身体比例和四肢。"
    "【尾巴铁则】尾巴不是狐狸长尾，绝对不是蓬松长条尾巴；尾巴必须是一颗短小、圆润、白色毛绒球，"
    "像球形绒球贴在身体后下方；背面视图必须清楚展示完整圆球尾巴，侧面视图必须看到圆球尾巴轮廓。"
    "【统一识别】保留参考图的巨大黑鼻子、小眼睛、白色豆形身体、黑色四肢和白色圆球尾巴；"
    "红围巾是主角专属识别物，四位创作者看山不佩戴红围巾，"
    "再加入克制的知乎蓝灵气、蓝金问题灵珠、东方祥云与金色灵纹；聪明、温暖、有亲和力。"
    "【表情铁则】参考图没有嘴巴，任何视图和任何表情都禁止生成嘴、张嘴、牙齿或舌头；"
    "情绪只通过小眼睛方向、头部倾斜、耳朵角度、手势和身体姿态表达。"
    "【精湛道具铁则】所有法器都必须达到中国仙侠电影主角法宝级工艺：独特清晰的轮廓、真实PBR材质、"
    "温润玉石、鎏金铜件、手工雕刻灵纹、晶体折射与克制灵气；功能一眼可读，不能像廉价游戏装备、"
    "塑料玩具、普通圆球或随意发光的装饰。道具大小适合看山持握，不遮挡巨大黑鼻、眼睛与身份服饰。"
    "【背景】深靛蓝到黑色摄影棚背景，脚下淡金云雾，蓝金轮廓光；不画完整场景，不出现其他人物。"
    "【古风仙侠铁则】所有外搭必须使用传统仙侠服饰语言：交领短袍、云肩、织锦、玉带、护腕、斗笠、"
    "轻甲或仙门配饰；禁止现代西装、夹克、工具背带、赛博护目镜、科幻装甲、电子屏、机械UI和现代鞋。"
    "【电影精致度】每位创作者服装必须有三层以上真实结构：交领内衫、织锦短袍、云肩或披帛；"
    "边缘有手工滚边、暗纹刺绣、玉扣与细流苏，但装饰克制、主次清晰，禁止廉价影楼古装和塑料仙侠网游感。"
    "【画风】真实电影级3D仙侠角色概念设计，毛发细腻、丝绸织锦与玉石材质高级、光影真实；"
    "不是二维漫画，不是廉价游戏建模，不要迪士尼风、盲盒塑料感、幼儿动画、水印、标志或可读文字。"
)

# 主角不再交给模型重绘。basic.png 就是全片唯一主角标准图，确保长相零改动。
BASE_REFERENCE_FILE = "basic.png"
PROMO_REFERENCE_FILE = "宣传图.jpg"

CREATOR_STYLE = (
    "严格以basic.png中的AI看山主角为同一基础形象、同一张脸、同一毛发材质和同一身体比例；"
    "巨大黑色椭圆鼻子、极小黑眼睛、白色豆形身体、黑色细短四肢和白色圆球尾巴全部锁死。"
    "【围巾区分】参考图的厚实红色针织围巾只属于主角；四位创作者看山全部去掉红围巾，"
    "改用各自仙门身份的交领、云肩或窄幅披帛，禁止再次生成红色围巾。"
    "【造型变化参考】严格参考宣传图.jpg中不同看山的中国古风仙侠形态：同一看山基础形象通过仙门服饰、"
    "古风头饰、仙家法宝、脚下云气和专属灵气颜色形成不同身份化身；变化只能覆盖身体局部，不能遮住巨大黑鼻、"
    "小眼睛、白色三角耳和圆球尾巴，不能把角色改成人形比例。"
    "四位创作者看山可以有不同轻量外搭和法器，但必须让人第一眼认出都是宣传图与basic.png中的同一个看山IP。"
    "仍使用角色设定图固定版式；单张图只出现一个角色的多个设定视图，不出现主角，不出现其他看山。"
)

CREATOR_KANSHAN = [
    {
        "file": "01_产品社区看山_众山关系阵盘.png",
        "prompt": (
            "【身份】产品与社区机制视角的创作者看山，象征产品判断、社区结构和高质量互动的破冰效率。"
            "【仙侠身份】仙门策士，擅长观察众山关系、布置连接阵法。"
            "去掉红围巾，穿青绿色交领织锦短袍与祥云云肩，衣缘用暗金丝绣山川脉络，腰间系白玉带；"
            "颈部使用月白色交领，不戴帽子，不遮住白色耳朵、巨大黑鼻和圆球尾巴。"
            "专属法宝是“众山关系阵盘”：双爪可托住的温润青玉圆盘，外缘为古法鎏金铜环与山形纹，"
            "盘中悬浮人、内容、创作者三类不同形态的暖金灵光节点；节点以阵法灵线形成发现、互动、共答路径，"
            "层级清晰、方向明确，无文字、无现代UI、无机械屏幕。"
            "专属观点灵珠固定为暖金色，由阵盘中的多类节点汇聚而成。"
            "气质冷静、敏锐、有仙门谋士风骨；一爪托阵盘，一爪把暖金观点灵珠引向中央。"
            "配色：青玉绿、知乎蓝、鎏金、象牙白。"
        ),
    },
    {
        "file": "02_技术安全看山_护界阵灯.png",
        "prompt": (
            "【身份】技术、安全与隐私边界视角的创作者看山，象征权限、可信与守护。"
            "【仙侠身份】护界阵师，擅长设定权限、守护隐私边界和维持阵法可信。"
            "去掉红围巾，穿深靛蓝交领阵师短袍、冰蓝窄幅云肩、冷银云纹护腕与小型玉冠配饰，"
            "玉冠位于双耳之间但不遮耳；巨大黑鼻、黑色四肢和圆球尾巴保持不变。"
            "专属法宝是“护界阵灯”：古法鎏银灯架、冰晶灯罩、蓝玉灯芯，灯芯外悬浮三层同心护界法环；"
            "法环分别象征公开、授权、私密三层边界，彼此清晰、绝不穿透，表面只有古典六角冰纹与细密阵纹，"
            "没有电子结构、锁头图标、现代文字或机械UI。灯柄、灯盖与流苏具有精湛仙家器物工艺。"
            "专属观点灵珠固定为冰蓝色，被三层透明护界法环稳定包围。"
            "气质严谨、沉着、可信；一爪提阵灯照亮边界，另一爪释放冰蓝观点灵珠。"
            "配色：深靛蓝、冷银、冰蓝、月白。"
        ),
    },
    {
        "file": "03_创作体验看山_文心灵笔.png",
        "prompt": (
            "【身份】内容创作与创作者体验视角的创作者看山，象征灵感、表达、反馈与共答。"
            "【仙侠身份】文心仙士，擅长从众生故事中寻找选题、表达、反馈与共答灵感。"
            "去掉红围巾，佩戴不遮耳朵的小型竹编斗笠，穿月白交领短袍与墨蓝织锦披肩，"
            "颈部只保留轻薄蓝紫披帛，腰挂云纹笔囊；巨大黑鼻、黑色四肢和圆球尾巴完整保留。"
            "专属法宝是“文心灵笔”：乌木笔杆、鎏金祥云笔箍、白玉笔斗、晶莹笔锋，"
            "笔锋流动蓝紫灵墨；挥动时先形成一条清晰灵墨主线，再分叉为选题、表达、反馈、共答四条抽象轨迹，"
            "像仙家书法意象但没有可读文字。笔囊使用宋锦面料、玉扣与细流苏。"
            "专属观点灵珠固定为蓝紫色，由四条灵墨轨迹重新汇聚而成。"
            "气质灵动、富有想象力、善于共情；执笔回望，把蓝紫观点灵珠引向中央问题。"
            "配色：月白、墨蓝、知乎蓝、鎏金、蓝紫。"
        ),
    },
    {
        "file": "04_反方思辨看山_两仪分光鉴.png",
        "prompt": (
            "【身份】反方与批判性思辨视角的创作者看山，不是敌人，而是能照见盲区的高价值反方。"
            "【仙侠身份】两仪辩者，擅长从相反方向照见同一问题，发现认知盲区但不是反派。"
            "这是四位创作者看山中最具思辨气质、最精致的一位，参考电影八仙群像中隐逸智者的从容仙风，"
            "不阴险、不邪恶、不做反派姿态。去掉红围巾，穿三层深紫蓝仙袍：最内层月白交领内衫，"
            "中层深紫暗纹宋锦短袍，外层半透明烟蓝披帛与冷银云纹小云肩；衣缘绣细密两仪回纹，"
            "腰间悬温润白玉两仪佩和极细银色流苏。脚下环绕克制的蓝紫水浪云气；"
            "不戴头盔、不持刀剑，白色耳朵、巨大黑鼻和圆球尾巴完整保留。"
            "专属法宝是极其精致的“两仪分光鉴”：圆形古鉴使用多层冷银錾刻边框，"
            "内嵌深蓝珐琅云雷纹、四枚月白玉扣与一枚温润白玉短柄；"
            "鉴面由阴阳两块透明晶玉无缝拼合，边缘有细微虹彩折射。"
            "同一道蓝金问题灵光进入后，被分成方向相反但互补的紫银观点光谱；"
            "法宝必须像电影主角核心道具，拥有清晰轮廓、精密层次与真实玉石金属质感，不能像普通镜子或廉价圆盘。"
            "禁止问号、文字、人脸倒影、现代玻璃棱镜、盾牌或廉价魔法符号。"
            "专属观点灵珠固定为紫银色，由两仪分光后的互补光谱汇聚而成，象征高价值反方和认知盲区。"
            "气质锐利但友善，通过侧头和身体姿态表现清醒思辨，不增加眉毛或改变参考图五官；"
            "一只爪转动两仪分光鉴，另一只爪把分出的紫银观点灵珠引向中央问题。"
            "配色：深紫蓝、冷银、知乎蓝、月白、少量品红。"
        ),
    },
]

# 45秒宣传片使用“主角看山 + 四位创作者看山”，共五位。
# 四个核心视角：产品社区、技术安全、创作体验、反方思辨。

SPECIAL_BOARDS = [
    {
        "file": "05_五位看山_论道群像构图板.png",
        "refs": [
            "basic.png",
            "宣传图.jpg",
            "01_产品社区看山_众山关系阵盘.png",
            "02_技术安全看山_护界阵灯.png",
            "03_创作体验看山_文心灵笔.png",
            "04_反方思辨看山_两仪分光鉴.png",
        ],
        "style": (
            "8K超高清，方形商业电影群像构图标准板，顶级中国古风仙侠电影概念设计，云海仙山论道台。"
            "这是Vidu群像首帧参考，不是角色三视图。画面无文字、无水印、无Logo。"
        ),
        "prompt": (
            "生成《看山出山》五位看山论道群像构图板。造型丰富度与东方幻想气质参考宣传图.jpg，"
            "同时严格沿用basic.png中看山的巨大黑鼻、小眼睛、"
            "白色豆形身体、黑色四肢、圆球尾巴与高级3D电影风格。画面中必须正好五位看山，不多不少："
            "只有主角看山佩戴basic.png中的厚实红围巾，并双手托住中央蓝金问题灵珠；"
            "其余四位创作者看山全部不戴红围巾，分别持有众山关系阵盘、护界阵灯、"
            "文心灵笔、两仪分光鉴。四件仙家法宝的轮廓、玉石金属材质和灵气颜色必须明显不同。"
            "五位角色在圆形云海论道台上形成电影《八仙》式高低错落群像：主角位于前景偏左，"
            "四位创作者分布在中景左、中、右与后景高台；有人站立、有人倚石、有人立于稍高台面。"
            "所有角色都看向中央蓝金问题光点。"
            "角色互不遮脸，法器轮廓清晰，站位留有间隔，禁止排成一条直线，禁止证件照式并排，禁止复制同一姿势。"
            "中央四颗不同颜色观点灵珠围绕蓝金问题灵珠，颜色分别为暖金、冰蓝、蓝紫、紫银；"
            "背景为深蓝云海、层叠仙山、古典楼阁剪影和金色知识星河。"
            "电影级广角，稳定对称中带变化，适合后续图生视频做极慢环绕；人物不说话、不做口型。"
        ),
    },
]

REAL_CREATOR_STYLE = (
    "8K超高清，方形真人影视角色设定图，超写实中国电影质感，用于《看山出山》宣传片锁定真实创作者本人。"
    "【身份锁定最高优先级】必须严格保留参考照片中本人的脸型、五官比例、眼睛、鼻子、嘴、发型、年龄感、"
    "肤色与个人辨识度，不美化成另一张脸，不网红化，不年轻化，不改变性别，不模仿任何公众人物。"
    "【高颜值但必须真实】在本人真实相貌基础上做电影级轻度妆发与上镜优化：发型整洁有层次，"
    "眉眼精神，肤色健康均匀，适度改善黑眼圈、油光和临时皮肤瑕疵，但保留毛孔、皮肤纹理、"
    "面部骨相、自然细纹和本人辨识特征；通过柔和主光、眼神光、轮廓光和自然表情提升气质。"
    "禁止瘦脸、削下颌、垫鼻、放大眼睛、改变眼距、磨皮成塑料皮肤、过度美白、网红妆、"
    "浓妆、医美脸或把本人生成成陌生高颜值演员。高颜值来自真实状态、妆发、体态和电影光影，不来自换脸。"
    "【体态】身材比例自然匀称，肩颈舒展、站姿挺拔、自信从容；不夸张拉长腿，不改变真实体型，"
    "不生成臃肿、驼背、头大身小或时尚模特式不真实比例。"
    "【固定版式】左侧约45%为本人半身主肖像；右侧为同一人的正面、侧面、背面全身视图；"
    "底部展示自然倾听、认真思考、被新观点启发三种克制表情。所有视图必须是同一个真人。"
    "【统一画面】深靛蓝摄影棚背景，蓝金轮廓光，现代真实服装，专业、可信、有知乎创作者气质。"
    "不出现看山角色，不持奇幻法器，不生成文字、Logo、水印或虚构用户名。"
)

REAL_CREATORS = [
    {
        "file": "06_产品社区_真实创作者.png",
        "refs": ["真人参考图/01_产品社区创作者.png"],
        "style": REAL_CREATOR_STYLE,
        "prompt": (
            "真实创作者A，产品与社区机制视角。严格保留参考照片本人长相。"
            "穿深蓝色现代休闲西装或有设计感的深蓝外套，服装简洁、真实、不夸张；"
            "气质理性敏锐、擅长理解产品机制和社区关系。主肖像身体微侧，目光看向画面中央的暖金光源。"
            "不要卷轴，不要古装，不要把本人变成AI角色。"
        ),
    },
    {
        "file": "07_技术安全_真实创作者.png",
        "refs": ["真人参考图/02_技术安全创作者.png"],
        "style": REAL_CREATOR_STYLE,
        "prompt": (
            "真实创作者B，技术、安全与隐私边界视角。严格保留参考照片本人长相。"
            "穿银灰针织衫搭配深靛蓝简洁外套，服装符合真实技术从业者，沉稳、克制、可信；"
            "主肖像身体微侧，目光看向画面中央的冰蓝光源。不要提灯，不要赛博铠甲，不要改变本人身份。"
        ),
    },
    {
        "file": "08_创作体验_真实创作者.png",
        "refs": ["真人参考图/03_创作体验创作者.png"],
        "style": REAL_CREATOR_STYLE,
        "prompt": (
            "真实创作者C，内容创作与创作者体验视角。严格保留参考照片本人长相。"
            "穿米白上衣搭配墨蓝外套，服装自然、有审美但不是时尚硬照；"
            "气质灵动、有表达欲、善于共情，主肖像身体微侧，目光看向画面中央的蓝紫光源。"
            "不要光笔，不要古装，不要改变本人脸部。"
        ),
    },
    {
        "file": "09_反方思辨_真实创作者.png",
        "refs": ["真人参考图/04_反方思辨创作者.png"],
        "style": REAL_CREATOR_STYLE,
        "prompt": (
            "真实创作者D，高价值反方与批判性思辨视角。严格保留参考照片本人长相。"
            "穿深紫蓝简洁外套，服装当代真实；气质清醒锐利但友善，不塑造成反派。"
            "主肖像身体微侧，目光看向画面中央的紫银光源。不要圆镜，不要阴暗妆容，不要改变本人身份。"
        ),
    },
]

REAL_CREATOR_BOARD = {
    "file": "10_四位真实创作者_论道台群像板.png",
    "refs": [item["file"] for item in REAL_CREATORS],
    "style": (
        "8K超高清，方形真人电影群像关键帧，中国古风仙侠云海论道台与现代真人自然融合，"
        "用于Vidu图生视频锁定四位真实创作者。无文字、无Logo、无水印。"
    ),
    "prompt": (
        "严格使用四张参考图中的四位真实创作者本人，四张脸必须分别保持准确且互不混淆。"
        "四人均以本人真实高颜值状态出镜：妆发整洁、神态自信、体态舒展、电影光影精致，"
        "但禁止换脸、网红化、统一成相似五官或改变年龄与体型。"
        "四人站在同一座深蓝云海论道台，从左到右固定为：产品社区创作者、技术安全创作者、"
        "创作体验创作者、反方思辨创作者。四人高低略有错落，但保持真实自然的社交距离，"
        "共同看向中央蓝金问题光点；暖金、冰蓝、蓝紫、紫银四道观点光线分别连接到对应人物。"
        "人物不握手、不拥抱、不说话、不看镜头，不排成证件照；动作克制，像刚刚发现值得继续对话的人。"
        "必须保留每位本人的真实五官与服装，不新增第五个人，不出现看山角色。"
    ),
}


def generate_item(item, retries):
    started_at = time.monotonic()
    output = os.path.join(OUT_DIR, item["file"])
    prompt = strip_prompt_spaces(item.get("style", STYLE) + item["prompt"])
    ref_names = item.get("refs") or []
    client = get_client()
    if ref_names:
        ref_paths = [os.path.join(OUT_DIR, name) for name in ref_names]
        missing = [path for path in ref_paths if not os.path.isfile(path)]
        if missing:
            raise FileNotFoundError(f"缺少参考图：{', '.join(missing)}")
        image_b64 = with_retry(
            lambda p=prompt, r=ref_paths: image_to_image(client, p, SIZE, r),
            retries=retries,
        )
    else:
        image_b64 = with_retry(lambda p=prompt: text_to_image(client, p, SIZE), retries=retries)
    save_png(image_b64, output)
    return output, time.monotonic() - started_at


def run_parallel(items, workers, retries, label):
    if not items:
        return
    print(f"\n{label}：{len(items)} 张，并发 {min(workers, len(items))}", flush=True)
    failures = []
    started_at = time.monotonic()
    with ThreadPoolExecutor(max_workers=min(workers, len(items))) as executor:
        futures = {executor.submit(generate_item, item, retries): item for item in items}
        pending = set(futures)
        completed = 0
        while pending:
            done, pending = wait(pending, timeout=10, return_when=FIRST_COMPLETED)
            if not done:
                print(
                    f"  … 已等待 {int(time.monotonic() - started_at)}s｜"
                    f"生成中 {min(workers, len(pending))} 张｜已完成 {completed} 张",
                    flush=True,
                )
                continue
            for future in done:
                item = futures[future]
                completed += 1
                try:
                    output, elapsed = future.result()
                    print(f"[{completed}/{len(items)}] 已保存（{elapsed:.1f}s）：{output}", flush=True)
                except Exception as exc:
                    failures.append(item["file"])
                    print(f"[{completed}/{len(items)}] 生成失败：{item['file']}：{exc}", flush=True)
    if failures:
        raise SystemExit(f"{label}失败 {len(failures)} 张：{', '.join(failures)}")


def main():
    parser = argparse.ArgumentParser(description="生成《看山出山》宣传片人物图")
    parser.add_argument("--file", action="append", help="只生成指定文件，可重复传入")
    parser.add_argument(
        "--force",
        action="store_true",
        help="强制覆盖已存在图片；默认自动跳过已生成图片",
    )
    parser.add_argument(
        "--real-creators",
        action="store_true",
        help="同时生成四位真实创作者设定图与真人群像板；需先放入四张本人授权参考照片",
    )
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--workers", type=int, default=4, help="并发生成数量，默认4")
    args = parser.parse_args()
    if args.workers < 1:
        raise SystemExit("--workers 不能小于1")

    os.makedirs(OUT_DIR, exist_ok=True)
    global SIZE
    SIZE = fix_size(SIZE)
    catalog = CREATOR_KANSHAN + SPECIAL_BOARDS + REAL_CREATORS + [REAL_CREATOR_BOARD]
    default_items = CREATOR_KANSHAN + SPECIAL_BOARDS
    if args.real_creators:
        default_items += REAL_CREATORS + [REAL_CREATOR_BOARD]
    selected_names = set(args.file or [item["file"] for item in default_items])
    unknown = selected_names - {item["file"] for item in catalog}
    if unknown:
        raise SystemExit(f"未知文件：{', '.join(sorted(unknown))}")
    selected_names -= SKIP_FILES
    if not args.force:
        existing_files = {
            name for name in selected_names
            if os.path.isfile(os.path.join(OUT_DIR, name))
        }
        if existing_files:
            print(
                f"自动跳过已生成图片：{', '.join(sorted(existing_files))}",
                flush=True,
            )
        selected_names -= existing_files
    if not selected_names:
        raise SystemExit("所有目标人物图均已存在；如需覆盖，请添加 --force")

    print("模型：gpt-image-2")
    print(f"尺寸：{SIZE}")
    print(f"输出：{OUT_DIR}")

    base_path = os.path.join(OUT_DIR, BASE_REFERENCE_FILE)
    if not os.path.isfile(base_path):
        raise SystemExit(f"缺少主角标准参考图：{base_path}")
    print(f"主角标准图（不重绘）：{base_path}", flush=True)
    promo_path = os.path.join(OUT_DIR, PROMO_REFERENCE_FILE)
    if not os.path.isfile(promo_path):
        raise SystemExit(f"缺少不同看山造型参考图：{promo_path}")
    print(f"造型参考图：{promo_path}", flush=True)

    creators = [item for item in CREATOR_KANSHAN if item["file"] in selected_names]
    for item in creators:
        item["refs"] = [BASE_REFERENCE_FILE, PROMO_REFERENCE_FILE]
        item["style"] = STYLE + CREATOR_STYLE
    run_parallel(creators, args.workers, args.retries, "阶段1：生成四位创作者看山")

    # 群像板依赖部分创作者图；单独选择群像板时自动补齐缺失依赖。
    specials = [item for item in SPECIAL_BOARDS if item["file"] in selected_names]
    for item in specials:
        missing_refs = [
            name for name in item.get("refs", [])
            if not os.path.isfile(os.path.join(OUT_DIR, name))
        ]
        if missing_refs:
            dependency_items = [
                creator for creator in CREATOR_KANSHAN if creator["file"] in missing_refs
            ]
            for dependency in dependency_items:
                dependency["refs"] = [BASE_REFERENCE_FILE, PROMO_REFERENCE_FILE]
                dependency["style"] = STYLE + CREATOR_STYLE
            run_parallel(dependency_items, args.workers, args.retries, "补齐群像参考角色")
    run_parallel(specials, min(args.workers, 2), args.retries, "阶段2：生成五位看山群像板")

    real_creators = [item for item in REAL_CREATORS if item["file"] in selected_names]
    run_parallel(real_creators, args.workers, args.retries, "阶段3：生成四位真实创作者设定图")

    if REAL_CREATOR_BOARD["file"] in selected_names:
        missing_refs = [
            name for name in REAL_CREATOR_BOARD["refs"]
            if not os.path.isfile(os.path.join(OUT_DIR, name))
        ]
        if missing_refs:
            dependency_items = [
                item for item in REAL_CREATORS if item["file"] in missing_refs
            ]
            run_parallel(dependency_items, args.workers, args.retries, "补齐真实创作者参考图")
        run_parallel(
            [REAL_CREATOR_BOARD],
            1,
            args.retries,
            "阶段4：生成四位真实创作者群像板",
        )

    print("\n《看山出山》人物图生成完成。", flush=True)


if __name__ == "__main__":
    main()
