"""Testler için geçici sunucu: ayrı port ve geçici geçmiş dosyası kullanır, gerçek geçmişe dokunmaz."""
import socket
import sys
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from arkauc import main  # noqa: E402


@contextmanager
def test_sunucusu():
    with tempfile.TemporaryDirectory() as klasor:
        main.GECMIS_YOLU = Path(klasor) / "gecmis.jsonl"
        soket = socket.socket()
        soket.bind(("127.0.0.1", 0))
        sunucu = uvicorn.Server(uvicorn.Config(main.app, log_level="warning"))
        is_parcacigi = threading.Thread(target=sunucu.run, kwargs={"sockets": [soket]}, daemon=True)
        is_parcacigi.start()
        while not sunucu.started:
            assert is_parcacigi.is_alive(), "sunucu başlamadı"
            time.sleep(0.05)
        try:
            yield f"http://127.0.0.1:{soket.getsockname()[1]}/"
        finally:
            sunucu.should_exit = True
            is_parcacigi.join(10)
