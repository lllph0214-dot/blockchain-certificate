import os
from dataclasses import dataclass

from dotenv import load_dotenv
from web3 import Web3


load_dotenv()


CONTRACT_ABI = [
    {"inputs": [], "stateMutability": "nonpayable", "type": "constructor"},
    {
        "anonymous": False,
        "inputs": [
            {"indexed": False, "internalType": "string", "name": "certificateId", "type": "string"},
            {"indexed": False, "internalType": "bytes32", "name": "certificateHash", "type": "bytes32"},
            {"indexed": False, "internalType": "string", "name": "issuer", "type": "string"},
            {"indexed": False, "internalType": "uint256", "name": "issuedAt", "type": "uint256"},
        ],
        "name": "CertificateRegistered",
        "type": "event",
    },
    {
        "inputs": [],
        "name": "owner",
        "outputs": [{"internalType": "address", "name": "", "type": "address"}],
        "stateMutability": "view",
        "type": "function",
    },
    {
        "inputs": [
            {"internalType": "string", "name": "certificateId", "type": "string"},
            {"internalType": "bytes32", "name": "certificateHash", "type": "bytes32"},
            {"internalType": "string", "name": "issuer", "type": "string"},
        ],
        "name": "registerCertificate",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function",
    },
    {
        "inputs": [{"internalType": "string", "name": "certificateId", "type": "string"}],
        "name": "verifyCertificate",
        "outputs": [
            {"internalType": "bool", "name": "exists", "type": "bool"},
            {"internalType": "bytes32", "name": "certificateHash", "type": "bytes32"},
            {"internalType": "string", "name": "issuer", "type": "string"},
            {"internalType": "uint256", "name": "issuedAt", "type": "uint256"},
        ],
        "stateMutability": "view",
        "type": "function",
    },
]


@dataclass(frozen=True)
class ChainCertificate:
    exists: bool
    certificate_hash: str
    issuer: str
    issued_at: int


class BlockchainClient:
    def __init__(self) -> None:
        self.rpc_url = os.getenv("SEPOLIA_RPC_URL", "").strip()
        self.private_key = os.getenv("PRIVATE_KEY", "").strip()
        self.contract_address = os.getenv("CONTRACT_ADDRESS", "").strip()
        self.chain_id = int(os.getenv("CHAIN_ID", "11155111"))
        self.enabled = all([self.rpc_url, self.private_key, self.contract_address])

        self.w3: Web3 | None = None
        self.account = None
        self.contract = None

        if self.enabled:
            self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))
            self.account = self.w3.eth.account.from_key(self.private_key)
            self.contract = self.w3.eth.contract(
                address=Web3.to_checksum_address(self.contract_address),
                abi=CONTRACT_ABI,
            )

    def status(self) -> dict[str, object]:
        if not self.enabled or not self.w3:
            return {"mode": "demo", "connected": False, "chain_id": None}

        connected = self.w3.is_connected()
        return {
            "mode": "sepolia",
            "connected": connected,
            "chain_id": self.w3.eth.chain_id if connected else None,
            "account": self.account.address if self.account else None,
            "contract_address": self.contract_address,
        }

    def register_certificate(self, certificate_id: str, certificate_hash: str, issuer: str) -> str:
        if not self.enabled or not self.w3 or not self.account or not self.contract:
            return "demo-tx-" + certificate_hash[:24]

        certificate_hash_bytes = bytes.fromhex(certificate_hash)
        nonce = self.w3.eth.get_transaction_count(self.account.address)
        transaction = self.contract.functions.registerCertificate(
            certificate_id,
            certificate_hash_bytes,
            issuer,
        ).build_transaction(
            {
                "from": self.account.address,
                "nonce": nonce,
                "chainId": self.chain_id,
                "gas": 300000,
                "gasPrice": self.w3.eth.gas_price,
            }
        )
        signed_transaction = self.account.sign_transaction(transaction)
        tx_hash = self.w3.eth.send_raw_transaction(signed_transaction.raw_transaction)
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=180)

        if receipt.status != 1:
            raise RuntimeError("Sepolia transaction failed")

        return tx_hash.hex()

    def verify_certificate(self, certificate_id: str) -> ChainCertificate | None:
        if not self.enabled or not self.contract:
            return None

        exists, certificate_hash, issuer, issued_at = self.contract.functions.verifyCertificate(
            certificate_id
        ).call()
        return ChainCertificate(
            exists=exists,
            certificate_hash=certificate_hash.hex(),
            issuer=issuer,
            issued_at=issued_at,
        )
