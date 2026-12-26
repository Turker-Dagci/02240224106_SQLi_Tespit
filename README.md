# Makine Öğrenmesiyle SQL Injection Tespiti

Bir metnin SQL Injection saldırısı içerip içermediğini makine öğrenmesiyle tahmin eden web uygulaması.
Dört algoritma karşılaştırıldı; en iyisi FastAPI servisi ve dört ekranlı web arayüzüyle sunuluyor.
Kararı model verir; modelin kaçırabildiği bilinen saldırı kalıpları (ör. `1; DROP TABLE users`) kurallarla tamamlanır.
Girilen metin yalnızca incelenir, hiçbir veritabanında çalıştırılmaz. Uygulama yalnızca `localhost` üzerinde çalışır.

| Ekran | Ne yapar |
|---|---|
| Girdi Analiz | Yazarken anlık kontrol ve görsel uyarı, tam analizi başlatma |
| Analiz Sonuç | Karar ve onu kimin verdiği, güven, tehlike seviyesi, şüpheli unsurlar |
| Model Performans Paneli | Dört modelin tablo ve grafikle karşılaştırması, seçilme nedeni |
| Analiz Geçmişi | Arama, sonuç türüne göre filtre, geçmişi temizleme |

## Kurulum (Windows, Python 3.13)

Komutları proje klasöründe, PowerShell'de çalıştırın.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Çalıştırma

```powershell
.\.venv\Scripts\python.exe -m arkauc.main
```

Terminalde `Uvicorn running on http://127.0.0.1:8000` yazınca bu adresi tarayıcıda açın. Kurulumdan sonraki ilk açılış bir dakikaya yakın sürebilir, sonrakiler birkaç saniyedir. Durdurmak için `Ctrl+C`.
Eğitilmiş model depoda olduğu için uygulamayı açmak için veri setini indirmek ya da eğitim yapmak gerekmez.

## Analizi ve eğitimi yeniden çalıştırma (isteğe bağlı)

```powershell
.\.venv\Scripts\python.exe veri\indir.py
.\.venv\Scripts\python.exe -m nbconvert --to notebook --execute --inplace notebooks\01_veri_analizi.ipynb
.\.venv\Scripts\python.exe -m nbconvert --to notebook --execute --inplace notebooks\02_model_gelistirme.ipynb
```

İkinci notebook modeli ve metrikleri `model/` klasörüne yazar; yeni modeli kullanmak için uygulamayı yeniden başlatın.

## Testler (isteğe bağlı)

Testler ayrı bir portta geçici bir sunucu açar, uygulamanın geçmişine dokunmaz. Arayüz testi için Microsoft Edge gerekir.

```powershell
.\.venv\Scripts\python.exe -m pip install -r testler\requirements.txt
.\.venv\Scripts\python.exe testler\api_testi.py
.\.venv\Scripts\python.exe testler\arayuz_testi.py
.\.venv\Scripts\python.exe testler\kalip_testi.py
```

Son çalıştırmanın çıktıları `testler/ciktilar/` klasöründedir.

## Uç noktalar

| Yöntem | Adres | Görevi |
|---|---|---|
| POST | `/api/analiz` | Tam analiz; gövde `{"sorgu": "..."}`, sonuç geçmişe yazılır |
| POST | `/api/hizli-kontrol` | Yazarken kullanılan hafif kontrol, geçmişe yazılmaz |
| GET | `/api/gecmis` | Geçmişi listeler |
| DELETE | `/api/gecmis` | Geçmişi temizler |
| GET | `/api/modeller` | Karşılaştırılan modellerin metrikleri |

## Klasörler

- `notebooks/`: veri analizi ve model geliştirme
- `sqli/`: ön işleme, veri temizleme ve analiz kodu (notebook'lar ve servis aynı kodu kullanır)
- `arkauc/`: FastAPI servisi
- `arayuz/`: HTML, CSS ve JavaScript arayüzü
- `model/`: kaydedilmiş en iyi model ve metrikler
- `veri/indir.py`: veri setini Kaggle'dan indirir ve özetini doğrular
- `testler/`: API, arayüz ve kalıp testleri; `testler/ciktilar/` gerçek test çıktıları
- `rapor/gorseller/`: grafikler ve ekran görüntüleri
- `02240224106_SQLi_Tespit_Rapor.pdf`: proje raporu

## Veri seti

Shah, S. S. H. (2021). *sql injection dataset* (sürüm 5). Kaggle.
<https://www.kaggle.com/datasets/syedsaqlainhussain/sql-injection-dataset>

Kaggle sayfasında lisans "Unknown" olarak geçtiği için veri dosyaları depoya eklenmedi.
