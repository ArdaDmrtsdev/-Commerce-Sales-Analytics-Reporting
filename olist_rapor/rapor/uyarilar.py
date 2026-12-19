
import math   # math.isnan: değerin boş (NaN) olup olmadığını kontrol etmek için

from .analiz import GUN_ADLARI, GUN_KISA, RaporSonucu
from .bicim import para, sayi, yuzde


def uyarilari_olustur(s: RaporSonucu, ayarlar) -> list[tuple[str, str]]:
    u = []           # Uyarı listesi: [("kritik", "..."), ("dikkat", "..."), ...]
    k = s.kpi        # Göstergeler tablosu (S1–S8)
    m = s.donem.metin

    # ---- S9: Ciro ciddi şekilde düştü mü? ---------------------------------------------
    # Değişim −%20 ya da daha kötüyse (ör. −%25) uyar. İlk dönemde değişim NaN'dır, atlanır.
    ciro_d = k.loc["Ciro (R$)", "Değişim (%)"]
    if not math.isnan(ciro_d) and ciro_d <= -ayarlar.uyari("ciro_dusus_yuzde"):
        u.append(("kritik", f"Ciro {m['onceki_e']} göre {yuzde(abs(ciro_d))} düştü "
                            f"(eşik: %{ayarlar.uyari('ciro_dusus_yuzde')})."))

#Onemlı
    gec = k.loc["Geç teslim oranı (%)", "Bu dönem"]
    if gec > ayarlar.uyari("gec_teslim_yuzde"):
        u.append(("kritik", f"Geç teslim oranı {yuzde(gec)} "
                            f"(eşik: %{ayarlar.uyari('gec_teslim_yuzde')})."))

    # ---- S11: Memnuniyet hedefin altında mı? -------------------------------------------
    puan = k.loc["Ortalama puan (1-5)", "Bu dönem"]
    if puan < ayarlar.uyari("min_ortalama_puan"):
        u.append(("dikkat", f"Ortalama müşteri puanı {sayi(puan, 2)}, hedef "
                            f"{sayi(ayarlar.uyari('min_ortalama_puan'), 1)} ve üzeri."))

    # ---- S12: Olağandışı gün var mı? ------------------------------------------------------
    # Olağandışı günleri analiz.py bulur (z-skoru yöntemi); burada sadece mesaj yazılır.
    an = s.anomaliler
    if len(an) == 1:
        # Tek gün: ayrıntılı mesaj
        r = an.iloc[0]
        yon = "üstünde" if r["z"] > 0 else "altında"
        u.append(("dikkat", f"Olağandışı gün: {r['tarih']:%d.%m} {GUN_ADLARI[r['tarih'].dayofweek]} cirosu "
                            f"{para(r['bu_donem'])}, normalin {yuzde(abs(r['sapma_yuzde']), 0)} {yon}."))
    elif len(an) > 1:
        # Birden fazla gün varsa (ör. Black Friday ayı) rapor kalabalıklaşmasın diye
        # tek satırda topla: sapması en büyük 5 günü seç, sonra tarih sırasına diz
        en_buyuk = an.reindex(an["z"].abs().sort_values(ascending=False).index).head(5).sort_values("tarih")
        gunler = ", ".join(f"{r['tarih']:%d.%m} {GUN_KISA[r['tarih'].dayofweek]} "
                           f"({yuzde(r['sapma_yuzde'], 0, True)})" for _, r in en_buyuk.iterrows())
        kalan = f" ve {len(an) - 5} gün daha" if len(an) > 5 else ""
        u.append(("dikkat", f"{len(an)} olağandışı gün (normale göre ciro farkı): {gunler}{kalan}."))

    # ---- S13: Sorunlu satıcı var mı? ----------------------------------------------------------
    # Riskli satıcı listesini analiz.py hazırlar (S27); burada sadece sayısı bildirilir.
    n = len(s.riskli_saticilar)
    if n:
        u.append(("dikkat", f"{n} satıcının {s.donem.baglam_metni} içindeki siparişlerinin "
                            f"%{ayarlar.uyari('satici_gec_yuzde')}'dan fazlası geç teslim edildi "
                            f"(liste satıcılar bölümünde)."))
    return u
