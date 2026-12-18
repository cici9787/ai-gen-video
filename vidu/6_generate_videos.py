#!/usr/bin/env python3
"""按分镜图和动态描述词，调用 Vidu 参考生视频。

分镜图作为参考图，动态描述词作为提示词。时长 8 秒，无台词、无配音。
Vidu 使用 Q4（model_version=3.4），竖屏 9:16、1080p。

默认读取：
  output/<人物>/01.png ...
  output/<人物>/动态描述词.json
原视频写为 output/<人物>/01_原视频.mp4。

用法:
  python vidu/6_generate_videos.py --title 巴菲特
  python vidu/6_generate_videos.py --title 巴菲特 --start 3

Token 读环境变量 VIDU_TOKEN；未设置时用 ~/.cursor/mcp.json 里的 Vidu 配置。
"""

import http.client
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

from paths import motion_file, project_dir

MCP_URL = "https://service.vidu.cn/vidu/mcp"
MODEL_VERSION = "3.4"  # Vidu Q4
DURATION = 8
RESOLUTION = "1080p"
ASPECT_RATIO = "9:16"
MOVEMENT = "medium"
NO_DIALOGUE = (
    "按提示词顺序完成各段动作和画面变化，全程保持参考图的3D动画电影画风和已有角色外貌，"
    "皮肤、头发、服装和场景都维持动画渲染质感，不要变成真人实拍或照片。"
    "空景不添加人物。无台词、口型、旁白或字幕。"
)
DEFAULT_TITLE = "巴菲特"
TRANSIENT_ERRORS = (
    urllib.error.URLError,
    TimeoutError,
    ConnectionError,
    http.client.HTTPException,
)


class ViduError(Exception):
    def __init__(self, message: str, *, code: str = "", status: int = 0, retryable: bool = False):
        super().__init__(message)
        self.code = code
        self.status = status
        self.retryable = retryable
        self.fatal = status in {401, 403}


def vidu_error_from(payload) -> ViduError:
    error = payload
    if isinstance(payload, dict):
        structured = payload.get("structuredContent")
        if isinstance(structured, dict) and structured.get("error"):
            error = structured["error"]
        elif isinstance(payload.get("error"), dict):
            error = payload["error"]
    if not isinstance(error, dict):
        return ViduError(str(payload))
    code = str(error.get("code") or "")
    message = str(error.get("message") or error)
    status = int(error.get("http_status") or 0)
    retryable = bool(error.get("retryable")) or status in {408, 429} or status >= 500
    text = f"{code}：{message}" if code else message
    if code == "AuditSubmitIllegal":
        text = (
            "内容审核未通过（AuditSubmitIllegal）。"
            "请修改这一条的分镜图或动态描述词；原样重试不会通过。"
        )
    return ViduError(text, code=code, status=status, retryable=retryable)


def retry_call(action, label: str, attempts: int = 4):
    delay = 5
    for attempt in range(1, attempts + 1):
        try:
            return action()
        except ViduError as exc:
            if not exc.retryable or attempt == attempts:
                raise
            print(f"  {label}失败，{delay} 秒后重试（{attempt}/{attempts}）：{exc}", flush=True)
        except TRANSIENT_ERRORS as exc:
            if attempt == attempts:
                raise
            print(f"  {label}失败，{delay} 秒后重试（{attempt}/{attempts}）：{exc}", flush=True)
        time.sleep(delay)
        delay = min(delay * 2, 30)


def vidu_token() -> str:
    token = os.environ.get("VIDU_TOKEN", "").strip()
    if token:
        return token.removeprefix("Token ").strip()
    cfg = json.loads(Path.home().joinpath(".cursor/mcp.json").read_text())
    auth = cfg["mcpServers"]["vidu-domestic"]["headers"]["Authorization"]
    if not auth.startswith("Token "):
        raise SystemExit("Vidu Token 需要写成 Authorization: Token <token>")
    return auth[len("Token ") :].strip()


