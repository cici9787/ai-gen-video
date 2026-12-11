#!/usr/bin/env python3
"""《人生替换事务所》故事版：原镜头、新动作、中文配音与字幕。"""

import argparse
import hashlib
import json
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from render import HERE, ffmpeg, lettering, soundtrack
from render_doll_drama import WORK, generate_shot, load_vidu, quote, request_args

NEW = WORK.parent / "故事版镜头"
SHOTS = (
    ("doll-name-ledger.jpg", "特写固定镜头。瓷手垂直压下黄铜印章，压进卡纸上的黑色封蜡，再把印章提起。"
     "黑蜡沿着纸面向四角扩散，淹没整张奶白色卡片，最后桌灯在黑蜡上反光。无可读文字。"),
    ("doll-replacement-home.jpg", "以完整参考构图开场。门打开，男人将手伸向站在门槛的金发瓷娃娃。"
     "她把黄铜钥匙放入他的手掌，他立刻握住并让开，她迈步进屋。镜头停在前景有裂纹的婚照。"
     "不要改变人物身份和衣饰，不添加他人，不出现对话嘴型。"),
    ("doll-final-bell.jpg", "特写。贴在镜面上的瓷手缓慢滑落，镜中的人偶张开双眼。"
     "画面右侧伸进一只深红色袖口的瓷手，只用食指把黄铜服务铃按到底，随即收回。"
     "对焦从镜中人偶切到实际下压的铃钮。"),
)
TIMELINE = (
    (WORK, 1, 0, 7, "我只想换回一次没说出口的再见。", "n"),
    (NEW, 1, 0, 7, "可以。用你的名字作抵押。", "c"),
    (WORK, 2, 0, 5, "候诊室里，已经坐着另一个我。", "n"),
    (WORK, 3, 1, 6, "她先走了。门却再也没为我打开。", "n"),
    (NEW, 2, 0, 7, "她拿着我的钥匙回了家。连他也没认出我不在。", "n"),
    (NEW, 3, 0, 7, "下一位。想换掉谁？", "c"),
)
TITLE = "人生替换事务所"
VOICE_DIR = NEW.parent / "Vidu配音"
VOICES = {
    "n": "Chinese (Mandarin)_Gentle_Senior",
    "c": "Chinese (Mandarin)_Gentleman",
}


def voice_jobs():
    emotions = ("sad", "calm", "fearful", "fearful", "sad", "calm")
    for i, ((_, _, _, _, line, role), emotion) in enumerate(zip(TIMELINE, emotions, strict=True), 1):
        args = {
            "segments": [{"text": line, "emotion": emotion}],
            "voice_id": VOICES[role],
            "speed": 0.96 if role == "n" else 0.92,
            "subtitle_enable": False,
            "schedule_mode": "normal",
        }
        key = hashlib.sha256(json.dumps(args, sort_keys=True).encode()).hexdigest()[:10]
        yield VOICE_DIR / f"{i:02d}-{key}.mp3", args


def has_audio(path):
    return path.is_file() and path.stat().st_size > 0


def generate_voices(max_credits):
    jobs = [(path, args) for path, args in voice_jobs() if not has_audio(path)]
    if not jobs:
        return
    vidu = load_vidu()
    client = vidu.Vidu(vidu.vidu_token())
    vidu.retry_call(client.connect, "连接 Vidu")
    total = 0
    for path, args in jobs:
        if not path.with_suffix(".json").exists():
            result = client.call("quote_speech", args)
            if not result.get("can_submit") or result.get("cost_credits") is None:
                raise SystemExit(f"无法获取可提交的 Vidu 配音报价：{result}")
            total += int(result["cost_credits"])
    print(f"Vidu 新配音报价：{total} 积分", flush=True)
    if total > max_credits:
        raise SystemExit("配音报价超过 --voice-credits 上限，未提交新任务。")

    def generate(path, args):
        client = vidu.Vidu(vidu.vidu_token())
        vidu.retry_call(client.connect, "连接 Vidu")
        receipt = path.with_suffix(".json")
        if not receipt.exists():
            with receipt.open("x", encoding="utf-8") as file:
                json.dump({"id": None}, file)
            try:
                task = client.call("text_to_speech", args)
            except vidu.ViduError as exc:
                if 400 <= exc.status < 500 and not exc.retryable:
                    receipt.unlink()
                raise
            receipt.write_text(json.dumps({"id": task["id"]}), encoding="utf-8")
        task_id = json.loads(receipt.read_text())["id"]
        if not task_id:
            raise SystemExit(f"{path.stem} 提交结果未知，请先核对 Vidu 任务记录。")
        print(f"配音 {path.stem} 任务：{task_id}", flush=True)
        uri = vidu.retry_call(lambda: vidu.wait_task(client, task_id), f"查询配音 {task_id}")
        vidu.download_video(uri, path)

    VOICE_DIR.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        for future in [pool.submit(generate, path, args) for path, args in jobs]:
            future.result()


