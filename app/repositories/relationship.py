from app.models.relationship import Relationship
from app.repositories.base import ClanScopedRepository
from app.schemas.relationship import RelationshipCreate, RelationshipUpdate


class RelationshipRepository(
    ClanScopedRepository[Relationship, RelationshipCreate, RelationshipUpdate]
):
    pass


relationship_repo = RelationshipRepository(Relationship)
