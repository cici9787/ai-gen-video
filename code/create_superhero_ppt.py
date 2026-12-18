"""Generate a Chinese superhero deck with original illustrated portraits.

Run: python3 code/create_superhero_ppt.py
Output: outputs/超能英雄图鉴.pptx
Text and layout remain editable; portraits are embedded PNG illustrations.
"""

from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

from draw_superhero_portraits import render


ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "outputs" / "超能英雄图鉴.pptx"
EMU = 914400
SW, SH = 13.333, 7.5
BG = "0B1020"
PANEL = "182239"
WHITE = "F5F7FF"
MUTED = "A6B5CF"
GOLD = "FFD166"
FONT = "PingFang SC"
slides = []
images = {}


def u(value):
    return str(round(value * EMU))


def rgb(value):
    return f'<a:srgbClr val="{value}"/>'


def shape(x, y, w, h, fill=PANEL, radius=True, stroke=None, rotation=0):
    """Editable vector shape (rectangle/round rectangle/ellipse/triangle)."""
    global sid
    sid += 1
    geometry = "roundRect" if radius is True else "rect" if radius is False else radius
    line = f'<a:ln w="12700"><a:solidFill>{rgb(stroke)}</a:solidFill></a:ln>' if stroke else '<a:ln><a:noFill/></a:ln>'
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="Shape {sid}"/>'
            '<p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>'
            f'<a:xfrm rot="{rotation}"><a:off x="{u(x)}" y="{u(y)}"/>'
            f'<a:ext cx="{u(w)}" cy="{u(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="{geometry}"><a:avLst/></a:prstGeom>'
            f'<a:solidFill>{rgb(fill)}</a:solidFill>{line}</p:spPr></p:sp>')


def text(x, y, w, h, value, size=20, color=WHITE, bold=False, align="l", lines=None):
    """Editable text box with one paragraph per line."""
    global sid
    sid += 1
    chunks = lines if lines is not None else value.split("\n")
    paras = []
    for chunk in chunks:
        rpr = (f'<a:rPr lang="zh-CN" sz="{round(size * 100)}" b="{int(bold)}">'
               f'<a:solidFill>{rgb(color)}</a:solidFill>'
               f'<a:latin typeface="{FONT}"/><a:ea typeface="{FONT}"/></a:rPr>')
        paras.append(f'<a:p><a:pPr algn="{align}"/><a:r>{rpr}<a:t>{escape(chunk)}</a:t>'
                     '</a:r><a:endParaRPr lang="zh-CN"/></a:p>')
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="Text {sid}"/>'
            '<p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr>'
            f'<a:xfrm><a:off x="{u(x)}" y="{u(y)}"/>'
            f'<a:ext cx="{u(w)}" cy="{u(h)}"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/>'
            '<a:ln><a:noFill/></a:ln></p:spPr>'
            '<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" anchor="ctr"/>'
            '<a:lstStyle/>' + ''.join(paras) + '</p:txBody></p:sp>')


def portrait(x, y, w, h, index, name):
    """Place an embedded original PNG with an accessible shape name."""
    global sid
    sid += 1
    images.setdefault(index, render(index))
    slide_number = len(slides) + 1
    entries = slide_images.setdefault(slide_number, [])
    entries.append(index)
    relation = len(entries) + 1
    return (f'<p:pic><p:nvPicPr><p:cNvPr id="{sid}" name="{escape(name)}原创人物插画"/>'
            '<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
            f'<p:blipFill><a:blip r:embed="rId{relation}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
            '<p:spPr><a:xfrm><a:off x="' + u(x) + '" y="' + u(y) +
            '"/><a:ext cx="' + u(w) + '" cy="' + u(h) +
            '"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>')


slide_images = {}


def start(section, number):
    global sid
    sid = 1
    parts = [shape(0, 0, SW, SH, BG, False),
             shape(0, 0, .10, SH, GOLD, False),
             text(.50, .30, 4, .30, f"HERO FILES  /  {section}", 11, GOLD, True),
             text(12.15, 7.05, .55, .25, f"{number:02}", 10, MUTED, align="r")]
    return parts


def footer(parts, label="漫威 × DC · 经典角色能力速览"):
    parts.append(shape(.5, 6.88, 12.32, .012, "34425C", False))
    parts.append(text(.52, 7.01, 10, .23, label, 10, MUTED))


