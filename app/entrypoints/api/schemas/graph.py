from uuid import UUID

from pydantic import BaseModel

from app.entrypoints.api.schemas.kinship import KinshipResponse
from app.entrypoints.api.schemas.person import PersonResponse


class GraphResponse(BaseModel):
    root_person_id: UUID
    persons: list[PersonResponse]
    kinships: list[KinshipResponse]
