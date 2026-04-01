import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from db.base import Base

class Relationship(Base):
    __tablename__ = "relationships"

    __table_args__ = (
        UniqueConstraint("person_a_id", "person_b_id", "type", name="uq_relationship_pair_type"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    type = Column(String, nullable=False)  # 'marriage', 'biological_child', 'adopted_child'

    person_a_id = Column(UUID(as_uuid=True), ForeignKey("members.id", ondelete="CASCADE"), nullable=False)
    person_b_id = Column(UUID(as_uuid=True), ForeignKey("members.id", ondelete="CASCADE"), nullable=False)

    note = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships to Member
    person_a = relationship("Member", foreign_keys=[person_a_id])
    person_b = relationship("Member", foreign_keys=[person_b_id])
