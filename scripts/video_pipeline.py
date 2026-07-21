from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import cv2
import numpy as np
import httpx
from scenedetect import SceneManager, open_video
from scenedetect.detectors import ContentDetector


ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / ".tools" / "Douyin_TikTok_Download_API"
DEFAULT_API = "http://127.0.0.1:8765"
DEFAULT_MEDIACRAWLER = Path.home() / "Documents" / "tools" / "MediaCrawler"


def safe_slug(value: str) -> str:
    value = re.sub(r"https?://", "", value, flags=re.I)
    value = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff]+", "-", value).strip("-")
    return value[:48] or "video"


def ensure_tool(name: str) -> None:
    if shutil.which(name) is None:
        raise RuntimeError(f"缺少 {name}，请先安装并加入 PATH。")


def api_ready(base_url: str) -> bool:
    try:
        response = httpx.get(f"{base_url}/openapi.json", timeout=2)
        return response.status_code == 200
    except httpx.HTTPError:
        return False


def bridge_status(base_url: str) -> dict[str, Any] | None:
    """Return only non-sensitive bridge state when the local wrapper is running."""
    try:
        response = httpx.get(f"{base_url}/local-auth/status", timeout=2)
        if response.status_code != 200:
            return None
        payload = response.json()
    except (httpx.HTTPError, ValueError, TypeError):
        return None
    if not isinstance(payload, dict) or payload.get("bridge") != "ready":
        return None
    return {
        "bridge": payload.get("bridge"),
        "session": payload.get("session"),
        "updated_at": payload.get("updated_at"),
    }


def login_bridge_hint() -> str:
    if os.name != "nt":
        return (
            "macOS 当前未提供一键登录桥；请只处理公开内容，或按 "
            "docs/login-fallback.md 自行配置本人有权访问内容的浏览器回退。"
        )
    return (
        "请先运行 scripts/start-douyin-login-bridge.ps1，加载 "
        "tools/douyin-login-bridge-extension，在已登录的抖音页面刷新后连接一次，"
        "再重新执行本命令。"
    )


def acquisition_error_message(reason: str) -> str:
    return f"{reason}\n{login_bridge_hint()}"


def start_api(base_url: str) -> tuple[subprocess.Popen[bytes] | None, Any | None]:
    if api_ready(base_url):
        return None, None
    if not UPSTREAM.exists():
        raise RuntimeError("采集器未安装：缺少 .tools/Douyin_TikTok_Download_API")
    log_dir = ROOT / "workspace" / "_logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_handle = (log_dir / "source-api.log").open("ab")
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(urlparse(base_url).port or 8765),
        ],
        cwd=UPSTREAM,
        stdout=log_handle,
        stderr=subprocess.STDOUT,
        creationflags=flags,
    )
    for _ in range(30):
        if process.poll() is not None:
            log_handle.close()
            raise RuntimeError("采集 API 启动失败，请查看 workspace/_logs/source-api.log")
        if api_ready(base_url):
            return process, log_handle
        time.sleep(1)
    process.terminate()
    log_handle.close()
    raise RuntimeError("采集 API 启动超时，请查看 workspace/_logs/source-api.log")


def stop_api(process: subprocess.Popen[bytes] | None, log_handle: Any | None) -> None:
    if process is not None:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
    if log_handle is not None:
        log_handle.close()


def update_cookie(client: httpx.Client) -> None:
    cookie = os.getenv("DOUYIN_COOKIE")
    if not cookie:
        return
    response = client.post(
        "/api/hybrid/update_cookie",
        json={"service": "douyin", "cookie": cookie},
    )
    response.raise_for_status()


