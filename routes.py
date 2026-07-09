"""
Flask blueprint defining the URL shortener's API endpoints:

  POST /shorten       -> create a short code for a long URL
  GET  /<code>         -> 302 redirect to the original URL, counts a click
  GET  /stats/<code>   -> return click count, created_at, and TTL info
"""
from flask import Blueprint, jsonify, redirect, request

import redis_client
from config import Config
from utils import encode_base62, is_valid_ttl, is_valid_url

bp = Blueprint("shortener", __name__)


@bp.route("/shorten", methods=["POST"])
def shorten():
    body = request.get_json(silent=True)
    if body is None:
        return jsonify({"error": "Request body must be JSON"}), 400

    url = body.get("url")
    ttl = body.get("ttl")  # optional, in seconds

    if not is_valid_url(url):
        return jsonify({"error": "Invalid or missing 'url'. Must be a valid http(s) URL."}), 400

    if not is_valid_ttl(ttl):
        return jsonify({"error": "'ttl' must be a positive integer number of seconds."}), 400

    new_id = redis_client.next_id()
    code = encode_base62(new_id)
    redis_client.save_url(code, url, ttl=ttl)

    return jsonify({
        "code": code,
        "short_url": f"{Config.BASE_URL}/{code}",
        "original_url": url,
        "ttl": ttl,
    }), 201


@bp.route("/<code>", methods=["GET"])
def resolve(code):
    data = redis_client.get_url_data(code)
    if data is None:
        return jsonify({"error": "Short code not found or expired"}), 404

    redis_client.increment_clicks(code)
    return redirect(data["url"], code=302)


@bp.route("/stats/<code>", methods=["GET"])
def stats(code):
    data = redis_client.get_url_data(code)
    if data is None:
        return jsonify({"error": "Short code not found or expired"}), 404

    ttl_remaining = redis_client.get_ttl(code)

    response = {
        "code": code,
        "original_url": data["url"],
        "created_at": data["created_at"],
        "clicks": int(data["clicks"]),
        "expires_in_seconds": ttl_remaining if ttl_remaining >= 0 else None,
    }
    return jsonify(response), 200