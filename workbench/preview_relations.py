def existing_task_links(
    record_id: int,
    contributing_task_ids: set[int],
    relations: list[dict],
) -> set[int]:
    existing = set()

    for relation in relations:
        source_id = relation["Inbound"]["Id"]
        target_id = relation["Outbound"]["Id"]
        type_name = relation["RelationType"]["Name"]

        if (
            source_id == record_id
            and target_id in contributing_task_ids
            and type_name == "Relation"
        ):
            existing.add(target_id)

    return existing

def missing_task_links(
    contributing_task_ids: list[int],
    existing_task_ids: set[int],
) -> list[int]:
    return sorted(set(contributing_task_ids) - existing_task_ids)
