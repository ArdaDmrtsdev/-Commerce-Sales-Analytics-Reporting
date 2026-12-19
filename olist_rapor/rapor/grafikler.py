# ==============================================================================
#  DOSYA : rapor/grafikler.py
#  GÖREV : Analiz sonuçlarından PNG grafikler çizer (matplotlib).
# ------------------------------------------------------------------------------
#  BU DOSYADA YAPILAN İŞLEMLER
#    1. Tüm grafikler için ortak görünümü ayarlar (renkler, yazı tipi, ızgara)
#    2. 9 grafik çizer; her biri raporun bir sorusunu görselleştirir:
#         gunluk_grafik   → S14  Günlük ciro (haftalıkta çubuk, aylıkta çizgi)
#         trend_grafik    → S15  Son 12 dönemin cirosu + hareketli ortalama
#         kategori_grafik → S16, S17  İlk 10 kategori ve değişimleri
#         eyalet_grafik   → S18  Eyaletlere göre ciro
#         isi_haritasi    → S19  Gün × saat sipariş yoğunluğu
#         teslim_grafik   → S23  Teslim süresi histogramı
#         puan_grafik     → S24  Zamanında / geç teslim puan karşılaştırması
#         odeme_grafik    → S20, S21  Ödeme yöntemleri + taksit–sepet
#         pareto_grafik   → S26  Satıcı ciro yoğunlaşması (80/20)
#    3. Her grafiği grafikler/<dönem>/ klasörüne PNG olarak kaydeder
#    4. Bir grafik hata verirse raporun geri kalanını durdurmaz
#
#  PROJEDEKİ YERİ
#    analiz.py'nin RaporSonucu'nu okur → PNG dosya yollarını pdf_rapor.py'ye verir.
#    PDF modülü bu resimleri rapora yerleştirir.
# ==============================================================================

import logging
from pathlib import Path

import matplotlib

# "Agg" arka ucu: grafikleri ekranda pencere açmadan doğrudan dosyaya çizer.
matplotlib.use("Agg")
import matplotlib.pyplot as plt          
import matplotlib.ticker as mticker      
import numpy as np                       

from .analiz import GUN_ADLARI, RaporSonucu  
from .bicim import sayi                       

log = logging.getLogger(__name__)

# ------------------------------------------------------------------------------
ANA = "#2563EB"      # Bu dönem / vurgu
GRI = "#B8BEC8"      # Önceki dönem / arka plan
KOYU = "#1F2937"     # Metin
KIRMIZI = "#DC2626"  # Kötü durum
YESIL = "#16A34A"    # İyi durum

plt.rcParams.update({
    "font.family": "DejaVu Sans",    # Türkçe karakterleri (ş, ğ, ı) destekleyen yazı tipi
    "font.size": 9,
    "axes.edgecolor": "#D1D5DB",     # Eksen çizgileri açık gri
    "axes.labelcolor": KOYU,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",    # Başlıklar sola hizalı
    "axes.spines.top": False,        # Üst ve sağ çerçeve çizgilerini kaldır (sade görünüm)
    "axes.spines.right": False,
    "xtick.color": "#4B5563",
    "ytick.color": "#4B5563",
    "axes.grid": True,               # Arka planda hafif ızgara
    "grid.color": "#EEF0F3",
    "grid.linewidth": 0.8,
    "axes.axisbelow": True,          # Izgara çubukların arkasında kalsın
    "legend.frameon": False,         # Açıklama kutusunun çerçevesi olmasın
})


#--------
# Eksendeki büyük sayıları kısalt: 120000 → "120 bin"
KISA_FORMAT = mticker.FuncFormatter(
    lambda x, _: f"{sayi(x / 1000)} bin" if abs(x) >= 1000 else sayi(x))


# Yardımcı: grafiği PNG olarak kaydet ve belleği boşalt
def _kaydet(fig, klasor: Path, ad: str) -> Path:
    yol = klasor / f"{ad}.png"
    # dpi=200: baskıda net görünsün; bbox_inches="tight": kenarlardaki boşluğu kırp
    fig.savefig(yol, dpi=200, bbox_inches="tight")
    plt.close(fig)   # Kapatılmazsa çok sayıda raporda bellek dolar
    return yol


