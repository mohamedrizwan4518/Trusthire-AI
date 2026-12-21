"""add_job_id_to_candidate_evidence

Revision ID: 4d9f3a12e802
Revises: 2b8e1c9d4a01
Create Date: 2026-12-19 20:32:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "4d9f3a12e802"
down_revision: Union[str, None] = "2b8e1c9d4a01"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("CandidateEvidence", schema=None) as batch_op:
        batch_op.add_column(sa.Column("job_id", sa.Integer(), nullable=True))
        batch_op.create_index(op.f("ix_CandidateEvidence_job_id"), ["job_id"], unique=False)
        batch_op.create_index("ix_evidence_candidate_job", ["candidate_id", "job_id"], unique=False)
        batch_op.create_foreign_key(
            "fk_evidence_job_descriptions",
            "JobDescriptions",
            ["job_id"],
            ["id"],
            ondelete="CASCADE",
        )


def downgrade() -> None:
    with op.batch_alter_table("CandidateEvidence", schema=None) as batch_op:
        batch_op.drop_constraint("fk_evidence_job_descriptions", type_="foreignkey")
        batch_op.drop_index("ix_evidence_candidate_job")
        batch_op.drop_index(op.f("ix_CandidateEvidence_job_id"))
        batch_op.drop_column("job_id")
