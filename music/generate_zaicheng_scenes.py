#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 gpt-image-2（image2）生成《再撑一年》MV 全部场景图。"""

import os
import re
import sys
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "code"))

from openai import OpenAI  # noqa: E402

from utils.image_gen import (  # noqa: E402
    clean_prompt,
    fix_size,
    save_png,
    strip_prompt_spaces,
    with_retry,
)

MODEL = "gpt-image-2"
BASE_URL = "https://api.in.zhihu.com/v1"


def get_client():
    key = os.environ.get("AI_GATEWAY_API_KEY") or os.environ.get("MODEL_API_KEY") or ""
    if not key:
        raise SystemExit("请先设置 AI_GATEWAY_API_KEY")
    return OpenAI(base_url=BASE_URL, api_key=key, max_retries=0)


def text_to_image(client, prompt, size):
    resp = client.images.generate(
        model=MODEL, prompt=clean_prompt(prompt), size=size, n=1
    )
    return resp.data[0].b64_json

PROMPT_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "output", "再撑一年", "场景提示词.txt"
)
OUT_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "output", "再撑一年", "场景"
)
SIZE = "1824x1024"


def load_scenes(path):
    text = open(path, encoding="utf-8").read()
    parts = re.split(r"^@@(.+?)@@\s*$", text, flags=re.M)
    scenes = []
    for i in range(1, len(parts), 2):
        name = parts[i].strip()
        lines = [ln.strip() for ln in parts[i + 1].strip().splitlines() if ln.strip()]
        prompt = "\n".join(ln for ln in lines if not ln.startswith("对应"))
        scenes.append({"file": f"{name}.png", "prompt": prompt})
    return scenes


def main():
    scenes = load_scenes(PROMPT_FILE)
    if len(scenes) != 11:
        raise SystemExit(f"期望 11 张场景，实际解析到 {len(scenes)} 张")
    os.makedirs(OUT_DIR, exist_ok=True)
    size = fix_size(SIZE)
    print(f"模型：{MODEL}")
    print(f"接口：{BASE_URL}")
    print(f"尺寸：{size}")
    print(f"待生成：{len(scenes)} 张")
    started = time.monotonic()
    failures = []

    def generate_one(item):
        t0 = time.monotonic()
        print(f"  → 开始：{item['file']}", flush=True)
        client = get_client()
        prompt = strip_prompt_spaces(item["prompt"])
        image_b64 = with_retry(lambda p=prompt: text_to_image(client, p, size), retries=2)
        out = os.path.join(OUT_DIR, item["file"])
        save_png(image_b64, out)
        return out, time.monotonic() - t0

    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = {executor.submit(generate_one, item): item for item in scenes}
        pending = set(futures)
        done_n = 0
        while pending:
            done, pending = wait(pending, timeout=20, return_when=FIRST_COMPLETED)
            if not done:
                elapsed = int(time.monotonic() - started)
                print(f"  … 已等待 {elapsed}s｜剩余 {len(pending)} 张｜已完成 {done_n} 张", flush=True)
                continue
            for future in done:
                item = futures[future]
                done_n += 1
                try:
                    out, elapsed = future.result()
                    print(f"[{done_n}/11] 已保存（{elapsed:.1f}s）：{out}", flush=True)
                except Exception as exc:
                    failures.append(item["file"])
                    print(f"[{done_n}/11] 失败：{item['file']}：{type(exc).__name__}: {exc}", flush=True)

    if failures:
        raise SystemExit(f"失败 {len(failures)} 张：{', '.join(failures)}")
    print(f"完成，总耗时 {time.monotonic() - started:.1f}s")


if __name__ == "__main__":
    main()
