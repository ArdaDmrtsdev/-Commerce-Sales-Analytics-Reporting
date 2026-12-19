# ==============================================================================
#  DOSYA : rapor/analiz.py
#  GÖREV : Raporun 28 sorusunun cevabını hesaplar ve sonuçları Türkçe cümlelere
#          dönüştürür. Projenin "beyni" bu dosyadır.
# ------------------------------------------------------------------------------
#  BU DOSYADA YAPILAN İŞLEMLER
#    1. kpi_hesapla()    → Bir dönemin 8 temel göstergesi (S1–S8)
#    2. donem_analizi()  → Seçilen dönem için tüm analizler:
#         • Göstergeleri önceki dönemle (aylıkta geçen yılla da) karşılaştırma  S1–S8
#         • Günlük ciro (bu dönem / önceki dönem)                             S14
#         • Trend ve hareketli ortalama                                       S15
#         • Kategori cirosu ve büyüme                                         S16, S17
#         • Eyalet cirosu ve payı                                             S18
#         • Gün × saat sipariş yoğunluğu                                      S19
#         • Teslim süresi dağılımı, gecikmenin puana etkisi                    S23, S24
#         • Ödeme yöntemleri, taksit–sepet ilişkisi                           S20, S21
#         • En iyi satıcılar, riskli satıcılar                                S25, S27 (ve S13 uyarısı)
#         • Pareto (80/20) satıcı yoğunlaşması                                S26
#         • Olağandışı gün (anomali) tespiti                                  S12 uyarısının verisi
#         • Tekrar alışveriş yapan müşteri oranı                              S22
#    3. yorum_yaz()      → Hesaplanan sayılardan PDF'e konacak Türkçe cümleler
#
#  (S9–S13 uyarıları uyarilar.py'de, S28 veri kalitesi temizlik.py'de üretilir.
#   Soru numaraları "Rapor_Sorulari.pdf" belgesindeki numaralarla aynıdır.)
#
#  PROJEDEKİ YERİ
#    temizlik.py'den "siparis" ve "kalem" tablolarını, donem.py'den dönemi alır.
#    Bütün sonuçları tek bir RaporSonucu nesnesinde toplar; grafikler.py,
#    uyarilar.py ve pdf_rapor.py yalnızca bu nesneyi kullanır.
#
#  ÖNEMLİ: Bu dosyada "7 gün" ya da "30 gün" gibi sabit bir süre YOKTUR.
#  Tüm tarih aralıkları donem.py'deki Donem nesnesinden gelir.
# ==============================================================================

import logging
from dataclasses import dataclass, field

import numpy as np    # Sayısal işlemler (NaN, dizi işlemleri)
import pandas as pd   # Tablo işlemleri

from .bicim import para, sayi, yuzde      # Sayıları Türkçe biçimde yazma: R$ 12.345 / %4,5
from .donem import AY_ADLARI, Donem

log = logging.getLogger(__name__)

# dayofweek: Pazartesi = 0 ... Pazar = 6 (pandas'ın gün numaraları)
GUN_ADLARI = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
GUN_KISA = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]

# Olist'teki ödeme türü kodlarının Türkçe karşılıkları
ODEME_ADLARI = {"credit_card": "Kredi kartı", "boleto": "Boleto (havale)",
                "voucher": "Hediye çeki", "debit_card": "Banka kartı",
                "not_defined": "Belirsiz"}


# ------------------------------------------------------------------------------
#  SONUÇ NESNESİ
#  Tüm analiz sonuçları burada toplanır. Grafik, uyarı ve PDF modülleri

