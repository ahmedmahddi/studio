"""Minimal stdlib HTTP client: retries with backoff on 429/5xx, size limits,
polite per-host pacing. No third-party dependencies."""
from __future__ import annotations

import json
import os
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from .util import USER_AGENT, StudioError

_last_call: dict[str, float] = {}
_lock = threading.Lock()
MIN_INTERVAL = {"commons.wikimedia.org": 1.0, "upload.wikimedia.org": 0.5, "www.loc.gov": 3.0,
                "tile.loc.gov": 1.0, "images-api.nasa.gov": 0.5}


def _context():
    bundle = os.environ.get("SSL_CERT_FILE") or os.environ.get("REQUESTS_CA_BUNDLE")
    return ssl.create_default_context(cafile=bundle) if bundle else ssl.create_default_context()


def _pace(host: str, interval: float | None = None) -> None:
    gap = MIN_INTERVAL.get(host, 0.0) if interval is None else interval
    with _lock:
        wait = _last_call.get(host, 0) + gap - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        _last_call[host] = time.monotonic()


class HTTPError(StudioError):
    def __init__(self, status: int, msg: str):
        super().__init__(f"HTTP {status}: {msg}")
        self.status = status


def normalise_url(url: str) -> str:
    """Percent-encode only unsafe characters (some archives, e.g. NASA, return raw spaces)."""
    parts = urllib.parse.urlsplit(url)
    return parts._replace(path=urllib.parse.quote(parts.path, safe="/%~@:+!$&'()*,;=-._"),
                          query=urllib.parse.quote(parts.query, safe="=&%/:+,;@!$'()*-._~")).geturl()


class TooLarge(StudioError):
    pass


def request(url: str, *, method: str = "GET", headers: dict | None = None, data: bytes | None = None,
            timeout: float = 60, retries: int = 4, max_bytes: int = 200 << 20,
            min_interval: float | None = None) -> tuple[bytes, dict]:
    if not url.startswith("https://"):
        raise StudioError(f"Refusing non-HTTPS URL: {url}")
    url = normalise_url(url)
    host = urllib.parse.urlsplit(url).hostname or ""
    hdrs = {"User-Agent": USER_AGENT, "Accept-Encoding": "identity", **(headers or {})}
    delay = 2.0
    for attempt in range(retries + 1):
        _pace(host, min_interval)
        req = urllib.request.Request(url, data=data, method=method, headers=hdrs)
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=_context()) as resp:
                length = int(resp.headers.get("Content-Length") or 0)
                if length > max_bytes:
                    raise TooLarge(f"Response too large ({length} bytes): {url}")
                body = resp.read(max_bytes + 1)
                if len(body) > max_bytes:
                    raise TooLarge(f"Response exceeded {max_bytes} bytes: {url}")
                return body, dict(resp.headers)
        except urllib.error.HTTPError as exc:
            detail = exc.read(2000).decode("utf-8", "replace")
            if exc.code in (429, 500, 502, 503, 504) and attempt < retries:
                retry_after = exc.headers.get("Retry-After")
                time.sleep(min(60.0, float(retry_after)) if retry_after and retry_after.isdigit() else delay)
                delay *= 2
                continue
            raise HTTPError(exc.code, f"{url}\n{detail[:500]}") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            if attempt < retries:
                time.sleep(delay)
                delay *= 2
                continue
            raise StudioError(f"Network error for {url}: {exc}") from None
    raise StudioError(f"Gave up on {url}")


def get_json(url: str, params: dict | None = None, **kw) -> dict:
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    body, _ = request(url, headers={"Accept": "application/json"}, **kw)
    return json.loads(body)
