"""Fare watch: re-price the flight on a saved trip and say whether it got cheaper.

A saved trip keeps the airport codes and the flight price it was saved with, so Lark
can search the same route and dates again later and compare. This answers the
traveler's question "is now a good time to buy, or should I wait?".
"""

from __future__ import annotations

from datetime import date

from lark import live


def _as_int(value) -> int:
    try:
        return int(round(float(value)))
    except (TypeError, ValueError):
        return 0


def check_fare(row: dict, today: date | None = None, search=None) -> dict:
    """Compare a saved trip's flight price with the cheapest fare Google Flights shows now.

    Returns a dict with a status ("cheaper", "pricier", "same", "unavailable", "past" or
    "unknown"), the saved and current prices when known, and a one-line message.
    """
    search = search or live.flights
    today = today or date.today()
    saved = _as_int(row.get("flight_price"))
    origin_code, dest_code = row.get("origin_code"), row.get("dest_code")
    if not (origin_code and dest_code and saved):
        return {
            "status": "unknown",
            "message": "Saved before fare watch existed. Plan it again and save it to watch its fare.",
        }
    try:
        depart = date.fromisoformat(row.get("depart") or "")
    except ValueError:
        return {"status": "unknown", "message": "This trip has no valid departure date to check."}
    if depart <= today:
        return {"status": "past", "saved": saved, "message": "This trip has already started, so there's no fare to watch."}

    travelers = max(1, _as_int(row.get("travelers")) or 1)
    options = search({"iata": origin_code}, {"iata": dest_code}, row["depart"], row.get("return") or "", travelers)
    if not options:
        return {
            "status": "unavailable",
            "saved": saved,
            "message": "Google Flights didn't answer, so there's no new fare yet. Try again later.",
        }

    now = min(option["price"] for option in options)
    change = now - saved
    estimate_note = " (the saved price was Lark's estimate)" if row.get("flight_source") == "desk" else ""
    if change < 0:
        status = "cheaper"
        message = f"Down ${-change:,}: ${now:,} now, ${saved:,} when you saved it{estimate_note}. A good time to book."
    elif change > 0:
        status = "pricier"
        message = f"Up ${change:,}: ${now:,} now, ${saved:,} when you saved it{estimate_note}. Wait and check again, or book before it climbs."
    else:
        status = "same"
        message = f"No change: still ${now:,}."
    return {"status": status, "saved": saved, "now": now, "change": change, "message": message}
