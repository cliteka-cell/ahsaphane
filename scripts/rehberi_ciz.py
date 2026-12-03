"""docs/fotograf-rehberi/rehber.html içindeki 6 kartı ayrı ayrı PNG olarak kaydeder (WhatsApp için 1080x1350)."""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent))
from tarayici import chromium_yolu  # noqa: E402

KLASOR = Path(__file__).resolve().parent.parent / "docs" / "fotograf-rehberi"


def ciz() -> None:
    with sync_playwright() as p:
        tarayici = p.chromium.launch(executable_path=chromium_yolu())
        sayfa = tarayici.new_page(viewport={"width": 1080, "height": 1350})
        sayfa.goto((KLASOR / "rehber.html").as_uri())
        sayfa.evaluate("document.fonts.ready")
        yuklenen = sayfa.evaluate("[...document.fonts].filter(f => f.status === 'loaded').map(f => f.family)")
        if not {'"Fraunces"', '"Source Sans 3"'} <= set(yuklenen) and not {"Fraunces", "Source Sans 3"} <= set(yuklenen):
            raise SystemExit(f"Yazı tipleri yüklenmedi: {yuklenen}")
        for i in range(1, 7):
            sayfa.locator(f"#k{i}").screenshot(path=str(KLASOR / f"rehber-{i}.png"))
            print(f"rehber-{i}.png")
        tarayici.close()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ciz()
