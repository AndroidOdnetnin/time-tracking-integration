import unittest

from workbench.preview_matching import match_feature_record


class PreviewMatchingTests(unittest.TestCase):
    def test_matches_feature_and_description_even_when_hours_differ(self):
        records = [
            {
                "Id": 901,
                "Feature": {"Id": 301},
                "Description": "Backlog review",
                "CustomFields": [{"Name": "Hours", "Value": 4.49}],
            },
            {
                "Id": 902,
                "Feature": {"Id": 301},
                "Description": "Sprint planning",
                "CustomFields": [{"Name": "Hours", "Value": 4.48}],
            },
            {
                "Id": 903,
                "Feature": {"Id": 302},
                "Description": "Sprint planning",
                "CustomFields": [{"Name": "Hours", "Value": 4.49}],
            },
        ]

        matched = match_feature_record(
            records, feature_id=301, description="Sprint planning"
        )

        self.assertEqual(matched, records[1])

    def test_returns_none_when_no_record_matches_both_fields(self):
        records = [
            {"Id": 901, "Feature": {"Id": 301}, "Description": "Backlog review"},
            {"Id": 902, "Feature": {"Id": 302}, "Description": "Sprint planning"},
            {"Id": 903, "Feature": None, "Description": "Sprint planning"},
        ]

        matched = match_feature_record(
            records, feature_id=301, description="Sprint planning"
        )

        self.assertIsNone(matched)

    def test_reports_ambiguity_when_two_records_match(self):
        records = [
            {"Id": 901, "Feature": {"Id": 301}, "Description": "Sprint planning"},
            {"Id": 902, "Feature": {"Id": 301}, "Description": "Sprint planning"},
        ]

        with self.assertRaisesRegex(ValueError, "Multiple matching TimeRecords"):
            match_feature_record(
                records, feature_id=301, description="Sprint planning"
            )

    def test_matches_generated_description_to_stored_html_entities(self):
        record = {
            "Id": 900,
            "Feature": {"Id": 301},
            "Description": "<div>&#35;201 Planning&#58; Sprint 47</div>",
        }

        matched = match_feature_record(
            [record],
            feature_id=301,
            description="#201 Planning: Sprint 47",
        )

        self.assertEqual(matched, record)

    def test_matches_meetings_by_portfolio_epic_and_description(self):
        from workbench.preview_matching import match_portfolio_epic_record
        from workbench.preview_routing import resolve_meetings_route

        (_, epic_id), description = resolve_meetings_route("Meetings", 790)
        stored_description = (
            "<div>Internal Meetings</div>"
            "<div>Team support</div>"
        )
        records = [
            {"Id": 901, "PortfolioEpic": {"Id": 790}, "Description": "Other work"},
            {"Id": 902, "PortfolioEpic": {"Id": 999}, "Description": stored_description},
            {"Id": 903, "PortfolioEpic": {"Id": 790}, "Description": stored_description},
        ]

        matched = match_portfolio_epic_record(records, epic_id, description)

        self.assertEqual(matched, records[2])

    def test_direct_feature_scrum_matches_targetprocess_encoded_separator(self):
        label = "#301 Development | Daily Scrum"
        stored = {"Id": 900, "Feature": {"Id": 301},
                  "Description": "&#35;301 Development &#124; Daily Scrum"}
        ordinary = {**stored, "Id": 901, "Description": "&#35;301 Development"}
        self.assertEqual(match_feature_record([ordinary, stored], 301, label), stored)
        self.assertIsNone(match_feature_record([stored], 302, label))
        with self.assertRaisesRegex(ValueError, "Multiple matching TimeRecords"):
            match_feature_record([stored, {**stored, "Id": 902, "Description": label}], 301, label)

    def test_wrapped_and_plain_multiline_records_remain_ambiguous(self):
        label = "#201 Planning\nReview & estimates"
        wrapped = {"Id": 900, "Feature": {"Id": 301},
                   "Description": "<div>&#35;201 Planning</div><div>Review &amp; estimates</div>"}
        plain = {**wrapped, "Id": 901, "Description": label.replace("\n", "\r\n")}
        self.assertEqual(match_feature_record([wrapped], 301, label), wrapped)
        self.assertIsNone(match_feature_record([wrapped], 301, label.replace("\n", "")))
        with self.assertRaisesRegex(ValueError, "Multiple matching TimeRecords"):
            match_feature_record([wrapped, plain], 301, label)
