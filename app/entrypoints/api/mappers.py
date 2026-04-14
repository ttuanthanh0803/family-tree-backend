from app.core.models.custom_events import CustomEventRecord
from app.core.models.data_transfer import ExportDataset
from app.core.models.graphs import (
    EventPersonRecord,
    FamilyEventsSummary,
    GenerationStatRecord,
    GraphSnapshot,
    StatsSummary,
)
from app.core.models.identity import (
    AdminClanListItem,
    AdminDashboardSummary,
    AdminUserListItem,
    ClanMembershipRecord,
    ClanRecord,
    UserProfile,
    UserRecord,
)
from app.core.models.kinships import KinshipRecord
from app.core.models.merge_candidates import MergeCandidateRecord
from app.core.models.notifications import NotificationRecord
from app.core.models.persons import PersonAffiliationRecord, PersonRecord
from app.entrypoints.api.schemas.admin import (
    AdminClanResponse,
    AdminDashboardResponse,
    AdminUserListItemResponse,
    ClanOwnerResponse,
)
from app.entrypoints.api.schemas.clan import ClanResponse
from app.entrypoints.api.schemas.clan_member import ClanMemberResponse
from app.entrypoints.api.schemas.custom_event import CustomEventResponse
from app.entrypoints.api.schemas.events import EventMember, EventsResponse
from app.entrypoints.api.schemas.graph import GraphResponse
from app.entrypoints.api.schemas.kinship import KinshipResponse
from app.entrypoints.api.schemas.merge_candidate import MergeCandidateResponse
from app.entrypoints.api.schemas.notification import NotificationResponse
from app.entrypoints.api.schemas.person import (
    PersonAffiliationResponse,
    PersonResponse,
)
from app.entrypoints.api.schemas.stats import GenerationStat, StatsResponse
from app.entrypoints.api.schemas.user import ClanBrief, UserMeResponse, UserResponse


def to_notification_response(notification: NotificationRecord) -> NotificationResponse:
    return NotificationResponse(
        id=notification.id,
        clan_id=notification.clan_id,
        sender_id=notification.sender_id,
        recipient_id=notification.recipient_id,
        title=notification.title,
        message=notification.message,
        notification_type=notification.notification_type,
        reference_type=notification.reference_type,
        reference_id=notification.reference_id,
        is_read=notification.is_read,
        read_at=notification.read_at,
        created_at=notification.created_at,
    )


def to_custom_event_response(event: CustomEventRecord) -> CustomEventResponse:
    return CustomEventResponse(
        id=event.id,
        clan_id=event.clan_id,
        title=event.title,
        description=event.description,
        event_type=event.event_type,
        event_year=event.event_year,
        event_month=event.event_month,
        event_day=event.event_day,
        is_recurring=event.is_recurring,
        created_by=event.created_by,
        person_ids=list(event.person_ids),
        created_at=event.created_at,
        updated_at=event.updated_at,
    )


def export_dataset_to_dict(dataset: ExportDataset) -> dict[str, object]:
    return {
        "version": dataset.version,
        "timestamp": dataset.timestamp,
        "persons": [
            {
                "id": person.id,
                "full_name": person.full_name,
                "gender": person.gender,
                "birth_year": person.birth_year,
                "birth_month": person.birth_month,
                "birth_day": person.birth_day,
                "death_year": person.death_year,
                "death_month": person.death_month,
                "death_day": person.death_day,
                "death_month_lunar": person.death_month_lunar,
                "death_day_lunar": person.death_day_lunar,
                "is_deceased": person.is_deceased,
                "is_in_law": person.is_in_law,
                "birth_order": person.birth_order,
                "generation": person.generation,
                "other_names": person.other_names,
                "avatar_url": person.avatar_url,
                "note": person.note,
                "phone_number": person.phone_number,
                "occupation": person.occupation,
                "current_residence": person.current_residence,
            }
            for person in dataset.persons
        ],
        "relationships": [
            {
                "id": relationship.id,
                "type": relationship.type,
                "person_a_id": relationship.person_a_id,
                "person_b_id": relationship.person_b_id,
                "note": relationship.note,
                "event_year": relationship.event_year,
                "event_month": relationship.event_month,
                "event_day": relationship.event_day,
                "end_year": relationship.end_year,
                "end_month": relationship.end_month,
                "end_day": relationship.end_day,
                "is_active": relationship.is_active,
            }
            for relationship in dataset.relationships
        ],
    }


