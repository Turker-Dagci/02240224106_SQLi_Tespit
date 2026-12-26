"""Veri setini okuma, bozuk satırları onarma, temizleme."""
import csv
import html
import re
from pathlib import Path

import pandas as pd

from sqli.on_isleme import model_metni

KOK = Path(__file__).resolve().parent.parent
HAM_KLASOR = KOK / "veri" / "ham"
DOSYALAR = {"SQLiV3.csv": "utf-8", "sqli.csv": "utf-16"}
HEP_DOGRU = re.compile(r"\bor\s+(?P<n>\d+)\s*=\s*(?P=n)\b", re.I)


def ham_oku(dosya):
    """CSV'yi satır satır, hiçbir düzeltme yapmadan dört sütunla okur."""
    with open(HAM_KLASOR / dosya, encoding=DOSYALAR[dosya], newline="") as f:
        satirlar = list(csv.reader(f))[1:]
    satirlar = [(s + [""] * 4)[:4] for s in satirlar]
    return pd.DataFrame(satirlar, columns=["metin", "etiket", "ek1", "ek2"])


def etiket_onar(ham):
    """Metindeki virgül yüzünden sağa kaymış etiketleri yerine alır.

    Etiket, satırın 0 ya da 1 olan son dolu hücresidir; ondan önceki dolu
    hücreler metnin parçasıdır. Etiketi bulunamayan satırlar atılır.
    """
    kayitlar = []
    for satir in ham[["metin", "etiket", "ek1", "ek2"]].itertuples(index=False):
        hucreler = list(satir)
        while hucreler and hucreler[-1].strip() == "":
            hucreler.pop()
        if len(hucreler) < 2 or hucreler[-1].strip() not in ("0", "1"):
            continue
        metin = ",".join(h for h in hucreler[:-1] if h.strip())
        kayitlar.append((metin, int(hucreler[-1]), satir[1] not in ("0", "1")))
    return pd.DataFrame(kayitlar, columns=["metin", "etiket", "onarildi"])


def temizle(veri):
    """Hatalı ve yinelenen kayıtları atar; adım adım sayım döndürür.

    Yineleme ham metne göre değil, modelin gördüğü biçime (`girdi`) göre aranır:
    yalnızca sayıları ya da tablo adları farklı iki kayıt modele aynı girdi olarak
    gider, ayrı kayıt sayılamaz. Böylece bir girdi hem eğitime hem teste düşemez.
    Birleşen kayıt sayısı `adet` sütununda tutulur ve eğitimde ağırlık olur.
    """
    adimlar = [("Etiketi okunabilen kayıt", len(veri))]
    v = veri.copy()
    v["girdi"] = v["metin"].map(html.unescape).map(model_metni)

    v = v[(v["girdi"] != "") & (v["girdi"] != "#name?")]
    adimlar.append(("Boş ve #NAME? kayıtları atılınca", len(v)))

    v = v[~((v["etiket"] == 1) & v["girdi"].str.fullmatch(r"\w+|@"))]
    adimlar.append(("Saldırı etiketli tek sözcükler atılınca", len(v)))

    v = v[~((v["etiket"] == 0) & v["metin"].map(lambda s: bool(HEP_DOGRU.search(s))))]
    adimlar.append(("Normal etiketli OR 1=1 kayıtları atılınca", len(v)))

    v = v[v.groupby("girdi")["etiket"].transform("nunique") == 1]
    adimlar.append(("İki etiketi birden taşıyanlar atılınca", len(v)))

    v["adet"] = v.groupby("girdi")["girdi"].transform("size")
    v = v.drop_duplicates("girdi")
    adimlar.append(("Modele aynı girdiyi verenler birleşince", len(v)))
    return v.reset_index(drop=True), adimlar


def tum_veri():
    """İki dosyayı etiketleri onarılmış olarak birleştirir."""
    return pd.concat(
        [etiket_onar(ham_oku(d)).assign(kaynak=d) for d in DOSYALAR], ignore_index=True
    )
