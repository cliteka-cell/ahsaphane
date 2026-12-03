"""Ekran görüntüsü ve PDF için yerel Chromium'u bulur (Playwright önbelleğindeki headless shell)."""
import glob
import os


def chromium_yolu() -> str | None:
    """Playwright'ın kendi tarayıcısı yoksa önbellekteki en yeni headless shell'i kullanır."""
    adaylar = sorted(glob.glob(os.path.expandvars(
        r"%LOCALAPPDATA%\ms-playwright\chromium_headless_shell-*\chrome-win\headless_shell.exe")))
    return adaylar[-1] if adaylar else None
