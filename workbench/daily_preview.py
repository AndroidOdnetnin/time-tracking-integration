"""Calculate a read-only daily Preview from supplied service data."""
from decimal import Decimal
from fractions import Fraction

from workbench.preview_descriptions import CODE_REVIEW_SESSION, format_time_record_description, standard_story_task_description
from workbench.preview_hierarchy import direct_destination, work_item_chain
from workbench.meetings_allocation import allocate_meetings
from workbench.preview_routing import resolve_meetings_route, resolve_sprint_planning_route
from workbench.preview_matching import descriptions_match, match_admin_scrum_record, match_feature_record, match_portfolio_epic_record
from workbench.preview_relations import existing_task_links
from workbench.preview_source_routes import code_review_session_routes, resolve_preview_source
from workbench.preview_sources import group_source_entries, time_record_hours
from workbench.pto import is_pto_source, work_time_records
from workbench.standup import STANDUP, is_scrum_description


def sprint_planning_routes(stories):
    """Resolve every distinct Story before assigning any of the day's seconds."""
    routes = []
    for story in {s["Id"]: s for s in stories}.values():
        chain = work_item_chain("UserStory", story)
        destination = direct_destination(chain)
        label = format_time_record_description(f"Sprint Planning - #{story['Id']} {story['Name']}")
        routes.append((destination, label, chain))
    if not routes:
        raise ValueError("No User Story in the team iteration has a Task containing Sprint Planning.")
    return routes


