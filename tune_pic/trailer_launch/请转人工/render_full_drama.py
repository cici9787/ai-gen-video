#!/usr/bin/env python3
"""《请转人工》下半部分生成 + 全 8 镜 9:16 竖屏完整版合成（复用上半部分已生成素材）。"""

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
TRAILER_DIR = ROOT.parent
sys.path.insert(0, str(TRAILER_DIR))
sys.path.insert(0, str(TRAILER_DIR.parent))

from generate_fairy_video import load_vidu  # noqa: E402
from render import FONT, H, W, ffmpeg, soundtrack  # noqa: E402
from render_first_half import (  # noqa: E402
    ASPECT_RATIO,
    CHAR_DIR,
    DURATION,
    MODEL_VERSION,
    MOVEMENT,
    OUT_ROOT,
    RESOLUTION,
    SCENE_DIR,
    SHOT_DIR,
    SHOTS as FIRST_HALF_SHOTS,
    STYLE_SUFFIX,
    TITLE,
    VOICE_DIR,
    VOICES as BASE_VOICES,
    audio_duration,
    has_file,
    render_subtitle,
    upload_all,
)

VOICES = {
    **BASE_VOICES,
    "board": ("Chinese (Mandarin)_Reliable_Executive", 1.05),
}

SECOND_HALF_SHOTS = [
    {
        "id": "05_董事鼓掌",
        "images": [
            SCENE_DIR / "S04_前排董事丝绒席位.jpg",
            CHAR_DIR / "05_董事代表_角色三视图.jpg",
        ],
        "prompt": (
            "金碧辉煌的帝国歌剧院前排红毯两侧的墨绿与酒红金雕丝绒宝座上，"
            "穿墨绿金绣礼服、戴金框圆眼镜的银发男瓷偶董事代表与身旁几位身着华服的贵族瓷偶董事仰望舞台方向，"
            "彼此意味深长地对视一眼后露出极度满意的大笑，随即齐刷刷站起身来举起瓷白双手热烈鼓掌欢呼。"
            "镜头从红毯前排中景平滑推进至银发董事代表鼓掌大笑的近景，水晶吊灯与满厅金光流光溢彩。"
        ),
        "role": "board",
        "emotion": "happy",
        "line": "裁撤CEO，立省三千四百万！这才是真正的降本增效，我们全票通过！",
    },
    {
        "id": "06_老板崩溃",
        "images": [
            SCENE_DIR / "S03_红光警报失控舞台.jpg",
            CHAR_DIR / "02_老板_CEO_角色三视图.jpg",
            CHAR_DIR / "04_剧场安保_角色三视图.jpg",
        ],
        "prompt": (
            "猩红警报红光闪烁的帝国歌剧院主舞台上，两名高大冷酷、穿深棕金绣肩章制服的男瓷偶安保大步冲上舞台中央，"
            "毫不留情地左右架住穿酒红金绣礼服、戴单片眼镜的男瓷偶老板双臂将其往外拖行。"
            "老板面色惨白、眼镜歪斜、双腿发软，死死扒住话筒架剧烈挣扎，惊恐绝望地回头对着后方红光巨幕嘶吼求救。"
            "镜头带轻微手持紧迫感快速推进跟拍，镜面大理石地板倒映剧烈闪烁的猩红光芒。"
        ),
        "role": "boss",
        "emotion": "fearful",
        "line": "别拉我！我是老板！系统出错了！快给我转人工！我要找人工！！",
    },
    {
        "id": "07_AI回旋镖",
        "images": [
            SCENE_DIR / "S03_红光警报失控舞台.jpg",
            CHAR_DIR / "03_数字周宁_AI替身_角色三视图.jpg",
        ],
        "prompt": (
            "9:16竖屏近景特写。帝国歌剧院后方雕花金框巨幕骤然充满画面，"
            "巨幕中泛着暖金光丝纹路的香槟金礼服女瓷偶（数字周宁）微微倾身凑近屏幕，"
            "瓷白面庞与琥珀玻璃眼珠保持着标准到令人毛骨悚然的礼貌甜美微笑，"
            "优雅抬起可见球形关节的瓷白右手做出礼貌请离场的手势，周围金色光尘缓缓飘散。镜头缓慢前推压迫感极强。"
        ),
        "role": "ai",
        "emotion": "happy",
        "line": "抱歉，三百名人工坐席已被您亲手取消。被算法淘汰是您的荣幸，请您立刻离场。",
    },
    {
        "id": "08_逆光离场",
        "images": [
            SCENE_DIR / "S05_金色剧场逆光长廊大门.jpg",
            CHAR_DIR / "01_周宁_客服主管_角色三视图.jpg",
            CHAR_DIR / "02_老板_CEO_角色三视图.jpg",
            CHAR_DIR / "04_剧场安保_角色三视图.jpg",
        ],
        "prompt": (
            "凡尔赛镜厅般宏伟的金色帝国歌剧院出口长廊，二十米高的鎏金双开门大开，漫天耀眼暖白阳光倾泻在镜面大理石地板上。"
            "中远景左侧，两名冷酷瓷偶安保正架着狼狈挣扎的酒红礼服男瓷偶老板往走廊深处拖走；"
            "前景中，穿烟粉丝绒礼服的女瓷偶周宁迎着璀璨逆光昂首大步走向光明大门，连眼皮都没抬，"
            "修长瓷白指尖轻轻一弹，将一架金边信纸折成的纸飞机优雅抛向后方飘落，自己从容大步走入耀眼阳光之中。"
            "镜头平稳低角度跟拍，金色阳光与光斑极具史诗电影爽感。"
        ),
        "role": "zhouning",
        "emotion": "calm",
        "line": "当你亲手清掉最后一个人工，别指望算法对你讲人情。",
    },
]


