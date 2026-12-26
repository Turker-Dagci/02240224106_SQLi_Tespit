"""Bütün uç noktaları çalışan servis üzerinde dener. Çalıştırma: python testler/api_testi.py"""
import json
import sys
import time
import urllib.error
import urllib.request

from sunucu import test_sunucusu

sys.stdout.reconfigure(encoding="utf-8")

# (metin, saldırı mı, kararı veren, tehlike)
KARARLAR = [
    ("1; DROP TABLE users", True, "kural", "Kritik"),
    ("1 UNION SELECT kullanici, parola FROM uyeler", True, "kural", "Yüksek"),
    ("SELECT * FROM users WHERE id = 1 OR 1=1", True, "kural", "Yüksek"),
    ("' OR '1'='1", True, "model ve kural", "Yüksek"),
    ("admin'--", True, "model", "Orta"),
    ("SELECT ad FROM a UNION SELECT ad FROM b", False, "model", "Orta"),
    ("SELECT * FROM users WHERE id = 5", False, "model", "Yok"),
    ("O'Brien", False, "model", "Yok"),
    ("siyah and beyaz", False, "model", "Yok"),
]


def istek(yontem, uc, govde=None):
    veri = None if govde is None else json.dumps(govde).encode()
    r = urllib.request.Request(ADRES + "api/" + uc, veri, {"Content-Type": "application/json"}, method=yontem)
    try:
        with urllib.request.urlopen(r) as yanit:
            icerik = yanit.read()
            return yanit.status, json.loads(icerik) if icerik else None
    except urllib.error.HTTPError as hata:
        return hata.code, None


def kontrol(ad, kosul, ayrinti=""):
    print("GEÇTİ" if kosul else "KALDI", "|", ad, "|", ayrinti)
    assert kosul, ad


def yanit_suresi(uc):
    sureler = []
    for _ in range(100):
        bas = time.perf_counter()
        istek("POST", uc, {"sorgu": "1' union select null,user from dual --"})
        sureler.append(1000 * (time.perf_counter() - bas))
    return sorted(sureler)[50]


with test_sunucusu() as ADRES:
    kontrol("Geçmiş başta boş", istek("GET", "gecmis") == (200, []))

    kod, a = istek("POST", "analiz", {"sorgu": "' OR 1=1 --"})
    kontrol("Tam analiz: saldırı", kod == 200 and a["saldiri"] and a["guven"] > 0.9 and a["tehlike"] == "Yüksek"
            and a["unsurlar"], f"güven {a['guven']}, tehlike {a['tehlike']}, {[u['ad'] for u in a['unsurlar']]}")
    normal = "ali\u2028veli\nsatır 2"
    kod, b = istek("POST", "analiz", {"sorgu": normal})
    kontrol("Tam analiz: normal metin", not b["saldiri"] and b["tehlike"] == "Yok", f"güven {b['guven']}")

    kod, h = istek("POST", "hizli-kontrol", {"sorgu": "admin'--"})
    kontrol("Hızlı kontrol", h["supheli"] and "etkili_parcalar" not in h, h)
    kod, h = istek("POST", "hizli-kontrol", {"sorgu": "1; DROP TABLE users"})
    kontrol("Hızlı kontrol: modelin kaçırdığını kural yakalıyor",
            h["supheli"] and h["karar_kaynagi"] == "kural" and h["saldiri_olasiligi"] < 0.5, h)
    gecmis = [k["sorgu"] for k in istek("GET", "gecmis")[1]]
    kontrol("Hızlı kontrol geçmişe yazılmıyor, en yeni kayıt başta", gecmis == [normal, "' OR 1=1 --"], gecmis)

    kodlar = [istek("POST", "analiz", g)[0] for g in ({"sorgu": ""}, {"sorgu": "   "}, {}, {"sorgu": "a" * 5001})]
    kontrol("Boş, boşluk, eksik ve 5.001 karakterlik girdi reddediliyor", kodlar == [422] * 4, kodlar)

    for metin, saldiri, kaynak, tehlike in KARARLAR:
        c = istek("POST", "analiz", {"sorgu": metin})[1]
        kontrol("Karar ve kaynağı", (c["saldiri"], c["karar_kaynagi"], c["tehlike"]) == (saldiri, kaynak, tehlike),
                f"{metin} -> {'saldırı' if c['saldiri'] else 'normal'}, {c['karar_kaynagi']}, "
                f"olasılık {c['saldiri_olasiligi']}, tehlike {c['tehlike']}")

    kod, m = istek("GET", "modeller")
    kontrol("Model metrikleri", len(m["modeller"]) == 4, [(x["model"], round(x["f1"], 4)) for x in m["modeller"]])
    kontrol("Geçmişi temizleme", istek("DELETE", "gecmis") == (204, None) and istek("GET", "gecmis") == (200, []))

    print(f"Ortanca yanıt süresi (100 istek): hızlı kontrol {yanit_suresi('hizli-kontrol'):.1f} ms, "
          f"tam analiz {yanit_suresi('analiz'):.1f} ms")
print("API TESTİ TAMAM")
