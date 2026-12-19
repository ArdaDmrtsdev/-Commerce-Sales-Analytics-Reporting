# ==============================================================================
#  DOSYA : rapor/donem.py
#  GÖREV : Raporun hangi zaman dilimini (hafta / ay) kapsayacağını hesaplar.
# ------------------------------------------------------------------------------
#  BU DOSYADA YAPILAN İŞLEMLER
#    1. Desteklenen dönem tiplerini ve her birinin Türkçe metinlerini tanımlar
#         "haftalik" : Pazartesi – Pazar
#         "aylik"    : Ayın 1'i – ayın son günü
#    2. Donem nesnesi: bir dönemin başlangıç ve bitiş tarihini tutar; ayrıca
#         • önceki dönemi       (geçen hafta / geçen ay)
#         • geçen yılın aynısını (aylık raporda yıllık karşılaştırma için)
#         • son N dönemin listesini (trend grafiği için)
#         • PDF'te kullanılan etiketleri ("Ağustos 2018", "20.08.2018 – 26.08.2018")
#       hesaplar.
#    3. donem_olustur(): verilen bir tarihi içeren haftayı/ayı bulur
#    4. son_tam_donem(): verideki son TAM haftayı/ayı otomatik seçer
#
#  PROJEDEKİ YERİ
#    main.py hangi dönemin raporlanacağını buradan öğrenir. analiz.py, grafikler.py,
#    uyarilar.py ve pdf_rapor.py tüm tarih aralıklarını ve metinleri buradan alır.
#
#  NEDEN AYRI BİR DOSYA?
#    Programın hiçbir yerinde "7 gün" ya da "30 gün" gibi sabit bir süre yazmaz.
#    Yeni bir dönem tipi (ör. üç aylık) eklemek için çoğunlukla sadece buradaki
#    TIPLER sözlüğüne bir giriş eklemek yeterlidir.
# ==============================================================================

from dataclasses import dataclass

import pandas as pd

AY_ADLARI = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
             "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]

# ------------------------------------------------------------------------------
#  DÖNEM TİPLERİ
#  Her tip için: pandas'ın dönem kodu, rapordaki Türkçe metinler ve analiz ayarları
# ------------------------------------------------------------------------------
TIPLER = {
    "haftalik": {
        "pandas_kodu": "W-SUN",       # pandas kodu: Pazar günü biten haftalar (Pzt–Paz)
        "baslik": "Haftalık",         # "Haftalık Satış Raporu"
        "bu": "Bu hafta",             # Grafik açıklamaları ve cümleler için
        "onceki": "Geçen hafta",
        "onceki_e": "geçen haftaya",  # "geçen haftaya göre" kalıbında kullanılır
        "birim": "hafta",             # "Son 12 hafta"
        "hareketli_ort": 4,           # Trendde 4 haftalık hareketli ortalama
        "baglam_gun": 28,             # Yoğunluk/gecikme/satıcı analizlerinde son 28 gün (4 hafta)
    },
    "aylik": {
        "pandas_kodu": "M",           # pandas kodu: takvim ayı
        "baslik": "Aylık",
        "bu": "Bu ay",
        "onceki": "Geçen ay",
        "onceki_e": "geçen aya",
        "birim": "ay",
        "hareketli_ort": 3,           # Trendde 3 aylık hareketli ortalama
        "baglam_gun": None,           # None: bir ay yeterince veri içerir, dönemin kendisi kullanılır
    },
}


