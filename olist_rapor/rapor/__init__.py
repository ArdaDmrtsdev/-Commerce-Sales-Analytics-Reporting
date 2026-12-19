# ==============================================================================
#  DOSYA : rapor/__init__.py
#  GÖREV : "rapor" klasörünü bir Python paketi yapar.
# ------------------------------------------------------------------------------
#  Bu dosya sayesinde main.py içinde "from rapor.analiz import ..." gibi
#  satırlar çalışır. İçinde kod olması gerekmez; boş bırakılabilir.
#
#  PAKETTEKİ MODÜLLER VE ÇALIŞMA SIRASI
#    ayarlar.py   → config.yaml'ı okur, klasörleri hazırlar
#    veri.py      → 8 CSV dosyasını okur
#    temizlik.py  → hataları bulur/düzeltir, tabloları birleştirir
#    donem.py     → haftalık/aylık tarih aralıklarını hesaplar
#    analiz.py    → 28 sorunun cevabını hesaplar, yorum cümleleri yazar
#    uyarilar.py  → eşik aşan durumlar için uyarı üretir
#    grafikler.py → PNG grafikleri çizer
#    pdf_rapor.py → her şeyi PDF'e dönüştürür
#    eposta.py    → PDF'i e-postayla gönderir (isteğe bağlı)
#    bicim.py     → sayıları Türkçe biçimde yazar (yardımcı)
# ==============================================================================
"""Olist otomatik satış raporu paketi."""
