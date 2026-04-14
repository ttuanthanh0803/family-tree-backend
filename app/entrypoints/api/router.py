from fastapi import APIRouter

from app.entrypoints.api.v1 import (
    admin,
    auth,
    clans,
    custom_events,
    data,
    events,
    graphs,
    kinships,
    merge_candidates,
    notifications,
    persons,
    stats,
    users,
)

api_router = APIRouter()

api_router.include_router(admin.router, prefix="/admin")
api_router.include_router(auth.router, prefix="/auth")
api_router.include_router(users.router, prefix="/users")
api_router.include_router(clans.router, prefix="/clans")
api_router.include_router(notifications.router, prefix="/notifications")
api_router.include_router(persons.router, prefix="/persons")
api_router.include_router(kinships.router, prefix="/kinships")
api_router.include_router(graphs.router, prefix="/graphs")
api_router.include_router(merge_candidates.router, prefix="/merge-candidates")

clan_router = APIRouter()
clan_router.include_router(stats.router, prefix="/stats")
clan_router.include_router(events.router, prefix="/events")
clan_router.include_router(custom_events.router, prefix="/custom-events")
clan_router.include_router(data.router, prefix="/data")

api_router.include_router(clan_router, prefix="/clans/{clan_id}")
