import unittest

from workbench.preview_routing import resolve_meetings_route, resolve_sprint_planning_route


class PreviewRoutingTests(unittest.TestCase):
    def test_meetings_routes_to_administration_with_its_two_line_description(self):
        destination, description = resolve_meetings_route("Meetings", 790)

        self.assertEqual(destination, ("PortfolioEpic", 790))
        self.assertEqual(
            description,
            "Internal Meetings\nTeam support",
        )

    def test_standalone_sprint_planning_uses_administration_and_its_three_line_description(self):
        destination, description = resolve_sprint_planning_route("Sprint Planning", 790)

        self.assertEqual(destination, ("PortfolioEpic", 790))
        self.assertEqual(
            description,
            "Sprint Planning\nBacklog review\nTime entry",
        )
