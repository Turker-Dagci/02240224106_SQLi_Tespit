"""Şüpheli unsur kalıplarının en kötü durumdaki girdilerde de hızlı kaldığını ölçer.

Çalıştırma: python testler/kalip_testi.py
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sqli.analiz import KALIPLAR, Analizci  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
SINIR_SN = 0.1
# Kabul edilen en uzun girdi (5.000 karakter) civarında, geri izlemeyi zorlayan metinler.
GIRDILER = [
    ";" * 5000, " " * 4999 + "x", "/*" * 2500, "union " + " " * 4900 + "x", "union" + "(" * 4900,
    "union" + "/**/" * 1200, "union" + " (" * 2400, "'" + " )" * 2490, "or (" * 1250, "or " + "(" * 4900,
    "or " + "a" * 4900, "or a" * 1200, "'" * 5000, "/*" + "a" * 4900, ";drop" * 1000, "char(" * 1000,
    "char(" + " " * 4900, "--" * 2500, "waitfor" + " " * 4900, "#" + " " * 4900, "0x" * 2500, ";" + " " * 4900,
]
en_yavas = 0
for ad, _, _, kalip in KALIPLAR:
    sureler = []
    for girdi in GIRDILER:
        bas = time.perf_counter()
        list(kalip.finditer(girdi))
        sureler.append(time.perf_counter() - bas)
    en_yavas = max(en_yavas, *sureler)
    print(f"{1000 * max(sureler):7.2f} ms | {ad}")
sureler = []
for girdi in GIRDILER + ["select" * 800, "(" * 5000, " (" * 2500]:
    unsurlar = Analizci.unsurlar(girdi)
    bas = time.perf_counter()
    Analizci.guclu_kaliplar(girdi, unsurlar)
    sureler.append(time.perf_counter() - bas)
en_yavas = max(en_yavas, *sureler)
print(f"{1000 * max(sureler):7.2f} ms | Karar kuralı")
print(f"{len(KALIPLAR)} kalıp x {len(GIRDILER)} girdi, en yavaş {1000 * en_yavas:.2f} ms")
assert en_yavas < SINIR_SN
print("KALIP TESTİ TAMAM")
