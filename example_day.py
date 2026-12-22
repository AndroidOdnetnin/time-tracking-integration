"""Fictional data for a team building a conference registration site."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ZONE = "America/Chicago"
DAY = "2026-04-15"
# Timer names are deliberately less consistent than the destination records.
WORK = {
    401: ("Booking calendar", "Development"),
    402: ("Waitlist rules", "Development"),
    403: ("Venue map", "Code Review"),
    404: ("Printable schedule", "Code Review"),
    405: ("Attendance export", "Development"),
    406: ("Schedule handoff", "Coordination"),
}
CHOICES = (406, 401, 402)
TIMERS = (
    ("#401 Calendar layout", 90),
    ("#403 Code Review", 15),
    ("#404 Code Review", 45),
    ("#403 Code Review", 15),
    ("Team code review", 30),
    ("#401 Calendar layout", 60),
    ("#402 Waitlist rules", 90),
    ("#405 Attendance export", 75),
    ("Schedule handoff", 60),
)


def snapshot(mapping=None):
    cursor = datetime.fromisoformat(DAY + "T08:30").replace(tzinfo=ZoneInfo(ZONE))
    entries = []
    for i, (label, minutes) in enumerate(TIMERS, 1):
        if i == 6:
            cursor += timedelta(minutes=30)
        stop = cursor + timedelta(minutes=minutes)
        if mapping and label == "Schedule handoff":
            label = f"#{mapping} {label}"
        entries.append(dict(id=i, description=label, workspace_id=1, project_id=10,
                            start=cursor.astimezone(timezone.utc).isoformat(),
                            stop=stop.astimezone(timezone.utc).isoformat(),
                            duration=minutes * 60))
        cursor = stop
    return {"timezone": ZONE, "work_date": DAY, "entries": entries}


def destinations():
    features = {i: {"Id": i, "Name": name, "EntityType": {"Name": "Feature"}}
                for i, (name, _) in WORK.items() if i not in (403, 404)}
    tasks = {i: {"Id": i, "Name": "Code Review",
                 "UserStory": {"Id": i + 100, "Name": WORK[i][0], "Feature": {"Id": i + 200}}}
             for i in (403, 404)}
    features.update({i: {"Id": i, "EntityType": {"Name": "Task"}} for i in tasks})
    return features, tasks


def target_day():
    rows, links = [], []
    for task, hours in [(401, "2.00"), (402, "1.50"), (403, "0.50"), (404, "1.00")]:
        name, kind = WORK[task]
        feature = task
        if kind == "Code Review":
            feature += 200
            name = f"#{task + 100} {name} | Code Review"
            links.append({"Inbound": {"Id": task + 300}, "Outbound": {"Id": task, "ResourceType": "Task"},
                          "RelationType": {"Name": "Relation"}})
        rows.append({"Id": task + 300, "Description": name, "Feature": {"Id": feature},
                     "CustomFields": [{"Name": "Hours", "Value": hours}]})
    return rows, links
