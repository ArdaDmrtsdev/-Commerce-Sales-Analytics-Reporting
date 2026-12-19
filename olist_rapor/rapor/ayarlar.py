
#  PROJEDEKİ YERİ
#    main.py en başta çağırır; dönen "Ayarlar" nesnesi tüm modüllere iletilir.
#  NEDEN TAM YOL?
#    Program Görev Zamanlayıcı ya da cron ile başka bir klasörden başlatılabilir.
#    Tüm yollar bu dosyanın konumuna göre hesaplandığı için dosyalar yine doğru
#    yerde aranır ve PDF'ler yine program klasöründeki raporlar/'a kaydedilir.

from dataclasses import dataclass    # Ayarları düzenli bir nesnede tutmak için
from pathlib import Path             # Dosya/klasör yollarıyla işletim sisteminden bağımsız çalışmak için

import yaml                         # config.yaml dosyasını okumak için (pyyaml kütüphanesi)

# Örnek: C:\Users\ad\olist_rapor\rapor\ayarlar.py  →  C:\Users\ad\olist_rapor
PROGRAM_KLASORU = Path(__file__).resolve().parent.parent

@dataclass
class Ayarlar:
    ham: dict                  # config.yaml'ın tamamı (sözlük olarak)
    veri_klasoru: Path         # CSV dosyalarının klasörü
    rapor_klasoru: Path        # PDF'lerin kaydedileceği klasör
    grafik_klasoru: Path       # PNG grafiklerin klasörü
    log_klasoru: Path          # Log dosyasının klasörü

  
    def rapor(self, anahtar):
        return self.ham["rapor"][anahtar]


    def uyari(self, anahtar):
        return self.ham["uyarilar"][anahtar]

    @property
    def eposta(self):
        return self.ham.get("eposta", {})


def ayarlari_yukle(dosya="config.yaml") -> Ayarlar:
    # 1) config.yaml'ı oku. safe_load: dosyadaki metni güvenli şekilde sözlüğe çevirir
    #    (dosyaya zararlı kod yazılmış olsa bile çalıştırmaz).
    yol = PROGRAM_KLASORU / dosya
    with open(yol, encoding="utf-8") as f:
        ham = yaml.safe_load(f)

    # 2) Klasör adlarını program klasörüyle birleştirip tam yol yap
    #    Path nesnelerinde "/" işareti yolları birleştirir: klasor / "veri"
    k = ham["klasorler"]
    ayarlar = Ayarlar(
        ham=ham,
        veri_klasoru=PROGRAM_KLASORU / k["veri"],
        rapor_klasoru=PROGRAM_KLASORU / k["raporlar"],
        grafik_klasoru=PROGRAM_KLASORU / k["grafikler"],
        log_klasoru=PROGRAM_KLASORU / k["loglar"],
    )

    # 3) Çıktı klasörleri yoksa oluştur
    #    parents=True : üst klasörler de yoksa onları da oluştur
    #    exist_ok=True: klasör zaten varsa hata verme
    for klasor in (ayarlar.rapor_klasoru, ayarlar.grafik_klasoru, ayarlar.log_klasoru):
        klasor.mkdir(parents=True, exist_ok=True)
    return ayarlar
