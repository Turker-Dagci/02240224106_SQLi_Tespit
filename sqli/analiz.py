"""Kaydedilmiş modelle sorgu değerlendirme, şüpheli unsurlar ve tehlike seviyesi.

Sorgu yalnızca metin olarak incelenir; hiçbir yerde SQL olarak çalıştırılmaz.
"""
import re
from pathlib import Path

import joblib
import numpy as np

MODEL_YOLU = Path(__file__).resolve().parent.parent / "model" / "en_iyi_model.joblib"
ESIK = 0.5
# Etkisi tek tek ölçülen en fazla parça sayısı; uzun metinlerde süreyi sınırlar.
EN_COK_PARCA = 120

SEVIYELER = ["Yok", "Düşük", "Orta", "Yüksek", "Kritik"]

KACIS = "Tırnaktan kaçış"
# (ad, açıklama, saldırı doğrulanırsa seviye, kalıp)
# Tekrar sayıları bilerek sınırlı: sınırsız iç içe tekrar, uzun bir girdide aramayı kilitler (ReDoS).
_KALIPLAR = [
    ("Yıkıcı komut", "Başka bir komutun ardına eklenmiş, veri silen ya da değiştiren SQL komutu.", "Kritik",
     r";\s*(?:drop|delete|truncate|alter|update|insert|create|grant|shutdown)\b[^;]*"),
    ("Sistem komutu veya dosya erişimi", "Sunucuda komut çalıştırma ya da dosya okuma/yazma denemesi.", "Kritik",
     r"\bxp_\w+|\bload_file\s*\(|\binto\s+(?:out|dump)file\b|\butl_http\b|\butl_file\b"),
    ("UNION SELECT", "Asıl sorgunun sonucuna başka tablodan veri ekler.", "Yüksek",
     r"\bunion\b(?:[\s(]|/\*[^*]{0,99}\*/){1,40}(?:(?:all|distinct)\b(?:[\s(]|/\*[^*]{0,99}\*/){1,40})?select\b"),
    ("Sistem tablosu", "Veritabanının yapısını ya da kullanıcılarını okuma denemesi.", "Yüksek",
     r"\binformation_schema\b(?:\.\w+)?|\bsys(?:databases|objects|columns|users)\b|\bmysql\.\w+|"
     r"\ball_users\b|\bpg_catalog\b|\bsqlite_master\b|@@version\b"),
    ("Hata tabanlı işlev", "Veriyi hata mesajının içinden sızdırmak için kullanılır.", "Yüksek",
     r"\b(?:extractvalue|updatexml|ctxsys\.\w+|utl_inaddr\.\w+)"),
    ("Arka arkaya komut", "Noktalı virgülden sonra ikinci bir komut başlatılıyor.", "Yüksek",
     r";\s*(?:select|exec|execute|declare|waitfor|begin|if)\b"),
    ("Zaman gecikmesi", "Veritabanını bekletip yanıt süresinden bilgi çıkarır (kör SQLi).", "Yüksek",
     r"\b(?:sleep|pg_sleep|benchmark|dbms_lock\.sleep|dbms_pipe\.receive_message)\s*\(|\bwaitfor\s+delay\b"),
    ("Her zaman doğru koşul", "Koşulu geçersiz kılıp bütün kayıtları döndürür ya da girişi atlatır.", "Yüksek",
     r"\b(?:or|and)\b(?:[\s(]|/\*[^*]{0,99}\*/){0,40}(['\"]?)(\w+)\1\s*(?:=|like)\s*\1\2\b['\"]?|(?:\|\||&&)\s*(\d+)\s*=\s*\3\b"),
    (KACIS, "Metin alanını kapatıp sorgunun yapısına geçer.", "Orta",
     r"(?:^|(?<=[\w%)]))['\"][\s)]{0,20}(?:\bor\b|\band\b|\bunion\b|\|\||&&|;|--|#|/\*)"),
    ("Yorum işareti", "Sorgunun geri kalanını devre dışı bırakır.", "Orta", r"--\s*(?=$|\W|\w)|#\s*$|/\*[^*]{0,999}\*/"),
    ("Kodlanmış değer", "Metni süzgeçlerden gizlemek için karakter kodu ya da onaltılık yazım.", "Orta",
     r"\bcha?r\s*\(\s*\d+\s*\)|\b0x[0-9a-f]{4,}"),
]
KALIPLAR = [(ad, acik, sev, re.compile(k, re.I | re.S)) for ad, acik, sev, k in _KALIPLAR]
# Tek başına saldırı kararı verdiren kalıplar: model eğitim verisinde az örneği olan bilinen saldırıları kaçırabiliyor.
GUCLU_KALIPLAR = {"Yıkıcı komut", "Sistem komutu veya dosya erişimi", "UNION SELECT", "Zaman gecikmesi",
                  "Her zaman doğru koşul"}
