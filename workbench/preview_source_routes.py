"""Resolve a Toggl source to a direct destination and its contributor hierarchy."""
from workbench.preview_descriptions import CODE_REVIEW_TASK_NAMES, feature_record_description, format_time_record_description, task_record_description
from workbench.preview_hierarchy import direct_destination, work_item_chain
from workbench.preview_routing import resolve_meetings_route, resolve_sprint_planning_route
from workbench.preview_sources import parse_assignable_id
from workbench.standup import is_scrum_description


def work_item_route(kind, item):
    chain = work_item_chain(kind, item)
    return direct_destination(chain), task_record_description(item), chain


def code_review_session_routes(descriptions, assignables, tasks):
    """Use the same route as direct work, once per logged review Task ID."""
    routes = {}
    for description in descriptions:
        task_id = parse_assignable_id(description)
        if task_id in routes or is_scrum_description(description):
            continue
        item = assignables.get(task_id)
        if item is None:
            if description.removeprefix(f"#{task_id}").strip() in CODE_REVIEW_TASK_NAMES:
                raise ValueError(f"Code review session pending. Check the Targetprocess Task ID for {description!r}.")
            continue
        if item["EntityType"]["Name"] == "Task" and tasks[task_id]["Name"].strip() in CODE_REVIEW_TASK_NAMES:
            routes[task_id] = work_item_route("Task", tasks[task_id])
    if not routes:
        raise ValueError("Code review session pending. No Code Review or Code Reviews Task was logged on this date.")
    return list(routes.values())


def resolve_preview_source(description, assignables, tasks, *, admin_portfolio_epic_id):
    """Return the record destination, formatted description, and contributor hierarchy."""
    if description in ("Team check-in", "Annual training"):
        destination = ("PortfolioEpic", admin_portfolio_epic_id)
        return destination, description, [destination]
    if description == "Meetings":
        destination, label = resolve_meetings_route(description, admin_portfolio_epic_id)
        return destination, label, [destination]
    if description == "Sprint Planning":
        destination, label = resolve_sprint_planning_route(description, admin_portfolio_epic_id)
        return destination, label, [destination]

    item_id = parse_assignable_id(description)
    item = assignables.get(item_id)
    if item is None:
        raise ValueError(f"No supported route for {description!r}.")
    kind = item["EntityType"]["Name"]
    if kind in ("Feature", "PortfolioEpic"):
        destination = (kind, item_id)
        return destination, feature_record_description(item), [destination]
    if kind in ("Task", "Bug", "UserStory"):
        return work_item_route(kind, tasks[item_id])
    raise ValueError(f"No verified destination for {kind} #{item_id} on this date.")