def acquire_url(source: str, output: Path, api_base: str) -> tuple[Path, dict[str, Any]]:
    try:
        with httpx.Client(base_url=api_base, timeout=120, follow_redirects=True) as client:
            update_cookie(client)
            metadata_response = client.get(
                "/api/hybrid/video_data", params={"url": source, "minimal": "false"}
            )
            metadata_response.raise_for_status()
            metadata = metadata_response.json()
            (output / "source-metadata.json").write_text(
                json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
            )

            with client.stream(
                "GET",
                "/api/download",
                params={"url": source, "prefix": "false", "with_watermark": "false"},
            ) as response:
                response.raise_for_status()
                content_type = response.headers.get("content-type", "")
                if "json" in content_type:
                    raise RuntimeError(acquisition_error_message("视频下载接口没有返回媒体文件。"))
                disposition = response.headers.get("content-disposition", "")
                match = re.search(r'filename="?([^";]+)', disposition)
                suffix = ".zip" if "zip" in content_type else ".mp4"
                filename = match.group(1) if match else f"source{suffix}"
                filename = Path(filename).name
                video_path = output / filename
                with video_path.open("wb") as file:
                    for chunk in response.iter_bytes():
                        file.write(chunk)
    except httpx.HTTPStatusError as exc:
        raise RuntimeError(
            acquisition_error_message(
                f"抖音采集接口返回 HTTP {exc.response.status_code}，当前登录态可能缺失或已过期。"
            )
        ) from None
    except httpx.HTTPError as exc:
        raise RuntimeError(
            acquisition_error_message(f"无法连接抖音采集接口：{type(exc).__name__}")
        ) from None
    return video_path, metadata


def acquire_browser_capture(source: str, output: Path) -> tuple[Path, dict[str, Any]]:
    mediacrawler = Path(
        os.environ.get("MEDIACRAWLER_ROOT", str(DEFAULT_MEDIACRAWLER))
    ).expanduser().resolve()
    python = (
        mediacrawler / ".venv" / "Scripts" / "python.exe"
        if os.name == "nt"
        else mediacrawler / ".venv" / "bin" / "python"
    )
    adapter = ROOT / "scripts" / "douyin_browser_capture.py"
    if not python.is_file() or not (mediacrawler / "main.py").is_file():
        raise RuntimeError(f"MediaCrawler 浏览器采集环境不可用：{mediacrawler}")

    try:
        result = subprocess.run(
            [
                str(python),
                str(adapter),
                "--source",
                source,
                "--output",
                str(output),
                "--mediacrawler-root",
                str(mediacrawler),
            ],
            cwd=mediacrawler,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=900,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError("已登录浏览器媒体采集超时。") from None

    (output / "browser-capture.log").write_text(
        f"{result.stdout}\n{result.stderr}", encoding="utf-8"
    )
    if result.returncode != 0:
        raise RuntimeError("已登录浏览器媒体采集失败，请查看 browser-capture.log。")

    video_path = output / "source-browser-capture.mp4"
    if not video_path.is_file() or video_path.stat().st_size == 0:
        raise RuntimeError("浏览器采集进程已结束，但没有生成视频文件。")
    metadata = {
        "source_type": "authenticated_browser_media_response",
        "source": source,
        "capture_report": "browser-capture.json",
    }
    (output / "source-metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return video_path, metadata


def acquire_url_resilient(
    source: str, output: Path, api_base: str
) -> tuple[Path, dict[str, Any]]:
    try:
        return acquire_url(source, output, api_base)
    except Exception as api_error:
        print(
            "常规抖音接口受限，自动切换到已登录浏览器媒体采集。",
            file=sys.stderr,
        )
        try:
            return acquire_browser_capture(source, output)
        except Exception as browser_error:
            raise RuntimeError(
                "所有采集路径均失败。\n"
                f"常规接口：{api_error}\n"
                f"浏览器采集：{browser_error}"
            ) from None


def copy_local(source: str, output: Path) -> tuple[Path, dict[str, Any]]:
    source_path = Path(source).expanduser().resolve()
    if not source_path.is_file():
        raise FileNotFoundError(source_path)
    target = output / f"source{source_path.suffix.lower()}"
    shutil.copy2(source_path, target)
    metadata = {"source_type": "local", "original_path": str(source_path)}
    (output / "source-metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return target, metadata


def probe_video(video_path: Path) -> dict[str, Any]:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration,size,bit_rate:stream=index,codec_type,codec_name,width,height,r_frame_rate",
            "-of",
            "json",
            str(video_path),
        ],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return json.loads(result.stdout)


def extract_audio(video_path: Path, output: Path) -> Path:
    audio_path = output / "audio.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(video_path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-c:a",
            "pcm_s16le",
            str(audio_path),
        ],
        check=True,
        capture_output=True,
    )
    return audio_path


