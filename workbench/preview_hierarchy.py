def direct_destination(chain: list[tuple[str, int]]) -> tuple[str, int]:
    """TimeRecords accept one direct work item, with Feature taking precedence."""
    for kind in ("Feature", "PortfolioEpic"):
        for ref in chain:
            if ref[0] == kind:
                return ref
    kind, item_id = chain[0]
    raise ValueError(f"{kind} #{item_id} has no Feature or Portfolio Epic destination.")


def task_chain(task: dict) -> list[tuple[str, int]]:
    return work_item_chain("Task", task)


def work_item_chain(kind: str, item: dict) -> list[tuple[str, int]]:
    chain = [(kind, item["Id"])]
    story = item.get("UserStory") or {}
    if story:
        chain.append(("UserStory", story["Id"]))
    direct = item.get("Feature")
    inherited = story.get("Feature")
    if direct and inherited and direct["Id"] != inherited["Id"]:
        raise ValueError(f"{kind} #{item['Id']} and its User Story reference different Features.")
    feature = direct or inherited
    if feature is None:
        return chain
    chain.append(("Feature", feature["Id"]))

    epic = feature.get("Epic")
    portfolio_epic = feature.get("PortfolioEpic")
    if epic is not None:
        chain.append(("Epic", epic["Id"]))
        if portfolio_epic is None:
            portfolio_epic = epic.get("PortfolioEpic")

    if portfolio_epic is not None:
        chain.append(("PortfolioEpic", portfolio_epic["Id"]))

    return chain
