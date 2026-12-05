#!/usr/bin/env python3
"""本地版「人生副本」短视频工作流。

输入一个选题，自动生成口播稿、分镜字幕、生图提示词、配音、图片，并用 FFmpeg
合成为带字幕和轻微推拉动效的 9:16 MP4。文本、图片、TTS 均为 OpenAI 兼容接口。
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import time
from math import ceil
from pathlib import Path
from typing import Any

from openai import OpenAI


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BASE_URL = "https://model.in.zhihu.com/v1/"
SCRIPT_PIPELINE_VERSION = 4
PUBLISH_PIPELINE_VERSION = 1
STYLE = """写实电影感梦核，9:16竖屏。当代中国城市生活场景，真实东亚成年人；人物比例服从职业身份，模特须长腿纤细挺拔；细腻材质、柔焦体积光与轻薄雾气，暖金和蓝紫色调，克制的情绪化构图。无文字、字幕或 logo。"""
IMAGE_PIPELINE_VERSION = 10
CHARACTER_PIPELINE_VERSION = 3
RENDER_PIPELINE_VERSION = 6
IMAGE_MAX_RETRIES = 3
IMAGE_RETRY_DELAY_SECONDS = 5
TTS_MAX_RETRIES = 3
TTS_RETRY_DELAY_SECONDS = 5
CHAT_MAX_RETRIES = 3
CHAT_RETRY_DELAY_SECONDS = 5
SCRIPT_PROMPT = """你是「人生副本」口播文案导演。根据选题写一篇300到400个中文字符的中文口播稿。内容要比常规短口播更完整、细节更丰富，建议约 60 到 90 秒。
第一句必须为“今天体验的人生副本是{topic}。”开头三秒内立刻抛出最反常、最危险或代价最高的处境，制造一个未解问题；开头三句交代身份、处境和冲突。
先从选题出发，选择最贴切、最有故事张力的主人公：身份、年龄、性别、职业、城市或城乡背景都应服务于该选题，并在不同选题之间自然变化。不要默认或反复使用“年轻女性、互联网运营、裸辞回城市”这类模板；只有当选题确实需要时才使用。人物选择要让后续的收入来源、日常技能、关系压力和代价合理成立。
整篇必须持续提供“预期反转”和“爽感”，不能只在开头或结尾各出现一次。按身份起点、甜头、惯性、关系扩张、代价、失控或反噬、反击兑现、余味推进；在约 300 至 400 字中插入至少 3 段明确的反转或爽点剧情，其中至少 1 段发生在中段，至少 1 段是主角主动解决、反制、赢回利益或获得超出预期的回报。
反转采用“先建立观众预期 → 用具体证据或事件推翻 → 立刻给出后果或新问题”的写法，例如看似占便宜却要付更大代价、看似被拿捏却握有关键证据、看似失败却因此获得机会；爽点必须是可验证的剧情结果，如当场回怼、拿出证据、追回钱、规则反杀、能力碾压、关系地位翻转或意外收益，不能只写“很爽”“解气了”“终于释怀”等情绪结论。每次压迫、吃亏或悬念提出后，尽量在后续一两段内给予一次小兑现，再抬高新的矛盾，形成“受压—翻盘—再升级”的节奏。
每约35到45个中文字符必须出现一次新的信息、意外、选择、代价、爽点或认知反转，且层层升级；所有反转都必须由前文已经交代或可合理补足的具体人物、账单、物件、规则、技能或事件触发，禁止巧合救场、突降身份、无铺垫暴富和为了反转而反转。每个关键段落都写出至少一个可见的生活细节，例如具体时间、地点、动作、物件、金额、聊天记录、账单或人物反应，让画面能直接落地；中段保留至少两个未立即解答的问题，推动继续观看。
结尾给出有余味但不说教的落点，并用一句自然的互动问题邀请评论；可轻量引导点赞或转发，但要融入叙事，不能机械喊口号。口语化、密度高、有画面，不要标题、列表、Markdown、分镜说明、括号注释或鸡汤。只输出正文。"""
PUBLISH_PROMPT = """你是抖音短视频运营文案。根据以下选题与口播稿，生成一份可直接发布的中文文案。
只输出以下三个部分，不要解释：
标题：一句有冲突感或情绪钩子的标题，20到32个中文字符。
文案：100到180个中文字符，提炼故事最有画面的矛盾、代价或余味；自然引导观众评论，不虚构口播中没有的事实，不使用夸张承诺。
话题：6到8个相关话题标签，以空格分隔，每个以 # 开头。

