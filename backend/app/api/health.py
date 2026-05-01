from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db

router = APIRouter(tags=['health'])


@router.get('/health')
async def health(db: AsyncSession = Depends(get_db)) -> dict[str, str]:
    try:
        await db.execute(text('SELECT 1'))
        db_status = 'ok'
    except Exception:
        db_status = 'error'

    overall = 'ok' if db_status == 'ok' else 'degraded'
    return {'status': overall, 'db': db_status}
