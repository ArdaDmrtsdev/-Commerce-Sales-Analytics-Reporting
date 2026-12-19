# ==============================================================================
#  DOSYA : rapor/bicim.py
#  GÖREV : Sayıları Türkçe biçimde yazdırmak için küçük yardımcı fonksiyonlar.
# ------------------------------------------------------------------------------
#  BU DOSYADA YAPILAN İŞLEMLER
#    sayi(x)   → 12345.6     →  "12.346"   (binlik ayırıcı nokta)
#    sayi(x,2) → 4.2553      →  "4,26"     (ondalık ayırıcı virgül)
#    para(x)   → 186404.34   →  "R$ 186.404"
#    yuzde(x)  → 4.9         →  "%4,9"     (Türkçede yüzde işareti başta)
#    Boş (NaN) değerler için hepsi "–" döndürür; böylece rapor hata vermez.
#
#  PROJEDEKİ YERİ
#    analiz.py (yorum cümleleri), uyarilar.py, grafikler.py ve pdf_rapor.py
#    sayı yazdıkları her yerde bu fonksiyonları kullanır.
#
#  NEDEN GEREKLİ?
#    Python sayıları İngilizce biçimde yazar: 12,345.67
#    Türkçede ise binlik ayırıcı nokta, ondalık ayırıcı virgüldür: 12.345,67
# ==============================================================================

import math


def _tr(metin: str) -> str:
    # İngilizce biçimi Türkçeye çevirir: 12,345.67 → 12.345,67
    # Virgül ve noktanın yeri değiştirilir; karışmasın diye önce geçici "X" kullanılır.
    return metin.replace(",", "X").replace(".", ",").replace("X", ".")


def sayi(x, ondalik=0) -> str:
    # Boş değer kontrolü: None ya da NaN ise "–"
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "–"
    # f"{x:,.2f}": binlik ayırıcılı, 2 ondalıklı yazım (İngilizce biçim) → sonra Türkçeye çevir
    return _tr(f"{x:,.{ondalik}f}")


def para(x, ondalik=0) -> str:
    # Olist Brezilya şirketi olduğu için para birimi Brezilya reali (R$)
    return "–" if x is None or (isinstance(x, float) and math.isnan(x)) else f"R$ {sayi(x, ondalik)}"


def yuzde(x, ondalik=1, isaretli=False) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "–"
    # isaretli=True ise artışlarda "+" yazılır: %+30
    isaret = "+" if isaretli and x > 0 else ""
    return f"%{isaret}{sayi(x, ondalik)}"
