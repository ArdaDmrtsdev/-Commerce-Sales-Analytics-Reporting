# ==============================================================================
#  DOSYA : rapor/eposta.py
#  GÖREV : Hazırlanan PDF raporunu e-postaya ekleyip gönderir (isteğe bağlı).
# ------------------------------------------------------------------------------
#  BU DOSYADA YAPILAN İŞLEMLER
#    1. E-posta şifresini ortam değişkeninden okur (koda yazılmaz)
#    2. Konu, gönderen, alıcılar ve kısa metinle bir e-posta hazırlar
#    3. PDF'i e-postaya ek olarak koyar
#    4. SMTP sunucusuna şifreli (TLS) bağlanıp e-postayı gönderir
#    5. Hata olursa programı durdurmaz; hatayı log dosyasına yazar
#
#  PROJEDEKİ YERİ
#    main.py çağırır; yalnızca "--mail" yazıldıysa ya da config.yaml'da
#    eposta → aktif: true ise çalışır. Ayarlar config.yaml'ın "eposta" bölümündendir.
#
#  GÜVENLİK: Şifre koda ya da config.yaml'a YAZILMAZ.
#  "RAPOR_MAIL_SIFRE" adlı ortam değişkeninden okunur:
#      Windows (PowerShell):  setx RAPOR_MAIL_SIFRE "uygulama-sifreniz"
#      Mac / Linux:           export RAPOR_MAIL_SIFRE="uygulama-sifreniz"
#  Gmail kullanıyorsanız normal şifreniz değil, Google hesabınızdan
#  oluşturacağınız "Uygulama şifresi" gerekir.
# ==============================================================================

import logging
import os                                 # Ortam değişkenini okumak için
import smtplib                            # E-posta sunucusuyla konuşmak için (Python'da hazır gelir)
from email.message import EmailMessage    # E-posta mesajını (konu, metin, ek) hazırlamak için
from pathlib import Path

log = logging.getLogger(__name__)


def rapor_gonder(pdf_yolu: Path, konu: str, metin: str, ayar: dict) -> bool:
    # ---- 1) Şifreyi ortam değişkeninden al ----------------------------------------
    sifre = os.environ.get("RAPOR_MAIL_SIFRE")
    if not sifre:
        log.error("RAPOR_MAIL_SIFRE ortam değişkeni tanımlı değil; e-posta gönderilmedi.")
        return False

    # ---- 2) Mesajı hazırla ----------------------------------------------------------
    mesaj = EmailMessage()
    mesaj["Subject"] = konu                         # Konu satırı
    mesaj["From"] = ayar["gonderen"]
    mesaj["To"] = ", ".join(ayar["alicilar"])       # Birden fazla alıcı virgülle ayrılır
    mesaj.set_content(metin)                        # E-postanın gövde metni

    # ---- 3) PDF'i ek olarak koy -------------------------------------------------------
    # read_bytes: dosyayı ham bayt olarak okur; maintype/subtype: dosya türü (application/pdf)
    mesaj.add_attachment(pdf_yolu.read_bytes(), maintype="application",
                         subtype="pdf", filename=pdf_yolu.name)

    # ---- 4) Sunucuya bağlan ve gönder ------------------------------------------------------
    try:
        # with: blok bitince bağlantı kendiliğinden kapanır
        with smtplib.SMTP(ayar["smtp_sunucu"], ayar["smtp_port"], timeout=30) as sunucu:
            sunucu.starttls()                           # Bağlantıyı şifrele
            sunucu.login(ayar["gonderen"], sifre)       # Oturum aç
            sunucu.send_message(mesaj)                  # Gönder
        log.info("Rapor e-posta ile gönderildi: %s", ", ".join(ayar["alicilar"]))
        return True
    except (smtplib.SMTPException, OSError):
        # Yanlış şifre, internet yok, sunucu kapalı... Program durmaz; hata log'a yazılır.
        # (PDF zaten raporlar/ klasörüne kaydedilmiş olduğu için rapor kaybolmaz.)
        log.exception("E-posta gönderilemedi")
        return False
