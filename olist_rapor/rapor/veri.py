# ==============================================================================
#  DOSYA : rapor/veri.py
#  GÖREV : Olist veri setinin 8 CSV dosyasını veri/ klasöründen okur.
# ------------------------------------------------------------------------------
#  BU DOSYADA YAPILAN İŞLEMLER
#    1. Gereken 8 dosyanın veri/ klasöründe olup olmadığını kontrol eder
#    2. Eksik dosya varsa hangilerinin eksik olduğunu söyleyen bir hata verir
#    3. Her dosyayı pandas ile okuyup bir DataFrame'e (tabloya) çevirir
#    4. Tabloları {"siparisler": tablo, "kalemler": tablo, ...} sözlüğünde döndürür
#
#  PROJEDEKİ YERİ
#    main.py çağırır → okunan ham tablolar temizlik.py'ye gider.
#
#  VERİ NEREDEN GELİYOR?
#    Program internete bağlanmaz. veri/ klasörüne konmuş dosyaları okur:
#      • Gerçek veri: Kaggle "Brazilian E-Commerce Public Dataset by Olist"
#      • Örnek veri : python ornek_veri_olustur.py
#    Gerçek bir şirkette veri veritabanından (pd.read_sql) ya da bir API'den
#    gelebilir. O durumda sadece bu dosya değişir; programın geri kalanı aynı kalır.
# ==============================================================================

import logging
from pathlib import Path

import pandas as pd   # Tablo (DataFrame) işlemleri için

log = logging.getLogger(__name__)

# ------------------------------------------------------------------------------
#  OKUNACAK DOSYALAR
#  Sol taraf: programın içinde kullandığımız kısa Türkçe ad
#  Sağ taraf: Kaggle'daki gerçek dosya adı
# ------------------------------------------------------------------------------
DOSYALAR = {
    "siparisler": "olist_orders_dataset.csv",              # Sipariş tarihleri, durumu, teslimat
    "kalemler": "olist_order_items_dataset.csv",           # Siparişteki ürünler, fiyat, kargo, satıcı
    "odemeler": "olist_order_payments_dataset.csv",        # Ödeme türü, taksit, tutar
    "yorumlar": "olist_order_reviews_dataset.csv",         # Müşteri puanı (1-5) ve yorumu
    "musteriler": "olist_customers_dataset.csv",           # Müşterinin eyaleti, kişi kimliği
    "urunler": "olist_products_dataset.csv",               # Ürün kategorisi
    "saticilar": "olist_sellers_dataset.csv",              # Satıcı bilgisi
    "ceviri": "product_category_name_translation.csv",     # Kategori adları: Portekizce → İngilizce
}


# Kendi hata türümüz: main.py bu hatayı yakalayıp anlaşılır bir mesaj gösterir.
class VeriBulunamadiHatasi(Exception):
    """Gerekli CSV dosyalarından biri eksik olduğunda fırlatılır."""


# ------------------------------------------------------------------------------
#  VERİYİ YÜKLEME
# ------------------------------------------------------------------------------
def veriyi_yukle(veri_klasoru: Path) -> dict[str, pd.DataFrame]:
    # 1) Önce eksik dosya var mı bak. Okumaya başladıktan sonra yarıda
    #    hata almaktansa baştan hepsini kontrol etmek daha anlaşılırdır.
    eksik = [ad for ad in DOSYALAR.values() if not (veri_klasoru / ad).exists()]
    if eksik:
        raise VeriBulunamadiHatasi(
            f"'{veri_klasoru}' klasöründe şu dosyalar yok: {', '.join(eksik)}\n"
            "Kaggle'dan Olist veri setini indirip bu klasöre koyun ya da "
            "'python ornek_veri_olustur.py' ile örnek veri üretin."
        )

    # 2) Dosyaları tek tek oku
    tablolar = {}
    for kisa_ad, dosya in DOSYALAR.items():
        # dtype=str: Her şeyi önce METİN olarak oku. Sayılara ve tarihlere
        # temizlik.py'de kontrollü şekilde çevireceğiz. Böylece "30 Şubat" gibi
        # hatalı değerler okuma sırasında programı çökertmez; sayılıp raporlanır.
        # encoding="utf-8-sig": Bazı CSV'lerin başındaki görünmez BOM karakterini
        # temizler (yoksa ilk sütunun adı bozuk okunabilir).
        df = pd.read_csv(veri_klasoru / dosya, dtype=str, encoding="utf-8-sig")
        tablolar[kisa_ad] = df
        log.info("%-12s okundu: %7d satır", kisa_ad, len(df))
    return tablolar
