from workbench.preview_descriptions import format_time_record_description

def resolve_meetings_route(
    description: str, admin_portfolio_epic_id: int
) -> tuple[tuple[str, int], str]:
    if description != "Meetings":
        raise ValueError(f"Expected the Meetings description, got {description!r}.")

    record_description = "Internal Meetings\nTeam support"
    return ("PortfolioEpic", admin_portfolio_epic_id), format_time_record_description(record_description)


def resolve_sprint_planning_route(
    description: str, admin_portfolio_epic_id: int
) -> tuple[tuple[str, int], str]:
    if description != "Sprint Planning":
        raise ValueError(f"Expected the Sprint Planning description, got {description!r}.")

    record_description = "Sprint Planning\nBacklog review\nTime entry"
    return ("PortfolioEpic", admin_portfolio_epic_id), format_time_record_description(record_description)