# Baştan sona yazılmış bir SELECT sorgusunda UNION olağandır; orada tek başına saldırı saydırmaz.
_TAM_SORGU = re.compile(r"[\s(]*(?:select|with)\b", re.I)
_PARCA = re.compile(r"\w+|--|/\*|\*/|\|\||[^\w\s]")


class Analizci:
    def __init__(self, yol=MODEL_YOLU):
        self.model = joblib.load(yol)

    def olasilik(self, metin):
        """Modelin verdiği saldırı olasılığı."""
        return float(self.model.predict_proba([metin])[0, 1])

    def _etkiler(self, metin, olasilik):
        """Her parçayı metinden çıkarıp saldırı olasılığındaki değişimi ölçer.

        Fark log-olasılık oranı üzerinden alınır; olasılık 1'e yapışmışken de
        parçaların etkisi böylece görünür kalır.
        """
        parcalar = list(_PARCA.finditer(metin))[:EN_COK_PARCA]
        if len(parcalar) < 2:
            return []
        eksik = [metin[:p.start()] + " " + metin[p.end():] for p in parcalar]
        p = np.clip(np.append(self.model.predict_proba(eksik)[:, 1], olasilik), 1e-6, 1 - 1e-6)
        skor = np.log(p / (1 - p))
        fark = skor[-1] - skor[:-1]
        en_buyuk = fark.max()
        if en_buyuk <= 0:
            return []
        return [
            {"bas": p.start(), "son": p.end(), "parca": p.group(), "etki": round(float(f / en_buyuk), 3)}
            for p, f in zip(parcalar, fark) if f >= 0.15 * en_buyuk
        ]

    @staticmethod
    def unsurlar(metin):
        """Metinde geçen bilinen SQLi kalıpları."""
        sonuc = []
        for ad, aciklama, seviye, kalip in KALIPLAR:
            eslesmeler = kalip.finditer(metin)
            if ad == KACIS:
                # Önünde tek sayıda tırnak varsa bu tırnak açık bir metni kapatıyordur (a='x' AND ...).
                eslesmeler = (m for m in eslesmeler if len(re.findall("['\"]", metin[:m.start()])) % 2 == 0)
            bulunan = list(dict.fromkeys(m.group().strip() for m in eslesmeler))
            if bulunan:
                sonuc.append({"ad": ad, "aciklama": aciklama, "seviye": seviye, "bulunan": bulunan[:5]})
        return sonuc

    @staticmethod
    def guclu_kaliplar(metin, unsurlar):
        """Bulunan unsurlardan, model normal dese de saldırı kararı verdirenlerin adları."""
        tam_sorgu = _TAM_SORGU.match(metin)
        return [u["ad"] for u in unsurlar
                if u["ad"] in GUCLU_KALIPLAR and not (tam_sorgu and u["ad"] == "UNION SELECT")]

    def karar(self, metin):
        """Model ya da güçlü bir kalıp saldırı diyorsa karar saldırıdır; kararı kimin verdiği ayrıca döner."""
        olasilik = self.olasilik(metin)
        unsurlar = self.unsurlar(metin)
        guclu = self.guclu_kaliplar(metin, unsurlar)
        model = olasilik >= ESIK
        kaynak = "model ve kural" if model and guclu else "kural" if guclu else "model"
        return {"saldiri": model or bool(guclu), "karar_kaynagi": kaynak, "guclu_kaliplar": guclu,
                "olasilik": olasilik, "unsurlar": unsurlar}

    def analiz_et(self, metin):
        k = self.karar(metin)
        saldiri, olasilik, unsurlar = k["saldiri"], k["olasilik"], k["unsurlar"]
        return {
            "saldiri": saldiri,
            "karar_kaynagi": k["karar_kaynagi"],
            "guclu_kaliplar": k["guclu_kaliplar"],
            # Modelin verilen karara güveni; kararı yalnızca kural verdiyse 0,5'in altında kalır.
            "guven": round(olasilik if saldiri else 1 - olasilik, 4),
            "saldiri_olasiligi": round(olasilik, 4),
            "tehlike": self._tehlike(saldiri, unsurlar),
            "unsurlar": unsurlar,
            "etkili_parcalar": self._etkiler(metin, olasilik) if olasilik >= ESIK else [],
        }

    @staticmethod
    def _tehlike(saldiri, unsurlar):
        """Seviye, bulunan en ağır unsura göre belirlenir.

        Karar "normal" olsa da yüksek ya da kritik bir unsur varsa seviye Orta olur: karar
        verdirmeyen kalıplar da gözden kaçmasın.
        """
        en_agir = max((u["seviye"] for u in unsurlar), key=SEVIYELER.index, default=None)
        if saldiri:
            return en_agir or "Düşük"
        return {None: "Yok", "Orta": "Düşük"}.get(en_agir, "Orta")