# ------------------------------------------------------------------------------
#  S14: GÜNLÜK CİRO — bu dönem ve önceki dönem
# ------------------------------------------------------------------------------
def gunluk_grafik(s: RaporSonucu, klasor):
    g, m = s.gunluk, s.donem.metin
    # plt.subplots: bir çizim alanı (fig) ve içinde bir grafik (ax) oluşturur
    # figsize: genişlik × yükseklik (inç)
    fig, ax = plt.subplots(figsize=(8, 3.2))
    if s.donem.tip == "haftalik":
        # 7 gün: yan yana çubuklar okunaklı. Gri çubuk biraz sola, mavi biraz sağa kaydırılır.
        x = np.arange(len(g))
        ax.bar(x - 0.2, g["onceki_donem"], 0.4, color=GRI, label=m["onceki"])
        ax.bar(x + 0.2, g["bu_donem"], 0.4, color=ANA, label=m["bu"])
        # Altta "Cuma\n24.11" gibi iki satırlı etiket
        ax.set_xticks(x, [f"{e}\n{t:%d.%m}" for e, t in zip(g["etiket"], g["tarih"])])
        ax.grid(axis="x", visible=False)
    else:
        # 28-31 gün: çubuklar kalabalık olur, iki çizgi daha okunaklı
        gun_no = np.arange(1, len(g) + 1)
        ax.plot(gun_no, g["onceki_donem"], color=GRI, lw=2, label=m["onceki"])
        ax.plot(gun_no, g["bu_donem"], color=ANA, lw=2.2, marker="o", ms=3, label=m["bu"])
        # Hafta sonlarını (Cumartesi=5, Pazar=6) hafif gri bantla gölgele
        for gn, t in zip(gun_no, g["tarih"]):
            if t.dayofweek >= 5:
                ax.axvspan(gn - 0.5, gn + 0.5, color="#F3F4F6", zorder=0)
        ax.set_xticks(gun_no[::2])               # Her ikinci günü yaz (1, 3, 5, ...)
        ax.set_xlim(0.5, len(g) + 0.5)
        ax.set_xlabel("Ayın günü (gri bantlar hafta sonu)")
    ax.yaxis.set_major_formatter(KISA_FORMAT)
    ax.set_ylabel("Ciro (R$)")
    ax.set_title(f"Günlük ciro: {m['bu'].lower()} ve {m['onceki'].lower()}")
    # Açıklamayı grafiğin sağ üstüne, çizim alanının dışına koy (çubuklarla çakışmasın)
    ax.legend(loc="lower right", bbox_to_anchor=(1, 1.0), ncol=2)
    return _kaydet(fig, klasor, "gunluk_ciro")


# ------------------------------------------------------------------------------
#  S15: TREND — son 12 dönemin cirosu (çubuk) + hareketli ortalama (çizgi)
# ------------------------------------------------------------------------------
def trend_grafik(s: RaporSonucu, klasor):
    t, m = s.trend, s.donem.metin
    fig, ax = plt.subplots(figsize=(8, 3.2))
    # Son çubuk (raporlanan dönem) mavi, öncekiler gri
    renkler = [GRI] * (len(t) - 1) + [ANA]
    ax.bar(range(len(t)), t["ciro"], color=renkler, width=0.7, label=f"{m['baslik']} ciro")
    ax.plot(range(len(t)), t["hareketli_ort"], color=KOYU, lw=2, marker="o", ms=3,
            label=f"{m['hareketli_ort']} {m['birim']}lık hareketli ortalama")
    ax.set_xticks(range(len(t)), t["etiket"], fontsize=8)
    ax.yaxis.set_major_formatter(KISA_FORMAT)
    ax.set_ylabel("Ciro (R$)")
    ax.set_xlabel("Hafta başlangıcı" if s.donem.tip == "haftalik" else "Ay")
    ax.set_title(f"Son {len(t)} {m['birim']}ın ciro trendi")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left")
    return _kaydet(fig, klasor, "trend")


# Yardımcı: yatay çubuk grafik (kategori ve eyalet grafikleri ortak kullanır)
# En büyük değer en üstte olsun diye y konumları ters sıralanır.
def _yatay_cubuk(ax, etiketler, degerler, renk=ANA, metinler=None):
    y = np.arange(len(etiketler))[::-1]
    ax.barh(y, degerler, color=renk, height=0.65)
    ax.set_yticks(y, etiketler)
    ax.xaxis.set_major_formatter(KISA_FORMAT)
    ax.grid(axis="y", visible=False)
    if metinler is not None:
        # Her çubuğun ucuna değerini yaz
        for yi, d, m in zip(y, degerler, metinler):
            ax.text(d, yi, f"  {m}", va="center", fontsize=8, color=KOYU)
    # Sağda yazılar için %30 boşluk bırak
    ax.set_xlim(0, max(degerler) * 1.3)


