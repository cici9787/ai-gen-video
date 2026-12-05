#!/usr/bin/env python3
"""用 AI Gateway 调用 gpt-image-2p5-flare 生成图片。

用法:
  export AI_GATEWAY_API_KEY=...
  python vidu/3_generate_image.py
  python vidu/3_generate_image.py --prompt "其他描述" --out /tmp/other.png
"""

import argparse
import base64
import os
from pathlib import Path

from openai import OpenAI

MODEL = "gpt-image-2p5-flare"
BASE_URL = "https://api.in.zhihu.com/v1"
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "output" / "巴菲特吃午餐_T骨.png"
DEFAULT_PROMPT = (
    "巴菲特坐在牛排馆里吃午餐。桌上是他最常被提到的点单："
    "一份三分熟 T 骨牛排、双份薯饼，旁边一杯樱桃可乐。"
    "写实摄影，暖色餐厅灯光，餐盘和食物清晰，人物是老年白发、戴眼镜的巴菲特。"
)


def generate(prompt: str, out: Path) -> None:
    client = OpenAI(
        base_url=BASE_URL,
        api_key=os.environ["AI_GATEWAY_API_KEY"],
        max_retries=0,
    )
    response = client.images.generate(model=MODEL, prompt=prompt)
    b64 = response.data[0].b64_json
    if not b64:
        raise SystemExit("响应里没有 b64_json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(base64.b64decode(b64))


def main():
    parser = argparse.ArgumentParser(description="调用 gpt-image-2p5-flare 文生图")
    parser.add_argument("--prompt", default=DEFAULT_PROMPT, help="图片描述，默认是巴菲特午餐")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help=f"输出 png 路径，默认 {DEFAULT_OUT}")
    args = parser.parse_args()
    out = Path(args.out)
    generate(args.prompt, out)
    print(f"已写入 {out}")


if __name__ == "__main__":
    main()
