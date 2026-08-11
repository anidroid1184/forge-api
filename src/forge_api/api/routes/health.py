from datetime import UTC, datetime

from fastapi import APIRouter

from forge_api import __version__

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "forge-api",
        "version": __version__,
        "timestamp": datetime.now(UTC).isoformat(),
    }
