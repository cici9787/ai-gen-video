#!/usr/bin/env python3
"""脱离扣子的可审查娱乐新闻短视频工作流。

默认从 Google News RSS 聚合近期报道，输出每条口播可追溯的来源编号；可额外用
--feed 添加任何取得授权、可公开订阅的媒体 RSS。除非用户明确提供可用授权素材，渲染
阶段只制作信息卡视频，不下载或再发布新闻机构、艺人或平台的视频片段。
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import html
import json
import os
import re
import shutil
import subprocess
import textwrap
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any

import requests


ROOT = Path(__file__).resolve().parent
DEFAULT_QUERIES = ("娱乐 新闻", "影视 音乐", "明星 官方", "电影 电视剧")
USER_AGENT = "Mozilla/5.0 (compatible; VideoNewsWorkflow/1.0; +local)"
# 与本项目 code/ 和 workflow/ 使用同一 OpenAI 兼容网关；绝不默认发送到 OpenAI 官方接口。
DEFAULT_BASE_URL = "https://model.in.zhihu.com/v1/"
DEFAULT_TEXT_MODEL = "claude-sonnet-4p6-cloudsway"
CHINA_MEDIA_DOMAINS = (
    "weibo.com", "sina.com.cn", "qq.com", "163.com", "sohu.com", "ifeng.com",
    "thepaper.cn", "chinanews.com.cn", "xinhuanet.com", "cctv.com", "people.com.cn", "1905.com",
    "mtime.com", "yule.sohu.com", "yule.163.com",
)
CHINA_MEDIA_NAMES = ("微博", "新浪", "腾讯", "网易", "搜狐", "凤凰", "澎湃", "新华", "央视", "中国新闻网", "1905", "电影频道", "北京日报", "新京报", "南方", "红星", "极目", "封面")


@dataclass
class Article:
    id: str
    title: str
    summary: str
    url: str
    publisher: str
    source_url: str
    published_at: str
    feed: str
    score: float = 0.0


@dataclass
class Video:
    title: str
    page_url: str
    author: str = ""
    direct_url: str = ""


def clean_text(value: str) -> str:
    value = html.unescape(value or "")
    value = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def safe_name(value: str) -> str:
    return re.sub(r'[\\/:*?"<>|]+', "_", value).strip()[:60] or "娱乐新闻"


def rss_url(query: str) -> str:
    params = urllib.parse.urlencode({"q": query, "hl": "zh-CN", "gl": "CN", "ceid": "CN:zh-Hans"})
    return f"https://news.google.com/rss/search?{params}"


def topic_queries(topic: str) -> list[str]:
    """活动选题同时搜索完整描述、核心事件名和官方消息。"""
    core = re.sub(r"20\d{2}\s*", "", topic)
    core = re.sub(r"今晚|今日|今天|明晚|将于|举办|举行|直播|开幕|开办", "", core).strip()
    queries = [topic, core, f"{core} 官方"]
    return list(dict.fromkeys(query for query in queries if len(query) >= 2))


def toutiao_headers() -> dict[str, str]:
    headers = {"User-Agent": USER_AGENT, "Referer": "https://www.toutiao.com/"}
    cookie = os.environ.get("TOUTIAO_COOKIE", "").strip()
    if cookie:
        headers["Cookie"] = cookie
    return headers


def search_toutiao_videos(topic: str, count: int) -> list[Video]:
    """使用头条公开搜索结果；接口变化时只需替换本函数。"""
    params = {"aid": 24, "app_name": "web_search", "offset": 0, "format": "json", "keyword": topic,
              "autoload": "true", "count": count, "en_qc": 1, "cur_tab": 3, "pd": "video", "from": "search_tab"}
    session = requests.Session()
    session.headers.update(toutiao_headers())
    # 先访问首页以获取公开会话 cookie；已设置 TOUTIAO_COOKIE 时会同时携带。
    try:
        session.get("https://www.toutiao.com/", timeout=15)
    except requests.RequestException:
        pass
    response = session.get("https://www.toutiao.com/api/search/content/", params=params, timeout=20)
    response.raise_for_status()
    data = response.json()
    videos: list[Video] = []
    for item in data.get("data") or []:
        item = (item.get("data") or item.get("item") or item) if isinstance(item, dict) else {}
        page = item.get("article_url") or item.get("share_url") or item.get("url") or ""
        video_id = str(item.get("video_id") or item.get("group_id") or item.get("item_id") or "")
        if "/video/" not in page and video_id:
            page = f"https://www.toutiao.com/video/{video_id}/"
        if "/video/" in page:
            videos.append(Video(clean_text(item.get("title") or item.get("title_display") or "头条视频"), page,
                                clean_text(item.get("media_name") or item.get("source") or "")))
    unique = {video.page_url: video for video in videos}
    return list(unique.values())[:count]


def search_toutiao_images(topic: str, count: int) -> list[Video]:
    """从头条资讯搜索结果直接取新闻配图，不经过 Google 缩略图。"""
    params = {"aid": 24, "app_name": "web_search", "offset": 0, "format": "json", "keyword": topic,
              "autoload": "true", "count": count, "en_qc": 1, "cur_tab": 1, "pd": "synthesis", "from": "search_tab"}
    session = requests.Session()
    session.headers.update(toutiao_headers())
    try:
        session.get("https://www.toutiao.com/", timeout=15)
    except requests.RequestException:
        pass
    response = session.get("https://www.toutiao.com/api/search/content/", params=params, timeout=20)
    response.raise_for_status()
    images: list[Video] = []
    for item in response.json().get("data") or []:
        item = (item.get("data") or item.get("item") or item) if isinstance(item, dict) else {}
        candidates = item.get("image_list") or item.get("image_detail") or []
        if isinstance(candidates, dict):
            candidates = list(candidates.values())
        first = candidates[0] if candidates else {}
        image_url = first.get("url") if isinstance(first, dict) else ""
        if image_url:
            images.append(Video(clean_text(item.get("title") or item.get("title_display") or "头条新闻图片"),
                                item.get("article_url") or item.get("share_url") or "", direct_url=image_url))
    return images[:count]


def resolve_toutiao_video(video: Video) -> Video:
    match = re.search(r"/video/(\d+)", video.page_url)
    if not match:
        raise ValueError(f"不是有效头条视频页：{video.page_url}")
    headers = toutiao_headers()
    info = requests.get(f"https://m.toutiao.com/i{match.group(1)}/info/", headers=headers, timeout=20).json().get("data", {})
    token = info.get("play_auth_token_v2")
    if not token:
        raise RuntimeError("头条未返回播放授权信息")
    query = json.loads(base64.b64decode(token)).get("GetPlayInfoToken")
    play_list = requests.get(f"https://vod.bytedanceapi.com/?{query}", headers=headers, timeout=20).json().get("Result", {}).get("Data", {}).get("PlayInfoList", [])
    if not play_list or not play_list[-1].get("MainPlayUrl"):
        raise RuntimeError("头条未返回可播放地址")
    video.title = clean_text(info.get("title") or video.title)
    video.direct_url = play_list[-1]["MainPlayUrl"]
    return video


def download_video(video: Video, output: Path) -> Path:
    output.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(video.direct_url, headers=toutiao_headers(), timeout=60, stream=True) as response:
        response.raise_for_status()
        with output.open("wb") as file:
            for chunk in response.iter_content(1024 * 1024):
                if chunk:
                    file.write(chunk)
    return output


def yt_dlp_bin() -> str:
    local = ROOT.parent / ".venv-dl" / "bin" / "yt-dlp"
    if local.is_file():
        return str(local)
    found = shutil.which("yt-dlp")
    if found:
        return found
    raise RuntimeError("找不到 yt-dlp。请安装：pip install yt-dlp")


def download_web_video(url: str, output: Path, cookie_file: Path | None) -> Path:
    """用 yt-dlp 下载用户已获授权的平台视频。"""
    output.mkdir(parents=True, exist_ok=True)
    command = [yt_dlp_bin(), "--no-playlist", "--no-progress", "--merge-output-format", "mp4",
               "-o", str(output / "%(id)s.%(ext)s"), "--print", "after_move:filepath"]
    if cookie_file:
        command.extend(["--cookies", str(cookie_file)])
    command.append(url)
    result = subprocess.run(command, text=True, capture_output=True)
    if result.returncode:
        detail = (result.stderr or result.stdout).strip().splitlines()
        raise RuntimeError(detail[-1] if detail else "yt-dlp 下载失败")
    paths = [Path(line.strip()) for line in result.stdout.splitlines() if line.strip()]
    if not paths or not paths[-1].is_file():
        raise RuntimeError("yt-dlp 未返回下载文件")
    return paths[-1]


def article_image(article: Article) -> str:
    """跟随 RSS 链接到原文，优先取媒体声明的 og:image。"""
    response = requests.get(article.url, headers={"User-Agent": USER_AGENT}, timeout=25)
    response.raise_for_status()
    page = response.text
    patterns = (
        r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)',
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
        r'<meta[^>]+name=["\']twitter:image[^"\']*["\'][^>]+content=["\']([^"\']+)',
        r'<img[^>]+(?:data-src|data-original|src)=["\']([^"\']+)',
    )
    for pattern in patterns:
        match = re.search(pattern, page, flags=re.I)
        if match and not match.group(1).startswith("data:"):
            return urllib.parse.urljoin(response.url, html.unescape(match.group(1)))
    raise RuntimeError("文章页未找到可下载图片")


def download_image(url: str, output: Path) -> Path:
    output.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, headers={"User-Agent": USER_AGENT, "Referer": "https://www.google.com/"}, timeout=45, stream=True) as response:
        response.raise_for_status()
        with output.open("wb") as file:
            for chunk in response.iter_content(1024 * 512):
                if chunk:
                    file.write(chunk)
    return output


def fetch(url: str, timeout: int = 20) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/rss+xml,text/xml,*/*"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def parse_date(value: str) -> datetime | None:
    if not value:
        return None
    try:
        result = parsedate_to_datetime(value)
        return result.astimezone(timezone.utc) if result.tzinfo else result.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def parse_rss(data: bytes, feed: str) -> list[Article]:
    root = ET.fromstring(data)
    articles: list[Article] = []
    for item in root.findall(".//item"):
        title = clean_text(item.findtext("title", ""))
        link = clean_text(item.findtext("link", ""))
        summary = clean_text(item.findtext("description", ""))
        published = clean_text(item.findtext("pubDate", ""))
        source = item.find("source")
        publisher = clean_text(source.text if source is not None and source.text else "")
        source_url = source.attrib.get("url", "") if source is not None else ""
        if title and link:
            articles.append(Article("", title, summary, link, publisher or "未标注媒体", source_url, published, feed))
    return articles


def normal_title(title: str) -> str:
    title = re.sub(r"\s*[-｜|]\s*[^-｜|]{1,32}$", "", title)
    return re.sub(r"[^\w\u4e00-\u9fff]", "", title).lower()


def is_china_media(article: Article) -> bool:
    host = urllib.parse.urlparse(article.source_url).netloc.lower()
    return (any(host == domain or host.endswith(f".{domain}") for domain in CHINA_MEDIA_DOMAINS)
            or any(name in article.publisher for name in CHINA_MEDIA_NAMES))


def collect(feeds: list[str], hours: int, limit: int, china_only: bool) -> tuple[list[Article], list[str]]:
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    unique: dict[str, Article] = {}
    failures: list[str] = []
    for feed in feeds:
        try:
            for article in parse_rss(fetch(feed), feed):
                if china_only and not is_china_media(article):
                    continue
                published = parse_date(article.published_at)
                if published and published < cutoff:
                    continue
                key = normal_title(article.title)
                if len(key) < 6:
                    continue
                existing = unique.get(key)
                if existing is None or (not existing.summary and article.summary):
                    unique[key] = article
        except Exception as exc:  # 单一源失败不影响其他来源
            failures.append(f"{feed}: {exc}")
    now = datetime.now(timezone.utc)
    articles = list(unique.values())
    for article in articles:
        published = parse_date(article.published_at)
        age = (now - published).total_seconds() / 3600 if published else hours * 2
        article.score = max(0.0, 100 - age * 3) + min(len(article.summary), 240) / 20
    articles.sort(key=lambda item: item.score, reverse=True)
    for index, article in enumerate(articles[:limit], 1):
        article.id = f"S{index}"
    return articles[:limit], failures


def evidence_prompt(topic: str, articles: list[Article]) -> str:
    evidence = "\n\n".join(
        f"[{a.id}] 标题：{a.title}\n媒体：{a.publisher}\n发布时间：{a.published_at or '未知'}\n摘要：{a.summary or '无'}\n链接：{a.url}"
        for a in articles
    )
    return f"""你是一名中国娱乐短视频编辑。仅基于以下中国媒体或官方来源卡片，为“{topic}”写一条 35 到 60 秒的爆点口播。

