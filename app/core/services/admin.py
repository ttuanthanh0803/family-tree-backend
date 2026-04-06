from app.core.models.identity import AdminDashboardSummary
from app.core.ports.unit_of_work import UnitOfWorkPort


async def get_dashboard_summary(uow: UnitOfWorkPort) -> AdminDashboardSummary:
    total_users = await uow.users.count()
    active_users = await uow.users.count_active()
    total_clans = await uow.clans.count()
    active_clan_memberships = await uow.clan_members.count_active()
    system_admin = await uow.users.get_system_admin()

    return AdminDashboardSummary(
        total_users=total_users,
        active_users=active_users,
        inactive_users=total_users - active_users,
        total_clans=total_clans,
        active_clan_memberships=active_clan_memberships,
        system_admin=system_admin,
    )
