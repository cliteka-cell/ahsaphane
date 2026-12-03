"""dogrula.py testleri: basılı bir hatanın sızmasını önleyen kuralların gerçekten durdurduğunu kanıtlar."""
import copy

import pytest

import dogrula as d


@pytest.fixture
def veri():
    site, katalog, isler, _ = d.hepsini_yukle()
    return copy.deepcopy(site), copy.deepcopy(katalog), copy.deepcopy(isler)


def tam_teyitli(site, katalog):
    """Bütün '?' alanları doldurulmuş, her şeyi onaylanmış bir kopya üretir."""
    site = copy.deepcopy(site)
    katalog = copy.deepcopy(katalog)
    site.update(harita_konum="41.1,31.4", calisma_saatleri="Hafta içi 08.00-18.00",
                kurulus_yili=2000, usta_adi="Ayhan Usta", satis_turleri=["Toptan", "Perakende"],
                teyit_bekleyen=[])
    for k in katalog["kategoriler"]:
        k["aciklama"] = "x"
    for u in katalog["urunler"]:
        u.update(foto=u["foto"] if u["foto"] != "?" else "dikme-01.jpg", kesit_cm=4.5, boy_cm=[85],
                 agac=["Kayın"], yuzey=["Ham"], durum="Stokta", teyit=True)
    return site, katalog


def test_gercek_veri_taslakta_gecer(veri):
    r = d.denetle(*veri, None)
    assert r.hatalar == []
    assert r.eksikler and r.teyitsizler  # bugün bilinmeyenler var


def test_gercek_veri_yayinda_durur(veri):
    assert not d.denetle(*veri, None).yayina_hazir()


def test_tam_doldurulmus_veri_yayina_hazir(veri):
    site, katalog = tam_teyitli(veri[0], veri[1])
    r = d.denetle(site, katalog, veri[2], None)
    assert r.yayina_hazir(), r


def test_tek_soru_isareti_yayini_durdurur(veri):
    site, katalog = tam_teyitli(veri[0], veri[1])
    katalog["urunler"][4]["boy_cm"] = "?"
    r = d.denetle(site, katalog, veri[2], None)
    assert not r.yayina_hazir() and any("No 5" in e for e in r.eksikler)


def test_teyitsiz_urun_yayini_durdurur(veri):
    site, katalog = tam_teyitli(veri[0], veri[1])
    katalog["urunler"][0]["teyit"] = False
    assert not d.denetle(site, katalog, veri[2], None).yayina_hazir()


def test_silinen_urun_bosluk_hatasi_verir(veri):
    site, katalog, isler = veri
    del katalog["urunler"][3]  # No 4 silindi
    r = d.denetle(site, katalog, isler, None)
    assert any("boşluk" in h for h in r.hatalar)


def test_emekli_urun_bosluk_yaratmaz(veri):
    site, katalog, isler = veri
    katalog["urunler"][3]["emekli"] = True
    assert d.denetle(site, katalog, isler, None).hatalar == []


def test_ayni_numara_iki_kez(veri):
    site, katalog, isler = veri
    katalog["urunler"][1]["numara"] = 1
    r = d.denetle(site, katalog, isler, None)
    assert any("birden fazla" in h for h in r.hatalar)


def test_basili_numara_kategori_degistiremez(veri):
    site, katalog, isler = veri
    katalog["urunler"][6]["kategori"] = "sehpa"  # No 7 broşürde dikme olarak basıldı
    r = d.denetle(site, katalog, isler, {7: "dikme"})
    assert any("No 7" in h and "Numara değiştirilemez" in h for h in r.hatalar)


def test_basili_numara_silinemez(veri):
    site, katalog, isler = veri
    r = d.denetle(site, katalog, isler, {10: "dikme"})
    assert any("No 10" in h for h in r.hatalar)


@pytest.mark.parametrize("alan,deger", [
    ("agac", ["Ceviz"]),          # listede olmayan ağaç
    ("yuzey", "Ham"),             # liste değil
    ("durum", "Var"),             # izinli olmayan durum
    ("kesit_cm", "4,5"),          # sayı değil
    ("boy_cm", [85, "90"]),       # karışık liste
    ("foto", "yok.jpg"),          # dosya yok
    ("kategori", "masa"),         # tanımsız kategori
])
def test_gecersiz_degerler_yakalanir(veri, alan, deger):
    site, katalog, isler = veri
    katalog["urunler"][0][alan] = deger
    assert d.denetle(site, katalog, isler, None).hatalar


def test_telefon_whatsapp_uyusmazligi(veri):
    site, katalog, isler = veri
    site["whatsapp"] = "905078403980"
    assert any("aynı numara değil" in h for h in d.denetle(site, katalog, isler, None).hatalar)
