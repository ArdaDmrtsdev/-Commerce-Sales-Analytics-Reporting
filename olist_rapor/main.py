
#  BU DOSYADA YAPILAN İŞLEMLER
#    1. Ayarları okur (config.yaml)                       → rapor/ayarlar.py
#    2. Log (kayıt) sistemini kurar: mesajlar hem ekrana hem loglar/rapor.log'a
#    3. Komut satırı seçeneklerini okur (--donem, --tarih, --adet, --mail)
#    4. CSV dosyalarını yükler                            → rapor/veri.py
#    5. Veriyi temizler ve tabloları birleştirir          → rapor/temizlik.py
#    6. Raporlanacak dönemi (hafta/ay) belirler           → rapor/donem.py
#    7. Her dönem için:
#         a. Analizleri yapar (28 soru)                   → rapor/analiz.py
#         b. Uyarıları belirler                           → rapor/uyarilar.py
#         c. Grafikleri çizer                             → rapor/grafikler.py
#         d. PDF'i oluşturup raporlar/ klasörüne kaydeder → rapor/pdf_rapor.py
#         e. İstenirse PDF'i e-postayla gönderir          → rapor/eposta.py


#Library
import argparse    # Komut satırı seçeneklerini (--donem, --tarih...) okumak için
import logging    
import sys       
import time       

# ---- Projenin kendi modülleri (rapor/ klasöründeki dosyalar) ------------------
from rapor.analiz import donem_analizi                                   # 28 sorunun hesaplanması
from rapor.ayarlar import ayarlari_yukle                                 # config.yaml'ı okuma
from rapor.donem import TIPLER, donem_olustur, son_tam_donem             # Hafta/ay hesapları
from rapor.eposta import rapor_gonder                                    # E-posta gönderimi
from rapor.grafikler import tum_grafikleri_ciz                           # Grafik çizimi
from rapor.pdf_rapor import pdf_olustur                                  # PDF oluşturma
from rapor.temizlik import analiz_tablolarini_olustur, temizle           # Veri temizleme
from rapor.uyarilar import uyarilari_olustur                             # Otomatik uyarılar
from rapor.veri import VeriBulunamadiHatasi, veriyi_yukle                # CSV okuma

# Bu dosyanın log kaydedicisi. 
log = logging.getLogger("main")


def loglamayi_kur(log_klasoru):

    bicim = logging.Formatter("%(asctime)s  %(levelname)-7s  %(name)-16s  %(message)s", "%Y-%m-%d %H:%M:%S")

    # 1) Dosyaya yazan kaydedici (Türkçe karakterler için utf-8)
    dosya = logging.FileHandler(log_klasoru / "rapor.log", encoding="utf-8")
    dosya.setFormatter(bicim)

    
    ekran = logging.StreamHandler(sys.stdout) #ekrana yazdık
    ekran.setFormatter(logging.Formatter("%(levelname)-7s %(message)s"))

    logging.basicConfig(level=logging.INFO, handlers=[dosya, ekran])

    logging.getLogger("matplotlib").setLevel(logging.WARNING)

#son 6 ayın her bırı ıcın. ozet  python3 main.py --donem aylik
# python3 main.py 
#python3 main.py --donem aylik --tarih 2017-11-15
def argumanlari_oku():
    p = argparse.ArgumentParser(description="Olist verisinden haftalık ya da aylık PDF rapor üretir.")

    # --donem: haftalik / aylik. Verilmezse config.yaml'daki ayar kullanılır.
    p.add_argument("--donem", choices=list(TIPLER),
                   help="Rapor dönemi. Verilmezse config.yaml'daki 'donem' ayarı kullanılır.")

    # --tarih: Raporlanacak dönemin içindeki herhangi bir gün
    p.add_argument("--tarih", help="Raporlanacak dönemin içindeki herhangi bir gün (YYYY-AA-GG). "
                                   "Verilmezse verideki son tam dönem kullanılır.")

    # --adet: Geriye doğru kaç dönemin raporu üretilsin (ör. son 6 ay)
    p.add_argument("--adet", type=int, default=1,
                   help="Seçilen dönemden geriye doğru kaç dönemin raporu üretilsin (varsayılan 1).")
    p.add_argument("--mail", action="store_true", help="Raporu e-postayla da gönder.")
    return p.parse_args()


