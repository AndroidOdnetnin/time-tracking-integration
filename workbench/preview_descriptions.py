CODE_REVIEW_SESSION = "Team code review"
CODE_REVIEW_TASK_NAMES = {"Code Review", "Code Reviews"}
STANDARD_STORY_TASK_NAMES = {"Development", "Bug Fixes", "QA Testing"} | CODE_REVIEW_TASK_NAMES


def standard_story_task_description(task: dict) -> str | None:
    story = task.get("UserStory") or {}
    name = task["Name"].strip()
    story_name = (story.get("Name") or "").strip()
    if name in STANDARD_STORY_TASK_NAMES and story.get("Id") and story_name:
        return f"#{story['Id']} {story_name} | {name}"
    return None


def format_time_record_description(description: str) -> str:
    """Keep each nonblank description line as plain text."""
    return "\n".join(line.strip() for line in description.splitlines() if line.strip())

def feature_record_description(feature: dict) -> str:
    """Format the Feature name for a direct Feature time record."""
    return format_time_record_description(feature["Name"])


def task_record_description(task: dict) -> str:
    """Build the formatted description for the standard Task route."""
    description = task["Name"]
    story = task.get("UserStory") or {}
    story_id = story.get("Id")
    story_name = (story.get("Name") or "").strip()

    if story_id and story_name:
        description = f"#{story_id} {story_name}"

    return format_time_record_description(description)
