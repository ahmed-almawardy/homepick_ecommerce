"""Feature switches stored in main_features and managed from the admin panel."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import MainFeature

AI_ASSISTANT = "ai_assistant"
# Features the storefront knows about. Rows missing from the table count as hidden.
KNOWN_FEATURES = {AI_ASSISTANT: "A round button at the bottom right of the storefront. Customers chat, send voice notes or photos, or call, to find products and offers, track orders, place orders and add products to unshipped orders."}


async def feature_flags(db: AsyncSession) -> dict[str, bool]:
    rows = (await db.scalars(select(MainFeature))).all()
    flags = {name: False for name in KNOWN_FEATURES}
    flags.update({row.feature_name: bool(row.show) for row in rows})
    return flags


async def is_enabled(db: AsyncSession, feature_name: str) -> bool:
    show = await db.scalar(select(MainFeature.show).where(MainFeature.feature_name == feature_name))
    return bool(show)