#ana rapor olusturdugumuz metot içinde ayrdımcı metotlarımız var
def tek_rapor(siparis, kalem, kalite, donem, ayarlar, mail):
   
    sonuc = donem_analizi(siparis, kalem, donem, ayarlar)

    uyarilar = uyarilari_olustur(sonuc, ayarlar)
    for seviye, mesaj in uyarilar:
        log.warning("UYARI [%s] %s", seviye, mesaj)

    # 3) Dosya adlarını hazırla
    #    Haftalık: Haftalik_Rapor_2018-08-20.pdf   Aylık: Aylik_Rapor_2018-08.pdf
    on_ek = "Haftalik" if donem.tip == "haftalik" else "Aylik"
    etiket = f"{on_ek}_{donem.dosya_etiketi}"

    # 4) Grafikleri çiz: her dönemin grafikleri grafikler/<etiket>/ klasörüne gider
    grafikler = tum_grafikleri_ciz(sonuc, ayarlar.grafik_klasoru / etiket)

    # 5) PDF'i oluştur ve raporlar/ klasörüne kaydet
    pdf_yolu = pdf_olustur(sonuc, grafikler, uyarilar, kalite.tablo(),
                           ayarlar.rapor_klasoru / f"{on_ek}_Rapor_{donem.dosya_etiketi}.pdf",
                           ayarlar.rapor("sirket_adi"))

    # 6) E-posta: --mail yazıldıysa ya da config.yaml'da "aktif: true" ise gönder
    if mail or ayarlar.eposta.get("aktif"):
        # Kritik uyarı varsa konu satırında belirt ki müdür hemen fark etsin
        kritik = sum(1 for s, _ in uyarilar if s == "kritik")
        konu = (f"{donem.metin['baslik']} Satış Raporu – {donem.aralik_metni}"
                + (f" ({kritik} kritik uyarı)" if kritik else ""))
        metin = sonuc.yorumlar["ozet"] + "\n\nDetaylar ekteki PDF raporundadır."
        rapor_gonder(pdf_yolu, konu, metin, ayarlar.eposta)
    return pdf_yolu



#  ANA FONKSİYON: Programın tüm akışı burada
def main():
    baslangic = time.perf_counter()          # Süre ölçümünü başlat

    ayarlar = ayarlari_yukle()               # config.yaml'ı oku, klasörleri oluştur
    loglamayi_kur(ayarlar.log_klasoru)       # Ekrana + dosyaya kayıt
    args = argumanlari_oku()                 # --donem, --tarih, --adet, --mail
    log.info("=" * 60)
    log.info("Rapor programı başladı")

    # ---- Veriyi yükle --------------------------------------------------------
    try:
        ham = veriyi_yukle(ayarlar.veri_klasoru)
    except VeriBulunamadiHatasi as hata:
        log.error(str(hata))
        return 1

    #  Temizle ve birleştir 
    # temiz  : hatalardan arındırılmış 8 tablo
    # kalite : hangi hatadan kaç tane bulunduğunun kaydı PDF'in son sayfasında belırıtcez daha sonrasıonda
    temiz, kalite = temizle(ham)
    # siparis: her satır bir sipariş   kalem: her satır bir ürün kalemi
    siparis, kalem = analiz_tablolarini_olustur(temiz)

    # ---- Dönem tipini belirle ------------------------------------------------
    tip = args.donem or ayarlar.rapor("donem")
    if tip not in TIPLER:
        log.error("config.yaml'daki donem değeri geçersiz: '%s'. Seçenekler: %s", tip, ", ".join(TIPLER))
        return 1

    # ---- Hangi dönem(ler) raporlanacak? ----------------------------------------
    if args.tarih:
        # Kullanıcı tarih verdiyse: o tarihi içeren hafta/ay
        son_donem = donem_olustur(tip, args.tarih)
    else:
        # Tarih verilmediyse: verideki son TAM hafta/ay (otomatik çalışmada bu kullanılır)
        son_donem = son_tam_donem(siparis["order_purchase_timestamp"], tip)
    # --adet 6 yazıldıysa son dönemden geriye 6 dönemin listesi
    donemler = son_donem.son_donemler(args.adet)
    log.info("Rapor tipi: %s · %d dönem", TIPLER[tip]["baslik"], len(donemler))

    # Her dönem için rapor üret 
    uretilen = []
    for donem in donemler:
        try:
            uretilen.append(tek_rapor(siparis, kalem, kalite, donem, ayarlar, args.mail))
        except ValueError as hata:
            # Bir dönemde hiç sipariş yoksa o dönem atlanır, diğerleri üretilmeye devam eder
            log.error("%s için rapor üretilemedi: %s", donem.aralik_metni, hata)

    #Bitiş özeti 
    sure = time.perf_counter() - baslangic
    log.info("Bitti: %d rapor %.1f saniyede üretildi.", len(uretilen), sure)
    for yol in uretilen:
        print(f"  → {yol}")


    return 0 if uretilen else 1



if __name__ == "__main__":
    sys.exit(main())
