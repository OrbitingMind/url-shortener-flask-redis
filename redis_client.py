"""
Thin wrapper around redis-py that centralizes connection setup and
all the read/write operations the app needs. Keeping this separate
means routes.py never talks to redis directly.
"""
import datetime

import redis

from config import Config

_client = None


def get_client() -> redis.Redis:
    """Return a singleton Redis client, creating it on first use."""
    global _client
    if _client is None:
        _client = redis.Redis(
            host=Config.REDIS_HOST,
            port=Config.REDIS_PORT,
            db=Config.REDIS_DB,
            password=Config.REDIS_PASSWORD,
            decode_responses=True,
        )
    return _client


def _key(code: str) -> str:
    return f"{Config.URL_KEY_PREFIX}{code}"


def next_id() -> int:
    """Atomically increment and return the global counter used to mint codes."""
    return get_client().incr(Config.COUNTER_KEY)


def save_url(code: str, url: str, ttl: int = None) -> None:
    """
    Store a short code -> URL mapping as a Redis hash, along with
    metadata (created_at, clicks). Optionally set a TTL on the key.
    """
    client = get_client()
    key = _key(code)
    created_at = datetime.datetime.utcnow().isoformat() + "Z"

    client.hset(key, mapping={
        "url": url,
        "created_at": created_at,
        "clicks": 0,
    })

    if ttl:
        client.expire(key, ttl)


def get_url_data(code: str) -> dict:
    """Return the stored hash for a code, or None if it doesn't exist."""
    client = get_client()
    data = client.hgetall(_key(code))
    return data if data else None


def increment_clicks(code: str) -> None:
    """Increment the click counter for a code. No-op if code doesn't exist."""
    get_client().hincrby(_key(code), "clicks", 1)


def get_ttl(code: str) -> int:
    """
    Return remaining TTL in seconds for a code's key.
    -1 means no expiry set, -2 means the key doesn't exist.
    """
    return get_client().ttl(_key(code))


def code_exists(code: str) -> bool:
    return get_client().exists(_key(code)) == 1