#!/usr/bin/env python3
"""给每个 8 秒分镜添加配音和烧录字幕。

首次运行会用 AI Gateway 把长文案收成适合 8 秒朗读的旁白，之后复用结果。
配音优先使用免费的 Edge Neural TTS；服务不可用时自动参考“人生副本”工作流，
改用 macOS say 生成 AIFF，再通过 FFmpeg 转成 MP3。

用法:
  export AI_GATEWAY_API_KEY=...
  python vidu/7_add_voice_subtitles.py --title 巴菲特
  python vidu/7_add_voice_subtitles.py --title 巴菲特 --start 1 --count 1
"""

import argparse
import asyncio
import json
import os
import re
import shutil
import subprocess
import time
import urllib.request
from pathlib import Path

from openai import OpenAI

from paths import caption_file, project_dir, story_file

MODEL = "doubao-seed-2p0-lite-260428"
BASE_URL = "https://api.in.zhihu.com/v1"
DEFAULT_TITLE = "巴菲特"
DEFAULT_VOICE = "zh-CN-YunxiNeural"
DEFAULT_LOCAL_VOICE = "Tingting"
DEFAULT_VIDU_VOICE = "male-qn-jingying-jingpin"  # 精英青年
DEFAULT_RATE = "+8%"
VIDU_MCP_URL = "https://service.vidu.cn/vidu/mcp"

SYSTEM_PROMPT = """你是短视频口播编辑。把每条事迹改成8秒内能听懂的中文旁白，像跟普通人讲刚刚发生的事。

要求：
- 每条写成2到3句短句，句与句之间用句号断开。不要写成一句话到底，也不要只用逗号把好几件事粘成一句。
- 每句只说一件事。先说当时的处境，再说主角怎么选，最后说结果。
- 用日常口语。观众不熟悉的行话、黑话、比喻和套话要换成大白话，例如不说“稳赚曝光的女二定妆”，说“去演一部肯定有曝光的大戏，演第二女主角”。
- 整段36到48个汉字，保留年份和这一镜最关键的事实。
- 不夸大、不改变事实。删掉资料来源、书名号、括号、复杂金额和次要背景。
- 不写标题，不加序号，不补充输入里没有的事实。
- 年份、作品和事件以输入为准，不要换成更早的旧事。
- 输入几条就输出几条，顺序严格一致。
- 只输出 JSON：{"output":["旁白1","旁白2"]}

差：片方催他接一部稳赚热度的大制作配角，他推掉邀约去拍小成本主角，赌上到手的优质资源。
好：片方催他去大制作里演配角。他没去，接了小成本戏的主角。到手的好机会，他自己放下了。"""


def command(args: list[str], capture: bool = False) -> str:
    result = subprocess.run(
        args,
        check=True,
        text=True,
        stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
        stderr=subprocess.PIPE if capture else None,
    )
    return result.stdout.strip() if capture else ""


def vidu_token() -> str:
    token = os.environ.get("VIDU_TOKEN", "").strip()
    if token:
        return token.removeprefix("Token ").strip()
    config = json.loads(Path.home().joinpath(".cursor/mcp.json").read_text())
    auth = config["mcpServers"]["vidu-domestic"]["headers"]["Authorization"]
    return auth.removeprefix("Token ").strip()


class ViduSpeech:
    """调用 Vidu MCP 的自然语音服务。"""

    def __init__(self) -> None:
        self.auth = f"Token {vidu_token()}"
        self.session = None
        self.request_id = 0

    def _post(self, payload: dict) -> dict:
        headers = {
            "Authorization": self.auth,
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self.session:
            headers["Mcp-Session-Id"] = self.session
        request = urllib.request.Request(
            VIDU_MCP_URL,
            data=json.dumps(payload).encode(),
            method="POST",
            headers=headers,
        )
        with urllib.request.urlopen(request, timeout=120) as response:
            self.session = response.headers.get("mcp-session-id") or self.session
            raw = response.read().decode()
        data = json.loads(raw) if raw.strip() else {}
        if "error" in data:
            raise RuntimeError(data["error"])
        return data.get("result") or {}

    def connect(self) -> None:
        self._post(
            {
                "jsonrpc": "2.0",
                "id": self._next(),
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {},
                    "clientInfo": {"name": "vidu-tts-script", "version": "1.0"},
                },
            }
        )
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def call(self, name: str, arguments: dict) -> dict:
        result = self._post(
            {
                "jsonrpc": "2.0",
                "id": self._next(),
                "method": "tools/call",
                "params": {"name": name, "arguments": arguments},
            }
        )
        if result.get("isError"):
            raise RuntimeError(result)
        structured = result.get("structuredContent")
        if isinstance(structured, dict):
            if structured.get("ok") is False:
                raise RuntimeError(structured.get("error") or structured)
            return structured.get("data") or structured
        text = result.get("content", [{}])[0].get("text", "")
        parsed = json.loads(text) if text else {}
        if parsed.get("ok") is False:
            raise RuntimeError(parsed.get("error") or parsed)
        return parsed.get("data") or parsed

    def _next(self) -> int:
        self.request_id += 1
        return self.request_id


