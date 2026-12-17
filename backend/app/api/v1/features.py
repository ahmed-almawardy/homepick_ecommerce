from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import get_db
from app.services.features import AI_ASSISTANT, feature_flags

router = APIRouter(prefix="/features", tags=["features"])


@router.get("")
async def public_features(db: AsyncSession = Depends(get_db)) -> dict[str, bool]:
    """Which optional storefront features to show. The assistant also needs Cloudflare set up."""
    flags = await feature_flags(db)
    if not get_settings().assistant_configured:
        flags[AI_ASSISTANT] = False
    return flags
