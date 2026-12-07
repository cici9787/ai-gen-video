#!/usr/bin/env python3
"""为每个分镜写视频动态描述词。

输入是同一条事迹和对应的绘画描述词，输出一条动态描述。
默认读取 output/<人物>/文案.json 与 output/<人物>/绘画提示词.json。

用法:
  export AI_GATEWAY_API_KEY=...
  python vidu/5_generate_motion_prompt.py
  python vidu/5_generate_motion_prompt.py --title 曹操
"""

import argparse
import json
import os
from pathlib import Path

from openai import OpenAI

from paths import motion_file, paint_file, story_file

# 工作流里是「豆包·1.5·Pro·32k」，网关上没有该模型，改用可用的豆包 2.1 Pro。
MODEL = "doubao-seed-2p1-pro"
BASE_URL = "https://api.in.zhihu.com/v1"
DEFAULT_TITLE = "巴菲特"

SYSTEM_PROMPT = """你是历史人物短剧的动作导演。根据本镜剧情和参考画面，写一条可直接交给 Vidu 的 8 秒视频提示词。

8 秒里要演完一个小剧情，不能只摆弄道具。按时间组织三个有因果的节拍：
- 0–2秒：先让观众看懂这一镜的处境。用表情、视线和身边的物件交代她面对什么，动作先停住。
- 2–5秒：演她做出的选择。选择要能看出来，例如收回笔、放下别人准备的稿、把东西按在胸口，不要只换一个站位。
- 5–8秒：让选择产生可见结果。情绪和构图一起变，停在结果已经发生、下一件事即将开始的瞬间。

每镜安排一次有动机的空间或构图变化：从前景穿到后景、从桌边跟到门口，或用门框遮挡、焦点转移揭示相邻区域。允许同场景的一次短切，或用连续运镜完成；不用同一镜强行换年代、换地点。选一种主运镜配合剧情，别只写“推近脸部”，也别把推拉摇移全堆在 8 秒里。

参考画面决定人物、服装、道具和场景，剧情决定动作的目的。保持角色外貌、肤色，以及参考画面的3D动画电影画风；皮肤、头发和光影维持动画渲染质感，不要写成实拍或照片。不要补入参考画面没有的人物或主要道具，不出现可读文字或品牌标志。空景必须全程无人物，用至少两个相互关联的环境或道具变化推进，例如风掀窗帘、室外光扫过地板，镜头穿过窗框后才揭示室内。可用环境和道具象征难以直接呈现的事件，不描绘伤害过程或血腥画面，不把画面演绎当成新的史实。

年份、作品和事件以输入为准，不要换成更早的旧事。只输出一段可执行的中文画面指令，写清各时间段实际发生什么，不写创作解释。不生成台词、口型、旁白或字幕。"""


def load_lines(path: Path, key: str) -> list[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    content = data.get(key, data)
    if isinstance(content, list):
        lines = [str(item).strip() for item in content]
    else:
        lines = [part.strip() for part in str(content).split("\n\n")]
    lines = [item for item in lines if item]
    if not lines:
        raise SystemExit(f"没有读到内容：{path}")
    return lines


def generate_one(
    client: OpenAI, paint_prompt: str, story: str, previous_motion: str = ""
) -> str:
    user = f"本镜剧情：{story}\n参考画面：{paint_prompt}"
    if previous_motion:
        user += f"\n前一镜（仅用于避免重复动作和运镜，不沿用其场景或人物）：{previous_motion}"
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user},
        ],
        temperature=0.8,
        timeout=180,
    )
    text = (response.choices[0].message.content or "").strip()
    if not text:
        raise SystemExit("模型没有返回动态描述词")
    return text


def main():
    parser = argparse.ArgumentParser(description="为每个分镜写动态描述词")
    parser.add_argument("--title", default=DEFAULT_TITLE, help="人物名")
    parser.add_argument("--story", default="", help="文案 json，默认 output/<人物>/文案.json")
    parser.add_argument("--prompts", default="", help="绘画提示词 json，默认 output/<人物>/绘画提示词.json")
    parser.add_argument("--out", default="", help="结果 json，默认 output/<人物>/动态描述词.json")
    args = parser.parse_args()

    story_path = Path(args.story) if args.story else story_file(args.title)
    prompt_path = Path(args.prompts) if args.prompts else paint_file(args.title)
    stories = load_lines(story_path, "content")
    prompts = load_lines(prompt_path, "output")
    if len(stories) != len(prompts):
        raise SystemExit(f"事迹 {len(stories)} 条，绘画提示词 {len(prompts)} 条，数量不一致")

    client = OpenAI(
        base_url=BASE_URL,
        api_key=os.environ["AI_GATEWAY_API_KEY"],
        max_retries=0,
    )
    motions = []
    for i, (paint_prompt, story) in enumerate(zip(prompts, stories), 1):
        print(f"生成 {i}/{len(prompts)}")
        motions.append(generate_one(client, paint_prompt, story, motions[-1] if motions else ""))

    out = Path(args.out) if args.out else motion_file(args.title)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"output": motions}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"已写入 {out}，共 {len(motions)} 条")


if __name__ == "__main__":
    main()
