#!/usr/bin/env python3
"""合并所有分镜视频，添加开场标题和背景音乐。

用法:
  python vidu/8_merge_final_video.py --title 巴菲特
  python vidu/8_merge_final_video.py --title 巴菲特 --bgm music.mp3
"""

import argparse
import json
import shutil
import subprocess
from pathlib import Path

from paths import final_video, project_dir, story_file

DEFAULT_TITLE = "巴菲特"


def command(args: list[str], capture: bool = False) -> str:
    result = subprocess.run(
        args,
        check=True,
        text=True,
        stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
        stderr=subprocess.PIPE if capture else None,
    )
    return result.stdout.strip() if capture else ""


def duration(path: Path) -> float:
    return float(
        command(
            [
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=nw=1:nk=1", str(path),
            ],
            capture=True,
        )
    )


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


def load_video_title(path: Path) -> str:
    data = json.loads(path.read_text(encoding="utf-8"))
    return str(data.get("title") or DEFAULT_TITLE).strip()


def find_font() -> str:
    fonts = [
        "C:/Windows/Fonts/msyhbd.ttc",
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    ]
    return next((font for font in fonts if Path(font).exists()), "")


def make_title_image(text: str, output: Path, width: int, height: int) -> None:
    from PIL import Image, ImageDraw, ImageFont

    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    font_size = max(58, round(width * 0.072))
    font_path = find_font()
    font = ImageFont.truetype(font_path, font_size) if font_path else ImageFont.load_default()
    lines = [text[i : i + 10] for i in range(0, len(text), 10)]
    boxes = [draw.textbbox((0, 0), line, font=font, stroke_width=4) for line in lines]
    line_height = max(box[3] - box[1] for box in boxes)
    gap = round(font_size * 0.28)
    block_height = line_height * len(lines) + gap * (len(lines) - 1)
    max_width = max(box[2] - box[0] for box in boxes)
    y = round(height * 0.16)
    padding_x, padding_y = 42, 34
    draw.rounded_rectangle(
        (
            (width - max_width) // 2 - padding_x,
            y - padding_y,
            (width + max_width) // 2 + padding_x,
            y + block_height + padding_y,
        ),
        radius=28,
        fill=(12, 12, 18, 145),
    )
    for line, box in zip(lines, boxes):
        text_width = box[2] - box[0]
        draw.text(
            ((width - text_width) / 2, y),
            line,
            font=font,
            fill=(255, 218, 92, 255),
            stroke_width=4,
            stroke_fill=(35, 24, 8, 255),
        )
        y += line_height + gap
    canvas.save(output)


def make_ambient_bgm(output: Path, seconds: float) -> None:
    """生成温暖、克制的原创纪录片氛围音乐。"""
    source = (
        "aevalsrc="
        "0.055*sin(2*PI*110*t)+"
        "0.035*sin(2*PI*164.81*t)+"
        "0.025*sin(2*PI*220*t)+"
        "0.018*sin(2*PI*329.63*t)"
        f":s=44100:d={seconds:.3f}"
    )
    fade_out = max(0.0, seconds - 2.0)
    command(
        [
            "ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", source,
            "-af",
            (
                "lowpass=f=1400,tremolo=f=0.12:d=0.22,"
                "aecho=0.8:0.65:700:0.14,"
                f"afade=t=in:st=0:d=1.5,afade=t=out:st={fade_out:.3f}:d=2"
            ),
            "-c:a", "aac", "-b:a", "192k", str(output),
        ]
    )


def concat_videos(videos: list[Path], output: Path, listing: Path) -> None:
    listing.write_text(
        "".join(f"file '{video.resolve()}'\n" for video in videos),
        encoding="utf-8",
    )
    command(
        [
            "ffmpeg", "-loglevel", "error", "-y",
            "-f", "concat", "-safe", "0", "-i", str(listing),
            "-c", "copy", str(output),
        ]
    )