class Vidu:
    def __init__(self, token: str):
        self.auth = f"Token {token}"
        self.session = None
        self._id = 0

    def _post_once(self, payload: dict) -> dict:
        headers = {
            "Authorization": self.auth,
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self.session:
            headers["Mcp-Session-Id"] = self.session
        req = urllib.request.Request(MCP_URL, data=json.dumps(payload).encode(), method="POST", headers=headers)
        with urllib.request.urlopen(req, timeout=120) as resp:
            self.session = resp.headers.get("mcp-session-id") or self.session
            raw = resp.read().decode()
        if not raw.strip():
            return {}
        data = json.loads(raw)
        if "error" in data:
            raise vidu_error_from(data["error"])
        return data.get("result") or {}

    def _post(self, payload: dict) -> dict:
        tool = ""
        if payload.get("method") == "tools/call":
            tool = str((payload.get("params") or {}).get("name") or "")
        # generate 可能已经在服务端入队，超时后重试会重复扣积分。
        can_retry = tool != "generate"
        delay = 5
        for attempt in range(1, 5):
            try:
                return self._post_once(payload)
            except ViduError as exc:
                if not can_retry or not exc.retryable or attempt == 4:
                    raise
                print(f"  接口暂时失败，{delay} 秒后重试（{attempt}/4）：{exc}", flush=True)
            except TRANSIENT_ERRORS as exc:
                if not can_retry or attempt == 4:
                    raise
                print(f"  请求失败，{delay} 秒后重试（{attempt}/4）：{exc}", flush=True)
                self.session = None
            time.sleep(delay)
            delay = min(delay * 2, 30)
            if payload.get("method") not in {"initialize", "notifications/initialized"}:
                try:
                    self.connect()
                except TRANSIENT_ERRORS as exc:
                    print(f"  重新连接失败：{exc}", flush=True)
        raise RuntimeError("请求重试失败")

    def connect(self):
        self.session = None
        self._post_once({
            "jsonrpc": "2.0",
            "id": self._next(),
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "vidu-script", "version": "1.0"},
            },
        })
        self._post_once({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def call(self, name: str, arguments: dict) -> dict:
        result = self._post({
            "jsonrpc": "2.0",
            "id": self._next(),
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        })
        if result.get("isError"):
            raise vidu_error_from(result)
        structured = result.get("structuredContent")
        if isinstance(structured, dict):
            if structured.get("ok") is False:
                raise vidu_error_from(structured.get("error") or structured)
            return structured.get("data") or structured
        text = result.get("content", [{}])[0].get("text", "")
        parsed = json.loads(text) if text else {}
        if parsed.get("ok") is False:
            raise vidu_error_from(parsed.get("error") or parsed)
        return parsed.get("data") or parsed

    def _next(self) -> int:
        self._id += 1
        return self._id


def upload_image_once(client: Vidu, path: Path) -> str:
    size = path.stat().st_size
    slot = client.call("prepare_upload", {"kind": "image", "size_bytes": size})
    body = path.read_bytes()
    req = urllib.request.Request(slot["put_url"], data=body, method="PUT", headers=slot["headers"])
    with urllib.request.urlopen(req, timeout=300) as resp:
        etag = (resp.headers.get("ETag") or "").strip().strip('"')
    if not etag:
        raise ViduError(f"上传没有返回 ETag：{path.name}")
    client.call("complete_upload", {"upload_id": slot["upload_id"], "etag": etag, "kind": "image"})
    deadline = time.time() + 180
    while time.time() < deadline:
        status = client.call("get_upload_status", {"upload_id": slot["upload_id"]})
        if status.get("state") == "ready":
            return status["uri"]
        if status.get("state") == "failed":
            raise ViduError(f"图片未通过 Vidu 校验：{path.name} {status.get('error_message', '')}")
        time.sleep(3)
    raise ViduError(f"图片处理超时：{path.name}", retryable=True)


def upload_image(client: Vidu, path: Path) -> str:
    return retry_call(lambda: upload_image_once(client, path), f"上传 {path.name}")


def generate_video(client: Vidu, image_uri: str, prompt: str) -> dict:
    args = {
        "type": "character2video",
        "model_version": MODEL_VERSION,
        "text": f"{prompt} {NO_DIALOGUE}",
        "images": [image_uri],
        "duration": DURATION,
        "resolution": RESOLUTION,
        "aspect_ratio": ASPECT_RATIO,
        "movement_amplitude": MOVEMENT,
        "with_audio": False,
        "schedule_mode": "normal",
    }
    quote = client.call("quote_generation", args)
    if quote.get("can_submit") is False:
        raise ViduError(f"报价不允许提交：{quote}")
    print(f"  预计消耗 {quote.get('cost_credits')} 积分")
    return client.call("generate", args)


def wait_task(client: Vidu, task_id: str) -> str:
    deadline = time.time() + 600
    while time.time() < deadline:
        task = client.call("get_task", {"id": task_id})
        state = task.get("state")
        print(f"  任务 {task_id}：{state}")
        if state == "success":
            creations = task.get("creations") or []
            creation = creations[0] if creations else {}
            uri = (
                creation.get("download_uri")
                or creation.get("nomark_uri")
                or creation.get("uri")
                or ""
            )
            if uri:
                return uri
            print(f"  任务 {task_id} 已成功，下载地址还没就绪")
        if state in {"failed", "canceled"}:
            raise ViduError(f"任务失败：{task_id} {task.get('err_msg') or task.get('err_code')}")
        time.sleep(8)
    raise ViduError(f"任务超时：{task_id}", retryable=True)


def load_prompts(path: Path) -> list[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    prompts = data.get("output", data)
    if not isinstance(prompts, list) or not prompts:
        raise SystemExit(f"没有读到动态描述词：{path}")
    return [str(item).strip() for item in prompts if str(item).strip()]


def download_video(url: str, dest: Path) -> None:
    def once() -> None:
        partial = dest.with_suffix(dest.suffix + ".part")
        try:
            urllib.request.urlretrieve(url, partial)
            partial.replace(dest)
        except Exception:
            partial.unlink(missing_ok=True)
            raise

    retry_call(once, f"下载 {dest.name}")


def main():
    import argparse

    parser = argparse.ArgumentParser(description="用分镜参考图和动态描述词调用 Vidu 参考生视频")
    parser.add_argument("--title", default=DEFAULT_TITLE, help="人物名")
    parser.add_argument("--image-dir", default="", help="分镜图目录，默认 output/<人物>/")
    parser.add_argument("--prompts", default="", help="动态描述词 json，默认 output/<人物>/动态描述词.json")
    parser.add_argument("--start", type=int, default=1, help="从第几条开始，默认 1")
    parser.add_argument("--count", type=int, default=0, help="只生成几条，0 表示直到最后一条")
    parser.add_argument("--force", action="store_true", help="已有原视频也重新生成")
    args = parser.parse_args()

    image_dir = Path(args.image_dir) if args.image_dir else project_dir(args.title)
    prompt_path = Path(args.prompts) if args.prompts else motion_file(args.title)
    prompts = load_prompts(prompt_path)
    images = [image_dir / f"{i:02d}.png" for i in range(1, len(prompts) + 1)]
    missing = [path.name for path in images if not path.exists()]
    if missing:
        raise SystemExit(f"缺少分镜图：{', '.join(missing)}")

    client = Vidu(vidu_token())
    retry_call(client.connect, "连接 Vidu")
    failed: list[str] = []
    for i, (image, prompt) in enumerate(zip(images, prompts), 1):
        if i < args.start:
            continue
        if args.count and i >= args.start + args.count:
            break
        out = image.with_name(f"{image.stem}_原视频.mp4")
        if out.exists() and out.stat().st_size > 0 and not args.force:
            print(f"跳过 {i}/{len(prompts)}：已有 {out.name}")
            continue
        print(f"生成 {i}/{len(prompts)}：{image.name}")
        try:
            uri = upload_image(client, image)
            task = generate_video(client, uri, prompt)
            download_video(wait_task(client, task["id"]), out)
        except ViduError as exc:
            if exc.fatal:
                raise SystemExit(str(exc)) from exc
            print(f"  本条失败，继续下一条：{exc}")
            failed.append(f"{image.name}：{exc}")
            continue
        except TRANSIENT_ERRORS as exc:
            print(f"  本条网络失败，继续下一条：{exc}")
            failed.append(f"{image.name}：网络失败 {exc}")
            continue
        print(f"已写入 {out}")
    if failed:
        print("\n以下分镜没有生成，已完成的片段已保存：")
        for item in failed:
            print(f"  {item}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
