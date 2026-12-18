"""Time and weekday conversion for device schedules."""

from typing import Any

DAY_MINUTES = 1440


def shift_schedule(item: dict[str, Any], start: int) -> dict[str, Any]:
    """Shift a time and its weekdays across midnight."""
    days = (start // DAY_MINUTES) % 7
    return item | {"start": start % DAY_MINUTES,
                   "days": sorted((d + days) % 7 for d in item["days"])}