def voice_path(shot: dict) -> tuple[Path, dict]:
    voice_id, speed = VOICES[shot["role"]]
    args = {
        "segments": [{"text": shot["line"], "emotion": shot["emotion"]}],
        "voice_id": voice_id,
        "speed": speed,
        "subtitle_enable": False,
        "schedule_mode": "normal",
    }
    key = hashlib.sha256(json.dumps(args, sort_keys=True).encode()).hexdigest()[:10]
    return VOICE_DIR / f"{shot['id']}-{key}.mp3", args


def generate_shot(vidu, shot: dict, uris: list[str]) -> Path:
    out = SHOT_DIR / f"{shot['id']}.mp4"
    receipt = out.with_suffix(".json")
    if has_file(out):
        print(f"已有镜头，跳过：{out.name}", flush=True)
        return out

    client = vidu.Vidu(vidu.vidu_token())
    vidu.retry_call(client.connect, f"连接 Vidu ({shot['id']})")

    if receipt.exists():
        task_id = json.loads(receipt.read_text(encoding="utf-8")).get("id")
        if not task_id:
            raise SystemExit(f"{shot['id']} 提交状态未知，请先检查 Vidu 任务历史。")
        print(f"恢复视频任务 {shot['id']}：{task_id}", flush=True)
    else:
        args = {
            "type": "character2video",
            "model_version": MODEL_VERSION,
            "text": f"{shot['prompt']}{STYLE_SUFFIX}",
            "images": uris,
            "duration": DURATION,
            "resolution": RESOLUTION,
            "aspect_ratio": ASPECT_RATIO,
            "movement_amplitude": MOVEMENT,
            "with_audio": False,
            "schedule_mode": "normal",
        }
        quote = client.call("quote_generation", args)
        if not quote.get("can_submit") or quote.get("cost_credits") is None:
            raise SystemExit(f"{shot['id']} 视频报价不可提交：{quote}")
        print(f"视频 {shot['id']} 报价：{quote['cost_credits']} 积分", flush=True)
        receipt.write_text('{"id": null}', encoding="utf-8")
        try:
            task = client.call("generate", args)
        except vidu.ViduError as exc:
            if not exc.retryable and (400 <= exc.status < 500 or exc.code == "AuditSubmitIllegal"):
                receipt.unlink(missing_ok=True)
            raise
        task_id = task["id"]
        receipt.write_text(json.dumps({"id": task_id}, ensure_ascii=False), encoding="utf-8")
        print(f"已提交视频 {shot['id']}：{task_id}", flush=True)

    uri = vidu.retry_call(lambda: vidu.wait_task(client, task_id), f"查询视频 {task_id}")
    vidu.download_video(uri, out)
    print(f"已下载视频：{out.name}", flush=True)
    return out


