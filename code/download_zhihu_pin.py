#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""下载知乎想法（pin）里的视频。

用法：
    python download_zhihu_pin.py "https://www.zhihu.com/pin/2053178115539596423?..."
    python download_zhihu_pin.py 2053178115539596423           # 直接给 pin id 也行
    python download_zhihu_pin.py <链接> --browser safari        # 换浏览器读 Cookie

原理（和手动跑通的流程一致）：
    1. 从浏览器导出已登录知乎的 Cookie，过掉网页 403 反爬；
    2. 调 pin 接口拿到 video_id；
    3. 调 lens 视频接口换一条带时效签名（auth_key）的新鲜直链；
    4. 带浏览器 UA + 知乎 referer 从 vzuu CDN 拉流下载，自动选最高画质。
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
)
REFERER = "https://www.zhihu.com/"
QUALITY_ORDER = ["FHD", "HD", "SD", "LD"]  # 从高到低优先

OUT_DIR = Path(__file__).resolve().parent.parent / "知乎下载"


def find_yt_dlp() -> str:
    """优先用项目里的 .venv-dl/bin/yt-dlp，其次找 PATH 里的。"""
    local = Path(__file__).resolve().parent.parent / ".venv-dl" / "bin" / "yt-dlp"
    if local.exists():
        return str(local)
    found = shutil.which("yt-dlp")
    if found:
        return found
    sys.exit("找不到 yt-dlp（用于导出浏览器 Cookie）。请先安装：pip install yt-dlp")


def parse_pin_id(url_or_id: str) -> str:
    """从链接或裸 id 中解析 pin id。"""
    match = re.search(r"/pin/(\d+)", url_or_id) or re.fullmatch(r"\d+", url_or_id.strip())
    if not match:
        sys.exit(f"无法识别 pin id，请传入形如 https://www.zhihu.com/pin/<数字> 的链接：{url_or_id}")
    return match.group(1) if "/pin/" in url_or_id else url_or_id.strip()


def export_cookies(yt_dlp: str, browser: str, cookie_file: Path) -> None:
    """用 yt-dlp 从浏览器导出 Cookie 到 Netscape 格式文件。"""
    print(f"读取 {browser} 浏览器里的知乎 Cookie……")
    subprocess.run(
        [yt_dlp, "--cookies-from-browser", browser, "--cookies", str(cookie_file),
         "--skip-download", REFERER],
        check=False,  # 首页解析会报错但不影响 Cookie 写出
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    if not cookie_file.exists() or cookie_file.stat().st_size == 0:
        sys.exit(f"Cookie 导出失败，请确认 {browser} 已登录知乎，或换 --browser 参数。")


def curl_json(cookie_file: Path, url: str) -> dict:
    """带 Cookie + UA 请求接口并解析 JSON。"""
    result = subprocess.run(
        ["curl", "-s", "-b", str(cookie_file), "-A", UA, "-e", REFERER, url],
        capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)


def pick_best_url(playlist: dict) -> tuple[str, str]:
    """从 playlist 中按画质优先级挑一条直链。"""
    for quality in QUALITY_ORDER:
        item = playlist.get(quality)
        if item and item.get("play_url"):
            return quality, item["play_url"]
    sys.exit("接口未返回可用的视频直链。")


def download(url: str, out_path: Path) -> None:
    """带 UA + referer 从 CDN 下载，curl 自带进度条。"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["curl", "-L", "-A", UA, "-e", REFERER, "-o", str(out_path), url],
        check=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="下载知乎想法(pin)里的视频。")
    parser.add_argument("url", help="知乎 pin 链接或 pin id")
    parser.add_argument("--browser", default="chrome",
                        help="读取 Cookie 的浏览器：chrome/safari/edge/brave/firefox（默认 chrome）")
    args = parser.parse_args()

    pin_id = parse_pin_id(args.url)
    yt_dlp = find_yt_dlp()

    with tempfile.TemporaryDirectory() as tmp:
        cookie_file = Path(tmp) / "cookies.txt"
        export_cookies(yt_dlp, args.browser, cookie_file)

        print(f"解析 pin {pin_id} 的视频 id……")
        pin_data = curl_json(cookie_file, f"https://www.zhihu.com/api/v4/pins/{pin_id}")
        video_id = next(
            (block["video_id"] for block in pin_data.get("content", [])
             if isinstance(block, dict) and block.get("video_id")),
            None,
        )
        if not video_id:
            sys.exit("这条想法里没有找到视频。")

        print(f"获取视频直链（video_id={video_id}）……")
        lens = curl_json(cookie_file, f"https://lens.zhihu.com/api/v4/videos/{video_id}")
        quality, play_url = pick_best_url(lens.get("playlist", {}))

        out_path = OUT_DIR / f"知乎视频_{pin_id}.mp4"
        print(f"开始下载（{quality} 画质）→ {out_path}")
        download(play_url, out_path)

    size_mb = out_path.stat().st_size / 1024 / 1024
    print(f"✓ 下载完成：{out_path}（{size_mb:.1f} MB）")


if __name__ == "__main__":
    main()
