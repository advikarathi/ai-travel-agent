"""Saved trips live in one CSV file, one row per trip."""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

SAVED_TRIPS = Path(__file__).resolve().parent.parent / "data" / "saved_trips.csv"

FIELDS = [
    "saved_at",
    "docket",
    "origin",
    "destination",
    "depart",
    "return",
    "nights",
    "travelers",
    "budget",
    "estimated_total",
    "fits_budget",
    "flight",
    "stay",
    "activities",
    "chosen_by",
    "tradeoffs",
    # kept so fare watch (lark/fares.py) can search the same route again later
    "origin_code",
    "dest_code",
    "flight_price",
    "flight_source",
]


def trip_row(plan: dict) -> dict:
    flight = plan["flights"][plan["flight_index"]]
    stay = plan["stays"][plan["stay_index"]]
    return {
        "saved_at": datetime.now().isoformat(timespec="seconds"),
        "docket": plan["docket"],
        "origin": plan["origin"],
        "destination": f"{plan['city']}, {plan['country']}",
        "depart": plan["depart"],
        "return": plan["ret"],
        "nights": plan["nights"],
        "travelers": plan["travelers"],
        "budget": plan["budget"],
        "estimated_total": plan["total"],
        "fits_budget": plan["fits"],
        "flight": f"{flight['carrier']} {flight['via']} (${flight['price']:,})",
        "stay": f"{stay['name']}, {stay['area']} (${stay['total']:,})",
        "activities": "; ".join(item["name"] for item in plan["activities"]),
        "chosen_by": plan.get("chosen_by", "rules"),
        "tradeoffs": plan.get("tradeoffs", ""),
        "origin_code": plan.get("origin_code", ""),
        "dest_code": plan.get("dest_code", ""),
        "flight_price": flight["price"],
        "flight_source": plan.get("sources", {}).get("flights", ""),
    }


def _header(path: Path) -> list[str]:
    with path.open(newline="", encoding="utf-8") as handle:
        return next(csv.reader(handle), [])


def save_trip(plan: dict, path: Path | None = None) -> dict:
    path = path or SAVED_TRIPS
    row = trip_row(plan)
    path.parent.mkdir(parents=True, exist_ok=True)
    new_file = not path.exists() or path.stat().st_size == 0
    if not new_file and _header(path) != FIELDS:
        # A file saved by an older version of Lark: rewrite it with today's columns
        # (old rows get blanks in the new ones) so every row lines up.
        old_rows = load_trips(path)
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(old_rows)
    with path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()
        writer.writerow(row)
    return row


def load_trips(path: Path | None = None) -> list[dict]:
    path = path or SAVED_TRIPS
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))
