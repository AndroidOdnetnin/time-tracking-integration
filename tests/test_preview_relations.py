import unittest

from workbench.preview_relations import existing_task_links, missing_task_links


class PreviewRelationTests(unittest.TestCase):
    def test_proposes_each_missing_task_link_once(self):
        contributing_task_ids = [101, 102, 101, 103]
        existing_task_ids = {102}

        proposed = missing_task_links(contributing_task_ids, existing_task_ids)

        self.assertCountEqual(proposed, [101, 103])

    def test_existing_link_must_match_record_direction_type_and_task(self):
        def relation(source_id, target_id, type_name="Relation"):
            return {
                "Inbound": {"Id": source_id},
                "Outbound": {"Id": target_id},
                "RelationType": {"Name": type_name},
            }

        stored = [
            relation(900, 101),               # Matching link
            relation(901, 102),               # Different TimeRecord
            relation(103, 900),               # Reverse direction
            relation(900, 104, "Dependency"), # Different relation type
            relation(900, 999),               # Outside the contributing Task IDs
        ]

        existing = existing_task_links(
            record_id=900,
            contributing_task_ids={101, 102, 103, 104},
            relations=stored,
        )

        self.assertEqual(existing, {101})

    def test_proposals_reflect_the_relations_present_on_each_read(self):
        record_id = 900
        contributors = [101, 102, 103]

        def proposed_links(stored_relations):
            existing = existing_task_links(
                record_id=record_id,
                contributing_task_ids=set(contributors),
                relations=stored_relations,
            )
            return missing_task_links(contributors, existing)

        self.assertEqual(proposed_links([]), [101, 102, 103])

        stored = [{
            "Inbound": {"Id": record_id},
            "Outbound": {"Id": 102},
            "RelationType": {"Name": "Relation"},
        }]
        self.assertEqual(proposed_links(stored), [101, 103])
