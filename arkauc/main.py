"""SQLi tespit servisi. Başlatma: python -m arkauc.main"""
import json
import time
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Annotated

import uvicorn
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StringConstraints

from arkauc.gecmis import Gecmis
from sqli.analiz import Analizci

KOK = Path(__file__).resolve().parent.parent
GECMIS_YOLU = KOK / "veri" / "gecmis.jsonl"


@asynccontextmanager
async def yasam_dongusu(app):
    app.state.analizci = Analizci()
    app.state.gecmis = Gecmis(GECMIS_YOLU)
    app.state.metrikler = json.loads((KOK / "model" / "metrikler.json").read_text(encoding="utf-8"))
    yield


app = FastAPI(title="SQLi Tespit", lifespan=yasam_dongusu)


class Girdi(BaseModel):
    sorgu: Annotated[str, StringConstraints(max_length=5000, pattern=r"\S")]


@app.post("/api/analiz")
def tam_analiz(girdi: Girdi, istek: Request):
    """Tam analiz: karar, güven, tehlike seviyesi ve şüpheli unsurlar. Geçmişe yazılır."""
    sonuc = {
        "zaman": datetime.now().isoformat(timespec="seconds"),
        "sorgu": girdi.sorgu,
        **istek.app.state.analizci.analiz_et(girdi.sorgu),
    }
    istek.app.state.gecmis.ekle({k: sonuc[k] for k in ("zaman", "sorgu", "saldiri", "karar_kaynagi", "guven", "tehlike")})
    return sonuc


@app.post("/api/hizli-kontrol")
def hizli_kontrol(girdi: Girdi, istek: Request):
    """Yazarken kullanılan hafif kontrol: karar, model olasılığı ve bulunan kalıpların adları.

    Parça parça etki ölçümü yapılmaz, sonuç geçmişe yazılmaz.
    """
    bas = time.perf_counter()
    analizci = istek.app.state.analizci
    k = analizci.karar(girdi.sorgu)
    return {
        "supheli": k["saldiri"],
        "karar_kaynagi": k["karar_kaynagi"],
        "guclu_kaliplar": k["guclu_kaliplar"],
        "saldiri_olasiligi": round(k["olasilik"], 4),
        "unsurlar": [u["ad"] for u in k["unsurlar"]],
        "sure_ms": round(1000 * (time.perf_counter() - bas), 2),
    }


@app.get("/api/gecmis")
def gecmisi_listele(istek: Request):
    return istek.app.state.gecmis.listele()


@app.delete("/api/gecmis", status_code=204)
def gecmisi_temizle(istek: Request):
    istek.app.state.gecmis.temizle()


@app.get("/api/modeller")
def model_metrikleri(istek: Request):
    return istek.app.state.metrikler


app.mount("/", StaticFiles(directory=KOK / "arayuz", html=True), name="arayuz")

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
