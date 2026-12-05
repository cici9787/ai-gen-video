# 本地娱乐新闻视频工作流

这是对扣子工作流的本地替代：采集中国娱乐新闻、搜索头条视频、下载后按口播裁剪，生成带配音和字幕的 9:16 MP4。

默认使用 Google News RSS 发现热点，再仅保留微博、三大门户娱乐频道、央视、新华社体系、1905 等中国媒体/官方来源。每段口播绑定 `S1`、`S2` 等来源编号，发布前请打开原文确认。

`--render` 会搜索头条视频，解析播放地址并下载剪辑。仅在你拥有相应下载与二次发布授权时使用；所有视频页和实际播放地址记录在 `video_sources.json`。

头条偶尔要求网页登录态。出现“头条搜索未返回视频”时，在浏览器登录头条后，将该站点 Cookie 设置为环境变量再运行：

```bash
export TOUTIAO_COOKIE='浏览器中 toutiao.com 的完整 Cookie'
```

## 环境

项目根目录现有依赖已经包含 `openai`、`Pillow`、`edge-tts`，并且需要安装 FFmpeg。

```bash
pip install -r requirements.txt
brew install ffmpeg  # macOS，若尚未安装
```

如需模型写稿，脚本默认复用项目 `code/` 的知乎 Model API 网关和 `claude-sonnet-4p6-cloudsway`，不再默认请求 OpenAI 官方接口。设置：

```bash
export MODEL_API_KEY='你的密钥'
export MODEL_BASE_URL='https://model.in.zhihu.com/v1/'
export TEXT_MODEL='claude-sonnet-4p6-cloudsway'
```

## 使用

先采集并生成待审资讯包（推荐）：

```bash
python3 video_news/news_workflow.py --topic '娱乐热点' --hours 36
```

也可以直接指定可用模型；娱乐新闻这种“依据来源卡片写短稿”的任务，推荐先使用 `claude-sonnet-4p6-cloudsway`，需要更强的审稿/改写能力时再换 `gpt-5-5-apipro` 或 `claude-opus-4p8-apipro`：

```bash
python3 video_news/news_workflow.py --topic '娱乐热点' \
  --text-model claude-sonnet-4p6-cloudsway \
  --base-url 'https://model.in.zhihu.com/v1/'
```

无需模型，只用 RSS 标题和摘要生成可人工编辑的草稿：

```bash
python3 video_news/news_workflow.py --topic '电影 电视剧' --no-llm
```

确认 `口播稿_待审.txt` 后生成新闻视频：

```bash
python3 video_news/news_workflow.py --topic '2026 微博电影之夜今晚举办' --hours 36 --render
```

添加一个你信任的、已获授权的 RSS 来源：

```bash
python3 video_news/news_workflow.py --topic '华语电影' \
  --feed 'https://example.com/entertainment.rss'
```

每次运行会在 `video_news/outputs/` 创建目录，包含：

- `sources.json`：候选来源、RSS 地址、时间与采集失败记录；
- `script.json`：结构化文案和段落引用；
- `口播稿_待审.txt`：可直接审稿的口播稿和原文链接；
- `video_sources.json`、`source_videos/`、`segments/` 与 `*.mp4`：仅在 `--render` 时生成。

## 发布前检查

1. 每段口播只陈述其方括号来源能支持的事实；标题、摘要不足以支持的细节应删除。
2. 涉及健康、法律、关系、事故、争议或未成年人的内容，优先使用当事方/片方/官方公告，不足时不要发布。
3. 对时效性极强的消息，将 `--hours` 调至 12–24 小时，并在发布前再次打开原文。

export TOUTIAO_COOKIE='__ac_signature=_02B4Z6wo00f015AIxHAAAIDBmgrg8sHQNeeQKMDAAI2l8a; tt_webid=7608162546419779110; ttcid=6f723a5db81e465f9188783587a427ca42; csrftoken=64202364a6ce0175d0884388478bb6ad; _ga=GA1.1.713483505.1771995724; passport_csrf_token=b4618d1375181e381474973efa7085c4; s_v_web_id=verify_mru3l3uz_JGFUqKvW_0Ja3_4oLv_BGYd_7O6VD4QThxtT; _tea_utm_cache_24={%22utm_campaign%22:%22client_share%22}; local_city_cache=%E5%8C%97%E4%BA%AC; _tea_utm_cache_1300={%22utm_campaign%22:%22client_share%22}; gfkadpd=24,6457; ttwid=1%7CyFiufRlugiUvshssu1yMEJE3ktl067akvl269WLDHsM%7C1785053492%7C878d32f12cfbf4304628e3b79dbfa529b029b4be335af63c31cb9eccbb268d1f; tt_scid=jzZcK0GLQItBh95EPD8cnR2nifYEBLhxdNvJZkkRpHcM2pJGz2u.7D0o-pCEw0ZD878f; __druidClientInfo=JTdCJTIyY2xpZW50V2lkdGglMjIlM0E0MjYlMkMlMjJjbGllbnRIZWlnaHQlMjIlM0E3MTElMkMlMjJ3aWR0aCUyMiUzQTQyNiUyQyUyMmhlaWdodCUyMiUzQTcxMSUyQyUyMmRldmljZVBpeGVsUmF0aW8lMjIlM0EyJTJDJTIydXNlckFnZW50JTIyJTNBJTIyTW96aWxsYSUyRjUuMCUyMChNYWNpbnRvc2glM0IlMjBJbnRlbCUyME1hYyUyME9TJTIwWCUyMDEwXzE1XzcpJTIwQXBwbGVXZWJLaXQlMkY1MzcuMzYlMjAoS0hUTUwlMkMlMjBsaWtlJTIwR2Vja28pJTIwQ2hyb21lJTJGMTUwLjAuMC4wJTIwU2FmYXJpJTJGNTM3LjM2JTIyJTdE; _ga_QEHZPBE5HH=GS2.1.s1785053020$o26$g1$t1785053595$j60$l0$h0'
