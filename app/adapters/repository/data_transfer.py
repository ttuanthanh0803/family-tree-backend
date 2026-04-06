from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.repository.models.member import Member
from app.adapters.repository.models.relationship import Relationship
from app.core.models.data_transfer import (
    ExportDataset,
    ImportDataset,
    ImportedMemberRecord,
    ImportedRelationshipRecord,
)
from app.core.ports.data_transfer import DataTransferPort
from app.infrastructure.lunar import compute_lunar_death_date


def _to_imported_member(member: Member) -> ImportedMemberRecord:
    return ImportedMemberRecord(
        id=member.id,
        full_name=member.full_name,
        gender=member.gender,
        birth_year=member.birth_year,
        birth_month=member.birth_month,
        birth_day=member.birth_day,
        death_year=member.death_year,
        death_month=member.death_month,
        death_day=member.death_day,
        death_month_lunar=member.death_month_lunar,
        death_day_lunar=member.death_day_lunar,
        is_deceased=member.is_deceased,
        is_in_law=member.is_in_law,
        birth_order=member.birth_order,
        generation=member.generation,
        other_names=member.other_names,
        avatar_url=member.avatar_url,
        note=member.note,
        phone_number=member.phone_number,
        occupation=member.occupation,
        current_residence=member.current_residence,
    )


def _to_imported_relationship(
    relationship: Relationship,
) -> ImportedRelationshipRecord:
    return ImportedRelationshipRecord(
        id=relationship.id,
        type=relationship.type,
        person_a_id=relationship.person_a_id,
        person_b_id=relationship.person_b_id,
        note=relationship.note,
        event_year=relationship.event_year,
        event_month=relationship.event_month,
        event_day=relationship.event_day,
        end_year=relationship.end_year,
        end_month=relationship.end_month,
        end_day=relationship.end_day,
        is_active=relationship.is_active,
    )


class SqlAlchemyDataTransferRepository(DataTransferPort):
    def __init__(self, session: AsyncSession):
        self._session = session

    async def export_clan(self, clan_id: UUID) -> ExportDataset:
        members_result = await self._session.execute(
            select(Member).where(Member.clan_id == clan_id)
        )
        relationships_result = await self._session.execute(
            select(Relationship).where(Relationship.clan_id == clan_id)
        )
        return ExportDataset(
            version=2,
            timestamp=datetime.now(timezone.utc),
            persons=[
                _to_imported_member(member)
                for member in members_result.scalars().all()
            ],
            relationships=[
                _to_imported_relationship(relationship)
                for relationship in relationships_result.scalars().all()
            ],
        )

    async def import_clan(self, clan_id: UUID, dataset: ImportDataset) -> None:
        async with self._session.begin_nested():
            await self._session.execute(
                delete(Relationship).where(Relationship.clan_id == clan_id)
            )
            await self._session.execute(
                delete(Member).where(Member.clan_id == clan_id)
            )

            for member_data in dataset.persons:
                death_month_lunar = member_data.death_month_lunar
                death_day_lunar = member_data.death_day_lunar
                if not (death_month_lunar and death_day_lunar):
                    death_month_lunar, death_day_lunar = compute_lunar_death_date(
                        member_data.death_year,
                        member_data.death_month,
                        member_data.death_day,
                    )

                self._session.add(
                    Member(
                        id=member_data.id,
                        clan_id=clan_id,
                        full_name=member_data.full_name,
                        gender=member_data.gender,
                        birth_year=member_data.birth_year,
                        birth_month=member_data.birth_month,
                        birth_day=member_data.birth_day,
                        death_year=member_data.death_year,
                        death_month=member_data.death_month,
                        death_day=member_data.death_day,
                        death_month_lunar=death_month_lunar,
                        death_day_lunar=death_day_lunar,
                        is_deceased=member_data.is_deceased,
                        is_in_law=member_data.is_in_law,
                        birth_order=member_data.birth_order,
                        generation=member_data.generation,
                        other_names=member_data.other_names,
                        avatar_url=member_data.avatar_url,
                        note=member_data.note,
                        phone_number=member_data.phone_number,
                        occupation=member_data.occupation,
                        current_residence=member_data.current_residence,
                    )
                )

            for relationship_data in dataset.relationships:
                self._session.add(
                    Relationship(
                        id=relationship_data.id,
                        clan_id=clan_id,
                        type=relationship_data.type,
                        person_a_id=relationship_data.person_a_id,
                        person_b_id=relationship_data.person_b_id,
                        note=relationship_data.note,
                        event_year=relationship_data.event_year,
                        event_month=relationship_data.event_month,
                        event_day=relationship_data.event_day,
                        end_year=relationship_data.end_year,
                        end_month=relationship_data.end_month,
                        end_day=relationship_data.end_day,
                        is_active=relationship_data.is_active,
                    )
                )

        await self._session.flush()
