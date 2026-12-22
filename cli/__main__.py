"""Replay the daily hold and retry without opening a service connection."""
import argparse

from cli.original import parse_assignable_id, toggl_aggregate_time_entries
from example_day import WORK, snapshot


def summarize(entries, include_handoff=False):
    aliases = {"Team code review": "Team code review"}
    if include_handoff:
        aliases["Schedule handoff"] = WORK[406][0]
    rows, pending = [], []
    for (_, text, _), hours in toggl_aggregate_time_entries(entries).items():
        item_id = parse_assignable_id(text)
        label = WORK[item_id][0] if item_id in WORK else aliases.get(text)
        if label is None:
            pending.append(text)
        else:
            rows.append((label, hours))
    return rows, pending


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--map-handoff", action="store_true", help="Include the missing text mapping")
    args = parser.parse_args()
    rows, pending = summarize(snapshot()["entries"], args.map_handoff)
    for label, hours in rows:
        print(f"{hours:>6.2f} h   {label}")
    if pending:
        print("Day held. Unmatched time:", ", ".join(pending))
        print("Add the mapping and try again with python -m cli --map-handoff")
    else:
        print(f"Ready for review: {sum(h for _, h in rows):.2f} h")
    print("Sample only. No records sent.")


if __name__ == "__main__":
    main()
