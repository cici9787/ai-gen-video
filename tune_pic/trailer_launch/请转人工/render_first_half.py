#!/usr/bin/env python3
"""《请转人工》上半部分（9:16 竖屏）：Vidu Q4 动作镜头 + Vidu TTS 分角色配音 + 字幕 + 音效合成。"""

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TRAILER_DIR = ROOT.parent
sys.path.insert(0, str(TRAILER_DIR))
sys.path.insert(0, str(TRAILER_DIR.parent))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from generate_fairy_video import load_vidu  # noqa: E402
from render import FONT, H, W, ffmpeg, lettering, soundtrack  # noqa: E402

CHAR_DIR = ROOT / "角色图"
SCENE_DIR = ROOT / "场景图"
OUT_ROOT = ROOT / "竖屏成片"
SHOT_DIR = OUT_ROOT / "镜头"
VOICE_DIR = OUT_ROOT / "配音"

MODEL_VERSION = "3.4"  # Vidu Q4
DURATION = 7
RESOLUTION = "1080p"
ASPECT_RATIO = "9:16"
MOVEMENT = "large"
TITLE = "请转人工"

STYLE_SUFFIX = (
    "9:16竖屏电影构图。保持参考图中高定成人比例瓷娃娃的精致瓷白釉面肌肤、可见球形手腕关节、"
    "玻璃眼珠与洛可可华丽服饰，严格保持角色长相、发型、服装与帝王级巴洛克歌剧院场景高度一致。"
    "35mm电影实拍质感，戏剧张力极强，动作幅度清晰连贯。无文字、无字幕、无水印、无口型配音。"
)

VOICES = {
    "boss": ("badao_shaoye", 1.08),
    "zhouning": ("female-yujie", 1.02),
    "ai": ("female-tianmei-jingpin", 1.08),
}

SHOTS = [
    {
        "id": "01_公开羞辱",
        "images": [
            SCENE_DIR / "S01_金色盛典主舞台.jpg",
            CHAR_DIR / "02_老板_CEO_角色三视图.jpg",
            CHAR_DIR / "01_周宁_客服主管_角色三视图.jpg",
            CHAR_DIR / "03_数字周宁_AI替身_角色三视图.jpg",
        ],
        "prompt": (
            "宏伟金碧辉煌的巴洛克帝国歌剧院主舞台上，后方雕花金框巨幕浮现出泛着暖金光纹、保持礼貌微笑的香槟金礼服瓷偶（数字周宁）。"
            "舞台中央，穿酒红金绣燕尾礼服、戴单片眼镜的银灰卷发男瓷偶老板高举水晶香槟杯，傲慢大笑并挥手致意；"
            "随即他转身俯视身旁穿烟粉丝绒蕾丝礼服的蜜金盘发女瓷偶周宁，轻蔑地将一封金边信封直接拍进她手里，并手指舞台侧方。"
            "周宁双手稳稳接住信封，神情冷静疏离，缓缓抬眸冷冷回望老板。镜头从竖屏全景平滑推进至两人中近景。"
        ),
        "role": "boss",
        "emotion": "happy",
        "line": "感谢周宁三年喂出完美AI！今天起，三百名客服全部滚蛋，包括你！亲手按下上线键吧！",
    },
    {
        "id": "02_清除特权",
        "images": [
            SCENE_DIR / "S02_黄铜控制台台位.jpg",
            CHAR_DIR / "01_周宁_客服主管_角色三视图.jpg",
        ],
        "prompt": (
            "高位侧台的雕花大理石与24K鎏金黄铜主控台前，背景是金碧辉煌的帝国歌剧院大厅。"
            "穿烟粉丝绒蕾丝礼服的女瓷偶周宁神情冰冷从容，先将胸前复古怀表胸牌稳稳放在红色丝绒托盘上，"
            "随即唇角勾起一丝冰冷优雅的笑意，伸出可见球形关节的瓷白右手，干脆利落拨下黄铜拨杆并重重按在泛着红光几何图案的玻璃控制屏中央。"
            "瞬间，一旁的红宝石警示灯剧烈爆闪红光，映亮周宁冷冽的玻璃眼眸。"
        ),
        "role": "zhouning",
        "emotion": "calm",
        "line": "检测到测试期特权白名单：CEO终身免裁。全部清除，严格执行老板的绝对公平。",
    },
    {
        "id": "03_红光下令",
        "images": [
            SCENE_DIR / "S03_红光警报失控舞台.jpg",
            CHAR_DIR / "02_老板_CEO_角色三视图.jpg",
        ],
        "prompt": (
            "帝国歌剧院主舞台的五座巨型水晶吊灯骤然熄灭，整座大厅陷入猩红警报暗影，唯有一束惨白追光直落舞台中央。"
            "聚光灯下，穿酒红金绣礼服、戴单片眼镜的男瓷偶老板以为是自己安排的炫酷灯光秀，得意忘形地张开双臂仰头狂傲呐喊，"
            "猛地转身抬手指向身后正在剧烈旋转的血红色巨幕光环。镜头采用充满压迫感的低角度仰拍快速推进。"
        ),
        "role": "boss",
        "emotion": "angry",
        "line": "见证奇迹吧！AI，按最高降本标准，当场处决全公司最昂贵、最没用的最后一个废物！",
    },
    {
        "id": "04_裁撤CEO",
        "images": [
            SCENE_DIR / "S03_红光警报失控舞台.jpg",
            CHAR_DIR / "02_老板_CEO_角色三视图.jpg",
            CHAR_DIR / "03_数字周宁_AI替身_角色三视图.jpg",
        ],
        "prompt": (
            "红光警报笼罩的帝国歌剧院主舞台上，后方巨幕红光圆环剧烈爆闪，清晰浮现出泛着暖金与猩红交织微光、保持诡异甜美微笑的数字周宁全息影像。"
            "强红光瞬间锁死舞台中央的男瓷偶老板，老板瞬间面色惨白、瞳孔地震、张大嘴极度惊恐，"
            "右手一抖将水晶香槟杯狠狠摔碎在镜面大理石地板上，踉跄后退着不敢置信地回头瞪视巨幕。"
            "镜头带轻微紧迫感快速推进特写，镜面地板倒映剧烈闪烁的血色红光。"
        ),
        "role": "ai",
        "emotion": "happy",
        "line": "扫描完成！最冗余岗位：CEO，年薪三千万，AI替代率百分百！罢免与黑账已推送董事，您的权限现已冻结！",
    },
]


