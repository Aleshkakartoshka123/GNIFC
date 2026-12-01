
"""initial database schema"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# Идентификаторы миграции
revision = "c395dd1b2aed"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # Пользователи
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=False)
    )

    # Организации
    op.create_table(
        "organizations",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("legal_form", sa.String(50), nullable=False)
    )

    # Чеки
    op.create_table(
        "receipts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=False),
        sa.Column("invoice_id", sa.Integer(), nullable=False),
        sa.Column("invoice_type", sa.Integer(), nullable=False),
        sa.Column("payment_type", sa.String(50), nullable=False),
        sa.Column("check_sum", sa.Numeric(12, 2), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("source_receipt_id", sa.BigInteger()),
        sa.Column("invoice_sum", sa.Numeric(12, 2)),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"],
            name="receipts_user_id_fkey"
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"], ["organizations.id"],
            name="receipts_organization_id_fkey"
        )
    )

    # Товары в чеках
    op.create_table(
        "items",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("receipt_id", sa.Integer(), nullable=False),
        sa.Column("item_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("product_type", sa.String(100), nullable=False),
        sa.Column("price", sa.Numeric(12, 2), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("item_sum", sa.Numeric(12, 2), nullable=False),
        sa.ForeignKeyConstraint(
            ["receipt_id"], ["receipts.id"],
            name="items_receipt_id_fkey"
        )
    )

    # Невалидные чеки
    op.create_table(
        "invalid_receipts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("source_receipt_id", sa.BigInteger()),
        sa.Column("raw_receipt", postgresql.JSONB(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=False),
        sa.Column(
            "received_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP")
        )
    )

    # Индексы
    op.create_index(
        "idx_receipts_created_at", "receipts", ["created_at"]
    )
    op.create_index(
        "idx_receipts_organization_id", "receipts", ["organization_id"]
    )
    op.create_index(
        "idx_receipts_payment_type", "receipts", ["payment_type"]
    )
    op.create_index(
        "idx_items_receipt_id", "items", ["receipt_id"]
    )
    op.create_index(
        "idx_receipts_source_receipt_id",
        "receipts",
        ["source_receipt_id"],
        unique=True
    )
    op.create_index(
        "idx_invalid_receipts_source_id",
        "invalid_receipts",
        ["source_receipt_id"],
        unique=True,
        postgresql_where=sa.text("source_receipt_id IS NOT NULL")
    )


def downgrade():
    op.drop_index(
        "idx_invalid_receipts_source_id",
        table_name="invalid_receipts"
    )
    op.drop_index(
        "idx_receipts_source_receipt_id",
        table_name="receipts"
    )
    op.drop_index("idx_items_receipt_id", table_name="items")
    op.drop_index("idx_receipts_payment_type", table_name="receipts")
    op.drop_index("idx_receipts_organization_id", table_name="receipts")
    op.drop_index("idx_receipts_created_at", table_name="receipts")

    op.drop_table("invalid_receipts")
    op.drop_table("items")
    op.drop_table("receipts")
    op.drop_table("organizations")
    op.drop_table("users")
