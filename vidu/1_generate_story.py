#!/usr/bin/env python3
"""调用「生成文案员工」，走 AI Gateway。

输入是人物名，输出 JSON：{"content": "五段传记短剧文案", "title": "标题"}。

用法:
  export AI_GATEWAY_API_KEY=...
  python vidu/1_generate_story.py
  python vidu/1_generate_story.py --title 曹操
"""

import argparse
import json
import os
import time
from datetime import date
from pathlib import Path

from openai import APIConnectionError, APITimeoutError, OpenAI

from paths import story_file

# 工作流里是「豆包·2.0·pro」。网关上该模型已停用，改用可用的豆包 2.1 Pro。
MODEL = "doubao-seed-2p1-pro"
BASE_URL = "https://api.in.zhihu.com/v1"
DEFAULT_TITLE = "巴菲特"
SCENE_COUNT = 5

SYSTEM_PROMPT = """你是公众人物短剧编剧。把主角的真实事迹写成按时间推进的五镜短剧。

先看这个人现在是否还在公开活动，再选题：
- 还在公开活动的人，五镜全部写最近 12 个月内、越靠近今天越好的公开事件。多年前的成名作、出道、旧演唱会、旧热搜，哪怕至今仍最有名，也不要占任何一镜。
- 五镜按时间从较早的近期事件写到最新的一件。最后一镜必须是目前能确认的最新进展，不要用旧作回顾收尾。
- 已经不在世，或近一年没有可确认的公开活动时，才改写其最有辨识度的历史事迹，并在每段写清年代。
- 作品要写观众叫得出名字、而且就发生在这个时间范围内的那一部。不确定的最新细节宁可省略，不要用旧闻凑满五镜。

五段各有任务：
1. 钩子：开头一句写出具体的处境和代价，让观众想知道主角下一步怎么选。出生背景只有服务情节时才提。
2. 起势：主角遇到有事实依据的阻力，主动做出第一个选择，拿到可见的小结果。
3. 翻盘：用此前建立的能力、资源或选择扭转局势，兑现第一个大爽点，并引出更高的代价。
4. 再升级：让前面的成果碰上下一道真实难关，写清主角采取的不同办法，留出最终结果。
5. 兑现：落在具体成果或新局面，回收开头的矛盾或道具意象，不再另写总结。

- 爽感来自“压力或预期 → 主角主动选择 → 局势改变”，不是堆“逆袭”“打脸”“传奇”等词。
- 在已经限定的时间范围里，优先选真正有因果的事件；后发生不等于有因果。不要为了知名度退回多年前。资料不足时，用真实结果形成前后反差。
- 每段只讲一个主要事件，但要写够 8 秒能演完的剧情：先有处境，再有主角的选择，最后有看得见的结果。不要只写一个动作。加入一个能拍出来的地点、物件或环境变化作为画面支点。
- 不编造台词、内幕、数据、动机或历史事件；不确定的细节宁可省略。用于画面表现的道具不写成有史料记载的事实。
- 标题要有具体反差，准确、不夸大。只输出合法 JSON，字段为 title 和 content。
- content 是包含五段的字符串，段落之间以空行分隔，不加编号或小标题。"""


def parse_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`").removeprefix("json").strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit(f"模型没有返回 JSON：{text[:200]}")
    return json.loads(text[start : end + 1])


def generate(title: str) -> dict:
    client = OpenAI(
        base_url=BASE_URL,
        api_key=os.environ["AI_GATEWAY_API_KEY"],
        max_retries=0,
    )
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"今天是 {date.today().isoformat()}。人物：{title}\n"
                "如果这个人仍在公开活动，只写最近 12 个月内的真实事件，"
                "最后一镜写目前最新的进展。不要写多年前的成名作、出道或旧演唱会。\n"
                f"只输出恰好 {SCENE_COUNT} 个分镜，段落之间用空行分隔。"
            ),
        },
    ]
    last_error: Exception | None = None
    for attempt in range(1, 4):
        try:
            response = client.chat.completions.create(
                model=MODEL,
                messages=messages,
                temperature=0.7,
                timeout=300,
            )
            break
        except (APITimeoutError, APIConnectionError) as exc:
            last_error = exc
            if attempt == 3:
                raise
            print(f"文案请求超时，{attempt * 5} 秒后重试（{attempt}/3）", flush=True)
            time.sleep(attempt * 5)
    else:
        raise last_error or RuntimeError("文案请求失败")
    result = parse_json(response.choices[0].message.content)
    content = result.get("content", "")
    parts = content if isinstance(content, list) else str(content).split("\n\n")
    parts = [str(part).strip() for part in parts if str(part).strip()]
    if len(parts) != SCENE_COUNT:
        raise SystemExit(f"文案应为 {SCENE_COUNT} 个分镜，实际是 {len(parts)} 个")
    result["content"] = "\n\n".join(parts)
    return result


def main():
    parser = argparse.ArgumentParser(description="调用生成文案员工")
    parser.add_argument("--title", default=DEFAULT_TITLE, help="人物名")
    parser.add_argument("--out", default="", help="结果 json 路径，默认 output/<人物>/文案.json")
    args = parser.parse_args()

    result = generate(args.title)
    out = Path(args.out) if args.out else story_file(args.title)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"已写入 {out}")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
