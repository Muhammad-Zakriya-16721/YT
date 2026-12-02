"""Polite HTTP for the image searches: the Wikimedia contact goes ONLY to Wikimedia hosts, one request at a time per host with a minimum gap,
Retry-After is honoured, and a host that fails 3 times in a row is left alone for the rest of this Client's life (nothing is cached across runs)."""
import threading
import time
from urllib.parse import urlparse

import requests

GENERIC_UA = "VoiceStudio/1.0 (personal research tool)"
WIKI_SUFFIXES = ("wikimedia.org", "wikipedia.org")
GAP_WIKI, GAP_OTHER = 1.5, 0.5          # seconds between two requests to one host
MAX_RETRY_WAIT, MAX_RETRIES, MAX_FAILS = 60.0, 3, 3


class HostStopped(RuntimeError):
    pass


def _host(url):
    return (urlparse(url).hostname or "").lower()


def is_wikimedia(url):
    h = _host(url)
    return any(h == s or h.endswith("." + s) for s in WIKI_SUFFIXES)


def headers_for(url, contact=None):
    """Request headers for this URL. The contact address is added only for Wikimedia/Wikipedia hosts."""
    ua = f"VoiceStudio/0.1 ({contact})" if contact and is_wikimedia(url) else GENERIC_UA
    return {"User-Agent": ua, "AIC-User-Agent": GENERIC_UA}


class Client:
    """Callable like assets._get (url, params -> JSON); get_raw(url, headers=None, timeout) -> response, for thumbnails. Thread-safe."""

    def __init__(self, contact=None, get=requests.get, clock=time.monotonic, sleep=time.sleep):
        self.contact, self._get, self._clock, self._sleep = contact, get, clock, sleep
        self._last, self._fails, self._lock = {}, {}, threading.Lock()

    def _request(self, url, params, timeout):
        host = _host(url)
        with self._lock:                                               # serialises requests, which also enforces the gap per host
            if self._fails.get(host, 0) >= MAX_FAILS:
                raise HostStopped(f"{host}: stopped after {MAX_FAILS} failures in a row")
            try:
                for attempt in range(MAX_RETRIES + 1):
                    wait = self._last.get(host, float("-inf")) + (GAP_WIKI if is_wikimedia(url) else GAP_OTHER) - self._clock()
                    if wait > 0:
                        self._sleep(wait)
                    self._last[host] = self._clock()
                    r = self._get(url, params=params, headers=headers_for(url, self.contact), timeout=timeout)
                    if r.status_code != 429 or attempt == MAX_RETRIES:
                        break
                    try:
                        ra = float(r.headers.get("Retry-After", ""))   # the seconds form; a date form falls back to a short wait
                    except (TypeError, ValueError):
                        ra = 5.0
                    self._sleep(min(max(ra, 0.0), MAX_RETRY_WAIT))
                r.raise_for_status()
            except Exception:
                self._fails[host] = self._fails.get(host, 0) + 1
                raise
            self._fails[host] = 0
            return r

    def __call__(self, url, params=None, timeout=25):
        return self._request(url, params, timeout).json()

    def get_raw(self, url, headers=None, timeout=30):                  # `headers` is ignored: they are built here so the contact cannot leak
        return self._request(url, None, timeout)
