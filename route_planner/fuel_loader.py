"""Load fuel price data from CSV with offline city geocoding."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
 
from django.conf import settings
from geonamescache import GeonamesCache

from .geo import normalize_city_name


@dataclass(frozen=True)
class FuelStation:
    station_id: str
    name: str
    address: str
    city: str
    state: str
    price: float
    lat: float
    lon: float


def _build_city_index() -> tuple[list[dict], dict[str, list[dict]]]:
    gc = GeonamesCache()
    us_cities = [city for city in gc.get_cities().values() if city["countrycode"] == "US"]
    by_state: dict[str, list[dict]] = {}
    for city in us_cities:
        by_state.setdefault(city["admin1code"], []).append(city)
    return us_cities, by_state


def _geocode_city(city: str, state: str, us_cities: list[dict], by_state: dict[str, list[dict]]) -> tuple[float, float]:
    for entry in us_cities:
        if entry["name"].upper() == city.upper() and entry["admin1code"] == state:
            return entry["latitude"], entry["longitude"]

    normalized = normalize_city_name(city)
    for entry in by_state.get(state, []):
        if normalize_city_name(entry["name"]) == normalized:
            return entry["latitude"], entry["longitude"]

    for entry in by_state.get(state, []):
        entry_name = normalize_city_name(entry["name"])
        if entry_name.startswith(normalized) or normalized.startswith(entry_name):
            return entry["latitude"], entry["longitude"]

    state_cities = by_state.get(state, [])
    if state_cities:
        lat = sum(entry["latitude"] for entry in state_cities) / len(state_cities)
        lon = sum(entry["longitude"] for entry in state_cities) / len(state_cities)
        return lat, lon

    return 39.8283, -98.5795  # geographic center of contiguous US


@lru_cache(maxsize=1)
def load_fuel_stations() -> tuple[FuelStation, ...]:
    csv_path = Path(settings.FUEL_PRICES_CSV)
    us_cities, by_state = _build_city_index()
    city_coords: dict[tuple[str, str], tuple[float, float]] = {}
    best_by_id: dict[str, FuelStation] = {}

    with csv_path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            station_id = row["OPIS Truckstop ID"].strip()
            price = float(row["Retail Price"])
            city = row["City"].strip()
            state = row["State"].strip()
            key = (city, state)
            if key not in city_coords:
                city_coords[key] = _geocode_city(city, state, us_cities, by_state)
            lat, lon = city_coords[key]
            station = FuelStation(
                station_id=station_id,
                name=row["Truckstop Name"].strip(),
                address=row["Address"].strip(),
                city=city,
                state=state,
                price=price,
                lat=lat,
                lon=lon,
            )
            existing = best_by_id.get(station_id)
            if existing is None or price < existing.price:
                best_by_id[station_id] = station

    return tuple(best_by_id.values())
