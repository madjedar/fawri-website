# Fawri Website — Architecture & Design Tokens (`GEMINI.md`)

- **Stack**: Python FastAPI (`server.py`) + SQLite (`data/fawri_releases.db`) + zero-build GPU-accelerated HTML/CSS/JS (`public/`) with 3D CSS perspective, interactive `<canvas>` silver-light field, and click light bursts.
- **Brand Tokens** (matched to `Fawri` silver `ف + F` logo & frosted pearl-silver reference):
  - Sky/Mist Backdrop: `#132028` → `#5E7482` → `#BAC7D0` → `#EDF2F6`
  - Frosted Glass Surface: `rgba(255, 255, 255, 0.48)` (`backdrop-filter: blur(26px) saturate(150%)`)
  - Ink Primary: `#101B22` | Ink Muted: `#3E515E`
  - Obsidian CTA: `#111F26` (hover `#1C303A`, ink `#F4F8FA`)
  - Glacier Ice Accent: `#67D7E6` / `#1D8B9D` (subtle rim glow only — NO loud green, NO purple!)
  - Typography: `-apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI Variable", "Segoe UI", "Noto Sans Arabic", system-ui, sans-serif`
- **Public Copy Rule**: Never expose underlying AI model/provider names (`Gemini`, `Groq`, `OpenRouter`, `Whisper`, etc.).
- **Security**: `.env` & `.env.*` ignored; never bundle `.env` inside downloadable release `.zip` packages; validate filenames strictly against path traversal (`Path.name`).
