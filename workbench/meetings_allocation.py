"""Allocate plain Meetings entries once all other daily work has a route."""


def allocate_meetings(entries, rows, unresolved):
    """Rows carry exact Fraction seconds until their final Hours fields are built."""
    work_seconds = sum(row["allocated_seconds"] for row in rows)
    meetings_seconds = sum(entry.duration for entry in entries)
    if unresolved or not work_seconds:
        reason = ("Resolve the other work for this day first." if unresolved else
                  "There are no non-Meetings work seconds to receive this time.")
        unresolved.append({"entry_ids": [entry.raw["id"] for entry in entries],
                           "seconds": meetings_seconds, "reason": f"Meetings pending. {reason}"})
        return

    for row in rows:
        if not row["allocated_seconds"]:
            continue
        weight = row["allocated_seconds"] / work_seconds
        share = meetings_seconds * weight
        row["meetings_seconds"] = str(share)
        row["allocated_seconds"] += share
        for entry in entries:
            row["contributors"].append({"entry_id": entry.raw["id"], "source": "Meetings",
                                        "allocated_seconds": str(entry.duration * weight),
                                        "chain": [row["destination"]]})