def to_person_affiliation_response(
    affiliation: PersonAffiliationRecord,
) -> PersonAffiliationResponse:
    return PersonAffiliationResponse(
        clan_id=affiliation.clan_id,
        kind=affiliation.kind,
        is_primary=affiliation.is_primary,
    )


def to_person_response(person: PersonRecord) -> PersonResponse:
    return PersonResponse(
        id=person.id,
        full_name=person.full_name,
        gender=person.gender,
        birth_year=person.birth_year,
        birth_month=person.birth_month,
        birth_day=person.birth_day,
        death_year=person.death_year,
        death_month=person.death_month,
        death_day=person.death_day,
        death_month_lunar=person.death_month_lunar,
        death_day_lunar=person.death_day_lunar,
        is_deceased=person.is_deceased,
        is_in_law=person.is_in_law,
        birth_order=person.birth_order,
        generation=person.generation,
        other_names=person.other_names,
        avatar_url=person.avatar_url,
        note=person.note,
        phone_number=person.phone_number,
        occupation=person.occupation,
        current_residence=person.current_residence,
        created_at=person.created_at,
        updated_at=person.updated_at,
        affiliations=[
            to_person_affiliation_response(item) for item in person.affiliations
        ],
        can_edit=person.can_edit,
    )


def to_kinship_response(kinship: KinshipRecord) -> KinshipResponse:
    return KinshipResponse(
        id=kinship.id,
        type=kinship.type,
        person_a_id=kinship.person_a_id,
        person_b_id=kinship.person_b_id,
        note=kinship.note,
        event_year=kinship.event_year,
        event_month=kinship.event_month,
        event_day=kinship.event_day,
        end_year=kinship.end_year,
        end_month=kinship.end_month,
        end_day=kinship.end_day,
        is_active=kinship.is_active,
        created_at=kinship.created_at,
        updated_at=kinship.updated_at,
    )


def to_graph_response(graph: GraphSnapshot) -> GraphResponse:
    return GraphResponse(
        root_person_id=graph.root_person_id,
        persons=[to_person_response(item) for item in graph.persons],
        kinships=[to_kinship_response(item) for item in graph.kinships],
    )


def to_generation_stat_response(item: GenerationStatRecord) -> GenerationStat:
    return GenerationStat(gen=item.gen, count=item.count)


def to_stats_response(stats: StatsSummary) -> StatsResponse:
    return StatsResponse(
        total=stats.total,
        male=stats.male,
        female=stats.female,
        other=stats.other,
        deceased=stats.deceased,
        living=stats.living,
        daughters_in_law=stats.daughters_in_law,
        sons_in_law=stats.sons_in_law,
        first_born=stats.first_born,
        generation_breakdown=[
            to_generation_stat_response(item) for item in stats.generation_breakdown
        ],
    )


def to_event_member_response(person: EventPersonRecord) -> EventMember:
    return EventMember(
        id=person.id,
        full_name=person.full_name,
        birth_year=person.birth_year,
        birth_month=person.birth_month,
        birth_day=person.birth_day,
        death_year=person.death_year,
        death_month=person.death_month,
        death_day=person.death_day,
        death_month_lunar=person.death_month_lunar,
        death_day_lunar=person.death_day_lunar,
        is_deceased=person.is_deceased,
    )


def to_events_response(events: FamilyEventsSummary) -> EventsResponse:
    return EventsResponse(
        upcoming_birthdays=[
            to_event_member_response(item) for item in events.upcoming_birthdays
        ],
        upcoming_death_anniversaries=[
            to_event_member_response(item)
            for item in events.upcoming_death_anniversaries
        ],
    )


