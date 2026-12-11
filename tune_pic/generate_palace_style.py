#!/usr/bin/env python3
"""生成月光鎏金云端宫殿风格图片。

用法:
  export AI_GATEWAY_API_KEY=...
  python tune_pic/generate_palace_style.py
  python tune_pic/generate_palace_style.py --prompt "云海上的白金长桥通向珍珠宫殿"
"""

import argparse
import base64
import os
import time
import urllib.request
from pathlib import Path

from openai import OpenAI

MODEL = "gpt-image-2p5-sunburst"
BASE_URL = "https://api.in.zhihu.com/v1"
SIZE = "1440x2560"
HERE = Path(__file__).resolve().parent
DEFAULT_OUT = HERE / "output" / "云阙月殿.png"
RETRIES = 3

STYLE = (
    "超高清东方奇幻概念画，竖屏构图，8K细节，焦点清晰。"
    "云端之上悬浮着月光鎏金宫殿，半透明水晶穹顶像巨大的珍珠贝壳，能看清每一道虹彩纹理。"
    "白玉栏杆有精细浮雕，金丝雕花、瓦片、宫灯和轻纱帷幔都单独刻画，瀑布水丝清楚。"
    "层层云海有近景和远景的体积层次，满月洒下银白色月光，建筑发出柔和珠光。"
    "远处有很小的白衣人影，衣褶清晰，用来衬托宫殿的巨大。画面洁净、梦幻、治愈，"
    "不要文字、字幕、标志和水印，不要模糊，不要蜡像感。"
    "Ultra-detailed ethereal Chinese fantasy concept art, vertical composition, sharp 8K detail, "
    "intricate jade reliefs, individual gold filigree, iridescent crystal shell dome, "
    "clear waterfall strands, layered volumetric clouds, tiny figures with visible robe folds, "
    "crisp focus, luminous and serene, no blur, no text, no logo, no watermark."
)
DEFAULT_SCENE = (
    "夜空中一轮巨大的满月照着云海。一座多层白玉宫殿悬在云涛之间，"
    "顶部是发光的珍珠贝壳形水晶穹顶，瀑布从每一层台地落入云中。"
    "弯曲的白玉长桥连着亭台，桥上有一位穿白色长衣的人缓步前行，桥栏挂着暖色宫灯。"
    "前景是盛开的白色花枝，远处还有几座更小的云上楼阁。"
)


def build_prompt(scene: str) -> str:
    return f"{scene.strip()} {STYLE}"


def save_image(result, output: Path) -> None:
    item = result.data[0]
    output.parent.mkdir(parents=True, exist_ok=True)
    if getattr(item, "b64_json", None):
        output.write_bytes(base64.b64decode(item.b64_json))
    elif getattr(item, "url", None):
        urllib.request.urlretrieve(item.url, output)
    else:
        raise RuntimeError("图片响应没有 b64_json 或 url")


def generate(prompt: str, output: Path, model: str, size: str) -> None:
    client = OpenAI(
        base_url=BASE_URL,
        api_key=os.environ["AI_GATEWAY_API_KEY"],
        max_retries=0,
    )
    for attempt in range(1, RETRIES + 1):
        try:
            result = client.images.generate(model=model, prompt=prompt, size=size, n=1)
            save_image(result, output)
            return
        except Exception as exc:
            if attempt == RETRIES:
                raise RuntimeError(f"连续 {RETRIES} 次生成失败：{exc}") from exc
            delay = attempt * 3
            print(f"生成失败（第 {attempt}/{RETRIES} 次）：{exc}；{delay} 秒后重试…", flush=True)
            time.sleep(delay)


def main() -> None:
    parser = argparse.ArgumentParser(description="生成月光鎏金云端宫殿风格图片")
    parser.add_argument("--prompt", default=DEFAULT_SCENE, help="画面内容，风格词会自动附上")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="输出图片路径")
    parser.add_argument("--model", default=MODEL, help=f"生图模型，默认 {MODEL}")
    parser.add_argument("--size", default=SIZE, help=f"图片尺寸，默认竖屏 {SIZE}")
    args = parser.parse_args()

    prompt = build_prompt(args.prompt)
    output = Path(args.out)
    print(f"模型 {args.model}，尺寸 {args.size}")
    print(prompt)
    generate(prompt, output, args.model, args.size)
    print(f"已写入 {output}")


if __name__ == "__main__":
    main()
