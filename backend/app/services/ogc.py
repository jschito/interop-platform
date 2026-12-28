"""OGC web services: the one outbound path the browser cannot take itself.

The "OGC web services" page teaches the service family by talking to **real**
services — swisstopo's WMS and WMTS, a cantonal WFS, an elevation WCS. Two kinds
of request are involved, and they are deliberately handled in two different ways:

* **Pictures** (WMS ``GetMap``, WMTS tiles, legend graphics) are loaded by the
  browser itself, as ordinary ``<img>`` requests, exactly like the OpenStreetMap
  basemap. ``img-src https:`` in the CSP allows them and nothing in this module
  is involved. That is also the honest picture: a WMS layer *is* a third-party
  image request, and the privacy policy says so.

* **Documents** (``GetCapabilities`` XML, ``DescribeFeatureType``, WFS GeoJSON,
  WCS grids, ``GetFeatureInfo``) have to be *read* by the page's code. The
  browser only allows that for same-origin or CORS-enabled responses, and the CSP
  pins ``connect-src`` to ``'self'``. They are fetched here instead.

A proxy that fetches a URL supplied by the client is the textbook SSRF hole, so
this one is fenced where it matters:

* the host must be on an **explicit allowlist** of public OGC servers — exact
  match, no suffix matching, so ``wms.geo.admin.ch.evil.example`` is not a
  federal server; no IP literals, no ports other than 443, no credentials, https
  only, so the internal network, the metadata service and ``file://`` are all out
  of reach;
* **redirects are followed by hand** and every hop is validated again, because a
  permitted host must not be able to hand us an arbitrary next request;
* the body is **size-capped while streaming**, so an unbounded response cannot
  exhaust the API container's memory;
* the answer is returned **inside a JSON envelope**, never passed through as a
  document. Upstream XML is therefore never served as a page on our own origin.

Everything in here is pure or explicitly injectable, so it is tested without a
network and without a database (``tests/test_ogc_proxy.py``).
"""

from __future__ import annotations

import re
import time
from collections import OrderedDict
from urllib.parse import urljoin, urlsplit, urlunsplit

import httpx

# Public OGC servers the course uses. Kept short and explicit: every entry is a
# service a participant is actually asked to talk to, and adding one is a
# deliberate act (or OGC_EXTRA_HOSTS for a semester-specific service).
DEFAULT_HOSTS: tuple[str, ...] = (
    'wms.geo.admin.ch',        # swisstopo / federal SDI — WMS
    'wmts.geo.admin.ch',       # swisstopo — WMTS
    'api3.geo.admin.ch',       # legend graphics referenced by the WMS capabilities
    'geodienste.ch',           # KGK/CCGEO — cadastral surveying, WMS + WFS
    # The same service publishes its *operation* URLs on a different host than
    # its capabilities endpoint, so without this entry every GetFeature and
    # GetFeatureInfo built from those capabilities is refused.
    'wfs.geodienste.ch',
    'maps.zh.ch',              # Kanton Zürich open government data — WFS
    'wms.zh.ch',               # Kanton Zürich — WMS
    'sgx.geodatenzentrum.de',  # BKG (DE) — WCS elevation model, WMS TopPlus
    'ows.terrestris.de',       # OpenStreetMap served as a WMS (teaching example)
)

MAX_URL_LENGTH = 4000
# GetCapabilities of the federal WMS is ~2.7 MB, the WMTS ~1.8 MB; 8 MB leaves
# room for a generous WFS GetFeature without letting a request pull a whole
# dataset through the API.
MAX_BODY_BYTES = 8 * 1024 * 1024
MAX_REDIRECTS = 3
REQUEST_TIMEOUT_SECONDS = 30.0

# Same courtesy as the Wikidata proxy: say who is calling and how to reach them.
# The caller passes Settings.outbound_user_agent — the operator's contact; this
# stand-in names nobody.
DEFAULT_USER_AGENT = 'interop-platform course platform (GIS interoperability teaching)'

