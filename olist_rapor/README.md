# Olist Otomatik Satış Raporu (Haftalık / Aylık)

Olist e-ticaret verisini okuyan, temizleyen ve analiz eden bir Python programı. Grafikleri çizer, sonuçları **PDF rapor** olarak `raporlar/` klasörüne kaydeder. İsterseniz raporu e-postayla da gönderir.

## Klasör yapısı

```
olist_rapor/
├── main.py                 ← Programı başlatan dosya (bunu çalıştırırsınız)
├── config.yaml             ← Ayarlar (RAPOR DÖNEMİ, eşik değerleri, şirket adı, e-posta)
├── requirements.txt        ← Gerekli kütüphaneler
├── ornek_veri_olustur.py   ← Deneme için sahte Olist verisi üretir
├── dokumanlar/
│   └── Rapor_Sorulari.pdf  ← Raporun cevap verdiği 28 soru ve nasıl hesaplandıkları
├── rapor/                  ← Programın modülleri
│   ├── ayarlar.py          ← config.yaml'ı okur, klasörleri hazırlar
│   ├── donem.py            ← Haftalık / aylık dönem hesapları (tarih aralıkları, etiketler)
│   ├── veri.py             ← CSV dosyalarını okur
│   ├── temizlik.py         ← Hatalı/tekrar eden kayıtları bulur ve düzeltir
│   ├── analiz.py           ← Tüm hesaplamalar ve otomatik yorumlar
│   ├── uyarilar.py         ← Eşik aşımı uyarıları
│   ├── grafikler.py        ← matplotlib ile grafikler
│   ├── pdf_rapor.py        ← reportlab ile PDF
│   ├── eposta.py           ← PDF'i e-postayla gönderme
│   └── bicim.py            ← Sayıları Türkçe biçimde yazma (12.345,67)
├── veri/                   ← CSV dosyaları buraya
├── raporlar/               ← PDF raporlar buraya kaydedilir
├── grafikler/              ← Grafik resimleri (her dönem ayrı klasör)
└── loglar/rapor.log        ← Programın çalışma kaydı
```

## Kodu okurken

- Her dosyanın en üstünde, o dosyada projenin hangi işlemlerinin yapıldığını anlatan bir başlık bölümü var.
- Kodun her bölümünün üstünde ne yaptığını anlatan açıklama satırları var.
- Raporun 28 sorusunun her biri kodda **S1, S2 … S28** diye işaretli. Bu numaralar `dokumanlar/Rapor_Sorulari.pdf` belgesindekilerle aynı. Örneğin `analiz.py` içinde `S24` satırının altındaki kod 24. soruyu cevaplıyor.
- Okumaya `main.py` dosyasından başlamanız önerilir. Programın tüm akışı oradan izlenebilir.

## Kurulum

1. Python 3.10 veya üstünü kurun (python.org).
2. Bu klasörü VS Code ile açın ve terminalde şunu çalıştırın:

```
pip install -r requirements.txt
```

## Veriyi hazırlama

**Seçenek A, örnek veriyle hemen deneme:**
```
python ornek_veri_olustur.py
```
Bu komut `veri/` klasörüne Olist formatında sahte veri üretir. Veride bilerek hatalı kayıtlar da vardır, temizleme adımını görmek için.

**Seçenek B, gerçek veri:**
Kaggle'da "Brazilian E-Commerce Public Dataset by Olist" (`olistbr/brazilian-ecommerce`) veri setini indirin. Zip'ten çıkan CSV dosyalarını `veri/` klasörüne koyun. Gereken dosyalar:
`olist_orders_dataset.csv`, `olist_order_items_dataset.csv`, `olist_order_payments_dataset.csv`, `olist_order_reviews_dataset.csv`, `olist_customers_dataset.csv`, `olist_products_dataset.csv`, `olist_sellers_dataset.csv`, `product_category_name_translation.csv`

## Rapor dönemini seçme (haftalık / aylık)

**Yol 1, ayar dosyasından (kalıcı):** `config.yaml` içindeki satırı değiştirin:
```yaml
rapor:
  donem: aylik      # ya da: haftalik
```

**Yol 2, komut satırından (o seferlik):** `--donem` verirseniz ayar dosyasındaki değerin yerine o kullanılır.

| | Haftalık | Aylık |
|---|---|---|
| Kapsadığı süre | Pazartesi – Pazar | Ayın 1'i – son günü |
| Karşılaştırma | Geçen hafta | Geçen ay **ve** geçen yılın aynı ayı |
| Günlük ciro grafiği | 7 gün, yan yana çubuklar | Ayın günleri, iki çizgi (hafta sonları gölgeli) |
| Trend grafiği | Son 12 hafta, 4 haftalık hareketli ortalama | Son 12 ay, 3 aylık hareketli ortalama |
| Yoğunluk ve satıcı analizi | Son 4 hafta | Ayın tamamı |
| PDF adı | `Haftalik_Rapor_2018-08-20.pdf` | `Aylik_Rapor_2018-08.pdf` |