def build_day_preview(snapshot, records, assignables, tasks, relations, *, cutover=None, planning_feature_id=None,
                      hours_decimal_places=2, separate_tasks=True, split_planning=True, planning_stories=(),
                      planning_issue=None, split_meetings=True, admin_portfolio_epic_id,
                      split_standup=True, standup_routes=(), standup_issue=None,
                      pto_portfolio_epic_id=None):
    buckets = {}
    meetings = []
    seen_entries = set()
    unresolved = []
    excluded_pto_entry_ids = []
    records = work_time_records(records, pto_portfolio_epic_id)
    groups = group_source_entries(snapshot["entries"], snapshot["timezone"])
    for (day, description, _), entries in groups.items():
        if day != snapshot["work_date"]:
            raise ValueError("An entry falls outside the selected work date.")
        seconds = 0
        for entry in entries:
            entry_id = entry.raw["id"]
            if entry_id in seen_entries or entry.duration < 0:
                raise ValueError(f"Duplicate or running Toggl entry #{entry_id}.")
            seen_entries.add(entry_id)
            seconds += entry.duration
        if split_meetings and description == "Meetings":
            meetings.extend(entries)
            continue
        entry_ids = [entry.raw["id"] for entry in entries]
        if is_pto_source(description, pto_portfolio_epic_id):
            excluded_pto_entry_ids.extend(entry_ids)
            continue
        try:
            is_planning_split = split_planning and description == "Sprint Planning"
            is_scrum = description == STANDUP and split_standup
            share_field = share_source = None
            if is_scrum:
                if standup_issue or not standup_routes:
                    raise ValueError(standup_issue or "No qualifying work found for Daily Scrum.")
                routes = standup_routes
                share_field, share_source = "daily_scrum_seconds", "Daily Scrum"
            elif description == STANDUP:
                admin = ("PortfolioEpic", admin_portfolio_epic_id)
                routes = [(admin, STANDUP, [admin])]
            elif is_planning_split:
                if planning_issue:
                    raise ValueError(planning_issue)
                routes = sprint_planning_routes(planning_stories)
                share_field, share_source = "sprint_planning_seconds", "Sprint Planning"
            elif description == CODE_REVIEW_SESSION:
                routes = code_review_session_routes((name for _, name, _ in groups), assignables, tasks)
                share_field, share_source = "code_review_session_seconds", "Code Review Session"
            else:
                routes = [resolve_preview_source(description, assignables, tasks, admin_portfolio_epic_id=admin_portfolio_epic_id)]
        except ValueError as error:
            unresolved.append({"entry_ids": entry_ids, "seconds": seconds, "reason": str(error)})
            continue
        if pto_portfolio_epic_id is not None:
            routes = [route for route in routes if route[0] != ("PortfolioEpic", pto_portfolio_epic_id)]
            if not routes:
                excluded_pto_entry_ids.extend(entry_ids)
                continue
        for destination, label, chain in routes:
            legacy_label = None
            previous_task_label = None
            source_kind, source_id = chain[0]
            if not is_scrum and ((separate_tasks and source_kind == "Task") or source_kind == "Bug"
                    or (source_kind == "UserStory" and not is_planning_split)):
                if source_kind in ("Task", "Bug"):
                    legacy_label = label
                label = format_time_record_description(f"#{source_id} {tasks[source_id]['Name']}")
                if source_kind == "Task":
                    story_label = standard_story_task_description(tasks[source_id])
                    if story_label is not None:
                        previous_task_label, label = label, story_label
            task_key = source_id if is_scrum or (separate_tasks and source_kind == "Task") else None
            bucket = buckets.setdefault((destination, label, task_key), {
                "seconds": 0, "contributors": [], "links": set(),
                "legacy_label": legacy_label, "previous_task_label": previous_task_label,
            })
            for entry in entries:
                contributor = {"entry_id": entry.raw["id"], "chain": chain,
                               "allocated_seconds": str(Fraction(entry.duration, len(routes)))}
                if share_source:
                    contributor["source"] = share_source
                bucket["contributors"].append(contributor)
            share = Fraction(seconds, len(routes))
            if share_field:
                bucket[share_field] = bucket.get(share_field, 0) + share
            if source_kind in ("Task", "Bug", "UserStory", "Request"):
                bucket["links"].add((source_kind, source_id))
            bucket["seconds"] += share

    legacy_meetings_ids = set()
    if meetings:
        (_, epic_id), label = resolve_meetings_route("Meetings", admin_portfolio_epic_id)
        legacy_meetings_ids = {r["Id"] for r in records if match_portfolio_epic_record([r], epic_id, label)}
    rows = []
    planning_destination, planning_label = resolve_sprint_planning_route("Sprint Planning", admin_portfolio_epic_id)
    matched = set()
    ambiguous_matches = set()
    # Child records can carry their parent's Story link as well. That link
    # cannot identify a Story-level record, even if the Task was renamed.
    individual_kinds = ("Task", "Bug", "Request")
    day_item_ids = {i for bucket in buckets.values() for kind, i in bucket["links"] if kind in individual_kinds}
    item_targets = {}
    for rel in relations:
        target = rel["Outbound"]
        target_kind = (target.get("EntityType") or {}).get("Name") or target.get("ResourceType")
        if rel["RelationType"]["Name"] == "Relation" and (
            target_kind in individual_kinds or target["Id"] in day_item_ids
        ):
            item_targets.setdefault(rel["Inbound"]["Id"], set()).add(target["Id"])
    for (destination, label, task_key), bucket in buckets.items():
        kind, item_id = destination
        match = match_feature_record if kind == "Feature" else match_portfolio_epic_record
        admin_scrum = ("daily_scrum_seconds" in bucket and destination == ("PortfolioEpic", admin_portfolio_epic_id)
                       and bucket["contributors"][0]["chain"][0] == destination)
        try:
            proposed_fields = {kind: item_id}
            individual_ids = {i for entity, i in bucket["links"] if entity in individual_kinds}
            review_ids = set()
            # Older Preview versions could place this same work on its Portfolio Epic.
            # Surface that stored record before proposing the Feature-based replacement.
            if kind == "Feature":
                parents = {i for c in bucket["contributors"] for entity, i in c["chain"] if entity == "PortfolioEpic"}
                for r in records:
                    parent = (r.get("PortfolioEpic") or {}).get("Id")
                    if parent in parents and not r.get("Feature") and any(
                        match_portfolio_epic_record([r], parent, text)
                        for text in (label, bucket["legacy_label"]) if text
                    ):
                        review_ids.add(r["Id"])
            if bucket["legacy_label"] and bucket["legacy_label"] != label:
                for r in records:
                    children = item_targets.get(r["Id"], set())
                    if children & individual_ids:
                        if bucket["contributors"][0]["chain"][0][0] == "Task" and children - individual_ids:
                            review_ids.add(r["Id"])
                    elif match([r], item_id, bucket["legacy_label"]):
                        review_ids.add(r["Id"])
            standalone_planning = (destination, label) == (planning_destination, planning_label)
            if standalone_planning or "sprint_planning_seconds" in bucket:
                for r in records:
                    for field, matcher in (("Feature", match_feature_record), ("PortfolioEpic", match_portfolio_epic_record)):
                        ref = r.get(field)
                        if not ref or (standalone_planning and (field, ref["Id"]) == destination):
                            continue
                        if matcher([r], ref["Id"], planning_label):
                            review_ids.add(r["Id"])
            candidates = [r for r in records if r["Id"] not in review_ids and r["Id"] not in legacy_meetings_ids
                          and is_scrum_description(r.get("Description") or "") == ("daily_scrum_seconds" in bucket)]
            source_ids = {i for _, i in bucket["links"]}
            if source_ids and not individual_ids:
                candidates = [r for r in candidates if r["Id"] not in item_targets]
            related = [r for r in candidates if source_ids and existing_task_links(r["Id"], source_ids, relations)]
            if len(related) > 1:
                raise ValueError("Contributing work items link to multiple daily TimeRecords.")
            if related and (related[0].get(kind) or {}).get("Id") != item_id:
                raise ValueError(f"Related TimeRecord #{related[0]['Id']} has a different destination.")
            if related:
                record = related[0]
            elif admin_scrum:
                record = match_admin_scrum_record(candidates, item_id)
            elif bucket["previous_task_label"]:
                # A saved record may still carry the older Task-number description.
                labels = (label, bucket["previous_task_label"])
                matches = [r for r in candidates
                           if not (item_targets.get(r["Id"], set()) - {task_key})
                           and any(match([r], item_id, text) for text in labels)]
                if len(matches) > 1:
                    raise ValueError(f"Multiple daily TimeRecords match Task #{task_key}.")
                record = next(iter(matches), None)
            else:
                record = match(candidates, item_id, label)
            if record and item_targets.get(record["Id"], set()) - individual_ids:
                raise ValueError(f"TimeRecord #{record['Id']} links to a different Task, Bug, or Request.")
        except ValueError as error:
            unresolved.append({"entry_ids": [c["entry_id"] for c in bucket["contributors"]],
                               "reason": str(error)})
            continue
        record_id = None
        stored = None
        linked = set()
        if record is not None:
            record_id = record["Id"]
            if record_id in matched:
                ambiguous_matches.add(record_id)
            matched.add(record_id)
            stored = next((f.get("Value") for f in record["CustomFields"] if f["Name"] == "Hours"), None)
            linked = existing_task_links(record_id, source_ids, relations)
        missing = sorted(ref for ref in bucket["links"] if ref[1] not in linked)
        field_changes = [field for field, value in proposed_fields.items()
                         if record and (record.get(field) or {}).get("Id") != value]
        if admin_scrum and record and not descriptions_match(record["Description"], label):
            field_changes.append("Description")
        rows.append({
            "proposed_fields": proposed_fields,
            "field_changes": field_changes,
            "review_shared_record_ids": sorted(review_ids),
            "destination": destination, "description": label, "record_id": record_id,
            "stored_description": record["Description"] if record else None,
            "expected_relations": sorted(bucket["links"]),
            "allocated_seconds": bucket["seconds"], "stored_hours": stored,
            "missing_task_links": [i for entity, i in missing if entity == "Task"],
            "missing_relations": missing,
            "matched_by": ("relation" if related else "description") if record else None,
            "contributors": bucket["contributors"],
        })
        for field in ("sprint_planning_seconds", "daily_scrum_seconds", "code_review_session_seconds"):
            if field in bucket:
                rows[-1][field] = str(bucket[field])
    if ambiguous_matches:
        for row in rows:
            if row["record_id"] in ambiguous_matches:
                unresolved.append({"entry_ids": [c["entry_id"] for c in row["contributors"]],
                                   "reason": f"Multiple proposed records match TimeRecord #{row['record_id']}."})
        rows = [row for row in rows if row["record_id"] not in ambiguous_matches]
        matched.difference_update(ambiguous_matches)
    if meetings:
        allocate_meetings(meetings, rows, unresolved)
    total_units = 0
    for row in rows:
        hours = time_record_hours(row["allocated_seconds"], hours_decimal_places)
        total_units += int(Fraction(hours) * 10**hours_decimal_places)
        row["allocated_seconds"] = str(row["allocated_seconds"])
        row["expected_hours"] = format(hours, "f")
        stored = row["stored_hours"]
        row["hours_change_needed"] = stored is None or hours != Decimal(str(stored))
    return {"records": rows, "unresolved": unresolved, "review_meetings_record_ids": sorted(legacy_meetings_ids),
            "pto_portfolio_epic_id": pto_portfolio_epic_id, "excluded_pto_entry_ids": sorted(excluded_pto_entry_ids),
            "total_expected_hours": format(Decimal(f"{total_units}e-{hours_decimal_places}"), "f"),
            "unmatched_record_ids": [r["Id"] for r in records if r["Id"] not in matched]}
