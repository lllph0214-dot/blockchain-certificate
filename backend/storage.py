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

    def all(self) -> dict[str, dict[str, Any]]:
        with self.lock:
            return json.loads(self.path.read_text(encoding="utf-8"))

    def get(self, certificate_id: str) -> dict[str, Any] | None:
        return self.all().get(certificate_id)

    def save(self, certificate: dict[str, Any]) -> None:
        with self.lock:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            data[certificate["id"]] = certificate
            self.path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
