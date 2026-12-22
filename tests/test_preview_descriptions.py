import unittest

from workbench.preview_descriptions import (
    feature_record_description,
    format_time_record_description,
    task_record_description,
)

class PreviewDescriptionTests(unittest.TestCase):
    def test_direct_feature_description_uses_trimmed_feature_name(self):
        feature = {"Id": 301, "Name": "  New Email Updates  "}

        self.assertEqual(
            feature_record_description(feature),
            "New Email Updates",
        )

    def test_keeps_each_nonblank_line_as_plain_text(self):
        description = "  #201 Sprint Planning  \r\n   \r\n  Review & estimates  "

        self.assertEqual(
            format_time_record_description(description),
            "#201 Sprint Planning\nReview & estimates",
        )

    def test_task_record_description_uses_parent_story_id_and_name(self):
        task = {
            "Id": 101,
            "Name": "Sprint Planning - Session 1",
            "UserStory": {"Id": 201, "Name": "  Sprint Planning  "},
        }

        self.assertEqual(
            task_record_description(task),
            "#201 Sprint Planning",
        )

    def test_task_record_description_uses_task_name_when_story_is_missing(self):
        task = {"Id": 101, "Name": "Sprint Planning - Session 1", "UserStory": None}

        self.assertEqual(
            task_record_description(task),
            "Sprint Planning - Session 1",
        )
