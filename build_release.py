"""Build/copy the real standalone Windows installer (Fawri-Setup-vX.Y.Z.exe) and register it in SQLite."""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
from datetime import date
from pathlib import Path

from server import DB_PATH, RELEASES_DIR, ReleaseStore

FAWRI_SRC = Path(os.environ.get("FAWRI_SRC_DIR") or (Path(__file__).resolve().parent.parent / "local-agent"))
VERSION = os.environ.get("FAWRI_VERSION", "0.1.0")
INSTALLER_NAME = f"Fawri-Setup-v{VERSION}.exe"


def build_and_register(*, rebuild: bool = False) -> None:
    RELEASES_DIR.mkdir(parents=True, exist_ok=True)
    src_installer = FAWRI_SRC / "dist" / INSTALLER_NAME
    if rebuild or not src_installer.exists():
        build_ps1 = FAWRI_SRC / "packaging" / "build_installer.ps1"
        subprocess.run(
            ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(build_ps1), "-Version", VERSION],
            check=True,
        )
    if not src_installer.exists():
        raise FileNotFoundError(f"Installer not found: {src_installer}")

    # Remove stale source-zip package so users always receive the real .exe installer.
    old_zip = RELEASES_DIR / f"Fawri-v{VERSION}-windows.zip"
    if old_zip.exists():
        old_zip.unlink()

    dest_installer = RELEASES_DIR / INSTALLER_NAME
    shutil.copy2(src_installer, dest_installer)

    raw = dest_installer.read_bytes()
    sha256 = hashlib.sha256(raw).hexdigest()
    store = ReleaseStore(DB_PATH, RELEASES_DIR)
    saved = store.upsert_release(
        version=VERSION,
        channel="stable",
        os_name="windows",
        file_name=INSTALLER_NAME,
        external_url=None,
        size_bytes=len(raw),
        sha256=sha256,
        notes_en=(
            "Standalone Windows Installer (no Python required):\n"
            "- One-click installer adds Desktop, Start Menu & Windows Add/Remove Programs entries\n"
            "- Always-on floating quick bar (Alt+Space) pinned above every app\n"
            "- Frosted pearl-silver glass desktop app with 3D interactive lighting\n"
            "- Push-to-talk & hands-free Live Voice mode (Arabic + English)\n"
            "- 39 native Windows tools: files, docs (PDF/Word/Excel RTL), uninstallers, battery/Wi-Fi/brightness diagnostics, and screen-aware in-app control"
        ),
        notes_ar=(
            "مُثبّت Windows مستقل وجاهز (لا يحتاج لتثبيت Python):\n"
            "- تثبيت بنقرة واحدة مع اختصار سطح المكتب وقائمة ابدأ وأداة إزالة رسمية في Windows\n"
            "- شريط عائم سريع ومثبّت دائماً فوق جميع التطبيقات (Alt+Space)\n"
            "- واجهة سطح مكتب زجاجية فضية بحركة ثلاثية الأبعاد وإضاءة تفاعلية\n"
            "- تفاعل صوتي مباشر (زر الميكروفون + وضع Live المستمر) بالعربية والإنجليزية\n"
            "- 39 أداة محلية: الملفات، المستندات (PDF/Word/Excel عربي)، إلغاء تثبيت البرامج، البطارية والشبكة والسطوع، والتحكم داخل التطبيقات"
        ),
        release_date=date.today().isoformat(),
        is_latest=True,
    )
    print(f"REGISTERED: {dest_installer} ({saved['size_mb']} MB) sha256={sha256[:16]}...")


if __name__ == "__main__":
    build_and_register(rebuild=False)
