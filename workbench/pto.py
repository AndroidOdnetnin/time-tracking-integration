"""Identify time off that is managed outside work-time synchronization."""
from workbench.preview_sources import parse_assignable_id


def is_pto_source(description: str, epic_id: int | None) -> bool:
    return epic_id is not None and (
        parse_assignable_id(description) == epic_id
        or description.strip().casefold() in {"pto", "time off", "paid time off"}
    )


def work_time_records(records, epic_id):
    if epic_id is None:
        return records
    return [record for record in records if (record.get("PortfolioEpic") or {}).get("Id") != epic_id]
