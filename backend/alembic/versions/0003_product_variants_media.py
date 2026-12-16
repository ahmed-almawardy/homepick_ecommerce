"""Add product galleries, selectable variants and immutable order variant snapshots.

Revision ID: 0003_product_variants_media
Revises: 0002_admin_analytics
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0003_product_variants_media"
down_revision = "0002_admin_analytics"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("products", sa.Column("brand", sa.String(length=120), nullable=True))
    op.add_column("products", sa.Column("images", sa.JSON(), server_default="[]", nullable=False))

    op.create_table(
        "product_variants",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sku", sa.String(length=80), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("color_name", sa.String(length=80), nullable=True),
        sa.Column("color_hex", sa.String(length=7), nullable=True),
        sa.Column("price", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("compare_at_price", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("stock_qty", sa.Integer(), server_default="0", nullable=False),
        sa.Column("description", sa.Text(), server_default="", nullable=False),
        sa.Column("attributes", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("media", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("image_url", sa.String(length=700), server_default="", nullable=False),
        sa.Column("position", sa.Integer(), server_default="0", nullable=False),
        sa.Column("is_default", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("sku", name="uq_product_variant_sku"),
    )
    op.create_index("ix_product_variants_product_id", "product_variants", ["product_id"], unique=False)

    op.add_column("order_items", sa.Column("variant_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("order_items", sa.Column("variant_title", sa.String(length=180), nullable=True))
    op.add_column("order_items", sa.Column("variant_sku", sa.String(length=80), nullable=True))
    op.add_column("order_items", sa.Column("variant_attributes", sa.JSON(), nullable=True))
    op.create_foreign_key(
        "fk_order_items_variant_id_product_variants", "order_items", "product_variants",
        ["variant_id"], ["id"], ondelete="SET NULL",
    )
    op.create_index("ix_order_items_variant_id", "order_items", ["variant_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_order_items_variant_id", table_name="order_items")
    op.drop_constraint("fk_order_items_variant_id_product_variants", "order_items", type_="foreignkey")
    op.drop_column("order_items", "variant_attributes")
    op.drop_column("order_items", "variant_sku")
    op.drop_column("order_items", "variant_title")
    op.drop_column("order_items", "variant_id")
    op.drop_index("ix_product_variants_product_id", table_name="product_variants")
    op.drop_table("product_variants")
    op.drop_column("products", "images")
    op.drop_column("products", "brand")
