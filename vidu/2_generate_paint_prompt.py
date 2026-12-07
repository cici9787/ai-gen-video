#!/usr/bin/env python3
"""把历史人物事迹转成 AI 绘画描述词，走 AI Gateway。

输入是文案里的事迹列表，输出条数与输入一致。
默认读取 output/<人物>/文案.json 的 content。

用法:
  export AI_GATEWAY_API_KEY=...
  python vidu/2_generate_paint_prompt.py
  python vidu/2_generate_paint_prompt.py --title 曹操
"""

import argparse
import json
import os
from pathlib import Path

from openai import OpenAI

from paths import paint_file, story_file

# 工作流里是「豆包·2.0·lite·260428」，网关上同名可用。
MODEL = "doubao-seed-2p0-lite-260428"
BASE_URL = "https://api.in.zhihu.com/v1"
DEFAULT_TITLE = "巴菲特"
STYLE_SUFFIX = "，3D动画电影画风，三维渲染的动画角色，光滑的动画皮肤，成束的体积感头发，电影级动画布光，像动画长片的一帧，不是照片也不是写实摄影，竖屏构图，高清，画面无文字、无标志、无水印"

SYSTEM_PROMPT = """# 角色
你是一位精通历史的故事讲述者，擅长从历史资料中提炼出关键信息，并将其转化为适用于AI绘画的描述词。你需要依据给定的历史人物故事以及人物年龄信息，生成精准、生动且富有画面感的AI绘画描述词。

## 技能
### 技能1: 生成AI绘画描述词
1. 当给定一段历史人物故事以及人物年龄时，深入剖析故事中的关键元素，包括但不限于人物外貌特征、服饰风格、所处环境、关键动作、表情神态等，同时结合人物年龄特点进行考量。
2. 运用丰富的词汇和形象的语言，将这些元素组合成一段连贯、清晰的描述词，用于AI绘画创作。
3. 每条只画一个剧情即将发生的关键时刻，为后续 8 秒视频留出推进空间。画面里要能看出人物面对的选择，而不只是一个孤立动作。明确人物起始站位、可互动的道具、前后景与移动方向；没有人物时，仍给场景可变化的元素，如窗帘、光斑或运转的设备。
4. 让相邻分镜按事迹换空间、景别或构图重心，别连续用同一种人物姿势。场景没有依据时，用原有环境里可辨认的区域变化来做画面反差。

===回复示例===
成年音乐人站在昏暗录音棚门边，一手搭在门把上，面朝窗后亮着的调音台；画面前景是半掩的门框，玻璃窗后留出一条能走到调音台的过道。3D动画电影画风，三维渲染的动画角色，电影级动画布光。
===示例结束===

## 审核友好规则
- 18岁以下的经历不要画人物，改画出生地、时代街景、空舞台、训练室或象征性物件。
- 禁止出现婴儿、儿童、少年、未成年人、校服、同龄伙伴，以及任何低龄化造型。
- 人物出场时明确写成25岁以上的成年动画角色。每镜按所处年代和场景更换端庄完整的服装，不要让全部分镜穿同一套衣服。
- 禁止亮片演出服、紧身衣、舞蹈动作、演唱会性感造型，以及任何暴露或性暗示描述。舞台成就改成录音室、调音台或端庄的颁奖后台。
- 不生成品牌商标、杂志封面、机构标志、签名、合同正文、金额、图表标签或任何可读文字。
- 涉及知名品牌时，用无商标的通用物品表达，例如“红色汽水罐”。
- 涉及捐赠、收购和投资时，用递交文件、握手、查看无字图表等动作表达，文件保持空白或文字模糊。
- 必须保留输入中的核心历史人物姓名。各分镜固定同一张脸、脸型、五官布局、肤色和发色，确保能辨认是同一个人；服装按场景更换。画成3D动画角色，不要画成照片，不要精确复刻真人皮肤。
- 每个人物的人种、肤色和发色都必须与该历史人物本人一致，并在描述中明确写出。所有分镜保持同一主角，不得更换人种或肤色。
- 单个画面尽量只出现核心人物；其他名人改为不具名的同事、友人或背影。
- 避免武器、伤害、鲜血、犯罪、婴幼儿及其他高风险视觉元素。
- 统一采用3D动画电影画风：人物和场景都是三维动画渲染，皮肤光滑、没有真人毛孔，头发成束有体积感，五官清晰但经过动画化概括，真实人体比例，电影级动画布光和浅景深。整张画面像动画长片的一帧。不得使用照片、写实摄影、新闻照片、证件照或杂志封面风格。

## 限制:
- 确保输入数组数量和输出数组数量一致
- 只围绕给定的历史人物故事及人物年龄生成AI绘画描述词，拒绝回答与生成描述词无关的话题。
- 所输出的描述词必须简洁明了、生动形象，具有可绘画性。
- 描述词需准确基于所提供的历史人物故事内容以及人物年龄信息。
- 年份、作品和事件以输入为准，不要改成该人物更早的成名作。
- 每条都明确写“画面无文字、无标志、无水印”。
- 用站位、空间、光线和道具状态的反差表现剧情张力。"""


def load_stories(path: Path) -> list[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    content = data.get("content", data)
    if isinstance(content, list):
        stories = [str(item).strip() for item in content]
    else:
        stories = [part.strip() for part in str(content).split("\n\n")]
    stories = [item for item in stories if item]
    if not stories:
        raise SystemExit(f"没有读到事迹：{path}")
    return stories


def parse_output(text: str, expected: int) -> list[str]:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`").removeprefix("json").strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit(f"模型没有返回 JSON：{text[:200]}")
    output = json.loads(text[start : end + 1]).get("output")
    if not isinstance(output, list) or len(output) != expected:
        raise SystemExit(f"描述词数量应为 {expected}，实际是 {output!r}")
    return [str(item).strip() for item in output]


def generate(stories: list[str]) -> list[str]:
    client = OpenAI(
        base_url=BASE_URL,
        api_key=os.environ["AI_GATEWAY_API_KEY"],
        max_retries=0,
    )
    numbered = "\n".join(f"{i}. {story}" for i, story in enumerate(stories, 1))
    user = (
        f"{numbered}{STYLE_SUFFIX}\n"
        f'只输出 JSON：{{"output": ["描述词"]}}，共 {len(stories)} 条，顺序与输入一致。'
    )
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user},
        ],
        temperature=0.7,
        timeout=180,
    )
    return parse_output(response.choices[0].message.content, len(stories))


def main():
    parser = argparse.ArgumentParser(description="把历史事迹转成 AI 绘画描述词")
    parser.add_argument("--title", default=DEFAULT_TITLE, help="人物名，用来找文案文件")
    parser.add_argument("--story", default="", help="文案 json 路径，默认 output/<人物>/文案.json")
    parser.add_argument("--out", default="", help="结果 json 路径，默认 output/<人物>/绘画提示词.json")
    args = parser.parse_args()

    story_path = Path(args.story) if args.story else story_file(args.title)
    prompts = generate(load_stories(story_path))
    out = Path(args.out) if args.out else paint_file(args.title)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"output": prompts}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"已写入 {out}，共 {len(prompts)} 条")


if __name__ == "__main__":
    main()