def add(parts):
    slides.append(''.join(parts))


def badge(parts, x, y, label, color):
    parts.append(shape(x, y, 1.0, 1.0, color, "ellipse"))
    parts.append(text(x, y + .19, 1, .50, label, 26, BG, True, "ctr"))


# Cover
p = start("THE POWER GUIDE", 1)
p += [shape(8.25, 1.15, 3.7, 3.7, "162A49", "ellipse"),
      shape(9.0, 1.92, 2.2, 2.2, "28416A", "ellipse"),
      shape(9.62, 2.42, .95, .95, GOLD, "ellipse"),
      shape(8.05, 4.15, .70, .70, "D44857", "ellipse"),
      shape(11.55, 1.30, .48, .48, "53C7E6", "ellipse"),
      text(.75, 1.38, 6.9, 1.1, "超能英雄图鉴", 46, WHITE, True),
      text(.78, 2.72, 6.5, .65, "他们是谁？他们能做什么？", 25, GOLD, True),
      text(.8, 3.7, 5.75, 1.10, "8 位经典英雄  ×  8 种不同的守护方式", 18, MUTED),
      text(.8, 5.55, 5.3, .45, "漫威 & DC 代表性角色介绍", 15, WHITE)]
footer(p, "角色能力以常见漫画与影视设定概括；不同版本会有差异")
add(p)

# Overview
p = start("OVERVIEW", 2)
p += [text(.75, .90, 9, .72, "先认识这 8 位英雄", 34, WHITE, True),
      text(.77, 1.72, 11, .35, "从天赋异能到科技装备，英雄的力量并不只有一种来源。", 16, MUTED)]
overview = [
    ("超人", "DC · 外星能力", "S", "53C7E6"), ("蝙蝠侠", "DC · 装备与训练", "B", "8493B1"),
    ("神奇女侠", "DC · 神性力量", "W", "E9B95B"), ("闪电侠", "DC · 神速力", "F", "E97862"),
    ("蜘蛛侠", "漫威 · 变异能力", "S", "E35B68"), ("钢铁侠", "漫威 · 科技装甲", "I", "EAB962"),
    ("奇异博士", "漫威 · 魔法", "D", "967CE5"), ("绯红女巫", "漫威 · 混沌魔法", "W", "E676AD"),
]
for i, (name, origin, letter, color) in enumerate(overview):
    col, row = i % 4, i // 4
    x, y = .75 + col * 3.13, 2.32 + row * 2.05
    p += [shape(x, y, 2.88, 1.77), shape(x + .20, y + .20, .07, 1.32, color, False)]
    p.append(portrait(x + .39, y + .19, 1.13, 1.35, i, name))
    p += [text(x + 1.60, y + .41, 1.16, .43, name, 18, WHITE, True),
          text(x + 1.60, y + .93, 1.16, .57, origin, 12, MUTED)]
footer(p)
add(p)


