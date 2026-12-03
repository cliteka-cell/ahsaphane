# Ahşaphane: site, katalog ve broşür

Ayhan Usta'nın atölyesi için web sitesi. Bütün bilgiler `data/` klasöründeki üç dosyadan gelir;
site (ve ileride PDF katalog ile broşür) bu dosyalardan otomatik üretilir. HTML'e elle dokunulmaz.

| Dosya | İçinde ne var |
|---|---|
| `data/site.yaml` | Ad, telefon, adres, çalışma saatleri, ağaç ve yüzey seçenekleri |
| `data/urunler.yaml` | Kategoriler ve numaralı ürünler |
| `data/isler.yaml` | "Yaptığımız işler" fotoğrafları ve açıklamaları |

## Kurulum (bir kez)

```powershell
python -m venv venv
venv\Scripts\python.exe -m pip install jinja2 pyyaml pillow numpy "playwright==1.55.0" pytest fonttools brotli
```

## Günlük kullanım

```powershell
venv\Scripts\python.exe build.py                 # taslak: dist\ klasörüne üretir
venv\Scripts\python.exe scripts\kontrol.py       # her sayfayı telefon ve masaüstünde denetler
venv\Scripts\python.exe -m pytest -q tests       # veri kurallarının testleri
```

Yayın (gerçek site):

```powershell
venv\Scripts\python.exe build.py --yayin --taban-url https://ALAN-ADI
```

Yayın modu, tek bir `"?"` ya da onaylanmamış (`teyit: false`) bilgi varken **çalışmaz**. Bu bilerek böyle:
basılı broşüre yanlış ya da eksik bilgi gitmesin.

## Kurallar

1. **Bilinmeyen bilgi `"?"` yazılır.** Tahmin yazılmaz. Taslakta sarı "Sorulacak" etiketi olarak görünür.
2. **Ürün numaraları 1'den başlar, kesintisiz devam eder ve asla değişmez.** Broşürde "No 7" yazan şey
   sitede de hep aynı ürün olmalı.
   - Yeni ürün: en büyük numaranın bir fazlası.
   - Satıştan kalkan ürün **silinmez**, `emekli: true` yapılır. Sitede görünmez, numarası boş kalır.
   - Yayından sonra `data/basilan_numaralar.yaml` otomatik oluşur; basılmış bir numaranın kategorisi değişirse derleme durur.
3. **Dayı onaylamadan `teyit: true` yapılmaz.** Onay: bilgiler ona WhatsApp'tan gösterilir, "tamam" der.
4. YAML'da ürün numarası alanının adı `numara`'dır. `no:` yazmayın: YAML onu "hayır" (false) olarak okur.

## Yeni ürün ekleme

1. Fotoğrafı `photos/src/` içine koyun (ör. `dikme-10.jpg`). Fotoğraf rehberine uygun olsun: lacivert duvar, tek ürün, düz.
2. `data/urunler.yaml` sonuna yeni kayıt ekleyin (bir öncekini kopyalayıp değiştirin).
3. `build.py` ve `scripts\kontrol.py` çalıştırın; "Toplam sorun: 0" görmelisiniz.

## Fotoğraflar

- `photos/raw/`: ham fotoğraflar (git'e girmez).
- `photos/src/`: siteye giren kırpılmış fotoğraflar. `scripts/fotolari_hazirla.py` üretir ve EXIF/GPS bilgisini siler.
- `scripts/duvar_birlestir.py`: dayının üstüne çizim yaptığı iki duvar fotoğrafından temiz kopya çıkarır (aynı orijinalin iki kopyası).
- `docs/fotograf-rehberi/`: dayıya gönderilen 6 sayfalık çekim rehberi. `scripts/rehberi_ciz.py` PNG'leri yeniden üretir.

## Teknik notlar

- Saf HTML + CSS, JavaScript yok. Yazı tipleri (Fraunces, Source Sans 3; OFL lisanslı) Türkçe karakterlere göre küçültüldü, kendi sunucumuzda.
- Bütün sayfalar `lang="tr"`: büyük harfte "i" doğru şekilde "İ" olur.
- Taslak derlemesi arama motorlarına kapalıdır (meta etiketi, robots.txt ve `_headers`; GitHub Pages `_headers` dosyasını okumaz, meta etiketi yeterli).

## Yayın: GitHub Pages

Şimdilik site **https://cliteka-cell.github.io/ahsaphane/** adresinde, taslak modunda.
`main` dalına her `git push` sonrası `.github/workflows/pages.yml` siteyi derleyip birkaç dakikada yayınlar; elle bir şey yüklenmez.

Site bir alt klasörde (`/ahsaphane/`) durduğu için derleme `--yol-on-eki /ahsaphane` ile yapılır: her site içi adres bu önekle başlar.
Yerelde aynısını denemek için:

```powershell
venv\Scripts\python.exe build.py --yol-on-eki /ahsaphane
venv\Scripts\python.exe scripts\kontrol.py --yol-on-eki /ahsaphane
venv\Scripts\python.exe scripts\kontrol.py --yol-on-eki /ahsaphane --adres https://cliteka-cell.github.io/ahsaphane   # canlı siteyi denetler
```

Git Bash'te `/ahsaphane` bir Windows yoluna çevrilir; orada `ahsaphane` (eğik çizgisiz) yazın ya da PowerShell kullanın.

Alan adı alınınca: iş akışında `--yol-on-eki` kaldırılır, `--taban-url` alan adı olur. Gerçek yayına geçerken `--yayin` eklenir.