def srt_time(seconds: float) -> str:
    milliseconds = max(0, round(seconds * 1000))
    hours, milliseconds = divmod(milliseconds, 3_600_000)
    minutes, milliseconds = divmod(milliseconds, 60_000)
    secs, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{milliseconds:03}"


def transcribe(audio_path: Path, output: Path, model_name: str, device: str, language: str) -> dict[str, Any]:
    import ctranslate2
    from faster_whisper import WhisperModel

    selected = device
    if device == "auto":
        selected = "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"
    compute_type = "float16" if selected == "cuda" else "int8"
    try:
        model = WhisperModel(model_name, device=selected, compute_type=compute_type)
        segments_iter, info = model.transcribe(
            str(audio_path), language=None if language == "auto" else language, vad_filter=True
        )
        segments = list(segments_iter)
    except Exception as exc:
        if selected != "cuda":
            raise
        print(f"CUDA 转写不可用，回退 CPU：{exc}", file=sys.stderr)
        selected, compute_type = "cpu", "int8"
        model = WhisperModel(model_name, device=selected, compute_type=compute_type)
        segments_iter, info = model.transcribe(
            str(audio_path), language=None if language == "auto" else language, vad_filter=True
        )
        segments = list(segments_iter)

    rows = [
        {"start": item.start, "end": item.end, "text": item.text.strip()}
        for item in segments
        if item.text.strip()
    ]
    (output / "transcript.txt").write_text(
        "\n".join(row["text"] for row in rows), encoding="utf-8"
    )
    with (output / "transcript.srt").open("w", encoding="utf-8") as file:
        for index, row in enumerate(rows, start=1):
            file.write(
                f"{index}\n{srt_time(row['start'])} --> {srt_time(row['end'])}\n{row['text']}\n\n"
            )
    transcript = {
        "language": info.language,
        "language_probability": info.language_probability,
        "device": selected,
        "compute_type": compute_type,
        "model": model_name,
        "segments": rows,
    }
    (output / "transcript.json").write_text(
        json.dumps(transcript, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return transcript


def save_frame(video_path: Path, timestamp: float, target: Path) -> bool:
    result = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-ss",
            f"{timestamp:.3f}",
            "-i",
            str(video_path),
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(target),
        ],
        capture_output=True,
    )
    return result.returncode == 0 and target.is_file()


def sample_timestamps(
    duration: float, sample_seconds: float, max_samples: int = 30
) -> list[float]:
    interval = max(sample_seconds, 0.5)
    if duration <= 0:
        return [0.0]
    if max_samples < 2:
        return [0.0]
    if duration > interval * (max_samples - 1):
        return [duration * index / (max_samples - 1) for index in range(max_samples)]
    values: list[float] = []
    current = 0.0
    while current <= duration:
        values.append(current)
        current += interval
    if values[-1] < duration and len(values) < max_samples:
        values.append(duration)
    return values


