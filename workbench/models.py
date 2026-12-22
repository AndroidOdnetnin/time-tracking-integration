from dataclasses import dataclass
from datetime import datetime


@dataclass
class TimeEntry:
    raw: dict[str, object]

    @property
    def duration(self) -> int:
        """Time entry duration. For running entries should be negative, preferable -1"""
        value = self.raw["duration"]
        if type(value) is not int:
            raise TypeError("Expected an integer duration in seconds.")
        return value

    @property
    def start(self) -> datetime:
        """Start time in UTC"""
        value = self.raw["start"]
        if not isinstance(value, str):
            raise TypeError("Expected a timestamp string for the Toggl entry start.")

        started_at = datetime.fromisoformat(value)
        if started_at.tzinfo is None:
            raise ValueError("The Toggl entry start time is missing its UTC offset.")
        return started_at
