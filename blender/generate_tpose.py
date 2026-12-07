#!/usr/bin/env python3
"""按正面参考图生成一张建模用的正面 T-pose 全身图。

双臂水平伸直，纯白背景，只要这一个人物。
供后续在 Blender 中建模参考。

用法:
  python blender/generate_tpose.py
  python blender/generate_tpose.py --image blender/refs/front.png

密钥读环境变量 AI_GATEWAY_API_KEY，没有时再读 MODEL_API_KEY。
"""

import argparse
import base64
import os
import time
import urllib.request
from pathlib import Path

from openai import OpenAI

ROOT = Path(__file__).resolve().parent
DEFAULT_IMAGE = ROOT / "refs" / "front.png"
DEFAULT_OUTPUT = ROOT / "refs" / "front_tpose.png"
MODEL = "gpt-image-2p5-sunburst"
BASE_URL = "https://api.in.zhihu.com/v1"
SIZE = "2048x1024"

PROMPT = """根据附件正面全身照，生成同一人的一张正面 T-pose 建模参考图。

只画这一个人，全身入镜，从头顶到鞋底都要完整，人物居中，四周留白。
正面正交视角，像站在镜头正前方，不要透视夸张，不要四分之三侧面。

姿势必须是标准 T-pose：
- 双臂向左右完全水平伸直，与肩齐平，和地面平行，形成一条直线。
- 手掌朝下，五指自然并拢，双手不要被袖子挡住。
- 双腿伸直，两脚分开约与髋同宽，脚尖朝前。
- 身体正面朝向镜头，头也正对镜头，不要歪头。

外貌和服装必须与参考图是同一个人：齐刘海、深棕色长卷发、奶油色粗花呢短外套、
外套上的圆形装饰纽扣、同色长裙、白色带蝴蝶结的鞋。
脸型、眼睛、鼻子、嘴唇和肤色贴近参考图。
长发从肩后自然垂下，不要挡住水平伸开的手臂，也不要挡到外套正面的纽扣。

纯白背景。不要地面、墙、影子场景、道具、文字、水印或边框。
光线均匀，像给三维建模用的参考图。"""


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
    raise SystemExit(f"T-pose 生成失败：{last_error}")


def main():
    parser = argparse.ArgumentParser(description="根据正面图生成人物 T-pose")
    parser.add_argument("--image", default=str(DEFAULT_IMAGE), help="正面参考图路径")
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
