
#  DOSYA : rapor/temizlik.py
#  GÖREV : Ham veriyi temizler, veri kalitesi kaydı tutar ve 8 tabloyu
#          analizde kullanılacak 2 ana tabloya dönüştürür.
# ------------------------------------------------------------------------------
#  BU DOSYADA YAPILAN İŞLEMLER
#    A) temizle() — Veri temizleme
#       1. Tüm tablolarda tekrar eden satırları siler
#       2. Sipariş tarihlerini metinden tarihe çevirir; okunamayanları ayırır
#          ("2017-02-30", "bilinmiyor", boş hücre)
#       3. Gelecekteki tarihleri (ör. 2081 yazım hatası) ayırır
#       4. Teslim tarihi alış tarihinden önce görünen siparişlerin teslim tarihini boşaltır
#       5. Sıfır/negatif/boş fiyatlı ürün kalemlerini ayırır
#       6. 1-5 dışındaki yorum puanlarını ayırır; bir siparişe birden fazla yorum varsa sonuncuyu tutar
#       7. Kategori adlarındaki boşluk/büyük harf farkını düzeltir, boş kategoriye "bilinmiyor" yazar
#       → Her adımda kaç kaydın etkilendiği KaliteRaporu'na yazılır (S28)
#
#    B) analiz_tablolarini_olustur() — Tabloları birleştirme (veritabanındaki JOIN gibi)
#       1. "kalem" tablosu  : her satır bir ürün (kategori, satıcı, fiyat, sipariş tarihi)
#       2. "siparis" tablosu: her satır bir sipariş (tutar, müşteri, eyalet, ödeme, puan)
#       3. Hesaplanan yeni sütunlar: toplam_tutar, teslim_suresi_gun, gec_kaldi, gecerli
#
#  PROJEDEKİ YERİ
#    veri.py'den ham tabloları alır → siparis ve kalem tablolarını analiz.py'ye verir.
#    Kalite kaydı pdf_rapor.py'ye gider (PDF'in "Veri kalitesi" sayfası).

import logging
from dataclasses import dataclass, field

import pandas as pd

log = logging.getLogger(__name__)

# Sipariş tablosundaki tarih sütunları (Olist'teki İngilizce adlarıyla)
SIPARIS_TARIHLERI = [
    "order_purchase_timestamp",        # Müşterinin sipariş verdiği an (alış tarihi)
    "order_approved_at",               # Ödemenin onaylandığı an
    "order_delivered_carrier_date",    # Kargoya verildiği an
    "order_delivered_customer_date",   # Müşteriye teslim edildiği an
    "order_estimated_delivery_date",   # Müşteriye söylenen tahmini teslim tarihi
]


# ------------------------------------------------------------------------------
#  VERİ KALİTESİ KAYDI
#  Her temizlik adımı buraya bir satır ekler: (tablo, sorun, adet, yapılan işlem)
#  Sonunda bu satırlar PDF'in "Veri kalitesi" tablosu olur.
# ------------------------------------------------------------------------------
@dataclass
class KaliteRaporu:
    # field(default_factory=list): her yeni KaliteRaporu kendi boş listesiyle başlar
    satirlar: list = field(default_factory=list)

    def ekle(self, tablo, sorun, adet, islem):
        # Sorun hiç yoksa (adet 0) tabloya satır ekleme, rapor kalabalıklaşmasın
        if adet > 0:
            self.satirlar.append((tablo, sorun, int(adet), islem))
            # Ekrana ve log dosyasına da uyarı olarak yaz
            log.warning("[%s] %s: %d kayıt → %s", tablo, sorun, adet, islem)

    def tablo(self) -> pd.DataFrame:
        # Listeyi PDF'e konabilecek bir tabloya çevir
        return pd.DataFrame(self.satirlar, columns=["Tablo", "Sorun", "Adet", "İşlem"])


# Yardımcı: bir tablodaki birebir aynı satırları sayar, kaydeder ve siler
def _tekrarlari_sil(df, ad, kalite):
    adet = df.duplicated().sum()               # Kendisinden önce aynısı olan satır sayısı
    kalite.ekle(ad, "Tekrar eden satır", adet, "Silindi")
    return df.drop_duplicates()                # İlk görüleni tutar, kopyaları siler


