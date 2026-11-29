# SOLAR-TR | Aynı Yatırım, Farklı Şehirler

**A data-driven solar energy decision support system for Türkiye.**

S4IF bitirme projesi • Python, Jupyter, Streamlit, Pandas ve Plotly

## Proje hakkında
Türkiye'nin yedi coğrafi bölgesinden seçilen Tekirdağ, İzmir, Antalya, Konya, Trabzon, Erzurum ve Şanlıurfa konumlarında aynı 5 kWp fotovoltaik sistemin üretim potansiyeli karşılaştırılmıştır. PVGIS 5.3 (SARAH-3 / ERA5, 2005–2023) kullanılarak 15°, 30°, 45° ve şehre özel optimum eğim olmak üzere 28 simülasyon ve 336 uzun dönem aylık ortalama kayıt analiz edilmiştir.

## Temel bulgular
| Gösterge | Sonuç |
|---|---:|
| Antalya — yıllık üretim (30°) | 8.264,52 kWh |
| Trabzon — yıllık üretim (30°) | 5.479,67 kWh |
| Antalya'nın Trabzon'a göre üretim avantajı | %50,82 |
| 30°'den optimum eğime geçişte ortalama kazanım | %0,156 |
| Optimum eğim aralığı | 32–34° |
| PVGIS–GSA GHI ortalama mutlak göreli fark | %2,25 |
| PVGIS–GSA Spearman sıralama korelasyonu | 1,00 |
| Veri doğrulama kontrolleri | 60/60 |

## Uygulama
Streamlit arayüzü genel bakış, şehir analizi, panel eğimi, hane tüketim senaryoları, kaynak karşılaştırması ve metodoloji bölümlerini içerir. Aylık 150, 250 ve 400 kWh varsayımsal tüketim profilleri ve özel tüketim girişi karşılaştırılır.

## Kurulum ve çalıştırma
Depoyu klonladıktan sonra:

```bash
git clone https://github.com/KadirGurlu/SOLAR-TR.git
cd SOLAR-TR
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run outputs/dashboard/solar_tr_app.py
```

## Proje yapısı
```text
SOLAR-TR/
├── data/           # Ham ve işlenmiş araştırma verileri
├── notebooks/      # Veri toplama, doğrulama ve analiz
├── outputs/
│   ├── dashboard/  # Streamlit uygulaması
│   ├── figures/    # Bilimsel grafikler
│   └── tables/     # Analiz tabloları
├── requirements.txt
└── README.md
```

## Veri kaynakları ve atıf
- [PVGIS – European Commission Joint Research Centre](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis_en): PVGIS 5.3, SARAH-3 / ERA5. [Kullanım koşulları](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/general-information/usage-conditions-data-protection_en).
- Data/information obtained from the [Global Solar Atlas](https://globalsolaratlas.info/), a free web-based application developed and operated by Solargis s.r.o. on behalf of the World Bank Group, utilizing Solargis data, with funding provided by the Energy Sector Management Assistance Program (ESMAP). [Terms of use](https://globalsolaratlas.info/support/terms-of-use); [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) where applicable. GSA values were transcribed from map outputs; comparison tables and charts are derived analyses.
- [GEPA – T.C. Enerji ve Tabii Kaynaklar Bakanlığı](https://gepa.enerji.gov.tr/): bağlamsal kaynak; şehir bazlı sayısal veriler doğrulanamadığından karşılaştırma dışındadır.

## Sınırlılıklar
Sonuçlar model tahminidir; il geneli ortalaması veya saha ölçümü değildir. Yıllık ve aylık enerji dengeleri gerçek öz tüketim, şebeke alış/satışı, fatura tasarrufu veya yatırım getirisi garantisi olarak yorumlanamaz. Veri kaynaklarının dönemleri ve model varsayımları farklı olabilir. Maliyet, batarya ve saatlik tüketim kapsam dışındadır.

## Durum
Araştırma kodları, 8 Jupyter notebook, veri setleri, 22 bilimsel grafik, sonuç tabloları ve Streamlit uygulaması bu depoda yayımlanmıştır. Uygulamayı yukarıdaki komutla yerel olarak çalıştırabilirsiniz. Henüz herkese açık bir canlı uygulama adresi bulunmamaktadır. Bitirme raporu ve eğitim belgeleri bu depoya dahil edilmemiştir.
