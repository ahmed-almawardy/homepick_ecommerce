"""Rename the store brand from NOVA HOME to Homepick in stored catalog data.

Only rows that still carry the original seeded values are changed, so brands and
badges an administrator has edited are left alone. Product slugs and SKUs keep
their existing values so links and orders stay valid.
"""

from alembic import op

revision = "0005_homepick_brand"
down_revision = "0004_verified_reviews"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("UPDATE products SET brand = 'Homepick' WHERE brand = 'NOVA HOME'")
    op.execute("UPDATE offers SET badge = 'HOMEPICK SELECT' WHERE badge = 'NOVA PICKS'")


def downgrade() -> None:
    op.execute("UPDATE products SET brand = 'NOVA HOME' WHERE brand = 'Homepick'")
    op.execute("UPDATE offers SET badge = 'NOVA PICKS' WHERE badge = 'HOMEPICK SELECT'")
