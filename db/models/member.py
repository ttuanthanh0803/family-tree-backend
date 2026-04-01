import uuid
from sqlalchemy import Column, String, Boolean, Integer, DateTime, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from db.base import Base


class Member(Base):
    __tablename__ = "members"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    full_name = Column(String, nullable=False)
    gender = Column(String, nullable=False)  # 'male', 'female', 'other'

    birth_year = Column(Integer, nullable=True)
    birth_month = Column(Integer, nullable=True)
    birth_day = Column(Integer, nullable=True)

    death_year = Column(Integer, nullable=True)
    death_month = Column(Integer, nullable=True)
    death_day = Column(Integer, nullable=True)

    is_deceased = Column(Boolean, default=False)
    is_in_law = Column(Boolean, default=False)

    birth_order = Column(Integer, nullable=True)
    generation = Column(Integer, nullable=True)
    other_names = Column(String, nullable=True)

    avatar_url = Column(String, nullable=True)
    note = Column(Text, nullable=True)
    phone_number = Column(String, unique=True, index=True, nullable=True)
    occupation = Column(String, nullable=True)
    current_residence = Column(String, nullable=True)

    # Audit fields
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