heroes = [
    dict(name="超人", en="SUPERMAN", team="DC", type="外星能力", symbol="S", color="53C7E6",
         intro="来自氪星的英雄，在地球阳光下展现惊人力量。",
         powers=[("超凡力量", "拥有极强的力量与耐力。"), ("飞行与高速", "可以飞行，快速抵达险情现场。"),
                 ("热视线", "从眼部释放高温能量；还有超感官。")],
         note="能力会随作品版本变化；氪石常被设定为弱点。", tag="力量 / 飞行 / 感官"),
    dict(name="蝙蝠侠", en="BATMAN", team="DC", type="装备与训练", symbol="B", color="8493B1",
         intro="没有超能力，却凭借智慧、训练与装备守护哥谭。",
         powers=[("侦探推理", "擅长收集线索、分析与制定策略。"), ("格斗训练", "长期训练，具备出色的近身作战能力。"),
                 ("科技装备", "使用蝙蝠镖、战衣与各类载具。")],
         note="重要区别：他并非超能力者，强项是准备与判断。", tag="推理 / 格斗 / 科技"),
    dict(name="神奇女侠", en="WONDER WOMAN", team="DC", type="神性力量", symbol="W", color="E9B95B",
         intro="亚马逊战士，兼具强大体能、战斗技巧与同理心。",
         powers=[("超强体能", "具备出色的力量、速度与耐力。"), ("真言套索", "标志性装备，用于束缚并促使说出真相。"),
                 ("战斗技艺", "精通近战，常使用盾牌等装备。")],
         note="出身与力量来源因不同作品设定而有所差异。", tag="力量 / 套索 / 战斗"),
    dict(name="闪电侠", en="THE FLASH", team="DC", type="神速力", symbol="F", color="E97862",
         intro="与“神速力”相连，以速度改变战局的英雄。",
         powers=[("极速移动", "以远超常人的速度移动与反应。"), ("高速救援", "能在短时间内疏散人群、处理险情。"),
                 ("振动穿透", "在部分设定中通过高速振动穿过物体。")],
         note="时间旅行等能力属于特定故事设定，并非每版相同。", tag="速度 / 反应 / 救援"),
    dict(name="蜘蛛侠", en="SPIDER-MAN", team="漫威", type="变异能力", symbol="S", color="E35B68",
         intro="邻家英雄彼得·帕克，在城市中用能力帮助他人。",
         powers=[("攀墙与敏捷", "可附着墙面，动作灵活，反应迅速。"), ("蜘蛛感应", "能提前感知临近的危险。"),
                 ("蛛丝行动", "常用自制蛛丝发射器摆荡、救援。")],
         note="彼得·帕克常见设定中的蛛丝主要依靠发射器。", tag="敏捷 / 感应 / 蛛丝"),
    dict(name="钢铁侠", en="IRON MAN", team="漫威", type="科技装甲", symbol="I", color="EAB962",
         intro="托尼·斯塔克以工程技术打造高性能战甲。",
         powers=[("动力战甲", "装甲增强防护、力量与机动性。"), ("飞行与能量", "使用推进系统飞行，发射能量攻击。"),
                 ("发明创造", "持续研发装备，针对任务升级方案。")],
         note="主要力量来自战甲；技术能力与资源同样关键。", tag="装甲 / 飞行 / 工程"),
    dict(name="奇异博士", en="DOCTOR STRANGE", team="漫威", type="魔法", symbol="D", color="967CE5",
         intro="从外科医生转为秘术大师，守护现实世界。",
         powers=[("法术护盾", "施展防护、束缚等多类法术。"), ("传送法门", "开启传送门，迅速跨越空间。"),
                 ("维度知识", "理解神秘维度，处理超自然威胁。")],
         note="时间相关能力常依赖特定法器或作品设定。", tag="法术 / 传送 / 维度"),
    dict(name="绯红女巫", en="SCARLET WITCH", team="漫威", type="混沌魔法", symbol="W", color="E676AD",
         intro="旺达·马克西莫夫，拥有强大而复杂的魔法能力。",
         powers=[("念力操控", "移动或影响周围物体与能量。"), ("能量攻击", "释放魔法能量，形成防护或攻击。"),
                 ("现实改写", "在部分故事中可改变现实的局部规则。")],
         note="能力强度与表现随漫画、电影等版本而变化。", tag="念力 / 魔法 / 现实"),
]

for idx, hero in enumerate(heroes, 3):
    p = start(f"{hero['team'].upper()}  /  {hero['en']}", idx)
    color = hero["color"]
    p += [shape(.74, 1.02, 4.35, 5.48, PANEL),
          portrait(1.08, 1.26, 3.67, 4.40, idx - 3, hero["name"]),
          text(1.18, 5.44, 3.50, .40, hero["en"], 19, WHITE, True, "ctr"),
          text(5.62, 1.02, 6.8, .75, hero["name"], 37, WHITE, True),
          text(5.66, 1.92, 6.45, .54, hero["intro"], 17, MUTED),
          shape(5.63, 2.64, 1.33, .37, color),
          text(5.74, 2.685, 1.12, .25, hero["type"], 12, BG, True, "ctr"),
          text(5.64, 3.28, 5, .40, "核心技能  /  TOP 3", 17, GOLD, True)]
    for j, (skill, description) in enumerate(hero["powers"]):
        y = 3.78 + j * .78
        p += [shape(5.63, y, 6.94, .69, PANEL),
              shape(5.63, y, .07, .69, color, False),
              text(5.85, y + .16, 1.66, .38, skill, 17, WHITE, True),
              text(7.50, y + .17, 4.82, .35, description, 14, MUTED)]
    p += [text(5.67, 6.34, 6.9, .28, f"小提示：{hero['note']}", 11, MUTED)]
    footer(p, f"{hero['team']}  ·  {hero['tag']}")
    add(p)

