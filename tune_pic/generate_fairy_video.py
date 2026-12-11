#!/usr/bin/env python3
"""用《三仙女飞舞》参考图调用 Vidu 生成一段无台词视频。

用法:
  export VIDU_TOKEN=...
  python tune_pic/generate_fairy_video.py
"""

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
IMAGE = HERE / "output" / "三仙女飞舞.png"
OUTPUT = HERE / "output" / "三仙女飞舞.mp4"
DURATION = 8

PROMPT = """
0到2秒：镜头从云海缓慢前推。淡粉珠光仙女向左侧身，广袖先展开；浅杏金仙女抬臂上升；雾蓝淡紫仙女低头，指尖轻点云朵。三套浅色必须保持不同，不要变成同一种白衣。
2到5秒：三人绕成一个缓慢的圆，飘带在身前交叉又分开，花瓣跟着气流旋转。动作有高低变化，但脸、发饰和衣服颜色保持稳定。
5到8秒：三人一起缓缓升向珍珠穹顶，淡粉仙女回望镜头，另外两人的袖摆在月光里落下。瀑布持续下落，宫殿、满月和桥保持原样。
全程只有这三位成年仙女，不新增人物。无台词、口型、旁白或字幕。
""".strip()


def load_vidu():
    path = ROOT / "vidu" / "6_generate_videos.py"
    spec = importlib.util.spec_from_file_location("vidu_videos", path)
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    spec.loader.exec_module(module)
    return module


def main() -> None:
    if not IMAGE.exists():
        raise SystemExit(f"参考图不存在：{IMAGE}")
    vidu = load_vidu()
    client = vidu.Vidu(vidu.vidu_token())
    vidu.retry_call(client.connect, "连接 Vidu")

    print(f"上传参考图：{IMAGE.name}")
    image_uri = vidu.upload_image(client, IMAGE)
    args = {
        "type": "character2video",
        "model_version": vidu.MODEL_VERSION,
        "text": PROMPT,
        "images": [image_uri],
        "duration": DURATION,
        "resolution": vidu.RESOLUTION,
        "aspect_ratio": "9:16",
        "movement_amplitude": "medium",
        "with_audio": False,
        "schedule_mode": "normal",
    }
    quote = client.call("quote_generation", args)
    if quote.get("can_submit") is False:
        raise SystemExit(f"报价不允许提交：{quote}")
    print(f"预计消耗 {quote.get('cost_credits')} 积分")
    task = client.call("generate", args)
    print(f"任务已提交：{task['id']}")
    vidu.download_video(vidu.wait_task(client, task["id"]), OUTPUT)
    print(f"已写入 {OUTPUT}")


if __name__ == "__main__":
    main()
