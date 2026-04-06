from fastapi import APIRouter

from app.entrypoints.api.v1 import (
    admin,
    auth,
    clans,
    custom_events,
    data,
    events,
    members,
    notifications,
    relationships,
    stats,
    tree,
    users,
)

api_router = APIRouter()

api_router.include_router(admin.router, prefix="/admin")
api_router.include_router(auth.router, prefix="/auth")
api_router.include_router(users.router, prefix="/users")
api_router.include_router(clans.router, prefix="/clans")
api_router.include_router(notifications.router, prefix="/notifications")

clan_router = APIRouter()
clan_router.include_router(members.router, prefix="/members")
clan_router.include_router(relationships.router, prefix="/relationships")
clan_router.include_router(tree.router, prefix="/tree")
clan_router.include_router(stats.router, prefix="/stats")
clan_router.include_router(events.router, prefix="/events")
clan_router.include_router(custom_events.router, prefix="/custom-events")
clan_router.include_router(data.router, prefix="/data")

api_router.include_router(clan_router, prefix="/clans/{clan_id}")