def generate_voice(vidu, shot: dict) -> Path:
    out, args = voice_path(shot)
    receipt = out.with_suffix(".json")
    if has_file(out):
        print(f"已有配音，跳过：{out.name}", flush=True)
        return out

    client = vidu.Vidu(vidu.vidu_token())
    vidu.retry_call(client.connect, f"连接 Vidu 配音 ({shot['id']})")

    if receipt.exists():
        task_id = json.loads(receipt.read_text(encoding="utf-8")).get("id")
        if not task_id:
            raise SystemExit(f"配音 {shot['id']} 提交状态未知。")
    else:
        quote = client.call("quote_speech", args)
        if not quote.get("can_submit") or quote.get("cost_credits") is None:
            raise SystemExit(f"配音 {shot['id']} 报价不可提交：{quote}")
        print(f"配音 {shot['id']} 报价：{quote['cost_credits']} 积分", flush=True)
        receipt.write_text('{"id": null}', encoding="utf-8")
        try:
            task = client.call("text_to_speech", args)
        except vidu.ViduError as exc:
            if not exc.retryable and 400 <= exc.status < 500:
                receipt.unlink(missing_ok=True)
            raise
        task_id = task["id"]
        receipt.write_text(json.dumps({"id": task_id}, ensure_ascii=False), encoding="utf-8")
        print(f"已提交配音 {shot['id']}：{task_id}", flush=True)

    uri = vidu.retry_call(lambda: vidu.wait_task(client, task_id), f"查询配音 {task_id}")
    vidu.download_video(uri, out)
    print(f"已下载配音：{out.name}", flush=True)
    return out


