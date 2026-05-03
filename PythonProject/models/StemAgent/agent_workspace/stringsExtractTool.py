from langchain.tools import tool
import base64
import re
import json
from typing import Dict, Any, List

PRINTABLE_RE = re.compile(rb"[ -~]{4,}")  # ASCII printable range sequences length>=4


def _unique_preserve_order(items: List[str], limit: int = 2000) -> List[str]:
    seen = set()
    out = []
    for it in items:
        if it not in seen:
            seen.add(it)
            out.append(it)
            if len(out) >= limit:
                break
    return out


@tool
def extract_strings(blob_base64: str, min_len: int = 4) -> str:
    """Extract printable strings from base64-encoded binary blob. Input: blob_base64 (string), optional min_len (default 4). Output: JSON with fields: count, sample (up to 2000 unique strings), notes. Safe for large inputs via truncation. If input is not valid base64, treats it as UTF-8 text directly."""
    try:
        if not isinstance(blob_base64, str):
            return json.dumps({"error": "blob_base64 must be a string"})
        try:
            data = base64.b64decode(blob_base64, validate=True)
            used_base64 = True
        except Exception:
            # Fallback: treat as text bytes
            data = blob_base64.encode("utf-8", errors="ignore")
            used_base64 = False
        ml = max(2, int(min_len))
        pattern = re.compile(rb"[ -~]{" + str(ml).encode("ascii") + rb",}")
        found = pattern.findall(data)
        strings = [s.decode('utf-8', errors='ignore') for s in found if s]
        uniq = _unique_preserve_order(strings, limit=2000)
        res: Dict[str, Any] = {
            "used_base64": used_base64,
            "count": len(strings),
            "unique_count": len(uniq),
            "sample": uniq,
            "notes": "Output truncated to first 2000 unique strings to ensure safety and performance."
        }
        return json.dumps(res, ensure_ascii=False)
    except Exception as e:
        try:
            return json.dumps({"error": str(e)})
        except Exception:
            return '{"error": "unexpected error"}'