def make_vidu_voice(
    client: ViduSpeech, text: str, output: Path, voice_id: str, speed: float
) -> None:
    arguments = {
        "segments": [{"text": text, "emotion": "calm"}],
        "voice_id": voice_id,
        "speed": speed,
        "volume": 100,
        "subtitle_enable": False,
        "schedule_mode": "normal",
    }
    quote = client.call("quote_speech", arguments)
    if quote.get("can_submit") is False:
        raise RuntimeError(f"Vidu 配音报价不允许提交：{quote}")
    print(f"  Vidu 配音预计消耗 {quote.get('cost_credits')} 积分")
    task = client.call("text_to_speech", arguments)
    task_id = task.get("id")
    if not task_id:
        raise RuntimeError(f"Vidu 配音没有返回任务 ID：{task}")

    deadline = time.time() + 300
    while time.time() < deadline:
        status = client.call("get_task", {"id": task_id})
        state = status.get("state")
        print(f"  配音任务 {task_id}：{state}")
        if state == "success":
            creations = status.get("creations") or []
            download = creations[0].get("download_uri") if creations else ""
            if not download:
                raise RuntimeError(f"Vidu 配音成功但没有下载地址：{status}")
            output.parent.mkdir(parents=True, exist_ok=True)
            urllib.request.urlretrieve(download, output)
            return
        if state in {"failed", "canceled"}:
            raise RuntimeError(
                f"Vidu 配音失败：{status.get('err_msg') or status.get('err_code')}"
            )
        time.sleep(3)
    raise RuntimeError(f"Vidu 配音任务超时：{task_id}")


def media_duration(path: Path) -> float:
    value = command(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=nw=1:nk=1", str(path),
        ],
        capture=True,
    )
    return float(value)


def video_size(path: Path) -> tuple[int, int]:
    value = command(
        [
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=width,height", "-of", "csv=s=x:p=0", str(path),
        ],
        capture=True,
    )
    width, height = value.split("x")
    return int(width), int(height)


