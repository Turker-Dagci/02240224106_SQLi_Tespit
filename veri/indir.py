"""Veri setini Kaggle'ın açık indirme adresinden alır ve özetini (SHA-256) doğrular.

Kaynak: https://www.kaggle.com/datasets/syedsaqlainhussain/sql-injection-dataset (sürüm 5)
Hesap ya da API anahtarı gerekmez. Dosyalar veri/ham/ klasörüne yazılır.
"""
import hashlib
import io
import urllib.request
import zipfile
from pathlib import Path

ADRES = "https://www.kaggle.com/api/v1/datasets/download/syedsaqlainhussain/sql-injection-dataset"
HEDEF = Path(__file__).resolve().parent / "ham"
OZETLER = {
    "SQLiV3.csv": "c48b9e66fc9482817d5f2f42cbe47fa6a8f5a6f5199248cc635eaaa5bf0894ea",
    "sqli.csv": "dc4c9d5dea6a4a7f4258b3cb3e3afacc77f4fd31a530ed1122a644f39b91238f",
    # Yalnızca veri analizinde karşılaştırma için; eğitimde kullanılmaz.
    "sqliv2.csv": "335744e645438127cbf69ba38d4fe96da1959ea0c7ab593a985ad05fbb147820",
}


def indir():
    print("İndiriliyor:", ADRES)
    with urllib.request.urlopen(ADRES, timeout=60) as yanit:
        arsiv = zipfile.ZipFile(io.BytesIO(yanit.read()))
    HEDEF.mkdir(exist_ok=True)
    for ad, beklenen in OZETLER.items():
        icerik = arsiv.read(ad)
        if hashlib.sha256(icerik).hexdigest() != beklenen:
            raise SystemExit(f"{ad}: özet tutmuyor, Kaggle'daki dosya değişmiş olabilir.")
        (HEDEF / ad).write_bytes(icerik)
        print(f"{ad}: {len(icerik):,} bayt, SHA-256 doğrulandı")


if __name__ == "__main__":
    indir()
