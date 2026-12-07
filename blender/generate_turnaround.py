#!/usr/bin/env python3
"""按一张参考图生成建模用的人物全身三视图。

正面、侧面、背面站在同一张白底图里，不带场景。
供后续在 Blender 中建模参考。

用法:
  python blender/generate_turnaround.py
  python blender/generate_turnaround.py --image output/田曦薇/04.png

密钥读环境变量 AI_GATEWAY_API_KEY，没有时再读 MODEL_API_KEY。
"""

import argparse
import base64
import os
import time
import urllib.request
from pathlib import Path

from openai import OpenAI

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_IMAGE = ROOT / "output" / "田曦薇" / "04.png"
DEFAULT_OUTPUT = Path(__file__).resolve().parent / "角色三视图.png"
MODEL = "gpt-image-2p5-sunburst"
BASE_URL = "https://api.in.zhihu.com/v1"
SIZE = "2048x1024"

PROMPT = """根据附件照片生成一张角色建模三视图，只画这同一个人的全身。

画面横向排列三个正交视角，从左到右依次是：正面、左侧面、背面。
三个人物身高相同、比例相同、脚底在同一条水平线上，彼此分开，不要重叠。

姿势：自然站立，双臂微微离开身体，掌心向内，双脚分开约与肩同宽。
不要坐着，不要双手交叠，不要走路。

外貌和服装必须与参考图是同一个人：齐刘海、深棕色长卷发、奶油色粗花呢短外套、
外套上的圆形装饰纽扣、同色长裙、白色鞋。脸型、眼睛、鼻子、嘴唇和肤色贴近参考图。
背面要画出头发和外套、裙子的背面结构，不要另设计一套衣服。

纯白背景。不要椅子、话筒、花、桌子、道具、地面、墙、阴影场景、文字、水印或边框。
光线均匀，像建模参考图，不要写真摄影背景。"""


def api_key() -> str:
    key = os.environ.get("AI_GATEWAY_API_KEY") or os.environ.get("MODEL_API_KEY") or ""
    key = key.strip().strip("\"'")
    if not key:
        raise SystemExit("请先设置环境变量 AI_GATEWAY_API_KEY")
    return key


def save_image(item, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if item.b64_json:
        dest.write_bytes(base64.b64decode(item.b64_json))
        return
    if item.url:
        urllib.request.urlretrieve(item.url, dest)
        return
    raise RuntimeError("响应里没有图片数据")


def generate(image: Path, dest: Path, model: str) -> None:
    client = OpenAI(base_url=BASE_URL, api_key=api_key(), timeout=300, max_retries=0)
    last_error: Exception | None = None
    for attempt in range(1, 4):
        try:
            with image.open("rb") as handle:
                response = client.images.edit(
                    model=model,
                    image=handle,
                    prompt=PROMPT,
                    size=SIZE,
                    n=1,
                )
            save_image(response.data[0], dest)
            return
        except Exception as exc:
            last_error = exc
            if attempt == 3:
                break
            delay = attempt * 5
            print(f"生成失败，{delay} 秒后重试（{attempt}/3）：{exc}", flush=True)
            time.sleep(delay)
    raise SystemExit(f"三视图生成失败：{last_error}")


def main():
    parser = argparse.ArgumentParser(description="根据参考图生成人物全身三视图")
    parser.add_argument("--image", default=str(DEFAULT_IMAGE), help="参考图路径")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="输出图片路径")
    parser.add_argument("--model", default=MODEL, help=f"生图模型，默认 {MODEL}")
    args = parser.parse_args()

    image = Path(args.image)
    if not image.exists():
        raise SystemExit(f"参考图不存在：{image}")
    dest = Path(args.output)
    print(f"参考图：{image}")
    print(f"输出：{dest}")
    generate(image, dest, args.model)
    print(f"已写入 {dest}")


if __name__ == "__main__":
    main()
