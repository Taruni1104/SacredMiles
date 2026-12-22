"""Standalone diagnostic helper for the catalogue in app.py.

This is not the live itinerary engine. It reads only the literal
``DESTINATIONS`` assignment so its output can be checked without starting
Flask, configuring MySQL, or importing application modules.
"""

import argparse
import ast
import json
from pathlib import Path


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def load_destinations():
    syntax = ast.parse(APP_PATH.read_text(encoding="utf-8"), filename=str(APP_PATH))
    for node in syntax.body:
        if not isinstance(node, ast.Assign):
            continue
        if not any(isinstance(target, ast.Name) and target.id == "DESTINATIONS" for target in node.targets):
            continue
        records = ast.literal_eval(node.value)
        if not isinstance(records, list) or not all(isinstance(record, dict) for record in records):
            raise ValueError("DESTINATIONS must be a list of dictionaries.")
        return records
    raise ValueError("Could not find the DESTINATIONS assignment in app.py.")


def create_itinerary(days, state):
    destinations = load_destinations()
    if state != "All India":
        destinations = [item for item in destinations if item.get("state") == state]

    result = []
    for day, destination in enumerate(destinations[:days], start=1):
        name = destination["name"]
        result.append({
            "day": day,
            "location": name,
            "description": destination.get("description", ""),
            "activities": [
                {"time": "08:00 AM", "activity": f"Travel to {name}"},
                {"time": "10:00 AM", "activity": "Check-in and refresh"},
                {"time": "04:00 PM", "activity": f"Visit {name}"},
                {"time": "08:00 PM", "activity": "Dinner and rest"},
            ],
        })
    return result


def main():
    parser = argparse.ArgumentParser(
        description="List a simple catalogue diagnostic itinerary."
    )
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--state", default="All India")
    args = parser.parse_args()
    if not 3 <= args.days <= 48:
        parser.error("--days must be between 3 and 48")

    destinations = load_destinations()
    states = {item["state"] for item in destinations}
    if args.state != "All India" and args.state not in states:
        parser.error(f"--state must be All India or one of: {', '.join(sorted(states))}")

    print(json.dumps(create_itinerary(args.days, args.state), indent=2))


if __name__ == "__main__":
    main()
