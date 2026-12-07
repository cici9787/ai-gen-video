#!/usr/bin/env python3
"""一键运行历史人物短视频完整流水线。"""

import argparse
import json
import shlex
import subprocess
import sys
from pathlib import Path

VIDU = Path(__file__).resolve().parent
from paths import (  # noqa: E402
    ROOT,
    caption_file,
    character_file,
    final_video,
    motion_file,
    paint_file,
    project_dir,
    story_file,
)
STEP_NUMBERS = (1, 2, 3, 4, 5, 6, 7, 8)


def json_count(path: Path, key: str) -> int:
    if not path.exists():
        return 0
    data = json.loads(path.read_text(encoding="utf-8"))
    value = data.get(key, data)
    if isinstance(value, list):
        return len(value)
    return len([part for part in str(value).split("\n\n") if part.strip()])


def numbered_files_complete(folder: Path, suffix: str, count: int) -> bool:
    return count > 0 and all(
        folder.joinpath(f"{index:02d}{suffix}").exists()
        for index in range(1, count + 1)
    )


def first_missing(folder: Path, suffix: str, count: int) -> int:
    return next(
        (
            index
            for index in range(1, count + 1)
            if not folder.joinpath(f"{index:02d}{suffix}").exists()
        ),
        1,
    )


def run(command: list[str], dry_run: bool) -> None:
    print(f"\n$ {shlex.join(command)}", flush=True)
    if dry_run:
        return
    result = subprocess.run(command, cwd=ROOT)
    if result.returncode != 0:
        raise SystemExit(f"步骤失败，退出码 {result.returncode}")


def main() -> None:
    parser = argparse.ArgumentParser(description="一键生成历史人物完整短视频")
    parser.add_argument("--title", required=True, help="历史人物名，例如：巴菲特")
    parser.add_argument("--image-model", default="gpt-image-2p5-sunburst", help="分镜生图模型")
    parser.add_argument(
        "--tts", choices=["vidu", "auto", "edge", "local"], default="vidu",
        help="配音方式，默认使用更自然的 Vidu 音色",
    )
    parser.add_argument(
        "--vidu-voice", default="male-qn-jingying-jingpin",
        help="Vidu 官方音色 ID，默认“精英青年”",
    )
    parser.add_argument("--vidu-speed", type=float, default=1.05, help="Vidu 配音语速")
    parser.add_argument("--start-step", type=int, choices=STEP_NUMBERS, default=1)
    parser.add_argument("--end-step", type=int, choices=STEP_NUMBERS, default=8)
    parser.add_argument("--force", action="store_true", help="重新执行所选步骤，会再次消耗额度")
    parser.add_argument("--dry-run", action="store_true", help="只显示命令，不实际执行")
    args = parser.parse_args()

    if args.start_step > args.end_step:
        raise SystemExit("--start-step 不能大于 --end-step")

    title = args.title
    story = story_file(title)
    paint = paint_file(title)
    character = character_file(title)
    motion = motion_file(title)
    captions = caption_file(title)
    media_dir = project_dir(title)
    finished = final_video(title)
    python = sys.executable
    ran_previous = False

    def selected(step: int) -> bool:
        return args.start_step <= step <= args.end_step

    def execute(step: int, name: str, complete: bool, command: list[str]) -> None:
        nonlocal ran_previous
        if not selected(step):
            return
        if complete and not args.force and not ran_previous:
            print(f"✓ 步骤 {step} {name}：已有完整结果，跳过")
            return
        print(f"\n=== 步骤 {step}：{name} ===")
        run(command, args.dry_run)
        ran_previous = True

    execute(
        1,
        "生成历史文案",
        story.exists(),
        [python, str(VIDU / "1_generate_story.py"), "--title", title],
    )
    story_regenerated = ran_previous
    execute(
        2,
        "生成绘画提示词",
        paint.exists(),
        [python, str(VIDU / "2_generate_paint_prompt.py"), "--title", title],
    )

    execute(
        3,
        "下载角色参考图",
        character.exists(),
        [
            python,
            str(VIDU / "3_generate_character_reference.py"),
            "--title",
            title,
            "--model",
            args.image_model,
        ],
    )

    image_count = json_count(paint, "output")
    image_command = [
        python, str(VIDU / "4_generate_images.py"), "--title", title,
        "--model", args.image_model,
    ]
    if not args.force and not ran_previous and image_count:
        image_command += ["--start", str(first_missing(media_dir, ".png", image_count))]
    execute(
        4,
        "生成分镜图片",
        numbered_files_complete(media_dir, ".png", image_count),
        image_command,
    )

    execute(
        5,
        "生成动态描述词",
        motion.exists(),
        [python, str(VIDU / "5_generate_motion_prompt.py"), "--title", title],
    )

    video_count = json_count(motion, "output")
    video_command = [python, str(VIDU / "6_generate_videos.py"), "--title", title]
    if args.force:
        video_command.append("--force")
    elif not ran_previous and video_count:
        video_command += ["--start", str(first_missing(media_dir, "_原视频.mp4", video_count))]
    execute(
        6,
        "生成分镜视频",
        numbered_files_complete(media_dir, "_原视频.mp4", video_count),
        video_command,
    )

    caption_count = json_count(captions, "output") or json_count(story, "content")
    voice_command = [
        python, str(VIDU / "7_add_voice_subtitles.py"), "--title", title,
        "--tts", args.tts,
    ]
    if story_regenerated:
        voice_command.append("--regenerate-script")
    if args.tts == "vidu":
        voice_command += [
            "--vidu-voice", args.vidu_voice,
            "--vidu-speed", str(args.vidu_speed),
        ]
    if not args.force and not ran_previous and caption_count:
        voice_command += [
            "--start", str(first_missing(media_dir, "_配音.mp4", caption_count))
        ]
    execute(
        7,
        "添加配音字幕",
        numbered_files_complete(media_dir, "_配音.mp4", caption_count),
        voice_command,
    )

    execute(
        8,
        "合并完整视频",
        finished.exists(),
        [python, str(VIDU / "8_merge_final_video.py"), "--title", title],
    )

    if not args.dry_run:
        print(f"\n全部完成：{finished}")


if __name__ == "__main__":
    main()

# python vidu/9_run_full_pipeline.py --title 布兰妮 --force
