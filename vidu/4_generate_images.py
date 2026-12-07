#!/usr/bin/env python3
"""参考统一角色图，按绘画提示词逐张出图。

先做文本处理，再调用图片编辑模型。
默认读取 output/<人物>/绘画提示词.json，图片写到 output/<人物>/。

用法:
  export AI_GATEWAY_API_KEY=...
  python vidu/4_generate_images.py
  python vidu/4_generate_images.py --title 曹操
"""

import argparse
import base64
import json
import os
from pathlib import Path
import time
import urllib.request

from openai import OpenAI

from paths import character_file, paint_file, project_dir

MODEL = "gpt-image-2p5-flare"
BASE_URL = "https://api.in.zhihu.com/v1"
SIZE = "1440x2560"
DEFAULT_TITLE = "巴菲特"
IMAGE_MAX_RETRIES = 3

# 文本处理节点拼在每条绘画提示词后面。
TEXT_SUFFIX = (
    "，高品质3D动画电影画风，角色是三维渲染的动画人物，皮肤光滑细腻、没有真人毛孔和照片纹理，"
    "头发是成束的体积感发丝，五官清晰但经过动画化概括，真实人体比例，电影级动画布光与浅景深，"
    "整张画面像动画长片的一帧，不是照片，竖屏构图，"
    "只固定同一张脸：脸型、五官布局、肤色、发色和体型保持为同一个人；"
    "服装、发型造型、年龄阶段、姿势和场景按当前分镜更换，不得把各分镜画成同一套衣服"
)
# 避免模型自行添加容易导致后续媒体校验失败的视觉元素。
IMAGE_SUFFIX = (
    "。画面无文字、无数字、无字幕、无商标、无品牌标志、无水印；"
    "文件和图表内容不可读；不要杂志封面，不要婴儿、儿童、少年或未成年人，不要校服，不要暴力元素；"
    "不要照片，不要写实摄影，不要新闻照片，不要证件照，不要真人皮肤纹理；"
    "把参考图里的人画成3D动画角色，脸型、五官布局、肤色和发色仍能认出是同一个人；"
    "服装按当前分镜更换，但必须端庄完整、覆盖躯干和四肢；不要暴露、紧身、亮片舞衣、舞蹈动作或性暗示。"
)
REFERENCE_PREFIX = (
    "附件是从公开资料下载的真人照片，只用来确认主角是谁，不要临摹照片的写实质感。"
    "请把这个人画成3D动画电影里的角色：眼睛、鼻子、嘴唇、脸型、肤色和发色要能认出是同一个人，"
    "但皮肤、头发和光影必须是动画渲染，不能是照片。"
    "不要复制参考图的背景和服装；当前分镜指定什么服装就穿什么，各分镜的衣服必须可以不同。"
    "可以改变年龄阶段、发型造型、姿势、表情、镜头和环境，但脸仍然明显属于同一个动画角色。"
    "如果分镜明确是空景或无人画面，附件只用于统一3D动画画风，画面中不得出现或复制该角色。分镜要求："
)


def load_prompts(path: Path) -> list[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    prompts = data.get("output", data)
    if not isinstance(prompts, list) or not prompts:
        raise SystemExit(f"没有读到绘画提示词：{path}")
    return [str(item).strip() for item in prompts if str(item).strip()]


def build_prompt(paint_prompt: str) -> str:
    return f"{paint_prompt}{TEXT_SUFFIX}{IMAGE_SUFFIX}"


def generate_one(
    client: OpenAI, prompt: str, reference: Path, out: Path, model: str
) -> None:
    for attempt in range(1, IMAGE_MAX_RETRIES + 1):
        try:
            # 每次重试重新打开文件，避免复用已读到末尾的文件句柄。
            with reference.open("rb") as image:
                response = client.images.edit(
                    model=model,
                    image=image,
                    prompt=f"{REFERENCE_PREFIX}{prompt}",
                    size=SIZE,
                    n=1,
                )
            item = response.data[0]
            out.parent.mkdir(parents=True, exist_ok=True)
            if item.b64_json:
                out.write_bytes(base64.b64decode(item.b64_json))
            elif item.url:
                urllib.request.urlretrieve(item.url, out)
            else:
                raise RuntimeError(f"响应里没有 b64_json 或 url：{out.name}")
            return
        except Exception as exc:
            if attempt == IMAGE_MAX_RETRIES:
                raise RuntimeError(
                    f"{out.name} 连续 {IMAGE_MAX_RETRIES} 次生成失败，最后错误：{exc}"
                ) from exc
            delay = attempt * 3
            print(
                f"图片请求失败（第 {attempt}/{IMAGE_MAX_RETRIES} 次）："
                f"{exc}；{delay} 秒后重试…",
                flush=True,
            )
            time.sleep(delay)


def main():
    parser = argparse.ArgumentParser(description="为每条绘画提示词生成一张图片")
    parser.add_argument("--title", default=DEFAULT_TITLE, help="人物名")
    parser.add_argument("--prompts", default="", help="绘画提示词 json，默认 output/<人物>/绘画提示词.json")
    parser.add_argument("--out-dir", default="", help="图片目录，默认 output/<人物>/")
    parser.add_argument("--reference", default="", help="角色参考图，默认 output/<人物>/角色参考图.png")
    parser.add_argument("--model", default=MODEL, help=f"生图模型，默认 {MODEL}")
    parser.add_argument("--start", type=int, default=1, help="从第几条开始，默认 1")
    parser.add_argument("--count", type=int, default=0, help="只生成几条，0 表示直到最后一条")
    args = parser.parse_args()

    prompt_path = Path(args.prompts) if args.prompts else paint_file(args.title)
    out_dir = Path(args.out_dir) if args.out_dir else project_dir(args.title)
    reference = Path(args.reference) if args.reference else character_file(args.title)
    if not reference.exists():
        raise SystemExit(
            f"角色参考图不存在：{reference}\n"
            f"请先运行：python vidu/3_generate_character_reference.py --title {args.title}"
        )
    prompts = load_prompts(prompt_path)

    client = OpenAI(
        base_url=BASE_URL,
        api_key=os.environ["AI_GATEWAY_API_KEY"],
        max_retries=0,
    )
    for i, paint_prompt in enumerate(prompts, 1):
        if i < args.start:
            continue
        if args.count and i >= args.start + args.count:
            break
        out = out_dir / f"{i:02d}.png"
        print(f"生成 {i}/{len(prompts)}：{out.name}，模型 {args.model}")
        generate_one(client, build_prompt(paint_prompt), reference, out, args.model)
        print(f"已写入 {out}")


if __name__ == "__main__":
    main()