def render_end_card() -> Image.Image:
    """片尾大号烫金片名卡。"""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    try:
        title_font = ImageFont.truetype(FONT, 118, index=2)
        sub_font = ImageFont.truetype(FONT, 42, index=2)
    except Exception:
        title_font = ImageFont.truetype(FONT, 118)
        sub_font = ImageFont.truetype(FONT, 42)
    draw.line((W // 2 - 140, 820, W // 2 + 140, 820), fill=(240, 194, 158, 220), width=4)
    draw.text(
        (W // 2, 920),
        f"《{TITLE}》",
        font=title_font,
        fill=(255, 240, 212, 255),
        anchor="mm",
        stroke_width=3,
        stroke_fill=(90, 56, 36, 230),
    )
    draw.text(
        (W // 2, 1055),
        "当你亲手清掉最后一个人工，别指望算法对你讲人情。",
        font=sub_font,
        fill=(240, 194, 158, 255),
        anchor="mm",
    )
    return img


def assemble_sequence(shots: list[dict], out_path: Path, fx_mode: str) -> Path:
    shot_files = [SHOT_DIR / f"{shot['id']}.mp4" for shot in shots]
    voice_files = [voice_path(shot)[0] for shot in shots]
    for path in shot_files + voice_files:
        if not has_file(path):
            raise SystemExit(f"缺少合成素材：{path}")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        clips = []
        clip_lengths = []
        scale = (
            "scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,fps=24,setsar=1"
        )
        for i, (shot, vpath, apath) in enumerate(zip(shots, shot_files, voice_files, strict=True)):
            badge = tmp / f"sub_{i}.png"
            render_subtitle(shot["line"]).save(badge)
            dur = audio_duration(apath)
            delay = 250
            tempo = 1.12 if dur > DURATION - 0.5 else 1.0
            play_dur = dur / tempo
            clip_len = max(DURATION, int(play_dur + delay / 1000 + 0.45 + 0.999))
            pts_factor = clip_len / float(DURATION)
            clip_lengths.append(clip_len)
            print(
                f"[{out_path.stem}] 镜头 {i + 1} ({shot['id']})：配音 {dur:.2f}s -> 镜头 {clip_len}s",
                flush=True,
            )
            clip = tmp / f"{i}.mkv"
            ffmpeg(
                "-i", vpath,
                "-i", badge,
                "-i", apath,
                "-filter_complex_threads", 1,
                "-filter_complex",
                f"[0:v]setpts={pts_factor:.6f}*PTS,{scale}[pic];"
                f"[pic][1:v]overlay=enable='gte(t,{delay / 1000})'[v];"
                f"[2:a]atempo={tempo:.6f},aformat=sample_rates=48000:channel_layouts=mono,"
                f"adelay={delay},apad[a]",
                "-map", "[v]", "-map", "[a]",
                "-t", clip_len,
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast",
                "-threads", 4, "-c:a", "pcm_s16le",
                clip,
            )
            clips.append(clip)

        end_card = tmp / "end.png"
        render_end_card().save(end_card)
        end_clip = tmp / "end.mkv"
        ffmpeg(
            "-f", "lavfi", "-i", "color=c=0x0d090b:s=1080x1920:r=24",
            "-i", end_card,
            "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
            "-filter_complex", "overlay",
            "-map", "2:a", "-t", 3,
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le",
            end_clip,
        )
        clips.append(end_clip)

        manifest = tmp / "shots.txt"
        manifest.write_text("".join(f"file '{clip.name}'\n" for clip in clips), encoding="utf-8")

        total_sec = sum(clip_lengths) + 3
        score = tmp / "score.wav"
        soundtrack(score, total_sec, (36, 43, 48, 51))

        end_hit = sum(clip_lengths)
        if fx_mode == "full":
            t2 = clip_lengths[0] + clip_lengths[1]
            t3 = t2 + clip_lengths[2]
            fx = (
                f"0.30*sin(2*PI*1280*t)*exp(-14*max(t-{t2 - 1.5:.1f},0))*between(t,{t2 - 1.5:.1f},{t2 - 1.0:.1f})"
                f"+0.38*sin(2*PI*72*t)*exp(-7*max(t-{t2:.1f},0))*between(t,{t2:.1f},{t2 + 0.8:.1f})"
                f"+0.32*sin(2*PI*880*t)*exp(-5*max(t-{t3 + 0.2:.1f},0))*between(t,{t3 + 0.2:.1f},{t3 + 1.1:.1f})"
                f"+0.40*sin(2*PI*62*t)*exp(-5*max(t-{end_hit:.1f},0))*between(t,{end_hit:.1f},{end_hit + 1.2:.1f})"
            )
        else:
            fx = f"0.40*sin(2*PI*62*t)*exp(-5*max(t-{end_hit:.1f},0))*between(t,{end_hit:.1f},{end_hit + 1.2:.1f})"

        partial = out_path.with_suffix(".part.mp4")
        ffmpeg(
            "-f", "concat", "-safe", 1, "-i", manifest,
            "-i", score,
            "-f", "lavfi", "-i", f"aevalsrc='{fx}':s=48000:d={total_sec}",
            "-filter_complex",
            "[0:a]volume=1.35[voice];[1:a]volume=0.28[music];"
            "[voice][music][2:a]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.90[a]",
            "-map", "0:v", "-map", "[a]",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
            "-movflags", "+faststart",
            partial,
        )
        partial.replace(out_path)
        print(f"已输出：{out_path}", flush=True)
        return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assemble", action="store_true", help="仅使用本地素材离线合成")
    args = parser.parse_args()

    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    VOICE_DIR.mkdir(parents=True, exist_ok=True)

    if not args.assemble:
        vidu = load_vidu()
        client = vidu.Vidu(vidu.vidu_token())
        vidu.retry_call(client.connect, "连接 Vidu")

        cache: dict[Path, str] = {}
        shot_uris = [upload_all(vidu, client, shot["images"], cache) for shot in SECOND_HALF_SHOTS]

        with ThreadPoolExecutor(max_workers=4) as pool:
            video_futures = [
                pool.submit(generate_shot, vidu, shot, uris)
                for shot, uris in zip(SECOND_HALF_SHOTS, shot_uris, strict=True)
            ]
            voice_futures = [pool.submit(generate_voice, vidu, shot) for shot in SECOND_HALF_SHOTS]
            for f in voice_futures:
                f.result()
            for f in video_futures:
                f.result()

    second_out = assemble_sequence(
        SECOND_HALF_SHOTS,
        OUT_ROOT / "请转人工_下半部分_9x16.mp4",
        fx_mode="second",
    )
    full_out = assemble_sequence(
        FIRST_HALF_SHOTS + SECOND_HALF_SHOTS,
        OUT_ROOT / "请转人工_完整版_9x16.mp4",
        fx_mode="full",
    )
    print(f"DONE_SECOND: {second_out}", flush=True)
    print(f"DONE_FULL: {full_out}", flush=True)


if __name__ == "__main__":
    main()
