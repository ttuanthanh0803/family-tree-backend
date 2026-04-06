from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

from app.entrypoints.api.schemas.member import _validate_phone

SUPPORTED_IMPORT_VERSION = 2


class ImportMember(BaseModel):
    id: UUID
    full_name: str
    gender: Literal["male", "female", "other"]
    birth_year: int | None = None
    birth_month: int | None = Field(default=None, ge=1, le=12)
    birth_day: int | None = Field(default=None, ge=1, le=31)
    death_year: int | None = None
    death_month: int | None = Field(default=None, ge=1, le=12)
    death_day: int | None = Field(default=None, ge=1, le=31)
    death_month_lunar: int | None = None
    death_day_lunar: int | None = None
    is_deceased: bool = False
    is_in_law: bool = False
    birth_order: int | None = None
    generation: int | None = None
    other_names: str | None = None
    avatar_url: str | None = None
    note: str | None = None
    phone_number: str | None = None
    occupation: str | None = None
    current_residence: str | None = None

    @field_validator("phone_number")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        return _validate_phone(value)


class ImportRelationship(BaseModel):
    id: UUID | None = None
    type: Literal["marriage", "biological_child", "adopted_child"]
    person_a_id: UUID
    person_b_id: UUID
    note: str | None = None
    event_year: int | None = None
    event_month: int | None = None
    event_day: int | None = None
    end_year: int | None = None
    end_month: int | None = None
    end_day: int | None = None
    is_active: bool = True


class ImportPayload(BaseModel):
    version: Literal[2] = SUPPORTED_IMPORT_VERSION
    persons: list[ImportMember] = Field(default_factory=list)
    relationships: list[ImportRelationship] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_payload(self) -> "ImportPayload":
        person_ids = [person.id for person in self.persons]
        if len(person_ids) != len(set(person_ids)):
            raise ValueError("Import payload contains duplicate person ids")

        person_id_set = set(person_ids)
        seen_relationships: set[tuple[str, str, str]] = set()

        for relationship in self.relationships:
            if relationship.person_a_id not in person_id_set:
                raise ValueError(
                    f"Relationship references missing person_a_id: {relationship.person_a_id}"
                )
            if relationship.person_b_id not in person_id_set:
                raise ValueError(
                    f"Relationship references missing person_b_id: {relationship.person_b_id}"
                )

            if relationship.type == "marriage":
                first_id, second_id = sorted(
                    [str(relationship.person_a_id), str(relationship.person_b_id)]
                )
            else:
                first_id = str(relationship.person_a_id)
                second_id = str(relationship.person_b_id)

            relationship_key = (relationship.type, first_id, second_id)
            if relationship_key in seen_relationships:
                raise ValueError("Import payload contains duplicate relationships")
            seen_relationships.add(relationship_key)

        return self
