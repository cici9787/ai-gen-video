#!/usr/bin/env python3
"""先生成主角标准角色图，供所有分镜图生图时锁定人物身份。"""

import argparse
import base64
import os
import time
import urllib.request
from pathlib import Path

from openai import OpenAI

from paths import character_file, character_prompt_file, story_file

TEXT_MODEL = "doubao-seed-2p1-pro"
IMAGE_MODEL = "gpt-image-2p5-sunburst"
BASE_URL = "https://api.in.zhihu.com/v1"
SIZE = "1440x2560"
IMAGE_MAX_RETRIES = 3

SYSTEM_PROMPT = """你是影视角色定妆设计师。根据历史人物姓名和五段传记，写一条主角标准角色图提示词。

- 主角必须是25岁以上的成年半写实3D动画角色，选择其最具代表性的成年阶段。
- 明确人种、肤色、脸型、发型、发色、眼镜、体型和端庄基础服装；依据可靠常识，不确定的细节不要编造。
- 保留人物辨识度但不照片级复刻真人脸部。单人、全身、自然站姿、正面略偏四分之三、双手可见。
- 素净暖灰摄影棚背景，柔和均匀布光，不含剧情场景、配角、道具、文字、标志或水印。
- 服装完整宽松，不暴露、不紧身，不使用舞台性感造型。
- 只输出一段可直接用于生图的中文提示词。"""


def save_image(result, output: Path) -> None:
    item = result.data[0]
    if getattr(item, "b64_json", None):
        output.write_bytes(base64.b64decode(item.b64_json))
    elif getattr(item, "url", None):
        urllib.request.urlretrieve(item.url, output)
    else:
        raise RuntimeError("图片响应没有 b64_json 或 url")


def generate_image(client: OpenAI, model: str, prompt: str, output: Path) -> None:
    """图片响应较大，网关偶发中断时重新发起请求。"""
    for attempt in range(1, IMAGE_MAX_RETRIES + 1):
        try:
            result = client.images.generate(
                model=model,
                prompt=prompt,
                size=SIZE,
                n=1,
            )
            save_image(result, output)
            return
        except Exception as exc:
            if attempt == IMAGE_MAX_RETRIES:
                raise RuntimeError(
                    f"角色参考图连续 {IMAGE_MAX_RETRIES} 次生成失败，最后错误：{exc}"
                ) from exc
            delay = attempt * 3
            print(
                f"图片响应中断（第 {attempt}/{IMAGE_MAX_RETRIES} 次）："
                f"{exc}；{delay} 秒后重试…",
                flush=True,
            )
            time.sleep(delay)


def main() -> None:
    parser = argparse.ArgumentParser(description="生成主角标准角色参考图")
    parser.add_argument("--title", required=True, help="历史人物名")
    parser.add_argument("--story", default="", help="文案 JSON 路径")
    parser.add_argument("--model", default=IMAGE_MODEL, help="生图模型")
    parser.add_argument("--out", default="", help="角色参考图输出路径")
    args = parser.parse_args()

    story_path = Path(args.story) if args.story else story_file(args.title)
    if not story_path.exists():
        raise SystemExit(f"文案不存在：{story_path}")
    story = story_path.read_text(encoding="utf-8")
    client = OpenAI(
        base_url=BASE_URL,
        api_key=os.environ["AI_GATEWAY_API_KEY"],
        max_retries=0,
    )
    response = client.chat.completions.create(
        model=TEXT_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"人物：{args.title}\n传记：{story}"},
        ],
        temperature=0.3,
        timeout=180,
    )
    prompt = (response.choices[0].message.content or "").strip()
    if not prompt:
        raise SystemExit("模型没有返回角色参考提示词")

    output = Path(args.out) if args.out else character_file(args.title)
    output.parent.mkdir(parents=True, exist_ok=True)
    character_prompt_file(args.title).write_text(prompt + "\n", encoding="utf-8")
    generate_image(client, args.model, prompt, output)
    print(f"角色提示词：{prompt}")
    print(f"已写入角色参考图：{output}")


if __name__ == "__main__":
    main()
