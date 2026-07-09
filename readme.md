# URL Shortener (Flask + Redis)

A small, self-contained URL shortener. Short codes are generated with
base62 encoding of an atomically-incrementing Redis counter, so codes
are short, unique, and collision-free without any retry logic.

## Project structure

```
url_shortener/
├── app.py             # Flask app factory / entry point
├── routes.py          # API endpoints (blueprint)
├── redis_client.py    # All Redis reads/writes live here
├── utils.py           # base62 encode/decode + URL/TTL validation
├── config.py          # Environment-based configuration
├── requirements.txt
└── README.md
```

## How it works

- Each shortened URL gets the next integer from a Redis counter
  (`INCR`), which is then base62-encoded into the short code
  (e.g. `1` → `1`, `62` → `10`, `125` → `21`).
- URL data is stored as a Redis hash at `shortener:url:<code>` with
  fields `url`, `created_at`, and `clicks`.
- If a TTL is given, `EXPIRE` is set on that hash key, so Redis
  automatically deletes it (and the short link stops resolving) once
  it expires — no cleanup job needed.

## Setup

### 1. Install Redis

Make sure a Redis server is running and reachable. Locally, e.g.:

```bash
# Ubuntu/Debian
sudo apt-get install redis-server
redis-server --daemonize yes

# or via Docker
docker run -d -p 6379:6379 redis:7
```

### 2. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure (optional)

The app reads configuration from environment variables (see
`config.py`), all optional with sensible defaults:

| Variable         | Default                 | Description                          |
|------------------|--------------------------|---------------------------------------|
| `REDIS_HOST`     | `localhost`              | Redis host                            |
| `REDIS_PORT`     | `6379`                   | Redis port                            |
| `REDIS_DB`       | `0`                      | Redis DB index                        |
| `REDIS_PASSWORD` | *(none)*                 | Redis password, if required           |
| `BASE_URL`       | `http://localhost:5000`  | Used to build the `short_url` field   |

### 4. Run the app

```bash
python app.py
```

The dev server runs on `http://localhost:5000`. For production, use a
real WSGI server:

```bash
gunicorn 'app:create_app()'
```

## API

### `POST /shorten`

Create a short code for a long URL.

**Request body (JSON):**

```json
{
  "url": "https://example.com/some/very/long/path",
  "ttl": 3600
}
```

- `url` (string, required) — must be a valid `http://` or `https://` URL.
- `ttl` (integer, optional) — expiry in seconds. Omit for no expiry.

**Response `201`:**

```json
{
  "code": "1",
  "short_url": "http://localhost:5000/1",
  "original_url": "https://example.com/some/very/long/path",
  "ttl": 3600
}
```

**Response `400`** if the URL is missing/invalid or the TTL isn't a
positive integer:

```json
{ "error": "Invalid or missing 'url'. Must be a valid http(s) URL." }
```

### `GET /<code>`

Redirects (`302`) to the original URL and increments the click counter.

```bash
curl -i http://localhost:5000/1
```

Returns `404` if the code doesn't exist or has expired.

### `GET /stats/<code>`

Returns metadata for a short code.

```bash
curl http://localhost:5000/stats/1
```

**Response `200`:**

```json
{
  "code": "1",
  "original_url": "https://example.com/some/very/long/path",
  "created_at": "2026-07-06T12:09:26.801312Z",
  "clicks": 3,
  "expires_in_seconds": 3512
}
```

`expires_in_seconds` is `null` if the link has no TTL set.

Returns `404` if the code doesn't exist or has expired.

### `GET /health`

Simple liveness check, returns `{"status": "ok"}`.

## Example session

```bash
# Create a short link
curl -X POST http://localhost:5000/shorten \
  -H "Content-Type: application/json" \
  -d '{"url": "https://nitk.ac.in/some/page", "ttl": 86400}'

# Follow it
curl -i http://localhost:5000/1

# Check stats
curl http://localhost:5000/stats/1
```

## Notes / design choices

- **Why a counter instead of hashing/random codes?** It guarantees
  uniqueness with zero collision-retry logic and produces the
  shortest possible codes for the number of links created so far.
  The tradeoff is that codes are sequential/guessable — if that's a
  concern for your use case, you could XOR the counter with a fixed
  secret before base62-encoding it to de-sequence the codes while
  keeping them collision-free.
- **Validation** is intentionally basic (scheme + domain present) per
  the requirements — it doesn't check DNS resolution or reachability
  of the target URL.
- **TTL** relies on Redis's own key expiry (`EXPIRE`), so expired
  links disappear automatically with no background job required.

## Known limitations (worth knowing for an interview walkthrough)

- **Single Redis instance = single point of failure.** No
  replication/failover is configured here. In production you'd put
  this behind Redis Sentinel or a managed cluster.
- **Global counter is a write bottleneck at extreme scale.** `INCR`
  on one key serializes every write through a single Redis node.
  Fine for most workloads (Redis does 100k+ ops/sec on a single
  core), but a sharded counter or Snowflake-style ID scheme would be
  needed to scale writes horizontally.
- **Codes are sequential and guessable** (`1`, `2`, `3`, ...), so
  anyone can enumerate all short links by incrementing the code in
  the URL. Not suitable if link privacy matters — see the XOR-obfuscation
  note above, or switch to random-token generation with a collision
  check/retry loop.
- **No rate limiting or auth** on `/shorten` — anyone can mint
  unlimited short links. Add rate limiting per-IP/API-key before
  exposing this publicly.
- **`GET /<code>` doubles as the catch-all route**, so it will shadow
  any future top-level route you add (e.g. `/about`). Worth listing
  reserved paths explicitly if the API grows.