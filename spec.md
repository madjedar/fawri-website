# Fawri Website — Spec (`spec.md`)

## 1. Purpose
Official product & download website for **Fawri (فَوري)** — bilingual (EN/AR) Windows desktop AI assistant — paired with a lightweight FastAPI + SQLite backend that manages app versions, checksums, release notes, real download counts, and downloadable release packages.

## 2. Pages & Sections (Single-Page Landing + Admin Modal)
- **Glass Navbar**: Brand mark, anchor links (`Features`, `Versions`, `Install`), `AR/EN` toggle, `Manage` (version admin modal), and dynamic `Download vX.Y.Z` CTA.
- **3D Interactive Hero**: Floating sculpted silver light canvas (`<canvas>`), 3D mouse-reactive headline & prism rings, live `Download Latest` + `GitHub` CTAs, real version/size/count strip from `/api/stats`, and an interactive **3D Mini-Build** of the real Fawri Floating Quick Bar (clickable sample commands with animated responses).
- **Features Bento Grid**: 6 clean 3D tilt glass cards (zero vendor/model names exposed).
- **Releases & Version Picker**: Live list from `GET /api/releases` showing version, channel, release date, changelog (EN/AR), file size, SHA-256 copy button, real download count, and direct download button.
- **Quick Install (3 Steps)**: Download → Extract & Setup → Press `Alt+Space`.
- **Admin Version Manager Modal**: Publish new release (`POST /api/releases`), switch `latest` (`PATCH /api/releases/{ver}`), or delete (`DELETE /api/releases/{ver}`), optionally protected by `FAWRI_ADMIN_TOKEN`.
- **Footer**: Fawri mark, short tagline, GitHub link (`https://github.com/madjedar/fawri`), Windows 10/11 note.

## 3. Data Schema (SQLite: `data/fawri_releases.db`)
`releases`:
- `version` (TEXT PRIMARY KEY, e.g. `0.1.0`)
- `channel` (TEXT: `stable` | `beta`)
- `os` (TEXT: `windows`)
- `file_name` (TEXT)
- `external_url` (TEXT NULL — optional GitHub Release URL)
- `size_bytes` (INTEGER)
- `sha256` (TEXT)
- `notes_en` (TEXT)
- `notes_ar` (TEXT)
- `release_date` (TEXT ISO date)
- `downloads` (INTEGER DEFAULT 0)
- `is_latest` (INTEGER DEFAULT 0)

## 4. API Endpoints (Pydantic-validated)
- `GET /api/stats` — total downloads, version count, latest version info.
- `GET /api/releases` — all releases sorted newest first.
- `GET /api/releases/latest` — current latest release (`?channel=stable|beta`).
- `GET /api/download/{version}` — increments `downloads` atomically and streams file from `releases/` (or redirects to `external_url`).
- `POST /api/releases` — registers a new release (JSON metadata + optional base64/raw upload endpoint `/api/releases/upload` or local file path in `releases/`).
- `PATCH /api/releases/{version}` — update notes/channel or set `is_latest`.
- `DELETE /api/releases/{version}` — delete release record (and local file inside `releases/`).
- Auth note: when `FAWRI_ADMIN_TOKEN` is set in `.env`, all write routes require header `X-Admin-Token` (`401 Unauthorized` otherwise).

## 5. Pruned v1 Scope (Explicitly Deferred)
- No user accounts / Stripe billing / analytics cookies.
- No fake telemetry or fabricated download counts.
