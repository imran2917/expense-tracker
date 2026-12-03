
"""add categories and expense category

Revision ID: f7f314bf7a8f
Revises: c9ebdd8aaada
"""

from alembic import op
import sqlalchemy as sa


revision = "f7f314bf7a8f"
down_revision = "c9ebdd8aaada"
branch_labels = None
depends_on = None


def upgrade() -> None:

    # 1. Create categories table
    op.create_table(
        "categories",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("is_default", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
    )

    op.create_index(
        "ix_categories_id",
        "categories",
        ["id"],
        unique=False
    )

    # 2. Insert default categories for existing users
    category_table = sa.table(
        "categories",
        sa.column("name", sa.String(50)),
        sa.column("user_id", sa.Integer()),
        sa.column("is_default", sa.Boolean()),
    )

    user_ids = op.get_bind().execute(
        sa.text("SELECT id FROM users")
    ).scalars().all()

    default_names = [
        "Food",
        "Transport",
        "Shopping",
        "Bills",
        "Health",
        "Education",
        "Entertainment",
        "Other",
    ]

    rows = [
        {
            "name": name,
            "user_id": user_id,
            "is_default": True,
        }
        for user_id in user_ids
        for name in default_names
    ]

    if rows:
        op.bulk_insert(category_table, rows)

    # 3. Delete old expenses
    op.execute(sa.text("DELETE FROM expense"))

    # 4. Add mandatory category_id to expenses
    op.add_column(
        "expense",
        sa.Column("category_id", sa.Integer(), nullable=False)
    )

    # 5. Add foreign key
    op.create_foreign_key(
        "fk_expense_category_id_categories",
        "expense",
        "categories",
        ["category_id"],
        ["id"],
    )


def downgrade() -> None:

    op.drop_constraint(
        "fk_expense_category_id_categories",
        "expense",
        type_="foreignkey"
    )

    op.drop_column("expense", "category_id")

    op.drop_index("ix_categories_id", table_name="categories")

    op.drop_table("categories")
