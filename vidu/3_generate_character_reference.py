#!/usr/bin/env python3
"""下载主角的公开肖像，作为后续分镜图生图的角色参考图。

不调用生图模型。优先使用中文维基百科词条的主图，没有时再查英文维基百科。
"""

import argparse
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image

from paths import character_file, character_prompt_file

USER_AGENT = "ai-gen-video/1.0 (character-reference; local project)"


def fetch_json(url: str) -> dict | list:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def download(url: str, dest: Path) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        dest.write_bytes(response.read())


def larger_thumb(url: str) -> str:
    return re.sub(r"/\d+px-", "/1200px-", url)


def page_image(language: str, title: str) -> tuple[str, str] | None:
    encoded = urllib.parse.quote(title, safe="")
    summary = fetch_json(
        f"https://{language}.wikipedia.org/api/rest_v1/page/summary/{encoded}"
    )
    if not isinstance(summary, dict) or summary.get("type") == "disambiguation":
        return None
    thumbnail = (summary.get("thumbnail") or {}).get("source")
    original = (summary.get("originalimage") or {}).get("source")
    page = (
        summary.get("content_urls", {})
        .get("desktop", {})
        .get("page", "")
    )
    image = larger_thumb(thumbnail) if thumbnail else original
    if not image:
        return None
    return image, page or image


def search_titles(language: str, name: str) -> list[str]:
    query = urllib.parse.urlencode(
        {"action": "opensearch", "search": name, "limit": 3, "namespace": 0, "format": "json"}
    )
    result = fetch_json(f"https://{language}.wikipedia.org/w/api.php?{query}")
    if isinstance(result, list) and len(result) > 1 and isinstance(result[1], list):
        return [str(title) for title in result[1]]
    return []


def find_portrait(name: str) -> tuple[str, str]:
    for language in ("zh", "en"):
        titles = [name, *search_titles(language, name)]
        seen: set[str] = set()
        for title in titles:
            if title in seen:
                continue
            seen.add(title)
            try:
                found = page_image(language, title)
            except Exception:
                continue
            if found:
                return found
    raise SystemExit(f"没有在维基百科找到「{name}」的公开肖像")


def save_png(source: Path, output: Path) -> None:
    with Image.open(source) as image:
        image.convert("RGB").save(output, format="PNG")


def main() -> None:
    parser = argparse.ArgumentParser(description="下载公开肖像作为角色参考图")
    parser.add_argument("--title", required=True, help="人物名")
    parser.add_argument("--story", default="", help="保留参数，下载参考图时不使用")
    parser.add_argument("--model", default="", help="保留参数，此步骤不再调用生图模型")
    parser.add_argument("--out", default="", help="角色参考图输出路径")
    args = parser.parse_args()

    image_url, page_url = find_portrait(args.title)
    output = Path(args.out) if args.out else character_file(args.title)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(".download")
    try:
        try:
            download(image_url, temporary)
        except Exception:
            fallback = re.sub(r"/1200px-", "/330px-", image_url)
            if fallback == image_url:
                raise
            download(fallback, temporary)
            image_url = fallback
        save_png(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)

    character_prompt_file(args.title).write_text(
        f"来源页面：{page_url}\n图片地址：{image_url}\n",
        encoding="utf-8",
    )
    print(f"已下载角色参考图：{output}")
    print(f"来源：{page_url}")


if __name__ == "__main__":
    main()
