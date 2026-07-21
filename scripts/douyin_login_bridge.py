from __future__ import annotations

import json
import os
import secrets
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request, Response


ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / ".tools" / "Douyin_TikTok_Download_API"
MAX_BODY_BYTES = 64 * 1024

if not UPSTREAM.is_dir():
    raise RuntimeError(
        "Douyin_TikTok_Download_API 未安装，请先运行 scripts/setup-video-intelligence.ps1"
    )

sys.path.insert(0, str(UPSTREAM))

from app.main import app as upstream_app  # noqa: E402
from crawlers.douyin.web import web_crawler  # noqa: E402


_expected_token = os.environ.get("DOUYIN_BRIDGE_TOKEN", "")
_updated_at: str | None = None
app = FastAPI(title="Local Douyin Login Bridge", docs_url=None, redoc_url=None)


def set_douyin_cookie(cookie: str) -> None:
    """Update the upstream crawler's process-local Cookie without persisting it."""
    global _updated_at
    web_crawler.config["TokenManager"]["douyin"]["headers"]["Cookie"] = cookie
    _updated_at = datetime.now(UTC).isoformat(timespec="seconds")


def _parse_cookie_payload(body: bytes) -> str:
    try:
        payload: Any = json.loads(body)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise HTTPException(status_code=400, detail="invalid request") from None
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="invalid request")
    cookie = payload.get("cookie")
    if not isinstance(cookie, str) or not cookie.strip():
        raise HTTPException(status_code=400, detail="invalid request")
    if len(cookie.encode("utf-8")) > MAX_BODY_BYTES:
        raise HTTPException(status_code=413, detail="request too large")
    return cookie


@app.get("/local-auth/status")
async def local_auth_status() -> dict[str, str | None]:
    return {
        "bridge": "ready",
        "session": "ready" if _updated_at else "waiting",
        "updated_at": _updated_at,
    }


@app.post("/local-auth/douyin", status_code=204)
async def update_local_douyin_session(
    request: Request,
    x_douyin_bridge_token: str | None = Header(default=None),
) -> Response:
    if (
        not _expected_token
        or not x_douyin_bridge_token
        or not secrets.compare_digest(x_douyin_bridge_token, _expected_token)
    ):
        raise HTTPException(status_code=401, detail="invalid bridge token")

    content_length = request.headers.get("content-length")
    if content_length:
        try:
            if int(content_length) > MAX_BODY_BYTES:
                raise HTTPException(status_code=413, detail="request too large")
        except ValueError:
            raise HTTPException(status_code=400, detail="invalid request") from None

    body = await request.body()
    if len(body) > MAX_BODY_BYTES:
        raise HTTPException(status_code=413, detail="request too large")
    set_douyin_cookie(_parse_cookie_payload(body))
    return Response(status_code=204)


# Keep this mount last so the local-auth routes above take precedence.
app.mount("/", upstream_app)
