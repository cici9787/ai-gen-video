# 本地版「人生副本」视频工作流

这套脚本复刻 `人生副本简化版.txt` 的全部创作环节，但不再创建扣子或剪映草稿：它直接生成可发布的 `MP4`。

```text
选题 → 口播稿 → 原文分镜字幕 → 主角设定图 → 每镜生图提示词
     → 以主角设定图图生图 → 图片 + 配音 → 按配音时长排图
     → 字幕 → 交替缩放动效 → 背景音乐混音 → 9:16 MP4
```

## 前置条件

- Python 3.10+、项目根目录的依赖（`pip install -r requirements.txt`）
- FFmpeg（macOS：`brew install ffmpeg`）
- 文本与图片使用同一个 OpenAI 兼容接口；当前项目默认是知乎模型接口。
- 默认配音使用免费的 Edge Neural TTS，需要网络但不使用模型平台积分；也可接入你自己的 TTS 服务。

```bash
export MODEL_API_KEY='你的模型密钥'
export MODEL_BASE_URL='https://model.in.zhihu.com/v1/'  # 可不填，默认已是此值
export TEXT_MODEL='claude-opus-4p8-apipro'  # 默认；可改为其他兼容文本模型
export IMAGE_MODEL='gpt-image-2'
```

## 运行

在项目根目录运行：

```bash
python3 workflow/local_life_copy_video.py \
  --topic '混的人的一生之借钱王' \
  --output-dir outputs/借钱王
```

默认生图尺寸为 `720x1280`，用于更快地调试和生成。正式成片追求更清晰画面时，可追加 `--image-size 1024x1824`。

默认每一句口播生成一张图；超过 40 个字的长句会按逗号自动拆成多个镜头，通常让单张画面保持约 4–10 秒，节奏更适合短视频。默认最多 10 镜，超过时自动合并相邻句（例如 15 段会合为约 8 镜）。若希望进一步减少图片数量与生成成本，可追加 `--sentences-per-scene 2`，或使用 `--max-scenes 8`；可用 `--max-caption-chars 50` 放宽长句拆分阈值。

默认画风为精简的写实电影感梦核；分镜提示词固定风格后仅保留主角动作、环境和少量关键道具。修改 `workflow/local_life_copy_video.py` 中的 `STYLE` 后，使用 `--skip-existing` 运行时会自动识别风格变化并重新生成图片。

分镜提示词会结合截至当前镜头的剧情，围绕具体动作、真实空间、时间天气、剧情物件与可见后果来还原画面，而非只描述泛化氛围。开场“今天体验的人生副本是……”会保留口播，并显示提炼后的选题大标题（顶部、大号亮金色文字与深色描边、约 3.5 秒），而不显示底部逐句字幕。

主人公并非固定人设。脚本会根据选题选择合理的身份、年龄、性别、职业与生活背景，避免反复套用“年轻女性互联网运营”等高频模板；但无论身份如何，主角均会按自然高颜值、干净利落、有镜头感的标准生成，避免油腻或邋遢的形象。若选题涉及模特等身材敏感身份，人物设定会强制长腿纤细比例，避免粗腿短腿。

口播采用短视频叙事节奏：开头约 3 秒抛出钩子，之后约每 10 秒引入一次信息升级或反转，并以自然的互动问题收尾。口播规则升级后，使用 `--skip-existing` 重跑会自动生成新版口播及后续素材。

产物包括以选题命名的 MP4（例如 `小镇开一家小店守着烟火度日.mp4`）、`发布文案.txt`（标题、正文与话题标签）、原口播稿、`character_reference.png`（主角设定图）、主角设定提示词、逐镜提示词、图片、音频和 `manifest.json`，因此任意一步都可以检查或单独替换。主角设定图先由文生图生成；每一镜均以它为唯一参考调用图生图，从而保持人物脸部、发型、年龄感和体型一致。若中途失败，修复后加 `--skip-existing` 会复用已完成的素材。

分镜图的参考人物同时是画面的行动主角：夜市场景中参考人物会是摊主，办公室场景中会是工位上的职员。分镜提示词不会自行指定主角性别或外貌；如其与参考图冲突，会以参考图为准。

每镜生成提示词时都会带入截至该镜头的剧情，以保持住所、职业和关系等状态连续。例如已经搬进房车后，之后的起居画面会设定在房车车厢内，直至剧情明确发生变化。

图片接口遇到短暂的 TLS 或网关超时会自动重试 3 次（间隔 5、10 秒）；仍失败时才终止并显示最后一次错误。
Edge TTS 未返回音频时也会按同样节奏自动重试，并删除失败请求留下的空音频。

字幕会按中文停顿和单行长度切为约 18 字以内的短句，并随配音顺序逐行显示；不会再把整段口播同时堆在画面上。

如果已有经过确认的主角图，可跳过自动选角并固定使用它：

```bash
python3 workflow/local_life_copy_video.py \
  --topic '混的人的一生之借钱王' \
  --output-dir outputs/借钱王 \
  --character-reference /绝对路径/主角设定图.png
```

更换 `--character-reference` 时，`--skip-existing` 会自动重新生成每一镜图片，避免沿用旧主角的素材。

先验证图片接口时，只跑到第一张图后退出：

```bash
python3 workflow/local_life_copy_video.py --topic '混的人的一生之借钱王' --output-dir outputs/借钱王 --skip-existing --test-image
```

测试整条视频合成链路（只处理第 1 镜并导出 `测试_第1镜.mp4`）：

```bash
python3 workflow/local_life_copy_video.py --topic '混的人的一生之借钱王' --output-dir outputs/借钱王 --skip-existing --test-video
```

## 配音

默认 `--voice-mode edge --voice zh-CN-YunxiNeural`。可切换为不同 Edge 中文音色，例如 `zh-CN-XiaoxiaoNeural`（女声）。若要改回 macOS 系统语音：

```bash
say -v '?' | grep zh_
```

若平台提供 OpenAI 兼容的 `audio/speech` 接口：

```bash
export TTS_BASE_URL='https://你的接口/v1'
export TTS_MODEL='你的语音模型'
export TTS_VOICE='你的音色'
python3 workflow/local_life_copy_video.py --topic '...' --voice-mode remote
```

可选背景音乐：`--bgm /绝对路径/音乐.mp3`。脚本会自动将其循环并以低音量混入。

python3 workflow/local_life_copy_video.py \
  --topic '小镇女孩逆袭在上南城当模特' \
  --output-dir 'outputs/模特人生' \
  --skip-existing
