#!/usr/bin/env python3
"""生成洛可可怪诞瓷娃娃风格图片。

用法:
  export AI_GATEWAY_API_KEY=...
  python tune_pic/generate_doll_style.py
  python tune_pic/generate_doll_style.py --prompt "一排相同的瓷娃娃新娘坐在粉色大厅里"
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
DEFAULT_OUT = HERE / "output" / "怪诞人偶.png"
RETRIES = 3

STYLE = (
    "超现实怪诞电影剧照，洛可可华丽风格。角色是精致瓷娃娃，"
    "瓷白皮肤、玻璃眼珠、淡粉腮红、卷发和珍珠头饰，关节隐约可见，表情安静而疏离。"
    "场景是粉金色巴洛克室内，水晶吊灯、丝绒家具、古董镜子和暖金色灯光，背景有浅景深光斑。"
    "画面精致、忧郁、略带不安，但没有血腥、伤口或伤害。"
    "画面无文字、无字幕、无标志、无水印。"
    "Surreal uncanny cinematic still, rococo luxury, porcelain ball-jointed dolls, "
    "glass eyes, pearl hair ornaments, rose-gold baroque interior, crystal chandelier, "
    "warm amber light, shallow depth of field, melancholic and elegant, "
    "no blood, no injury, no text, no logo, no watermark."
)
DEFAULT_SCENE = (
    "粉金色洛可可美容室里，一位金发瓷娃娃安静坐着，穿着奶油色蕾丝礼服和珍珠项链。"
    "另一位戴圆框金丝眼镜、穿鼠尾草绿丝绸的瓷娃娃站在她身侧，"
    "用细小的软毛刷轻轻整理她的玻璃眼妆，两人都没有受伤。"
    "身后是水晶吊灯、雕花镜框和虚化的暖色光斑。"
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
    parser = argparse.ArgumentParser(description="生成洛可可怪诞瓷娃娃风格图片")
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
