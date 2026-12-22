import unittest

from workbench.preview_source_routes import resolve_preview_source


class SourceRouteTests(unittest.TestCase):
    def test_task_keeps_hierarchy_when_routed_to_feature(self):
        task = {"Id": 1, "Name": "Work", "UserStory": {"Id": 2, "Name": "Story", "Feature": {"Id": 3}}}
        result = resolve_preview_source(
            "#1 Work", {1: {"EntityType": {"Name": "Task"}}}, {1: task}, admin_portfolio_epic_id=701,
        )
        self.assertEqual(result, (("Feature", 3), "#2 Story",
                                  [("Task", 1), ("UserStory", 2), ("Feature", 3)]))

    def test_unknown_description_stops_preview(self):
        with self.assertRaisesRegex(ValueError, "No supported route"):
            resolve_preview_source("Unknown", {}, {}, admin_portfolio_epic_id=701)
