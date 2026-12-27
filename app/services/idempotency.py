import hashlib
import json

def generate_request_hash(payload:dict) -> str:
    canonical_payload = json.dumps(
        payload,
        sort_keys=True,
        separators=(",",":"),
        ensure_ascii=False
    )

    return hashlib.sha256(
        canonical_payload.encode("utf-8")
    ).hexdigest()