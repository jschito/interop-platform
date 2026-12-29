"""Public: may the course database be reached from outside right now?

Read by two very different clients: the ``db-gate`` service on the host, which
opens or closes the published PostgreSQL port from the answer (it fetches it over
Traefik on loopback, so the gate needs no database credentials of its own), and
the participants' access page, which says whether QGIS will be able to connect.

No authentication, deliberately: the gate has no account, and the answer reveals
nothing an open or closed port would not reveal anyway — no course codes, no
counts, only dates.
"""

from fastapi import APIRouter, Depends

from app.config import Settings, get_settings
from app.db import app_pool
from app.ratelimit import SlidingWindowLimiter, rate_limit
from app.services import db_access, workspace

router = APIRouter(prefix='/api/v1/public', tags=['public'])

# The gate asks every few minutes, a page once per visit; this only stops a loop.
_limiter = SlidingWindowLimiter(max_events=120, window_seconds=300)


@router.get('/db-access', dependencies=[Depends(rate_limit(_limiter, 'db-access'))])
async def db_access_state(settings: Settings = Depends(get_settings)) -> dict:
    # The workspace of the local mode never ends; it must not hold a port open after a
    # switch to the course mode.
    rows = await app_pool().fetch(
        'SELECT starts_on, ends_on, grace_days FROM course WHERE code <> $1', workspace.CODE)
    windows = [
        db_access.course_window(row['starts_on'], row['ends_on'], row['grace_days'])
        for row in rows
    ]
    today = db_access.today_in(settings.course_timezone)
    return {
        **db_access.access_state(windows, today),
        'today': today,
        'timezone': settings.course_timezone,
    }
