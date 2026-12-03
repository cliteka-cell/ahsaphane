"""build.py --yol-on-eki testleri: GitHub Pages alt klasöründe (kullanici.github.io/ahsaphane/) hiçbir
site içi adres kökten (/urunler/) başlamamalı; yoksa sayfa stilsiz, fotoğrafsız ve bağlantıları kırık açılır."""
import re
import shutil
from html.parser import HTMLParser
from pathlib import Path

import pytest

import build

ON_EK = "/ahsaphane"
DIS = ("https://", "http://", "tel:", "mailto:", "#", "data:")


class Adresler(HTMLParser):
    def __init__(self):
        super().__init__()
        self.adresler: list[tuple[str, str]] = []

    def handle_starttag(self, etiket, nitelikler):
        for ad, deger in nitelikler:
            if deger is None:
                continue
            if ad in ("href", "src"):
                self.adresler.append((f"<{etiket} {ad}>", deger))
            elif ad == "srcset":
                for parca in deger.split(","):
                    self.adresler.append((f"<{etiket} srcset>", parca.strip().split(" ")[0]))


def adresler(dosya: Path) -> list[tuple[str, str]]:
    p = Adresler()
    p.feed(dosya.read_text(encoding="utf-8"))
    return p.adresler


def derle(cikti: Path, on_ek: str) -> Path:
    # Görsel önbelleğini dist/img'den kopyala (varsa), yoksa her fotoğraf yeniden küçültülür.
    onbellek = build.KOK / "dist" / "img"
    if onbellek.is_dir():
        shutil.copytree(onbellek, cikti / "img", dirs_exist_ok=True)
    build.derle(yayin=False, taban_url="https://ornek.test" + on_ek, cikti=cikti, yol_on_eki=on_ek)
    return cikti


@pytest.fixture(scope="module")
def onekli(tmp_path_factory):
    return derle(tmp_path_factory.mktemp("onekli"), ON_EK)


def test_onekli_derlemede_her_ic_adres_onekle_baslar(onekli):
    sayfalar = sorted(onekli.rglob("*.html"))
    assert len(sayfalar) > 5
    hatali, sayac = [], 0
    for s in sayfalar:
        for yer, adres in adresler(s):
            if adres.startswith(DIS):
                continue
            sayac += 1
            if not (adres == ON_EK or adres.startswith(ON_EK + "/")):
                hatali.append(f"{s.relative_to(onekli)}: {yer} {adres}")
    assert sayac > 50
    assert hatali == []


def test_onekli_adresler_gercek_dosyaya_gider(onekli):
    """Önek atıldığında her site içi adres dist/ içinde var olan bir dosyayı göstermeli."""
    eksik = set()
    for s in onekli.rglob("*.html"):
        for _, adres in adresler(s):
            if adres.startswith(DIS):
                continue
            yol = re.split(r"[?#]", adres[len(ON_EK):])[0].lstrip("/")
            hedef = onekli / yol
            if hedef.is_dir() or yol == "":
                hedef = hedef / "index.html"
            if not hedef.is_file():
                eksik.add(adres)
    assert sorted(eksik) == []


def test_og_gorseli_ve_nojekyll(onekli):
    ana = (onekli / "index.html").read_text(encoding="utf-8")
    assert 'content="https://ornek.test/ahsaphane/img/og.jpg"' in ana
    assert (onekli / "img" / "og.jpg").is_file()
    assert (onekli / ".nojekyll").is_file()


@pytest.mark.parametrize("girdi,beklenen", [("", ""), ("/", ""), ("ahsaphane", "/ahsaphane"),
                                             ("/ahsaphane/", "/ahsaphane"), (" /a/b/ ", "/a/b")])
def test_yol_on_eki_duzeltilir(girdi, beklenen):
    assert build.yol_on_eki_duzelt(girdi) == beklenen
