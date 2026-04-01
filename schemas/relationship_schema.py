from datetime import datetime
from pydantic import BaseModel, ConfigDict, model_validator
from uuid import UUID
from typing import Literal

class RelationshipBase(BaseModel):
    type: Literal['marriage', 'biological_child', 'adopted_child']
    person_a_id: UUID
    person_b_id: UUID
    note: str | None = None

    @model_validator(mode='after')
    def check_not_self(self) -> 'RelationshipBase':
        if self.person_a_id == self.person_b_id:
            raise ValueError("Không thể tạo mối quan hệ với chính bản thân (person_a_id không được trùng person_b_id)")
        return self

class RelationshipCreate(RelationshipBase):
    pass

class RelationshipUpdate(BaseModel):
    type: Literal['marriage', 'biological_child', 'adopted_child'] | None = None
    note: str | None = None

class RelationshipInDBBase(RelationshipBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class RelationshipResponse(RelationshipInDBBase):
    pass
