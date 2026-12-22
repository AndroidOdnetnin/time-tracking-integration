"""An in-memory stand-in for two accounts. No service or configuration access."""
from copy import deepcopy
from decimal import Decimal
from secrets import compare_digest, token_urlsafe
from time import monotonic

from example_day import CHOICES, DAY, WORK, destinations, snapshot, target_day
from workbench.daily_preview import build_day_preview
from workbench.review import ReviewConflict, apply_blocker, digest

STALE = "The day changed or the review expired. Refresh the comparison before applying."


class Demo:
    """One sample day per local server. The API serializes all commands."""

    def __init__(self, clock=monotonic):
        self.clock = clock
        self.version = 0
        self.reset()

    def reset(self):
        self.version += 1
        self.records, self.links = target_day()
        self.mapping = None
        self.ticket = None
        self.verified = 0
        self.edited = False

    def _preview(self, records):
        items, tasks = destinations()
        return build_day_preview(snapshot(self.mapping), records, items, tasks,
                                 self.links, admin_portfolio_epic_id=790)

    def _fingerprint(self):
        return digest([self.version, self.mapping, self.records, self.links])

    def preview(self):
        current = self._preview(self.records)
        token = None
        self.ticket = None
        if not apply_blocker(current) and not current["unmatched_record_ids"]:
            token = token_urlsafe(32)
            self.ticket = (token, self._fingerprint(), self.clock() + 300)

        for row in current["records"]:
            if row["record_id"] is None:
                row["action"] = "create"
            elif row["hours_change_needed"]:
                row["action"] = "update"
            else:
                row["action"] = "match"
            key = row["contributors"][0]["chain"][0][1]
            row["name"], row["kind"] = WORK[key]
            row["item"] = key

        entries = snapshot()["entries"]
        stored = sum(Decimal(r["CustomFields"][0]["Value"]) for r in self.records)
        return dict(date=DAY, version=self.version, review=token, verified=self.verified,
                    mapping=self.mapping, edited=self.edited, rows=current["records"],
                    stored=f"{stored:.2f}", expected=current["total_expected_hours"],
                    trackedSeconds=sum(x["duration"] for x in entries),
                    pendingSeconds=sum(u["seconds"] for u in current["unresolved"]),
                    choices=[dict(id=i, name=WORK[i][0]) for i in CHOICES],
                    timers=[dict(id=x["id"], name=x["description"], seconds=x["duration"])
                            for x in entries])

    def map_entry(self, item, version):
        if type(item) is not int or item not in CHOICES:
            raise ValueError("Choose a sample destination.")
        if self.version != version or self.verified:
            raise ReviewConflict(STALE)
        self.mapping = item
        self.version += 1
        return self.preview()

    def _check(self, token):
        if not self.ticket or not token or not compare_digest(token, self.ticket[0]):
            raise ReviewConflict(STALE)
        if self.clock() >= self.ticket[2] or self.ticket[1] != self._fingerprint():
            self.ticket = None
            raise ReviewConflict(STALE)

    def outside_edit(self, token):
        """Simulate another editor changing a stored record after the review."""
        self._check(token)
        if self.edited:
            raise ReviewConflict(STALE)
        self.records[0]["CustomFields"][0]["Value"] = "2.25"
        self.edited = True
        self.version += 1

    def apply(self, token):
        self._check(token)
        self.ticket = None
        plan = self._preview(self.records)
        if apply_blocker(plan) or plan["unmatched_record_ids"]:
            raise ReviewConflict(STALE)

        # The browser never supplies field names, record IDs or amounts to write.
        staged = deepcopy(self.records)
        by_id = {r["Id"]: r for r in staged}
        count = 0
        for row in plan["records"]:
            if row["field_changes"] or row["missing_relations"]:
                raise ReviewConflict("The sample supports hour changes and direct feature creates only.")
            if not row["hours_change_needed"]:
                continue
            if row["record_id"] is None:
                kind, item = row["destination"]
                if kind != "Feature":
                    raise ReviewConflict("Unexpected record type.")
                record = {"Id": max(r["Id"] for r in staged) + 1,
                          "Description": row["description"], "Feature": {"Id": item}}
                staged.append(record)
            else:
                record = by_id[row["record_id"]]
            record["CustomFields"] = [{"Name": "Hours", "Value": row["expected_hours"]}]
            count += 1

        checked = self._preview(staged)
        if (checked["unresolved"] or checked["unmatched_record_ids"]
                or len(checked["records"]) != len(plan["records"])
                or any(r["hours_change_needed"] or r["field_changes"] or r["missing_relations"]
                       or r["review_shared_record_ids"] for r in checked["records"])):
            raise ReviewConflict("Verification failed. The sample day was left unchanged.")
        self.records = staged
        self.verified = count
        self.version += 1
        return self.preview()
