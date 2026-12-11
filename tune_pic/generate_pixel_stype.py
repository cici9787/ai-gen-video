#!/usr/bin/env python3
"""生成高品质 3D 动画电影风格的拟人动物图片。

用法:
  export AI_GATEWAY_API_KEY=...
  python tune_pic/generate.py
  python tune_pic/generate.py --prompt "一只拟人熊猫在客栈柜台算账"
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
SIZE = "2560x1440"
HERE = Path(__file__).resolve().parent
DEFAULT_OUT = HERE / "output" / "客房.png"
RETRIES = 3

STYLE = (
    "高品质3D动画电影剧照，拟人动物角色，精细毛发、鳞片或外壳，"
    "布料有真实织纹，五官夸张但结构自然，表情生动。"
    "中国传统客栈，旧木家具和暖色室内陈设，"
    "暖色自然光从侧面窗户照入，浅景深，背景轻微虚化，电影级布光。"
    "画面无文字、无标志、无水印。"
    "Pixar-quality 3D animated film still, anthropomorphic animals, "
    "realistic fur and fabric, expressive stylized faces, Chinese traditional inn, "
    "warm window light, shallow depth of field, cinematic color grading, "
    "no text, no logo, no watermark."
)
DEFAULT_SCENE = (
    "夜晚的客栈客房，两张并排木床，被子盖到胸口。"
    "拟人河狸躺在左边床上，仍穿着深灰粗布外套和芥末黄交领衫，眼睛闭上，安静睡着，前爪放在被子外。"
    "拟人小龙虾躺在右边床上，仍穿着棕色马甲，眼睛闭上，触须放松地搭着，安静睡着。"
    "床边是木窗、暖黄灯笼和简单的旧木柜，窗外夜色安静。"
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
    parser = argparse.ArgumentParser(description="生成 3D 动画客栈风格图片")
    parser.add_argument("--prompt", default=DEFAULT_SCENE, help="画面内容，风格词会自动附上")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="输出图片路径")
    parser.add_argument("--model", default=MODEL, help=f"生图模型，默认 {MODEL}")
    parser.add_argument("--size", default=SIZE, help=f"图片尺寸，默认 {SIZE}")
    args = parser.parse_args()

    prompt = build_prompt(args.prompt)
    output = Path(args.out)
    print(f"模型 {args.model}，尺寸 {args.size}")
    print(prompt)
    generate(prompt, output, args.model, args.size)
    print(f"已写入 {output}")


if __name__ == "__main__":
    main()
