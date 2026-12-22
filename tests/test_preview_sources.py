import unittest
from fractions import Fraction

from workbench.preview_sources import (
    group_source_seconds,
    parse_assignable_id,
    time_record_hours,
    group_source_entries,
)
class PreviewSourceTests(unittest.TestCase):
    def test_reads_only_a_leading_work_item_id(self):
        cases = [
            ("  #101 Sprint Planning - Session 1", 101),
            ("#202 Development", 202),
            ("Sprint Planning", None),
            ("Follow up on #101", None),
            ("#101abc", None),
        ]

        for description, expected in cases:
            with self.subTest(description=description):
                self.assertEqual(parse_assignable_id(description), expected)

    def test_groups_seconds_by_local_date_description_and_project(self):
        def entry(start, description, project_id, duration):
            return {
                "start": start,
                "description": description,
                "project_id": project_id,
                "duration": duration,
            }

        entries = [
            entry("2026-11-11T15:00:00Z", "Meetings", 10, 1200),
            entry("2026-11-12T05:30:00Z", " Meetings ", 10, 180),
            entry("2026-11-11T18:00:00Z", "Meetings", 20, 300),
            entry("2026-11-12T06:00:00Z", "Meetings", 10, 60),
        ]

        grouped = group_source_seconds(entries, "America/Chicago")

        self.assertEqual(grouped, {
            ("2026-11-11", "Meetings", 10): 1380,
            ("2026-11-11", "Meetings", 20): 300,
            ("2026-11-12", "Meetings", 10): 60,
        })

    def test_rounds_final_hours_up_to_hundredths(self):
        cases = [
            (1418, "0.40"),
            (5544, "1.54"),
            (Fraction(100, 3), "0.01"),
            (Fraction(108001, 3000), "0.02"),
        ]

        for seconds, expected_hours in cases:
            with self.subTest(seconds=seconds):
                self.assertEqual(str(time_record_hours(seconds)), expected_hours)

    def test_final_precision_can_change_without_changing_allocated_seconds(self):
        seconds = Fraction(100, 3)
        for places, expected in [(0, "1"), (2, "0.01"), (4, "0.0093"), (6, "0.009260")]:
            self.assertEqual(format(time_record_hours(seconds, places), "f"), expected)

    def test_rounds_up_only_above_an_exact_hundredth(self):
        for seconds, expected in [(0, "0.00"), (5040, "1.40"), (Fraction(5040001, 1000), "1.41")]:
            with self.subTest(seconds=seconds):
                self.assertEqual(str(time_record_hours(seconds)), expected)

    def test_group_retains_each_contributing_toggl_entry(self):
        entries = [
            {
                "id": 11,
                "start": "2026-11-11T15:00:00Z",
                "description": "Meetings",
                "project_id": 20,
                "duration": 1221,
            },
            {
                "id": 12,
                "start": "2026-11-11T20:00:00Z",
                "description": "Meetings",
                "project_id": 20,
                "duration": 197,
            },
        ]

        groups = group_source_entries(entries, "America/Chicago")
        meetings = groups[("2026-11-11", "Meetings", 20)]

        self.assertCountEqual(
            [(entry.raw["id"], entry.duration) for entry in meetings],
            [(11, 1221), (12, 197)],
        )
