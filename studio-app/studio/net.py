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
SLICE = 0.25                            # longest single sleep while a cancel callable is set


class HostStopped(RuntimeError):
    pass


class Cancelled(Exception):
    """The caller's cancel callable said stop. Never counted as a host failure; assets.search and finder._thumb let it through."""


class RateLimited(requests.HTTPError):
    """The server kept answering 429 after the retries. retry_after = seconds it asked for (None when it gave no usable value)."""

    def __init__(self, retry_after=None):
        self.retry_after = retry_after
        super().__init__("HTTP 429 rate limited" + (f", retry after {retry_after:g}s" if retry_after is not None else ""))


class SourceStatus(str):
    """Per-source search outcome. A str (the short text, so old text checks and JSON keep working) with .state 'ok' | 'rate_limited' | 'failed'
    and .retry_after (seconds or None). The UI reads .state, never the text."""

    def __new__(cls, text, state="failed", retry_after=None):
        o = super().__new__(cls, text)
        o.state, o.retry_after = state, retry_after
        return o

    def __reduce__(self):
        return (SourceStatus, (str(self), self.state, self.retry_after))


def status_ok():
    return SourceStatus("ok", "ok")


def status_of(exc):
    """Exception -> SourceStatus. Rate limiting is told apart by type (RateLimited), not by matching message text."""
    text = f"{type(exc).__name__}: {exc}"[:200]
    if isinstance(exc, RateLimited):
        return SourceStatus(text, "rate_limited", exc.retry_after)
    return SourceStatus(text, "failed")


def status_to_json(st):
    return {k: {"state": getattr(v, "state", "ok" if v == "ok" else "failed"), "text": str(v), "retry_after": getattr(v, "retry_after", None)} for k, v in st.items()}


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

    def __init__(self, contact=None, get=requests.get, clock=time.monotonic, sleep=time.sleep, cancel=None, note=None):
        """cancel: optional callable returning True to stop. It is checked before every request and during every wait (waits are cut into
        <= SLICE second pieces), so a cancel never waits for a Retry-After. Raises Cancelled.
        note: optional callable told what a long wait is for: note({"kind": "rate_limited", "host": h, "left": seconds}) every slice, then note(None) when it ends."""
        self.contact, self._get, self._clock, self._sleep, self._cancel, self._note = contact, get, clock, sleep, cancel, note
        self._last, self._fails, self._lock = {}, {}, threading.Lock()

    def _check_cancel(self):
        if self._cancel and self._cancel():
            raise Cancelled("cancelled")

    def _wait(self, seconds, host=None, why=None):
        tell = self._note if (self._note and why) else None
        if not self._cancel:
            if tell:
                tell({"kind": why, "host": host, "left": seconds})
            try:
                self._sleep(seconds)
            finally:
                if tell:
                    tell(None)
            return
        end = self._clock() + seconds
        try:
            while True:
                self._check_cancel()
                left = end - self._clock()
                if left <= 0:
                    return
                if tell:
                    tell({"kind": why, "host": host, "left": left})
                self._sleep(min(left, SLICE))
        finally:
            if tell:
                tell(None)

    def _request(self, url, params, timeout):
        host = _host(url)
        self._check_cancel()
        with self._lock:                                               # serialises requests, which also enforces the gap per host
            if self._fails.get(host, 0) >= MAX_FAILS:
                raise HostStopped(f"{host}: stopped after {MAX_FAILS} failures in a row")
            try:
                for attempt in range(MAX_RETRIES + 1):
                    wait = self._last.get(host, float("-inf")) + (GAP_WIKI if is_wikimedia(url) else GAP_OTHER) - self._clock()
                    if wait > 0:
                        self._wait(wait)
                    self._last[host] = self._clock()
                    r = self._get(url, params=params, headers=headers_for(url, self.contact), timeout=timeout)
                    if r.status_code != 429:
                        break
                    try:
                        ra = float(r.headers.get("Retry-After", ""))   # the seconds form; a date form falls back to a short wait
                    except (TypeError, ValueError):
                        ra = None
                    if attempt == MAX_RETRIES:
                        raise RateLimited(ra)
                    self._wait(min(max(5.0 if ra is None else ra, 0.0), MAX_RETRY_WAIT), host, "rate_limited")
                r.raise_for_status()
            except Cancelled:
                raise                                                  # not the host's fault
            except Exception:
                self._fails[host] = self._fails.get(host, 0) + 1
                raise
            self._fails[host] = 0
            return r

    def __call__(self, url, params=None, timeout=25):
        return self._request(url, params, timeout).json()

    def get_raw(self, url, headers=None, timeout=30):                  # `headers` is ignored: they are built here so the contact cannot leak
        return self._request(url, None, timeout)
