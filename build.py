"""Siteyi data/ içindeki dosyalardan üretir. Çıktı: dist/

Kullanım:
  venv\\Scripts\\python.exe build.py                      taslak (dayıya gösterilecek önizleme)
  venv\\Scripts\\python.exe build.py --yayin              gerçek yayın; tek bir "?" bile varsa durur
  venv\\Scripts\\python.exe build.py --taban-url https://ornek.pages.dev
                                                       WhatsApp/Instagram önizleme görseli için tam adres
  venv\\Scripts\\python.exe build.py --yol-on-eki /ahsaphane
                                                       site bir alt klasörde yayınlanıyorsa (GitHub Pages:
                                                       kullanici.github.io/ahsaphane/). Alan adı gelince boş kalır.

Taslakta: her sayfada "TASLAK" şeridi, bilinmeyenler sarı "Sorulacak" etiketi, arama motorlarına kapalı.
"""
from __future__ import annotations

import argparse
import html
import shutil
import sys
from pathlib import Path
from urllib.parse import quote

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup
from PIL import Image

import dogrula

KOK = Path(__file__).resolve().parent
SABLON = KOK / "templates"
STATIK = KOK / "static"
FOTO = KOK / "photos" / "src"

SOR = Markup('<span class="sor">Sorulacak</span>')

# Görsel boyutları
URUN_YUKSEKLIK = [400, 800, 1400]      # dikme gibi uzun ince ürünler: yüksekliğe göre
GENIS = [480, 960, 1440]               # iş fotoğrafları: genişliğe göre
KAPAK = [640, 1024, 1600]


# ---------------------------------------------------------------- biçimlendirme
def bilinmiyor(v) -> bool:
    return isinstance(v, str) and v.strip() == dogrula.BILINMIYOR


def sayi_tr(x) -> str:
    """4.5 -> '4,5', 90 -> '90'"""
    if isinstance(x, float) and x.is_integer():
        x = int(x)
    return str(x).replace(".", ",")


def f_kesit(v):
    return SOR if bilinmiyor(v) else f"{sayi_tr(v)} × {sayi_tr(v)} cm"


def f_boylar(v):
    return SOR if bilinmiyor(v) else " / ".join(sayi_tr(b) for b in v) + " cm"


def f_liste(v, ayrac=", "):
    if bilinmiyor(v):
        return SOR
    if isinstance(v, list):
        parcalar = [SOR if bilinmiyor(x) else html.escape(str(x)) for x in v]
        return Markup(ayrac.join(str(p) for p in parcalar))
    return v


def f_metin(v):
    return SOR if bilinmiyor(v) or v in (None, "") else v


