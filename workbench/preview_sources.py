import re
from zoneinfo import ZoneInfo
from decimal import Decimal
from fractions import Fraction
from math import ceil
from workbench.models import TimeEntry

def parse_assignable_id(description: str) -> int | None:
    """Return the work item ID from a leading #123 reference, if present."""
    match = re.match(r"^#(\d+)\b", description.strip())
    return int(match.group(1)) if match else None

def group_source_entries(
    entries: list[dict], timezone_name: str
) -> dict[tuple[str, str, int | None], list[TimeEntry]]:
    timezone = ZoneInfo(timezone_name)
    groups: dict[tuple[str, str, int | None], list[TimeEntry]] = {}

    for raw in entries:
        entry = TimeEntry(raw)
        work_date = entry.start.astimezone(timezone).date().isoformat()
        description = (raw.get("description") or "").strip()
        key = (work_date, description, raw.get("project_id"))

        groups.setdefault(key, []).append(entry)

    return groups


def group_source_seconds(
    entries: list[dict], timezone_name: str
) -> dict[tuple[str, str, int | None], int]:
    groups = group_source_entries(entries, timezone_name)
    return {
        key: sum(entry.duration for entry in contributors)
        for key, contributors in groups.items()
    }

def time_record_hours(seconds: int | Fraction, decimal_places: int = 2) -> Decimal:
    """Apply the upward rounding rule once, in exact units of the configured precision."""
    units = ceil(Fraction(seconds, 3600) * 10**decimal_places)
    return Decimal(f"{units}e-{decimal_places}")
