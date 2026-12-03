"""Veri dosyalarını denetler. build.py her derlemede bunu çağırır.

İki mod:
  taslak : "?" alanlara izin verilir (sitede sarı "Sorulacak" etiketi çıkar). Yapısal hatalar yine durdurur.
  yayin  : tek bir "?", teyit edilmemiş ürün veya teyit bekleyen site bilgisi varsa durur.
           Basılı broşür ve PDF sadece bu modda üretilir.

Tek başına çalıştırma:  venv\\Scripts\\python.exe dogrula.py [--yayin]
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

KOK = Path(__file__).resolve().parent
VERI = KOK / "data"
FOTO = KOK / "photos" / "src"
DEFTER = VERI / "basilan_numaralar.yaml"

BILINMIYOR = "?"
DURUMLAR = {"Stokta", "Siparişe göre"}
SITE_ZORUNLU = ["ad", "alt_baslik", "telefon", "whatsapp", "eposta", "instagram", "adres",
                "harita_konum", "calisma_saatleri", "kurulus_yili", "usta_adi",
                "agac_turleri", "yuzey_secenekleri", "satis_turleri", "teyit_bekleyen"]
URUN_ZORUNLU = ["numara", "kategori", "foto", "kesit_cm", "boy_cm", "agac", "yuzey", "durum", "teyit", "kaynak"]


@dataclass
class Rapor:
    hatalar: list[str] = field(default_factory=list)      # her modda durdurur
    eksikler: list[str] = field(default_factory=list)     # "?" alanlar: yayında durdurur
    teyitsizler: list[str] = field(default_factory=list)  # onay bekleyenler: yayında durdurur

    def yayina_hazir(self) -> bool:
        return not (self.hatalar or self.eksikler or self.teyitsizler)


def yukle(ad: str) -> Any:
    with open(VERI / ad, encoding="utf-8") as f:
        return yaml.safe_load(f)


def soru_isaretleri(deger: Any, yol: str) -> list[str]:
    """Yapının herhangi bir yerindeki "?" değerlerinin yolunu döndürür."""
    if isinstance(deger, str):
        return [yol] if deger.strip() == BILINMIYOR else []
    if isinstance(deger, dict):
        return [y for k, v in deger.items() for y in soru_isaretleri(v, f"{yol}.{k}")]
    if isinstance(deger, list):
        return [y for i, v in enumerate(deger) for y in soru_isaretleri(v, f"{yol}[{i}]")]
    return []


def sayi_mi(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x > 0


def liste_secimi(urun: dict, alan: str, izinli: list[str], r: Rapor, etiket: str) -> None:
    deger = urun.get(alan)
    if deger == BILINMIYOR:
        return
    if not isinstance(deger, list) or not deger:
        r.hatalar.append(f"{etiket}: '{alan}' bir liste olmalı (ör. [\"Kayın\"]) ya da \"?\"")
        return
    for d in deger:
        if d not in izinli:
            r.hatalar.append(f"{etiket}: '{alan}' içinde bilinmeyen değer '{d}'. İzinli: {izinli}")


def denetle(site: dict, katalog: dict, isler: dict, defter: dict | None) -> Rapor:
    r = Rapor()

    # --- Site ---
    for k in SITE_ZORUNLU:
        if k not in site:
            r.hatalar.append(f"site.yaml: '{k}' alanı yok")
    r.eksikler += [f"site.yaml: {y}" for y in soru_isaretleri(site, "site")]
    for k in site.get("teyit_bekleyen") or []:
        r.teyitsizler.append(f"site.yaml: '{k}' dayının onayını bekliyor")
    wa = str(site.get("whatsapp", ""))
    if wa != BILINMIYOR and not (wa.isdigit() and wa.startswith("90") and len(wa) == 12):
        r.hatalar.append(f"site.yaml: whatsapp '{wa}' 90 ile başlayan 12 haneli olmalı (ör. 905078403981)")
    tel_rakam = "".join(c for c in str(site.get("telefon", "")) if c.isdigit())
    if wa.isdigit() and tel_rakam and "90" + tel_rakam.lstrip("0") != wa:
        r.hatalar.append(f"site.yaml: telefon ({site.get('telefon')}) ile whatsapp ({wa}) aynı numara değil")

    # --- Kategoriler ---
    kategoriler = katalog.get("kategoriler") or []
    kat_idler = [k.get("id") for k in kategoriler]
    if len(kat_idler) != len(set(kat_idler)):
        r.hatalar.append("urunler.yaml: aynı kategori id'si iki kez var")
    for k in kategoriler:
        for alan in ("id", "ad", "tekil", "aciklama"):
            if alan not in k:
                r.hatalar.append(f"urunler.yaml: kategori '{k.get('id')}' içinde '{alan}' yok")
        if k.get("kapak") and not (FOTO / k["kapak"]).is_file():
            r.hatalar.append(f"urunler.yaml: kategori '{k.get('id')}' kapak fotoğrafı yok: {k['kapak']}")
        r.eksikler += [f"urunler.yaml: kategori '{k.get('id')}' {y}"
                       for y in soru_isaretleri(k, "")]

    # --- Ürünler ---
    urunler = katalog.get("urunler") or []
    numaralar: list[int] = []
    for u in urunler:
        etiket = f"urunler.yaml: No {u.get("numara", "?")}"
        eksik_alan = [a for a in URUN_ZORUNLU if a not in u]
        if eksik_alan:
            r.hatalar.append(f"{etiket}: eksik alan(lar) {eksik_alan}")
            continue
        no = u["numara"]
        if not isinstance(no, int) or isinstance(no, bool) or no < 1:
            r.hatalar.append(f"{etiket}: 'numara' 1 veya daha büyük tam sayı olmalı")
            continue
        numaralar.append(no)
        if u["kategori"] not in kat_idler:
            r.hatalar.append(f"{etiket}: kategori '{u['kategori']}' tanımlı değil")
        if u.get("emekli"):
            continue  # Satıştan kalkmış ürün: sadece numarası tutulur.
        if u["foto"] != BILINMIYOR and not (FOTO / u["foto"]).is_file():
            r.hatalar.append(f"{etiket}: fotoğraf bulunamadı: photos/src/{u['foto']}")
        if u["kesit_cm"] != BILINMIYOR and not sayi_mi(u["kesit_cm"]):
            r.hatalar.append(f"{etiket}: kesit_cm sayı olmalı (ör. 4.5) ya da \"?\"")
        boy = u["boy_cm"]
        if boy != BILINMIYOR and not (isinstance(boy, list) and boy and all(sayi_mi(b) for b in boy)):
            r.hatalar.append(f"{etiket}: boy_cm sayı listesi olmalı (ör. [85, 90]) ya da \"?\"")
        liste_secimi(u, "agac", site.get("agac_turleri") or [], r, etiket)
        liste_secimi(u, "yuzey", site.get("yuzey_secenekleri") or [], r, etiket)
        if u["durum"] != BILINMIYOR and u["durum"] not in DURUMLAR:
            r.hatalar.append(f"{etiket}: durum '{u['durum']}' olamaz. İzinli: {sorted(DURUMLAR)} ya da \"?\"")
        if not isinstance(u["teyit"], bool):
            r.hatalar.append(f"{etiket}: teyit true ya da false olmalı")
        elif not u["teyit"]:
            r.teyitsizler.append(f"{etiket}: dayı henüz onaylamadı")
        alanlar = {k: v for k, v in u.items() if k != "kaynak"}
        r.eksikler += [f"{etiket}: {y.lstrip('.')}" for y in soru_isaretleri(alanlar, "")]

    # Numaralar 1..N kesintisiz olmalı: ürün silinmez, emekli edilir.
    tekrar = sorted({n for n in numaralar if numaralar.count(n) > 1})
    if tekrar:
        r.hatalar.append(f"urunler.yaml: aynı numara birden fazla üründe: {tekrar}")
    if numaralar and sorted(set(numaralar)) != list(range(1, max(numaralar) + 1)):
        bos = sorted(set(range(1, max(numaralar) + 1)) - set(numaralar))
        r.hatalar.append(f"urunler.yaml: numaralarda boşluk var {bos}. Ürün silinmez; 'emekli: true' yapılır.")

    # Basılmış numara başka kategoriye geçemez (broşürdeki No 7 hep aynı şey olmalı).
    if defter:
        kat_by_no = {u.get("numara"): u.get("kategori") for u in urunler}
        for no, kat in defter.items():
            if no not in kat_by_no:
                r.hatalar.append(f"No {no} basılı broşürde var ama urunler.yaml'dan silinmiş. Emekli edin, silmeyin.")
            elif kat_by_no[no] != kat:
                r.hatalar.append(f"No {no} broşürde '{kat}' olarak basıldı, şimdi '{kat_by_no[no]}'. Numara değiştirilemez.")

    # --- İşler (galeri) ---
    for i, is_ in enumerate(isler.get("isler") or []):
        if not (FOTO / str(is_.get("foto"))).is_file():
            r.hatalar.append(f"isler.yaml: {i + 1}. iş fotoğrafı bulunamadı: {is_.get('foto')}")
        if not str(is_.get("aciklama", "")).strip():
            r.hatalar.append(f"isler.yaml: {i + 1}. işin açıklaması boş")

    return r


def hepsini_yukle() -> tuple[dict, dict, dict, dict | None]:
    defter = yaml.safe_load(DEFTER.read_text(encoding="utf-8")) if DEFTER.exists() else None
    return yukle("site.yaml"), yukle("urunler.yaml"), yukle("isler.yaml"), defter


def defteri_guncelle(katalog: dict) -> None:
    """Yayın derlemesinden sonra çağrılır: basılan her numaranın kategorisini kalıcı kaydeder."""
    defter = yaml.safe_load(DEFTER.read_text(encoding="utf-8")) if DEFTER.exists() else {}
    defter = defter or {}
    for u in katalog.get("urunler") or []:
        defter.setdefault(u["numara"], u["kategori"])
    DEFTER.write_text(
        "# Otomatik: yayına çıkmış/basılmış numaralar. Elle değiştirmeyin.\n"
        + yaml.safe_dump(defter, allow_unicode=True, sort_keys=True),
        encoding="utf-8",
    )


def yazdir(r: Rapor, yayin: bool) -> None:
    def bolum(baslik: str, satirlar: list[str]) -> None:
        if satirlar:
            print(f"\n{baslik} ({len(satirlar)}):")
            for s in satirlar:
                print(f"  - {s}")

    bolum("HATA (düzeltilmeden derlenmez)", r.hatalar)
    if yayin:
        bolum("SORULACAK (\"?\")", r.eksikler)
        bolum("ONAY BEKLEYEN", r.teyitsizler)
    else:
        print(f"\nTaslak: {len(r.eksikler)} \"?\" alan, {len(r.teyitsizler)} onay bekleyen kayıt (taslakta sorun değil).")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    yayin = "--yayin" in sys.argv
    r = denetle(*hepsini_yukle())
    yazdir(r, yayin)
    if r.hatalar or (yayin and not r.yayina_hazir()):
        print("\nSONUÇ: DURDU.")
        return 1
    print("\nSONUÇ: TAMAM.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
