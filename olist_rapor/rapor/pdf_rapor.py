# ==============================================================================
#  DOSYA : rapor/pdf_rapor.py
#  GÖREV : Analiz sonuçlarını, grafikleri, uyarıları ve veri kalitesi tablosunu
#          birleştirip 7 sayfalık PDF raporu oluşturur.
# ------------------------------------------------------------------------------
#  BU DOSYADA YAPILAN İŞLEMLER
#    1. Türkçe karakterleri gösterebilen yazı tipini (DejaVu Sans) PDF'e tanıtır
#    2. Yazı stillerini (başlık, metin, tablo hücresi...) tanımlar
#    3. Yardımcı parçaları hazırlar: gösterge kartları, uyarı kutusu, tablolar, resimler
#    4. Raporun sayfalarını sırayla dizer:
#         Sayfa 1: Özet      → 8 gösterge kartı (S1–S8), uyarılar (S9–S13), dönemin özeti
#         Sayfa 2: Satışlar  → günlük ciro (S14), trend (S15)
#         Sayfa 3: Ürünler ve bölgeler → kategoriler (S16, S17), eyaletler (S18)
#         Sayfa 4: Müşteri davranışı   → gün×saat (S19), ödeme (S20), taksit (S21), tekrar müşteri (S22)
#         Sayfa 5: Teslimat ve memnuniyet → teslim süresi (S23), gecikme–puan (S24)
#         Sayfa 6: Satıcılar → ilk 10 satıcı (S25), Pareto (S26), riskli satıcılar (S27)
#         Sayfa 7: Veri kalitesi (S28) ve hesaplama notları
#    5. Her sayfaya üst bilgi (şirket, rapor adı, dönem) ve sayfa numarası ekler
#    6. PDF'i raporlar/ klasörüne kaydeder
#
#  PROJEDEKİ YERİ
#    main.py çağırır. Girdi: RaporSonucu (analiz.py), grafik yolları (grafikler.py),
#    uyarılar (uyarilar.py), kalite tablosu (temizlik.py). Çıktı: PDF dosyası.
#
#  NASIL ÇALIŞIR?
#    reportlab kütüphanesinin "platypus" yapısı kullanılır: rapor, sırayla dizilen
#    parçalardan (paragraf, tablo, resim, sayfa sonu...) oluşan bir LİSTEDİR.
#    Liste hazırlanır, reportlab parçaları sayfalara kendisi yerleştirir.
# ==============================================================================

import logging
import math
from datetime import datetime
from pathlib import Path

import matplotlib                                  # Sadece yazı tipi dosyasının yerini bulmak için
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

from .analiz import RaporSonucu
from .bicim import para, sayi, yuzde

log = logging.getLogger(__name__)

# ------------------------------------------------------------------------------
#  YAZI TİPİ
#  reportlab'ın varsayılan yazı tipi (Helvetica) ş, ğ, ı gibi harfleri göstermez.
#  matplotlib ile birlikte zaten gelen DejaVu Sans yazı tipini kullanıyoruz;
#  böylece ayrıca yazı tipi indirmeye gerek kalmaz.
# ------------------------------------------------------------------------------
_FONT_KLASORU = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
pdfmetrics.registerFont(TTFont("DejaVu", _FONT_KLASORU / "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DejaVu-Bold", _FONT_KLASORU / "DejaVuSans-Bold.ttf"))

# ------------------------------------------------------------------------------
#  RENKLER (grafiklerdekiyle uyumlu)
# ------------------------------------------------------------------------------
KOYU = colors.HexColor("#1F2937")      # Ana metin
GRI = colors.HexColor("#6B7280")       # İkincil metin
ACIK = colors.HexColor("#F3F4F6")      # Kart ve tablo başlığı arka planı
CIZGI = colors.HexColor("#E5E7EB")     # Tablo çizgileri
KIRMIZI = colors.HexColor("#DC2626")   # Kötüye gidiş
YESIL = colors.HexColor("#16A34A")     # İyiye gidiş