def render_final(
    video: Path,
    title_image: Path,
    bgm: Path,
    output: Path,
    bgm_volume: float,
) -> None:
    seconds = duration(video)
    filter_graph = (
        "[1:v]format=rgba,"
        "fade=t=in:st=0:d=0.4:alpha=1,"
        "fade=t=out:st=3.3:d=0.7:alpha=1[title];"
        "[0:v][title]overlay=0:0:enable='between(t,0,4)'[v];"
        f"[2:a]volume={bgm_volume:.3f}[music];"
        "[0:a][music]amix=inputs=2:duration=first:dropout_transition=2[a]"
    )
    command(
        [
            "ffmpeg", "-loglevel", "error", "-y",
            "-i", str(video), "-loop", "1", "-i", str(title_image),
            "-stream_loop", "-1", "-i", str(bgm),
            "-filter_complex", filter_graph,
            "-map", "[v]", "-map", "[a]", "-t", f"{seconds:.3f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", str(output),
        ]
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="合并分镜并添加标题和背景音乐")
    parser.add_argument("--title", default=DEFAULT_TITLE, help="人物名")
    parser.add_argument("--video-dir", default="", help="带配音字幕的分镜目录")
    parser.add_argument("--story", default="", help="文案 JSON，用于读取标题")
    parser.add_argument("--bgm", default="", help="可选背景音乐；不传则自动生成")
    parser.add_argument("--bgm-volume", type=float, default=0.10, help="背景音乐音量 0-1")
    parser.add_argument("--out", default="", help="完整视频输出路径")
    args = parser.parse_args()

    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise SystemExit("需要先安装 FFmpeg，例如：brew install ffmpeg")
    if not 0 <= args.bgm_volume <= 1:
        raise SystemExit("--bgm-volume 必须在 0 到 1 之间")

    video_dir = Path(args.video_dir) if args.video_dir else project_dir(args.title)
    story = Path(args.story) if args.story else story_file(args.title)
    output = Path(args.out) if args.out else final_video(args.title)
    videos = sorted(
        (path for path in video_dir.glob("*.mp4") if path.stem.isdigit()),
        key=lambda path: int(path.stem),
    )
    if story.exists():
        data = json.loads(story.read_text(encoding="utf-8"))
        content = data.get("content", [])
        parts = content if isinstance(content, list) else str(content).split("\n\n")
        scene_count = len([part for part in parts if str(part).strip()])
        videos = [video_dir / f"{index:02d}_配音.mp4" for index in range(1, scene_count + 1)]
        missing = [video.name for video in videos if not video.exists()]
        if missing:
            raise SystemExit(f"缺少分镜视频：{', '.join(missing)}")
    if not videos:
        raise SystemExit(f"没有找到分镜视频：{video_dir}")
    if not story.exists():
        raise SystemExit(f"文案不存在：{story}")

    output.parent.mkdir(parents=True, exist_ok=True)
    listing = output.with_suffix(".concat.txt")
    merged = output.with_suffix(".merged.mp4")
    title_image = output.with_suffix(".title.png")
    generated_bgm = output.with_suffix(".bgm.m4a")

    try:
        print(f"合并 {len(videos)} 个分镜…")
        concat_videos(videos, merged, listing)
        width, height = video_size(merged)
        title = load_video_title(story)
        make_title_image(title, title_image, width, height)

        bgm = Path(args.bgm) if args.bgm else generated_bgm
        if args.bgm and not bgm.is_file():
            raise SystemExit(f"背景音乐不存在：{bgm}")
        if not args.bgm:
            print("生成原创温暖纪录片背景音乐…")
            make_ambient_bgm(bgm, duration(merged))

        print(f"添加开场标题：{title}")
        render_final(merged, title_image, bgm, output, args.bgm_volume)
    finally:
        listing.unlink(missing_ok=True)
        merged.unlink(missing_ok=True)
        title_image.unlink(missing_ok=True)
        if not args.bgm:
            generated_bgm.unlink(missing_ok=True)

    print(f"已写入完整视频：{output}")


if __name__ == "__main__":
    main()
