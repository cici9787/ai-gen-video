"""每个视频项目的文件都放在 output/<人物>/。"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def project_dir(title: str) -> Path:
    return ROOT / "output" / title


def story_file(title: str) -> Path:
    return project_dir(title) / "文案.json"


def paint_file(title: str) -> Path:
    return project_dir(title) / "绘画提示词.json"


def character_file(title: str) -> Path:
    return project_dir(title) / "角色参考图.png"


def character_prompt_file(title: str) -> Path:
    return project_dir(title) / "角色参考提示词.txt"


def motion_file(title: str) -> Path:
    return project_dir(title) / "动态描述词.json"


def caption_file(title: str) -> Path:
    return project_dir(title) / "字幕文案.json"


def final_video(title: str) -> Path:
    return project_dir(title) / "完整视频.mp4"
