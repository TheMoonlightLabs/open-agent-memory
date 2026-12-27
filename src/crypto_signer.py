"""
crypto_signer - Ed25519 Session Turn and Checkpoint Signing for open_agent_memory.
Implements canonical preimage serialization and cryptographic signing using agent_net_sdk.ed25519.
"""

from typing import Any, Dict
import json
from agent_net_sdk.ed25519 import public_key_from_seed, sign_bytes, verify_bytes

def canonical_checkpoint_preimage(session_id: str, key: str, value: Any, timestamp: float) -> bytes:
    val_json = json.dumps(value, sort_keys=True)
    preimage = f"open-agent-memory:v1:checkpoint\n{session_id}\n{key}\n{val_json}\n{timestamp:.6f}"
    return preimage.encode("utf-8")

def sign_checkpoint(seed_hex: str, session_id: str, key: str, value: Any, timestamp: float) -> str:
    preimage = canonical_checkpoint_preimage(session_id, key, value, timestamp)
    return sign_bytes(seed_hex, preimage)

def verify_checkpoint_signature(pubkey_hex: str, session_id: str, key: str, value: Any, timestamp: float, signature_hex: str) -> bool:
    preimage = canonical_checkpoint_preimage(session_id, key, value, timestamp)
    return verify_bytes(pubkey_hex, preimage, signature_hex)
