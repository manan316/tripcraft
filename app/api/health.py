"""
Health check endpoint — liveness/readiness probe.
"""

from fastapi import APIRouter
from app.core.redis import check_redis_health
from app.core.logging import get_logger

logger = get_logger("api.health")
router = APIRouter(tags=["health"])


@router.get("/api/health")
async def health_check():
    """
    Liveness/readiness probe. Checks DB and Redis connectivity.
    """
    redis_ok = await check_redis_health()

    # DB health is checked via a simple query
    db_ok = True
    try:
        from app.core.database import async_session_factory
        from sqlalchemy import text
        async with async_session_factory() as session:
            await session.execute(text("SELECT 1"))
    except Exception as e:
        db_ok = False
        logger.error("db_health_check_failed", error=str(e))

    status = "healthy" if (redis_ok and db_ok) else "degraded"
    status_code = 200 if status == "healthy" else 503

    return {
        "status": status,
        "checks": {
            "database": "ok" if db_ok else "failed",
            "redis": "ok" if redis_ok else "failed",
        },
    }
