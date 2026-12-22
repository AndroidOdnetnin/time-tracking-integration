"""Selected functions from the early Python script with the service lookups removed."""
import math
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

SAMPLE_WORKSPACE = 1


def parse_assignable_id(description: str) -> Optional[int]:
    match = re.match(r"^#(\d+)\b", description.strip())
    return int(match.group(1)) if match else None


def seconds_to_hours_rounded_up(seconds: int) -> float:
    hours = seconds / 3600
    return math.ceil(hours * 10000) / 10000


def toggl_aggregate_time_entries(time_entries: List[Dict[str, Any]]) -> Dict[Tuple[str, str, Optional[int]], float]:
    # Aggregated Toggl entries using (entry_date, trimmed description, project_id) as the key
    agg: Dict[Tuple[str, str, Optional[int]], float] = {}
    user_timezone = ZoneInfo("America/Chicago")

    for te in time_entries:
        # Filter out entries not belonging to the expected workspace
        if te.get("workspace_id") != SAMPLE_WORKSPACE:
            continue

        # Skip entries that are still running or missing start/stop timestamps
        start_iso = te.get("start")
        stop_iso = te.get("stop")
        if not start_iso or not stop_iso:
            continue

        entry_date = datetime.fromisoformat(start_iso).astimezone(user_timezone)

        # Clean the description (trim whitespace)
        description = (te.get("description") or "").strip()

        # Build aggregation key using entry_date, description, and project_id
        key = (entry_date.date().isoformat(), description, te.get("project_id"))

        # Sum durations for each unique key
        duration = te.get("duration", 0)
        agg[key] = agg.get(key, 0) + duration

    # Convert durations to rounded-up hours and return the array
    return {
        key: seconds_to_hours_rounded_up(duration)
        for key, duration in agg.items()
    }