选题：{topic}
口播稿：{script}"""
IMAGE_PROMPT = """你是分镜视觉导演。依据字幕写一个可直接用于文生图的中文单画面提示词，转译抽象概念而不是逐字画字幕。
主角始终是同一个真实中国成年人，位于画面中央或前景，亲自完成本镜头的核心动作。身份外观以图生图参考人物为准，不描述性别、年龄或五官。
先根据“截至当前镜头的剧情”确定主角此时的住所、职业、关系和处境，再写画面；这些状态必须连续。例如已经搬入房车后，日常起居镜头应明确在房车车厢内，直到剧情明确改变住所。
把字幕还原为一个正在发生的真实瞬间：写清主角正在做什么、空间具体在哪里、时间或天气、3 至 5 个能证明剧情的物件或痕迹，以及可见的情绪后果。优先使用故事中已有的具体物品、数字和生活细节；避免“氛围感”“普通房间”这类泛泛描述，也不要编造与剧情无关的场景。
除独处、回忆或强烈孤独的剧情外，必须加入 1 至 3 位与当前事件有关的配角，如顾客、家人、同事、邻居、同行或工作人员；必须写清与主角的可见互动，例如递物、交谈、对视、协作、争执或共同处理事件，不能只把人物放在背景里。让画面有真实的人群与关系张力；主角仍在前景并执行核心动作。固定风格后的正文不超过 300 个中文字符。
提示词必须以以下固定风格开头：
{style}
只输出提示词正文，不要解释。

截至当前镜头的剧情：{story_so_far}
当前为第 {scene_index}/{scene_total} 镜。
字幕：{caption}"""
CHARACTER_PROMPT = """你是影视选角与人物设定导演。根据下面的短视频选题与口播稿，为故事主角写一条可直接用于文生图的中文人物设定图提示词。
主角必须是一个真实的中国成年人；严格依据选题与口播稿中的职业身份来设定外貌和体型，身份特征必须一眼可辨，禁止生成与身份不符的普通路人感。
明确描述性别、年龄段、脸型、五官、肤色、发型、体型比例、气质和日常基础穿着。主角必须具备自然、出众的高颜值：五官精致协调、皮肤与发型干净利落、表情有神、镜头感强；呈现清爽、克制、有吸引力的状态，避免油腻、邋遢、臃肿、猥琐或夸张老相。
【体型必须服务身份】若选题或口播涉及模特、走秀、时装、平面广告，必须写成职业时尚模特身材：身高视觉偏高、肩窄腰细、四肢纤长、腿长明显长于上身、小腿修长、线条干净；站姿挺拔如定妆棚拍。严禁粗腿、短腿、膝粗、小腿肚厚重、梨形下半身、腿短腰长、臃肿大腿或普通休闲照比例。提示词中必须明确写出“全身照、长腿比例、腿部纤长”。
若身份是运动员、舞者、健身教练等，也要按该职业常见身材写，不能写成普通路人体型。不要沿用任何默认人物模板。
画面优先全身设定照，正面或轻微侧身，干净朴素的生活化或棚拍背景，五官清晰，仅单人。这是后续所有分镜的唯一人物参考。
提示词必须以以下固定风格开头：
{style}
只输出提示词正文，不要解释。

选题：{topic}
口播稿：{script}"""
IMAGE_EDIT_PREFIX = """【主角参考】附件人物是本视频唯一主角。完整保留其高颜值、精致协调的五官、干净利落的发型、清爽气质，以及参考图中的体型比例，尤其是腿长、腰线和四肢纤细程度；不得把主角改成粗腿、短腿、臃肿下半身、油腻、邋遢、猥琐、夸张显老或面部走样。让其位于画面中心并亲自完成本镜头的核心动作：摆摊时是摊主，办公室时是在工位工作的人，模特相关剧情时保持模特身材比例。分镜与参考图有冲突时，以参考图为准。除独处、回忆或强烈孤独场景外，加入 1 至 3 位配角，并与主角发生清楚可见的互动；配角不替代主角的身份或动作。

