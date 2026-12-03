"""Ham fotoğraflardan site fotoğraflarını üretir (kırpma + EXIF/GPS silme).

Ham dosyalar photos/raw/ içinde durur (git'e girmez). Çıktı photos/src/ içine yazılır
ve git'e girer. Kırpma oranları orijinal görüntünün genişlik/yüksekliğine göre 0..1 arası.

Çalıştırma:  venv\\Scripts\\python.exe scripts\\fotolari_hazirla.py
"""
import sys
from pathlib import Path

from PIL import Image, ImageOps

KOK = Path(__file__).resolve().parent.parent
HAM = KOK / "photos" / "raw"
CIKTI = KOK / "photos" / "src"

# (çıktı adı, ham dosya, (sol, üst, sağ, alt) oran olarak, not)
KIRPMALAR = [
    # Bitmiş işler. İnsan, ayak, metre, moloz, naylon kadraj dışına alınır.
    ("is-beyaz-korkuluk.jpg", "04492b94", (0.00, 0.00, 0.88, 1.00), "sağ alttaki şerit metre çıkarıldı"),
    ("is-ferforje-u.jpg", "434bcf8e", (0.00, 0.00, 1.00, 1.00), "temiz"),
    ("is-ferforje-dikme.jpg", "49033caa", (0.05, 0.10, 1.00, 1.00), "üst boşluk azaltıldı"),
    ("is-pirinc-korkuluk.jpg", "68cd79e2", (0.00, 0.00, 1.00, 1.00), "temiz"),
    ("is-doner-basamak.jpg", "0fda4f03", (0.00, 0.00, 1.00, 1.00), "temiz"),
    ("is-basamak-dikme.jpg", "9f7dbd32", (0.00, 0.00, 1.00, 1.00), "temiz"),
    ("is-kavisli-kupeste.jpg", "0d2993d9", (0.00, 0.06, 1.00, 0.80), "alttaki ayaklar çıkarıldı"),
    ("is-basamak-kaplama.jpg", "3ac2d4f1", (0.18, 0.04, 1.00, 0.84), "soldaki pencere ve alttaki naylon çıkarıldı"),
    ("is-koyu-basamak.jpg", "e24a125a", (0.30, 0.00, 1.00, 0.72), "soldaki kablo ve moloz çıkarıldı"),
    ("is-oluklu-baba.jpg", "592f9581", (0.03, 0.05, 1.00, 0.63), "alttaki moloz ve naylon çıkarıldı"),
]


# Duvardaki dikmeler, birleştirilmiş temiz duvar fotoğrafından (scripts/duvar_birlestir.py).
# Dikmeler rafta asılı olduğu için her biri biraz farklı açıyla sallanıyor. Her birinin
# y=500 ve y=1600'deki orta noktası ölçüldü; dikme kendi açısıyla dikleştirilip kırpılır.
# Model 7: iki kopyada da sol kenarında yeşil çizgi var, temiz orijinal bekleniyor (Soru 27).
# Model 1: orijinal fotoğrafta başlığı kadrajın solundan kesik; yeniden çekimde düzelecek.
DUVAR = "duvar-temiz"
# Kırpma, dikmenin ortasından sola/sağa piksel. Komşu dikmenin kenarı ve yeşil çizgi dışarıda kalsın diye
# 1, 6 ve 8'de dar ve asimetrik tutuldu (kontrol görüntüsüyle doğrulandı).
DIKMELER = [  # (no, üst orta x, alt orta x, sola, sağa)
    (1, 70, 95, 75, 60),
    (2, 187, 239, 95, 95),
    (3, 344, 397, 95, 95),
    (4, 508, 542, 95, 95),
    (5, 675, 690, 95, 95),
    (6, 851, 859, 75, 48),
    (8, 1195, 1165, 90, 68),
    (9, 1363, 1296, 100, 100),
]
Y_UST, Y_ALT = 500, 1600
KIRP_UST, KIRP_ALT = 150, 1880


def dikme_kirp(duvar: Image.Image, ust: int, alt: int, sola: int, saga: int) -> Image.Image:
    import math

    aci = math.degrees(math.atan2(alt - ust, Y_ALT - Y_UST))
    cx, cy = (ust + alt) / 2, (Y_UST + Y_ALT) / 2
    # Saat yönünde -aci kadar döndürünce dikme dikey olur (PIL: pozitif açı = saat yönünün tersi).
    dondu = duvar.rotate(-aci, resample=Image.BICUBIC, center=(cx, cy), fillcolor=(30, 42, 58))
    return dondu.crop((max(0, round(cx - sola)), KIRP_UST, round(cx + saga), KIRP_ALT))


def hazirla() -> None:
    CIKTI.mkdir(parents=True, exist_ok=True)
    for ad, ham, (s, u, r, a), _not in KIRPMALAR:
        im = Image.open(HAM / f"{ham}.jpg")
        im = ImageOps.exif_transpose(im).convert("RGB")
        w, h = im.size
        kutu = (round(s * w), round(u * h), round(r * w), round(a * h))
        kirp = im.crop(kutu)
        # Yeni Image nesnesine kopyalayarak EXIF (GPS dahil) tamamen atılır.
        temiz = Image.new("RGB", kirp.size)
        temiz.paste(kirp)
        temiz.save(CIKTI / ad, quality=92, optimize=True)
        print(f"{ad:28s} {kirp.size[0]:4d}x{kirp.size[1]:<4d}  <- {ham}")
    duvar = Image.open(HAM / f"{DUVAR}.jpg").convert("RGB")
    # Kategori kutusu: 2-6 numaralı dikmelerin üst kısmı (4:3).
    kat = duvar.crop((120, 300, 900, 885))
    temiz = Image.new("RGB", kat.size)
    temiz.paste(kat)
    temiz.save(CIKTI / "kat-dikmeler.jpg", quality=92, optimize=True)
    print(f"{'kat-dikmeler.jpg':28s} {kat.size[0]:4d}x{kat.size[1]:<4d}  <- {DUVAR}")
    # Hakkımızda bölümü: duvarın sol kısmı (4:5). x < 880: 7 numaranın üstündeki yeşil kalem izi dışarıda kalır.
    atolye = duvar.crop((0, 180, 880, 1280))
    temiz = Image.new("RGB", atolye.size)
    temiz.paste(atolye)
    temiz.save(CIKTI / "atolye-duvar.jpg", quality=92, optimize=True)
    print(f"{'atolye-duvar.jpg':28s} {atolye.size[0]:4d}x{atolye.size[1]:<4d}  <- {DUVAR}")
    for no, ust, alt, sola, saga in DIKMELER:
        kirp = dikme_kirp(duvar, ust, alt, sola, saga)
        temiz = Image.new("RGB", kirp.size)
        temiz.paste(kirp)
        ad = f"dikme-{no:02d}.jpg"
        temiz.save(CIKTI / ad, quality=92, optimize=True)
        print(f"{ad:28s} {kirp.size[0]:4d}x{kirp.size[1]:<4d}  <- {DUVAR}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    hazirla()
