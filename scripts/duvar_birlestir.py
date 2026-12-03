"""Duvar fotoğrafının iki kopyasından (aynı orijinal, farklı karalamalar) temiz bir kopya çıkarır.

a9fee696: 7-8-9 etrafında yeşil çizgi + "5.5 boy 85-90" yazısı.
09fea994: 4-5-6 etrafında yeşil çizgi + "4.5*4.5 boy85-90-100 cm" yazısı.
Karalamanın olduğu her pikselde diğer kopyanın temiz pikseli alınır. İki kopyada da
karalama olan pikseller "kalan" maskesinde raporlanır.

Ürünün kendisine dokunulmaz: sadece iki kopya arasında piksel seçimi yapılır.
Çıktı: photos/raw/duvar-temiz.jpg ve photos/raw/duvar-kalan-maske.png (kontrol için).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HAM = Path(__file__).resolve().parent.parent / "photos" / "raw"


def karalama_puani(img: np.ndarray) -> np.ndarray:
    """0..1 arası: pikselin karalamaya (yeşil çizgi, beyaz etiket, siyah yazı) ne kadar benzediği."""
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    en_kucuk = np.minimum(np.minimum(r, g), b)
    en_buyuk = np.maximum(np.maximum(r, g), b)
    yesil = np.clip((g - np.maximum(r, b)) / 100, 0, 1)
    # Etiket saf beyaz ve doygunluksuz; açık kayın ahşap (ör. 254,238,225) daha düşük puan alır.
    beyaz = np.clip((en_kucuk - 200) / 55, 0, 1) * np.clip((30 - (en_buyuk - en_kucuk)) / 30, 0, 1)
    siyah = np.clip((60 - en_buyuk) / 60, 0, 1)
    return np.maximum(np.maximum(yesil, beyaz), siyah)


def birlestir() -> None:
    a = np.asarray(Image.open(HAM / "a9fee696.jpg").convert("RGB")).astype(int)
    b = np.asarray(Image.open(HAM / "09fea994.jpg").convert("RGB")).astype(int)
    farkli = np.abs(a - b).sum(2) > 30
    pa, pb = karalama_puani(a), karalama_puani(b)
    # Etiket kenarındaki yumuşak geçiş (hale) puanı düşük kalır; bu yüzden karalı bölgeyi
    # birkaç piksel genişletip o bölgede diğer kopyayı tercih ederiz.
    def genislet(m: np.ndarray, px: int = 17) -> np.ndarray:
        im = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(px))
        return np.asarray(im) > 0

    ka = genislet(pa > 0.4) & farkli
    kb = genislet(pb > 0.4) & farkli
    b_al = (ka & ~kb) | (ka & kb & (pb < pa))
    # Ölçüldü: a'da karalama x >= 894'te başlıyor, b'de x <= 1003'te bitiyor.
    # Sol taraf tamamen a'dan, sağ taraf tamamen b'den; sadece aradaki şeritte piksel seçimi.
    SOL_SINIR, SAG_SINIR = 880, 1015
    cikti = a.copy()
    serit = np.zeros(farkli.shape, bool)
    serit[:, SOL_SINIR:SAG_SINIR] = True
    b_al = (b_al & serit)
    b_al[:, SAG_SINIR:] = True
    cikti[b_al] = b[b_al]
    # İki kopyada da yeşil olan pikseller (iki çemberin kesiştiği yer) düzeltilemez.
    kalan = serit & farkli & (np.minimum(pa, pb) > 0.5)
    Image.fromarray(cikti.astype(np.uint8)).save(HAM / "duvar-temiz.jpg", quality=95)
    Image.fromarray((kalan * 255).astype(np.uint8)).save(HAM / "duvar-kalan-maske.png")
    ys, xs = np.nonzero(kalan)
    print(f"b'den alınan piksel: {b_al.sum()}, iki kopyada da karalı: {kalan.sum()}")
    if kalan.any():
        print(f"karalı kalan bölge: x {xs.min()}-{xs.max()}, y {ys.min()}-{ys.max()}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    birlestir()
