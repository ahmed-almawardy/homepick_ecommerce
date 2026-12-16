"""Public reviews linked to verified order lines."""

from alembic import op
import sqlalchemy as sa

revision = "0004_verified_reviews"
down_revision = "0003_product_variants_media"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "reviews",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column(
            "product_id",
            sa.Uuid(),
            sa.ForeignKey("products.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "variant_id", sa.Uuid(), sa.ForeignKey("product_variants.id", ondelete="CASCADE")
        ),
        sa.Column(
            "order_item_id",
            sa.Uuid(),
            sa.ForeignKey("order_items.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("rating", sa.SmallInteger(), nullable=False),
        sa.Column("comment", sa.Text(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.CheckConstraint("rating BETWEEN 1 AND 5", name="ck_review_stars"),
        sa.CheckConstraint("length(btrim(comment)) BETWEEN 1 AND 2000", name="ck_review_comment"),
        sa.UniqueConstraint("user_id", "product_id", "variant_id", name="uq_review_option"),
    )
    op.create_index(
        "uq_review_base",
        "reviews",
        ["user_id", "product_id"],
        unique=True,
        postgresql_where=sa.text("variant_id IS NULL"),
    )
    op.create_index("ix_review_product_date", "reviews", ["product_id", "created_at", "id"])
    op.create_index("ix_review_variant_date", "reviews", ["variant_id", "created_at", "id"])


def downgrade() -> None:
    op.drop_table("reviews")
