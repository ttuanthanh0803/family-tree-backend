from datetime import date

from app.core.ports.time import ClockPort


class SystemClock(ClockPort):
    def today(self) -> date:
        return date.today()


__all__ = ["SystemClock"]
