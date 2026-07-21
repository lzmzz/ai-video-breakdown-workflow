from __future__ import annotations

from scripts import douyin_browser_capture


def test_identifies_media_response_without_logging_url_tokens():
    assert douyin_browser_capture.is_media_candidate("media", "application/octet-stream", "")
    assert douyin_browser_capture.is_media_candidate("fetch", "video/mp4", "")
    assert douyin_browser_capture.is_media_candidate("fetch", "audio/mp4", "")
    assert douyin_browser_capture.is_media_candidate(
        "fetch", "application/octet-stream", "v5-dy-ov-experiment.zjcdn.com"
    )
    assert not douyin_browser_capture.is_media_candidate("image", "image/webp", "example.com")


def test_video_payload_requires_nontrivial_media_bytes():
    assert douyin_browser_capture.looks_like_video(b"0" * 1_100_000, "video/mp4")
    assert douyin_browser_capture.looks_like_video(
        b"\x00\x00\x00\x18ftypisom" + b"0" * 200_000,
        "application/octet-stream",
    )
    assert not douyin_browser_capture.looks_like_video(b"<html>blocked</html>", "text/html")


def test_audio_payload_accepts_audio_content_type():
    assert douyin_browser_capture.looks_like_audio(b"0" * 200_000, "audio/mp4")
    assert not douyin_browser_capture.looks_like_audio(b"0" * 200_000, "video/mp4")


def test_candidate_summary_contains_only_host_and_size():
    summary = douyin_browser_capture.candidate_summary(
        "https://video.example/path?token=SECRET", 1234567
    )
    assert summary == {"host": "video.example", "bytes": 1234567}
    assert "SECRET" not in str(summary)