## Çalıştırma

```
python main.py                                   # config.yaml'daki dönem, verideki son tam dönem
python main.py --donem aylik                     # Son tam ayın raporu
python main.py --donem aylik --tarih 2017-11-15  # Kasım 2017 raporu
python main.py --donem haftalik --tarih 2017-11-24   # O günü içeren hafta (20–26.11.2017)
python main.py --donem aylik --adet 6            # Son 6 ayın her biri için ayrı PDF
python main.py --mail                            # Raporu e-postayla da gönder
```

`--tarih` için raporlamak istediğiniz dönemin **içindeki herhangi bir gün** yeterlidir.

> **Not:** Olist verisi 2016-2018 yıllarına aittir. Program "bugün" yerine verideki son tam dönemi raporlar. `--tarih` ile geçmişteki herhangi bir dönemi seçebilirsiniz. Böylece otomasyon, geçmiş veri "yeniden oynatılarak" denenebilir. Verinin ilk döneminde karşılaştırılacak geçmiş olmadığı için değişim alanları "–" görünür.

## Raporda neler var?

| Bölüm | İçerik |
|---|---|
| Özet sayfası | 8 gösterge kartı (ciro, sipariş, sepet, yeni müşteri, puan, geç teslim, teslim süresi, iptal) ve değişim okları, uyarılar, dönemin özeti |
| 1. Satışlar | Günlük ciro (bu dönem / önceki dönem), 12 dönemlik trend ve hareketli ortalama |
| 2. Ürünler ve bölgeler | En çok satan 10 kategori ve değişimleri, eyaletlere göre ciro |
| 3. Müşteri davranışı | Gün × saat yoğunluk haritası, ödeme yöntemleri, taksit–sepet ilişkisi, tekrar müşteri oranı |
| 4. Teslimat ve memnuniyet | Teslim süresi dağılımı, geç teslimin puana etkisi |
| 5. Satıcılar | En iyi 10 satıcı, Pareto (80/20) analizi, riskli satıcılar |
| 6. Veri kalitesi | Bulunan hatalar ve uygulanan işlemler |

## Ayarlar (config.yaml)

Kodu değiştirmeden şunları ayarlayabilirsiniz: rapor dönemi (haftalık/aylık), şirket adı, trend için kaç dönem geriye bakılacağı, uyarı eşikleri (ciro düşüşü, geç teslim oranı, minimum puan...) ve e-posta bilgileri.

## E-posta gönderimi (isteğe bağlı)

1. `config.yaml` içinde `eposta` bölümünü doldurun.
2. Şifreyi **koda yazmayın**. Ortam değişkeni olarak tanımlayın:
   - Windows: `setx RAPOR_MAIL_SIFRE "uygulama-sifreniz"` (sonra terminali kapatıp açın)
   - Mac/Linux: `export RAPOR_MAIL_SIFRE="uygulama-sifreniz"`
3. Gmail için normal şifre çalışmaz. Google hesabınızda "Uygulama şifresi" oluşturmanız gerekir.

## Otomatik çalıştırma (zamanlayıcı)

**Windows, Görev Zamanlayıcı:**
1. Başlat menüsünde "Görev Zamanlayıcı"yı açın, ardından "Temel Görev Oluştur"a tıklayın.
2. Tetikleyici: haftalık rapor için "Haftalık, Pazartesi 09:00"; aylık rapor için "Aylık, 1. gün 09:00".
3. Eylem: Program başlat.
   - Program: `python` (ya da `where python` komutunun gösterdiği tam yol)
   - Bağımsız değişkenler: `main.py --donem haftalik` (ya da `--donem aylik`)
   - Başlangıç yeri: bu klasörün tam yolu (ör. `C:\Users\ad\olist_rapor`)

**Mac / Linux, cron:**
`crontab -e` komutuyla şu satırı ekleyin:
```
# Her Pazartesi 09:00 haftalık rapor
0 9 * * 1 cd /tam/yol/olist_rapor && /usr/bin/python3 main.py --donem haftalik >> loglar/cron.log 2>&1
# Her ayın 1'i 09:00 aylık rapor
0 9 1 * * cd /tam/yol/olist_rapor && /usr/bin/python3 main.py --donem aylik >> loglar/cron.log 2>&1
```
Aynı anda iki zamanlanmış görev kurarak hem haftalık hem aylık rapor alabilirsiniz.

Bilgisayar o saatte açık olmalıdır. Program çalıştıktan sonra ne olduğunu `loglar/rapor.log` dosyasından görebilirsiniz.