# ------------------------------------------------------------------------------
#  DÖNEM NESNESİ
#  frozen=True: oluşturulduktan sonra değiştirilemez (yanlışlıkla tarihi bozmayı önler)
#
#  Tarih aralığı mantığı: [baslangic, bitis)
#    baslangic DAHİL, bitis DAHİL DEĞİL.
#    Örnek hafta: baslangic = 20.08 00:00, bitis = 27.08 00:00
#    → 26.08 saat 23:59'daki sipariş dahil, 27.08 00:00'daki değil.
#    Bu yöntemle saatli tarihlerde gün sonu sorunu yaşanmaz.
# ------------------------------------------------------------------------------
@dataclass(frozen=True)
class Donem:
    tip: str                  # "haftalik" ya da "aylik"
    baslangic: pd.Timestamp   # Dönemin ilk günü (dahil)
    bitis: pd.Timestamp       # Bir sonraki dönemin ilk günü (dahil değil)

    # ---- Bilgiler ve etiketler (@property: parantezsiz kullanılır → d.son_gun) ----
    @property
    def metin(self) -> dict:
        # Bu dönem tipinin Türkçe metinleri: d.metin["bu"] → "Bu hafta"
        return TIPLER[self.tip]

    @property
    def son_gun(self) -> pd.Timestamp:
        # Dönemin son günü (bitiş tarihinden bir gün önce)
        return self.bitis - pd.Timedelta(days=1)

    @property
    def gun_sayisi(self) -> int:
        # Haftada 7; ayda 28-31
        return (self.bitis - self.baslangic).days

    @property
    def dosya_etiketi(self) -> str:
        # PDF ve grafik klasörü adlarında kullanılır:
        # haftalık → "2018-08-20"   aylık → "2018-08"
        return f"{self.baslangic:%Y-%m-%d}" if self.tip == "haftalik" else f"{self.baslangic:%Y-%m}"

    @property
    def aralik_metni(self) -> str:
        # PDF başlığında görünen metin:
        # aylık → "Ağustos 2018"   haftalık → "20.08.2018 – 26.08.2018"
        if self.tip == "aylik":
            return f"{AY_ADLARI[self.baslangic.month - 1]} {self.baslangic.year}"
        return f"{self.baslangic:%d.%m.%Y} – {self.son_gun:%d.%m.%Y}"

    @property
    def kisa_etiket(self) -> str:
        # Trend grafiğinin x ekseni için kısa ad: "Ağu 18" ya da "20.08"
        if self.tip == "aylik":
            return f"{AY_ADLARI[self.baslangic.month - 1][:3]} {self.baslangic:%y}"
        return f"{self.baslangic:%d.%m}"

    # ---- Başka dönemlere geçiş -----------------------------------------------------
    def kaydir(self, n: int) -> "Donem":
        # n dönem geri gider (n=1 → önceki hafta/ay, n=-1 → sonraki).
        # pandas "Period" nesnesinde çıkarma işlemi dönem dönem ilerler;
        # ayların farklı gün sayısını pandas kendisi hesaplar.
        p = self.baslangic.to_period(self.metin["pandas_kodu"]) - n
        return donem_olustur(self.tip, p.start_time)

    def onceki(self) -> "Donem":
        # Karşılaştırma dönemi: geçen hafta / geçen ay
        return self.kaydir(1)

    def gecen_yil(self) -> "Donem":
        # Geçen yılın aynı dönemi. Aylık raporda mevsim etkisini (ör. Kasım'daki
        # Black Friday) ayırmak için kullanılır: Kasım 2018 ↔ Kasım 2017
        return donem_olustur(self.tip, self.baslangic - pd.DateOffset(years=1))

    def son_donemler(self, n: int) -> list["Donem"]:
        # Bu dönem dahil geriye doğru n dönem, eskiden yeniye sıralı.
        # Trend grafiği ve --adet seçeneği bunu kullanır.
        return [self.kaydir(i) for i in range(n - 1, -1, -1)]

    # ---- "Bağlam" penceresi -----------------------------------------------------------
    # Gün×saat yoğunluğu, gecikme–puan ilişkisi ve riskli satıcı analizleri için
    # tek bir hafta az veri içerir (sonuçlar gürültülü olur). Bu yüzden haftalık
    # raporda son 4 haftaya bakılır; aylık raporda ayın kendisi yeterlidir.
    @property
    def baglam_baslangic(self) -> pd.Timestamp:
        g = self.metin["baglam_gun"]
        return self.bitis - pd.Timedelta(days=g) if g else self.baslangic

    @property
    def baglam_metni(self) -> str:
        # PDF'te "(son 4 hafta)" ya da "(bu ay)" diye yazmak için
        g = self.metin["baglam_gun"]
        return f"son {g // 7} hafta" if g else self.metin["bu"].lower()


# ------------------------------------------------------------------------------
#  VERİLEN TARİHİ İÇEREN DÖNEMİ BULMA
#  Örnek: donem_olustur("aylik", "2018-03-17")     → Mart 2018
#         donem_olustur("haftalik", "2017-11-24")  → 20.11.2017 – 26.11.2017
# ------------------------------------------------------------------------------
def donem_olustur(tip: str, tarih) -> Donem:
    if tip not in TIPLER:
        raise ValueError(f"Bilinmeyen dönem tipi: '{tip}'. Seçenekler: {', '.join(TIPLER)}")
    # to_period(): tarihi içinde bulunduğu haftaya/aya çevirir
    p = pd.Timestamp(tarih).to_period(TIPLER[tip]["pandas_kodu"])
    # Başlangıç: dönemin ilk anı; bitiş: bir sonraki dönemin ilk anı
    return Donem(tip, p.start_time.normalize(), (p + 1).start_time.normalize())


# ------------------------------------------------------------------------------
#  VERİDEKİ SON TAM DÖNEMİ OTOMATİK SEÇME
#  --tarih verilmediğinde (ör. zamanlayıcıyla otomatik çalışırken) kullanılır.
#
#  İki kural:
#    1. Yarım dönem raporlanmaz: veri 31 Ağustos Cuma bitiyorsa o hafta yarımdır.
#    2. Gerçek Olist verisinin son haftalarında/aylarında çok az sipariş vardır
#       (veri toplama o tarihlerde bitmiş). Sipariş sayısı, son 12 dönemin
#       ortancasının yarısından az olan dönemler atlanır.
# ------------------------------------------------------------------------------
def son_tam_donem(tarihler: pd.Series, tip: str) -> Donem:
    kod = TIPLER[tip]["pandas_kodu"]
    # Her dönemde kaç sipariş var? (dönem → sipariş sayısı)
    sayilar = tarihler.dropna().dt.to_period(kod).value_counts().sort_index()
    son_veri = tarihler.max().normalize()
    # Kural 1: bitiş günü verinin son gününden sonra olan (yarım) dönemleri at
    tam = [p for p in sayilar.index if p.end_time.normalize() <= son_veri]
    sayilar = sayilar[tam]
    # Kural 2: sipariş sayısı normalin yarısından az olan dönemleri at
    esik = sayilar.tail(12).median() * 0.5
    sonuncu = sayilar[sayilar >= esik].index[-1]
    return donem_olustur(tip, sonuncu.start_time)
