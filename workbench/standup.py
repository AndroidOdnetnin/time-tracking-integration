"""Calendar and recipient rules for Team standup."""
from collections.abc import Iterator
from datetime import date, timedelta
from html import unescape

from workbench.preview_descriptions import CODE_REVIEW_SESSION, standard_story_task_description


STANDUP = "Team standup"
SCRUM_SUFFIX = " | Daily Scrum"


def previous_dates(day: date) -> Iterator[date]:
    """Visit earlier calendar dates in order, including weekends and days off."""
    while day > date.min:
        day -= timedelta(days=1)
        yield day


def is_scrum_description(description: str) -> bool:
    return unescape(description).strip().removesuffix("</div>").rstrip().endswith(SCRUM_SUFFIX)


def qualifying_entries(entries, *, split_meetings):
    qualifying = []
    for entry in entries:
        description = (entry.get("description") or "").strip()
        if description in (STANDUP, CODE_REVIEW_SESSION) or is_scrum_description(description):
            continue
        if split_meetings and description == "Meetings":
            continue
        qualifying.append(entry)
    return qualifying


def scrum_description(kind, item, activities=()):
    label = standard_story_task_description(item) if kind == "Task" else None
    label = label or f"#{item['Id']} {item['Name']}"
    if activities:
        label += " | " + " + ".join(sorted(activities))
    return label + SCRUM_SUFFIX
