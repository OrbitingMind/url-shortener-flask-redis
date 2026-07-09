"""
Application configuration, sourced from environment variables with sane defaults.
"""
import os


class Config:
    REDIS_HOST = os.environ.get("REDIS_HOST", "localhost")
    REDIS_PORT = int(os.environ.get("REDIS_PORT", 6379))
    REDIS_DB = int(os.environ.get("REDIS_DB", 0))
    REDIS_PASSWORD = os.environ.get("REDIS_PASSWORD", None)

    # Key used to atomically generate the next short-code id
    COUNTER_KEY = "shortener:counter"

    # Prefix for the hash that stores each short URL's data
    URL_KEY_PREFIX = "shortener:url:"

    # Base URL used when building the full short link in API responses
    BASE_URL = os.environ.get("BASE_URL", "http://localhost:5000")

    # Default TTL (in seconds) if none is provided. None means "no expiry".
    DEFAULT_TTL = None