@dataclass
class RaporSonucu:
    donem: Donem                             # Raporlanan dönem (hafta/ay)
    kpi: pd.DataFrame = None                 #  : Bu dönem / önceki dönem / değişim (+ geçen yıl)
    gunluk: pd.DataFrame = None              #    : Gün bazında ciro (bu ve önceki dönem)
    trend: pd.DataFrame = None               #    : Son N dönemin cirosu + hareketli ortalama
    kategoriler: pd.DataFrame = None         # : İlk 10 kategori, pay ve değişim
    eyaletler: pd.DataFrame = None           #    : İlk 10 eyalet ve pay
    gun_saat: pd.DataFrame = None            #    : 7 gün × 24 saat sipariş yoğunluğu
    teslim_sureleri: pd.Series = None        #    : Teslim edilen her siparişin süresi (gün)
    puan_gecikme: pd.DataFrame = None        #    : Geç / zamanında teslim puanları
    odeme: pd.DataFrame = None               #    : Ödeme türü payları
    taksit: pd.DataFrame = None              #    : Taksit grubu → ortalama sepet
    saticilar: pd.DataFrame = None           #     : İlk 10 satıcı
    riskli_saticilar: pd.DataFrame = None    
    pareto: dict = None                      # S26   : Cironun %80'ini yapan satıcı sayısı
    anomaliler: pd.DataFrame = None          # S12   : Olağandışı günler
    tekrar_musteri_orani: float = None       # S22   : Birden fazla sipariş veren müşteri oranı
    yorumlar: dict = field(default_factory=dict)  # Otomatik yazılan Türkçe cümleler



#  YARDIMCI FONKSİYONLAR
def _aralik(df, sutun, bas, bit):
    # Tablodan, belirtilen tarih sütunu [bas, bit) aralığında olan satırları seçer.
    # Örnek: _aralik(siparis, "order_purchase_timestamp", 20.08, 27.08) → o haftanın siparişleri
    return df[(df[sutun] >= bas) & (df[sutun] < bit)]


def _degisim(yeni, eski):
    # Yüzde değişim: (yeni − eski) / eski × 100
    # Eski değer yoksa ya da 0 ise hesaplanamaz → NaN (PDF'te "–" görünür)
    if eski is None or pd.isna(eski) or eski == 0 or pd.isna(yeni):
        return np.nan
    return (yeni - eski) / abs(eski) * 100


def _gun_etiketi(tarih, tip):
    
    if tip == "haftalik":
        return GUN_ADLARI[tarih.dayofweek]
    return f"{tarih.day} {AY_ADLARI[tarih.month - 1]} {GUN_ADLARI[tarih.dayofweek]}"


# ==============================================================================
#  S1–S8: BİR DÖNEMİN 8 TEMEL GÖSTERGESİ
#  Bu fonksiyon hem raporlanan dönem, hem önceki dönem, hem de (aylıkta)
#  geçen yılın aynı ayı için ayrı ayrı çağrılır; sonuçlar karşılaştırılır.
# ==============================================================================
def kpi_hesapla(siparis, d: Donem):
    # Dönem içinde VERİLEN siparişler (iptaller dahil) → iptal oranı için
    alinan = _aralik(siparis, "order_purchase_timestamp", d.baslangic, d.bitis)
    # Bunlardan iptal edilmeyenler → ciro, sipariş sayısı, sepet için
    gecerli = alinan[alinan["gecerli"]]
    # Dönem içinde TESLİM EDİLEN siparişler → teslim süresi, gecikme, puan için
    # (Bu hafta verilen siparişlerin çoğu henüz teslim edilmediği için teslimat
    #  göstergeleri teslim tarihine göre seçilir.)
    teslim = _aralik(siparis, "order_delivered_customer_date", d.baslangic, d.bitis)

    # S4 – Yeni müşteri: Her kişinin (customer_unique_id) TÜM geçmişteki ilk sipariş
    # tarihi bulunur; bu tarih dönemin içindeyse o kişi bu dönemin yeni müşterisidir.
    ilk_alis = siparis.groupby("customer_unique_id")["order_purchase_timestamp"].min()
    yeni = ((ilk_alis >= d.baslangic) & (ilk_alis < d.bitis)).sum()

    # Dönemde hiç sipariş yoksa değerler NaN olur (PDF'te "–" görünür)
    return {
        # S1 – Ne kadar ciro yaptık? (ürün + kargo, iptaller hariç)
        "Ciro (R$)": gecerli["toplam_tutar"].sum() if len(gecerli) else np.nan,
        # S2 – Kaç sipariş aldık?
        "Sipariş sayısı": len(gecerli) if len(gecerli) else np.nan,
        # S3 – Sipariş başına ortalama ne kadar harcanıyor? (ortalama sepet)
        "Ortalama sepet (R$)": gecerli["toplam_tutar"].mean(),
        # S4 – Kaç yeni müşteri kazandık?
        "Yeni müşteri": yeni if len(gecerli) else np.nan,
        # S5 – Siparişlerin yüzde kaçı iptal oldu? (~ "değil": gecerli olmayanların oranı)
        "İptal oranı (%)": (~alinan["gecerli"]).mean() * 100 if len(alinan) else np.nan,
        # S6 – Siparişler ortalama kaç günde ulaşıyor?
        "Ortalama teslim süresi (gün)": teslim["teslim_suresi_gun"].mean(),
        # S7 – Siparişlerin yüzde kaçı geç kaldı? (gec_kaldi 1/0 olduğu için ortalaması = oran)
        "Geç teslim oranı (%)": teslim["gec_kaldi"].mean() * 100,
        # S8 – Müşteriler ne kadar memnun? (1-5 puan ortalaması)
        "Ortalama puan (1-5)": teslim["review_score"].mean(),
    }


