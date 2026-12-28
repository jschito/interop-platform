"""OGC web-services page: fetch capability documents and feature data server-side.

Why this exists at all, and how the allowlist is fenced, is documented in
:mod:`app.services.ogc`. This router is the thin part: authenticate, rate-limit,
consult the cache, translate the service's exceptions into HTTP answers.
"""

import asyncpg
import httpx
from fastapi import APIRouter, Depends, HTTPException, status

from app.config import get_settings
from app.ratelimit import SlidingWindowLimiter
from app.schemas import OgcFetchRequest
from app.security import current_user
from app.services import ogc

router = APIRouter(prefix='/api/v1/ogc', tags=['ogc'])

# Generous: one exercise step can mean a capabilities document, a schema, a
# feature query and a handful of GetFeatureInfo clicks. It exists to stop a loop,
# not to ration the exercise — and cache hits are the common case anyway.
_limiter = SlidingWindowLimiter(max_events=300, window_seconds=3600)
# Public documents, identical for every participant, so one cache serves all.
# 16 MB fits comfortably in the API container's memory limit.
_cache = ogc.ResponseCache(
    ttl_seconds=900, max_bytes=16 * 1024 * 1024, max_entry_bytes=4 * 1024 * 1024
)


def _hosts() -> frozenset[str]:
    return ogc.allowed_hosts(get_settings().ogc_extra_hosts)


@router.get('/hosts')
async def list_hosts(user: asyncpg.Record = Depends(current_user)) -> dict:
    """The servers this platform will fetch from — shown next to the URL field."""
    return {'hosts': sorted(_hosts())}


@router.post('/fetch')
async def fetch_document(
    body: OgcFetchRequest,
    user: asyncpg.Record = Depends(current_user),
) -> dict:
    """Fetch one document (capabilities, schema, features, coverage) as an envelope."""
    _limiter.check(f'ogc:{user["id"]}')
    hosts = _hosts()
    try:
        url = ogc.validate_url(body.url, hosts)
    except ogc.OgcUrlError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))

    cached = _cache.get(url)
    if cached is not None:
        return {**cached, 'cached': True}

    try:
        payload = await ogc.fetch(url, hosts, user_agent=get_settings().outbound_user_agent)
    except ogc.OgcUrlError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))
    except ogc.OgcResponseTooLarge:
        raise HTTPException(
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            'Die Antwort des Dienstes ist zu gross. Grenzen Sie die Anfrage ein '
            '(kleinere BBOX, kleineres COUNT).',
        )
    except httpx.HTTPError as exc:
        # The class name is enough feedback ("ConnectTimeout"); the full text can
        # contain the resolved address, which does not belong in a browser.
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            f'Der Dienst ist gerade nicht erreichbar ({type(exc).__name__}).',
        )

    if payload['status'] == 200 and payload['body'] is not None:
        _cache.put(url, payload, len(payload['body']))
    return {**payload, 'cached': False}