# ---------------------------------------------------------------- görseller
class Gorseller:
    """Kaynak fotoğraflardan webp + jpg boyutları üretir, <picture> etiketi döndürür."""

    def __init__(self, cikti: Path, kok: str = ""):
        self.klasor = cikti / "img"
        self.kok = kok
        self.klasor.mkdir(parents=True, exist_ok=True)
        self.boyut: dict[str, tuple[int, int]] = {}

    def _uret(self, foto: str, hedefler: list[tuple[int, int]]) -> None:
        kaynak = FOTO / foto
        with Image.open(kaynak) as im:
            im = im.convert("RGB")
            self.boyut[foto] = im.size
            for w, h in hedefler:
                kok = Path(foto).stem
                for uzanti, ayar in (("webp", dict(quality=80, method=6)), ("jpg", dict(quality=82, optimize=True, progressive=True))):
                    hedef = self.klasor / f"{kok}-{w}x{h}.{uzanti}"
                    if hedef.exists() and hedef.stat().st_mtime >= kaynak.stat().st_mtime:
                        continue
                    im.resize((w, h), Image.LANCZOS).save(hedef, **ayar)

    def _boyutlar_genislik(self, foto: str, genislikler: list[int]) -> list[tuple[int, int]]:
        with Image.open(FOTO / foto) as im:
            W, H = im.size
        hedef = sorted({min(g, W) for g in genislikler})
        return [(g, round(H * g / W)) for g in hedef]

    def _boyutlar_yukseklik(self, foto: str, yukseklikler: list[int]) -> list[tuple[int, int]]:
        with Image.open(FOTO / foto) as im:
            W, H = im.size
        hedef = sorted({min(y, H) for y in yukseklikler})
        return [(round(W * y / H), y) for y in hedef]

    def _picture(self, foto: str, boyutlar, alt: str, sizes: str, sinif: str, tembel: bool, w_attr, h_attr) -> Markup:
        kok = Path(foto).stem
        def srcset(uz):
            return ", ".join(f"{self.kok}/img/{kok}-{w}x{h}.{uz} {w}w" for w, h in boyutlar)
        orta = boyutlar[min(1, len(boyutlar) - 1)]
        yukle = ' loading="lazy" decoding="async"' if tembel else ' fetchpriority="high"'
        s = (f'<picture><source type="image/webp" srcset="{srcset("webp")}" sizes="{sizes}">'
             f'<img src="{self.kok}/img/{kok}-{orta[0]}x{orta[1]}.jpg" srcset="{srcset("jpg")}" sizes="{sizes}" '
             f'width="{w_attr}" height="{h_attr}" alt="{html.escape(alt)}"{yukle}'
             + (f' class="{sinif}"' if sinif else "") + "></picture>")
        return Markup(s)

    def genis(self, foto: str, alt: str, sizes: str = "100vw", sinif: str = "", tembel: bool = True, kapak=False) -> Markup:
        boyutlar = self._boyutlar_genislik(foto, KAPAK if kapak else GENIS)
        self._uret(foto, boyutlar)
        W, H = boyutlar[-1]
        return self._picture(foto, boyutlar, alt, sizes, sinif, tembel, W, H)

    def uzun(self, foto: str, alt: str, css_yukseklik: int, sinif: str = "", tembel: bool = True) -> Markup:
        """Uzun ince ürünler (dikme). Görüntü kutunun yüksekliğine sığar; genişlik orana göre."""
        boyutlar = self._boyutlar_yukseklik(foto, URUN_YUKSEKLIK)
        self._uret(foto, boyutlar)
        W, H = self.boyut[foto]
        css_genislik = max(1, round(W * css_yukseklik / H))
        return self._picture(foto, boyutlar, alt, f"{css_genislik}px", sinif, tembel, W, H)


# ---------------------------------------------------------------- derleme
def wa_link(numara: str, mesaj: str) -> str:
    return f"https://wa.me/{numara}?text={quote(mesaj)}"


def yol_on_eki_duzelt(on_ek: str) -> str:
    """'/ahsaphane/', 'ahsaphane' -> '/ahsaphane'; '' ya da '/' -> ''."""
    on_ek = on_ek.strip().strip("/")
    return f"/{on_ek}" if on_ek else ""