# ------------------------------------------------------------------------------
#  YAZI STİLLERİ
#  fontSize: punto, leading: satır yüksekliği, spaceBefore/After: üst/alt boşluk
# ------------------------------------------------------------------------------
STIL = {
    "baslik": ParagraphStyle("baslik", fontName="DejaVu-Bold", fontSize=22, leading=27, textColor=KOYU),
    "alt": ParagraphStyle("alt", fontName="DejaVu", fontSize=11, leading=15, textColor=GRI),
    "h1": ParagraphStyle("h1", fontName="DejaVu-Bold", fontSize=14, leading=18, textColor=KOYU,
                         spaceBefore=6, spaceAfter=8),
    "h2": ParagraphStyle("h2", fontName="DejaVu-Bold", fontSize=11, leading=14, textColor=KOYU,
                         spaceBefore=8, spaceAfter=4),
    "metin": ParagraphStyle("metin", fontName="DejaVu", fontSize=9.5, leading=13.5, textColor=KOYU,
                            alignment=TA_LEFT, spaceAfter=6),
    "kucuk": ParagraphStyle("kucuk", fontName="DejaVu", fontSize=8, leading=10, textColor=GRI),
    "kart_etiket": ParagraphStyle("ke", fontName="DejaVu", fontSize=7.5, leading=9, textColor=GRI),
    "kart_deger": ParagraphStyle("kd", fontName="DejaVu-Bold", fontSize=14, leading=17, textColor=KOYU),
    "kart_degisim": ParagraphStyle("kdeg", fontName="DejaVu", fontSize=7.5, leading=9),
    "hucre": ParagraphStyle("hucre", fontName="DejaVu", fontSize=8, leading=10, textColor=KOYU),
}

# A4 genişliğinden sol ve sağ kenar boşlukları (1,8 cm × 2) düşülmüş kullanılabilir genişlik
SAYFA_GENISLIK = A4[0] - 3.6 * cm

# ------------------------------------------------------------------------------
#  GÖSTERGE KARTLARI (S1–S8)
#  (göstergenin adı, kartta görünecek etiket, sayıyı yazma biçimi, artış iyi mi?)
#  "Artış iyi mi?": Ciro artarsa iyi (yeşil); geç teslim oranı artarsa kötü (kırmızı).
# ------------------------------------------------------------------------------
KPI_KARTLARI = [
    ("Ciro (R$)", "Ciro", lambda x: para(x), True),                                      # S1
    ("Sipariş sayısı", "Sipariş", lambda x: sayi(x), True),                              # S2
    ("Ortalama sepet (R$)", "Ortalama sepet", lambda x: para(x), True),                  # S3
    ("Yeni müşteri", "Yeni müşteri", lambda x: sayi(x), True),                           # S4
    ("Ortalama puan (1-5)", "Ortalama puan", lambda x: sayi(x, 2), True),                # S8
    ("Geç teslim oranı (%)", "Geç teslim", lambda x: yuzde(x), False),                   # S7
    ("Ortalama teslim süresi (gün)", "Ort. teslim süresi", lambda x: f"{sayi(x, 1)} gün", False),  # S6
    ("İptal oranı (%)", "İptal oranı", lambda x: yuzde(x), False),                       # S5
]


# ==============================================================================
#  YARDIMCI PARÇALAR
# ==============================================================================
def _resim(yol, genislik=SAYFA_GENISLIK):
    # Grafiği en-boy oranını koruyarak istenen genişlikte ekler.
    # Grafik çizilememişse (dosya yoksa) yerine kısa bir not yazar.
    if yol is None or not Path(yol).exists():
        return Paragraph("(Grafik oluşturulamadı)", STIL["kucuk"])
    g, y = ImageReader(str(yol)).getSize()          # Resmin piksel boyutları
    return Image(str(yol), width=genislik, height=genislik * y / g)


def _p(metin, stil="metin"):
    # Kısa yol: paragraf oluştur. Metin içinde <b>, <i>, <font color=...> kullanılabilir.
    return Paragraph(metin, STIL[stil])


def _degisim_metni(degisim, artis_iyi):
    # Değişimi renkli okla yazar: "▲ %4,5" / "▼ %2,1"
    # İyiye gidiş yeşil, kötüye gidiş kırmızı. Değer yoksa gri "–".
    if degisim is None or math.isnan(degisim):
        return '<font color="#6B7280">–</font>'
    iyi = (degisim >= 0) == artis_iyi
    renk_kodu = "#" + (YESIL if iyi else KIRMIZI).hexval()[2:]   # 0x16a34a -> #16a34a
    ok = "▲" if degisim >= 0 else "▼"
    return f'<font color="{renk_kodu}">{ok} {yuzde(abs(degisim))}</font>'