# Comparison / closing
p = start("POWER MAP", 11)
p += [text(.72, .87, 10, .66, "一张表看懂英雄的力量", 33, WHITE, True),
      text(.74, 1.58, 10, .38, "不同来源，各有所长：能力不是衡量英雄的唯一标准。", 16, MUTED)]
headers = ["角色", "能力来源", "代表技能", "阵营"]
xs, ws = [.75, 3.02, 6.03, 11.18], [2.16, 2.87, 5.02, 1.40]
p.append(shape(.73, 2.12, 11.88, .48, "293A57"))
for x, w, head in zip(xs, ws, headers):
    p.append(text(x + .13, 2.20, w - .15, .27, head, 13, GOLD, True))
for i, h in enumerate(heroes):
    y = 2.65 + i * .475
    p.append(shape(.73, y, 11.88, .445, PANEL if i % 2 == 0 else "111B2D"))
    vals = [h["name"], h["type"], h["tag"].replace(" / ", " · "), h["team"]]
    for x, w, val in zip(xs, ws, vals):
        p.append(text(x + .13, y + .085, w - .15, .28, val, 13, WHITE if x == xs[0] else MUTED, x == xs[0]))
p += [shape(.74, 6.57, 11.87, .36, "25314C"),
      text(.95, 6.62, 11.50, .25, "真正的英雄：用自己的力量守护他人。", 13, GOLD, True, "ctr")]
footer(p, "能力描述基于常见版本；不同漫画与影视作品可能有所不同")
add(p)


def xml(value):
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + value).encode("utf-8")