def assemble():
    paths = [folder / f"{number:02d}.mp4" for folder, number, *_ in TIMELINE]
    missing = [str(path) for path in paths if not path.is_file() or not path.stat().st_size]
    if missing:
        raise SystemExit("缺少动作素材：\n" + "\n".join(missing))
    voices = [path for path, _ in voice_jobs()]
    if not all(has_audio(path) for path in voices):
        raise SystemExit("配音素材不完整，请先用 --voice-credits 生成 Vidu 配音。")
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        clips = []
        scale = ("scale=1080:1920:force_original_aspect_ratio=increase,"
                 "crop=1080:1920,fps=24,setsar=1")
        for i, (path, (_, _, start, length, line, role)) in enumerate(zip(paths, TIMELINE)):
            badge = temp / "subtitle.png"
            lettering(TITLE, "#e7b69a", line).save(badge)
            voice = voices[i]
            duration = float(subprocess.check_output(
                ["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                 "stream=duration", "-of", "csv=p=0", str(voice)], text=True
            ).strip())
            clip = temp / f"{i}.mkv"
            delay = 4250 if i == len(TIMELINE) - 1 else (450 if role == "n" else 1150)
            # 给句尾留余量，优先把台词提前；仅在整镜容不下时微调语速。
            delay = min(delay, max(150, int((length - duration - 0.2) * 1000)))
            tempo = max(1.0, duration / (length - delay / 1000 - 0.2))
            print(f"镜头 {i + 1}：配音 {duration:.2f} 秒，入点 {delay / 1000:.2f} 秒，"
                  f"合成语速 {tempo:.3f}x", flush=True)
            ffmpeg("-ss", start, "-i", path, "-i", badge, "-i", voice,
                   "-filter_complex_threads", 1, "-filter_complex",
                   f"[0:v]{scale}[pic];[pic][1:v]overlay=enable='gte(t,{delay / 1000})'[v];"
                   f"[2:a]atempo={tempo:.6f},aformat=sample_rates=48000:channel_layouts=mono,"
                   f"adelay={delay},apad[a]",
                   "-map", "[v]", "-map", "[a]", "-t", length,
                   "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast",
                   "-threads", 4, "-c:a", "pcm_s16le", clip)
            clips.append(clip)
        title = temp / "title.png"
        lettering(TITLE, "#e7b69a").save(title)
        end = temp / "end.mkv"
        ffmpeg("-f", "lavfi", "-i", "color=c=0x100d0f:s=1080x1920:r=24", "-i", title,
               "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
               "-filter_complex", "overlay", "-map", "2:a", "-t", 2, "-c:v", "libx264",
               "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", end)
        clips.append(end)
        listing = temp / "shots.txt"
        listing.write_text("".join(f"file '{clip.name}'\n" for clip in clips))
        score = temp / "score.wav"
        soundtrack(score, 2 + sum(shot[3] for shot in TIMELINE), (33, 40, 46, 49))
        out = NEW.parent / "故事版预告_Vidu配音.mp4"
        partial = out.with_suffix(".part.mp4")
        # 点状声效：印章落下、门锁合拢、服务铃。保留台词在最前面。
        fx = ("0.24*sin(2*PI*90*t)*exp(-25*max(t-8.5,0))*between(t,8.5,8.82)"
              "+0.24*sin(2*PI*130*t)*exp(-29*max(t-23.8,0))*between(t,23.8,24.1)"
              "+0.30*sin(2*PI*1420*t)*exp(-6*max(t-36.2,0))*between(t,36.2,37.1)")
        ffmpeg("-f", "concat", "-safe", 1, "-i", listing, "-i", score, "-f", "lavfi",
               "-i", f"aevalsrc='{fx}':s=48000:d=41", "-filter_complex",
               "[0:a]volume=1.2[voice];[1:a]volume=0.32[music];"
               "[voice][music][2:a]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.88[a]",
               "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac",
               "-b:a", "160k", "-movflags", "+faststart", partial)
        partial.replace(out)
        print(out, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--max-credits", type=int)
    mode.add_argument("--voice-credits", type=int, help="仅生成缺少的配音并合成，参数为配音积分上限")
    mode.add_argument("--assemble", action="store_true", help="用已下载的镜头和 Vidu 配音离线合成")
    args = parser.parse_args()
    if args.voice_credits is not None:
        generate_voices(args.voice_credits)
        assemble()
        return
    if not args.assemble:
        vidu = load_vidu()
        client = vidu.Vidu(vidu.vidu_token())
        vidu.retry_call(client.connect, "连接 Vidu")
        ids = range(1, len(SHOTS) + 1)
        costs = [
            0 if (NEW / f"{i:02d}.json").exists() or (NEW / f"{i:02d}.mp4").is_file()
            else quote(client, request_args(prompt))
            for i, (_, prompt) in zip(ids, SHOTS)
        ]
        print(f"新任务报价：{sum(costs)} 积分", flush=True)
        if args.max_credits is None:
            return
        if sum(costs) > args.max_credits:
            parser.exit(1, "报价超过积分上限，未提交生成。\n")
        NEW.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(max_workers=3) as pool:
            futures = [pool.submit(generate_shot, vidu, i, shot, cost, NEW)
                       for i, shot, cost in zip(ids, SHOTS, costs)]
            for future in futures:
                future.result()
        if not all(has_audio(path) for path, _ in voice_jobs()):
            print("镜头已就绪；用 --voice-credits 生成 Vidu 配音并合成。")
            return
    assemble()


if __name__ == "__main__":
    main()
