"""Solar-to-lunar date conversion for Vietnamese death anniversaries."""

import logging

logger = logging.getLogger(__name__)

try:
    from lunardate import LunarDate

    def solar_to_lunar(year: int, month: int, day: int) -> tuple[int, int] | None:
        try:
            lunar_date = LunarDate.fromSolarDate(year, month, day)
            return (lunar_date.month, lunar_date.day)
        except (ValueError, Exception):
            logger.warning(
                "Failed lunar conversion for %d-%02d-%02d",
                year,
                month,
                day,
            )
            return None

except ImportError:
    logger.warning("lunardate not installed -- lunar date conversion disabled")

    def solar_to_lunar(  # type: ignore[misc]
        year: int, month: int, day: int
    ) -> tuple[int, int] | None:
        return None


def compute_lunar_death_date(
    death_year: int | None,
    death_month: int | None,
    death_day: int | None,
) -> tuple[int | None, int | None]:
    if not (death_year and death_month and death_day):
        return (None, None)

    result = solar_to_lunar(death_year, death_month, death_day)
    if result is None:
        return (None, None)
    return result