def write_pptx(path):
    n = len(slides)
    ct = (['<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
           '<Default Extension="xml" ContentType="application/xml"/>',
           '<Default Extension="png" ContentType="image/png"/>',
           '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>',
           '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>',
           '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>',
           '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>',
           '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>',
           '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'])
    ct += [f'<Override PartName="/ppt/slides/slide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>' for i in range(1, n + 1)]
    types = '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">' + ''.join(ct) + '</Types>'
    rels = '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    def rel(rid, kind, target):
        return f'<Relationship Id="rId{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/{kind}" Target="{target}"/>'
    presentation = ('<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
                    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
                    'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
                    '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
                    '<p:sldIdLst>' + ''.join(f'<p:sldId id="{256+i}" r:id="rId{i+2}"/>' for i in range(n)) +
                    f'</p:sldIdLst><p:sldSz cx="{u(SW)}" cy="{u(SH)}" type="screen16x9"/>'
                    '<p:notesSz cx="6858000" cy="9144000"/></p:presentation>')
    pres_rels = rels + rel(1, "slideMaster", "slideMasters/slideMaster1.xml") + ''.join(
        rel(i + 2, "slide", f"slides/slide{i}.xml") for i in range(1, n + 1)) + '</Relationships>'
    master = ('<p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
              'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
              'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
              '<p:cSld name="Master"><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/>'
              '<p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/>'
              '<a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/>'
              '</a:xfrm></p:grpSpPr></p:spTree></p:cSld><p:clrMap accent1="accent1" accent2="accent2" '
              'accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" '
              'bg1="lt1" bg2="lt2" folHlink="folHlink" hlink="hlink" tx1="dk1" tx2="dk2"/>'
              '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>'
              '<p:txStyles><p:titleStyle/><p:bodyStyle/><p:otherStyle/></p:txStyles></p:sldMaster>')
    layout = ('<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
              'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
              'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" type="blank" preserve="1">'
              '<p:cSld name="Blank"><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/>'
              '<p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/>'
              '<a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/>'
              '</a:xfrm></p:grpSpPr></p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/>'
              '</p:clrMapOvr></p:sldLayout>')
    colors = [('dk1', '000000'), ('lt1', 'FFFFFF'), ('dk2', BG), ('lt2', WHITE),
              ('accent1', GOLD), ('accent2', '53C7E6'), ('accent3', 'E35B68'),
              ('accent4', '967CE5'), ('accent5', 'E9B95B'), ('accent6', '8493B1'),
              ('hlink', '53C7E6'), ('folHlink', '967CE5')]
    theme = ('<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Hero Dark">'
             '<a:themeElements><a:clrScheme name="Hero Dark">' + ''.join(
                 f'<a:{k}>{rgb(v)}</a:{k}>' for k, v in colors) +
             '</a:clrScheme><a:fontScheme name="Hero Fonts"><a:majorFont><a:latin typeface="Arial"/>'
             f'<a:ea typeface="{FONT}"/><a:cs typeface="Arial"/></a:majorFont>'
             '<a:minorFont><a:latin typeface="Arial"/>'
             f'<a:ea typeface="{FONT}"/><a:cs typeface="Arial"/></a:minorFont></a:fontScheme>'
             '<a:fmtScheme name="Hero Format"><a:fillStyleLst><a:solidFill><a:schemeClr val="accent1"/>'
             '</a:solidFill><a:solidFill><a:schemeClr val="accent2"/></a:solidFill>'
             '<a:solidFill><a:schemeClr val="accent3"/></a:solidFill></a:fillStyleLst>'
             '<a:lnStyleLst><a:ln w="9525"><a:solidFill><a:schemeClr val="accent1"/>'
             '</a:solidFill></a:ln><a:ln w="25400"><a:solidFill><a:schemeClr val="accent2"/>'
             '</a:solidFill></a:ln><a:ln w="38100"><a:solidFill><a:schemeClr val="accent3"/>'
             '</a:solidFill></a:ln></a:lnStyleLst><a:effectStyleLst><a:effectStyle><a:effectLst/>'
             '</a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle>'
             '<a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>'
             '<a:bgFillStyleLst><a:solidFill><a:schemeClr val="lt1"/></a:solidFill>'
             '<a:solidFill><a:schemeClr val="lt2"/></a:solidFill>'
             '<a:solidFill><a:schemeClr val="dk1"/></a:solidFill></a:bgFillStyleLst>'
             '</a:fmtScheme></a:themeElements><a:objectDefaults/><a:extraClrSchemeLst/></a:theme>')
    path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(path, 'w', ZIP_DEFLATED) as z:
        def put(name, content):
            z.writestr(name, xml(content))
        put('[Content_Types].xml', types)
        put('_rels/.rels', rels + rel(1, 'officeDocument', 'ppt/presentation.xml') +
            rel(2, 'metadata/core-properties', 'docProps/core.xml') +
            rel(3, 'extended-properties', 'docProps/app.xml') + '</Relationships>')
        put('docProps/core.xml', '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>超能英雄图鉴</dc:title><dc:creator>Cline</dc:creator></cp:coreProperties>')
        put('docProps/app.xml', f'<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"><Application>Microsoft Office PowerPoint</Application><Slides>{n}</Slides></Properties>')
        put('ppt/presentation.xml', presentation)
        put('ppt/_rels/presentation.xml.rels', pres_rels)
        put('ppt/slideMasters/slideMaster1.xml', master)
        put('ppt/slideMasters/_rels/slideMaster1.xml.rels', rels + rel(1, 'slideLayout', '../slideLayouts/slideLayout1.xml') + rel(2, 'theme', '../theme/theme1.xml') + '</Relationships>')
        put('ppt/slideLayouts/slideLayout1.xml', layout)
        put('ppt/slideLayouts/_rels/slideLayout1.xml.rels', rels + rel(1, 'slideMaster', '../slideMasters/slideMaster1.xml') + '</Relationships>')
        put('ppt/theme/theme1.xml', theme)
        for index, image in images.items():
            z.writestr(f'ppt/media/hero{index + 1}.png', image)
        for i, content in enumerate(slides, 1):
            put(f'ppt/slides/slide{i}.xml',
                '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
                'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
                'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
                '<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/>'
                '<p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm>'
                '<a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/>'
                '<a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>' + content +
                '</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>')
            put(f'ppt/slides/_rels/slide{i}.xml.rels',
                rels + rel(1, 'slideLayout', '../slideLayouts/slideLayout1.xml') +
                ''.join(rel(j + 2, 'image', f'../media/hero{index + 1}.png')
                        for j, index in enumerate(slide_images.get(i, []))) +
                '</Relationships>')
    return n


if __name__ == '__main__':
    print(f"已生成 {write_pptx(DEST)} 页：{DEST}")