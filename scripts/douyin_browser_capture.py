from __future__ import annotations

import argparse
import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse


MIN_VIDEO_BYTES = 1_000_000
KNOWN_MEDIA_HOSTS = ("douyinvod.com", "zjcdn.com", "bytecdn.cn", "byteimg.com")


def is_media_candidate(resource_type: str, content_type: str, host: str) -> bool:
    normalized = content_type.lower()
    known_host = any(host.lower().endswith(suffix) for suffix in KNOWN_MEDIA_HOSTS)
    return (
        resource_type == "media"
        or normalized.startswith("video/")
        or normalized.startswith("audio/")
        or (known_host and "octet-stream" in normalized)
    )


def looks_like_video(body: bytes, content_type: str) -> bool:
    if len(body) < 128_000:
        return False
    normalized = content_type.lower()
    return (
        normalized.startswith("video/") and len(body) >= MIN_VIDEO_BYTES
    ) or b"ftyp" in body[:32]


def looks_like_audio(body: bytes, content_type: str) -> bool:
    return len(body) >= 128_000 and content_type.lower().startswith("audio/")


def probe_stream_types(path: Path) -> set[str]:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=codec_type",
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if result.returncode != 0:
        return set()
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError:
        return set()
    return {
        item.get("codec_type")
        for item in payload.get("streams", [])
        if item.get("codec_type") in {"audio", "video"}
    }


def candidate_summary(url: str, size: int) -> dict[str, str | int]:
    return {"host": urlparse(url).hostname or "unknown", "bytes": size}


def default_mediacrawler_root() -> Path:
    configured = os.environ.get("MEDIACRAWLER_ROOT")
    if configured:
        return Path(configured).expanduser().resolve()
    return Path.home() / "Documents" / "tools" / "MediaCrawler"


