# Fawri Download Website (`fawri-website`)

Bilingual (English / Arabic RTL) download website for **Fawri** featuring a 3D frosted pearl-silver glass UI, interactive floating-bar preview, and a lightweight **FastAPI + SQLite** backend for version management, SHA-256 verification, and real download counts.

## Quick Start (Local)

```powershell
.\launch.ps1
```

Or run manually on port `8800` (so it does not clash with the Fawri desktop app on port `8765`):

```powershell
python -m uvicorn server:app --host 127.0.0.1 --port 8800
```

## Endpoints

- `GET /` — Landing & download portal (EN / AR via toggle or `?lang=ar`)
- `GET /healthz` — Health check (`{"ok": true}`)
- `GET /api/stats` — Real totals (`total_releases`, `total_downloads`, `latest`)
- `GET /api/releases` — All published releases
- `GET /api/releases/latest` — Latest release metadata
- `GET /api/download/latest` — Direct download of the latest release (increments real counter)
- `GET /api/download/{version}` — Direct download of a specific version (increments real counter)
- `POST /api/releases` — Create/update release metadata
- `POST /api/releases/upload/{version}` — Upload raw `.zip`/`.exe` package (`X-Filename` header)
- `PATCH /api/releases/{version}` — Update release notes, channel, external URL, or `is_latest`
- `DELETE /api/releases/{version}` — Delete a release (and remove its local file if unused)

## Publishing a New Version

- **Option 1 (Web UI):** Click **Manage** in the navbar, enter `X-Admin-Token` (if configured), version, notes (EN/AR), and upload a package file or paste a GitHub Release URL.
- **Option 2 (Packager script):** Update `VERSION` in `build_release.py` and run `python build_release.py` (set `FAWRI_SRC_DIR` if your Fawri source lives elsewhere). It builds a clean, secret-free `.zip` and registers its real SHA-256 checksum in SQLite.

## Cloud Deployment (Render / Railway / Docker)

The repository includes `render.yaml`, `Dockerfile`, `.dockerignore`, and `Procfile`:

- **Environment variables:**
  - `FAWRI_ENV=production` (locks write endpoints closed with `503` if `FAWRI_ADMIN_TOKEN` is missing)
  - `FAWRI_ADMIN_TOKEN=<strong-random-secret>` (required header `X-Admin-Token` for `POST`/`PATCH`/`DELETE`)
  - `FAWRI_DATA_DIR` / `FAWRI_RELEASES_DIR` (point both to a persistent disk volume so SQLite counts and uploaded packages survive redeploys)
- **Render:** Connect this repo as a Blueprint (`render.yaml` auto-configures Python, `/healthz`, `FAWRI_ADMIN_TOKEN`, and a 1 GB persistent disk at `/var/data/fawri`).
- **Docker:** `docker build -t fawri-website . && docker run -p 8000:8000 -e FAWRI_ADMIN_TOKEN=change-me -v fawri_data:/app/data -v fawri_rel:/app/releases fawri-website`
- **First release after deploy:** Open the live site, click **Manage**, enter your `FAWRI_ADMIN_TOKEN`, and either upload `Fawri-v0.1.0-windows.zip` directly or attach an HTTPS link from GitHub Releases.
