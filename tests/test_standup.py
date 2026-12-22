from datetime import date
from itertools import islice
import unittest

from workbench.standup import previous_dates, qualifying_entries, scrum_description


class StandupHistoryTests(unittest.TestCase):
    def test_search_visits_each_prior_date_across_weekends_and_years(self):
        dates = previous_dates(date(2027, 1, 1))
        self.assertEqual(list(islice(dates, 7)), [date(2026, 12, day) for day in range(31, 24, -1)])
        self.assertEqual(list(previous_dates(date(1, 1, 2))), [date.min])

    def test_history_excludes_scrum_and_distributed_meetings(self):
        entries = [{"description": name} for name in (
            "Team standup", "#7 Story | Development | Daily Scrum", "Team code review",
            "Meetings", "#7 Code Reviews")]
        self.assertEqual(qualifying_entries(entries, split_meetings=True), entries[4:])
        self.assertEqual(qualifying_entries(entries, split_meetings=False), entries[3:])

    def test_scrum_description_preserves_standard_task_story_format(self):
        task = {"Id": 8, "Name": "Development", "UserStory": {"Id": 7, "Name": "Story"}}
        self.assertEqual(scrum_description("Task", task), "#7 Story | Development | Daily Scrum")
        self.assertEqual(scrum_description("Bug", task), "#8 Development | Daily Scrum")