def to_merge_candidate_response(
    candidate: MergeCandidateRecord,
) -> MergeCandidateResponse:
    return MergeCandidateResponse(
        id=candidate.id,
        person_ids=list(candidate.person_ids),
        reasons=list(candidate.reasons),
        status=candidate.status,
        auto_merge_safe=candidate.auto_merge_safe,
        created_at=candidate.created_at,
        reviewed_at=candidate.reviewed_at,
        reviewed_by=candidate.reviewed_by,
        note=candidate.note,
    )


def to_clan_response(clan: ClanRecord) -> ClanResponse:
    return ClanResponse(
        id=clan.id,
        name=clan.name,
        description=clan.description,
        avatar_url=clan.avatar_url,
        created_by=clan.created_by,
        created_at=clan.created_at,
        updated_at=clan.updated_at,
    )


def to_clan_membership_response(
    membership: ClanMembershipRecord,
) -> ClanMemberResponse:
    return ClanMemberResponse(
        id=membership.id,
        clan_id=membership.clan_id,
        user_id=membership.user_id,
        role=membership.role,
        linked_person_id=membership.linked_person_id,
        is_active=membership.is_active,
        joined_at=membership.joined_at,
    )


def to_user_response(user: UserRecord) -> UserResponse:
    return UserResponse(
        id=user.id,
        phone_number=user.phone_number,
        full_name=user.full_name,
        avatar_url=user.avatar_url,
        is_active=user.is_active,
        must_change_password=user.must_change_password,
        system_role=user.system_role,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


def to_user_me_response(profile: UserProfile) -> UserMeResponse:
    user = profile.user
    return UserMeResponse(
        id=user.id,
        phone_number=user.phone_number,
        full_name=user.full_name,
        avatar_url=user.avatar_url,
        is_active=user.is_active,
        must_change_password=user.must_change_password,
        system_role=user.system_role,
        created_at=user.created_at,
        updated_at=user.updated_at,
        clans=[
            ClanBrief(
                id=clan.id,
                name=clan.name,
                role=clan.role,
                linked_person_id=clan.linked_person_id,
                linked_person_avatar_url=clan.linked_person_avatar_url,
            )
            for clan in profile.clans
        ],
    )


def to_admin_dashboard_response(
    summary: AdminDashboardSummary,
) -> AdminDashboardResponse:
    return AdminDashboardResponse(
        total_users=summary.total_users,
        active_users=summary.active_users,
        inactive_users=summary.inactive_users,
        total_clans=summary.total_clans,
        active_clan_memberships=summary.active_clan_memberships,
        system_admin=(
            to_user_response(summary.system_admin)
            if summary.system_admin is not None
            else None
        ),
    )


def to_admin_user_list_item_response(
    item: AdminUserListItem,
) -> AdminUserListItemResponse:
    user = item.user
    return AdminUserListItemResponse(
        id=user.id,
        phone_number=user.phone_number,
        full_name=user.full_name,
        avatar_url=user.avatar_url,
        is_active=user.is_active,
        must_change_password=user.must_change_password,
        system_role=user.system_role,
        created_at=user.created_at,
        updated_at=user.updated_at,
        clan_count=item.clan_count,
    )


def to_admin_clan_response(item: AdminClanListItem) -> AdminClanResponse:
    clan = item.clan
    owner = None
    if item.owner is not None:
        owner = ClanOwnerResponse(
            id=item.owner.id,
            phone_number=item.owner.phone_number,
            full_name=item.owner.full_name,
            is_active=item.owner.is_active,
        )

    return AdminClanResponse(
        id=clan.id,
        name=clan.name,
        description=clan.description,
        avatar_url=clan.avatar_url,
        created_by=clan.created_by,
        created_at=clan.created_at,
        updated_at=clan.updated_at,
        owner=owner,
        member_count=item.member_count,
    )
