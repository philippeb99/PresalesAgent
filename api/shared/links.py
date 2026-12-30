"""Short-lived signed download links, so a browser can fetch one output file from a Claude chat."""
import hashlib
import hmac
import time
from urllib.parse import urlencode
from . import settings

LIFETIME = 15 * 60


def _sign(case_id: str, file_id: str, expires: int) -> str:
    return hmac.new(settings.LINK_KEY().encode(), f"{case_id}\n{file_id}\n{expires}".encode(), hashlib.sha256).hexdigest()


def make(case_id: str, file_id: str) -> str:
    expires = int(time.time()) + LIFETIME
    query = urlencode({"c": case_id, "f": file_id, "e": expires, "s": _sign(case_id, file_id, expires)})
    return f"{settings.BASE_URL()}/dl?{query}"


def is_valid(case_id: str, file_id: str, expires: str, signature: str) -> bool:
    if not (expires or "").isdigit() or int(expires) < time.time():
        return False
    return hmac.compare_digest(_sign(case_id, file_id, int(expires)).encode(), (signature or "").encode())
