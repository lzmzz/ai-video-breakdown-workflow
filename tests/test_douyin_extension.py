from __future__ import annotations

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXTENSION = ROOT / "tools" / "douyin-login-bridge-extension"
MANIFEST = EXTENSION / "manifest.json"
POPUP_JS = EXTENSION / "popup.js"
POPUP_HTML = EXTENSION / "popup.html"


def test_manifest_has_only_expected_permissions():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert manifest["manifest_version"] == 3
    assert set(manifest["permissions"]) == {"cookies"}
    assert set(manifest["host_permissions"]) == {
        "https://*.douyin.com/*",
        "http://127.0.0.1:8765/*",
    }
    assert "background" not in manifest
    assert manifest["action"]["default_popup"] == "popup.html"


def test_extension_has_no_cookie_persistence_copy_or_external_webhook():
    source = POPUP_JS.read_text(encoding="utf-8")
    assert "chrome.storage" not in source
    assert "clipboard" not in source.lower()
    assert "localStorage" not in source
    assert "sessionStorage" not in source
    assert "download" not in source.lower()
    assert "http://127.0.0.1:8765/local-auth/douyin" in source
    assert not re.search(r"https?://(?!127\.0\.0\.1:8765)", source)


def test_extension_requires_an_explicit_click_and_discards_inputs():
    source = POPUP_JS.read_text(encoding="utf-8")
    assert 'addEventListener("click"' in source
    assert 'chrome.cookies.getAll({ domain: ".douyin.com" })' in source
    assert 'cookie = ""' in source
    assert 'tokenInput.value = ""' in source


def test_popup_has_no_inline_script_or_remote_asset():
    html = POPUP_HTML.read_text(encoding="utf-8")
    assert '<script src="popup.js"></script>' in html
    assert not re.search(r"<(?:script|link)[^>]+https?://", html)
