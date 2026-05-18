import json
from pathlib import Path
from threading import Lock
from typing import Any


class CertificateStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.lock = Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text("{}", encoding="utf-8")

    def _read_data(self) -> dict[str, dict[str, Any]]:
        raw = self.path.read_text(encoding="utf-8-sig").strip()
        if not raw:
            return {}
        return json.loads(raw)

    def all(self) -> dict[str, dict[str, Any]]:
        with self.lock:
            return self._read_data()

    def get(self, certificate_id: str) -> dict[str, Any] | None:
        return self.all().get(certificate_id)

    def save(self, certificate: dict[str, Any]) -> None:
        with self.lock:
            data = self._read_data()
            data[certificate["id"]] = certificate
            self.path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
