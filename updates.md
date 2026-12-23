# Updates (`updates.md`)

- **2026-12-22**: Initialized `fawri-website` — spec, design tokens, FastAPI + SQLite release backend, real `Fawri-v0.1.0-windows.zip` packager (secret-free), and 3D frosted pearl-silver interactive landing & download UI.
- **2026-12-22**: Verified zip security (60 files, zero `.env`/secrets), closed SQLite connection leak (`contextlib.closing`), added `/api/download/latest` and strict path-traversal rejection, added `tests/test_website.py`, `launch.ps1`, and `README.md`, and completed visual QA in Edge (EN, AR RTL, full-page, mobile).
- **2026-12-22**: Hardened for cloud deployment (`FAWRI_DATA_DIR`, `FAWRI_RELEASES_DIR`, `/healthz`, fail-closed `503` when `FAWRI_ENV=production` lacks `FAWRI_ADMIN_TOKEN`), removed local user paths from `build_release.py` and `launch.ps1`, added `Dockerfile`, `.dockerignore`, `render.yaml`, and `Procfile`, and prepared GitHub repository push.
- **2026-12-22**: Replaced raw source `.zip` (`0.57 MB`) with real standalone Windows installer `Fawri-Setup-v0.1.0.exe` (`30.8 MB`, PyInstaller + NSIS), updated `build_release.py` and 3-step install copy (EN/AR), and verified live download API.
- **2026-12-23**: Added bilingual Pro Waitlist & Beta invite request section (`#beta`) and `POST /api/waitlist` proxy to `fawri-cloud`.
- **2026-12-23**: Pointed default `FAWRI_CLOUD_URL` to live Railway deployment (`https://web-production-3257b4bf.up.railway.app`).