_HOST_RE = re.compile(
    r'^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$'
)
# A URL with whitespace, a backslash or a control character is either a mistake
# or an attempt to confuse the parser; the SPA normalises through the URL API.
_FORBIDDEN_CHARS = re.compile(r'[\s\\\x00-\x1f\x7f]')
_CHARSET_RE = re.compile(r'charset\s*=\s*"?([A-Za-z0-9._-]+)', re.IGNORECASE)
_XML_ENCODING_RE = re.compile(
    rb'^\s*<\?xml[^>]*encoding\s*=\s*["\']([A-Za-z0-9._-]+)', re.IGNORECASE
)
# What OGC services answer with, as far as the page needs to *read* it. Anything
# else (an image, a GeoTIFF, a zip) is reported by type and size only.
_TEXTUAL_HINTS = ('xml', 'json', 'text/', 'gml')


class OgcUrlError(ValueError):
    """The URL will not be fetched. The message is shown to the participant."""


class OgcResponseTooLarge(Exception):
    """The upstream response exceeded the size cap and was abandoned."""


def parse_host_list(raw: str) -> tuple[str, ...]:
    """Host names from a comma-separated setting; anything malformed is dropped."""
    hosts: list[str] = []
    for item in (raw or '').split(','):
        host = item.strip().lower().rstrip('.')
        if not host or not _HOST_RE.match(host):
            continue
        # A numeric last label means an IP literal, which the allowlist never takes.
        if host.rsplit('.', 1)[-1].isdigit():
            continue
        hosts.append(host)
    return tuple(hosts)


def allowed_hosts(extra: str = '') -> frozenset[str]:
    return frozenset(DEFAULT_HOSTS) | frozenset(parse_host_list(extra))


def validate_url(url: str, hosts: frozenset[str]) -> str:
    """Return the normalised URL, or raise :class:`OgcUrlError`.

    Normalising matters as much as checking: what is fetched afterwards is
    rebuilt from the parsed parts, so anything the parser ignored (credentials,
    a fragment, an odd case) cannot reappear in the actual request.
    """
    url = (url or '').strip()
    if not url:
        raise OgcUrlError('Bitte geben Sie eine URL an.')
    if len(url) > MAX_URL_LENGTH:
        raise OgcUrlError(f'Die URL ist länger als {MAX_URL_LENGTH} Zeichen.')
    if _FORBIDDEN_CHARS.search(url):
        raise OgcUrlError(
            'Die URL enthält Leerzeichen oder Steuerzeichen. Kodieren Sie sie '
            '(ein Leerzeichen wird zu %20).'
        )

    parts = urlsplit(url)
    if parts.scheme.lower() != 'https':
        raise OgcUrlError('Es werden nur https-URLs abgerufen.')
    if '@' in parts.netloc:
        raise OgcUrlError('URLs mit Zugangsdaten werden nicht abgerufen.')
    try:
        port = parts.port
    except ValueError:
        raise OgcUrlError('Die URL enthält einen ungültigen Port.')
    if port not in (None, 443):
        raise OgcUrlError('Es wird nur der Standard-Port 443 abgerufen.')

    host = (parts.hostname or '').lower()
    if host not in hosts:
        raise OgcUrlError(
            f'Der Server „{host or "?"}“ ist nicht freigegeben. Freigegeben sind: '
            + ', '.join(sorted(hosts))
            + '.'
        )
    return urlunsplit(('https', host, parts.path or '/', parts.query, ''))


def is_textual(content_type: str) -> bool:
    """Can this response be handed to the page as text?"""
    base = (content_type or '').split(';', 1)[0].strip().lower()
    return any(hint in base for hint in _TEXTUAL_HINTS)