def load_stories(path: Path) -> list[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    content = data.get("content", data)
    if isinstance(content, list):
        stories = [str(item).strip() for item in content]
    else:
        stories = [item.strip() for item in str(content).split("\n\n")]
    stories = [item for item in stories if item]
    if not stories:
        raise SystemExit(f"没有读到文案：{path}")
    return stories


def parse_json(text: str, expected: int) -> list[str]:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`").removeprefix("json").strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise RuntimeError(f"模型没有返回 JSON：{text[:200]}")
    output = json.loads(text[start : end + 1]).get("output")
    if not isinstance(output, list) or len(output) != expected:
        raise RuntimeError(f"旁白数量应为 {expected}，实际是 {output!r}")
    return [str(item).strip() for item in output]


def generate_captions(stories: list[str]) -> list[str]:
    key = os.environ.get("AI_GATEWAY_API_KEY", "").strip()
    if not key:
        raise SystemExit("首次生成字幕文案需要设置 AI_GATEWAY_API_KEY")
    client = OpenAI(base_url=BASE_URL, api_key=key, max_retries=0)
    numbered = "\n".join(f"{i}. {story}" for i, story in enumerate(stories, 1))
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": numbered},
        ],
        temperature=0.5,
        timeout=180,
    )
    return parse_json(response.choices[0].message.content or "", len(stories))


def load_or_generate_captions(
    stories: list[str], path: Path, regenerate: bool
) -> list[str]:
    if path.exists() and not regenerate:
        data = json.loads(path.read_text(encoding="utf-8"))
        captions = data.get("output", data)
        if isinstance(captions, list) and len(captions) == len(stories):
            return [str(item).strip() for item in captions]
    captions = generate_captions(stories)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"output": captions}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"已写入字幕文案：{path}")
    return captions


def make_local_voice(text: str, output: Path, voice: str) -> None:
    """使用 macOS 自带中文语音，完全本地，不依赖 Edge TTS 服务。"""
    aiff = output.with_suffix(".aiff")
    try:
        command(["say", "-v", voice, "-r", "210", "-o", str(aiff), text])
        command(
            [
                "ffmpeg", "-loglevel", "error", "-y", "-i", str(aiff),
                "-c:a", "libmp3lame", "-b:a", "160k", str(output),
            ]
        )
    finally:
        aiff.unlink(missing_ok=True)


def make_voice(
    text: str,
    output: Path,
    voice: str,
    rate: str,
    mode: str,
    local_voice: str,
    vidu: ViduSpeech | None,
    vidu_voice: str,
    vidu_speed: float,
) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    if mode == "vidu":
        if vidu is None:
            raise RuntimeError("Vidu 配音客户端未初始化")
        make_vidu_voice(vidu, text, output, vidu_voice, vidu_speed)
        return
    if mode == "local":
        make_local_voice(text, output, local_voice)
        return

    try:
        import edge_tts
    except ImportError as exc:
        if mode == "auto":
            print("  Edge TTS 未安装，改用 macOS 本地语音")
            make_local_voice(text, output, local_voice)
            return
        raise SystemExit("缺少 edge-tts，请执行：python -m pip install -r requirements.txt") from exc

    async def save() -> None:
        await edge_tts.Communicate(text=text, voice=voice, rate=rate).save(str(output))

    last_error: Exception | None = None
    for attempt in range(1, 4):
        output.unlink(missing_ok=True)
        try:
            asyncio.run(save())
            if output.exists() and media_duration(output) > 0:
                return
        except Exception as exc:
            last_error = exc
            if "403" in str(exc):
                break
            time.sleep(attempt * 2)
    if mode == "auto":
        output.unlink(missing_ok=True)
        print(f"  Edge TTS 不可用（{last_error}），改用 macOS 本地语音")
        make_local_voice(text, output, local_voice)
        return
    raise RuntimeError(f"配音生成失败：{last_error}") from last_error


def find_font() -> str:
    choices = [
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/msyhbd.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/simsun.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    ]
    return next((font for font in choices if Path(font).exists()), "")


def wrap_caption(text: str, max_chars: int = 14) -> list[str]:
    text = re.sub(r"\s+", "", text)
    lines: list[str] = []
    while text:
        cut = min(max_chars, len(text))
        if cut < len(text) and text[cut] in "，。！？、；：,.!?;:":
            cut += 1
        lines.append(text[:cut])
        text = text[cut:]
    return lines or [text]


def make_subtitle(text: str, output: Path, width: int, height: int, font_path: str) -> None:
    from PIL import Image, ImageDraw, ImageFont

    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    font_size = max(42, round(width * 0.052))
    font = ImageFont.truetype(font_path, font_size) if font_path else ImageFont.load_default()
    lines = wrap_caption(text)
    boxes = [draw.textbbox((0, 0), line, font=font, stroke_width=3) for line in lines]
    line_height = max(box[3] - box[1] for box in boxes)
    gap = round(font_size * 0.3)
    block_height = line_height * len(lines) + gap * (len(lines) - 1)
    y = round(height * 0.82) - block_height // 2
    max_width = max(box[2] - box[0] for box in boxes)
    padding_x, padding_y = 32, 24
    draw.rounded_rectangle(
        (
            (width - max_width) // 2 - padding_x,
            y - padding_y,
            (width + max_width) // 2 + padding_x,
            y + block_height + padding_y,
        ),
        radius=24,
        fill=(0, 0, 0, 135),
    )
    for line, box in zip(lines, boxes):
        text_width = box[2] - box[0]
        draw.text(
            ((width - text_width) / 2, y),
            line,
            font=font,
            fill=(255, 232, 95, 255),
            stroke_width=3,
            stroke_fill=(20, 20, 20, 255),
        )
        y += line_height + gap
    output.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output)


def write_srt(text: str, output: Path, duration: float) -> None:
    milliseconds = max(0, round(duration * 1000))
    end = f"00:00:{milliseconds // 1000:02d},{milliseconds % 1000:03d}"
    output.write_text(f"1\n00:00:00,000 --> {end}\n{text}\n", encoding="utf-8")


def render(video: Path, voice: Path, subtitle: Path, output: Path) -> None:
    duration = media_duration(video)
    voice_duration = media_duration(voice)
    speed = max(1.0, voice_duration / max(duration - 0.15, 0.1))
    if speed > 2.0:
        raise RuntimeError(
            f"{video.name} 的旁白过长，需要加速 {speed:.2f} 倍；请缩短字幕文案"
        )
    audio_filter = f"atempo={speed:.5f},apad=pad_dur={duration:.3f}"
    output.parent.mkdir(parents=True, exist_ok=True)
    command(
        [
            "ffmpeg", "-loglevel", "error", "-y",
            "-i", str(video), "-loop", "1", "-i", str(subtitle), "-i", str(voice),
            "-filter_complex",
            f"[0:v][1:v]overlay=0:0:shortest=1[v];[2:a]{audio_filter}[a]",
            "-map", "[v]", "-map", "[a]", "-t", f"{duration:.3f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", str(output),
        ]
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="为分镜视频添加字幕和中文配音")
    parser.add_argument("--title", default=DEFAULT_TITLE, help="人物名")
    parser.add_argument("--story", default="", help="文案 JSON 路径")
    parser.add_argument("--video-dir", default="", help="原始分镜视频目录")
    parser.add_argument("--out-dir", default="", help="输出目录")
    parser.add_argument("--captions", default="", help="字幕文案 JSON 路径")
    parser.add_argument(
        "--tts", choices=["auto", "edge", "local", "vidu"], default="auto",
        help="配音方式，auto 会在 Edge 失败时改用本地语音",
    )
    parser.add_argument("--voice", default=DEFAULT_VOICE, help="Edge TTS 音色")
    parser.add_argument("--local-voice", default=DEFAULT_LOCAL_VOICE, help="macOS 本地音色")
    parser.add_argument("--vidu-voice", default=DEFAULT_VIDU_VOICE, help="Vidu 官方音色 ID")
    parser.add_argument("--vidu-speed", type=float, default=1.05, help="Vidu 配音语速 0.5-2")
    parser.add_argument("--rate", default=DEFAULT_RATE, help="配音语速，例如 +8%%")
    parser.add_argument("--start", type=int, default=1, help="从第几条开始")
    parser.add_argument("--count", type=int, default=0, help="生成几条，0 表示全部")
    parser.add_argument("--regenerate-script", action="store_true", help="重新生成字幕文案")
    args = parser.parse_args()

    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise SystemExit("需要先安装 FFmpeg，例如：brew install ffmpeg")

    story_path = Path(args.story) if args.story else story_file(args.title)
    video_dir = Path(args.video_dir) if args.video_dir else project_dir(args.title)
    out_dir = Path(args.out_dir) if args.out_dir else project_dir(args.title)
    caption_path = Path(args.captions) if args.captions else caption_file(args.title)

    stories = load_stories(story_path)
    captions = load_or_generate_captions(stories, caption_path, args.regenerate_script)
    videos = [video_dir / f"{i:02d}_原视频.mp4" for i in range(1, len(captions) + 1)]
    missing = [video.name for video in videos if not video.exists()]
    if missing:
        raise SystemExit(f"缺少分镜视频：{', '.join(missing)}")

    if not 0.5 <= args.vidu_speed <= 2:
        raise SystemExit("--vidu-speed 必须在 0.5 到 2 之间")
    vidu = ViduSpeech() if args.tts == "vidu" else None
    if vidu:
        vidu.connect()

    font = find_font()
    for i, (video, caption) in enumerate(zip(videos, captions), 1):
        if i < args.start:
            continue
        if args.count and i >= args.start + args.count:
            break
        audio = out_dir / "audio" / f"{i:02d}.mp3"
        subtitle = out_dir / "subtitles" / f"{i:02d}.png"
        srt = out_dir / "subtitles" / f"{i:02d}.srt"
        output = out_dir / f"{i:02d}_配音.mp4"

        print(f"处理 {i}/{len(captions)}：{caption}")
        make_voice(
            caption,
            audio,
            args.voice,
            args.rate,
            args.tts,
            args.local_voice,
            vidu,
            args.vidu_voice,
            args.vidu_speed,
        )
        width, height = video_size(video)
        make_subtitle(caption, subtitle, width, height, font)
        write_srt(caption, srt, media_duration(video))
        render(video, audio, subtitle, output)
        print(f"已写入 {output}")


if __name__ == "__main__":
    main()

# python vidu/7_add_voice_subtitles.py --title 巴菲特 --tts vidu
