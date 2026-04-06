from sqlalchemy import Boolean, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.adapters.repository.models.base import BaseModel


class User(BaseModel):
    __tablename__ = "users"
    __table_args__ = (
        Index(
            "uq_users_single_system_admin",
            "is_system_admin",
            unique=True,
            postgresql_where=text("is_system_admin"),
            sqlite_where=text("is_system_admin = 1"),
        ),
    )

    phone_number: Mapped[str] = mapped_column(
        String, unique=True, index=True, nullable=False
    )
    hashed_password: Mapped[str] = mapped_column(String, nullable=False)
    full_name: Mapped[str | None] = mapped_column(String, default=None)
    avatar_url: Mapped[str | None] = mapped_column(String, default=None)
    is_active: Mapped[bool] = mapped_column(
        nullable=False, server_default="true", default=True
    )
    must_change_password: Mapped[bool] = mapped_column(
        nullable=False, server_default="false", default=False
    )
    is_system_admin: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false", default=False
    )