def _kpi_karti(kpi, ad, etiket, bicim, artis_iyi):
    # Bir gösterge kartının içeriği: ETİKET / büyük değer / değişim oku
    hucre = [_p(etiket.upper(), "kart_etiket"),
             _p(bicim(kpi.loc[ad, "Bu dönem"]), "kart_deger"),
             _p(_degisim_metni(kpi.loc[ad, "Değişim (%)"], artis_iyi), "kart_degisim")]
    # Aylık raporda (ve geçen yılın verisi varsa) ikinci satır: yıllık değişim
    if "Yıllık değişim (%)" in kpi and kpi["Yıllık değişim (%)"].notna().any():
        yillik = _degisim_metni(kpi.loc[ad, "Yıllık değişim (%)"], artis_iyi)
        hucre.append(_p(f'<font color="#6B7280">Yıllık:</font> {yillik}', "kart_degisim"))
    return hucre


def _kpi_tablosu(kpi):
    # 8 kartı 2 satır × 4 sütunluk bir tabloya diz
    kartlar = [_kpi_karti(kpi, *k) for k in KPI_KARTLARI]
    satirlar = [kartlar[:4], kartlar[4:]]
    t = Table(satirlar, colWidths=[SAYFA_GENISLIK / 4] * 4)
    # TableStyle: (komut, (başlangıç sütun, satır), (bitiş sütun, satır), değer...)
    # -1 "son" demektir: (0,0)-(-1,-1) tüm tablo
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), ACIK),             # Açık gri kart zemini
        ("LINEAFTER", (0, 0), (-2, -1), 3, colors.white),   # Kartlar arası beyaz boşluk
        ("LINEBELOW", (0, 0), (-1, 0), 3, colors.white),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return t


def _veri_tablosu(baslik_satiri, satirlar, sutun_genislikleri):
    # Başlık satırı kalın ve gri zeminli, satırlar arası ince çizgili düz tablo.
    # Hücreler Paragraph olduğu için uzun metin hücre içinde alt satıra geçer.
    veri = [[_p(f"<b>{h}</b>", "hucre") for h in baslik_satiri]]
    veri += [[_p(str(h), "hucre") for h in satir] for satir in satirlar]
    t = Table(veri, colWidths=sutun_genislikleri, repeatRows=1)   # repeatRows: sayfa değişirse başlığı tekrarla
    stil = [
        ("BACKGROUND", (0, 0), (-1, 0), ACIK),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, CIZGI),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    t.setStyle(TableStyle(stil))
    return t


def _uyari_kutusu(uyarilar):
    # S9–S13: Uyarı listesi. Kritik → kırmızı "KRİTİK", diğerleri turuncu "DİKKAT".
    # Uyarı yoksa yeşil noktalı "eşik aşan durum yok" mesajı.
    if not uyarilar:
        satirlar = [[_p('<font color="#16A34A">●</font>  Bu dönemde eşik değerleri aşan bir durum yok.')]]
    else:
        satirlar = []
        for seviye, mesaj in uyarilar:
            renk = "#DC2626" if seviye == "kritik" else "#D97706"
            etiket = "KRİTİK" if seviye == "kritik" else "DİKKAT"
            satirlar.append([_p(f'<font color="{renk}"><b>{etiket}</b></font>  {mesaj}')])
    t = Table(satirlar, colWidths=[SAYFA_GENISLIK])
    t.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.8, CIZGI),           # Dış çerçeve
        ("LINEBELOW", (0, 0), (-1, -2), 0.5, CIZGI),     # Satır araları
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def _yan_yana(sol, sag):
    # İki parçayı (ör. iki grafik ya da grafik + metin) yan yana koymak için
    # kenarlıksız iki sütunlu bir tablo kullanılır.
    yarim = SAYFA_GENISLIK / 2
    t = Table([[sol, sag]], colWidths=[yarim, yarim])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("LEFTPADDING", (0, 0), (-1, -1), 0),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 6)]))
    return t


