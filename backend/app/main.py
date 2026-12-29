import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
# MCP tokens (§5.6); a separate import so the router tuple below stays a one-line change.
from app.routers import tokens as mcp_tokens
from app.db import app_pool, close_pools, init_pools, run_migrations
from app.routers import (
    auth, courses, data, dbaccess, federal_data, jobs, ogc, privacy, sparql, transform, validate,
)
from app.security import hash_password
from app.services import db_access, workspace

logging.basicConfig(
    level=logging.INFO, format='%(asctime)s %(levelname)-8s %(name)s: %(message)s'
)
log = logging.getLogger('interop.main')


async def _bootstrap_admin() -> None:
    """Create the first admin if the instance has none.

    Only ever fires on an empty install; once any admin exists this is a no-op, so
    leaving the variables set in the deploy env cannot silently recreate an account.
    """
    settings = get_settings()
    if not (settings.bootstrap_admin_email and settings.bootstrap_admin_password):
        return
    pool = app_pool()
    exists = await pool.fetchval("SELECT 1 FROM app_user WHERE role = 'admin' LIMIT 1")
    if exists:
        return
    await pool.execute(
        "INSERT INTO app_user (email, password_hash, display_name, role) "
        "VALUES ($1, $2, 'Administrator', 'admin')",
        settings.bootstrap_admin_email,
        hash_password(settings.bootstrap_admin_password),
    )
    log.warning(
        'Created bootstrap admin %s — change the password and remove '
        'BOOTSTRAP_ADMIN_PASSWORD from the environment.',
        settings.bootstrap_admin_email,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    settings.validate_security()
    await init_pools(settings)
    await run_migrations()
    await _bootstrap_admin()
    if settings.is_local:
        await workspace.ensure(settings, db_access.today_in(settings.course_timezone))
    log.info('interop API ready (environment=%s, mode=%s)', settings.environment,
             settings.platform_mode)
    yield
    await close_pools()


app = FastAPI(
    title='Interop course platform API',
    description='Course platform for GIS interoperability: provisioning, ogr2ogr, ili2pg, data views.',
    version='0.1.0',
    lifespan=lifespan,
    # Served behind Traefik under the same host as the SPA.
    root_path='',
)

_settings = get_settings()
if _settings.is_local:
    # Without a sign-in, the host name is part of the fence: a website that points a name
    # of its own at 127.0.0.1 (DNS rebinding) is refused. 'api' is how the MCP server calls.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=['localhost', '127.0.0.1', 'api'])
app.add_middleware(
    CORSMiddleware,
    allow_origins=_settings.cors_origins,
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)


@app.middleware('http')
async def security_headers(request: Request, call_next):
    """Headers Traefik does not set for us.

    The CSP is strict on purpose: the SPA bundles its own fonts, styles and map
    library, so no third-party origin needs to be allowed — which is also what makes
    the 'reject all cookies' path genuinely free of external requests.
    """
    response = await call_next(request)
    response.headers.setdefault('X-Content-Type-Options', 'nosniff')
    response.headers.setdefault('X-Frame-Options', 'DENY')
    response.headers.setdefault('Referrer-Policy', 'strict-origin-when-cross-origin')
    response.headers.setdefault(
        'Content-Security-Policy',
        # img-src https: lets the map pages load OpenStreetMap and OGC (WMS/WMTS)
        # tiles; GetCapabilities/WFS are proxied same-origin, so connect-src stays 'self'.
        "default-src 'self'; img-src 'self' data: blob: https:; style-src 'self' 'unsafe-inline'; "
        "script-src 'self'; connect-src 'self'; font-src 'self' data:; frame-ancestors 'none'",
    )
    return response


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception) -> JSONResponse:
    # Never leak a traceback or a DSN to the browser; the details go to the log.
    log.exception('unhandled error on %s %s', request.method, request.url.path)
    return JSONResponse(status_code=500, content={'detail': 'Internal server error'})


app.include_router(auth.router)
app.include_router(courses.router)
app.include_router(jobs.router)
app.include_router(federal_data.router)
app.include_router(validate.router)
app.include_router(data.router)
app.include_router(privacy.router)
app.include_router(mcp_tokens.router)
app.include_router(sparql.router)
app.include_router(ogc.router)
app.include_router(dbaccess.router)
app.include_router(transform.router)


@app.get('/api/healthz', tags=['ops'])
async def healthz() -> dict[str, str]:
    await app_pool().fetchval('SELECT 1')
    return {'status': 'ok'}
