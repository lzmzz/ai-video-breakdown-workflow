from __future__ import annotations

from types import SimpleNamespace
from pathlib import Path

from scripts import video_pipeline


def test_start_api_reuses_running_service(monkeypatch):
    monkeypatch.setattr(video_pipeline, "api_ready", lambda _: True)
    assert video_pipeline.start_api("http://127.0.0.1:8765") == (None, None)


def test_login_hint_points_to_bridge_without_manual_cookie_copy():
    message = video_pipeline.login_bridge_hint()
    assert "start-douyin-login-bridge.ps1" in message
    assert "douyin-login-bridge-extension" in message
    assert "刷新" in message
    assert "复制 Cookie" not in message


def test_bridge_status_returns_none_for_plain_upstream(monkeypatch):
    monkeypatch.setattr(
        video_pipeline.httpx,
        "get",
        lambda *args, **kwargs: SimpleNamespace(status_code=404),
    )
    assert video_pipeline.bridge_status("http://127.0.0.1:8765") is None


def test_bridge_status_returns_sanitized_state(monkeypatch):
    response = SimpleNamespace(
        status_code=200,
        json=lambda: {
            "bridge": "ready",
            "session": "ready",
            "updated_at": "2026-07-13T12:00:00+00:00",
            "cookie": "must-not-propagate",
        },
    )
    monkeypatch.setattr(video_pipeline.httpx, "get", lambda *args, **kwargs: response)
    assert video_pipeline.bridge_status("http://127.0.0.1:8765") == {
        "bridge": "ready",
        "session": "ready",
        "updated_at": "2026-07-13T12:00:00+00:00",
    }


def test_acquisition_error_adds_login_bridge_guidance():
    message = video_pipeline.acquisition_error_message("抖音接口返回空数据")
    assert "抖音接口返回空数据" in message
    assert "start-douyin-login-bridge.ps1" in message
    assert "Cookie=" not in message


def test_resilient_acquisition_falls_back_to_authenticated_browser(monkeypatch, tmp_path):
    video = tmp_path / "source-browser-capture.mp4"
    video.write_bytes(b"video")
    monkeypatch.setattr(
        video_pipeline,
        "acquire_url",
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("API blocked")),
    )
    monkeypatch.setattr(
        video_pipeline,
        "acquire_browser_capture",
        lambda source, output: (video, {"source_type": "authenticated_browser"}),
    )
    assert video_pipeline.acquire_url_resilient("https://example.com", tmp_path, "api") == (
        video,
        {"source_type": "authenticated_browser"},
    )


def test_resilient_acquisition_reports_both_failures(monkeypatch, tmp_path):
    monkeypatch.setattr(
        video_pipeline,
        "acquire_url",
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("API blocked")),
    )
    monkeypatch.setattr(
        video_pipeline,
        "acquire_browser_capture",
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("browser failed")),
    )
    try:
        video_pipeline.acquire_url_resilient("https://example.com", tmp_path, "api")
    except RuntimeError as exc:
        message = str(exc)
    else:
        raise AssertionError("expected resilient acquisition to fail")
    assert "API blocked" in message
    assert "browser failed" in message


def test_sample_timestamps_cover_the_full_long_video():
    timestamps = video_pipeline.sample_timestamps(600.0, 2.5, max_samples=30)
    assert len(timestamps) == 30
    assert timestamps[0] == 0.0
    assert timestamps[-1] == 600.0
    assert timestamps[15] > 300.0


def test_sample_timestamps_keep_requested_interval_for_short_video():
    timestamps = video_pipeline.sample_timestamps(10.0, 2.5, max_samples=30)
    assert timestamps == [0.0, 2.5, 5.0, 7.5, 10.0]