def decode_body(body: bytes, content_type: str) -> str:
    """Decode with the declared charset, the XML declaration, then UTF-8."""
    match = _CHARSET_RE.search(content_type or '')
    encoding = match.group(1) if match else None
    if not encoding:
        declared = _XML_ENCODING_RE.match(body[:200])
        encoding = declared.group(1).decode('ascii') if declared else 'utf-8'
    try:
        text = body.decode(encoding, errors='replace')
    except (LookupError, UnicodeError):
        # An unknown charset raises LookupError, but a *known* codec that cannot
        # be used this way (charset=idna, charset=punycode) raises UnicodeError
        # even with errors='replace'. Neither is worth a 500.
        text = body.decode('utf-8', errors='replace')
    return text.lstrip('﻿')


class ResponseCache:
    """A tiny TTL/LRU cache in front of the public services.

    A class of 25 opening the same capabilities document is 25 identical
    multi-megabyte requests to swisstopo within a minute. Caching is politeness
    towards the service and speed for the exercise; the documents are public and
    identical for everyone, so one entry can serve all users. Bounded by total
    size, because the API container has a memory limit.
    """

    def __init__(self, ttl_seconds: float, max_bytes: int, max_entry_bytes: int) -> None:
        self.ttl = ttl_seconds
        self.max_bytes = max_bytes
        self.max_entry_bytes = max_entry_bytes
        self._entries: OrderedDict[str, tuple[float, int, dict]] = OrderedDict()
        self._bytes = 0

    def get(self, key: str) -> dict | None:
        entry = self._entries.get(key)
        if entry is None:
            return None
        expires, size, payload = entry
        if expires < time.monotonic():
            del self._entries[key]
            self._bytes -= size
            return None
        self._entries.move_to_end(key)
        return payload

    def put(self, key: str, payload: dict, size: int) -> None:
        if size > self.max_entry_bytes:
            return
        if key in self._entries:
            self._bytes -= self._entries.pop(key)[1]
        self._entries[key] = (time.monotonic() + self.ttl, size, payload)
        self._bytes += size
        while self._bytes > self.max_bytes and self._entries:
            _, (_, evicted, _) = self._entries.popitem(last=False)
            self._bytes -= evicted


async def fetch(
    url: str,
    hosts: frozenset[str],
    *,
    timeout: float = REQUEST_TIMEOUT_SECONDS,
    max_bytes: int = MAX_BODY_BYTES,
    transport: httpx.AsyncBaseTransport | None = None,
    user_agent: str = DEFAULT_USER_AGENT,
) -> dict:
    """Fetch an allowlisted OGC URL and return it as an envelope.

    An upstream error status is a *result*, not a failure: a ServiceException is
    exactly what the exercise wants to show, so the status and the body travel
    back untouched and the page explains them.
    """
    current = validate_url(url, hosts)
    started = time.monotonic()

    async with httpx.AsyncClient(
        timeout=timeout,
        follow_redirects=False,
        transport=transport,
        headers={'User-Agent': user_agent, 'Accept': '*/*'},
    ) as client:
        for _ in range(MAX_REDIRECTS + 1):
            async with client.stream('GET', current) as response:
                if response.is_redirect:
                    location = response.headers.get('location', '')
                    if not location:
                        raise OgcUrlError('Der Dienst hat eine Weiterleitung ohne Ziel gesendet.')
                    try:
                        current = validate_url(urljoin(current, location), hosts)
                    except OgcUrlError as exc:
                        raise OgcUrlError(f'Weiterleitung nicht gefolgt: {exc}')
                    continue

                content_type = response.headers.get('content-type', '')
                textual = is_textual(content_type)
                chunks: list[bytes] = []
                size = 0
                async for chunk in response.aiter_bytes():
                    size += len(chunk)
                    if size > max_bytes:
                        raise OgcResponseTooLarge()
                    if textual:
                        chunks.append(chunk)
                return {
                    'url': current,
                    'status': response.status_code,
                    'content_type': content_type,
                    'size': size,
                    # None means "this was binary" — the page then reports type and
                    # size, which is all the GetMap diagnosis needs.
                    'body': decode_body(b''.join(chunks), content_type) if textual else None,
                    'elapsed_ms': int((time.monotonic() - started) * 1000),
                }

    raise OgcUrlError('Der Dienst leitet zu oft weiter.')
