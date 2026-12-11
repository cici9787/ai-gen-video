#!/usr/bin/env python3
"""《人生替换事务所》剧情样片：用 Vidu 动作镜头，不以静帧代替。"""

import argparse
import json
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from render import HERE, ffmpeg, lettering, soundtrack

sys.path.insert(0, str(HERE.parent))
from generate_fairy_video import load_vidu  # noqa: E402

SHOTS = (
    ("doll_counter.jpg", "瓷娃娃女人把裂纹怀表推向柜台内侧，镜头顺着她的手移动到怀表特写。"
     "表针突然快速倒转，随后猛地停住。她立刻缩回手，抬眼转向左侧候诊室，表情由期待变为警觉。"
     "柜台上只有一块怀表，表不变形。"),
    ("doll.jpg", "从两位面貌完全相同的金发瓷娃娃隔着走道相对而坐开始。左侧是拿着号码纸的原主，"
     "她抬起号码纸，错愕地端详右侧那张和自己一模一样的脸。右侧的替代者先看她一眼，"
     "再站起身，理好裙摆，转身朝背景半开的门走去。清楚拍出右侧人走过两步、左侧人仍坐着。"),
    ("doll.jpg", "左侧拿纸的原主发现右侧的替代者站起便立即起身追过去。"
     "替代者率先穿过画面中央半开的雕花门，门在两人之间合拢。原主来迟一步，手掌贴上门板，"
     "先僵住，然后用力推门，门纹丝不动。最后定在原主的手掌与门板，门缝的暖光消失。"
     "只允许右侧替代者成功出门。"),
)
SECONDS = 7
STYLE = ("保持参考图的奶油色蕾丝、瓷釉球关节人偶和暖金洛可可场景。"
         "连续镜头，动作必须看得见，不能只推拉静止照片。无口型、台词、配乐或字幕。")
WORK = HERE / "deliverables" / "人生替换事务所" / "剧情镜头"


def request_args(prompt, uri=None):
    args = {"type": "img2video", "model_version": "3.4", "text": prompt + STYLE,
            "duration": SECONDS, "resolution": "1080p", "aspect_ratio": "9:16",
            "movement_amplitude": "medium", "with_audio": False, "schedule_mode": "normal"}
    if uri:
        args["images"] = [uri]
    return args


def quote(client, args):
    result = client.call("quote_generation", args)
    if not result.get("can_submit") or result.get("cost_credits") is None:
        raise SystemExit(f"无法获取可提交的 Vidu 报价：{result}")
    return int(result["cost_credits"])


def generate_shot(vidu, number, item, limit, work=WORK):
    image, prompt = item
    out = work / f"{number:02d}.mp4"
    if out.is_file() and out.stat().st_size:
        return out
    client = vidu.Vidu(vidu.vidu_token())
    vidu.retry_call(client.connect, "连接 Vidu")
    receipt = out.with_suffix(".json")
    if receipt.exists():
        task_id = json.loads(receipt.read_text())["id"]
    else:
        uri = vidu.upload_image(client, HERE / "artwork" / image)
        args = request_args(prompt, uri)
        if quote(client, args) > limit:
            raise SystemExit(f"镜头 {number} 实际报价超过上限 {limit} 积分。")
        # 提交结果未知时保留标记，先核对任务历史再决定是否重试。
        receipt.write_text('{"id": null}', encoding="utf-8")
        try:
            task = client.call("generate", args)
        except vidu.ViduError as exc:
            if not exc.retryable and (400 <= exc.status < 500 or exc.code == "AuditSubmitIllegal"):
                receipt.unlink()
            raise
        task_id = task["id"]
        receipt.write_text(json.dumps({"id": task_id}), encoding="utf-8")
    if not task_id:
        raise SystemExit(f"镜头 {number} 提交结果未知，请先核对 Vidu 任务历史。")
    print(f"镜头 {number} 任务：{task_id}", flush=True)
    vidu.download_video(vidu.wait_task(client, task_id), out)
    return out


def finish(clips):
    # 第二镜剪在对视之后，第三镜跳过再次静坐的起始画面。
    cuts = [(0, 7), (0, 5), (1, 6)]
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        title = folder / "title.png"
        lettering("人生替换事务所", "#e7b69a").save(title)
        normalized = []
        for i, (clip, (start, length)) in enumerate(zip(clips, cuts, strict=True)):
            part = folder / f"{i}.mp4"
            args = ["-ss", start, "-i", clip]
            scale = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=24,setsar=1"
            ffmpeg(*args, "-vf", scale, "-t", length, "-an", "-c:v", "libx264",
                   "-pix_fmt", "yuv420p", part)
            normalized.append(part)
        end = folder / "end.mp4"
        ffmpeg("-f", "lavfi", "-i", "color=c=0x100d0f:s=1080x1920:r=24", "-i", title,
               "-filter_complex", "overlay", "-t", 2, "-an", "-c:v", "libx264",
               "-pix_fmt", "yuv420p", end)
        normalized.append(end)
        manifest = folder / "shots.txt"
        manifest.write_text("".join(f"file '{path.name}'\n" for path in normalized))
        audio = folder / "score.wav"
        soundtrack(audio, 2 + sum(length for _, length in cuts), (38, 45, 50, 53))
        out = WORK.parent / "剧情版预告.mp4"
        ffmpeg("-f", "concat", "-safe", 1, "-i", manifest, "-i", audio, "-map", "0:v",
               "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
               "-movflags", "+faststart", "-shortest", out)
        print(out, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--max-credits", type=int, help="允许此次提交的新任务总积分；不传只报价")
    mode.add_argument("--assemble", action="store_true", help="仅剪辑现有镜头，不连接 Vidu")
    args = parser.parse_args()
    if args.assemble:
        clips = [WORK / f"{i:02d}.mp4" for i in range(1, len(SHOTS) + 1)]
        if not all(clip.is_file() and clip.stat().st_size for clip in clips):
            parser.exit(1, "动作镜头不完整，无法剪辑。\n")
        finish(clips)
        return
    vidu = load_vidu()
    client = vidu.Vidu(vidu.vidu_token())
    vidu.retry_call(client.connect, "连接 Vidu")
    numbers = range(1, len(SHOTS) + 1)
    limits = [
        0 if (WORK / f"{i:02d}.json").exists() or (WORK / f"{i:02d}.mp4").is_file()
        else quote(client, request_args(prompt))
        for i, (_, prompt) in zip(numbers, SHOTS)
    ]
    total = sum(limits)
    print(f"新任务报价：{total} 积分", flush=True)
    if args.max_credits is None:
        return
    if total > args.max_credits:
        parser.exit(1, "报价超过积分上限，未提交生成。\n")
    WORK.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = [
            pool.submit(generate_shot, vidu, i, shot, limit)
            for i, shot, limit in zip(numbers, SHOTS, limits)
        ]
        finish([future.result() for future in futures])


if __name__ == "__main__":
    main()
