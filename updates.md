# Updates (`updates.md`)

- **2026-12-22**: Initialized `fawri-website` — spec, design tokens, FastAPI + SQLite release backend, real `Fawri-v0.1.0-windows.zip` packager (secret-free), and 3D frosted pearl-silver interactive landing & download UI.
- **2026-12-22**: Verified zip security (60 files, zero `.env`/secrets), closed SQLite connection leak (`contextlib.closing`), added `/api/download/latest` and strict path-traversal rejection, added `tests/test_website.py`, `launch.ps1`, and `README.md`, and completed visual QA in Edge (EN, AR RTL, full-page, mobile).
- **2026-12-22**: Hardened for cloud deployment (`FAWRI_DATA_DIR`, `FAWRI_RELEASES_DIR`, `/healthz`, fail-closed `503` when `FAWRI_ENV=production` lacks `FAWRI_ADMIN_TOKEN`), removed local user paths from `build_release.py` and `launch.ps1`, added `Dockerfile`, `.dockerignore`, `render.yaml`, and `Procfile`, and prepared GitHub repository push.
