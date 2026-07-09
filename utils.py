"""
Utility helpers: base62 encoding/decoding and URL validation.
"""
from urllib.parse import urlparse

BASE62_ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
BASE = len(BASE62_ALPHABET)


def encode_base62(num: int) -> str:
    """Encode a non-negative integer into a base62 string."""
    if num < 0:
        raise ValueError("num must be non-negative")
    if num == 0:
        return BASE62_ALPHABET[0]

    digits = []
    while num > 0:
        num, rem = divmod(num, BASE)
        digits.append(BASE62_ALPHABET[rem])
    return "".join(reversed(digits))


def decode_base62(code: str) -> int:
    """Decode a base62 string back into an integer."""
    num = 0
    for char in code:
        idx = BASE62_ALPHABET.find(char)
        if idx == -1:
            raise ValueError(f"Invalid base62 character: {char}")
        num = num * BASE + idx
    return num


def is_valid_url(url: str) -> bool:
    """
    Basic validation: must parse cleanly, have an http/https scheme,
    and a non-empty network location (domain).
    """
    if not url or not isinstance(url, str):
        return False
    if len(url) > 2048:  # reasonable upper bound, avoid abuse
        return False

    try:
        result = urlparse(url)
    except ValueError:
        return False

    if result.scheme not in ("http", "https"):
        return False
    if not result.netloc:
        return False

    return True


def is_valid_ttl(ttl) -> bool:
    """TTL, if provided, must be a positive integer (seconds)."""
    if ttl is None:
        return True
    return isinstance(ttl, int) and not isinstance(ttl, bool) and ttl > 0