def _gunluk_ciro(df, d: Donem):
    
    g = df.groupby(df["order_purchase_timestamp"].dt.normalize())["toplam_tutar"].sum()
    return g.reindex(pd.date_range(d.baslangic, d.son_gun, freq="D"), fill_value=0).values



#  Girdi : siparis ve kalem tabloları, raporlanacak dönem, ayarlar
#  Çıktı : RaporSonucu 
def donem_analizi(siparis, kalem, d: Donem, ayarlar) -> RaporSonucu:
    once = d.onceki()                              # Karşılaştırma dönemi (geçen hafta/ay)
    top_n = ayarlar.rapor("top_n")                 # Listelerde kaç satır (config.yaml: 10)
    n_trend = ayarlar.rapor("trend_donem_sayisi")  # Trendde kaç dönem (config.yaml: 12)
    m = d.metin                                    # Dönemin Türkçe metinleri

    log.info("Analiz edilen dönem (%s): %s", m["baslik"], d.aralik_metni)
    sonuc = RaporSonucu(donem=d)

    # Sık kullanılan alt tablolar
    gecerli = siparis[siparis["gecerli"]]                                         # iptaller hariç
    bu = _aralik(gecerli, "order_purchase_timestamp", d.baslangic, d.bitis)        # bu dönemin siparişleri
    onceki = _aralik(gecerli, "order_purchase_timestamp", once.baslangic, once.bitis)  # önceki dönemin
    if bu.empty:
        # Dönemde hiç sipariş yoksa rapor üretilemez; main.py bu hatayı yakalayıp devam eder
        raise ValueError(f"{d.aralik_metni} döneminde hiç sipariş yok. Tarihi kontrol edin.")


    k_bu, k_once = kpi_hesapla(siparis, d), kpi_hesapla(siparis, once)
    sonuc.kpi = pd.DataFrame({"Bu dönem": k_bu, "Önceki dönem": k_once})
    sonuc.kpi["Değişim (%)"] = [_degisim(k_bu[i], k_once[i]) for i in k_bu]
    # Aylık raporda geçen yılın aynı ayı da eklenir. Böylece "Kasım'da satışlar arttı"
    # dendiğinde bunun Black Friday gibi mevsimsel bir etki mi, gerçek büyüme mi olduğu anlaşılır.
    if d.tip == "aylik":
        k_yil = kpi_hesapla(siparis, d.gecen_yil())
        sonuc.kpi["Geçen yıl"] = pd.Series(k_yil)
        sonuc.kpi["Yıllık değişim (%)"] = [_degisim(k_bu[i], k_yil[i]) for i in k_bu]



    bu_g, once_g = _gunluk_ciro(bu, d), _gunluk_ciro(onceki, once)
    # Aylar farklı uzunlukta olabilir (Şubat 28, Mart 31 gün). Önceki ay kısaysa
    # eksik günler boş (NaN) kalır; uzunsa fazla günler kesilir.
    once_hizali = np.full(len(bu_g), np.nan)
    once_hizali[:min(len(bu_g), len(once_g))] = once_g[:len(bu_g)]
    tarihler = pd.date_range(d.baslangic, d.son_gun, freq="D")
    sonuc.gunluk = pd.DataFrame({
        "tarih": tarihler,
        "etiket": [_gun_etiketi(t, d.tip) for t in tarihler],
        "bu_donem": bu_g,
        "onceki_donem": once_hizali,
    })

    #   Satışlar genel olarak büyüyor mu, küçülüyor mu?
   
    pencere = m["hareketli_ort"]
    # İlk dönemin ortalamasını da hesaplayabilmek için (pencere − 1) dönem fazladan alınır
    donemler = d.son_donemler(n_trend + pencere - 1)
    ciro = [_aralik(gecerli, "order_purchase_timestamp", x.baslangic, x.bitis)["toplam_tutar"].sum()
            for x in donemler]
    trend = pd.DataFrame({"etiket": [x.kisa_etiket for x in donemler], "ciro": ciro})
    
    trend["hareketli_ort"] = trend["ciro"].where(trend["ciro"] > 0).rolling(pencere).mean()
    sonuc.trend = trend.tail(n_trend).reset_index(drop=True)   # fazladan alınanları at

  
    #   En çok hangi kategoriler para kazandırıyor?
    #   Hangi kategori önceki döneme göre en hızlı büyüyor?

    k_bu_df = _aralik(kalem, "order_purchase_timestamp", d.baslangic, d.bitis)
    k_once_df = _aralik(kalem, "order_purchase_timestamp", once.baslangic, once.bitis)
    kat = k_bu_df.groupby("kategori").agg(ciro=("price", "sum"), adet=("order_id", "count"))
    # Önceki dönemin kategori cirosu; o dönemde hiç satılmayan kategori için 0
    kat["onceki"] = k_once_df.groupby("kategori")["price"].sum().reindex(kat.index).fillna(0)
    kat["degisim"] = [_degisim(a, b) for a, b in zip(kat["ciro"], kat["onceki"])]
    kat["pay"] = kat["ciro"] / kat["ciro"].sum() * 100         # Toplam cirodaki payı (%)
    sonuc.kategoriler = kat.sort_values("ciro", ascending=False).head(top_n)

    # 
    #   Satışlar hangi bölgelerden (eyaletlerden) geliyor?
    # --------------------------------------------------------------------------
    ey = bu.groupby("customer_state").agg(ciro=("toplam_tutar", "sum"), siparis=("order_id", "count"))
    ey["pay"] = ey["ciro"] / ey["ciro"].sum() * 100
    sonuc.eyaletler = ey.sort_values("ciro", ascending=False).head(top_n)

    # 
    #  Siparişler hangi gün ve saatlerde geliyor?
    #  "Bağlam penceresi": haftalık raporda son 4 hafta, aylık raporda ayın kendisi
    #  (tek hafta, 168 kutuluk bir tablo için az veri olur).
    # --------------------------------------------------------------------------
    bag_bas = d.baglam_baslangic
    hafta_sayisi = (d.bitis - bag_bas).days / 7
    s_bag = _aralik(gecerli, "order_purchase_timestamp", bag_bas, d.bitis)
    # crosstab: satırda haftanın günü (0-6), sütunda saat (0-23), hücrede sipariş sayısı
    gs = pd.crosstab(s_bag["order_purchase_timestamp"].dt.dayofweek,
                     s_bag["order_purchase_timestamp"].dt.hour)
    # Eksik gün/saat varsa 0 ile tamamla; hafta sayısına bölerek "haftalık ortalama" yap
    sonuc.gun_saat = gs.reindex(index=range(7), columns=range(24), fill_value=0) / hafta_sayisi


    #  : Teslim süreleri nasıl dağılıyor? (histogram için tüm süreler)
    # --------------------------------------------------------------------------
    teslim_bu = _aralik(siparis, "order_delivered_customer_date", d.baslangic, d.bitis)
    sonuc.teslim_sureleri = teslim_bu["teslim_suresi_gun"].dropna()

    # --------------------------------------------------------------------------
    #  S24: Geç teslimat müşteri memnuniyetini düşürüyor mu?
    #  Teslim edilen siparişler "zamanında" ve "geç kalan" diye ikiye ayrılır,
    #  iki grubun ortalama puanı ve 1-2 yıldız oranı karşılaştırılır.
    # --------------------------------------------------------------------------
    teslim_bag = _aralik(siparis, "order_delivered_customer_date", bag_bas, d.bitis).dropna(
        subset=["gec_kaldi", "review_score"])          # puanı ya da gecikme bilgisi olmayanları çıkar
    pg = teslim_bag.groupby(teslim_bag["gec_kaldi"].astype(bool)).agg(
        ortalama_puan=("review_score", "mean"),
        siparis=("order_id", "count"),
        # lambda: küçük, isimsiz fonksiyon. Puanı 2 ve altı olanların oranı (%)
        kotu_oran=("review_score", lambda x: (x <= 2).mean() * 100))
    pg.index = pg.index.map({False: "Zamanında", True: "Geç kalan"})
    sonuc.puan_gecikme = pg.reindex(["Zamanında", "Geç kalan"])   # Sıra hep aynı olsun

    # --------------------------------------------------------------------------
    #  S20: Müşteriler nasıl ödüyor?
    # --------------------------------------------------------------------------
    od = bu.groupby("odeme_turu").agg(siparis=("order_id", "count"), ciro=("toplam_tutar", "sum"))
    od.index = od.index.map(lambda x: ODEME_ADLARI.get(x, x))     # credit_card → Kredi kartı
    od["pay"] = od["siparis"] / od["siparis"].sum() * 100
    sonuc.odeme = od.sort_values("siparis", ascending=False)

    # --------------------------------------------------------------------------
    #  S21: Taksit imkânı sepeti büyütüyor mu?
    #  Kredi kartı siparişleri taksit sayısına göre 4 gruba ayrılır.
    #  pd.cut sınırları: (0,1] tek çekim, (1,3] 2-3, (3,6] 4-6, (6,24] 7+
    # --------------------------------------------------------------------------
    kk = s_bag[s_bag["odeme_turu"] == "credit_card"].copy()
    kk["taksit_grubu"] = pd.cut(kk["taksit"], [0, 1, 3, 6, 24],
                                labels=["Tek çekim", "2-3 taksit", "4-6 taksit", "7+ taksit"])
    sonuc.taksit = kk.groupby("taksit_grubu", observed=False).agg(
        ortalama_sepet=("toplam_tutar", "mean"), siparis=("order_id", "count"))

    # --------------------------------------------------------------------------
    #  S25: En çok ciro yapan satıcılar kimler ve performansları nasıl?
    # --------------------------------------------------------------------------
    # Bu dönemin satıcı cirosu, sipariş sayısı, ortalama puanı
    sat = bu.groupby("satici_id").agg(ciro=("toplam_tutar", "sum"), siparis=("order_id", "count"),
                                      puan=("review_score", "mean"))
    # Bağlam penceresinde teslim edilen siparişlerden her satıcının geç teslim oranı
    sat_bag = _aralik(siparis, "order_delivered_customer_date", bag_bas, d.bitis).dropna(
        subset=["gec_kaldi"])
    gec = sat_bag.groupby("satici_id").agg(teslim=("order_id", "count"),
                                           gec_orani=("gec_kaldi", lambda x: x.mean() * 100),
                                           puan_baglam=("review_score", "mean"))
    sat = sat.join(gec[["gec_orani"]])                 # join: satıcı kimliğine göre yan yana ekle
    sonuc.saticilar = sat.sort_values("ciro", ascending=False).head(top_n)


    #  S27: Hangi satıcılar sürekli geç gönderiyor? 
    min_sip = ayarlar.uyari("satici_min_siparis")
    risk = gec[(gec["teslim"] >= min_sip) & (gec["gec_orani"] > ayarlar.uyari("satici_gec_yuzde"))]
    sonuc.riskli_saticilar = risk.sort_values("gec_orani", ascending=False)

  
    #  Ciro birkaç satıcıya mı bağımlı? (Pareto / 80-20 analizi)
    #  Trend süresi boyunca (ör. son 12 hafta) satıcılar cirolarına göre büyükten
    #  küçüğe sıralanır; kümülatif (birikimli) toplam %80'e kaç satıcıda ulaşıyor?
    # --------------------------------------------------------------------------
    pz = _aralik(gecerli, "order_purchase_timestamp", d.kaydir(n_trend - 1).baslangic, d.bitis)
    sc = pz.groupby("satici_id")["toplam_tutar"].sum().sort_values(ascending=False)
    kumulatif = sc.cumsum() / sc.sum()             # cumsum: 1., 1+2., 1+2+3. ... toplamlar
    n80 = int((kumulatif < 0.8).sum()) + 1         # %80'e ulaşan ilk satıcının sırası
    sonuc.pareto = {"satici_sayisi": len(sc), "n80": n80, "oran": n80 / len(sc) * 100,
                    "kumulatif": kumulatif.values}

    
    # Olağandışı gün var mı? — Anomali tespiti
    #  Her gün, dönemden önceki 8 haftadaki AYNI GÜNLERLE karşılaştırılır
    #  (Cuma ↔ önceki 8 Cuma). Çünkü hafta içi ve hafta sonu satışları doğal olarak farklıdır.
    #  z-skoru = (bugünkü ciro − beklenen) / standart sapma
    #  |z| ≥ 2 ise o gün "olağandışı" sayılır (eşik config.yaml'dan).
    # --------------------------------------------------------------------------
    gecmis_bas = d.baslangic - pd.Timedelta(weeks=8)
    gecmis = _aralik(gecerli, "order_purchase_timestamp", gecmis_bas, d.baslangic)
    gg = gecmis.groupby(gecmis["order_purchase_timestamp"].dt.normalize())["toplam_tutar"].sum()
    gg = gg.reindex(pd.date_range(gecmis_bas, d.baslangic - pd.Timedelta(days=1)), fill_value=0)
    ist = gg.groupby(gg.index.dayofweek).agg(["mean", "std"])
    an = sonuc.gunluk.copy()
    an["beklenen"] = an["tarih"].dt.dayofweek.map(ist["mean"])
    an["std"] = an["tarih"].dt.dayofweek.map(ist["std"])
    an["z"] = (an["bu_donem"] - an["beklenen"]) / an["std"]
    an["sapma_yuzde"] = (an["bu_donem"] - an["beklenen"]) / an["beklenen"] * 100

    gecerli_gun = (an["beklenen"] > 0) & (an["std"] > 0)
    sonuc.anomaliler = an[gecerli_gun & (an["z"].abs() >= ayarlar.uyari("anomali_z_skoru"))]


    # Müşteriler tekrar alışveriş yapıyor mu?
    #  Dönem sonuna kadarki tüm siparişlerde, birden fazla sipariş veren kişilerin oranı.
    #  (Olist'te customer_id her siparişte değişir; aynı kişiyi customer_unique_id gösterir.)
    gecmis_tum = gecerli[gecerli["order_purchase_timestamp"] < d.bitis]
    sip_sayisi = gecmis_tum.groupby("customer_unique_id")["order_id"].count()
    sonuc.tekrar_musteri_orani = (sip_sayisi > 1).mean() * 100

    # Tüm sayılar hazır; şimdi bunlardan Türkçe yorum cümleleri üret
    sonuc.yorumlar = yorum_yaz(sonuc)
    return sonuc


