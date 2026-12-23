"""Tests for Fawri download website backend, security, and public copy rules."""

from __future__ import annotations

import hashlib
import re
import tempfile
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from server import PUBLIC_DIR, create_app


@pytest.fixture()
def isolated_env(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("FAWRI_ADMIN_TOKEN", raising=False)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        db_path = root / "test_releases.db"
        rel_dir = root / "releases"
        rel_dir.mkdir(parents=True, exist_ok=True)
        app = create_app(db_path=db_path, releases_dir=rel_dir)
        yield TestClient(app), rel_dir


def test_home_and_no_model_name_leaks(isolated_env) -> None:
    client, _ = isolated_env
    resp = client.get("/")
    assert resp.status_code == 200
    assert "Fawri" in resp.text
    assert "no-store" in resp.headers.get("cache-control", "")

    forbidden = re.compile(r"\b(gemini|groq|openrouter|whisper|gpt-oss|nemotron)\b", re.I)
    for fname in ("index.html", "app.js", "scene.js", "releases.json"):
        text = (PUBLIC_DIR / fname).read_text(encoding="utf-8")
        assert not forbidden.search(text), f"Leaked model/provider name in {fname}"

    # Root-relative assets work both in Cloudflare Pages and local FastAPI
    for asset_path in ("/styles.css", "/app.js", "/scene.js", "/releases.json"):
        ar = client.get(asset_path)
        assert ar.status_code == 200, f"Missing root asset {asset_path}"


def test_release_crud_upload_and_download_counter(isolated_env) -> None:
    client, rel_dir = isolated_env

    # Empty state
    assert client.get("/api/stats").json()["total_releases"] == 0
    assert client.get("/api/releases/latest").status_code == 404
    assert client.get("/api/download/latest").status_code == 404

    # Create v0.1.0 and upload payload
    res = client.post(
        "/api/releases",
        json={
            "version": "0.1.0",
            "channel": "stable",
            "file_name": "Fawri-v0.1.0-windows.zip",
            "notes_en": "Initial release",
            "notes_ar": "الإصدار الأول",
            "is_latest": True,
        },
    )
    assert res.status_code == 200
    payload = b"PK\x03\x04fake-fawri-zip-content"
    expected_sha = hashlib.sha256(payload).hexdigest()

    up = client.post(
        "/api/releases/upload/0.1.0",
        content=payload,
        headers={"X-Filename": "Fawri-v0.1.0-windows.zip"},
    )
    assert up.status_code == 200
    rel = up.json()["release"]
    assert rel["sha256"] == expected_sha
    assert rel["size_bytes"] == len(payload)
    assert (rel_dir / "Fawri-v0.1.0-windows.zip").exists()

    # Download by version and by latest increments real SQLite counter
    dl1 = client.get("/api/download/0.1.0")
    assert dl1.status_code == 200
    assert dl1.content == payload
    assert client.get("/api/stats").json()["total_downloads"] == 1

    dl2 = client.get("/api/download/latest")
    assert dl2.status_code == 200
    assert dl2.content == payload
    assert client.get("/api/stats").json()["total_downloads"] == 2

    # Add v0.2.0 beta as external URL & set latest via PATCH
    res2 = client.post(
        "/api/releases",
        json={
            "version": "0.2.0-beta.1",
            "channel": "beta",
            "external_url": "https://github.com/madjedar/fawri/releases/download/v0.2.0/Fawri.zip",
            "notes_en": "Beta release",
            "notes_ar": "نسخة تجريبية",
            "is_latest": False,
        },
    )
    assert res2.status_code == 200
    assert client.get("/api/releases/latest").json()["version"] == "0.1.0"

    patch = client.patch("/api/releases/0.2.0-beta.1", json={"is_latest": True})
    assert patch.status_code == 200
    assert client.get("/api/releases/latest").json()["version"] == "0.2.0-beta.1"

    redir = client.get("/api/download/0.2.0-beta.1", follow_redirects=False)
    assert redir.status_code == 302
    assert redir.headers["location"].startswith("https://github.com/madjedar/fawri/")
    assert client.get("/api/stats").json()["total_downloads"] == 3

    # Delete latest promotes remaining release back to latest
    d_res = client.delete("/api/releases/0.2.0-beta.1")
    assert d_res.status_code == 200
    assert client.get("/api/releases/latest").json()["version"] == "0.1.0"

    # Delete v0.1.0 removes its file on disk
    d_res2 = client.delete("/api/releases/0.1.0")
    assert d_res2.status_code == 200
    assert not (rel_dir / "Fawri-v0.1.0-windows.zip").exists()


def test_admin_token_enforcement(isolated_env, monkeypatch: pytest.MonkeyPatch) -> None:
    client, _ = isolated_env
    assert client.get("/healthz").json() == {"ok": True}

    # In production mode without token, writes fail closed (503) instead of open admin
    monkeypatch.setenv("FAWRI_ENV", "production")
    monkeypatch.delenv("FAWRI_ADMIN_TOKEN", raising=False)
    assert client.get("/api/stats").json()["admin_protected"] is True
    assert (
        client.post(
            "/api/releases",
            json={"version": "1.0.0", "external_url": "https://example.com/Fawri-1.0.0.zip"},
        ).status_code
        == 503
    )

    monkeypatch.setenv("FAWRI_ADMIN_TOKEN", "s3cr3t-token-test")
    assert client.get("/api/stats").json()["admin_protected"] is True

    body = {
        "version": "1.0.0",
        "external_url": "https://example.com/Fawri-1.0.0.zip",
    }
    assert client.post("/api/releases", json=body).status_code == 401
    assert client.post("/api/releases", json=body, headers={"X-Admin-Token": "wrong"}).status_code == 401
    ok = client.post("/api/releases", json=body, headers={"X-Admin-Token": "s3cr3t-token-test"})
    assert ok.status_code == 200
    assert client.patch("/api/releases/1.0.0", json={"channel": "beta"}).status_code == 401
    assert client.delete("/api/releases/1.0.0").status_code == 401
    assert (
        client.delete("/api/releases/1.0.0", headers={"X-Admin-Token": "s3cr3t-token-test"}).status_code == 200
    )


def test_validation_and_path_traversal_rejected(isolated_env) -> None:
    client, _ = isolated_env

    # Invalid semver
    assert (
        client.post(
            "/api/releases",
            json={"version": "not-a-semver", "external_url": "https://example.com/a.zip"},
        ).status_code
        == 400
    )
    # Path traversal in file_name
    for bad_name in ("../evil.zip", "sub/evil.zip", "sub\\evil.zip", ".."):
        res = client.post(
            "/api/releases",
            json={"version": "0.3.0", "file_name": bad_name},
        )
        assert res.status_code == 400, f"Expected 400 for {bad_name}, got {res.status_code}"

    # Dangerous URL scheme
    assert (
        client.post(
            "/api/releases",
            json={"version": "0.3.1", "external_url": "javascript:alert(1)"},
        ).status_code
        == 400
    )

    # Path traversal in upload X-Filename
    client.post(
        "/api/releases",
        json={"version": "0.4.0", "file_name": "Fawri-v0.4.0-windows.zip"},
    )
    bad_up = client.post(
        "/api/releases/upload/0.4.0",
        content=b"test",
        headers={"X-Filename": "../escape.zip"},
    )
    assert bad_up.status_code == 400
