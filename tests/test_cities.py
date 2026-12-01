"""Every destination in the catalog is complete and plannable. No network."""

from datetime import date

import pytest

from lark.agent import respond
from lark.catalog import CITIES, UNSUPPORTED
from lark.plan import CARRIERS

TODAY = date(2026, 11, 9)
TAGS = {"adventure", "art", "food", "history", "museum", "nightlife", "quiet", "view", "walking"}
FIELDS = {"name", "country", "iata", "lat", "lon", "region", "aliases", "best_months", "tough_months",
          "good_season", "shoulder_season", "tough_season", "hotels", "activities"}


def test_twenty_destinations():
    assert len(CITIES) == 20


@pytest.mark.parametrize("slug", sorted(CITIES))
def test_city_is_complete(slug):
    city = CITIES[slug]
    assert set(city) == FIELDS
    assert city["region"] in CARRIERS
    assert len(city["hotels"]) == 4 and len(city["activities"]) == 7
    assert any("nightlife" in activity["tags"] for activity in city["activities"])
    assert all(set(a["tags"]) <= TAGS and a["per"] in ("person", "party") for a in city["activities"])
    assert all(h["nightly"] > 0 and h["sleeps"] >= 1 for h in city["hotels"])
    assert not city["best_months"] & city["tough_months"]


@pytest.mark.parametrize("slug", sorted(CITIES))
def test_city_can_be_planned_by_name(slug):
    city = CITIES[slug]
    origin = "Chicago" if slug != "chicago" else "Boston"
    result = respond(f"Two of us from {origin} to {city['name']}, 5 nights in May, $9000", today=TODAY)
    assert result["plan"] is not None, result["reply"]
    assert result["plan"]["city"] == city["name"]


def test_supported_cities_are_not_listed_as_unsupported():
    supported = {alias for city in CITIES.values() for alias in city["aliases"]}
    assert not supported & set(UNSUPPORTED)
