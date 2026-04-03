from datetime import date, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.member import Member
from app.schemas.events import EventsResponse

UPCOMING_DAYS_WINDOW = 30


async def get_family_events(db: AsyncSession, clan_id: UUID) -> EventsResponse:
    today = date.today()

    upcoming_birthdays = await _get_upcoming(
        db, clan_id=clan_id, month_attr="birth_month", day_attr="birth_day",
        today=today, deceased_only=False,
    )

    upcoming_deaths = await _get_upcoming_lunar_deaths(db, clan_id=clan_id, today=today)

    return EventsResponse(
        upcoming_birthdays=upcoming_birthdays,
        upcoming_death_anniversaries=upcoming_deaths,
    )


async def _get_upcoming(
    db: AsyncSession,
    clan_id: UUID,
    month_attr: str,
    day_attr: str,
    today: date,
    deceased_only: bool,
) -> list[Member]:
    query = select(Member).where(
        Member.clan_id == clan_id,
        getattr(Member, month_attr).isnot(None),
        getattr(Member, day_attr).isnot(None),
    )
    if deceased_only:
        query = query.where(Member.is_deceased == True)  # noqa: E712

    result = await db.execute(query)
    candidates = result.scalars().all()

    window_end = today + timedelta(days=UPCOMING_DAYS_WINDOW)
    upcoming: list[Member] = []

    for member in candidates:
        m_month = getattr(member, month_attr)
        m_day = getattr(member, day_attr)
        if _solar_event_in_window(m_month, m_day, today, window_end):
            upcoming.append(member)

    return upcoming


async def _get_upcoming_lunar_deaths(
    db: AsyncSession, clan_id: UUID, today: date
) -> list[Member]:
    query = select(Member).where(
        Member.clan_id == clan_id,
        Member.is_deceased == True,  # noqa: E712
    )
    result = await db.execute(query)
    candidates = result.scalars().all()

    window_end = today + timedelta(days=UPCOMING_DAYS_WINDOW)
    upcoming: list[Member] = []

    try:
        from lunardate import LunarDate
        has_lunardate = True
    except ImportError:
        has_lunardate = False

    for member in candidates:
        lunar_m = member.death_month_lunar
        lunar_d = member.death_day_lunar

        if has_lunardate and lunar_m and lunar_d:
            if _lunar_event_in_window(LunarDate, lunar_m, lunar_d, today, window_end):
                upcoming.append(member)
                continue

        if member.death_month and member.death_day:
            if _solar_event_in_window(
                member.death_month, member.death_day, today, window_end
            ):
                upcoming.append(member)

    return upcoming


def _solar_event_in_window(
    month: int, day: int, today: date, window_end: date
) -> bool:
    try:
        event = date(today.year, month, day)
    except ValueError:
        return False
    if today <= event <= window_end:
        return True
    try:
        event_next = date(today.year + 1, month, day)
    except ValueError:
        return False
    return today <= event_next <= window_end


def _lunar_event_in_window(
    LunarDateCls: type,
    lunar_month: int,
    lunar_day: int,
    today: date,
    window_end: date,
) -> bool:
    for year in (today.year, today.year + 1):
        try:
            ld = LunarDateCls(year, lunar_month, lunar_day)
            solar = ld.toSolarDate()
            solar_date = date(solar.year, solar.month, solar.day)
            if today <= solar_date <= window_end:
                return True
        except (ValueError, Exception):
            continue
    return False