def extract_frames(video_path: Path, output: Path, threshold: float, sample_seconds: float) -> list[dict[str, Any]]:
    frames_dir = output / "frames"
    frames_dir.mkdir(exist_ok=True)
    video = open_video(str(video_path))
    manager = SceneManager()
    manager.add_detector(ContentDetector(threshold=threshold))
    manager.detect_scenes(video=video)
    scenes = manager.get_scene_list(start_in_scene=True)

    duration_result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(video_path),
        ],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    duration = float(duration_result.stdout.strip())
    timestamps: list[tuple[str, float]] = []
    for start, end in scenes[:40]:
        midpoint = (start.seconds + end.seconds) / 2
        timestamps.append(("scene", midpoint))
    if not timestamps:
        timestamps.append(("scene", 0.0))
    for timestamp in sample_timestamps(duration, sample_seconds, max_samples=30):
        timestamps.append(("sample", timestamp))

    seen: set[int] = set()
    manifest: list[dict[str, Any]] = []
    for kind, timestamp in sorted(timestamps, key=lambda item: item[1]):
        key = round(timestamp * 2)
        if key in seen:
            continue
        seen.add(key)
        filename = f"{len(manifest) + 1:03}_{timestamp:08.2f}s_{kind}.jpg"
        if save_frame(video_path, timestamp, frames_dir / filename):
            manifest.append({"file": f"frames/{filename}", "time": timestamp, "kind": kind})
    (output / "frames.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    make_contact_sheet(output, manifest)
    return manifest


def make_contact_sheet(output: Path, frames: list[dict[str, Any]]) -> None:
    images = []
    for item in frames[:24]:
        raw = np.fromfile(output / item["file"], dtype=np.uint8)
        image = cv2.imdecode(raw, cv2.IMREAD_COLOR)
        if image is None:
            continue
        image = cv2.resize(image, (240, 426))
        cv2.putText(
            image,
            f"{item['time']:.1f}s",
            (8, 28),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )
        images.append(image)
    if not images:
        return
    columns = 4
    blank = images[0] * 0
    while len(images) % columns:
        images.append(blank.copy())
    rows = [cv2.hconcat(images[i : i + columns]) for i in range(0, len(images), columns)]
    ok, encoded = cv2.imencode(".jpg", cv2.vconcat(rows))
    if ok:
        encoded.tofile(output / "contact-sheet.jpg")


def write_analysis_input(
    output: Path,
    source: str,
    probe: dict[str, Any],
    transcript: dict[str, Any] | None,
    frames: list[dict[str, Any]],
) -> None:
    transcript_text = "（未执行语音转写）"
    if transcript:
        transcript_text = "\n".join(
            f"[{row['start']:.2f}-{row['end']:.2f}] {row['text']}"
            for row in transcript["segments"]
        )
    document = f"""# 视频分析证据包

## 来源

- 输入：{source}
- 生成时间：{datetime.now().astimezone().isoformat(timespec='seconds')}
- 媒体探测：见 `media-probe.json`
- 平台元数据：见 `source-metadata.json`
- 联系表：`contact-sheet.jpg`
- 关键帧数量：{len(frames)}

## 时间轴字幕

{transcript_text}

## 分析要求

使用 `$analyze-viral-video` 时必须同时查看元数据、时间轴字幕、联系表和必要的原始关键帧；区分观察、推断和未知信息，并输出跨赛道原创脚本。
"""
    (output / "analysis-input.md").write_text(document, encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="采集并标准化短视频分析证据包。")
    parser.add_argument("--source", required=True, help="视频链接、分享文本或本地视频路径")
    parser.add_argument("--output", help="输出目录；默认写入 workspace/<时间-名称>")
    parser.add_argument("--api-base", default=DEFAULT_API)
    parser.add_argument("--model", default="small", help="faster-whisper 模型，默认 small")
    parser.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    parser.add_argument("--language", default="zh", help="语言代码或 auto")
    parser.add_argument("--scene-threshold", type=float, default=27.0)
    parser.add_argument("--sample-seconds", type=float, default=2.5)
    parser.add_argument("--skip-transcript", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    ensure_tool("ffmpeg")
    ensure_tool("ffprobe")
    output = (
        Path(args.output).expanduser().resolve()
        if args.output
        else ROOT
        / "workspace"
        / f"{datetime.now():%Y%m%d-%H%M%S}-{safe_slug(args.source)}"
    )
    output.mkdir(parents=True, exist_ok=False)
    process = log_handle = None
    try:
        if re.match(r"https?://", args.source, flags=re.I) or "http" in args.source:
            process, log_handle = start_api(args.api_base)
            video_path, _ = acquire_url_resilient(args.source, output, args.api_base)
        else:
            video_path, _ = copy_local(args.source, output)
        if video_path.suffix.lower() == ".zip":
            raise RuntimeError("输入解析为图集；当前版本仅自动分析视频。")
        probe = probe_video(video_path)
        (output / "media-probe.json").write_text(
            json.dumps(probe, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        audio_path = extract_audio(video_path, output)
        transcript = None
        if not args.skip_transcript:
            transcript = transcribe(
                audio_path, output, args.model, args.device, args.language
            )
        frames = extract_frames(
            video_path, output, args.scene_threshold, args.sample_seconds
        )
        write_analysis_input(output, args.source, probe, transcript, frames)
        print(output)
        return 0
    except Exception as exc:
        (output / "ERROR.txt").write_text(str(exc), encoding="utf-8")
        print(f"处理失败：{exc}", file=sys.stderr)
        return 1
    finally:
        stop_api(process, log_handle)


if __name__ == "__main__":
    raise SystemExit(main())
