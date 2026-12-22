"""Review checks shared with Workbench. The demo keeps state in memory."""
from hashlib import sha256
import json


class ReviewConflict(ValueError):
    pass


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def apply_blocker(preview):
    if preview["unresolved"] or preview.get("missing_standup_dates"):
        return "Resolve the pending entries and build Preview again."
    if preview["review_meetings_record_ids"] or any(r["review_shared_record_ids"] for r in preview["records"]):
        return "Review the existing shared TimeRecords before applying."
    if not any(r["record_id"] is None or r["hours_change_needed"] or r["missing_relations"] or r["field_changes"]
               for r in preview["records"]):
        return "No changes needed."
    return None
