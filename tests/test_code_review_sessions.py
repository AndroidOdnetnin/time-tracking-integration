from fractions import Fraction
from unittest import TestCase

from workbench.daily_preview import build_day_preview


SESSION = "Team code review"


class CodeReviewSessionTests(TestCase):
    def setUp(self):
        self.story = {"Id": 50, "Name": "Story", "Feature": {"Id": 70}}
        self.tasks = {i: {"Id": i, "Name": name, "UserStory": self.story} for i, name in
                      [(1, "Code Review"), (2, "Code Reviews"), (3, "Development"), (4, "Code Review Guidelines")]}
        self.items = {i: {"EntityType": {"Name": "Task"}} for i in self.tasks}

    def preview(self, entries, records=(), relations=(), **options):
        saved = {"work_date": "2026-12-01", "timezone": "UTC", "entries": [
            {"id": i, "description": name, "duration": seconds, "start": "2026-12-01T12:00:00Z"}
            for i, (name, seconds) in enumerate(entries, 1)]}
        return build_day_preview(saved, records, self.items, self.tasks, relations,
                                 admin_portfolio_epic_id=700, **options)

    def test_each_distinct_review_task_gets_one_exact_share_of_every_session(self):
        day = self.preview([(SESSION, 344), ("#1 Code Review", 80), ("#2 Code Reviews", 5),
                            ("#1 Code Review", 10), ("#3 Development", 70), (SESSION, 1),
                            ("#4 Code Review Guidelines", 20)])
        self.assertEqual(day["unresolved"], [])
        rows = {r["expected_relations"][0][1]: r for r in day["records"]}
        self.assertEqual(set(rows), {1, 2, 3, 4})
        for task in (1, 2):
            self.assertEqual(rows[task]["code_review_session_seconds"], "345/2")
            shares = [(c["entry_id"], c["allocated_seconds"], c["chain"][0])
                      for c in rows[task]["contributors"] if c.get("source") == "Code Review Session"]
            self.assertEqual(shares, [(1, "172", ("Task", task)), (6, "1/2", ("Task", task))])
        self.assertEqual([r["allocated_seconds"] for r in (rows[1], rows[2], rows[3], rows[4])],
                         ["525/2", "355/2", "70", "20"])
        self.assertNotIn("code_review_session_seconds", rows[3])
        self.assertNotIn("code_review_session_seconds", rows[4])

    def test_session_updates_the_task_record_before_meetings_and_final_hours(self):
        record = {"Id": 90, "Description": "Older name", "Feature": {"Id": 70},
                  "CustomFields": [{"Name": "Hours", "Value": "0.01"}]}
        link = {"Inbound": {"Id": 90}, "Outbound": {"Id": 1, "EntityType": {"Name": "Task"}},
                "RelationType": {"Name": "Relation"}}
        entries = [("Meetings", 9), ("#3 Development", 36), (SESSION, 35), ("#1 Code Review", 1)]
        for hours, change in [("0.01", True), ("0.02", False)]:
            record["CustomFields"][0]["Value"] = hours
            day = self.preview(entries, [record], [link])
            self.assertEqual(day["unresolved"], [])
            review, = [r for r in day["records"] if r["record_id"] == 90]
            self.assertEqual((review["matched_by"], review["expected_hours"], review["hours_change_needed"]),
                             ("relation", "0.02", change))
            self.assertEqual((review["code_review_session_seconds"], review["meetings_seconds"]), ("35", "9/2"))
            self.assertEqual(sum(Fraction(r["allocated_seconds"]) for r in day["records"]), 81)

    def test_a_scrum_share_on_a_review_task_is_not_same_day_review_work(self):
        route = (("Feature", 70), "#50 Story | Code Reviews | Daily Scrum",
                 [("Task", 2), ("UserStory", 50), ("Feature", 70)])
        day = self.preview([("Team standup", 30), (SESSION, 344)], standup_routes=[route])
        row, = day["records"]
        self.assertEqual(row["allocated_seconds"], "30")
        issue, = day["unresolved"]
        self.assertEqual((issue["entry_ids"], issue["seconds"]), ([2], 344))
        self.assertIn("Code Reviews", issue["reason"])

    def test_an_unroutable_review_task_keeps_all_session_seconds_pending(self):
        self.tasks[2].pop("UserStory")
        day = self.preview([("#1 Code Review", 30), ("#2 Code Reviews", 60), (SESSION, 344)])
        row, = day["records"]
        self.assertEqual(row["allocated_seconds"], "30")
        session_issue, = [i for i in day["unresolved"] if i["entry_ids"] == [3]]
        self.assertIn("#2", session_issue["reason"])