# ------------------------------------------------------------------------------
#  S16, S17: KATEGORİLER — ciro ve önceki döneme göre değişim
# ------------------------------------------------------------------------------
def kategori_grafik(s: RaporSonucu, klasor):
    k = s.kategoriler
    fig, ax = plt.subplots(figsize=(8, 3.8))
    # Çubuk ucundaki yazı: "R$ 17.495  (%+30)"; önceki dönem verisi yoksa sadece tutar
    metin = [f"R$ {sayi(c)}  (%{'+' if d > 0 else ''}{sayi(d)})" if not np.isnan(d) else f"R$ {sayi(c)}"
             for c, d in zip(k["ciro"], k["degisim"])]
    _yatay_cubuk(ax, k.index, k["ciro"], metinler=metin)
    ax.set_title(f"En çok ciro getiren {len(k)} kategori (parantezde {s.donem.metin['onceki_e']} göre değişim)")
    return _kaydet(fig, klasor, "kategoriler")


# ------------------------------------------------------------------------------
#  S18: EYALETLER — ciro ve toplam içindeki payı
# ------------------------------------------------------------------------------
def eyalet_grafik(s: RaporSonucu, klasor):
    e = s.eyaletler
    fig, ax = plt.subplots(figsize=(8, 3.4))
    _yatay_cubuk(ax, e.index, e["ciro"],
                 metinler=[f"%{sayi(p, 1)}" for p in e["pay"]])
    ax.set_title("Eyaletlere göre ciro (toplam içindeki payı)")
    return _kaydet(fig, klasor, "eyaletler")


# ------------------------------------------------------------------------------
#  S19: ISI HARİTASI — gün × saat sipariş yoğunluğu (koyu mavi = yoğun)
# ------------------------------------------------------------------------------
def isi_haritasi(s: RaporSonucu, klasor):
    gs = s.gun_saat
    fig, ax = plt.subplots(figsize=(8, 2.9))
    # imshow: tabloyu renkli kareler olarak çizer; cmap="Blues" açık→koyu mavi skala
    im = ax.imshow(gs.values, aspect="auto", cmap="Blues")
    ax.set_yticks(range(7), GUN_ADLARI)
    ax.set_xticks(range(0, 24, 2), [f"{h:02d}" for h in range(0, 24, 2)])
    ax.set_xlabel("Saat")
    ax.grid(False)
    for sp in ax.spines.values():
        sp.set_visible(False)
    # Sağdaki renk skalası (hangi renk kaç siparişe denk geliyor)
    cb = fig.colorbar(im, ax=ax, pad=0.01)
    cb.set_label("Haftalık ort. sipariş")
    cb.outline.set_visible(False)
    ax.set_title(f"Siparişlerin gün ve saate göre yoğunluğu ({s.donem.baglam_metni})")
    return _kaydet(fig, klasor, "gun_saat")


# ------------------------------------------------------------------------------
#  S23: TESLİM SÜRESİ DAĞILIMI — histogram (kaç sipariş kaç günde geldi)
# ------------------------------------------------------------------------------
def teslim_grafik(s: RaporSonucu, klasor):
    # 60 günden uzun süreler 60'a sabitlenir; birkaç aşırı değer grafiği bozmasın
    ts = s.teslim_sureleri.clip(upper=60)
    fig, ax = plt.subplots(figsize=(4, 3))
    ax.hist(ts, bins=range(0, 62, 2), color=ANA, edgecolor="white")   # 2'şer günlük kutular
    # Ortanca (median) çizgisi: siparişlerin yarısı bu süreden kısa
    med = ts.median()
    ax.axvline(med, color=KOYU, ls="--", lw=1.2)
    ax.text(med + 1, ax.get_ylim()[1] * 0.9, f"Ortanca\n{sayi(med)} gün", fontsize=8, color=KOYU)
    ax.set_xlabel("Teslim süresi (gün)")
    ax.set_ylabel("Sipariş sayısı")
    ax.set_title("Teslim süresi dağılımı")
    ax.grid(axis="x", visible=False)
    return _kaydet(fig, klasor, "teslim_suresi")


# ------------------------------------------------------------------------------
#  S24: GECİKME VE PUAN — zamanında (yeşil) / geç kalan (kırmızı) ortalama puan
# ------------------------------------------------------------------------------
def puan_grafik(s: RaporSonucu, klasor):
    pg = s.puan_gecikme
    fig, ax = plt.subplots(figsize=(4, 3))
    cubuk = ax.bar(pg.index, pg["ortalama_puan"], color=[YESIL, KIRMIZI], width=0.55)
    # Her çubuğun üstüne puan ve sipariş sayısı yaz
    for c, p, n in zip(cubuk, pg["ortalama_puan"], pg["siparis"]):
        ax.text(c.get_x() + c.get_width() / 2, p + 0.08, f"{sayi(p, 2)}\n({sayi(n)} sipariş)",
                ha="center", fontsize=8, color=KOYU)
    ax.set_ylim(0, 5.6)    # Puan en fazla 5; üstte yazı için boşluk
    ax.set_ylabel("Ortalama puan (1-5)")
    ax.set_title("Gecikme memnuniyeti etkiliyor mu?")
    ax.grid(axis="x", visible=False)
    return _kaydet(fig, klasor, "puan_gecikme")