async def capture(source: str, output: Path, root: Path) -> Path:
    if not (root / "main.py").is_file():
        raise FileNotFoundError(f"MediaCrawler 未安装：{root}")
    if Path.cwd().resolve() != root.resolve():
        raise RuntimeError("浏览器采集必须从 MediaCrawler 根目录启动。")

    sys.path.insert(0, str(root))
    import config
    from playwright.async_api import async_playwright
    from tools.cdp_browser import CDPBrowserManager

    config.PLATFORM = "dy"
    config.SAVE_LOGIN_STATE = True
    config.CDP_CONNECT_EXISTING = False
    config.AUTO_CLOSE_BROWSER = True
    config.CDP_HEADLESS = False

    output.mkdir(parents=True, exist_ok=True)
    manager = CDPBrowserManager()
    candidate_urls: dict[str, str] = {}
    page = None
    try:
        async with async_playwright() as playwright:
            context = await manager.launch_and_connect(
                playwright=playwright,
                playwright_proxy=None,
                user_agent=None,
                headless=False,
            )
            await manager.add_stealth_script()
            page = await context.new_page()

            def observe_response(response) -> None:
                content_type = response.headers.get("content-type", "")
                host = urlparse(response.url).hostname or ""
                if is_media_candidate(response.request.resource_type, content_type, host):
                    candidate_urls[response.url] = content_type

            page.on("response", observe_response)
            await page.goto(source, wait_until="domcontentloaded", timeout=60_000)
            await page.wait_for_timeout(8_000)
            try:
                media_state = await page.evaluate(
                    """
                    async () => {
                      const video = document.querySelector('video');
                      if (!video) return {src: '', duration: 0};
                      video.muted = true;
                      try { await video.play(); } catch (_) {}
                      video.muted = false;
                      video.volume = 0.01;
                      return {src: video.currentSrc || video.src || '', duration: video.duration || 0};
                    }
                    """
                )
                current_src = media_state.get("src", "") if isinstance(media_state, dict) else ""
                if isinstance(current_src, str) and current_src.startswith("http"):
                    candidate_urls[current_src] = ""
            except Exception:
                pass

            await page.wait_for_timeout(10_000)
            try:
                await page.evaluate(
                    """
                    () => {
                      const video = document.querySelector('video');
                      if (video && Number.isFinite(video.duration) && video.duration > 20) {
                        video.currentTime = Math.min(30, video.duration - 1);
                      }
                    }
                    """
                )
            except Exception:
                pass
            await page.wait_for_timeout(5_000)

            captured: list[tuple[str, bytes, str, set[str]]] = []
            for index, (url, observed_type) in enumerate(list(candidate_urls.items())[:48]):
                try:
                    response = await context.request.get(
                        url,
                        headers={"Referer": page.url},
                        timeout=120_000,
                        fail_on_status_code=False,
                    )
                    if not response.ok:
                        continue
                    body = await response.body()
                    content_type = response.headers.get("content-type", observed_type)
                    if not (
                        looks_like_video(body, content_type)
                        or looks_like_audio(body, content_type)
                    ):
                        continue
                    probe_path = output / f"_media-probe-{index:02}.bin"
                    probe_path.write_bytes(body)
                    stream_types = probe_stream_types(probe_path)
                    probe_path.unlink(missing_ok=True)
                    if not stream_types:
                        if content_type.lower().startswith("video/"):
                            stream_types = {"video"}
                        elif content_type.lower().startswith("audio/"):
                            stream_types = {"audio"}
                    if stream_types:
                        captured.append((url, body, content_type, stream_types))
                except Exception:
                    continue

            if not captured:
                raise RuntimeError("浏览器已打开作品页，但没有捕获到可保存的媒体响应。")

            video_candidates = [item for item in captured if "video" in item[3]]
            if not video_candidates:
                raise RuntimeError("捕获到媒体响应，但其中没有视频流。")
            url, body, content_type, video_streams = max(
                video_candidates, key=lambda item: len(item[1])
            )
            target = output / "source-browser-capture.mp4"
            raw_video = output / "_captured-video.mp4"
            raw_video.write_bytes(body)
            audio_candidates = [item for item in captured if "audio" in item[3] and "video" not in item[3]]
            selected_audio = (
                max(audio_candidates, key=lambda item: len(item[1]))
                if audio_candidates
                else None
            )
            if "audio" in video_streams:
                raw_video.replace(target)
            elif selected_audio is not None:
                raw_audio = output / "_captured-audio.m4a"
                raw_audio.write_bytes(selected_audio[1])
                mux = subprocess.run(
                    [
                        "ffmpeg",
                        "-hide_banner",
                        "-loglevel",
                        "error",
                        "-y",
                        "-i",
                        str(raw_video),
                        "-i",
                        str(raw_audio),
                        "-map",
                        "0:v:0",
                        "-map",
                        "1:a:0",
                        "-c",
                        "copy",
                        "-shortest",
                        str(target),
                    ],
                    capture_output=True,
                )
                raw_video.unlink(missing_ok=True)
                raw_audio.unlink(missing_ok=True)
                if mux.returncode != 0:
                    raise RuntimeError("已捕获视频和音频，但 FFmpeg 合并失败。")
            else:
                raw_video.replace(target)
            report = {
                "source": source,
                "method": "authenticated-browser-media-response",
                "selected": candidate_summary(url, len(body)),
                "selected_audio": (
                    candidate_summary(selected_audio[0], len(selected_audio[1]))
                    if selected_audio is not None
                    else None
                ),
                "candidate_count": len(candidate_urls),
                "captured": [candidate_summary(item[0], len(item[1])) for item in captured],
                "content_type": content_type,
            }
            (output / "browser-capture.json").write_text(
                json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            return target
    finally:
        if page is not None:
            try:
                await page.close()
            except Exception:
                pass
        await manager.cleanup(force=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="通过已登录的 MediaCrawler CDP 浏览器捕获抖音播放媒体。"
    )
    parser.add_argument("--source", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument(
        "--mediacrawler-root", default=str(default_mediacrawler_root())
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        target = asyncio.run(
            capture(
                args.source,
                Path(args.output).expanduser().resolve(),
                Path(args.mediacrawler_root).expanduser().resolve(),
            )
        )
    except Exception as exc:
        print(f"浏览器媒体采集失败：{exc}", file=sys.stderr)
        return 1
    print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
