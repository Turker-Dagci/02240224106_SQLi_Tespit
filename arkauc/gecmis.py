"""Analiz geçmişi: her satırı bir JSON kaydı olan düz metin dosyası.

Kullanıcı girdisi hiçbir veritabanına değmesin diye SQL tabanlı depo kullanılmaz.
"""
import json
import threading
from pathlib import Path


class Gecmis:
    def __init__(self, yol):
        self.yol = Path(yol)
        self._kilit = threading.Lock()

    def ekle(self, kayit):
        with self._kilit:
            self.yol.parent.mkdir(parents=True, exist_ok=True)
            with open(self.yol, "a", encoding="utf-8") as f:
                f.write(json.dumps(kayit, ensure_ascii=False) + "\n")

    def listele(self):
        """En yeni kayıt başta olacak biçimde tüm geçmiş."""
        with self._kilit:
            if not self.yol.exists():
                return []
            # splitlines() kullanılmaz: metnin içindeki U+2028 gibi karakterleri de satır sonu sayar.
            satirlar = self.yol.read_text(encoding="utf-8").split("\n")
        return [json.loads(s) for s in reversed(satirlar) if s]

    def temizle(self):
        with self._kilit:
            self.yol.unlink(missing_ok=True)
