from sqlalchemy import CheckConstraint, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.adapters.repository.models.base import BaseModel


class User(BaseModel):
    __tablename__ = "users"
    __table_args__ = (
        Index(
            "uq_users_single_system_admin",
            "system_role",
            unique=True,
            postgresql_where=text("system_role = 'admin'"),
            sqlite_where=text("system_role = 'admin'"),
        ),
        CheckConstraint(
            "system_role IN ('admin', 'user')",
            name="ck_users_system_role",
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
    system_role: Mapped[str] = mapped_column(
        String, nullable=False, server_default="'user'", default="user"
    )