def _yon(deger, artis="arttı", azalis="azaldı"):
    # Pozitif değişim için "arttı", negatif için "azaldı"
    return artis if deger >= 0 else azalis


def yorum_yaz(s: RaporSonucu) -> dict:
    y = {}
    m = s.donem.metin
    k = s.kpi

    #  aylıkta yıllık karşılaştırma
    ciro_d = k.loc["Ciro (R$)", "Değişim (%)"]
    sip_d = k.loc["Sipariş sayısı", "Değişim (%)"]
    if pd.isna(ciro_d):
        # Verinin ilk döneminde karşılaştırılacak geçmiş veri yoktur
        y["ozet"] = (f"{m['bu']} ciro {para(k.loc['Ciro (R$)', 'Bu dönem'])}. {m['onceki']} için "
                     f"veri olmadığından karşılaştırma yapılamadı.")
    else:
        y["ozet"] = (f"{m['bu']} ciro {m['onceki_e']} göre {yuzde(abs(ciro_d))} {_yon(ciro_d)}, "
                     f"sipariş sayısı {yuzde(abs(sip_d))} {_yon(sip_d)}.")
    if "Yıllık değişim (%)" in k and not pd.isna(k.loc["Ciro (R$)", "Yıllık değişim (%)"]):
        yd = k.loc["Ciro (R$)", "Yıllık değişim (%)"]
        y["ozet"] += (f" Geçen yılın aynı ayına göre ciro {yuzde(abs(yd))} {_yon(yd)} "
                      f"({para(k.loc['Ciro (R$)', 'Geçen yıl'])} → {para(k.loc['Ciro (R$)', 'Bu dönem'])}).")

    # S14: En yoğun / en sakin gün
    g = s.gunluk
    en_iyi, en_kotu = g.loc[g["bu_donem"].idxmax()], g.loc[g["bu_donem"].idxmin()]
    y["gunluk"] = (f"Dönemin en yoğun günü {en_iyi['etiket']} ({para(en_iyi['bu_donem'])}), "
                   f"en sakin günü {en_kotu['etiket']} ({para(en_kotu['bu_donem'])}) oldu.")
    if s.donem.tip == "aylik":
        # Aylıkta ek bilgi: haftanın hangi günü ortalamada en güçlü?
        hs = g.groupby(g["tarih"].dt.dayofweek)["bu_donem"].mean()
        y["gunluk"] += (f" Ortalamada en güçlü gün {GUN_ADLARI[hs.idxmax()]} "
                        f"({para(hs.max())}), en zayıf gün {GUN_ADLARI[hs.idxmin()]} ({para(hs.min())}).")

    # Trend yönü 
    # Hareketli ortalamanın ilk ve son değeri karşılaştırılır:
    # %5'ten fazla artış → büyüme, %5'ten fazla düşüş → düşüş, arası → yatay
    tr = s.trend
    ort = tr["hareketli_ort"].dropna()
    trend_d = _degisim(ort.iloc[-1], ort.iloc[0]) if len(ort) >= 2 else np.nan
    if pd.isna(trend_d):
        y["trend"] = "Trend yorumu için yeterli geçmiş veri yok."
    else:
        y["trend"] = (f"Son {len(ort)} {m['birim']}da {m['hareketli_ort']} {m['birim']}lık hareketli ortalama "
                      f"{yuzde(abs(trend_d))} {_yon(trend_d, 'yükseldi', 'geriledi')}. "
                      + ("Genel eğilim büyüme yönünde." if trend_d > 5 else
                         "Genel eğilim düşüş yönünde; nedenleri incelenmeli." if trend_d < -5 else
                         "Satışlar genel olarak yatay seyrediyor."))

    #  Lider ve en hızlı büyüyen kategori
    kat = s.kategoriler
    lider = kat.index[0]
    y["kategori"] = f"En çok ciro getiren kategori '{lider}' (toplam pay: {yuzde(kat.loc[lider, 'pay'])})."
    if kat["degisim"].notna().any():          # Önceki dönem verisi varsa büyümeyi de yaz
        yukselen = kat["degisim"].idxmax()
        y["kategori"] += (f" İlk {len(kat)} içinde {m['onceki_e']} göre en hızlı büyüyen kategori "
                          f"'{yukselen}' ({yuzde(kat.loc[yukselen, 'degisim'], 0, True)}).")

    # S18: Bölgesel yoğunlaşma
    ey = s.eyaletler
    y["eyalet"] = (f"İlk üç eyalet ({', '.join(ey.index[:3])}) toplam cironun "
                   f"{yuzde(ey['pay'].head(3).sum(), 0)} kadarını oluşturuyor; "
                   f"{ey.index[0]} tek başına {yuzde(ey['pay'].iloc[0], 0)} paya sahip.")

    # En yoğun gün-saat
    gs = s.gun_saat
    gun, saat = np.unravel_index(gs.values.argmax(), gs.shape)
    y["gun_saat"] = (f"{s.donem.baglam_metni.capitalize()} içinde siparişler en çok {GUN_ADLARI[gun]} "
                     f"günleri {saat:02d}:00-{saat + 1:02d}:00 arasında geldi. Kampanya ve reklamlar "
                     f"bu saatlere göre planlanabilir.")

    # Gecikme ve memnuniyet 
    pg = s.puan_gecikme
    if pg["ortalama_puan"].notna().all():     # İki grupta da veri varsa
        z, gk = pg.loc["Zamanında"], pg.loc["Geç kalan"]
        y["memnuniyet"] = (f"Zamanında gelen siparişlerin ortalama puanı {sayi(z['ortalama_puan'], 2)}, "
                           f"geç kalanların {sayi(gk['ortalama_puan'], 2)}. Gecikme puanı ortalama "
                           f"{sayi(z['ortalama_puan'] - gk['ortalama_puan'], 1)} puan düşürüyor. Geç gelen "
                           f"siparişlerde 1-2 yıldız oranı {yuzde(gk['kotu_oran'], 0)}, zamanında "
                           f"gelenlerde {yuzde(z['kotu_oran'], 0)}.")

    # 
    # median: ortanca (siparişlerin yarısı bundan kısa); quantile(0.9): %90'lık dilimin sınırı
    ts = s.teslim_sureleri
    y["teslim"] = (f"Bu dönemde teslim edilen {sayi(len(ts))} siparişin yarısı {sayi(ts.median())} "
                   f"günden kısa sürede ulaştı; en yavaş %10'luk dilim {sayi(ts.quantile(0.9))} "
                   f"günden uzun sürdü.")

    # Ödeme ve taksit
    od, tk = s.odeme, s.taksit
    y["odeme"] = (f"En çok kullanılan ödeme yöntemi {od.index[0].lower()} (siparişlerin "
                  f"{yuzde(od['pay'].iloc[0], 0)} kadarı). Kredi kartında taksit sayısı arttıkça "
                  f"sepet büyüyor: tek çekimde ortalama {para(tk['ortalama_sepet'].iloc[0])}, "
                  f"7+ taksitte {para(tk['ortalama_sepet'].iloc[-1])}.")

    #  Satıcı yoğunlaşması
    p = s.pareto
    y["pareto"] = (f"Son {len(s.trend)} {m['birim']}da satış yapan {p['satici_sayisi']} satıcıdan yalnızca "
                   f"{p['n80']} tanesi ({yuzde(p['oran'], 0)}) cironun %80'ini getirdi. "
                   f"Bu satıcıları elde tutmak kritik.")

    #  Tekrar müşteri---
    y["tekrar"] = (f"Birden fazla alışveriş yapan müşteri oranı yalnızca "
                   f"{yuzde(s.tekrar_musteri_orani)}. Sadakat programı için büyük bir fırsat var.")
    return y
