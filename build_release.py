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
VERSION = os.environ.get("FAWRI_VERSION", "0.2.1")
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
            "Fawri v0.2.1 — Pre-connected Cloud Beta Installer:\n"
            "- Built-in Beta activation connects directly to Fawri Cloud (just enter invite code & email — no URL or .env setup)\n"
            "- Live daily quota badge (20 commands/day + 2 screenshot checks/day) with unlimited local fast actions\n"
            "- Clean Pro Waitlist prompt when the daily beta quota finishes\n"
            "- Always-on floating quick bar (Alt+Space), Live Voice mode (AR/EN), and 39 native Windows tools"
        ),
        notes_ar=(
            "إصدار Fawri v0.2.1 — مُثبّت Windows مستقل ومتصل سحابياً جاهز:\n"
            "- تفعيل التجربة المجانية متصل مباشرةً بالخادم السحابي (أدخل كود الدعوة والإيميل فقط بدون أي رابط أو ملف .env)\n"
            "- عدّاد مباشر للحصة اليومية (20 أمراً + 2 لقطة شاشة يومياً) مع استمرار الأوامر المحلية بلا حدود\n"
            "- بطاقة قائمة الانتظار لباقة Pro عند انتهاء الحصة اليومية\n"
            "- الشريط العائم المثبّت دائماً (Alt+Space)، الصوت المباشر (عربي/إنجليزي)، و39 أداة محلية للنظام"
        ),
        release_date=date.today().isoformat(),
        is_latest=True,
    )
    print(f"REGISTERED: {dest_installer} ({saved['size_mb']} MB) sha256={sha256[:16]}...")


if __name__ == "__main__":
    build_and_register(rebuild=False)
