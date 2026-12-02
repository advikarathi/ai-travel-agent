"""Fare watch, the saved-trip columns it needs, and the trade-off sentence check."""

import csv
from datetime import date

from lark.agent import drop_contradictions
from lark.fares import check_fare
from lark.storage import FIELDS, load_trips, save_trip

TODAY = date(2027, 1, 10)
ROW = {
    "destination": "Lisbon, Portugal",
    "origin_code": "BOS",
    "dest_code": "LIS",
    "depart": "2027-06-14",
    "return": "2027-06-19",
    "travelers": "2",
    "flight_price": "1560",
    "flight_source": "google",
}


def fake_search(price):
    def search(orig, dest, depart, ret, travelers):
        assert (orig["iata"], dest["iata"], depart, ret, travelers) == ("BOS", "LIS", "2027-06-14", "2027-06-19", 2)
        return None if price is None else [{"price": price + 200}, {"price": price}]

    return search


def test_fare_dropped():
    result = check_fare(ROW, today=TODAY, search=fake_search(1380))
    assert result["status"] == "cheaper"
    assert result["change"] == -180
    assert "Down $180" in result["message"]


def test_fare_went_up():
    result = check_fare(ROW, today=TODAY, search=fake_search(1700))
    assert result["status"] == "pricier"
    assert "Up $140" in result["message"]


def test_fare_unchanged():
    assert check_fare(ROW, today=TODAY, search=fake_search(1560))["status"] == "same"


def test_no_answer_from_google_flights():
    assert check_fare(ROW, today=TODAY, search=fake_search(None))["status"] == "unavailable"


def test_trip_already_started_is_not_searched():
    def must_not_search(*args):
        raise AssertionError("searched a past trip")

    assert check_fare(ROW, today=date(2027, 6, 20), search=must_not_search)["status"] == "past"


def test_trip_saved_before_fare_watch():
    old = {key: value for key, value in ROW.items() if key not in ("origin_code", "dest_code", "flight_price")}
    assert check_fare(old, today=TODAY, search=fake_search(1380))["status"] == "unknown"


def test_estimated_price_is_flagged():
    row = {**ROW, "flight_source": "desk"}
    assert "Lark's estimate" in check_fare(row, today=TODAY, search=fake_search(1380))["message"]


def test_saved_trip_keeps_fare_watch_columns(tmp_path):
    from lark.agent import respond

    reply = respond("Two of us, Boston to Lisbon, 5 nights in June, $3200")
    path = tmp_path / "trips.csv"
    row = save_trip(reply["plan"], path)
    assert row["origin_code"] == "BOS" and row["dest_code"] == "LIS"
    assert int(row["flight_price"]) > 0
    assert row["flight_source"] in ("google", "desk")


def test_old_saved_trips_file_is_upgraded(tmp_path):
    from lark.agent import respond

    old_fields = FIELDS[: FIELDS.index("origin_code")]
    path = tmp_path / "trips.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=old_fields)
        writer.writeheader()
        writer.writerow({field: "old" for field in old_fields})
    reply = respond("Two of us, Boston to Lisbon, 5 nights in June, $3200")
    save_trip(reply["plan"], path)
    rows = load_trips(path)
    assert len(rows) == 2
    assert rows[0]["docket"] == "old" and rows[0]["origin_code"] == ""
    assert rows[1]["origin_code"] == "BOS"
    assert None not in rows[1]  # no stray columns


def test_wrong_stop_claim_is_dropped():
    nonstop = {"stops": 0}
    text = "I took the one-stop flight to save money. The hotel is in a walkable area."
    assert drop_contradictions(text, nonstop) == "The hotel is in a walkable area."


def test_wrong_nonstop_claim_is_dropped():
    one_stop = {"stops": 1}
    text = "The nonstop flight saves a day. Food got the most time."
    assert drop_contradictions(text, one_stop) == "Food got the most time."


def test_correct_claims_are_kept():
    text = "I took the nonstop flight. Food got the most time."
    assert drop_contradictions(text, {"stops": 0}) == text


def test_claims_about_other_cities_are_dropped():
    from lark.agent import drop_city_claims

    text = ("The Red Tree House leaves room in the budget. "
            "Mexico City is the only city Lark covers here, so this is simply the best fit.")
    assert drop_city_claims(text) == "The Red Tree House leaves room in the budget."
    assert drop_city_claims("Fado was left out to stay under budget.") == "Fado was left out to stay under budget."