#  A) VERİ TEMİZLEME
#  Girdi : {"siparisler": tablo, ...} ham tablolar
#  Çıktı : (temiz tablolar, KaliteRaporu)
def temizle(t: dict[str, pd.DataFrame]):
    kalite = KaliteRaporu()
    # Ham tabloların kopyasıyla çalış; orijinal veri değişmesin
    t = {ad: df.copy() for ad, df in t.items()}

    #  1) Tüm tablolarda tekrar eden satırlar 
    for ad in t:
        t[ad] = _tekrarlari_sil(t[ad], ad, kalite)

    # ---- 2) Sipariş tarihleri -------------------------------------------------------
    s = t["siparisler"]
    ham_alis = s["order_purchase_timestamp"]   # Çeviriden önceki metin hâli (boş mu, hatalı mı ayırmak için)
    for sutun in SIPARIS_TARIHLERI:
        # errors="coerce": çevrilemeyen değer hata vermez, NaT (boş tarih) olur
        # format: Olist'teki biçim "2017-10-02 10:56:33"
        s[sutun] = pd.to_datetime(s[sutun], errors="coerce", format="%Y-%m-%d %H:%M:%S")

    # Çeviriden sonra boş olan alış tarihleri iki türlü olabilir:
    gecersiz = s["order_purchase_timestamp"].isna()      # Şu an tarih olmayanlar
    bos = ham_alis.isna()                                # Zaten baştan boş olanlar
    kalite.ekle("siparisler", "Alış tarihi boş", (gecersiz & bos).sum(), "Analiz dışı")
    # Baştan boş değildi ama tarihe çevrilemedi → "30 Şubat", "bilinmiyor" gibi
    kalite.ekle("siparisler", "Alış tarihi okunamadı (ör. 30 Şubat, metin)",
                (gecersiz & ~bos).sum(), "Analiz dışı")

    # Bugünden ileri tarihli sipariş olamaz → büyük ihtimalle yazım hatası (2081 gibi)
    gelecek = s["order_purchase_timestamp"] > pd.Timestamp.today()
    kalite.ekle("siparisler", "Alış tarihi gelecekte (yazım hatası?)", gelecek.sum(), "Analiz dışı")
    # ~ işareti "değil" demek: geçersiz OLMAYAN ve gelecekte OLMAYAN satırları tut
    s = s[~gecersiz & ~gelecek].copy()

    ters = s["order_delivered_customer_date"] < s["order_purchase_timestamp"]
    kalite.ekle("siparisler", "Teslim tarihi alış tarihinden önce", ters.sum(),
                "Teslim tarihi boşaltıldı")
    s.loc[ters, "order_delivered_customer_date"] = pd.NaT

    # Aynı sipariş numarası farklı içerikle iki kez geçiyorsa ilkini tut
    cift = s["order_id"].duplicated()
    kalite.ekle("siparisler", "Aynı sipariş no ile farklı kayıt", cift.sum(), "İlki tutuldu")
    t["siparisler"] = s[~cift].copy()

    # ---- 3) Sipariş kalemleri: sayılara çevir, fiyatı kontrol et --------------------
    k = t["kalemler"]
    for sutun in ("price", "freight_value", "order_item_id"):
        # pd.to_numeric: metni sayıya çevirir; çevrilemeyen NaN (boş) olur
        k[sutun] = pd.to_numeric(k[sutun], errors="coerce")
    # Fiyatı sıfır, negatif ya da boş olan ürün satışı mantıksız → analiz dışı
    hatali_fiyat = (k["price"] <= 0) | k["price"].isna()
    kalite.ekle("kalemler", "Fiyat sıfır, negatif ya da boş", hatali_fiyat.sum(), "Analiz dışı")
    k = k[~hatali_fiyat].copy()
    # Kargo ücreti boşsa 0 kabul et (ücretsiz kargo)
    k["freight_value"] = k["freight_value"].fillna(0)
    t["kalemler"] = k

    # ---- 4) Ödemeler: sayılara çevir ------------------------------------------------
    o = t["odemeler"]
    o["payment_value"] = pd.to_numeric(o["payment_value"], errors="coerce")
    o["payment_installments"] = pd.to_numeric(o["payment_installments"], errors="coerce")
    t["odemeler"] = o

    # ---- 5) Yorumlar: puan 1-5 arası olmalı, sipariş başına tek yorum ---------------
    y = t["yorumlar"]
    y["review_score"] = pd.to_numeric(y["review_score"], errors="coerce")
    y["review_creation_date"] = pd.to_datetime(y["review_creation_date"], errors="coerce")
    # between(1, 5): 1 ile 5 arasında mı? (~ ile tersini alıp geçersizleri buluyoruz)
    gecersiz_puan = ~y["review_score"].between(1, 5)
    kalite.ekle("yorumlar", "Puan 1-5 aralığı dışında", gecersiz_puan.sum(), "Analiz dışı")
    y = y[~gecersiz_puan].copy()
    # Bir siparişe birden fazla yorum varsa en son yazılanı tut:
    # tarihe göre sırala → keep="last" ile sonuncu hariç tekrarları işaretle
    y = y.sort_values("review_creation_date")
    coklu = y["order_id"].duplicated(keep="last")
    kalite.ekle("yorumlar", "Bir siparişe birden fazla yorum", coklu.sum(), "En son yorum tutuldu")
    t["yorumlar"] = y[~coklu].copy()

    #  Ürün kategorileri
    u = t["urunler"]
    eski = u["product_category_name"].copy()
    # " Cama_Mesa_Banho " → "cama_mesa_banho" (baş/son boşluk sil, küçük harfe çevir)
    u["product_category_name"] = u["product_category_name"].str.strip().str.lower()
    # Değişen satırları say (boş olanları sayma)
    duzeltilen = (eski != u["product_category_name"]) & eski.notna()
    kalite.ekle("urunler", "Kategori adında boşluk/büyük harf", duzeltilen.sum(), "Düzeltildi")
    kalite.ekle("urunler", "Kategori boş", u["product_category_name"].isna().sum(),
                "'bilinmiyor' yazıldı")
    u["product_category_name"] = u["product_category_name"].fillna("bilinmiyor")
    t["urunler"] = u

    log.info("Temizlik tamamlandı: %d sorun türü bulundu", len(kalite.satirlar))
    return t, kalite


