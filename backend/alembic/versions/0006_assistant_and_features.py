"""Feature switches (main_features) and order adjustments for the AI assistant.

main_features: features the admin can show or hide. Seeds "ai_assistant" hidden, so the
assistant only appears once an administrator turns it on.
order_adjustments: products added to an existing order (see OrderAdjustment in models).
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0006_assistant_and_features"
down_revision = "0005_homepick_brand"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "main_features",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("feature_name", sa.String(80), nullable=False),
        sa.Column("show", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_main_features_feature_name", "main_features", ["feature_name"], unique=True)
    op.execute(
        "INSERT INTO main_features (id, feature_name, show) "
        "VALUES ('6f1c9a2e-4b7d-4c1a-9e33-0a5d2f8b7c11', 'ai_assistant', false)"
    )

    op.create_table(
        "order_adjustments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("reference", sa.String(60), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="pending"),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("previous_total", sa.Numeric(12, 2), nullable=True),
        sa.Column("currency", sa.String(3), nullable=False, server_default="EGP"),
        sa.Column("lines", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("provider_transaction_id", sa.String(180), nullable=True),
        sa.Column("created_by", sa.String(24), nullable=False, server_default="assistant"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_order_adjustments_order_id", "order_adjustments", ["order_id"])
    op.create_index("ix_order_adjustments_reference", "order_adjustments", ["reference"], unique=True)
    op.create_index("ix_order_adjustments_status", "order_adjustments", ["status"])


def downgrade() -> None:
    op.drop_index("ix_order_adjustments_status", table_name="order_adjustments")
    op.drop_index("ix_order_adjustments_reference", table_name="order_adjustments")
    op.drop_index("ix_order_adjustments_order_id", table_name="order_adjustments")
    op.drop_table("order_adjustments")
    op.drop_index("ix_main_features_feature_name", table_name="main_features")
    op.drop_table("main_features")
