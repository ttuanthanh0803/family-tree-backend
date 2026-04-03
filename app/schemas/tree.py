from uuid import UUID

from pydantic import BaseModel

from app.schemas.member import MemberResponse
from app.schemas.relationship import RelationshipResponse


class TreeResponse(BaseModel):
    root_id: UUID
    members: list[MemberResponse]
    relationships: list[RelationshipResponse]
