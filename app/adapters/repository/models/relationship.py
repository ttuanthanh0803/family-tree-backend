from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.adapters.repository.models.base import BaseModel


class Relationship(BaseModel):
    __tablename__ = "relationships"

    __table_args__ = (
        UniqueConstraint(
            "person_a_id", "person_b_id", "type", name="uq_relationship_pair_type"
        ),
        CheckConstraint(
            "type IN ('marriage', 'biological_child', 'adopted_child')",
            name="ck_relationships_type",
        ),
        CheckConstraint(
            "person_a_id != person_b_id",
            name="ck_relationships_no_self_edge",
        ),
        Index("ix_relationships_clan_id", "clan_id"),
        Index(
            "ix_relationships_child_type",
            "type",
            postgresql_where="type IN ('biological_child', 'adopted_child')",
        ),
    )

    clan_id: Mapped[UUID] = mapped_column(
        ForeignKey("clans.id", ondelete="CASCADE"), nullable=False
    )
    type: Mapped[str] = mapped_column(String, nullable=False)

    person_a_id: Mapped[UUID] = mapped_column(
        ForeignKey("members.id", ondelete="CASCADE"), nullable=False
    )
    person_b_id: Mapped[UUID] = mapped_column(
        ForeignKey("members.id", ondelete="CASCADE"), nullable=False
    )

    note: Mapped[str | None] = mapped_column(Text, default=None)

    event_year: Mapped[int | None] = mapped_column(default=None)
    event_month: Mapped[int | None] = mapped_column(default=None)
    event_day: Mapped[int | None] = mapped_column(default=None)

    end_year: Mapped[int | None] = mapped_column(default=None)
    end_month: Mapped[int | None] = mapped_column(default=None)
    end_day: Mapped[int | None] = mapped_column(default=None)

    is_active: Mapped[bool] = mapped_column(
        nullable=False, server_default="true", default=True
    )

    person_a = relationship("Member", foreign_keys=[person_a_id], lazy="selectin")
    person_b = relationship("Member", foreign_keys=[person_b_id], lazy="selectin")
