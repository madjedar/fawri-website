"""Package a clean, secret-free Fawri Windows release .zip and register it in the website DB."""

from __future__ import annotations

import hashlib
import os
import zipfile
from datetime import date
from pathlib import Path

from server import RELEASES_DIR, DB_PATH, ReleaseStore

FAWRI_SRC = Path(os.environ.get("FAWRI_SRC_DIR") or (Path(__file__).resolve().parent.parent / "local-agent"))
VERSION = "0.1.0"
ZIP_NAME = f"Fawri-v{VERSION}-windows.zip"

EXCLUDE_DIRS = {".venv", ".git", "__pycache__", ".pytest_cache", "data", "history", "backups", "local_agent.egg-info"}
EXCLUDE_FILES = {".env", ".env.local", "cleanup_chrome.ps1"}
EXCLUDE_EXTS = {".pyc", ".pyo", ".log"}

SETUP_BAT = """@echo off
title Fawri Setup
echo Setting up Fawri desktop assistant...
if not exist .venv (
    python -m venv .venv
)
call .venv\\Scripts\\activate.bat
pip install --upgrade pip
pip install -r requirements.txt
if not exist .env (
    copy .env.example .env >nul
    echo Created .env from .env.example — add your API keys inside .env before starting.
)
.venv\\Scripts\\python.exe -c "from local_agent.tray import install_shortcuts; install_shortcuts()"
echo.
echo Setup complete! Launch Fawri using start-fawri.bat or the Desktop shortcut.
pause
"""

START_BAT = """@echo off
start "" "%~dp0.venv\\Scripts\\pythonw.exe" -m local_agent tray
"""


def build_and_register() -> None:
    RELEASES_DIR.mkdir(parents=True, exist_ok=True)
    zip_path = RELEASES_DIR / ZIP_NAME

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for item in FAWRI_SRC.rglob("*"):
            rel = item.relative_to(FAWRI_SRC)
            if any(part in EXCLUDE_DIRS for part in rel.parts):
                continue
            if item.is_dir():
                continue
            if item.name in EXCLUDE_FILES or item.name.startswith(".env.") and item.name != ".env.example":
                continue
            if item.suffix.lower() in EXCLUDE_EXTS:
                continue
            zf.write(item, arcname=str(Path(f"Fawri-v{VERSION}") / rel))
        zf.writestr(f"Fawri-v{VERSION}/setup.bat", SETUP_BAT)
        zf.writestr(f"Fawri-v{VERSION}/start-fawri.bat", START_BAT)

    raw = zip_path.read_bytes()
    sha256 = hashlib.sha256(raw).hexdigest()
    store = ReleaseStore(DB_PATH, RELEASES_DIR)
    saved = store.upsert_release(
        version=VERSION,
        channel="stable",
        os_name="windows",
        file_name=ZIP_NAME,
        external_url=None,
        size_bytes=len(raw),
        sha256=sha256,
        notes_en=(
            "First public release of Fawri for Windows:\n"
            "- Always-on floating quick bar (Alt+Space) pinned above every app\n"
            "- Frosted pearl-silver glass desktop app with 3D interactive lighting\n"
            "- Push-to-talk & hands-free Live Voice mode (Arabic + English)\n"
            "- 39 local PC tools: files, docs (PDF/Word/Excel RTL), uninstallers, battery/Wi-Fi/brightness diagnostics, and screen-aware in-app control\n"
            "- Built-in safety net: Recycle Bin deletes, Undo backups, and Clear History"
        ),
        notes_ar=(
            "الإصدار الأول من Fawri لنظام Windows:\n"
            "- شريط عائم سريع ومثبّت دائماً فوق جميع التطبيقات (Alt+Space)\n"
            "- واجهة سطح مكتب زجاجية فضية بحركة ثلاثية الأبعاد وإضاءة تفاعلية\n"
            "- تفاعل صوتي مباشر (زر الميكروفون + وضع Live المستمر) بالعربية والإنجليزية\n"
            "- 39 أداة محلية: الملفات، المستندات (PDF/Word/Excel عربي)، إلغاء تثبيت البرامج، قراءة البطارية والشبكة والسطوع، والعمل داخل التطبيقات\n"
            "- حماية عملية: الحذف إلى سلة المهملات، نسخ احتياطية للتراجع (Undo)، وزر مسح السجل"
        ),
        release_date=date.today().isoformat(),
        is_latest=True,
    )
    print(f"BUILT: {zip_path} ({saved['size_mb']} MB) sha256={sha256[:16]}...")


if __name__ == "__main__":
    build_and_register()