规则：
1. 不得补充来源中没有的细节、因果、引语、恋情、行程或评价；不确定时删去。
2. 只选择同一事件的多源报道，或 2 到 3 条彼此独立且近期的娱乐资讯；不要把无关标题硬连成一个事件。
3. 每段 45 到 85 个中文字符，最多 3 段；每段至少列一个实际使用的来源 ID。
4. 开头直接点出最大看点，短句、节奏快、有讨论感；但不使用“实锤”“炸了”“内幕”等无依据定性词。
5. 必须输出严格 JSON，不要 Markdown：
{{"headline":"不超过26字的标题","segments":[{{"source_ids":["S1"],"narration":"..."}}]}}

来源卡片：
{evidence}"""


def clean_key(value: str) -> str:
    return value.strip().strip("'\"”“‘’")


def parse_json_response(value: str) -> dict[str, Any]:
    """兼容不支持 response_format 的 OpenAI 兼容模型。"""
    value = re.sub(r"^```(?:json)?\s*|\s*```$", "", value.strip(), flags=re.I)
    start = value.find("{")
    if start < 0:
        raise ValueError("模型没有返回 JSON 对象")
    decoder = json.JSONDecoder()
    parsed, _ = decoder.raw_decode(value[start:])
    if not isinstance(parsed, dict):
        raise ValueError("模型返回的 JSON 根节点不是对象")
    return parsed


def chat(prompt: str, base_url: str, model: str) -> dict[str, Any]:
    try:
        from openai import AuthenticationError, OpenAI
    except ImportError as exc:
        raise RuntimeError("未安装 openai；可先用 --no-llm 生成待审资讯包。") from exc
    api_key = clean_key(os.environ.get("MODEL_API_KEY") or os.environ.get("OPENAI_API_KEY") or "")
    if not api_key:
        raise RuntimeError("未设置 MODEL_API_KEY 或 OPENAI_API_KEY；可先用 --no-llm。")
    try:
        # 不使用 response_format：部分兼容网关的 Claude/豆包模型未实现该参数。
        response = OpenAI(api_key=api_key, base_url=base_url).chat.completions.create(
            model=model, messages=[{"role": "user", "content": prompt}], temperature=0.15,
        )
    except AuthenticationError as exc:
        raise RuntimeError(
            f"模型网关鉴权失败（base URL：{base_url}）。本脚本默认使用项目的知乎兼容网关；"
            "请检查 MODEL_API_KEY 是否是该网关的密钥，而不是 OpenAI 官方密钥。"
        ) from exc
    content = response.choices[0].message.content or ""
    return parse_json_response(content)


def fallback_script(topic: str, articles: list[Article]) -> dict[str, Any]:
    """无模型时只复用 RSS 标题/摘要，不进行任何改写扩写。"""
    segments = []
    for article in articles[:3]:
        text = clean_text(f"据{article.publisher}报道，{article.title}。{article.summary}")[:120]
        if text:
            segments.append({"source_ids": [article.id], "narration": text})
    return {"headline": f"{topic}近期资讯", "segments": segments}


def validate_script(script: dict[str, Any], articles: list[Article]) -> dict[str, Any]:
    if not isinstance(script.get("headline"), str) or not script["headline"].strip():
        raise ValueError("文案缺少 headline")
    segments = script.get("segments")
    if not isinstance(segments, list) or not 1 <= len(segments) <= 3:
        raise ValueError("文案必须包含 1 到 3 个 segments")
    allowed = {item.id for item in articles}
    checked = []
    for segment in segments:
        text = segment.get("narration", "") if isinstance(segment, dict) else ""
        ids = segment.get("source_ids", []) if isinstance(segment, dict) else []
        if not isinstance(text, str) or not text.strip() or not isinstance(ids, list) or not ids:
            raise ValueError("每段都必须有 narration 和 source_ids")
        if any(item not in allowed for item in ids):
            raise ValueError("文案引用了不存在的来源 ID")
        checked.append({"source_ids": ids, "narration": clean_text(text)})
    return {"headline": clean_text(script["headline"])[:26], "segments": checked}


def write_outputs(output: Path, topic: str, feeds: list[str], articles: list[Article], failures: list[str], script: dict[str, Any]) -> None:
    output.mkdir(parents=True, exist_ok=True)
    (output / "sources.json").write_text(json.dumps({"topic": topic, "generated_at": datetime.now().isoformat(), "feeds": feeds, "failures": failures, "articles": [asdict(item) for item in articles]}, ensure_ascii=False, indent=2), encoding="utf-8")
    (output / "script.json").write_text(json.dumps(script, ensure_ascii=False, indent=2), encoding="utf-8")
    source_by_id = {a.id: a for a in articles}
    lines = [f"标题：{script['headline']}", "", "口播稿（每段后的方括号为来源编号）："]
    for segment in script["segments"]:
        lines.extend([f"{segment['narration']} [{'、'.join(segment['source_ids'])}]", ""])
    lines.append("来源：")
    used = {key for segment in script["segments"] for key in segment["source_ids"]}
    for source_id in sorted(used):
        a = source_by_id[source_id]
        lines.append(f"[{a.id}] {a.publisher}｜{a.title}｜{a.published_at or '时间未提供'}\n{a.url}")
    (output / "口播稿_待审.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def find_font() -> str:
    candidates = ["/System/Library/Fonts/PingFang.ttc", "/System/Library/Fonts/STHeiti Light.ttc", "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"]
    for path in candidates:
        if Path(path).exists():
            return path
    raise RuntimeError("未找到中文字体；请用 --font 指定一个 .ttf/.ttc 文件。")


def make_card(path: Path, headline: str, segment: dict[str, Any], article_map: dict[str, Article], font_path: str) -> None:
    from PIL import Image, ImageDraw, ImageFont
    image = Image.new("RGB", (1080, 1920), "#101827")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((70, 110, 1010, 1810), radius=38, fill="#17253d", outline="#e6b85c", width=3)
    title_font = ImageFont.truetype(font_path, 62)
    body_font = ImageFont.truetype(font_path, 43)
    small_font = ImageFont.truetype(font_path, 31)
    draw.text((110, 180), "今日娱乐资讯", font=small_font, fill="#e6b85c")
    draw.multiline_text((110, 250), "\n".join(textwrap.wrap(headline, width=14)), font=title_font, fill="white", spacing=14)
    draw.line((110, 500, 970, 500), fill="#e6b85c", width=3)
    narration = "\n".join(textwrap.wrap(segment["narration"], width=18))
    draw.multiline_text((110, 590), narration, font=body_font, fill="#eef4ff", spacing=21)
    y = 1480
    draw.text((110, y), "信息来源", font=small_font, fill="#a7bbd8")
    for source_id in segment["source_ids"]:
        article = article_map[source_id]
        y += 58
        label = f"[{source_id}] {article.publisher}｜{article.title}"[:42]
        draw.multiline_text((110, y), "\n".join(textwrap.wrap(label, width=22)), font=small_font, fill="#cbd8ec", spacing=8)
        y += 75
    draw.text((110, 1740), "请以当事方、片方或媒体原报道为准", font=small_font, fill="#8fa4c2")
    image.save(path)


def make_caption(path: Path, headline: str, text: str, font_path: str) -> None:
    from PIL import Image, ImageDraw, ImageFont
    image = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 1340, 1080, 1920), fill=(0, 0, 0, 170))
    title_font = ImageFont.truetype(font_path, 36)
    text_font = ImageFont.truetype(font_path, 49)
    draw.text((70, 1400), headline, font=title_font, fill="#f5c95e")
    draw.multiline_text((70, 1475), "\n".join(textwrap.wrap(text, width=17)), font=text_font, fill="white", spacing=18)
    image.save(path)


async def make_audio(text: str, path: Path, voice: str) -> None:
    import edge_tts
    await edge_tts.Communicate(text=text, voice=voice, rate="+8%").save(str(path))


def media_duration(path: Path) -> float:
    result = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)], check=True, text=True, capture_output=True)
    return max(float(result.stdout.strip()), 0.1)


def render(output: Path, script: dict[str, Any], articles: list[Article], voice: str, font: str | None, topic: str, video_count: int, video_urls: list[str], cookies: Path | None, visual_mode: str) -> tuple[Path, list[Video]]:
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise RuntimeError("需要 ffmpeg 和 ffprobe 才能渲染视频。")
    font_path = font or find_font()
    segments_dir = output / "segments"
    segments_dir.mkdir(exist_ok=True)
    clips_source = output / "source_videos"
    if visual_mode == "article-images":
        print("提取新闻原文图片…")
        article_map = {article.id: article for article in articles}
        resolved, source_files = [], []
        for index, segment in enumerate(script["segments"], 1):
            article = article_map[segment["source_ids"][0]]
            try:
                image_url = article_image(article)
                suffix = Path(urllib.parse.urlparse(image_url).path).suffix or ".jpg"
                source_files.append(download_image(image_url, clips_source / f"image_{index:02d}{suffix}"))
                resolved.append(Video(article.title, article.url, direct_url=image_url))
            except Exception as exc:
                print(f"跳过文章图片：{article.title}（{exc}）")
        if not source_files:
            raise RuntimeError("所有新闻原文均未提取到可用图片；请换新闻源或使用视频素材。")
    elif visual_mode == "toutiao-images":
        print("搜索并下载头条新闻图片…")
        resolved = search_toutiao_images(topic, max(video_count, len(script["segments"])))
        if not resolved:
            raise RuntimeError("头条资讯未返回图片。请在本机设置 TOUTIAO_COOKIE 后重试。")
        source_files = []
        kept = []
        for index, image in enumerate(resolved, 1):
            try:
                suffix = Path(urllib.parse.urlparse(image.direct_url).path).suffix or ".jpg"
                source_files.append(download_image(image.direct_url, clips_source / f"toutiao_{index:02d}{suffix}"))
                kept.append(image)
            except Exception as exc:
                print(f"跳过头条图片：{image.title}（{exc}）")
        resolved = kept
        if not source_files:
            raise RuntimeError("头条新闻图片均下载失败。")
    elif video_urls:
        print(f"下载 {len(video_urls)} 条授权素材…")
        resolved, source_files = [], []
        for url in video_urls:
            try:
                source_files.append(download_web_video(url, clips_source, cookies))
                resolved.append(Video("授权视频素材", url))
            except Exception as exc:
                print(f"跳过素材：{url}（{exc}）")
        if not source_files:
            raise RuntimeError("所有授权素材均下载失败；请换用 yt-dlp 支持的视频页面或提供 cookies.txt。")
    else:
        print("搜索头条新闻视频…")
        candidates = search_toutiao_videos(topic, max(video_count, len(script["segments"])))
        if not candidates:
            raise RuntimeError("头条搜索未返回视频。请稍后重试；也可用 --video-url 提供已授权的视频页面链接。")
        resolved = []
        for candidate in candidates:
            try:
                resolved.append(resolve_toutiao_video(candidate))
            except Exception as exc:
                print(f"跳过素材：{candidate.page_url}（{exc}）")
        if not resolved:
            raise RuntimeError("候选头条视频均无法解析播放地址。")
        source_files = [download_video(video, clips_source / f"{index:02d}.mp4") for index, video in enumerate(resolved, 1)]
    clips: list[Path] = []
    for index, segment in enumerate(script["segments"], 1):
        video = resolved[(index - 1) % len(resolved)]
        source = source_files[(index - 1) % len(source_files)]
        overlay = segments_dir / f"{index:02d}.png"
        audio = segments_dir / f"{index:02d}.mp3"
        clip = segments_dir / f"{index:02d}.mp4"
        print(f"剪辑画面 {index}/{len(script['segments'])}：{video.title}")
        make_caption(overlay, script["headline"], segment["narration"], font_path)
        asyncio.run(make_audio(segment["narration"], audio, voice))
        seconds = f"{media_duration(audio):.3f}"
        filters = "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1[v];[v][2:v]overlay=0:0,format=yuv420p[out]"
        subprocess.run(["ffmpeg", "-y", "-stream_loop", "-1", "-i", str(source), "-i", str(audio), "-i", str(overlay), "-filter_complex", filters, "-map", "[out]", "-map", "1:a", "-t", seconds, "-r", "30", "-c:v", "libx264", "-c:a", "aac", "-b:a", "160k", str(clip)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        clips.append(clip)
    concat = segments_dir / "concat.txt"
    concat.write_text("".join(f"file '{clip.resolve()}'\n" for clip in clips), encoding="utf-8")
    final = output / f"{safe_name(script['headline'])}.mp4"
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat), "-c", "copy", str(final)], check=True)
    return final, resolved


def main() -> None:
    parser = argparse.ArgumentParser(description="生成有来源可追溯的娱乐新闻视频")
    parser.add_argument("--topic", default="娱乐热点", help="检索主题，例如：电影、电视剧、音乐或某位艺人")
    parser.add_argument("--hours", type=int, default=36, help="只保留最近多少小时的报道（默认 36）")
    parser.add_argument("--limit", type=int, default=12, help="候选来源数量（默认 12）")
    parser.add_argument("--feed", action="append", default=[], help="额外 RSS 地址；可重复传入")
    parser.add_argument("--china-only", action=argparse.BooleanOptionalAction, default=True, help="仅保留中国媒体/官方来源（默认开启）")
    parser.add_argument("--output-dir", type=Path, default=None, help="输出目录")
    parser.add_argument("--no-llm", action="store_true", help="不调用模型，只输出 RSS 原文摘要组成的待审稿")
    parser.add_argument("--text-model", default=os.environ.get("TEXT_MODEL", DEFAULT_TEXT_MODEL), help=f"文本模型（默认 {DEFAULT_TEXT_MODEL}）")
    parser.add_argument("--base-url", default=os.environ.get("MODEL_BASE_URL", DEFAULT_BASE_URL), help="OpenAI 兼容模型网关地址")
    parser.add_argument("--render", action="store_true", help="剪辑画面、配音字幕并生成 MP4")
    parser.add_argument("--visual-mode", choices=("toutiao", "article-images", "toutiao-images"), default="toutiao", help="画面来源：toutiao 视频、article-images 原文图、toutiao-images 头条新闻图")
    parser.add_argument("--video-count", type=int, default=6, help="头条候选视频数量（默认 6）")
    parser.add_argument("--video-url", action="append", default=[], help="已授权的视频页面链接；可重复传入，传入后优先使用")
    parser.add_argument("--video-cookies", type=Path, help="可选：平台 Netscape 格式 cookies.txt")
    parser.add_argument("--voice", default="zh-CN-YunxiNeural", help="Edge TTS 音色")
    parser.add_argument("--font", help="渲染时使用的中文字体路径")
    args = parser.parse_args()
    if args.hours < 1 or args.limit < 1 or args.video_count < 1:
        parser.error("--hours、--limit 和 --video-count 必须大于 0")
    if args.video_cookies and not args.video_cookies.is_file():
        parser.error("--video-cookies 文件不存在")
    queries = topic_queries(args.topic) if args.topic != "娱乐热点" else list(DEFAULT_QUERIES)
    feeds = [rss_url(query) for query in queries] + args.feed
    output = args.output_dir or ROOT / "outputs" / f"{datetime.now():%Y%m%d_%H%M}_{safe_name(args.topic)}"
    print(f"采集 {len(feeds)} 个资讯源，时间窗口：最近 {args.hours} 小时…")
    articles, failures = collect(feeds, args.hours, args.limit, args.china_only)
    # 晚会、颁奖礼等活动的官方预告往往早于当天 36 小时；无近期结果才扩大窗口。
    if not articles and re.search(r"今晚|今天|举办|举行|之夜|盛典|晚会", args.topic) and args.hours < 168:
        print("未找到近期开奖讯，改查近 7 天活动预告…")
        articles, failures = collect(feeds, 168, args.limit, args.china_only)
    if not articles:
        details = "\n".join(failures) or "没有 RSS 条目满足时间窗口"
        raise SystemExit(f"没有采集到可用资讯。详情：\n{details}")
    print(f"保留 {len(articles)} 条去重后的候选报道。")
    if args.no_llm:
        raw = fallback_script(args.topic, articles)
    else:
        print(f"生成文案：{args.text_model}（{args.base_url}）…")
        raw = chat(evidence_prompt(args.topic, articles), args.base_url, args.text_model)
    script = validate_script(raw, articles)
    write_outputs(output, args.topic, feeds, articles, failures, script)
    print(f"已生成待审资讯包：{output}")
    if args.render:
        final, videos = render(output, script, articles, args.voice, args.font, args.topic, args.video_count, args.video_url, args.video_cookies, args.visual_mode)
        (output / "video_sources.json").write_text(json.dumps([asdict(video) for video in videos], ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"已生成新闻视频：{final}")
    else:
        print("尚未剪辑视频；确认口播稿后，追加 --render 重新运行即可。")


if __name__ == "__main__":
    main()
