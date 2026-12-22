import unittest

from workbench.daily_preview import build_day_preview


class DailyPreviewTests(unittest.TestCase):
    def test_harris_training_groups_separately_on_the_configured_admin_epic(self):
        training = "Annual training"
        snapshot = {"work_date": "2026-11-18", "timezone": "UTC", "entries": [
            {"id": i, "start": "2026-11-18T12:00:00Z", "description": label, "duration": seconds}
            for i, label, seconds in [(1, training, 300), (2, training, 600), (3, "Team check-in", 60)]
        ]}
        records = [{"Id": 90, "PortfolioEpic": {"Id": 701}, "Description": training,
                    "CustomFields": [{"Name": "Hours", "Value": "0.25"}]}]
        result = build_day_preview(snapshot, records, {}, {}, [], admin_portfolio_epic_id=701)
        self.assertEqual(result["unresolved"], [])
        rows = {row["description"]: row for row in result["records"]}
        self.assertEqual(set(rows), {training, "Team check-in"})
        row = rows[training]
        self.assertEqual(row["proposed_fields"], {"PortfolioEpic": 701})
        self.assertEqual((row["record_id"], row["allocated_seconds"], row["expected_hours"]), (90, "900", "0.25"))
        self.assertFalse(row["hours_change_needed"])
        self.assertEqual(row["expected_relations"], [])

    def test_individual_touchbase_matches_its_own_record_on_the_configured_admin_epic(self):
        snapshot = {"work_date": "2026-11-17", "timezone": "UTC", "entries": [
            {"id": 10, "start": "2026-11-17T12:00:00Z", "description": "Team check-in", "duration": 1912},
        ]}
        records = [
            {"Id": 90, "PortfolioEpic": {"Id": 700}, "Description": "Team check-in", "CustomFields": []},
            {"Id": 91, "PortfolioEpic": {"Id": 701}, "Description": "Other admin work", "CustomFields": []},
            {"Id": 92, "PortfolioEpic": {"Id": 701}, "Description": "Team check-in",
             "CustomFields": [{"Name": "Hours", "Value": "0.54"}]},
        ]
        result = build_day_preview(snapshot, records, {}, {}, [], admin_portfolio_epic_id=701)
        self.assertEqual(result["unresolved"], [])
        row, = result["records"]
        self.assertEqual((row["record_id"], row["description"], row["allocated_seconds"]),
                         (92, "Team check-in", "1912"))
        self.assertEqual(row["proposed_fields"], {"PortfolioEpic": 701})
        self.assertEqual(row["expected_relations"], [])
        self.assertFalse(row["hours_change_needed"])

    def test_standard_tasks_use_story_text_but_keep_distinct_task_relations(self):
        names = ["Development", "Code Review", "Code Reviews", "Bug Fixes", "QA Testing", "Development", "Development tools"]
        story = {"Id": 100, "Name": "Attendee's status", "Feature": {"Id": 200}}
        tasks = {i: {"Id": i, "Name": name, "UserStory": story} for i, name in enumerate(names, 1)}
        items = {i: {"EntityType": {"Name": "Task"}} for i in tasks}
        snapshot = {"work_date": "2026-11-12", "timezone": "UTC", "entries": [
            {"id": i, "description": f"#{i} Work", "start": "2026-11-12T12:00:00Z", "duration": 60}
            for i in tasks
        ]}
        records = [{"Id": 81, "Description": "Renamed", "Feature": {"Id": 200}, "CustomFields": []},
                   {"Id": 82, "Description": "<div>#2 Code Review</div>", "Feature": {"Id": 200}, "CustomFields": []}]
        relations = [{"Inbound": {"Id": 81}, "Outbound": {"Id": 1}, "RelationType": {"Name": "Relation"}}]
        result = build_day_preview(snapshot, records, items, tasks, relations, admin_portfolio_epic_id=300)
        self.assertEqual(result["unresolved"], [])
        rows = result["records"]
        self.assertEqual([r["description"] for r in rows],
                         [f"#100 Attendee's status | {name}" for name in names[:-1]] + ["#7 Development tools"])
        self.assertEqual([r["record_id"] for r in rows], [81, 82, None, None, None, None, None])
        self.assertEqual([r["missing_relations"] for r in rows], [[]] + [[("Task", i)] for i in range(2, 8)])

    def test_shared_meetings_group_rounding_and_unmatched_records(self):
        entries = [
            {"id": i, "start": "2026-11-11T12:00:00Z", "description": "Meetings",
             "duration": i, "project_id": i}
            for i in (1, 35)
        ]
        snapshot = {"timezone": "UTC", "work_date": "2026-11-11", "entries": entries}
        result = build_day_preview(snapshot, [{"Id": 77}], {}, {}, [],
                                   admin_portfolio_epic_id=790, planning_feature_id=None, split_meetings=False)
        row, = result["records"]
        self.assertEqual(row["expected_hours"], "0.01")
        self.assertIsNone(row["record_id"])
        self.assertEqual(row["proposed_fields"], {"PortfolioEpic": 790})
        self.assertTrue(row["hours_change_needed"])
        self.assertEqual([c["entry_id"] for c in row["contributors"]], [1, 35])
        self.assertEqual(result["unmatched_record_ids"], [77])

    def test_child_relation_matches_renamed_record_and_completes_its_links(self):
        for kind in ("Task", "Bug"):
            with self.subTest(kind=kind):
                item = {"Id": 1, "Name": "Work", "UserStory": {"Id": 2, "Name": "Story"}}
                feature = {"Id": 3, "PortfolioEpic": {"Id": 4}}
                if kind == "Bug":
                    item["Feature"] = feature
                else:
                    item["UserStory"]["Feature"] = feature
                snapshot = {"timezone": "UTC", "work_date": "2026-11-11", "entries": [
                    {"id": 10, "start": "2026-11-11T12:00:00Z", "description": "#1 Work", "duration": 60}
                ]}
                records = [{"Id": 9, "Feature": feature, "Description": "Renamed", "CustomFields": []}]
                relations = [{"Inbound": {"Id": 9}, "Outbound": {"Id": 1}, "RelationType": {"Name": "Relation"}}]
                result = build_day_preview(snapshot, records, {1: {"EntityType": {"Name": kind}}},
                                           {1: item}, relations, admin_portfolio_epic_id=790, planning_feature_id=None)
                row, = result["records"]
                self.assertEqual((row["record_id"], row["matched_by"]), (9, "relation"))
                self.assertEqual(row["stored_description"], "Renamed")
                self.assertEqual(row["expected_relations"], [(kind, 1)])
                self.assertEqual(row["proposed_fields"], {"Feature": 3})
                self.assertEqual(row["field_changes"], [])
                self.assertEqual(row["missing_relations"], [])
                self.assertEqual(row["contributors"][0]["chain"],
                                 [(kind, 1), ("UserStory", 2), ("Feature", 3), ("PortfolioEpic", 4)])

    def test_direct_entities_need_no_outbound_relation(self):
        for kind in ("Feature", "PortfolioEpic"):
            with self.subTest(kind=kind):
                row, = self.work_item_preview(kind)["records"]
                self.assertEqual(row["destination"], (kind, 1))
                self.assertIsNone(row["stored_description"])
                self.assertEqual(row["expected_relations"], [])
                self.assertEqual(row["proposed_fields"], {kind: 1})
                self.assertEqual(row["missing_relations"], [])

    def work_item_preview(self, kind, records=(), relations=()):
        snapshot = {"timezone": "UTC", "work_date": "2026-11-10", "entries": [
            {"id": 10, "start": "2026-11-10T12:00:00Z", "description": "#1 Work", "duration": 60}
        ]}
        item = {"Id": 1, "Name": "Work", "EntityType": {"Name": kind},
                "Feature": {"Id": 3, "PortfolioEpic": {"Id": 4}}}
        return build_day_preview(snapshot, records, {1: item}, {1: item}, relations,
                                 admin_portfolio_epic_id=790, planning_feature_id=None)

    def test_story_relation_matches_only_story_record_even_when_task_shares_story(self):
        records = [{"Id": i, "Description": "Renamed", "Feature": {"Id": 3}, "CustomFields": []}
                   for i in (70, 80)]
        relations = [{"Inbound": {"Id": record},
                      "Outbound": {"Id": entity, "ResourceType": "General", "EntityType": {"Name": kind}},
                      "RelationType": {"Name": "Relation"}}
                     for record, entity, kind in [(70, 1, "UserStory"), (80, 1, "UserStory"), (80, 29, "Task")]]
        result = self.work_item_preview("UserStory", records, relations)
        row, = result["records"]
        self.assertEqual((row["record_id"], row["matched_by"]), (70, "relation"))
        self.assertEqual(row["proposed_fields"], {"Feature": 3})
        self.assertEqual(row["missing_relations"], [])
        self.assertEqual(result["unmatched_record_ids"], [80])
        new_row, = self.work_item_preview("UserStory")["records"]
        self.assertIsNone(new_row["stored_description"])
        self.assertEqual(new_row["expected_relations"], [("UserStory", 1)])
        self.assertEqual(new_row["missing_relations"], [("UserStory", 1)])

    def test_bugs_under_one_story_keep_their_individual_records(self):
        story = {"Id": 3, "Name": "Story", "Feature": {"Id": 4}}
        bugs = {i: {"Id": i, "Name": "Same name", "UserStory": story} for i in (1, 2)}
        items = {i: {"EntityType": {"Name": "Bug"}} for i in bugs}
        snapshot = {"timezone": "UTC", "work_date": "2026-11-11", "entries": [
            {"id": i, "start": "2026-11-11T12:00:00Z", "description": f"#{i} Work", "duration": 60}
            for i in bugs
        ]}
        rows = build_day_preview(snapshot, [], items, bugs, [], admin_portfolio_epic_id=790,
                                 planning_feature_id=None)["records"]
        self.assertEqual([r["missing_relations"] for r in rows],
                         [[("Bug", 1)], [("Bug", 2)]])

    def test_old_portfolio_epic_record_is_flagged_before_replacing_it(self):
        result = self.work_item_preview("Bug", [{"Id": 90, "PortfolioEpic": {"Id": 4},
                                                "Description": "<div>Work</div>", "CustomFields": []}])
        row, = result["records"]
        self.assertEqual(row["proposed_fields"], {"Feature": 3})
        self.assertEqual(row["review_shared_record_ids"], [90])

    def test_per_task_plan_keeps_shared_record_for_review_and_can_regroup(self):
        story = {"Id": 20, "Name": "Planning", "Feature": {"Id": 30}}
        tasks = {i: {"Id": i, "Name": "Same name", "UserStory": story} for i in (1, 2, 3)}
        items = {i: {"EntityType": {"Name": "Task"}} for i in tasks}
        entries = [{"id": n, "start": "2026-11-11T12:00:00Z", "description": f"#{i} Work",
                    "duration": 360} for n, i in enumerate([1, 1, 2, 3], 1)]
        snapshot = {"timezone": "UTC", "work_date": "2026-11-11", "entries": entries}
        records = [{"Id": 9, "Feature": {"Id": 30}, "Description": "<div>#20 Planning</div>",
                    "CustomFields": []}]
        args = dict(admin_portfolio_epic_id=790, planning_feature_id=None)
        rows = build_day_preview(snapshot, records, items, tasks, [], **args)["records"]
        self.assertEqual([r["expected_hours"] for r in rows], ["0.20", "0.10", "0.10"])
        self.assertEqual([r["missing_relations"] for r in rows], [[("Task", 1)], [("Task", 2)], [("Task", 3)]])
        self.assertTrue(all(r["record_id"] is None and r["review_shared_record_ids"] == [9] for r in rows))
        shared, = build_day_preview(snapshot, records, items, tasks, [], separate_tasks=False, **args)["records"]
        self.assertEqual((shared["record_id"], shared["expected_hours"]), (9, "0.40"))
        self.assertEqual(shared["missing_relations"], [("Task", 1), ("Task", 2), ("Task", 3)])