# ==============================================================================
#  ANA FONKSİYON: PDF'İ OLUŞTUR
# ==============================================================================
def pdf_olustur(s: RaporSonucu, grafikler: dict, uyarilar: list, kalite_tablosu,
                hedef: Path, sirket_adi: str) -> Path:
    d, m = s.donem, s.donem.metin
    aralik = d.aralik_metni                              # "Ağustos 2018" ya da "20.08.2018 – 26.08.2018"
    rapor_adi = f"{m['baslik']} Satış Raporu"           # "Haftalık Satış Raporu" / "Aylık Satış Raporu"
    yillik_var = "Yıllık değişim (%)" in s.kpi and s.kpi["Yıllık değişim (%)"].notna().any()
    y = s.yorumlar                                       # analiz.py'nin yazdığı Türkçe cümleler
    parcalar = []                                        # PDF'e sırayla girecek parçalar

    # ======================== SAYFA 1: ÖZET ========================
    parcalar += [
        _p(sirket_adi.upper(), "kucuk"),
        Spacer(1, 2),                                     # Spacer(genişlik, yükseklik): boşluk
        _p(rapor_adi, "baslik"),
        _p(f"{aralik}  ·  Hazırlanma: {datetime.now():%d.%m.%Y %H:%M}", "alt"),
        Spacer(1, 14),
        _kpi_tablosu(s.kpi),                              # S1–S8 kartları
        Spacer(1, 3),
        _p(f"Oklar {m['onceki_e']} göre değişimi gösterir"
           + (", “Yıllık” satırı geçen yılın aynı ayına göre" if yillik_var else "")
           + ". Yeşil: iyiye gidiş, kırmızı: kötüye gidiş.", "kucuk"),
        Spacer(1, 10),
        _p("Uyarılar", "h2"),
        _uyari_kutusu(uyarilar),                          # S9–S13
        Spacer(1, 10),
        _p("Dönemin özeti", "h2"),
    ]
    # Özet maddeleri: diğer sayfalardaki en önemli cümleler
    for anahtar in ("ozet", "trend", "kategori", "memnuniyet", "pareto", "tekrar"):
        if anahtar in y:
            parcalar.append(_p(f"•  {y[anahtar]}"))

    # ======================== SAYFA 2: SATIŞLAR (S14, S15) ========================
    parcalar += [PageBreak(), _p("1. Satışlar", "h1"),
                 _resim(grafikler.get("gunluk")), _p(y["gunluk"]), Spacer(1, 8),
                 _resim(grafikler.get("trend")), _p(y["trend"])]

    # ======================== SAYFA 3: ÜRÜNLER VE BÖLGELER (S16–S18) ========================
    parcalar += [PageBreak(), _p("2. Ürünler ve bölgeler", "h1"),
                 _resim(grafikler.get("kategori")), _p(y["kategori"]), Spacer(1, 8),
                 _resim(grafikler.get("eyalet")), _p(y["eyalet"])]

    # ======================== SAYFA 4: MÜŞTERİ DAVRANIŞI (S19–S22) ========================
    parcalar += [PageBreak(), _p("3. Müşteri davranışı", "h1"),
                 _resim(grafikler.get("gun_saat")), _p(y["gun_saat"]), Spacer(1, 8),
                 _resim(grafikler.get("odeme")), _p(y["odeme"]), _p(y["tekrar"])]

    # ======================== SAYFA 5: TESLİMAT VE MEMNUNİYET (S23, S24) ========================
    yarim = SAYFA_GENISLIK / 2 - 6
    parcalar += [PageBreak(), _p("4. Teslimat ve müşteri memnuniyeti", "h1"),
                 _yan_yana(_resim(grafikler.get("teslim"), yarim), _resim(grafikler.get("puan"), yarim)),
                 Spacer(1, 6), _p(y["teslim"])]
    if "memnuniyet" in y:
        parcalar.append(_p(y["memnuniyet"]))
    parcalar.append(_p("Yorum: Geç teslimat, müşteri memnuniyetini düşüren en güçlü etken. "
                       "Kargo süresini kısaltmak ya da tahmini teslim tarihini daha gerçekçi "
                       "vermek puanları doğrudan yükseltebilir.", "metin"))

    # ======================== SAYFA 6: SATICILAR (S25–S27) ========================
    parcalar += [PageBreak(), _p("5. Satıcılar", "h1"),
                 _p(f"{m['bu']} en çok ciro yapan {len(s.saticilar)} satıcı", "h2")]
    # S25 tablosu. Satıcı kimliği 32 karakter; ilk 10 karakteri yeterli.
    satirlar = [[sid[:10] + "…", para(r["ciro"]), sayi(r["siparis"]), sayi(r["puan"], 2),
                 yuzde(r["gec_orani"])] for sid, r in s.saticilar.iterrows()]
    gw = SAYFA_GENISLIK
    parcalar.append(_veri_tablosu(["Satıcı", "Ciro", "Sipariş", "Ort. puan", f"Geç teslim ({d.baglam_metni})"],
                                  satirlar, [gw * 0.28, gw * 0.2, gw * 0.14, gw * 0.14, gw * 0.24]))
    # S26: Pareto grafiği solda, açıklaması sağda
    parcalar += [Spacer(1, 10),
                 _yan_yana(_resim(grafikler.get("pareto"), yarim),
                           [_p("Satıcı yoğunlaşması", "h2"), _p(y["pareto"])])]

    # S27: Riskli satıcılar
    parcalar.append(_p(f"Riskli satıcılar ({d.baglam_metni})", "h2"))
    if s.riskli_saticilar.empty:
        parcalar.append(_p("Geç teslim oranı eşiği aşan satıcı yok."))
    else:
        satirlar = [[sid[:10] + "…", sayi(r["teslim"]), yuzde(r["gec_orani"]), sayi(r["puan_baglam"], 2)]
                    for sid, r in s.riskli_saticilar.iterrows()]
        parcalar.append(_veri_tablosu(["Satıcı", "Teslim edilen sipariş", "Geç teslim oranı", "Ort. puan"],
                                      satirlar, [gw * 0.31, gw * 0.23, gw * 0.23, gw * 0.23]))

    # ======================== SAYFA 7: VERİ KALİTESİ (S28) ========================
    parcalar += [PageBreak(), _p("6. Veri kalitesi", "h1"),
                 _p("Rapor hazırlanırken ham veride bulunan sorunlar ve uygulanan işlemler. "
                    "Hiçbir kayıt sessizce silinmez; her düzeltme burada listelenir.")]
    if kalite_tablosu.empty:
        parcalar.append(_p("Veride sorun bulunmadı."))
    else:
        parcalar.append(_veri_tablosu(list(kalite_tablosu.columns),
                                      kalite_tablosu.astype(str).values.tolist(),
                                      [gw * 0.15, gw * 0.45, gw * 0.1, gw * 0.3]))
    # Okuyucunun sayıları doğru yorumlaması için hesaplama tanımları
    parcalar += [Spacer(1, 12), _p("Hesaplama notları", "h2")]
    for not_ in [
        f"Rapor dönemi: {aralik} ({d.gun_sayisi} gün). Karşılaştırma dönemi: {d.onceki().aralik_metni}."
        + (f" Yıllık karşılaştırma: {d.gecen_yil().aralik_metni}." if d.tip == "aylik" else ""),
        "Ciro, iptal edilmemiş siparişlerin ürün + kargo tutarıdır.",
        "Teslimat ve puan göstergeleri, dönem içinde <i>teslim edilen</i> siparişlerden hesaplanır.",
        "Bir sipariş, tahmini teslim tarihinden 1 günden fazla sonra ulaştıysa “geç kalan” sayılır.",
        "Olağandışı gün: o günün cirosu, son 8 haftadaki aynı günlerin ortalamasından "
        "2 standart sapmadan fazla uzaksa işaretlenir.",
    ]:
        parcalar.append(_p(f"•  {not_}"))

    # ---- Her sayfaya çizilen üst ve alt bilgi -----------------------------------------
    # canvas: sayfanın "tuvali"; doğrudan koordinatla (cm) yazı/çizgi çizilir.
    # Koordinatlar sol alt köşeden ölçülür; A4[1] sayfanın yüksekliğidir.
    def sayfa_cerceve(canvas, doc):
        canvas.saveState()
        canvas.setFont("DejaVu", 7.5)
        canvas.setFillColor(GRI)
        if doc.page > 1:   # İlk sayfada zaten büyük başlık var; üst bilgi 2. sayfadan itibaren
            canvas.drawString(1.8 * cm, A4[1] - 1.2 * cm, f"{sirket_adi}  ·  {rapor_adi}  ·  {aralik}")
            canvas.setStrokeColor(CIZGI)
            canvas.line(1.8 * cm, A4[1] - 1.35 * cm, A4[0] - 1.8 * cm, A4[1] - 1.35 * cm)
        canvas.drawRightString(A4[0] - 1.8 * cm, 1.1 * cm, f"Sayfa {doc.page}")
        canvas.drawString(1.8 * cm, 1.1 * cm, "Bu rapor Python ile otomatik oluşturulmuştur.")
        canvas.restoreState()

    # ---- PDF'i oluştur ve kaydet ---------------------------------------------------------
    hedef.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(hedef), pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm,
                            topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                            title=f"{rapor_adi} {aralik}", author=sirket_adi)   # PDF özelliklerinde görünür
    # build: parça listesini sayfalara yerleştirir; her sayfada sayfa_cerceve çağrılır
    doc.build(parcalar, onFirstPage=sayfa_cerceve, onLaterPages=sayfa_cerceve)
    log.info("PDF kaydedildi: %s", hedef)
    return hedef
