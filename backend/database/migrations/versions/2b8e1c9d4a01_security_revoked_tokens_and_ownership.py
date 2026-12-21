"""security_revoked_tokens_and_ownership

Revision ID: 2b8e1c9d4a01
Revises: 194c14401466
Create Date: 2026-12-19 20:20:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "2b8e1c9d4a01"
down_revision: Union[str, None] = "194c14401466"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "RevokedTokens",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("jti", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_RevokedTokens_jti"), "RevokedTokens", ["jti"], unique=True)

    with op.batch_alter_table("FairnessResults", schema=None) as batch_op:
        batch_op.add_column(sa.Column("created_by", sa.Integer(), nullable=True))
        batch_op.create_index(op.f("ix_FairnessResults_created_by"), ["created_by"], unique=False)
        batch_op.create_foreign_key(
            "fk_fairness_created_by_users",
            "Users",
            ["created_by"],
            ["id"],
            ondelete="SET NULL",
        )

    with op.batch_alter_table("Resumes", schema=None) as batch_op:
        batch_op.drop_index(op.f("ix_Resumes_sha256_hash"))
        batch_op.create_index(op.f("ix_Resumes_sha256_hash"), ["sha256_hash"], unique=False)
        batch_op.create_unique_constraint("uq_resume_uploader_hash", ["uploaded_by", "sha256_hash"])


def downgrade() -> None:
    with op.batch_alter_table("Resumes", schema=None) as batch_op:
        batch_op.drop_constraint("uq_resume_uploader_hash", type_="unique")
        batch_op.drop_index(op.f("ix_Resumes_sha256_hash"))
        batch_op.create_index(op.f("ix_Resumes_sha256_hash"), ["sha256_hash"], unique=True)

    with op.batch_alter_table("FairnessResults", schema=None) as batch_op:
        batch_op.drop_constraint("fk_fairness_created_by_users", type_="foreignkey")
        batch_op.drop_index(op.f("ix_FairnessResults_created_by"))
        batch_op.drop_column("created_by")

    op.drop_index(op.f("ix_RevokedTokens_jti"), table_name="RevokedTokens")
    op.drop_table("RevokedTokens")