def derle(yayin: bool, taban_url: str, cikti: Path, yol_on_eki: str = "") -> None:
    kok = yol_on_eki_duzelt(yol_on_eki)
    site, katalog, isler, defter = dogrula.hepsini_yukle()
    rapor = dogrula.denetle(site, katalog, isler, defter)
    dogrula.yazdir(rapor, yayin)
    if rapor.hatalar:
        raise SystemExit("\nDERLEME DURDU: veri hatası var.")
    if yayin and not rapor.yayina_hazir():
        raise SystemExit("\nYAYIN DURDU: \"?\" ya da onay bekleyen bilgi var. Taslak için --yayin olmadan çalıştırın.")

    if cikti.exists():
        # img klasörü önbellek olarak korunur, gerisi temizlenir.
        for p in cikti.iterdir():
            if p.name != "img":
                shutil.rmtree(p) if p.is_dir() else p.unlink()
    cikti.mkdir(parents=True, exist_ok=True)
    shutil.copytree(STATIK, cikti / "static", dirs_exist_ok=True)

    gorsel = Gorseller(cikti, kok)
    # WhatsApp/Instagram bağlantı önizlemesi için 1200x630 görsel (kapak fotoğrafından).
    with Image.open(FOTO / "is-beyaz-korkuluk.jpg") as im:
        im = im.convert("RGB")
        W, H = im.size
        h = round(W * 630 / 1200)
        ust = round((H - h) * 0.55)
        im.crop((0, ust, W, ust + h)).resize((1200, 630), Image.LANCZOS).save(cikti / "img" / "og.jpg", quality=85)
    env = Environment(loader=FileSystemLoader(SABLON), autoescape=True, undefined=StrictUndefined,
                      trim_blocks=True, lstrip_blocks=True)
    env.filters.update(kesit=f_kesit, boylar=f_boylar, liste=f_liste, metin=f_metin)
    env.tests["bilinmiyor"] = bilinmiyor
    # Site içi her adresin başına gelir: "" (alan adı) ya da "/ahsaphane" (GitHub Pages alt klasörü).
    # Global olduğu için _parca.html makroları da görür.
    env.globals["kok"] = kok

    kategoriler = katalog["kategoriler"]
    urunler = [u for u in katalog["urunler"] if not u.get("emekli")]
    kat_ad = {k["id"]: k for k in kategoriler}
    for k in kategoriler:
        k["urunler"] = [u for u in urunler if u["kategori"] == k["id"]]
        k["wa"] = wa_link(site["whatsapp"], f"Merhaba, web sitenizden yazıyorum. {k['ad']} hakkında bilgi almak istiyorum.")
    for u in urunler:
        u["kat"] = kat_ad[u["kategori"]]
        u["wa"] = wa_link(site["whatsapp"], f"Merhaba, No {u['numara']} {u['kat']['tekil'].lower()} hakkında bilgi almak istiyorum.")

    ortak = dict(
        site=site, kategoriler=kategoriler, urunler=urunler, isler=isler["isler"],
        taslak=not yayin, taban_url=taban_url.rstrip("/"), gorsel=gorsel,
        wa_genel=wa_link(site["whatsapp"], "Merhaba, web sitenizden yazıyorum. Bilgi almak istiyorum."),
        tel_link="tel:+" + site["whatsapp"],
        SOR=SOR,
        # Önbellek kırıcı: CSS bir yıl önbellekte durur, içerik değişince adres değişsin.
        css_surum=__import__("hashlib").md5((STATIK / "css" / "site.css").read_bytes()).hexdigest()[:10],
    )

    def yaz(dosya: str, sablon: str, **ek) -> None:
        hedef = cikti / dosya
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_text(env.get_template(sablon).render(**ortak, **ek), encoding="utf-8")

    yaz("index.html", "index.html", sayfa="ana", yol="/")
    yaz("urunler/index.html", "urunler.html", sayfa="urunler", yol="/urunler/")
    yaz("isler/index.html", "isler.html", sayfa="isler", yol="/isler/")
    yaz("404.html", "404.html", sayfa="", yol="/404")
    for u in urunler:
        yaz(f"urun/{u['numara']}/index.html", "urun.html", sayfa="urunler", yol=f"/urun/{u['numara']}/", urun=u)

    # Arama motorları ve önbellek
    if yayin:
        (cikti / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {taban_url.rstrip('/')}/sitemap.xml\n", encoding="utf-8")
        sayfalar = ["/", "/urunler/", "/isler/"] + [f"/urun/{u['numara']}/" for u in urunler]
        (cikti / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "".join(f"  <url><loc>{taban_url.rstrip('/')}{s}</loc></url>\n" for s in sayfalar) + "</urlset>\n",
            encoding="utf-8")
    else:
        (cikti / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
    basliklar = "/static/*\n  Cache-Control: public, max-age=31536000, immutable\n/img/*\n  Cache-Control: public, max-age=86400\n"
    if not yayin:
        basliklar = "/*\n  X-Robots-Tag: noindex, nofollow\n" + basliklar
    (cikti / "_headers").write_text(basliklar, encoding="utf-8")
    # GitHub Pages: Jekyll işlemesin (alt çizgili dosyalar silinmesin, olduğu gibi yayınlansın).
    (cikti / ".nojekyll").write_text("", encoding="utf-8")

    if yayin:
        dogrula.defteri_guncelle(katalog)

    sayi = sum(1 for _ in cikti.rglob("*.html"))
    print(f"\n{'YAYIN' if yayin else 'TASLAK'} derlendi: {sayi} sayfa -> {cikti}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--yayin", action="store_true")
    ap.add_argument("--taban-url", default="")
    ap.add_argument("--cikti", default=str(KOK / "dist"))
    ap.add_argument("--yol-on-eki", default="", help="Site alt klasörde yayınlanıyorsa, ör. /ahsaphane")
    a = ap.parse_args()
    if a.yayin and not a.taban_url:
        raise SystemExit("Yayın için --taban-url gerekli (ör. https://ahsaphane.com).")
    derle(a.yayin, a.taban_url, Path(a.cikti), a.yol_on_eki)


if __name__ == "__main__":
    main()
