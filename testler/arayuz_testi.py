"""Dört ekranı Edge tarayıcısında dener ve ekran görüntülerini alır.

Çalıştırma: python testler/arayuz_testi.py [görüntü klasörü]
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

from sunucu import test_sunucusu

sys.stdout.reconfigure(encoding="utf-8")
GORUNTU = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def kontrol(ad, kosul, ayrinti=""):
    print("GEÇTİ" if kosul else "KALDI", "|", ad, "|", ayrinti)
    assert kosul, ad


with test_sunucusu() as adres, sync_playwright() as p:
    tarayici = p.chromium.launch(channel="msedge")
    s = tarayici.new_context(viewport={"width": 1100, "height": 760}, device_scale_factor=2, locale="tr-TR").new_page()
    hatalar = []
    s.on("console", lambda m: hatalar.append(m.text) if m.type == "error" else None)
    s.on("pageerror", lambda e: hatalar.append(str(e)))
    s.on("dialog", lambda d: (hatalar.append("iletişim kutusu: " + d.message), d.dismiss()))

    def ekran(ad):
        s.click(f"nav >> text={ad}")

    def goruntu(ad, tam=True):
        if GORUNTU:
            GORUNTU.mkdir(parents=True, exist_ok=True)
            s.screenshot(path=GORUNTU / f"{ad}.png", full_page=tam)

    def yaz(metin, beklenen):
        ekran("Girdi Analiz")
        s.fill("#sorgu", "")
        s.type("#sorgu", metin, delay=12)
        s.wait_for_function(f"document.getElementById('anlik').dataset.durum === '{beklenen}'", timeout=4000)
        s.wait_for_timeout(900)
        kontrol(f"Yazarken uyarı: {beklenen}", s.get_attribute("#anlik", "data-durum") == beklenen, metin)

    def analiz(metin):
        ekran("Girdi Analiz")
        s.fill("#sorgu", metin)
        s.click("#analiz-et")
        s.wait_for_url("**#sonuc")
        s.wait_for_timeout(150)
        return s.inner_text("#karar").split("\n")[0], s.inner_text("#guven"), s.inner_text("#tehlike")

    # 1. Girdi Analiz
    s.goto(adres)
    kontrol("Boş girdide analiz düğmesi kapalı", s.is_disabled("#analiz-et"))
    yaz("SELECT ad, fiyat FROM urunler WHERE fiyat > 100", "temiz")
    goruntu("10_girdi_temiz", tam=False)
    yaz("SELECT ad FROM a UNION SELECT ad FROM b", "uyari")
    yaz("1; DROP TABLE users", "tehlike")
    kontrol("Kararı kural verince uyarıda kalıbın adı yazıyor",
            "Yıkıcı komut" in s.inner_text("#anlik-metin"), s.inner_text("#anlik-metin"))
    yaz("' UNION SELECT kullanici, parola FROM uyeler --", "tehlike")
    titreme = s.evaluate("getComputedStyle(document.getElementById('anlik')).animationName")
    kontrol("Tehlikede kutu titriyor", titreme == "titre", titreme)
    goruntu("11_girdi_tehlike", tam=False)

    # 2. Analiz Sonuç
    SALDIRI, NORMAL = "SQL Injection saldırısı tespit edildi", "SQL Injection tespit edilmedi"
    ORNEKLER = [
        ("' UNION SELECT kullanici, parola FROM uyeler --", SALDIRI, "Yüksek", "12_sonuc_saldiri"),
        ("1; DROP TABLE users", SALDIRI, "Kritik", "13_sonuc_kural"),  # model kaçırır, kural yakalar
        ("SELECT ad FROM a UNION SELECT ad FROM b", NORMAL, "Orta", None),  # normal sorgu, yalnızca sarı uyarı
        ("Ankara'da hava nasıl?", NORMAL, "Yok", None),
        ("'; EXEC xp_cmdshell('dir'); --", SALDIRI, "Kritik", None),
        ("admin' OR '1'='1' --", SALDIRI, "Yüksek", None),
        ("😀 1' OR 1=1 --", SALDIRI, "Yüksek", None),
        ("<img src=x onerror=alert(1)>", NORMAL, "Yok", None),
    ]
    for metin, karar, tehlike, ad in ORNEKLER:
        sonuc = analiz(metin)
        kontrol("Analiz sonucu", sonuc[0] == karar and sonuc[2] == tehlike, f"{metin} -> {sonuc}")
        if ad:
            goruntu(ad)
        if ad == "13_sonuc_kural":
            kontrol("Kararı kuralın verdiği yazıyor", "bilinen saldırı kalıbı verdi" in s.inner_text("#karar")
                    and "kaçırırdı" in s.inner_text("#guven-not"), s.inner_text("#guven-not"))
    kontrol("Girilen HTML çalışmıyor, metin olarak görünüyor", s.locator("#sorgu-isaretli img").count() == 0)

    # 3. Model Performans Paneli
    ekran("Model Performans Paneli")
    s.wait_for_selector("#grafik svg")
    kontrol("Dört model tabloda, grafik çizildi", s.locator("#model-tablo tbody tr").count() == 4)
    goruntu("14_modeller")

    # 4. Analiz Geçmişi
    ekran("Analiz Geçmişi")
    satir = s.locator("#gecmis-tablo tbody tr")
    s.wait_for_function(f"document.querySelectorAll('#gecmis-tablo tbody tr').length === {len(ORNEKLER)}")
    kontrol("Bütün analizler listede", True, f"{satir.count()} kayıt")
    goruntu("15_gecmis")
    s.fill("#ara", "uyeler")
    kontrol("Arama", satir.count() == 1, "'uyeler' için 1 kayıt")
    s.fill("#ara", "")
    s.select_option("#filtre", "1")
    saldiri = satir.count()
    s.select_option("#filtre", "0")
    normal = satir.count()
    kontrol("Sonuç türüne göre filtre", (saldiri, normal) == (5, 3), f"saldırı {saldiri}, normal {normal}")
    s.fill("#ara", "select")
    kontrol("Arama ve filtre birlikte", satir.count() == 1, "normal kayıtlarda 'select'")
    goruntu("16_gecmis_filtre", tam=False)
    s.fill("#ara", "")
    s.select_option("#filtre", "")
    s.click("#temizle")
    s.wait_for_timeout(200)
    goruntu("17_gecmis_onay", tam=False)
    s.click("text=Vazgeç")
    kontrol("Vazgeçince geçmiş duruyor", satir.count() == len(ORNEKLER))
    s.click("#temizle")
    s.click("text=Tümünü sil")
    s.wait_for_function("document.querySelector('#gecmis-tablo tbody').innerText.includes('Henüz')")
    kontrol("Onaylayınca geçmiş tamamen siliniyor", s.is_disabled("#temizle"))

    # Dar ekran
    s.set_viewport_size({"width": 375, "height": 760})
    for e in ("girdi", "sonuc", "modeller", "gecmis"):
        s.goto(adres + "#" + e)
        s.wait_for_timeout(200)
        kontrol("375 piksel genişlikte taşma yok", s.evaluate("document.documentElement.scrollWidth <= innerWidth"), e)
    kontrol("Tarayıcı konsolunda hata yok", not hatalar, hatalar)
    tarayici.close()
print("ARAYÜZ TESTİ TAMAM")
