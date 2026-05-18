from pathlib import Path

from dotenv import dotenv_values, set_key
import solcx.install
from solcx import compile_source, install_solc
from web3 import Web3


ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = ROOT / ".env"
CONTRACT_PATH = ROOT / "contracts" / "CertificateRegistry.sol"
SOLC_VERSION = "0.8.20"

# py-solc-x still points to an old host on some installs. Use the current Solidity binary host.
solcx.install.BINARY_DOWNLOAD_BASE = "https://binaries.soliditylang.org/{}-amd64/{}"


def require_env(config: dict[str, str | None], key: str) -> str:
    value = (config.get(key) or "").strip()
    if not value:
        raise SystemExit(f"Missing {key}. Please fill it in {ENV_PATH} first.")
    return value


def main() -> None:
    if not ENV_PATH.exists():
        raise SystemExit("Missing .env. Copy .env.example to .env and fill SEPOLIA_RPC_URL + PRIVATE_KEY first.")

    config = dotenv_values(ENV_PATH)
    rpc_url = require_env(config, "SEPOLIA_RPC_URL")
    private_key = require_env(config, "PRIVATE_KEY")
    chain_id = int((config.get("CHAIN_ID") or "11155111").strip())

    print("Installing Solidity compiler if needed...")
    install_solc(SOLC_VERSION)

    source = CONTRACT_PATH.read_text(encoding="utf-8")
    compiled = compile_source(
        source,
        output_values=["abi", "bin"],
        solc_version=SOLC_VERSION,
    )
    _, contract_interface = compiled.popitem()

    w3 = Web3(Web3.HTTPProvider(rpc_url))
    if not w3.is_connected():
        raise SystemExit("Cannot connect to Sepolia RPC. Check SEPOLIA_RPC_URL.")

    account = w3.eth.account.from_key(private_key)
    balance = w3.eth.get_balance(account.address)
    print(f"Deploying from: {account.address}")
    print(f"Balance: {w3.from_wei(balance, 'ether')} ETH")

    contract = w3.eth.contract(
        abi=contract_interface["abi"],
        bytecode=contract_interface["bin"],
    )
    transaction = contract.constructor().build_transaction(
        {
            "from": account.address,
            "nonce": w3.eth.get_transaction_count(account.address),
            "chainId": chain_id,
            "gas": 1200000,
            "gasPrice": w3.eth.gas_price,
        }
    )
    signed = account.sign_transaction(transaction)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    print(f"Deploy transaction: {tx_hash.hex()}")
    print(f"Etherscan: https://sepolia.etherscan.io/tx/{tx_hash.hex()}")
    print("Waiting for confirmation...")

    receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=240)
    if receipt.status != 1:
        raise SystemExit("Deploy failed. Check the transaction on Etherscan.")

    contract_address = receipt.contractAddress
    set_key(ENV_PATH, "CONTRACT_ADDRESS", contract_address)
    print(f"Contract deployed: {contract_address}")
    print(f"Updated {ENV_PATH} with CONTRACT_ADDRESS.")


if __name__ == "__main__":
    main()
