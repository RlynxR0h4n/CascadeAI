import json
from dataclasses import dataclass

from eth_account import Account
import httpx

from config import settings
from utils.exceptions import QuaiNetworkException


@dataclass
class QuaiResult:
    tx_hash: str
    block_number: int
    status: str  # "success" | "fallback"


async def execute_cascade_contract(
    origin_node: str,
    cascade_probability: float,
    population_affected: int,
    megawatts_rerouted: float,
    datahaven_hash: str,
    incident_id: str,
) -> QuaiResult:
    """
    Call logCascadeAndExecute() on QUAI smart contract.

    Uses httpx.AsyncClient for RPC call (NOT web3.py blocking calls).

    Timeout: settings.QUAI_TIMEOUT (2s)
    Raises: QuaiNetworkException (caught by integration_manager)
    """
    if not settings.QUAI_ENABLED:
        raise QuaiNetworkException("QUAI Network is not enabled")

    if not settings.QUAI_RPC_ENDPOINT or not settings.QUAI_CONTRACT_ADDRESS:
        raise QuaiNetworkException("QUAI Network not configured")

    # === PRIVATE KEY VALIDATION ===
    if not settings.QUAI_PRIVATE_KEY or not settings.QUAI_PRIVATE_KEY.strip():
        import logging
        logging.getLogger("cascadeiq").warning(
            "QUAI_ENABLED=True but QUAI_PRIVATE_KEY is missing or empty"
        )
        return QuaiResult(tx_hash="0x0", block_number=0, status="disabled")

    try:
        account = Account.from_key(settings.QUAI_PRIVATE_KEY)
        sender_address = account.address
    except Exception:
        import logging
        logging.getLogger("cascadeiq").warning(
            "QUAI_PRIVATE_KEY is malformed — cannot derive account"
        )
        return QuaiResult(tx_hash="0x0", block_number=0, status="disabled")

    # Build JSON-RPC call payload
    call_data = {
        "jsonrpc": "2.0",
        "method": "eth_sendTransaction",
        "params": [{
            "from": sender_address,
            "to": settings.QUAI_CONTRACT_ADDRESS,
            "data": json.dumps({
                "method": "logCascadeAndExecute",
                "params": {
                    "origin_node": origin_node,
                    "cascade_probability": cascade_probability,
                    "population_affected": population_affected,
                    "megawatts_rerouted": megawatts_rerouted,
                    "datahaven_hash": datahaven_hash,
                    "incident_id": incident_id,
                },
            }),
            "chainId": hex(settings.QUAI_CHAIN_ID),
        }],
        "id": 1,
    }

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                settings.QUAI_RPC_ENDPOINT,
                json=call_data,
                timeout=settings.QUAI_TIMEOUT,
            )
            response.raise_for_status()
            result = response.json()

            if "error" in result:
                raise QuaiNetworkException(f"QUAI RPC error: {result['error']}")

            return QuaiResult(
                tx_hash=result.get("result", "0x0"),
                block_number=result.get("blockNumber", 0),
                status="success",
            )
    except QuaiNetworkException:
        raise
    except Exception as e:
        raise QuaiNetworkException(f"QUAI contract call failed: {e}")
