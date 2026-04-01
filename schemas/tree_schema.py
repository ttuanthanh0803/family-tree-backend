from uuid import UUID
from pydantic import BaseModel
from .member_schema import MemberResponse
from .relationship_schema import RelationshipResponse

class TreeResponse(BaseModel):
    root_id: UUID
    members: list[MemberResponse]
    relationships: list[RelationshipResponse]
