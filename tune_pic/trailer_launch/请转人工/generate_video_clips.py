#!/usr/bin/env python3
"""《请转人工》Vidu Q4 多图参考生视频脚本（结合角色三视图与帝王级场景空镜）。"""

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TRAILER_DIR = ROOT.parent
sys.path.insert(0, str(TRAILER_DIR.parent))

from generate_fairy_video import load_vidu  # noqa: E402

CHAR_DIR = ROOT / "角色图"
SCENE_DIR = ROOT / "场景图"
OUT_DIR = ROOT / "视频分镜"

MODEL_VERSION = "3.4"  # Vidu Q4
DURATION = 7
RESOLUTION = "1080p"
ASPECT_RATIO = "16:9"
MOVEMENT = "large"

STYLE_SUFFIX = (
    "保持参考图中高定成人比例瓷娃娃的精致瓷白釉面肌肤、可见球形手腕关节、玻璃眼珠与洛可可华丽服饰，"
    "严格保持角色长相、发型、服装与帝王级巴洛克歌剧院场景高度一致。"
    "电影级35mm实拍质感，人物动作流畅自然富有戏剧张力。无文字、无字幕、无水印、无口型台词。"
)

SHOTS = [
    {
        "id": "01_公开处刑",
        "images": [
            SCENE_DIR / "S01_金色盛典主舞台.jpg",
            CHAR_DIR / "02_老板_CEO_角色三视图.jpg",
            CHAR_DIR / "01_周宁_客服主管_角色三视图.jpg",
            CHAR_DIR / "03_数字周宁_AI替身_角色三视图.jpg",
        ],
        "prompt": (
            "宏伟金碧辉煌的巴洛克帝国歌剧院主舞台上，后方雕花巨幕中浮现出泛着暖金光纹、保持礼貌微笑的香槟金礼服瓷偶（数字周宁）。"
            "舞台中央，穿酒红金绣燕尾礼服、戴单片眼镜的银灰卷发男瓷偶老板高举水晶香槟杯，傲慢大笑并朝台下张手致意；"
            "随后他转身俯视身旁穿烟粉丝绒蕾丝礼服的蜜金盘发女瓷偶周宁，轻蔑地将一封金边信封直接拍进她手里，并伸手指向舞台一侧。"
            "周宁双手稳稳接住信封，神情冷静疏离，没有低头，只是缓缓抬眸冷冷回望老板。"
            "镜头从帝王歌剧院宏大全景平滑推进至舞台两人中近景，水晶吊灯与镜面大理石地板流光溢彩。"
        ),
    },
    {
        "id": "02_红光社死",
        "images": [
            SCENE_DIR / "S03_红光警报失控舞台.jpg",
            CHAR_DIR / "02_老板_CEO_角色三视图.jpg",
            CHAR_DIR / "04_剧场安保_角色三视图.jpg",
        ],
        "prompt": (
            "原本金碧辉煌的帝国歌剧院主舞台骤然熄灯陷入猩红警报，后方巨幕爆出剧烈闪烁的血红色锁定圆环，仅剩一束惨白追光直打舞台中央。"
            "聚光灯下，穿酒红金绣礼服、戴单片眼镜的男瓷偶老板瞬间面色惨白、瞳孔放大，手一抖将水晶香槟杯摔落在地，"
            "他惊恐地指着身后红光巨幕歇斯底里咆哮后退。"
            "下一秒，两名高大冷酷、穿深棕金绣肩章制服的男瓷偶安保从两侧大步疾步冲上舞台，毫不留情地左右一把架住老板的双臂将他往外拖行，"
            "老板剧烈挣扎、疯狂回头朝巨幕伸手嘶吼。镜头带轻微手持紧迫感快速推进，镜面大理石地板倒映剧烈闪烁的红光。"
        ),
    },
]


def upload_all(vidu, client, paths: list[Path], cache: dict[Path, str]) -> list[str]:
    uris = []
    for path in paths:
        if path not in cache:
            print(f"上传参考图：{path.name}", flush=True)
            cache[path] = vidu.upload_image(client, path)
        uris.append(cache[path])
    return uris


def build_args(uris: list[str], prompt: str) -> dict:
    return {
        "type": "character2video",
        "model_version": MODEL_VERSION,
        "text": f"{prompt}{STYLE_SUFFIX}",
        "images": uris,
        "duration": DURATION,
        "resolution": RESOLUTION,
        "aspect_ratio": ASPECT_RATIO,
        "movement_amplitude": MOVEMENT,
        "with_audio": False,
        "schedule_mode": "normal",
    }


def run_shot(vidu, shot: dict, uris: list[str], dry_run: bool) -> Path | None:
    out = OUT_DIR / f"{shot['id']}.mp4"
    receipt = out.with_suffix(".json")
    if out.is_file() and out.stat().st_size > 0:
        print(f"已存在，跳过：{out.name}", flush=True)
        return out

    client = vidu.Vidu(vidu.vidu_token())
    vidu.retry_call(client.connect, f"连接 Vidu ({shot['id']})")

    if receipt.exists():
        task_id = json.loads(receipt.read_text(encoding="utf-8")).get("id")
        if not task_id:
            raise SystemExit(f"{shot['id']} 提交结果未知，请先检查 Vidu 任务历史。")
        print(f"恢复已有任务 {shot['id']}：{task_id}", flush=True)
    else:
        args = build_args(uris, shot["prompt"])
        quote = client.call("quote_generation", args)
        if not quote.get("can_submit") or quote.get("cost_credits") is None:
            raise SystemExit(f"{shot['id']} 报价不可提交：{quote}")
        cost = int(quote["cost_credits"])
        print(f"{shot['id']} 报价：{cost} 积分", flush=True)
        if dry_run:
            return None
        receipt.write_text('{"id": null}', encoding="utf-8")
        try:
            task = client.call("generate", args)
        except vidu.ViduError as exc:
            if not exc.retryable and (400 <= exc.status < 500 or exc.code == "AuditSubmitIllegal"):
                receipt.unlink(missing_ok=True)
            raise
        task_id = task["id"]
        receipt.write_text(json.dumps({"id": task_id}, ensure_ascii=False), encoding="utf-8")
        print(f"已提交 {shot['id']}，任务 ID：{task_id}", flush=True)

    uri = vidu.retry_call(lambda: vidu.wait_task(client, task_id), f"查询任务 {task_id}")
    vidu.download_video(uri, out)
    print(f"已完成下载：{out}", flush=True)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="仅上传并询价，不提交生成")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    vidu = load_vidu()
    client = vidu.Vidu(vidu.vidu_token())
    vidu.retry_call(client.connect, "连接 Vidu")

    cache: dict[Path, str] = {}
    shot_uris = [upload_all(vidu, client, shot["images"], cache) for shot in SHOTS]

    if args.dry_run:
        for shot, uris in zip(SHOTS, shot_uris, strict=True):
            run_shot(vidu, shot, uris, dry_run=True)
        return

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(run_shot, vidu, shot, uris, False)
            for shot, uris in zip(SHOTS, shot_uris, strict=True)
        ]
        for future in futures:
            future.result()


if __name__ == "__main__":
    main()
