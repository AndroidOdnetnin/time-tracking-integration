from copy import deepcopy
from fractions import Fraction
from unittest import TestCase

from cli.__main__ import summarize
from example_day import snapshot
from demo import Demo, ReviewConflict


class Walkthrough(TestCase):
    def test_cli_holds_a_day_instead_of_skipping_the_last_timer(self):
        rows, pending = summarize(snapshot()["entries"])
        self.assertEqual(pending, ["Schedule handoff"])
        self.assertEqual(sum(h for _, h in rows), 7)
        rows, pending = summarize(snapshot()["entries"], include_handoff=True)
        self.assertFalse(pending)
        self.assertEqual(sum(h for _, h in rows), 8)

    def test_unresolved_then_corrected(self):
        day = Demo()
        result = day.preview()
        self.assertEqual(result["pendingSeconds"], 3600)
        self.assertEqual(result["trackedSeconds"], 28800)
        self.assertIsNone(result["review"])
        self.assertEqual(result["stored"], "5.00")
        review = day.map_entry(406, result["version"])
        self.assertEqual(review["expected"], "8.00")
        self.assertEqual(sum(Fraction(r["allocated_seconds"]) for r in review["rows"]), 28800)
        self.assertCountEqual([r["action"] for r in review["rows"]],
                              ["create", "create", "update", "update", "match", "match"])
        self.assertTrue(review["review"])
        shares = [row["code_review_session_seconds"] for row in review["rows"]
                  if "code_review_session_seconds" in row]
        self.assertEqual(shares, ["900", "900"])

    def test_apply_verifies_and_cannot_double_count(self):
        day = Demo()
        preview = day.map_entry(406, day.preview()["version"])
        token = preview["review"]
        after = day.apply(token)
        self.assertEqual(after["verified"], 4)
        self.assertEqual(after["stored"], "8.00")
        self.assertIsNone(after["review"])
        self.assertTrue(all(r["action"] == "match" for r in after["rows"]))
        with self.assertRaises(ReviewConflict):
            day.apply(token)

    def test_external_change_prevents_stale_apply_and_requires_fresh_review(self):
        day = Demo()
        token = day.map_entry(406, day.preview()["version"])["review"]
        day.outside_edit(token)
        before = deepcopy(day.records)
        with self.assertRaises(ReviewConflict):
            day.apply(token)
        self.assertEqual(day.records, before)
        fresh = day.preview()
        self.assertEqual(fresh["stored"], "5.25")
        self.assertEqual(day.apply(fresh["review"])["stored"], "8.00")

    def test_reset_and_expiry_retire_the_old_approval(self):
        clock = [0]
        day = Demo(clock=lambda: clock[0])
        first = day.map_entry(406, day.preview()["version"])
        clock[0] = 310
        with self.assertRaises(ReviewConflict):
            day.apply(first["review"])
        next_token = day.preview()["review"]
        day.reset()
        with self.assertRaises(ReviewConflict):
            day.apply(next_token)
        with self.assertRaises(ReviewConflict):
            day.map_entry(406, first["version"])

    def test_another_route_combines_contributors(self):
        day = Demo()
        mapped = day.map_entry(401, day.preview()["version"])
        self.assertEqual(len(mapped["rows"]), 5)
        self.assertEqual(day.apply(mapped["review"])["stored"], "8.00")

    def test_other_ids_cannot_be_used_as_destinations(self):
        day = Demo()
        with self.assertRaises(ValueError):
            day.map_entry(999, day.preview()["version"])

    def test_failed_verification_leaves_every_record_intact(self):
        from unittest.mock import patch
        day = Demo()
        token = day.map_entry(406, day.preview()["version"])["review"]
        original = deepcopy(day.records)
        calculate = day._preview

        def simulate_readback(records):
            result = calculate(records)
            if records is not day.records:
                result["records"][0]["hours_change_needed"] = True
            return result

        with patch.object(day, "_preview", side_effect=simulate_readback):
            with self.assertRaisesRegex(ReviewConflict, "Verification failed"):
                day.apply(token)
        self.assertEqual(day.records, original)

    def test_only_the_latest_preview_can_authorize_a_change(self):
        day = Demo()
        first = day.map_entry(406, day.preview()["version"])
        second = day.preview()
        with self.assertRaises(ReviewConflict):
            day.apply(first["review"])
        self.assertEqual(day.apply(second["review"])["verified"], 4)
