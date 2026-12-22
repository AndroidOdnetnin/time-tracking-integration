import unittest

from workbench.preview_hierarchy import task_chain


class PreviewHierarchyTests(unittest.TestCase):
    def test_task_chain_follows_the_feature_through_its_epic(self):
        task = {
            "Id": 101,
            "UserStory": {
                "Id": 201,
                "Feature": {
                    "Id": 301,
                    "PortfolioEpic": None,
                    "Epic": {"Id": 401, "PortfolioEpic": {"Id": 501}},
                },
            },
        }

        self.assertEqual(task_chain(task), [
            ("Task", 101),
            ("UserStory", 201),
            ("Feature", 301),
            ("Epic", 401),
            ("PortfolioEpic", 501),
        ])

    def test_task_chain_follows_a_direct_portfolio_epic_link(self):
        task = {
            "Id": 101,
            "UserStory": {
                "Id": 201,
                "Feature": {
                    "Id": 301,
                    "Epic": None,
                    "PortfolioEpic": {"Id": 501},
                },
            },
        }

        self.assertEqual(
            task_chain(task),
            [
                ("Task", 101),
                ("UserStory", 201),
                ("Feature", 301),
                ("PortfolioEpic", 501),
            ],
        )

    def test_task_chain_stops_at_user_story_when_feature_is_missing(self):
        task = {
            "Id": 101,
            "UserStory": {"Id": 201, "Feature": None},
        }

        self.assertEqual(task_chain(task), [("Task", 101), ("UserStory", 201)])

    def test_task_chain_keeps_task_when_user_story_is_missing(self):
        task = {"Id": 101, "UserStory": None}

        self.assertEqual(task_chain(task), [("Task", 101)])
