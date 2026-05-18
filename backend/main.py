from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .blockchain import BlockchainClient
from .storage import CertificateStore


app = FastAPI(title="Blockchain Certificate Verification API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

store = CertificateStore(Path(__file__).parent / "data" / "certificates.json")
blockchain = BlockchainClient()


class CertificateCreate(BaseModel):
    student_name: str = Field(min_length=1, max_length=80)
    certificate_name: str = Field(min_length=1, max_length=120)
    issue_date: str = Field(min_length=1, max_length=20)
    issuer: str = Field(min_length=1, max_length=120)


def build_certificate_hash(payload: CertificateCreate) -> str:
    raw = "|".join(
        [
            payload.student_name.strip(),
            payload.certificate_name.strip(),
            payload.issue_date.strip(),
            payload.issuer.strip(),
        ]
    )
    return sha256(raw.encode("utf-8")).hexdigest()


@app.get("/api/health")
def health() -> dict[str, object]:
    chain_status = blockchain.status()
    return {
        "status": "ok",
        "blockchain_mode": chain_status["mode"],
        "blockchain_connected": chain_status["connected"],
    }


@app.get("/api/blockchain/status")
def blockchain_status() -> dict[str, object]:
    return blockchain.status()


@app.post("/api/certificates", status_code=201)
def create_certificate(payload: CertificateCreate) -> dict[str, str]:
    certificate_hash = build_certificate_hash(payload)
    existing = store.all()
    if any(item["certificate_hash"] == certificate_hash for item in existing.values()):
        raise HTTPException(status_code=409, detail="相同證書已存在，不能重複發證")

    certificate_id = "CERT-" + uuid4().hex[:10].upper()
    try:
        tx_hash = blockchain.register_certificate(
            certificate_id=certificate_id,
            certificate_hash=certificate_hash,
            issuer=payload.issuer.strip(),
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"上鏈失敗：{exc}") from exc

    certificate = {
        "id": certificate_id,
        "student_name": payload.student_name.strip(),
        "certificate_name": payload.certificate_name.strip(),
        "issue_date": payload.issue_date.strip(),
        "issuer": payload.issuer.strip(),
        "certificate_hash": certificate_hash,
        "tx_hash": tx_hash,
        "chain_mode": blockchain.status()["mode"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    store.save(certificate)

    return {
        "id": certificate_id,
        "certificate_hash": certificate_hash,
        "tx_hash": tx_hash,
        "chain_mode": certificate["chain_mode"],
        "message": "證書已註冊",
    }


@app.get("/api/certificates/{certificate_id}")
def get_certificate(certificate_id: str) -> dict[str, str]:
    certificate = store.get(certificate_id.upper())
    if not certificate:
        raise HTTPException(status_code=404, detail="找不到證書")
    return certificate


@app.get("/api/verify/{certificate_id}")
def verify_certificate(certificate_id: str) -> dict[str, object]:
    clean_id = certificate_id.upper()
    certificate = store.get(clean_id)
    chain_certificate = blockchain.verify_certificate(clean_id)

    if chain_certificate and chain_certificate.exists:
        if not certificate:
            return {
                "valid": True,
                "id": clean_id,
                "certificate_hash": chain_certificate.certificate_hash,
                "issuer": chain_certificate.issuer,
                "chain_mode": "sepolia",
                "message": "有效：證書存在於 Sepolia 區塊鏈",
            }

        same_hash = certificate["certificate_hash"] == chain_certificate.certificate_hash
        return {
            "valid": same_hash,
            "id": certificate["id"],
            "student_name": certificate["student_name"],
            "certificate_name": certificate["certificate_name"],
            "issue_date": certificate["issue_date"],
            "issuer": certificate["issuer"],
            "certificate_hash": certificate["certificate_hash"],
            "tx_hash": certificate["tx_hash"],
            "chain_mode": "sepolia",
            "message": "有效：證書 Hash 已登錄 Sepolia" if same_hash else "無效：本地 Hash 與鏈上 Hash 不一致",
        }

    if not certificate:
        return {
            "valid": False,
            "id": clean_id,
            "chain_mode": blockchain.status()["mode"],
            "message": "無效：查無此證書，可能是假證書或尚未上鏈",
        }

    return {
        "valid": True,
        "id": certificate["id"],
        "student_name": certificate["student_name"],
        "certificate_name": certificate["certificate_name"],
        "issue_date": certificate["issue_date"],
        "issuer": certificate["issuer"],
        "certificate_hash": certificate["certificate_hash"],
        "tx_hash": certificate["tx_hash"],
        "chain_mode": certificate.get("chain_mode", "demo"),
        "message": "有效：證書已登錄 Demo 儲存層",
    }


frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")

