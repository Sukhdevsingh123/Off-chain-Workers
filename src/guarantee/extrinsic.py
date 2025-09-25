# src/guarantee/extrinsic.py
import os
import json
import hashlib
import time
from typing import Dict, Any, Optional
import nacl.signing
import nacl.encoding
from pathlib import Path

DOMAIN = b"jam_guarantee"  # domain separator as bytes

def canonical_json_bytes(obj: Dict[str, Any]) -> bytes:
    """
    Return canonical JSON bytes for a dict: keys sorted, separators compact.
    This makes the manifest hash deterministic across runs.
    """
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

def manifest_hash_from_file(manifest_path: str) -> str:
    """Compute sha256 hex digest (0x prefixed) of manifest JSON bytes (canonical)."""
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    b = canonical_json_bytes(manifest)
    h = hashlib.sha256(b).hexdigest()
    return "0x" + h

def load_or_create_key(key_env: str = "JAM_GUARANTEE_KEY", key_file: Optional[str] = None) -> nacl.signing.SigningKey:
    """
    Load signing key from environment variable (hex string) or from key_file (raw hex).
    If both missing, create a new key file at ~/.jam_guarantee_key and print instructions.
    The key is Ed25519 (32 bytes hex).
    """
    hexkey = os.getenv(key_env)
    if hexkey:
        hexkey = hexkey.strip()
        # allow optional 0x prefix
        if hexkey.startswith("0x"):
            hexkey = hexkey[2:]
        try:
            sk = nacl.signing.SigningKey(bytes.fromhex(hexkey))
            return sk
        except Exception as e:
            raise ValueError(f"Invalid hex key in env var {key_env}: {e}")

    if key_file:
        p = Path(key_file).expanduser()
        if p.exists():
            hexkey = p.read_text().strip()
            if hexkey.startswith("0x"):
                hexkey = hexkey[2:]
            sk = nacl.signing.SigningKey(bytes.fromhex(hexkey))
            return sk

    # create and persist a new key
    sk = nacl.signing.SigningKey.generate()
    raw_hex = sk.encode(encoder=nacl.encoding.HexEncoder).decode()
    keypath = Path.home() / ".jam_guarantee_key"
    keypath.write_text(raw_hex, encoding="utf-8")
    print(f"[INFO] Generated new Ed25519 key and saved to {keypath}. Set JAM_GUARANTEE_KEY env var to this hex to reuse.")
    return sk

def build_payload(work_digest: str, manifest_hash: str, core_index: int = 0, extra: Optional[Dict[str,Any]] = None) -> Dict[str, Any]:
    """
    Build the payload dict that will be signed as a guarantee.
    The exact shape must match runtime expectations. Here we include:
      - work_digest
      - manifest_hash (hash of manifest JSON)
      - core_index (which core this guarantee is for)
      - timestamp (unix seconds)
      - extra (optional arbitrary data)
    """
    payload = {
        "work_digest": work_digest,
        "manifest_hash": manifest_hash,
        "core_index": core_index,
        "timestamp": int(time.time()),
    }
    if extra:
        payload["extra"] = extra
    return payload

def sign_payload(signing_key: nacl.signing.SigningKey, payload: Dict[str,Any]) -> Dict[str,str]:
    """
    Domain-separated signing:
      signature = Sign(DOMAIN || canonical_json(payload))
    Returns a dict with signature hex and public key hex and payload hex.
    """
    payload_bytes = canonical_json_bytes(payload)
    to_sign = DOMAIN + payload_bytes
    signed = signing_key.sign(to_sign)
    signature = signed.signature  # raw signature bytes (64)
    pub = signing_key.verify_key.encode()  # 32 bytes

    return {
        "payload_hex": payload_bytes.hex(),
        "signature_hex": "0x" + signature.hex(),
        "public_key_hex": "0x" + pub.hex()
    }

def build_guarantee_extrinsic_json(
    manifest_path: str,
    work_digest: str,
    core_index: int = 0,
    key_env: str = "JAM_GUARANTEE_KEY",
    key_file: Optional[str] = None,
    outdir: str = "extrinsics",
    extra: Optional[Dict[str,Any]] = None
) -> str:
    """
    Produce a JSON file ready to be turned into an extrinsic.
    Returns the output path.
    """
    Path(outdir).mkdir(parents=True, exist_ok=True)

    manifest_hash = manifest_hash_from_file(manifest_path)
    sk = load_or_create_key(key_env=key_env, key_file=key_file)
    payload = build_payload(work_digest, manifest_hash, core_index=core_index, extra=extra)
    sig = sign_payload(sk, payload)

    extrinsic = {
        "work_digest": work_digest,
        "manifest_path": str(manifest_path),
        "manifest_hash": manifest_hash,
        "payload": payload,
        "signature": sig["signature_hex"],
        "public_key": sig["public_key_hex"],
        "payload_hex": "0x" + sig["payload_hex"],
        "domain": DOMAIN.decode("utf-8"),
        "signed_at": payload["timestamp"]
    }

    outpath = Path(outdir) / f"guarantee_{work_digest}.json"
    with open(outpath, "w", encoding="utf-8") as f:
        json.dump(extrinsic, f, indent=2)
    return str(outpath)