# ------------------------------------------------------------------------------
#  S20, S21: ÖDEME — solda ödeme yöntemleri, sağda taksit grubuna göre sepet
# ------------------------------------------------------------------------------
def odeme_grafik(s: RaporSonucu, klasor):
    od, tk = s.odeme, s.taksit
    # 1 satır × 2 sütun: yan yana iki grafik
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(8, 2.8), gridspec_kw={"width_ratios": [1, 1]})

    # Sol grafik (S20): ödeme yöntemlerinin payı
    y = np.arange(len(od))[::-1]
    a1.barh(y, od["pay"], color=ANA, height=0.6)
    a1.set_yticks(y, od.index)
    for yi, p in zip(y, od["pay"]):
        a1.text(p, yi, f"  %{sayi(p, 0)}", va="center", fontsize=8)
    a1.set_xlim(0, 100)
    a1.set_xlabel("Siparişlerin payı (%)")
    a1.set_title("Ödeme yöntemleri")
    a1.grid(axis="y", visible=False)

    # Sağ grafik (S21): taksit grubuna göre ortalama sepet
    a2.bar(tk.index.astype(str), tk["ortalama_sepet"], color=ANA, width=0.6)
    for i, v in enumerate(tk["ortalama_sepet"]):
        a2.text(i, v, f"R$ {sayi(v)}", ha="center", va="bottom", fontsize=8)
    a2.set_ylabel("Ortalama sepet (R$)")
    a2.set_title("Kredi kartı: taksit ve sepet")
    a2.tick_params(axis="x", labelsize=8)
    a2.grid(axis="x", visible=False)
    fig.tight_layout()     # İki grafiğin yazıları çakışmasın
    return _kaydet(fig, klasor, "odeme")


# ------------------------------------------------------------------------------
#  S26: PARETO — satıcılar büyükten küçüğe dizildiğinde kümülatif ciro eğrisi
#  Kırmızı nokta: cironun %80'ine ulaşılan yer
# ------------------------------------------------------------------------------
def pareto_grafik(s: RaporSonucu, klasor):
    p = s.pareto
    kum = p["kumulatif"] * 100                              # y: kümülatif ciro (%)
    x = np.arange(1, len(kum) + 1) / len(kum) * 100         # x: satıcıların yüzde kaçı
    fig, ax = plt.subplots(figsize=(4, 3))
    ax.plot(x, kum, color=ANA, lw=2)
    ax.axhline(80, color=GRI, ls="--", lw=1)                # %80 yatay çizgisi
    ax.axvline(p["oran"], color=GRI, ls="--", lw=1)         # %80'e ulaşılan satıcı oranı
    ax.scatter([p["oran"]], [80], color=KIRMIZI, zorder=3)
    ax.annotate(f"Satıcıların %{sayi(p['oran'])} kadarı\ncironun %80'i",
                (p["oran"], 80), xytext=(p["oran"] + 12, 55), fontsize=8,
                arrowprops=dict(arrowstyle="->", color=KOYU))
    ax.set_xlabel("Satıcılar (% – en büyükten küçüğe)")
    ax.set_ylabel("Kümülatif ciro (%)")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 102)
    ax.set_title("Satıcılara göre ciro dağılımı")
    return _kaydet(fig, klasor, "pareto")


# ------------------------------------------------------------------------------
#  TÜM GRAFİKLERİ ÇİZ
#  Dönüş: {"gunluk": yol, "trend": yol, ...} — pdf_rapor.py bu sözlüğü kullanır
# ------------------------------------------------------------------------------
def tum_grafikleri_ciz(s: RaporSonucu, klasor: Path) -> dict:
    klasor.mkdir(parents=True, exist_ok=True)
    # Ad → çizim fonksiyonu eşleşmesi. Yeni grafik eklemek için buraya bir satır eklenir.
    fonksiyonlar = {
        "gunluk": gunluk_grafik, "trend": trend_grafik, "kategori": kategori_grafik,
        "eyalet": eyalet_grafik, "gun_saat": isi_haritasi, "teslim": teslim_grafik,
        "puan": puan_grafik, "odeme": odeme_grafik, "pareto": pareto_grafik,
    }
    yollar = {}
    for ad, fn in fonksiyonlar.items():
        try:
            yollar[ad] = fn(s, klasor)
        except Exception:
            # Bir grafik bozulursa tüm rapor durmasın; hatayı log'a yaz ve devam et.
            # PDF'te o grafiğin yerinde "(Grafik oluşturulamadı)" yazar.
            log.exception("'%s' grafiği çizilemedi", ad)
    log.info("%d grafik çizildi → %s", len(yollar), klasor)
    return yollar
