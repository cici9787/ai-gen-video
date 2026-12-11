#!/usr/bin/env python3
"""从本地素材重建两套竖屏预告。依赖 Pillow、FFmpeg 和中文字体。"""

import argparse
import math
import os
import subprocess
import tempfile
import wave
from array import array
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
W, H, FPS = 1080, 1920, 24
FONT = os.environ.get("TRAILER_FONT") or next(
    (path for path in (
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "C:/Windows/Fonts/msyh.ttc",
    ) if Path(path).is_file()),
    "",
)
PROJECTS = {
    "moon": (
        "月殿最后一班渡船", "#e7d3a9", (45, 52, 57, 62),
        [
            ("云阙月殿.png", 4, "月落之前，只有一班渡船。", 0.02),
            ("三仙女飞舞.mp4", 5, "同伴已经走了，她却停在岸边。", 0),
            ("moon.jpg", 6, "一盏灯漂向她。灯上写着她的名字。", 0.15),
            ("moon.jpg", 7, "身后的月殿，正在沉入云海。", 0.02),
        ],
    ),
    "doll": (
        "人生替换事务所", "#e7b69a", (45, 48, 52, 56),
        [
            ("doll_counter.jpg", 5, "这里可以退回一次错误的选择。", 0.05),
            ("怪诞人偶.png", 4, "办完手续，她被请进候诊室。", 0.09),
            ("doll.jpg", 6, "更完美的她，早已等在那里。", 0.03),
            ("doll.jpg", 7, "如果只能留一个，谁才该回家？", 0.12),
        ],
    ),
}


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)


def lettering(title, accent, caption=None, end=False):
    img = Image.new("RGBA", (W, H))
    draw = ImageDraw.Draw(img)
    if caption:
        draw.rounded_rectangle((64, 1480, W - 64, 1600), 22, fill=(13, 14, 20, 200))
        font = ImageFont.truetype(FONT, 44)
        if font.getlength(caption) > W - 176:
            font = ImageFont.truetype(FONT, int(44 * (W - 176) / font.getlength(caption)))
        draw.text((W // 2, 1540), caption, font=font,
                  fill="white", anchor="mm")
        if not end:
            return img
    y = 1740 if caption else 1490
    start = y - 160
    for row in range(max(start, 0), H):
        alpha = min(228, round((row - start) * 1.15))
        draw.line((0, row, W, row), fill=(15, 13, 20, alpha))
    draw.line((W // 2 - 60, y - 62, W // 2 + 60, y - 62), fill=accent, width=3)
    draw.text((W // 2, y), title, font=ImageFont.truetype(FONT, 73),
              fill="#fff5e6", anchor="mm", stroke_width=1, stroke_fill="#524039")
    draw.text((W // 2, y + 80), "原创故事 · AI 辅助视觉预告",
              font=ImageFont.truetype(FONT, 32), fill=accent, anchor="mm")
    return img


def still(source):
    with Image.open(source) as image:
        return ImageOps.fit(image.convert("RGB"), (W, H), Image.Resampling.LANCZOS)


def soundtrack(path, seconds, notes):
    """生成原创的钟音与低音，不使用第三方曲目。"""
    rate = 24000
    steps = (0, 3.5, 6, 9.5, 13, 15, 17.5, 19.5)
    melody = [440 * 2 ** ((notes[i % len(notes)] - 69) / 12) for i in range(len(steps))]
    tau = math.tau
    samples = array("h")
    for i in range(seconds * rate):
        t = i / rate
        volume = min(1, t / 0.25, (seconds - t) / 1.2)
        tone = 0.065 * (math.sin(tau * melody[0] * t / 2)
                        + 0.32 * math.sin(tau * melody[1] * t / 2))
        for start, freq in zip(steps, melody):
            dt = t - start
            if 0 <= dt < 4:
                tone += (0.17 * min(dt / 0.045, 1) * math.exp(-1.3 * dt)
                         * (math.sin(tau * freq * dt) + 0.23 * math.sin(tau * freq * 2.01 * dt)))
        samples.append(round(32767 * volume * tone))
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        stream.writeframes(samples.tobytes())


def render(key):
    title, accent, notes, scenes = PROJECTS[key]
    folder = HERE / "deliverables" / title
    folder.mkdir(parents=True, exist_ok=True)
    artwork = HERE / "artwork"

    def source(name):
        return (artwork if name.endswith(".jpg") else HERE.parent / "output") / name

    cover = still(artwork / f"{key}.jpg").convert("RGBA")
    Image.alpha_composite(cover, lettering(title, accent)).convert("RGB").save(
        folder / "封面.jpg", quality=94
    )
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        clips = []
        for i, (name, seconds, caption, zoom) in enumerate(scenes):
            overlay = temp / "caption.png"
            lettering(title, accent, caption, end=i == len(scenes) - 1).save(overlay)
            path = source(name)
            if path.suffix == ".mp4":
                effect = f"scale={W}:{H},fps={FPS}"
                input_args = ["-ss", "2", "-i", path]
            else:
                frame = temp / "still.png"
                still(path).save(frame)
                frames = seconds * FPS
                effect = (
                    f"scale=2160:3840,zoompan=z='1+{zoom}+on*0.00055':"
                    f"x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s={W}x{H}:fps={FPS}"
                )
                input_args = ["-i", frame]
            clip = temp / f"{i}.mp4"
            ffmpeg(*input_args, "-i", overlay, "-filter_complex_threads", 1,
                   "-filter_complex", f"[0:v]{effect}[base];[base][1:v]overlay,setsar=1",
                   "-t", seconds, "-an", "-c:v", "libx264", "-preset", "fast",
                   "-threads", 4, "-crf", 18, "-pix_fmt", "yuv420p", clip)
            clips.append(clip)
        manifest = temp / "clips.txt"
        manifest.write_text("".join(f"file '{clip.name}'\n" for clip in clips))
        audio = temp / "score.wav"
        soundtrack(audio, sum(scene[1] for scene in scenes), notes)
        video = folder / "竖屏预告.mp4"
        ffmpeg("-f", "concat", "-safe", 1, "-i", manifest, "-i", audio, "-map", "0:v",
               "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
               "-movflags", "+faststart", "-shortest", video)
        print(video, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", nargs="?", choices=[*PROJECTS, "all"], default="all")
    args = parser.parse_args()
    if not FONT:
        parser.exit(1, "找不到中文字体，请设置 TRAILER_FONT 为字体文件路径。\n")
    for project in PROJECTS if args.project == "all" else [args.project]:
        render(project)
