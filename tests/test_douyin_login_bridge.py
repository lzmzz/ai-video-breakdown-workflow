from __future__ import annotations

import importlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


FAKE_COOKIE = "sessionid=TEST_ONLY_DO_NOT_USE"
TOKEN = "test-token"
ROOT = Path(__file__).resolve().parents[1]
UPSTREAM_CONFIG = (
    ROOT
    / ".tools"
    / "Douyin_TikTok_Download_API"
    / "crawlers"
    / "douyin"
    / "web"
    / "config.yaml"
)


@pytest.fixture()
def bridge(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DOUYIN_BRIDGE_TOKEN", TOKEN)
    module = importlib.import_module("scripts.douyin_login_bridge")
    original = module.web_crawler.config["TokenManager"]["douyin"]["headers"]["Cookie"]
    yield module
    module.web_crawler.config["TokenManager"]["douyin"]["headers"]["Cookie"] = original


@pytest.fixture()
def client(bridge):
    return TestClient(bridge.app)


def auth_headers(token: str = TOKEN) -> dict[str, str]:
    return {"X-Douyin-Bridge-Token": token}


def test_rejects_wrong_token_without_echoing_cookie(client: TestClient):
    response = client.post(
        "/local-auth/douyin",
        headers=auth_headers("wrong"),
        json={"cookie": FAKE_COOKIE},
    )
    assert response.status_code == 401
    assert FAKE_COOKIE not in response.text


def test_updates_cookie_in_memory(client: TestClient, bridge):
    response = client.post(
        "/local-auth/douyin",
        headers=auth_headers(),
        json={"cookie": FAKE_COOKIE},
    )
    assert response.status_code == 204
    assert response.content == b""
    assert (
        bridge.web_crawler.config["TokenManager"]["douyin"]["headers"]["Cookie"]
        == FAKE_COOKIE
    )


def test_does_not_write_cookie_to_upstream_config(client: TestClient):
    before = UPSTREAM_CONFIG.read_bytes()
    response = client.post(
        "/local-auth/douyin",
        headers=auth_headers(),
        json={"cookie": FAKE_COOKIE},
    )
    assert response.status_code == 204
    assert UPSTREAM_CONFIG.read_bytes() == before
    assert FAKE_COOKIE.encode() not in before


@pytest.mark.parametrize(
    "body",
    [b"not-json", b"{}", b'{"cookie": 123}', b'{"cookie": ""}'],
)
def test_rejects_invalid_body_without_echoing_it(client: TestClient, body: bytes):
    response = client.post(
        "/local-auth/douyin",
        headers={**auth_headers(), "Content-Type": "application/json"},
        content=body,
    )
    assert response.status_code == 400
    assert FAKE_COOKIE not in response.text


def test_rejects_oversized_request(client: TestClient):
    response = client.post(
        "/local-auth/douyin",
        headers=auth_headers(),
        json={"cookie": "x" * (64 * 1024)},
    )
    assert response.status_code == 413


def test_status_never_returns_cookie(client: TestClient):
    client.post(
        "/local-auth/douyin",
        headers=auth_headers(),
        json={"cookie": FAKE_COOKIE},
    )
    response = client.get("/local-auth/status")
    assert response.status_code == 200
    assert response.json()["session"] == "ready"
    assert FAKE_COOKIE not in response.text
