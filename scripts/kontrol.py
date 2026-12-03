"""dist/ klasörünü yerel sunucuda açar; her sayfayı telefon ve masaüstü boyutunda denetler.

Denetler: kırık görsel, yatay taşma, 44px'den küçük dokunma alanı, yüklenmeyen yazı tipi,
konsol hatası, büyük harfte Türkçe İ, sayfa ağırlığı. İsteğe bağlı ekran görüntüsü alır.

Kullanım: venv\\Scripts\\python.exe scripts\\kontrol.py [--resim KLASOR] [--yol-on-eki /ahsaphane] [--adres URL]

  --yol-on-eki  dist/ "build.py --yol-on-eki" ile derlendiyse aynı değer. Yerel sunucu siteyi o alt
                klasörde yayınlar (GitHub Pages gibi), dışındaki her adres 404 döner.
  --adres       Yerel sunucu yerine canlı siteyi denetler, ör. https://cliteka-cell.github.io/ahsaphane
                Sayfa listesi yine yerel dist/ klasöründen alınır.
"""
import argparse
import functools
import http.server
import sys
import threading
from pathlib import Path
from urllib.parse import unquote, urlsplit

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent))
from tarayici import chromium_yolu  # noqa: E402

DIST = Path(__file__).resolve().parent.parent / "dist"
BOYUTLAR = {"telefon": (390, 844), "masaustu": (1366, 900)}

DENETIM_JS = r"""
() => {
  const sorun = [];
  for (const img of document.images) {
    if (!img.complete || img.naturalWidth === 0) sorun.push('kırık görsel: ' + img.currentSrc);
  }
  if (document.documentElement.scrollWidth > window.innerWidth + 1)
    sorun.push('yatay taşma: ' + document.documentElement.scrollWidth + 'px > ' + window.innerWidth + 'px');
  for (const el of document.querySelectorAll('a, button')) {
    const r = el.getBoundingClientRect();
    const st = getComputedStyle(el);
    if (r.width === 0 || st.visibility === 'hidden' || st.display === 'none') continue;
    if (el.closest('p, figcaption, address, .alt, .taslak, dd, .kat-bos')) continue; // metin içi bağlantılar
    if (r.height < 44 || r.width < 44) sorun.push(`küçük dokunma alanı ${Math.round(r.width)}x${Math.round(r.height)}: "${el.textContent.trim().slice(0, 30)}"`);
  }
  const fontlar = [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/"/g, ''));
  for (const f of ['Fraunces', 'Source Sans 3']) if (!fontlar.includes(f)) sorun.push('yazı tipi yüklenmedi: ' + f);
  for (const el of document.querySelectorAll('.marka-alt, .ust-baslik')) {
    if (el.innerText.includes('I') && el.textContent.includes('i')) {
      // CSS büyük harf: "i" harfi "İ" olmalı. innerText dönüştürülmüş metni verir.
      const beklenen = el.textContent.toLocaleUpperCase('tr-TR').trim();
      if (el.innerText.trim() !== beklenen) sorun.push('Türkçe büyük harf hatası: ' + el.innerText);
    }
  }
  return sorun;
}
"""


class OnEkliIsleyici(http.server.SimpleHTTPRequestHandler):
    """dist/ klasörünü on_ek altında yayınlar (GitHub Pages proje sitesi gibi)."""

    on_ek = ""

    def log_message(self, *a):
        pass

    def translate_path(self, path):
        yol = unquote(urlsplit(path).path)
        if self.on_ek:
            if yol != self.on_ek and not yol.startswith(self.on_ek + "/"):
                return str(DIST / "__yok__")  # önekin dışı: 404
            path = path[len(self.on_ek):] or "/"
        return super().translate_path(path)


def sunucu(on_ek: str = "") -> tuple[http.server.ThreadingHTTPServer, int]:
    isleyici_sinifi = type("Isleyici", (OnEkliIsleyici,), {"on_ek": on_ek})
    isleyici = functools.partial(isleyici_sinifi, directory=str(DIST))
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), isleyici)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, s.server_address[1]


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--resim", default="")
    ap.add_argument("--yol-on-eki", default="")
    ap.add_argument("--adres", default="")
    a = ap.parse_args()
    on_ek = a.yol_on_eki.strip().strip("/")
    on_ek = f"/{on_ek}" if on_ek else ""
    resim = Path(a.resim) if a.resim else None
    if resim:
        resim.mkdir(parents=True, exist_ok=True)

    sayfalar = sorted("/" + str(p.relative_to(DIST).parent).replace("\\", "/").strip(".") for p in DIST.rglob("index.html"))
    sayfalar = [s if s.endswith("/") else s + "/" for s in sayfalar] + ["/404.html"]
    if a.adres:
        srv, taban = None, a.adres.rstrip("/")
    else:
        srv, port = sunucu(on_ek)
        taban = f"http://127.0.0.1:{port}{on_ek}"
    toplam = 0
    with sync_playwright() as p:
        tarayici = p.chromium.launch(executable_path=chromium_yolu())
        for ad, (w, h) in BOYUTLAR.items():
            ctx = tarayici.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, locale="tr-TR")
            for yol in sayfalar:
                sayfa = ctx.new_page()
                hatalar, agirlik = [], [0]
                sayfa.on("console", lambda m: hatalar.append("konsol: " + m.text) if m.type == "error" else None)
                sayfa.on("response", lambda r: agirlik.__setitem__(0, agirlik[0] + int(r.headers.get("content-length", 0) or 0)))
                sayfa.on("response", lambda r: hatalar.append(f"HTTP {r.status}: {r.url}") if r.status >= 400 else None)
                sayfa.goto(f"{taban}{yol}", wait_until="networkidle")
                # Tembel yüklenen görseller için sayfayı sona kadar kaydır.
                sayfa.evaluate("async () => { for (let y = 0; y < document.body.scrollHeight; y += 400) { window.scrollTo(0, y); await new Promise(r => setTimeout(r, 120)); } await Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; }))); window.scrollTo(0, 0); }")
                sayfa.wait_for_load_state("networkidle")
                sorunlar = sayfa.evaluate(DENETIM_JS) + hatalar
                toplam += len(sorunlar)
                durum = "TAMAM" if not sorunlar else f"{len(sorunlar)} SORUN"
                print(f"[{ad:9s}] {yol:14s} {agirlik[0] / 1024:7.0f} KB  {durum}")
                for s in sorunlar[:12]:
                    print(f"      - {s}")
                if resim:
                    dosya = resim / f"{ad}-{yol.strip('/').replace('/', '-') or 'ana'}.png"
                    sayfa.screenshot(path=str(dosya), full_page=True)
                sayfa.close()
            ctx.close()
        tarayici.close()
    if srv:
        srv.shutdown()
    print(f"\nToplam sorun: {toplam}")
    return 1 if toplam else 0


if __name__ == "__main__":
    raise SystemExit(main())
