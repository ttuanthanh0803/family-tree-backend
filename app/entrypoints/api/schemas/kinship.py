from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class KinshipBase(BaseModel):
    type: Literal[
        "parent",
        "spouse",
        "adopted_child",
        "marriage",
        "biological_child",
    ]
    person_a_id: UUID
    person_b_id: UUID
    note: str | None = None
    event_year: int | None = None
    event_month: int | None = Field(default=None, ge=1, le=12)
    event_day: int | None = Field(default=None, ge=1, le=31)
    end_year: int | None = None
    end_month: int | None = Field(default=None, ge=1, le=12)
    end_day: int | None = Field(default=None, ge=1, le=31)
    is_active: bool = True

    @model_validator(mode="after")
    def check_not_self(self) -> "KinshipBase":
        if self.person_a_id == self.person_b_id:
            raise ValueError(
                "Không thể tạo mối quan hệ với chính bản thân "
                "(person_a_id không được trùng person_b_id)"
            )
        return self


class KinshipCreate(KinshipBase):
    pass


class KinshipUpdate(BaseModel):
    type: Literal[
        "parent",
        "spouse",
        "adopted_child",
        "marriage",
        "biological_child",
    ] | None = None
    note: str | None = None
    event_year: int | None = None
    event_month: int | None = Field(default=None, ge=1, le=12)
    event_day: int | None = Field(default=None, ge=1, le=31)
    end_year: int | None = None
    end_month: int | None = Field(default=None, ge=1, le=12)
    end_day: int | None = Field(default=None, ge=1, le=31)
    is_active: bool | None = None


class KinshipResponse(KinshipBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