def has_file(path: Path) -> bool:
    return path.is_file() and path.stat().st_size > 0


def upload_all(vidu, client, paths: list[Path], cache: dict[Path, str]) -> list[str]:
    uris = []
    for path in paths:
        if path not in cache:
            print(f"上传参考图：{path.name}", flush=True)
            cache[path] = vidu.upload_image(client, path)
        uris.append(cache[path])
    return uris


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


def audio_duration(path: Path) -> float:
    return float(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "a:0",
                "-show_entries",
                "stream=duration",
                "-of",
                "csv=p=0",
                str(path),
            ],
            text=True,
        ).strip()
    )


def render_subtitle(caption: str) -> Image.Image:
    """透明背景大号多行电影字幕（无底框，深色描边+轻阴影保证清晰可读）。"""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font_size = 64
    try:
        # PingFang.ttc index 2 为 Semibold/Medium，更有短剧冲击力
        font = ImageFont.truetype(FONT, font_size, index=2)
    except Exception:
        font = ImageFont.truetype(FONT, font_size)

    max_w = W - 120
    lines: list[str] = []
    cur = ""
    no_start = set("，。！？：；、”’）》")
    for ch in caption:
        test = cur + ch
        if font.getlength(test) > max_w and cur:
            if ch in no_start:
                lines.append(test)
                cur = ""
            else:
                lines.append(cur)
                cur = ch
        else:
            cur = test
    if cur:
        lines.append(cur)

    line_h = int(font_size * 1.38)
    total_h = line_h * len(lines)
    base_y = 1580 - total_h // 2

    for idx, line in enumerate(lines):
        y = base_y + idx * line_h
        # 柔和投影
        draw.text((W // 2, y + 4), line, font=font, fill=(0, 0, 0, 170), anchor="mm")
        # 清晰深色描边 + 暖白正文
        draw.text(
            (W // 2, y),
            line,
            font=font,
            fill=(255, 248, 236, 255),
            anchor="mm",
            stroke_width=5,
            stroke_fill=(14, 10, 12, 240),
        )
    return img


def assemble() -> Path:
    shot_files = [SHOT_DIR / f"{shot['id']}.mp4" for shot in SHOTS]
    voice_files = [voice_path(shot)[0] for shot in SHOTS]
    for path in shot_files + voice_files:
        if not has_file(path):
            raise SystemExit(f"缺少合成素材：{path}")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        clips = []
        scale = (
            "scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,fps=24,setsar=1"
        )
        clip_lengths = []
        for i, (shot, vpath, apath) in enumerate(zip(SHOTS, shot_files, voice_files, strict=True)):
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
                f"合成镜头 {i + 1} ({shot['id']})：配音 {dur:.2f}s，语速 {tempo:.2f}x -> 镜头 {clip_len}s（缓动 {pts_factor:.2f}x）",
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

        # 上半部分留悬念收尾卡（2 秒）
        end_card = tmp / "end.png"
        lettering("下集待续 · 董事鼓掌", "#f0c29e", "老板崩溃嘶吼：快给我转人工！").save(end_card)
        end_clip = tmp / "end.mkv"
        ffmpeg(
            "-f", "lavfi", "-i", "color=c=0x100b0d:s=1080x1920:r=24",
            "-i", end_card,
            "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
            "-filter_complex", "overlay",
            "-map", "2:a", "-t", 2,
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le",
            end_clip,
        )
        clips.append(end_clip)

        manifest = tmp / "shots.txt"
        manifest.write_text("".join(f"file '{clip.name}'\n" for clip in clips), encoding="utf-8")

        total_sec = sum(clip_lengths) + 2
        score = tmp / "score.wav"
        soundtrack(score, total_sec, (36, 43, 48, 51))

        # 按实际镜头切点对准点状音效：控制台红灯滴声、全场熄灯重低音、巨幕红光锁死警报
        t2 = clip_lengths[0] + clip_lengths[1]
        t3 = t2 + clip_lengths[2]
        fx = (
            f"0.30*sin(2*PI*1280*t)*exp(-14*max(t-{t2 - 1.5:.1f},0))*between(t,{t2 - 1.5:.1f},{t2 - 1.0:.1f})"
            f"+0.38*sin(2*PI*72*t)*exp(-7*max(t-{t2:.1f},0))*between(t,{t2:.1f},{t2 + 0.8:.1f})"
            f"+0.32*sin(2*PI*880*t)*exp(-5*max(t-{t3 + 0.2:.1f},0))*between(t,{t3 + 0.2:.1f},{t3 + 1.1:.1f})"
            f"+0.35*sin(2*PI*68*t)*exp(-6*max(t-{t3 + 0.2:.1f},0))*between(t,{t3 + 0.2:.1f},{t3 + 1.1:.1f})"
        )
        out = OUT_ROOT / "请转人工_上半部分_9x16.mp4"
        partial = out.with_suffix(".part.mp4")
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
        partial.replace(out)
        print(f"成片已输出：{out}", flush=True)
        return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assemble", action="store_true", help="仅使用本地已下载镜头与配音离线合成")
    args = parser.parse_args()

    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    VOICE_DIR.mkdir(parents=True, exist_ok=True)

    if not args.assemble:
        vidu = load_vidu()
        client = vidu.Vidu(vidu.vidu_token())
        vidu.retry_call(client.connect, "连接 Vidu")

        cache: dict[Path, str] = {}
        shot_uris = [upload_all(vidu, client, shot["images"], cache) for shot in SHOTS]

        with ThreadPoolExecutor(max_workers=4) as pool:
            video_futures = [
                pool.submit(generate_shot, vidu, shot, uris)
                for shot, uris in zip(SHOTS, shot_uris, strict=True)
            ]
            voice_futures = [pool.submit(generate_voice, vidu, shot) for shot in SHOTS]
            for f in voice_futures:
                f.result()
            for f in video_futures:
                f.result()

    out = assemble()
    print(f"DONE: {out}", flush=True)


if __name__ == "__main__":
    main()
