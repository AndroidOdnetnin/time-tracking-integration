import html
import re

from workbench.standup import is_scrum_description

def escape_text_outside_tags(description: str) -> str:
    replacements = (
        ("#", "&#35;"),
        ("&amp;", "&#38;"),
        ("&#x27;", "&#39;"),
        ("&&#35;x27;", "&#39;"),
        ("(", "&#40;"),
        (")", "&#41;"),
        (",", "&#44;"),
        ("/", "&#47;"),
        (":", "&#58;"),
        ("[", "&#91;"),
        ("]", "&#93;"),
    )

    parts = []
    for match in re.finditer(r"<[^>]+>|[^<]+", description):
        part = match.group()
        if not (part.startswith("<") and part.endswith(">")):
            part = html.escape(part, quote=True)
            for original, replacement in replacements:
                part = part.replace(original, replacement)
        parts.append(part)

    return "".join(parts)


def unwrap_legacy_description(description: str) -> str:
    """Unwrap the old one-div-per-line format, preserving its line boundaries."""
    if description.startswith("<div>") and description.endswith("</div>"):
        lines = re.split(r"</div>\s*<div>", description[5:-6])
        if all("<div>" not in line and "</div>" not in line for line in lines):
            return "\n".join(lines)
    return description


def descriptions_match(stored: str | None, expected: str) -> bool:
    """Compare the description as returned by Targetprocess with the reviewed text."""
    if stored is None:
        return False
    stored = unwrap_legacy_description(stored)
    expected = unwrap_legacy_description(expected)
    if stored == expected:
        return True
    stored_text = html.unescape(stored).replace("\r\n", "\n")
    expected_text = html.unescape(expected).replace("\r\n", "\n")
    return stored_text == expected_text or stored == escape_text_outside_tags(expected)


def match_feature_record(
    records: list[dict], feature_id: int, description: str
) -> dict | None:
    return _match_record(records, "Feature", feature_id, description)


def match_portfolio_epic_record(
    records: list[dict], portfolio_epic_id: int, description: str
) -> dict | None:
    return _match_record(records, "PortfolioEpic", portfolio_epic_id, description)


def match_admin_scrum_record(records, epic_id):
    """One share per day belongs to the epic even when its activity list changes."""
    matches = []
    for record in records:
        if (record.get("PortfolioEpic") or {}).get("Id") != epic_id or record.get("Feature"):
            continue
        label = html.unescape(unwrap_legacy_description(record.get("Description") or "")).strip()
        if label.startswith(f"#{epic_id} ") and is_scrum_description(label):
            matches.append(record)
    if len(matches) > 1:
        ids = ", ".join(f"#{record['Id']}" for record in matches)
        raise ValueError(f"Multiple Administration Daily Scrum TimeRecords match Portfolio Epic #{epic_id}: {ids}.")
    return next(iter(matches), None)


def _match_record(
    records: list[dict], destination_field: str, destination_id: int, description: str
) -> dict | None:
    matched = None

    for record in records:
        destination = record.get(destination_field)
        if destination is None or destination.get("Id") != destination_id:
            continue
        if not descriptions_match(record.get("Description"), description):
            continue

        if matched is not None:
            raise ValueError(
                f"Multiple matching TimeRecords for {destination_field} #{destination_id} "
                f"and description {description!r}: #{matched['Id']} and #{record['Id']}."
            )
        matched = record

    return matched
