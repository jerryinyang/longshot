"""Polite HTTP client: thread-local sessions, retry/backoff on 429/5xx. Read-only GET/POST of public data."""
from __future__ import annotations

import random
import threading
import time

import requests

_local = threading.local()
UA = "research-client/1.0"


def session() -> requests.Session:
    if not hasattr(_local, "s"):
        s = requests.Session()
        s.headers.update({"User-Agent": UA, "Accept": "application/json"})
        _local.s = s
    return _local.s


class HttpError(RuntimeError):
    pass


def request_json(method: str, url: str, *, params=None, json_body=None, tries: int = 6, timeout: float = 30,
                 max_sleep: float = 60):
    """GET/POST returning parsed JSON. Retries 429/5xx and network errors with exponential backoff."""
    last = None
    for i in range(tries):
        try:
            r = session().request(method, url, params=params, json=json_body, timeout=timeout)
            if r.status_code == 200:
                return r.json()
            last = f"{r.status_code} {r.text[:200]}"
            if r.status_code in (425, 429, 500, 502, 503, 504):
                ra = r.headers.get("Retry-After")
                try:
                    wait = float(ra) if ra else 1.5 * (2 ** i)
                except ValueError:
                    wait = 1.5 * (2 ** i)
                time.sleep(min(max_sleep, wait) + random.random())
                continue
            raise HttpError(f"HTTP {last} for {method} {url} {params}")
        except (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError) as e:
            last = repr(e)
            time.sleep(min(max_sleep, 1.5 * (2 ** i)) + random.random())
    raise HttpError(f"gave up: {last} for {method} {url} {params}")


def get_json(url: str, params=None, **kw):
    return request_json("GET", url, params=params, **kw)


def post_json(url: str, body, **kw):
    return request_json("POST", url, json_body=body, **kw)


def get_text(url: str, params=None, tries: int = 6, timeout: float = 60) -> str:
    last = None
    for i in range(tries):
        try:
            r = session().get(url, params=params, timeout=timeout)
            if r.status_code == 200:
                return r.text
            last = f"{r.status_code} {r.text[:200]}"
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(min(60, 1.5 * (2 ** i)) + random.random())
                continue
            raise HttpError(f"HTTP {last} for GET {url} {params}")
        except (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError) as e:
            last = repr(e)
            time.sleep(min(60, 1.5 * (2 ** i)) + random.random())
    raise HttpError(f"gave up: {last} for GET {url} {params}")
