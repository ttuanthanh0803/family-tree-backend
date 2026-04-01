from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from db.models.member import Member

UPCOMING_DAYS_WINDOW = 30


class EventsService:
    @staticmethod
    async def get_family_events(db: AsyncSession):
        today = datetime.now(timezone.utc)
        current_month = today.month
        current_day = today.day

        # Calculate a sortable "days until event" for circular month/day comparison
        # Events within the next UPCOMING_DAYS_WINDOW days
        upcoming_birthdays = await EventsService._get_upcoming(
            db,
            month_col=Member.birth_month,
            day_col=Member.birth_day,
            current_month=current_month,
            current_day=current_day,
            extra_filter=None,
        )

        upcoming_deaths = await EventsService._get_upcoming(
            db,
            month_col=Member.death_month,
            day_col=Member.death_day,
            current_month=current_month,
            current_day=current_day,
            extra_filter=(Member.is_deceased == True),
        )

        return {
            "upcoming_birthdays": upcoming_birthdays,
            "upcoming_death_anniversaries": upcoming_deaths,
        }

    @staticmethod
    async def _get_upcoming(
        db: AsyncSession,
        month_col,
        day_col,
        current_month: int,
        current_day: int,
        extra_filter,
    ) -> list[Member]:
        """Fetch members whose event (birth/death) falls within the next N days."""
        # Compute day-of-year for comparison (approximate: month*31 + day)
        event_day_of_year = month_col * 31 + day_col
        current_day_of_year = current_month * 31 + current_day
        window_end = current_day_of_year + UPCOMING_DAYS_WINDOW

        # Handle year wrap-around (e.g., current=Dec 20, event=Jan 5)
        if window_end > 12 * 31 + 31:
            date_filter = or_(
                event_day_of_year >= current_day_of_year,
                event_day_of_year <= (window_end - 12 * 31 - 31),
            )
        else:
            date_filter = and_(
                event_day_of_year >= current_day_of_year,
                event_day_of_year <= window_end,
            )

        filters = [
            month_col.isnot(None),
            day_col.isnot(None),
            date_filter,
        ]
        if extra_filter is not None:
            filters.append(extra_filter)

        result = await db.execute(
            select(Member).where(and_(*filters))
        )
        return list(result.scalars().all())
