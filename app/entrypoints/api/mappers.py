from app.core.models.custom_events import CustomEventRecord
from app.core.models.data_transfer import ExportDataset
from app.core.models.genealogy import (
    EventMemberRecord,
    FamilyEventsSummary,
    GenerationStatRecord,
    MemberRecord,
    RelationshipRecord,
    StatsSummary,
    TreeSnapshot,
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
from app.core.models.notifications import NotificationRecord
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
from app.entrypoints.api.schemas.member import MemberResponse
from app.entrypoints.api.schemas.notification import NotificationResponse
from app.entrypoints.api.schemas.relationship import RelationshipResponse
from app.entrypoints.api.schemas.stats import GenerationStat, StatsResponse
from app.entrypoints.api.schemas.tree import TreeResponse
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
        member_ids=list(event.member_ids),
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


def to_member_response(member: MemberRecord) -> MemberResponse:
    return MemberResponse(
        id=member.id,
        clan_id=member.clan_id,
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
        created_at=member.created_at,
        updated_at=member.updated_at,
    )


def to_relationship_response(
    relationship: RelationshipRecord,
) -> RelationshipResponse:
    return RelationshipResponse(
        id=relationship.id,
        clan_id=relationship.clan_id,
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
        created_at=relationship.created_at,
        updated_at=relationship.updated_at,
    )


def to_tree_response(tree: TreeSnapshot) -> TreeResponse:
    return TreeResponse(
        root_id=tree.root_id,
        members=[to_member_response(item) for item in tree.members],
        relationships=[
            to_relationship_response(item) for item in tree.relationships
        ],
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


def to_event_member_response(member: EventMemberRecord) -> EventMember:
    return EventMember(
        id=member.id,
        full_name=member.full_name,
        birth_year=member.birth_year,
        birth_month=member.birth_month,
        birth_day=member.birth_day,
        death_year=member.death_year,
        death_month=member.death_month,
        death_day=member.death_day,
        death_month_lunar=member.death_month_lunar,
        death_day_lunar=member.death_day_lunar,
        is_deceased=member.is_deceased,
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
        linked_member_id=membership.linked_member_id,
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
        is_system_admin=user.is_system_admin,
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
        is_system_admin=user.is_system_admin,
        created_at=user.created_at,
        updated_at=user.updated_at,
        clans=[
            ClanBrief(id=clan.id, name=clan.name, role=clan.role)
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
        is_system_admin=user.is_system_admin,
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
