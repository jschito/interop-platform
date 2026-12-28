import logging
from pathlib import Path

import asyncpg

from app.config import Settings

log = logging.getLogger('interop.db')

# In the image the Dockerfile copies db/migrations to /app/migrations. Running the
# API straight from a checkout, they are still at <repo>/db/migrations.
_APP_ROOT = Path(__file__).resolve().parent.parent
MIGRATIONS_DIR = (
    _APP_ROOT / 'migrations'
    if (_APP_ROOT / 'migrations').is_dir()
    else _APP_ROOT.parent / 'db' / 'migrations'
)

_app_pool: asyncpg.Pool | None = None
_course_pool: asyncpg.Pool | None = None


async def init_pools(settings: Settings) -> None:
    """Open both pools. Called once from the lifespan handler."""
    global _app_pool, _course_pool
    _app_pool = await asyncpg.create_pool(settings.app_db_dsn, min_size=1, max_size=10)
    # Provisioning is bursty and rare; a small pool is plenty and keeps connection
    # slots free for the participants, who share the same server.
    _course_pool = await asyncpg.create_pool(settings.course_db_dsn, min_size=0, max_size=4)


async def close_pools() -> None:
    for pool in (_app_pool, _course_pool):
        if pool is not None:
            await pool.close()


def app_pool() -> asyncpg.Pool:
    if _app_pool is None:
        raise RuntimeError('Application pool not initialised')
    return _app_pool


def course_pool() -> asyncpg.Pool:
    if _course_pool is None:
        raise RuntimeError('Course pool not initialised')
    return _course_pool


async def run_migrations() -> None:
    """Apply every *.sql in migrations/ that is not recorded yet, in filename order.

    Each file runs inside a transaction together with its bookkeeping insert, so a
    failing migration leaves no half-applied state and no version row.
    """
    pool = app_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            'CREATE TABLE IF NOT EXISTS schema_migration ('
            ' version text PRIMARY KEY,'
            ' applied_at timestamptz NOT NULL DEFAULT now())'
        )
        applied = {r['version'] for r in await conn.fetch('SELECT version FROM schema_migration')}

        for path in sorted(MIGRATIONS_DIR.glob('*.sql')):
            if path.name in applied:
                continue
            log.info('applying migration %s', path.name)
            sql = path.read_text(encoding='utf-8')
            async with conn.transaction():
                await conn.execute(sql)
                await conn.execute(
                    'INSERT INTO schema_migration (version) VALUES ($1)', path.name
                )