"""


class Progress:
    """无需额外依赖的终端进度显示；重定向输出时也保留可读日志。"""

    def __init__(self) -> None:
        self.started = time.monotonic()

    def info(self, message: str) -> None:
        print(f"\n▶ {message}", flush=True)

    def bar(self, current: int, total: int, message: str) -> None:
        width = 24
        ratio = current / total if total else 0
        done = round(width * ratio)
        bar = "█" * done + "░" * (width - done)
        elapsed = int(time.monotonic() - self.started)
        print(f"  [{bar}] {ratio:>6.1%}  {current}/{total} 镜头  {message}（已用时 {elapsed // 60:02d}:{elapsed % 60:02d}）", flush=True)


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def safe_filename(text: str, fallback: str = "人生副本") -> str:
    """保留可读选题，同时移除跨平台不允许的文件名字符。"""
    name = re.sub(r'[\\/:：*?？"“”<>《》|]+', "", text).strip().strip(".")
    return name[:100] or fallback


def command(args: list[str], *, capture: bool = False) -> str:
    result = subprocess.run(args, check=True, text=True, stdout=subprocess.PIPE if capture else None,
                            stderr=subprocess.PIPE if capture else None)
    return result.stdout.strip() if capture else ""


def require_binary(name: str) -> None:
    if not shutil.which(name):
        raise SystemExit(f"找不到 {name}。请先安装并加入 PATH：{name}")


def clean_json(text: str) -> Any:
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.I)
    start = min((p for p in (text.find("["), text.find("{")) if p >= 0), default=-1)
    if start < 0:
        raise ValueError(f"模型没有返回 JSON：{text[:300]}")
    decoder = json.JSONDecoder()
    return decoder.raw_decode(text[start:])[0]


def client(base_url: str, api_key: str) -> OpenAI:
    if not api_key:
        raise SystemExit("未设置 MODEL_API_KEY（或 OPENAI_API_KEY）。")
    return OpenAI(base_url=base_url, api_key=api_key)


def chat(api: OpenAI, model: str, prompt: str) -> str:
    for attempt in range(1, CHAT_MAX_RETRIES + 1):
        try:
            response = api.chat.completions.create(
                model=model, messages=[{"role": "user", "content": prompt}],
            )
            text = response.choices[0].message.content
            if not text:
                raise RuntimeError("文本模型返回了空内容")
            return text.strip()
        except Exception as exc:
            if attempt == CHAT_MAX_RETRIES:
                raise RuntimeError(
                    f"文本模型连续 {CHAT_MAX_RETRIES} 次请求失败，最后错误：{exc}"
                ) from exc
            delay = CHAT_RETRY_DELAY_SECONDS * attempt
            print(f"  ! 文本模型请求失败（第 {attempt}/{CHAT_MAX_RETRIES} 次）：{exc}；{delay} 秒后重试…", flush=True)
            time.sleep(delay)


def split_long_sentence(sentence: str, max_chars: int) -> list[str]:
    """长口播句按自然停顿拆镜，保证每段仍是可朗读的连续原文。"""
    if max_chars < 1 or len(sentence) <= max_chars:
        return [sentence]
    parts: list[str] = []
    start = 0
    last_pause = -1
    for pos, char in enumerate(sentence):
        if char in "，、；;":
            last_pause = pos + 1
        if pos + 1 - start >= max_chars:
            cut = last_pause if last_pause > start else pos + 1
            parts.append(sentence[start:cut])
            start = cut
            last_pause = -1
    if start < len(sentence):
        parts.append(sentence[start:])
    return [part for part in parts if part]


def deterministic_scenes(
    script: str, sentences_per_scene: int = 1, max_chars: int = 999, max_scenes: int = 30,
) -> list[dict[str, str]]:
    """严格保留原文的保底分镜。

    模型常会擅自规范空格、标点或换行；字幕不能因此与口播不同步。这里逐字扫描
    句末标点，并按指定句数合并为一镜，拼接后必定等于原文。
    """
    if sentences_per_scene < 1 or max_chars < 1 or max_scenes < 1:
        raise ValueError("分镜参数必须大于等于 1")
    sentences: list[str] = []
    start = 0
    endings = set("。！？!?；;")
    for pos, char in enumerate(script):
        if char in endings:
            sentences.append(script[start:pos + 1])
            start = pos + 1
    if start < len(script):
        sentences.append(script[start:])
    sentences = [sentence for sentence in sentences if sentence]
    if not sentences:
        raise RuntimeError("口播稿为空，无法拆分分镜")
    units = [part for sentence in sentences for part in split_long_sentence(sentence, max_chars)]
    # 默认每句一镜；默认镜头上限足以容纳 300–400 字口播，避免意外合并。
    units_per_scene = max(sentences_per_scene, ceil(len(units) / max_scenes))
    chunks = ["".join(units[pos:pos + units_per_scene])
              for pos in range(0, len(units), units_per_scene)]
    scenes = [{"caption": chunk} for chunk in chunks if chunk]
    assert "".join(scene["caption"] for scene in scenes) == script
    return scenes


def split_scenes(
    api: OpenAI, text_model: str, script: str, sentences_per_scene: int, max_chars: int, max_scenes: int,
) -> list[dict[str, str]]:
    # 分镜只涉及机械切句，使用本地规则可保证字幕逐字不变，并省去一次模型调用。
    return deterministic_scenes(
        script, sentences_per_scene=sentences_per_scene, max_chars=max_chars, max_scenes=max_scenes,
    )


def save_image_result(result: Any, output: Path) -> None:
    """保存 OpenAI 兼容图片接口的 b64 或临时 URL 响应。"""
    item = result.data[0]
    if getattr(item, "b64_json", None):
        output.write_bytes(base64.b64decode(item.b64_json))
    elif getattr(item, "url", None):
        command(["curl", "-L", "--fail", item.url, "-o", str(output)])
    else:
        raise RuntimeError("图片接口既没有返回 b64_json，也没有返回 url")


def retry_image_request(operation: str, request: Any, output: Path) -> None:
    """图片平台偶发 TLS/网关超时；短暂重试后再把错误交给调用方。"""
    for attempt in range(1, IMAGE_MAX_RETRIES + 1):
        try:
            save_image_result(request(), output)
            return
        except Exception as exc:
            if attempt == IMAGE_MAX_RETRIES:
                raise RuntimeError(
                    f"{operation}连续 {IMAGE_MAX_RETRIES} 次失败，最后错误：{exc}"
                ) from exc
            delay = IMAGE_RETRY_DELAY_SECONDS * attempt
            print(f"  ! {operation}失败（第 {attempt}/{IMAGE_MAX_RETRIES} 次）：{exc}；{delay} 秒后重试…", flush=True)
            time.sleep(delay)


def image(api: OpenAI, model: str, prompt: str, output: Path, size: str) -> None:
    retry_image_request(
        "主角文生图",
        lambda: api.images.generate(model=model, prompt=prompt, size=size, n=1),
        output,
    )


def image_to_image(api: OpenAI, model: str, prompt: str, reference: Path, output: Path, size: str) -> None:
    """以主角设定图为唯一参考生成分镜，避免不同分镜间身份漂移。"""
    def request() -> Any:
        # 每次重试都重新打开文件，避免重用已被 SDK 读取到 EOF 的句柄。
        with reference.open("rb") as reference_file:
            return api.images.edit(
                model=model, prompt=IMAGE_EDIT_PREFIX + prompt, size=size, n=1, image=reference_file,
            )

    retry_image_request("分镜图生图", request, output)


def tts_local(text: str, output: Path, voice: str) -> None:
    aiff = output.with_suffix(".aiff")
    command(["say", "-v", voice, "-o", str(aiff), text])
    command(["ffmpeg", "-loglevel", "error", "-y", "-i", str(aiff), "-c:a", "aac", "-b:a", "160k", str(output)])
    aiff.unlink(missing_ok=True)


def tts_edge(text: str, output: Path, voice: str) -> None:
    """使用 Edge Neural TTS 生成免费中文配音（需要网络，但不使用模型平台额度）。"""
    try:
        import edge_tts
    except ImportError as exc:
        raise RuntimeError("未安装 edge-tts。请执行：python3 -m pip install edge-tts") from exc

    async def save() -> None:
        await edge_tts.Communicate(text=text, voice=voice).save(str(output))

    for attempt in range(1, TTS_MAX_RETRIES + 1):
        output.unlink(missing_ok=True)  # 失败请求可能留下不完整的音频文件。
        try:
            asyncio.run(save())
            if has_valid_audio(output):
                return
            raise RuntimeError("Edge TTS 返回了空音频")
        except Exception as exc:
            output.unlink(missing_ok=True)
            if attempt == TTS_MAX_RETRIES:
                raise RuntimeError(
                    f"Edge TTS 连续 {TTS_MAX_RETRIES} 次未取得音频，最后错误：{exc}"
                ) from exc
            delay = TTS_RETRY_DELAY_SECONDS * attempt
            print(f"  ! Edge TTS 失败（第 {attempt}/{TTS_MAX_RETRIES} 次）：{exc}；{delay} 秒后重试…", flush=True)
            time.sleep(delay)


def tts_remote(text: str, output: Path, base_url: str, api_key: str, model: str, voice: str) -> None:
    response = OpenAI(base_url=base_url, api_key=api_key).audio.speech.create(
        model=model, voice=voice, input=text, response_format="mp3")
    response.stream_to_file(output)


def seconds(media: Path) -> float:
    return float(command(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(media)], capture=True))


def silent_audio(output: Path, duration: float = 5.0) -> None:
    """仅用于 --test-video：没有可用 TTS 时验证视频画面合成。"""
    codec = "libmp3lame" if output.suffix.lower() == ".mp3" else "aac"
    command(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
             "-t", str(duration), "-c:a", codec, "-b:a", "128k", str(output)])


def has_valid_audio(path: Path) -> bool:
    if not path.exists() or path.stat().st_size == 0:
        return False
    try:
        return seconds(path) > 0
    except (ValueError, subprocess.CalledProcessError):
        return False


def caption_cues(text: str, duration: float, max_chars: int = 18) -> list[tuple[str, float, float]]:
    """按可朗读短句生成顺序字幕；每个时间点只显示一行。"""
    units = re.findall(r"[^，。！？；、,.!?;]+[，。！？；、,.!?;]?", text)
    lines: list[str] = []
    for unit in units or [text]:
        unit = unit.strip()
        while len(unit) > max_chars:
            # 优先在一行内最后一个停顿处切分，避免把短语从中间切开。
            split_at = max((unit.rfind(mark, 0, max_chars + 1) for mark in "，、,."), default=-1)
            split_at = split_at + 1 if split_at >= 0 else max_chars
            lines.append(unit[:split_at])
            unit = unit[split_at:]
        if unit:
            lines.append(unit)
    weight = sum(max(len(line), 1) for line in lines) or 1
    start = 0.0
    cues: list[tuple[str, float, float]] = []
    for index, line in enumerate(lines):
        end = duration if index == len(lines) - 1 else start + duration * len(line) / weight
        cues.append((line, start, end))
        start = end
    return cues


def is_title_caption(caption: str) -> bool:
    """开场标题保留口播与画面，但不作为底部字幕显示。"""
    return caption.strip().startswith("今天体验的人生副本是")


def title_text(caption: str) -> str:
    """从固定开场口播提取适合画面展示的选题标题。"""
    text = caption.strip().removeprefix("今天体验的人生副本是")
    return re.split(r"[。！？!?]", text, maxsplit=1)[0].strip()


def find_font() -> str:
    choices = ["/System/Library/Fonts/PingFang.ttc", "/System/Library/Fonts/STHeiti Light.ttc",
               "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"]
    return next((x for x in choices if Path(x).exists()), "")


def subtitle_overlay(caption: str, output: Path, font_path: str) -> None:
    """生成单行透明字幕图层，避免依赖并非所有 FFmpeg 都提供的 drawtext 滤镜。"""
    from PIL import Image, ImageDraw, ImageFont

    canvas = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype(font_path, 52) if font_path else ImageFont.load_default()
    except OSError:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), caption, font=font, stroke_width=3)
    text_width, text_height = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((1080 - text_width) / 2, 1640 - text_height), caption, font=font,
              fill="white", stroke_width=3, stroke_fill="black")
    canvas.save(output)


def title_overlay(title: str, output: Path, font_path: str) -> None:
    """生成无底板的大字号开场标题。"""
    from PIL import Image, ImageDraw, ImageFont

    canvas = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    width = 9
    lines = [title[pos:pos + width] for pos in range(0, len(title), width)] or [title]
    font_size = 94 if len(lines) == 1 else 80
    try:
        font = ImageFont.truetype(font_path, font_size) if font_path else ImageFont.load_default()
    except OSError:
        font = ImageFont.load_default()
    line_boxes = [draw.textbbox((0, 0), line, font=font, stroke_width=3) for line in lines]
    line_height = max(box[3] - box[1] for box in line_boxes)
    y = 210
    for line, box in zip(lines, line_boxes):
        text_width = box[2] - box[0]
        draw.text(((1080 - text_width) / 2, y), line, font=font, fill=(255, 213, 92, 255),
                  stroke_width=4, stroke_fill=(36, 24, 12, 255))
        y += line_height + 18
    canvas.save(output)


def render_segment(img: Path, audio: Path, caption: str, duration: float, output: Path, index: int, font: str) -> None:
    img, audio, output = Path(img), Path(audio), Path(output)
    # 首镜同时展示顶部大标题和底部逐句字幕，后者仍与完整口播同步。
    cues = caption_cues(caption, duration)
    overlays: list[tuple[Path, float, float]] = []
    if is_title_caption(caption):
        title_path = output.with_name(f"{output.stem}.title.png")
        title_overlay(title_text(caption), title_path, font)
        overlays.append((title_path, 0.0, min(duration, 3.5)))
    for cue_index, (line, _, _) in enumerate(cues, 1):
        subtitle_path = output.with_name(f"{output.stem}.subtitle.{cue_index:02d}.png")
        subtitle_overlay(line, subtitle_path, font)
        overlays.append((subtitle_path, cues[cue_index - 1][1], cues[cue_index - 1][2]))
    # 每段交替放大/缩小，等价于原工作流的缩放关键帧。
    zoom = "min(zoom+0.00055,1.18)" if index % 2 == 0 else "if(lte(zoom,1.0),1.18,max(1.0,zoom-0.00055))"
    filters = ("[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
               f"zoompan=z='{zoom}':d=1:s=1080x1920:fps=30[video]")
    current = "video"
    for cue_index, (_, start, end) in enumerate(overlays, 1):
        next_label = f"subtitle{cue_index}"
        filters += f";[{current}][{cue_index}:v]overlay=0:0:enable='between(t,{start:.3f},{end:.3f})'[{next_label}]"
        current = next_label
    filters += ";" + f"[{current}]null[out]"
    command_args = ["ffmpeg", "-loglevel", "error", "-y", "-loop", "1", "-i", str(img)]
    for overlay_path, _, _ in overlays:
        command_args.extend(["-loop", "1", "-i", str(overlay_path)])
    audio_input = len(overlays) + 1
    command_args.extend(["-i", str(audio), "-filter_complex", filters, "-map", "[out]", "-map", f"{audio_input}:a", "-r", "30",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(output)])
    command(command_args)


def assemble(parts: list[Path], output: Path, bgm: Path | None) -> None:
    listing = output.with_name("segments.txt")
    listing.write_text("".join(f"file '{p.resolve()}'\n" for p in parts), encoding="utf-8")
    raw = output.with_name("video_no_bgm.mp4")
    command(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(raw)])
    if bgm:
        command(["ffmpeg", "-loglevel", "error", "-y", "-i", str(raw), "-stream_loop", "-1", "-i", str(bgm), "-filter_complex",
                 "[1:a]volume=0.13[bgm];[0:a][bgm]amix=inputs=2:duration=first:dropout_transition=2[a]",
                 "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-shortest", str(output)])
        raw.unlink(missing_ok=True)
    else:
        raw.replace(output)


def main() -> None:
    parser = argparse.ArgumentParser(description="本地版人生副本视频工作流")
    parser.add_argument("--topic", required=True, help="选题，例如：混的人的一生之借钱王")
    parser.add_argument("--output-dir", default="outputs", help="本次产物目录")
    parser.add_argument("--text-model", default=env("TEXT_MODEL", "claude-opus-4p8-apipro"))
    parser.add_argument("--image-model", default=env("IMAGE_MODEL", "gpt-image-2"))
    parser.add_argument("--base-url", default=env("MODEL_BASE_URL", DEFAULT_BASE_URL))
    parser.add_argument("--image-size", default="720x1280", help="生图尺寸；默认 720x1280（更快），高质量可设为 1024x1824")
    parser.add_argument("--sentences-per-scene", type=int, default=1, help="每张图覆盖的句数，默认 1")
    parser.add_argument("--max-caption-chars", type=int, default=999, help="单句超过此字数时按逗号拆镜，默认 999（默认不拆句）")
    parser.add_argument("--max-scenes", type=int, default=30, help="本次视频最多镜头数，默认 30；超过时自动合并相邻句")
    parser.add_argument("--character-reference", type=Path, help="可选：使用已有主角设定图，跳过主角文生图")
    parser.add_argument("--voice-mode", choices=("edge", "local-say", "remote"), default=env("VOICE_MODE", "edge"))
    parser.add_argument("--voice", default=env("TTS_VOICE", "zh-CN-YunxiNeural"), help="Edge/local say 音色名或远程 TTS voice")
    parser.add_argument("--tts-model", default=env("TTS_MODEL"))
    parser.add_argument("--tts-base-url", default=env("TTS_BASE_URL"))
    parser.add_argument("--bgm", type=Path, help="可选背景音乐文件")
    parser.add_argument("--skip-existing", action="store_true", help="已有图片、音频或片段时复用")
    parser.add_argument("--test-image", action="store_true", help="只生成第 1 镜的提示词和图片，用于测试模型接口后立即退出")
    parser.add_argument("--test-video", action="store_true", help="只生成第 1 镜的图片、配音和视频，用于测试完整合成链路")
    args = parser.parse_args()

    require_binary("ffmpeg"); require_binary("ffprobe")
    if args.sentences_per_scene < 1: raise SystemExit("--sentences-per-scene 必须大于等于 1")
    if args.max_caption_chars < 10: raise SystemExit("--max-caption-chars 必须大于等于 10")
    if args.max_scenes < 1: raise SystemExit("--max-scenes 必须大于等于 1")
    if args.voice_mode == "local-say": require_binary("say")
    if args.bgm and not args.bgm.is_file(): raise SystemExit(f"背景音乐不存在：{args.bgm}")
    if args.character_reference and not args.character_reference.is_file(): raise SystemExit(f"主角参考图不存在：{args.character_reference}")
    key = env("MODEL_API_KEY") or env("OPENAI_API_KEY")
    api: OpenAI | None = None

    def require_api() -> OpenAI:
        nonlocal api
        if api is None:
            api = client(args.base_url, key)
        return api

    out = Path(args.output_dir).expanduser().resolve()
    imgs, audios, clips = (out / "images", out / "audio", out / "segments")
    for folder in (out, imgs, audios, clips): folder.mkdir(parents=True, exist_ok=True)

    progress = Progress()
    print("\n=== 人生副本 · 本地视频工作流 ===", flush=True)
    print(f"选题：{args.topic}\n文本模型：{args.text_model}｜图片模型：{args.image_model}｜配音：{args.voice_mode}", flush=True)
    script_file, manifest_file = out / "script.txt", out / "manifest.json"
    cached_manifest: dict[str, Any] = {}
    if args.skip_existing and manifest_file.exists():
        try:
            cached_manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    if (args.skip_existing and script_file.exists()
            and cached_manifest.get("script_pipeline_version") == SCRIPT_PIPELINE_VERSION):
        progress.info("复用已有口播稿")
        script = script_file.read_text(encoding="utf-8").strip()
    else:
        progress.info("阶段 1/5：正在调用文本模型生成口播稿…")
        script = chat(require_api(), args.text_model, SCRIPT_PROMPT.format(topic=args.topic))
        print(f"  ✓ 口播稿生成完成（{len(script)} 字）", flush=True)
    script_file.write_text(script, encoding="utf-8")
    publish_file = out / "发布文案.txt"
    can_reuse_publish = (
        args.skip_existing
        and cached_manifest.get("publish_pipeline_version") == PUBLISH_PIPELINE_VERSION
        and cached_manifest.get("topic") == args.topic
        and cached_manifest.get("script") == script
        and publish_file.is_file()
    )
    if can_reuse_publish:
        progress.info("复用已有发布文案")
        publish_copy = publish_file.read_text(encoding="utf-8").strip()
    else:
        progress.info("正在生成抖音发布文案…")
        publish_copy = chat(require_api(), args.text_model, PUBLISH_PROMPT.format(topic=args.topic, script=script))
        publish_file.write_text(publish_copy + "\n", encoding="utf-8")
        print(f"  ✓ 发布文案已保存：{publish_file}", flush=True)
    cached_scenes = cached_manifest.get("scenes")
    if (args.test_video and args.skip_existing and cached_manifest.get("sentences_per_scene") == args.sentences_per_scene
            and cached_manifest.get("max_caption_chars") == args.max_caption_chars
            and cached_manifest.get("max_scenes") == args.max_scenes
            and isinstance(cached_scenes, list) and cached_scenes and all(isinstance(x.get("caption"), str) for x in cached_scenes)):
        progress.info("阶段 2/5：复用已有分镜，不请求模型")
        scenes = cached_scenes
    else:
        progress.info(f"阶段 2/5：正在拆分分镜（最多 {args.max_scenes} 镜，长句每 {args.max_caption_chars} 字切分）…")
        scenes = split_scenes(
            require_api(), args.text_model, script, args.sentences_per_scene,
            args.max_caption_chars, args.max_scenes,
        )
        print(f"  ✓ 分镜拆分完成，共 {len(scenes)} 镜", flush=True)
    manifest: dict[str, Any] = {
        "topic": args.topic, "script": script, "text_model": args.text_model,
        "script_pipeline_version": SCRIPT_PIPELINE_VERSION,
        "publish_pipeline_version": PUBLISH_PIPELINE_VERSION,
        "publish_copy": str(publish_file),
        "image_model": args.image_model, "image_style": STYLE,
        "sentences_per_scene": args.sentences_per_scene,
        "max_caption_chars": args.max_caption_chars,
        "max_scenes": args.max_scenes,
        "character_pipeline_version": CHARACTER_PIPELINE_VERSION,
        "image_pipeline_version": IMAGE_PIPELINE_VERSION,
        "render_pipeline_version": RENDER_PIPELINE_VERSION, "scenes": scenes,
    }
    manifest_file.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    def can_reuse_scene(index: int, caption: str) -> bool:
        old_scenes = cached_manifest.get("scenes")
        return (args.skip_existing and cached_manifest.get("image_pipeline_version") == IMAGE_PIPELINE_VERSION
                and cached_manifest.get("character_pipeline_version") == CHARACTER_PIPELINE_VERSION
                and cached_manifest.get("image_style") == STYLE
                and cached_manifest.get("sentences_per_scene") == args.sentences_per_scene
                and cached_manifest.get("max_caption_chars") == args.max_caption_chars
                and cached_manifest.get("max_scenes") == args.max_scenes
                and cached_manifest.get("character_reference") == str(character_path)
                and isinstance(old_scenes, list) and index < len(old_scenes)
                and isinstance(old_scenes[index], dict) and old_scenes[index].get("caption") == caption)

    def can_reuse_audio(index: int, caption: str) -> bool:
        """图片策略更新不应导致相同字幕的配音被无谓重新请求。"""
        old_scenes = cached_manifest.get("scenes")
        return (args.skip_existing and isinstance(old_scenes, list) and index < len(old_scenes)
                and isinstance(old_scenes[index], dict) and old_scenes[index].get("caption") == caption)

    character_path = out / "character_reference.png"
    character_prompt_path = out / "character_prompt.txt"
    if args.character_reference:
        character_path = args.character_reference.resolve()
        manifest["character_reference"] = str(character_path)
        manifest["character_source"] = "user_supplied"
        progress.info(f"阶段 3/5：使用指定主角设定图：{character_path}")
    else:
        old_reference = cached_manifest.get("character_reference")
        can_reuse_character = (
            args.skip_existing
            # 主角设定流程未变化；允许复用升级前已确认的主角图。
            and cached_manifest.get("character_pipeline_version") == CHARACTER_PIPELINE_VERSION
            and cached_manifest.get("topic") == args.topic
            and cached_manifest.get("script") == script
            and cached_manifest.get("image_style") == STYLE
            and isinstance(old_reference, str)
            and character_path.is_file()
            and character_prompt_path.is_file()
        )
        if can_reuse_character:
            progress.info("阶段 3/5：复用已有主角设定图")
            character_prompt = character_prompt_path.read_text(encoding="utf-8")
        else:
            progress.info("阶段 3/5：正在生成主角设定图（后续全部分镜将以此图为参考）…")
            character_prompt = chat(require_api(), args.text_model, CHARACTER_PROMPT.format(
                style=STYLE, topic=args.topic, script=script,
            ))
            character_prompt_path.write_text(character_prompt, encoding="utf-8")
            print(f"\n  ── 主角设定提示词 ──\n{character_prompt}\n  ────────────────────", flush=True)
            image(require_api(), args.image_model, character_prompt, character_path, args.image_size)
            print(f"  ✓ 主角设定图已保存：{character_path}", flush=True)
        manifest["character_reference"] = str(character_path)
        manifest["character_prompt"] = character_prompt
        manifest["character_source"] = "generated"
    manifest_file.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    font = find_font()
    parts: list[Path] = []
    if args.test_image and args.test_video:
        raise SystemExit("--test-image 与 --test-video 只能二选一")
    scenes_to_process = scenes[:1] if (args.test_image or args.test_video) else scenes
    if args.test_image:
        progress.info("测试模式：仅生成第 1 镜图片，不生成配音、字幕或视频")
    elif args.test_video:
        progress.info("测试模式：仅生成第 1 镜图片、配音、字幕和 MP4")
    else:
        progress.info("阶段 4/5：正在生成镜头素材（每镜：提示词 → 图生图 → 配音 → 渲染）")
    progress.bar(0, len(scenes_to_process), "等待开始")
    for i, scene in enumerate(scenes_to_process, 1):
        stem = f"{i:02d}"
        prompt_path, image_path, audio_path, clip_path = out / f"{stem}_image_prompt.txt", imgs / f"{stem}.png", audios / f"{stem}.mp3", clips / f"{stem}.mp4"
        reusable = can_reuse_scene(i - 1, scene["caption"])
        print(f"\n  镜头 {i}/{len(scenes_to_process)}：生成生图提示词…", flush=True)
        story_so_far = "".join(item["caption"] for item in scenes[:i])
        prompt = prompt_path.read_text(encoding="utf-8") if reusable and prompt_path.exists() else chat(
            require_api(), args.text_model, IMAGE_PROMPT.format(
                style=STYLE, story_so_far=story_so_far, scene_index=i,
                scene_total=len(scenes), caption=scene["caption"],
            ),
        )
        prompt_path.write_text(prompt, encoding="utf-8")
        print(f"\n  ── 镜头 {i}/{len(scenes_to_process)} 生图提示词 ──\n{prompt}\n  ─────────────────────────────", flush=True)
        if not (reusable and image_path.exists()):
            print(f"  镜头 {i}/{len(scenes_to_process)}：正在以主角设定图进行图生图…", flush=True)
            image_to_image(require_api(), args.image_model, prompt, character_path, image_path, args.image_size)
        else: print(f"  镜头 {i}/{len(scenes_to_process)}：复用已有图片", flush=True)
        if args.test_image:
            scene["image"] = str(image_path)
            manifest_file.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"\n✓ 图片接口测试成功：{image_path}\n  提示词：{prompt_path}", flush=True)
            return
        audio_reusable = can_reuse_audio(i - 1, scene["caption"])
        if not (audio_reusable and has_valid_audio(audio_path)):
            audio_path.unlink(missing_ok=True)
            print(f"  镜头 {i}/{len(scenes_to_process)}：正在生成配音…", flush=True)
            if args.voice_mode == "edge": tts_edge(scene["caption"], audio_path, args.voice)
            elif args.voice_mode == "local-say": tts_local(scene["caption"], audio_path, args.voice)
            else:
                if not args.tts_base_url or not args.tts_model: raise SystemExit("远程配音需要 TTS_BASE_URL 和 TTS_MODEL")
                tts_remote(scene["caption"], audio_path, args.tts_base_url, key, args.tts_model, args.voice)
        try:
            duration = seconds(audio_path)
        except (ValueError, subprocess.CalledProcessError):
            if not args.test_video:
                raise RuntimeError("配音文件没有有效时长。请检查本机 say 语音服务，或改用 --voice-mode remote 接入 TTS。")
            print("  ! 本机语音服务未产出有效音频，测试模式改用 5 秒静音音轨。", flush=True)
            silent_audio(audio_path)
            duration = seconds(audio_path)
        scene["image"] = str(image_path); scene["audio"] = str(audio_path); scene["duration_seconds"] = round(duration, 3)
        render_reusable = reusable and cached_manifest.get("render_pipeline_version") == RENDER_PIPELINE_VERSION
        if not (render_reusable and clip_path.exists()):
            print(f"  镜头 {i}/{len(scenes_to_process)}：正在渲染字幕和动效…", flush=True)
            render_segment(image_path, audio_path, scene["caption"], duration, clip_path, i, font)
        parts.append(clip_path)
        manifest_file.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        progress.bar(i, len(scenes_to_process), f"已完成，本镜 {scene['duration_seconds']} 秒")

    final = out / ("测试_第1镜.mp4" if args.test_video else f"{safe_filename(args.topic)}.mp4")
    progress.info("阶段 5/5：正在合并全部镜头并导出 MP4…")
    assemble(parts, final, args.bgm)
    manifest["video"] = str(final); manifest_file.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n完成：{final}\n分镜与素材清单：{manifest_file}")


if __name__ == "__main__":
    try: main()
    except subprocess.CalledProcessError as exc:
        sys.exit(f"外部命令失败（退出码 {exc.returncode}）：{' '.join(exc.cmd)}")