#  B) ANALİZ TABLOLARINI OLUŞTURMA (8 tablo → 2 tablo)
#
#    siparis : Her satır bir sipariş (tutar, müşteri, eyalet, teslimat, puan, ödeme)
#    kalem   : Her satır bir ürün kalemi (kategori, satıcı, fiyat, alış tarihi)


def analiz_tablolarini_olustur(t: dict[str, pd.DataFrame]):
    s, k = t["siparisler"], t["kalemler"]
    ceviri = dict(zip(t["ceviri"]["product_category_name"],
                      t["ceviri"]["product_category_name_english"]))
    urun = t["urunler"][["product_id", "product_category_name"]].copy()
    # map(): her kategoriyi sözlükte ara; karşılığı yoksa Portekizce adı kalsın
    urun["kategori"] = urun["product_category_name"].map(ceviri).fillna(urun["product_category_name"])

    kalem = (k.merge(urun[["product_id", "kategori"]], on="product_id", how="left")
              .merge(s[["order_id", "order_purchase_timestamp", "order_status",
                        "order_delivered_customer_date", "order_estimated_delivery_date"]],
                     on="order_id", how="inner"))   
    kalem["kategori"] = kalem["kategori"].fillna("bilinmiyor")

    # ---- Sipariş başına tutar: aynı siparişin kalemlerini topla -------------------
    # groupby("order_id"): her sipariş numarası için bir grup
    # agg(): her grup için hangi sütundan ne hesaplanacağını söyler
    tutar = k.groupby("order_id").agg(urun_tutari=("price", "sum"),          # ürün fiyatları toplamı
                                      kargo_tutari=("freight_value", "sum"),  # kargo ücretleri toplamı
                                      kalem_sayisi=("order_item_id", "count"),# kaç ürün var
                                      satici_id=("seller_id", "first"))       # siparişin satıcısı

    # ---- Sipariş başına ödeme: birden fazla ödeme varsa en büyük tutarlının türü ---
    odeme = (t["odemeler"].sort_values("payment_value", ascending=False)
             .groupby("order_id").agg(odeme_turu=("payment_type", "first"),
                                      taksit=("payment_installments", "max")))

    # ---- Sipariş başına yorum puanı ---------------------------------------------------
    yorum = t["yorumlar"].set_index("order_id")[["review_score"]]

    # ---- "siparis" tablosu: hepsini sipariş numarası üzerinden birleştir --------------
    siparis = (s.merge(t["musteriler"][["customer_id", "customer_unique_id", "customer_state"]],
                       on="customer_id", how="left")      # müşteri kimliği + eyalet
                .merge(tutar, on="order_id", how="inner") # tutarlar (kalemi olmayan sipariş düşer)
                .merge(odeme, on="order_id", how="left")  # ödeme türü + taksit
                .merge(yorum, on="order_id", how="left")) # puan (yorum yoksa boş)

    # ---- Hesaplanan yeni sütunlar -----------------------------------------------------
    # Ciro = ürün + kargo
    siparis["toplam_tutar"] = siparis["urun_tutari"] + siparis["kargo_tutari"]

    # Teslim süresi (gün): teslim anı − alış anı. Saniyeyi 86.400'e bölünce gün olur.
    siparis["teslim_suresi_gun"] = (siparis["order_delivered_customer_date"]
                                    - siparis["order_purchase_timestamp"]).dt.total_seconds() / 86400

    # Geç kaldı mı? 1 = geç, 0 = zamanında, boş = henüz teslim edilmedi
    # Tahmini tarih "o günün sonuna kadar" anlamına geldiği için +1 gün tolerans tanınır.
    gec = (siparis["order_delivered_customer_date"]
           > siparis["order_estimated_delivery_date"] + pd.Timedelta(days=1))
    # where(): teslim tarihi boş olan siparişlerde sonucu boş bırak (0 sayılmasın)
    siparis["gec_kaldi"] = gec.astype(float).where(siparis["order_delivered_customer_date"].notna())

    # Geçerli sipariş mi? İptal ("canceled") ve temin edilemeyen ("unavailable")
    # siparişler ciroya ve satış analizlerine katılmaz (iptal oranı için tabloda kalır).
    siparis["gecerli"] = ~siparis["order_status"].isin(["canceled", "unavailable"])
    kalem = kalem[~kalem["order_status"].isin(["canceled", "unavailable"])].copy()

    log.info("Analiz tabloları: %d sipariş, %d kalem", len(siparis), len(kalem))
    return siparis, kalem
