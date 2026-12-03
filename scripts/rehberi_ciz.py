"""docs/fotograf-rehberi/rehber.html içindeki 6 kartı ayrı ayrı PNG (WhatsApp için 1080x1350)
ve hepsini tek bir rehber.pdf olarak (her kart bir sayfa, yazılar vektör) kaydeder."""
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
        # PDF: her kart kendi sayfasında, kenar boşluğu yok, gri arka plan yok.
        sayfa.add_style_tag(content=(
            "@page { size: 1080px 1350px; margin: 0; }"
            "body { background: none; }"
            ".kart { margin: 0; break-after: page; }"
            ".kart:last-of-type { break-after: auto; }"))
        sayfa.pdf(path=str(KLASOR / "rehber.pdf"), width="1080px", height="1350px",
                  print_background=True, prefer_css_page_size=True)
        print("rehber.pdf")
        tarayici.close()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ciz()
