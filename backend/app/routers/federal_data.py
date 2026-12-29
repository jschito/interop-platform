"""The federal inventories of the exercises: what is installed, and the button that
downloads them (services/federal_data.py)."""

import json
from typing import Any, Literal

import asyncpg
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.config import Settings, get_settings
from app.db import app_pool
from app.routers.jobs import _job_out
from app.schemas import JobOut
from app.security import audit, current_user, require_staff
from app.services import federal_data

router = APIRouter(prefix='/api/v1', tags=['federal data'])


class InstallRequest(BaseModel):
    # The ZIP file, uploaded before; without it the server downloads the file itself.
    upload_id: str | None = None


@router.get('/federal-data')
async def list_federal_data(
    _: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> list[dict[str, Any]]:
    """For everybody: a page that offers the inventories can say when they are missing."""
    running = {
        r['dataset']: str(r['id']) for r in await app_pool().fetch(
            "SELECT id, params->>'dataset' AS dataset FROM job "
            "WHERE kind = 'federal_data' AND status IN ('queued', 'running') ORDER BY created_at")
    }
    return [{
        'key': d.key, 'model': d.model,
        'title_de': d.title_de, 'title_en': d.title_en,
        'owner_de': d.owner_de, 'owner_en': d.owner_en,
        'download_url': d.download_url, 'terms_url': d.terms_url,
        'installed': federal_data.installed(settings, d),
        'running_job': running.get(d.key),
    } for d in federal_data.DATASETS.values()]


@router.post('/admin/federal-data/{key}', response_model=JobOut,
             status_code=status.HTTP_202_ACCEPTED)
async def install_federal_data(
    key: Literal['kgs', 'isos'],
    body: InstallRequest,
    user: asyncpg.Record = Depends(require_staff),
) -> JobOut:
    async with app_pool().acquire() as conn, conn.transaction():
        # One at a time: two downloads of the same folder would get in each other's way.
        await conn.execute("SELECT pg_advisory_xact_lock(hashtext('federal_data'))")
        if await conn.fetchval(
            "SELECT 1 FROM job WHERE kind = 'federal_data' AND params->>'dataset' = $1 "
            "AND status IN ('queued', 'running')", key,
        ):
            raise HTTPException(status.HTTP_409_CONFLICT, 'This dataset is being downloaded already')
        if body.upload_id:
            try:
                owns = await conn.fetchval(
                    'SELECT 1 FROM upload WHERE id = $1 AND user_id = $2',
                    body.upload_id, user['id'])
            except asyncpg.DataError:
                owns = None
            if not owns:
                raise HTTPException(status.HTTP_404_NOT_FOUND, 'Upload not found')
        row = await conn.fetchrow(
            "INSERT INTO job (user_id, kind, params) VALUES ($1, 'federal_data', $2) RETURNING *",
            user['id'], json.dumps({'dataset': key, 'upload_id': body.upload_id}))
        await audit(conn, user['id'], 'federal_data.install', key,
                    {'origin': 'upload' if body.upload_id else 'download'})
    return _job_out(row)
