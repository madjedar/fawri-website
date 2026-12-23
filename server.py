"""Lightweight FastAPI + SQLite release/version backend for the Fawri download website."""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import sqlite3
import threading
from contextlib import asynccontextmanager, closing
from datetime import date
from pathlib import Path
from typing import Any, AsyncIterator, Literal

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
PUBLIC_DIR = BASE_DIR / "public"
DATA_DIR = Path(os.environ.get("FAWRI_DATA_DIR") or (BASE_DIR / "data"))
RELEASES_DIR = Path(os.environ.get("FAWRI_RELEASES_DIR") or (BASE_DIR / "releases"))
DB_PATH = DATA_DIR / "fawri_releases.db"

_VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(?:-[A-Za-z0-9.]+)?$")


def _load_env_file() -> None:
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        return
    try:
        for raw in env_path.read_text(encoding="utf-8-sig").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip().strip("\"'")
            if k and k not in os.environ and v:
                os.environ[k] = v
    except OSError:
        pass


_load_env_file()


def _safe_filename(name: str) -> str:
    raw = name.strip()
    if (
        not raw
        or ".." in raw
        or any(c in raw for c in ("/", "\\", "\x00"))
        or Path(raw).name != raw
        or raw in {".", ".."}
    ):
        raise HTTPException(status_code=400, detail="Invalid filename.")
    return raw


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class ReleaseStore:
    """Thread-safe SQLite store for app releases, checksums, and real download counts."""

    def __init__(self, db_path: Path, releases_dir: Path) -> None:
        self.db_path = db_path
        self.releases_dir = releases_dir
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.releases_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._lock, closing(self._connect()) as conn, conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS releases (
                    version TEXT PRIMARY KEY,
                    channel TEXT NOT NULL DEFAULT 'stable',
                    os TEXT NOT NULL DEFAULT 'windows',
                    file_name TEXT NOT NULL DEFAULT '',
                    external_url TEXT,
                    size_bytes INTEGER NOT NULL DEFAULT 0,
                    sha256 TEXT NOT NULL DEFAULT '',
                    notes_en TEXT NOT NULL DEFAULT '',
                    notes_ar TEXT NOT NULL DEFAULT '',
                    release_date TEXT NOT NULL,
                    downloads INTEGER NOT NULL DEFAULT 0,
                    is_latest INTEGER NOT NULL DEFAULT 0
                )
                """
            )

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        d = dict(row)
        d["is_latest"] = bool(d["is_latest"])
        d["size_mb"] = round(d["size_bytes"] / (1024 * 1024), 2) if d["size_bytes"] else 0.0
        d["download_url"] = f"/api/download/{d['version']}"
        return d

    def list_releases(self) -> list[dict[str, Any]]:
        with self._lock, closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM releases ORDER BY is_latest DESC, release_date DESC, version DESC"
            ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def get_release(self, version: str) -> dict[str, Any] | None:
        with self._lock, closing(self._connect()) as conn:
            row = conn.execute("SELECT * FROM releases WHERE version = ?", (version,)).fetchone()
        return self._row_to_dict(row) if row else None

    def get_latest(self, channel: str | None = None) -> dict[str, Any] | None:
        with self._lock, closing(self._connect()) as conn:
            if channel:
                row = conn.execute(
                    "SELECT * FROM releases WHERE channel = ? ORDER BY is_latest DESC, release_date DESC, version DESC LIMIT 1",
                    (channel,),
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT * FROM releases ORDER BY is_latest DESC, release_date DESC, version DESC LIMIT 1"
                ).fetchone()
        return self._row_to_dict(row) if row else None

    def upsert_release(
        self,
        *,
        version: str,
        channel: str = "stable",
        os_name: str = "windows",
        file_name: str = "",
        external_url: str | None = None,
        size_bytes: int = 0,
        sha256: str = "",
        notes_en: str = "",
        notes_ar: str = "",
        release_date: str | None = None,
        is_latest: bool = False,
    ) -> dict[str, Any]:
        rel_date = release_date or date.today().isoformat()
        with self._lock, closing(self._connect()) as conn, conn:
            if is_latest:
                conn.execute("UPDATE releases SET is_latest = 0")
            existing = conn.execute("SELECT downloads FROM releases WHERE version = ?", (version,)).fetchone()
            dl_count = int(existing["downloads"]) if existing else 0
            conn.execute(
                """
                INSERT INTO releases (
                    version, channel, os, file_name, external_url, size_bytes, sha256,
                    notes_en, notes_ar, release_date, downloads, is_latest
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(version) DO UPDATE SET
                    channel=excluded.channel,
                    os=excluded.os,
                    file_name=excluded.file_name,
                    external_url=excluded.external_url,
                    size_bytes=excluded.size_bytes,
                    sha256=excluded.sha256,
                    notes_en=excluded.notes_en,
                    notes_ar=excluded.notes_ar,
                    release_date=excluded.release_date,
                    is_latest=excluded.is_latest
                """,
                (
                    version,
                    channel,
                    os_name,
                    file_name,
                    external_url,
                    size_bytes,
                    sha256,
                    notes_en,
                    notes_ar,
                    rel_date,
                    dl_count,
                    1 if is_latest else 0,
                ),
            )
            row = conn.execute("SELECT * FROM releases WHERE version = ?", (version,)).fetchone()
        return self._row_to_dict(row)

    def patch_release(self, version: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        allowed = {"channel", "notes_en", "notes_ar", "external_url", "is_latest", "release_date"}
        clean = {k: v for k, v in updates.items() if k in allowed and v is not None}
        with self._lock, closing(self._connect()) as conn, conn:
            row = conn.execute("SELECT * FROM releases WHERE version = ?", (version,)).fetchone()
            if not row:
                return None
            if clean.get("is_latest"):
                conn.execute("UPDATE releases SET is_latest = 0")
                clean["is_latest"] = 1
            elif "is_latest" in clean:
                clean["is_latest"] = 0
            if clean:
                sets = ", ".join(f"{k} = ?" for k in clean)
                conn.execute(f"UPDATE releases SET {sets} WHERE version = ?", (*clean.values(), version))
            updated = conn.execute("SELECT * FROM releases WHERE version = ?", (version,)).fetchone()
        return self._row_to_dict(updated)

    def delete_release(self, version: str) -> dict[str, Any] | None:
        with self._lock, closing(self._connect()) as conn, conn:
            row = conn.execute("SELECT * FROM releases WHERE version = ?", (version,)).fetchone()
            if not row:
                return None
            data = self._row_to_dict(row)
            conn.execute("DELETE FROM releases WHERE version = ?", (version,))
            if data["is_latest"]:
                nxt = conn.execute(
                    "SELECT version FROM releases ORDER BY release_date DESC, version DESC LIMIT 1"
                ).fetchone()
                if nxt:
                    conn.execute("UPDATE releases SET is_latest = 1 WHERE version = ?", (nxt["version"],))
            still_used = False
            if data["file_name"]:
                still_used = bool(
                    conn.execute(
                        "SELECT 1 FROM releases WHERE file_name = ? LIMIT 1",
                        (data["file_name"],),
                    ).fetchone()
                )
        if data["file_name"] and not still_used:
            fpath = (self.releases_dir / Path(data["file_name"]).name).resolve()
            if fpath.parent == self.releases_dir.resolve() and fpath.exists():
                try:
                    fpath.unlink()
                except OSError:
                    pass
        return data

    def increment_downloads(self, version: str) -> dict[str, Any] | None:
        with self._lock, closing(self._connect()) as conn, conn:
            row = conn.execute("SELECT * FROM releases WHERE version = ?", (version,)).fetchone()
            if not row:
                return None
            conn.execute("UPDATE releases SET downloads = downloads + 1 WHERE version = ?", (version,))
            updated = conn.execute("SELECT * FROM releases WHERE version = ?", (version,)).fetchone()
        return self._row_to_dict(updated)

    def stats(self) -> dict[str, Any]:
        with self._lock, closing(self._connect()) as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt, COALESCE(SUM(downloads), 0) AS total_dl FROM releases").fetchone()
        latest = self.get_latest()
        return {
            "total_releases": int(row["cnt"]),
            "total_downloads": int(row["total_dl"]),
            "latest": latest,
        }


class ReleaseCreate(BaseModel):
    version: str = Field(min_length=1, max_length=32)
    channel: Literal["stable", "beta"] = "stable"
    os: Literal["windows"] = "windows"
    file_name: str = Field(default="", max_length=180)
    external_url: str | None = Field(default=None, max_length=600)
    notes_en: str = Field(default="", max_length=2500)
    notes_ar: str = Field(default="", max_length=2500)
    release_date: str | None = Field(default=None, max_length=20)
    is_latest: bool = False


class WaitlistProxyRequest(BaseModel):
    email: str = Field(min_length=5, max_length=180)
    note: str = Field(default="", max_length=300)


class ReleasePatch(BaseModel):
    channel: Literal["stable", "beta"] | None = None
    external_url: str | None = Field(default=None, max_length=600)
    notes_en: str | None = Field(default=None, max_length=2500)
    notes_ar: str | None = Field(default=None, max_length=2500)
    release_date: str | None = Field(default=None, max_length=20)
    is_latest: bool | None = None


def _validate_version(version: str) -> str:
    clean = version.strip().lstrip("v")
    if not _VERSION_RE.match(clean):
        raise HTTPException(status_code=400, detail="Use semantic version format like 0.2.0 or 1.0.0-beta.1.")
    return clean


def _validate_url(url: str | None) -> str | None:
    if not url:
        return None
    u = url.strip()
    if not u.startswith(("https://", "http://")):
        raise HTTPException(status_code=400, detail="External download URL must start with https:// or http://.")
    return u


def _is_production() -> bool:
    return os.environ.get("FAWRI_ENV", "").strip().lower() == "production"


def _require_admin(request: Request) -> None:
    token = os.environ.get("FAWRI_ADMIN_TOKEN", "").strip()
    if not token:
        if _is_production():
            raise HTTPException(
                status_code=503,
                detail="Admin writes disabled: set FAWRI_ADMIN_TOKEN in the server environment.",
            )
        return
    provided = request.headers.get("x-admin-token", "").strip()
    if not provided or not hmac.compare_digest(provided, token):
        raise HTTPException(status_code=401, detail="Invalid or missing X-Admin-Token header.")


def create_app(db_path: Path | None = None, releases_dir: Path | None = None) -> FastAPI:
    store = ReleaseStore(db_path or DB_PATH, releases_dir or RELEASES_DIR)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        yield

    app = FastAPI(title="Fawri Download Portal", version="1.0.0", docs_url=None, redoc_url=None, lifespan=lifespan)
    app.state.store = store

    @app.middleware("http")
    async def no_cache_ui(request: Request, call_next: Any) -> Response:
        resp = await call_next(request)
        if request.url.path == "/" or request.url.path.startswith("/static/") or request.url.path.endswith((".js", ".css")):
            resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        return resp

    if PUBLIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(PUBLIC_DIR)), name="static")
        assets_dir = PUBLIC_DIR / "assets"
        if assets_dir.exists():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/styles.css")
    async def root_styles() -> FileResponse:
        return FileResponse(PUBLIC_DIR / "styles.css", media_type="text/css")

    @app.get("/app.js")
    async def root_app_js() -> FileResponse:
        return FileResponse(PUBLIC_DIR / "app.js", media_type="application/javascript")

    @app.get("/scene.js")
    async def root_scene_js() -> FileResponse:
        return FileResponse(PUBLIC_DIR / "scene.js", media_type="application/javascript")

    @app.get("/releases.json")
    async def root_releases_json() -> FileResponse:
        return FileResponse(PUBLIC_DIR / "releases.json", media_type="application/json")

    @app.get("/healthz")
    async def healthz() -> dict[str, bool]:
        return {"ok": True}

    @app.post("/api/waitlist")
    async def api_waitlist_proxy(req: WaitlistProxyRequest) -> dict[str, Any]:
        cloud_url = os.environ.get("FAWRI_CLOUD_URL", "https://web-production-3257b4bf.up.railway.app").strip().rstrip("/")
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    f"{cloud_url}/api/waitlist",
                    json={"email": req.email.strip(), "source": "website", "note": req.note.strip()},
                )
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=503,
                detail="Waitlist server is temporarily offline. Please try again soon.",
            ) from exc
        data = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=str(data.get("detail") or "Request failed."))
        return data

    @app.get("/")
    async def home() -> FileResponse:
        return FileResponse(PUBLIC_DIR / "index.html")

    @app.get("/api/stats")
    async def api_stats() -> dict[str, Any]:
        return {
            **store.stats(),
            "admin_protected": bool(os.environ.get("FAWRI_ADMIN_TOKEN", "").strip()) or _is_production(),
        }

    @app.get("/api/releases")
    async def api_list_releases() -> dict[str, Any]:
        return {"releases": store.list_releases()}

    @app.get("/api/releases/latest")
    async def api_latest_release(channel: str | None = None) -> dict[str, Any]:
        rel = store.get_latest(channel=channel)
        if not rel:
            raise HTTPException(status_code=404, detail="No releases published yet.")
        return rel

    def _serve_download(rel: dict[str, Any]) -> Response:
        clean_ver = rel["version"]
        if rel.get("external_url"):
            store.increment_downloads(clean_ver)
            return RedirectResponse(url=rel["external_url"], status_code=302)
        fname = _safe_filename(rel.get("file_name") or "")
        fpath = (store.releases_dir / fname).resolve()
        if fpath.parent != store.releases_dir.resolve() or not fpath.exists():
            raise HTTPException(status_code=404, detail=f"Release file '{fname}' is missing on disk.")
        store.increment_downloads(clean_ver)
        return FileResponse(
            path=str(fpath),
            filename=fname,
            media_type="application/octet-stream",
        )

    @app.get("/api/download/latest")
    async def api_download_latest(channel: str | None = None) -> Response:
        rel = store.get_latest(channel=channel)
        if not rel:
            raise HTTPException(status_code=404, detail="No releases published yet.")
        return _serve_download(rel)

    @app.get("/api/download/{version}")
    async def api_download(version: str) -> Response:
        clean_ver = _validate_version(version)
        rel = store.get_release(clean_ver)
        if not rel:
            raise HTTPException(status_code=404, detail=f"Version v{clean_ver} not found.")
        return _serve_download(rel)

    @app.post("/api/releases")
    async def api_create_release(req: ReleaseCreate, request: Request) -> dict[str, Any]:
        _require_admin(request)
        clean_ver = _validate_version(req.version)
        ext_url = _validate_url(req.external_url)
        fname = _safe_filename(req.file_name) if req.file_name.strip() else ""
        if not ext_url and not fname:
            raise HTTPException(status_code=400, detail="Provide either a local file_name in releases/ or an external_url.")
        size_bytes = 0
        sha256 = ""
        if fname:
            fpath = (store.releases_dir / fname).resolve()
            if fpath.parent == store.releases_dir.resolve() and fpath.exists():
                size_bytes = fpath.stat().st_size
                sha256 = _sha256_file(fpath)
        saved = store.upsert_release(
            version=clean_ver,
            channel=req.channel,
            os_name=req.os,
            file_name=fname,
            external_url=ext_url,
            size_bytes=size_bytes,
            sha256=sha256,
            notes_en=req.notes_en.strip(),
            notes_ar=req.notes_ar.strip(),
            release_date=req.release_date,
            is_latest=req.is_latest or (store.get_latest() is None),
        )
        return {"release": saved}

    @app.post("/api/releases/upload/{version}")
    async def api_upload_release_file(version: str, request: Request) -> dict[str, Any]:
        _require_admin(request)
        clean_ver = _validate_version(version)
        rel = store.get_release(clean_ver)
        if not rel:
            raise HTTPException(status_code=404, detail="Create the release metadata first.")
        raw_name = request.headers.get("x-filename") or f"Fawri-v{clean_ver}-windows.zip"
        fname = _safe_filename(raw_name)
        body = await request.body()
        if not body:
            raise HTTPException(status_code=400, detail="Empty upload body.")
        if len(body) > 200 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Max upload size is 200 MB.")
        fpath = (store.releases_dir / fname).resolve()
        if fpath.parent != store.releases_dir.resolve():
            raise HTTPException(status_code=400, detail="Invalid upload target.")
        fpath.write_bytes(body)
        sha256 = hashlib.sha256(body).hexdigest()
        saved = store.upsert_release(
            version=clean_ver,
            channel=rel["channel"],
            os_name=rel["os"],
            file_name=fname,
            external_url=None,
            size_bytes=len(body),
            sha256=sha256,
            notes_en=rel["notes_en"],
            notes_ar=rel["notes_ar"],
            release_date=rel["release_date"],
            is_latest=rel["is_latest"],
        )
        return {"release": saved}

    @app.patch("/api/releases/{version}")
    async def api_patch_release(version: str, patch: ReleasePatch, request: Request) -> dict[str, Any]:
        _require_admin(request)
        clean_ver = _validate_version(version)
        updates = patch.model_dump(exclude_none=True)
        if "external_url" in updates:
            updates["external_url"] = _validate_url(updates["external_url"])
        updated = store.patch_release(clean_ver, updates)
        if not updated:
            raise HTTPException(status_code=404, detail=f"Version v{clean_ver} not found.")
        return {"release": updated}

    @app.delete("/api/releases/{version}")
    async def api_delete_release(version: str, request: Request) -> dict[str, Any]:
        _require_admin(request)
        clean_ver = _validate_version(version)
        removed = store.delete_release(clean_ver)
        if not removed:
            raise HTTPException(status_code=404, detail=f"Version v{clean_ver} not found.")
        return {"ok": True, "deleted": clean_ver}

    return app


app = create_app()
