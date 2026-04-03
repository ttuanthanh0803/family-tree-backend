"""Solar-to-lunar date conversion for Vietnamese death anniversaries."""

import logging

logger = logging.getLogger(__name__)

try:
    from lunardate import LunarDate

    def solar_to_lunar(year: int, month: int, day: int) -> tuple[int, int] | None:
        """Convert a solar date to lunar (month, day). Returns None on failure."""
        try:
            ld = LunarDate.fromSolarDate(year, month, day)
            return (ld.month, ld.day)
        except (ValueError, Exception):
            logger.warning("Failed lunar conversion for %d-%02d-%02d", year, month, day)
            return None

except ImportError:
    logger.warning("lunardate not installed -- lunar date conversion disabled")

    def solar_to_lunar(year: int, month: int, day: int) -> tuple[int, int] | None:  # type: ignore[misc]
        return None


def compute_lunar_death_date(
    death_year: int | None,
    death_month: int | None,
    death_day: int | None,
) -> tuple[int | None, int | None]:
    """Return (death_month_lunar, death_day_lunar) or (None, None)."""
    if not (death_year and death_month and death_day):
        return (None, None)
    result = solar_to_lunar(death_year, death_month, death_day)
    if result is None:
        return (None, None)
    return result
